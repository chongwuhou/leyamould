// Translation approval boundary.
//
// This module owns validation and conditional D1 writes for approved payloads.
// Queueing and provider orchestration remain in translation.js.

import { blogCard, sortLocalizedBlogIndexByD1Order } from "./blog-renderer.js";
import { listBlogPosts } from "./blog-repository.js";
import { bumpPublishRevision } from "./settings-repository.js";
import { ensureTranslationSchema } from "./translation-schema.js";
import { TABLES } from "./table-names.js";

// A failed conditional UPDATE normally commits its batch. These guarded writes
// instead fail the existing NOT NULL constraint on the target row, so D1 rolls
// back every statement (including the publication watermark) on a stale read.
export class TranslationConflict extends Error {}
export const jobVersionWhere = "id=? AND resource_id=? AND target_locale=? AND status=? AND source_hash=? AND translated_json=? AND updated_at=? AND provider=? AND error_message=? AND reviewed_at IS ?";
export const jobVersionArgs = job => [job.id, job.resource_id, job.target_locale, job.status, job.source_hash, job.translated_json, job.updated_at, job.provider, job.error_message, job.reviewed_at];

function notNullFailed(error, column) {
  // D1 can wrap the SQLite cause; don't classify other D1 failures as conflicts.
  return [error?.message, error?.cause?.message].some(message =>
    String(message || "").split("NOT NULL constraint failed: ").slice(1)
      .some(tail => tail.split(/[:\s]/, 1)[0] === column));
}

export async function applyTranslationOverride(db, job, translatedPayload) {
  await ensureTranslationSchema(db);
  const payload = translatedPayload && typeof translatedPayload === "object" ? translatedPayload : {};
  const resourceId = String(job?.resource_id || "");
  const isBlog = job?.resource_type === "blog" || /^page:\/blog\/[a-z0-9][a-z0-9-]{1,119}\/$/.test(resourceId);
  let blogIndexJson = "", blogIndexOriginalJson = "";
  if (isBlog) {
    const title = String(payload.title || "").trim();
    const description = String(payload.description || "").trim();
    const mainHtml = String(payload.mainHtml || "");
    const blocked = /<\s*(?:script|iframe|object|embed|form|style|link|base|meta|svg|math|template)\b|\bon[a-z-]+\s*=|\bsrcdoc\s*=|(?:javascript|vbscript|data)\s*:/i;
    if (title.length < 12 || description.length < 25 || mainHtml.length < 1000 || mainHtml.length > 250000 || blocked.test(mainHtml)) {
      throw new Error("Approved Blog translation is incomplete or contains unsafe HTML");
    }
    const match=/^page:\/blog\/([a-z0-9][a-z0-9-]{1,119})\/$/.exec(resourceId);
    if (!match) throw new Error("Invalid Blog translation resource");
    const sourceRow=await db.prepare(`SELECT content_json FROM ${TABLES.blogPosts} WHERE slug=? AND status='published'`).bind(match[1]).first();
    let sourcePost;try{sourcePost=JSON.parse(sourceRow?.content_json||"")}catch{throw new Error("Published D1 Blog source JSON is invalid");}
    const indexRow=await db.prepare(`SELECT translated_json FROM ${TABLES.translationOverrides} WHERE resource_id='page:/blog/' AND locale=?`).bind(job.target_locale).first();
    if(!indexRow?.translated_json)throw new Error("Target language Blog index is not initialized");
    blogIndexOriginalJson=indexRow.translated_json;
    let index;try{index=JSON.parse(indexRow.translated_json)}catch{throw new Error("Target language Blog index JSON is invalid");}
    const slug=match[1],translatedCard=String(payload.indexCardHtml||"").trim(),fallbackCard=blogCard({...sourcePost,slug,title,description}),card=translatedCard||fallbackCard;
    const count=(value,needle)=>String(value).split(needle).length-1;
    if(!card.startsWith('<article class="news-card">')||!card.endsWith("</article>")||blocked.test(card)||count(card,'href="/blog/'+slug+'/"')!==3)throw new Error("Approved Blog translation card is invalid");
    const cardRe=/<article class="news-card">[\s\S]*?<\/article>/g;
    const current=String(index.mainHtml||""),cards=[...current.matchAll(cardRe)],matched=cards.filter(item=>[...item[0].matchAll(/href="([^"]+)"/g)].some(match=>{
      const parts=String(match[1]||"").split("?")[0].split("/").filter(Boolean);
      return ((parts.length===2&&parts[0]==="blog")||(parts.length===3&&parts[1]==="blog"))&&parts[parts.length-1]===slug;
    }));
    if(matched.length>1)throw new Error("Target language Blog index contains duplicate cards");
    let nextIndex=current;
    if(matched.length===1){
      const oldCard=matched[0][0];
      const updatedCard=translatedCard?card:oldCard.replace(/(<h3><a[^>]*>)[\s\S]*?(<\/a><\/h3>)/i,"$1"+title.replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))+"$2").replace(/(<p>)[\s\S]*?(<\/p>)/i,"$1"+description.replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))+"$2");
      nextIndex=current.replace(oldCard,updatedCard);
    }else{
      const tail="</div></div></section>";
      if(!current.endsWith(tail))throw new Error("Target language Blog index has an unexpected structure");
      nextIndex=current.slice(0,-tail.length)+card+tail;
    }
    const d1Order=(await listBlogPosts(db,"published")).map(post=>post.slug);
    if(!d1Order.includes(slug))throw new Error("Published D1 Blog order does not contain this article");
    let ordered;try{ordered=sortLocalizedBlogIndexByD1Order(nextIndex,d1Order)}catch(error){throw new Error("Target language Blog index failed D1 order validation: "+String(error.message||error));}
    blogIndexJson=JSON.stringify({...index,mainHtml:ordered});
  } else if (!payload.localization || !String(payload.localization.name||"").trim()) {
    throw new Error("Approved XUYI translation requires localization.name");
  }
  const reviewedAt = new Date().toISOString();
  const overrides=TABLES.translationOverrides, jobs=TABLES.translationJobs;
  const encoded=JSON.stringify(payload);
  const statements=[];
  if(blogIndexJson){
    // Do not create a missing index. A matching old row supplies the non-null new
    // JSON; a deleted or changed index supplies NULL and aborts the transaction.
    statements.push(db.prepare(`INSERT INTO ${overrides}(resource_id,locale,translated_json,reviewed_at)
      VALUES ('page:/blog/',?,(SELECT ? FROM ${overrides}
        WHERE resource_id='page:/blog/' AND locale=? AND translated_json=?),?)
      ON CONFLICT(resource_id,locale) DO UPDATE SET translated_json=excluded.translated_json,reviewed_at=excluded.reviewed_at`)
      .bind(job.target_locale,blogIndexJson,job.target_locale,blogIndexOriginalJson,reviewedAt));
  }
  statements.push(db.prepare(`INSERT INTO ${overrides}(resource_id,locale,translated_json,reviewed_at)
    VALUES (?,?,?,?) ON CONFLICT(resource_id,locale) DO UPDATE SET translated_json=excluded.translated_json,reviewed_at=excluded.reviewed_at`)
    .bind(job.resource_id,job.target_locale,encoded,reviewedAt));
  // The SELECT can only produce 'approved' for the exact version reviewed.
  // On success the row already exists, so this UPSERT cannot create a new job.
  statements.push(db.prepare(`INSERT INTO ${jobs}(id,resource_type,resource_id,source_locale,target_locale,source_hash,
    translated_json,status,reviewed_at) VALUES(?,?,?,?,?,?,?,(SELECT 'approved' FROM ${jobs} WHERE ${jobVersionWhere}),?)
    ON CONFLICT(id) DO UPDATE SET translated_json=excluded.translated_json,status=excluded.status,
      reviewed_at=excluded.reviewed_at,updated_at=CURRENT_TIMESTAMP,error_message=''`)
    .bind(job.id,job.resource_type,job.resource_id,job.source_locale,job.target_locale,job.source_hash,encoded,...jobVersionArgs(job),reviewedAt));
  try { return await bumpPublishRevision(db,{statements}); }
  catch(error) {
    if(blogIndexJson && notNullFailed(error,overrides+".translated_json"))
      throw new TranslationConflict("Target language Blog index changed during translation approval; no overwrite was applied");
    if(notNullFailed(error,jobs+".status"))
      throw new TranslationConflict("Translation job changed during approval; no overwrite was applied");
    throw error;
  }
}
