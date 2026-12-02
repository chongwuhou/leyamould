// Translation approval boundary.
//
// This module owns validation and conditional D1 writes for approved payloads.
// Queueing and provider orchestration remain in translation.js.

import { blogCard, sortLocalizedBlogIndexByD1Order } from "./blog-renderer.js";
import { listBlogPosts } from "./blog-repository.js";
import { bumpPublishRevision } from "./settings-repository.js";
import { ensureTranslationSchema } from "./translation-schema.js";
import { TABLES } from "./table-names.js";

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
  let blogIndexStatementIndex=-1;
  const statements=[db.prepare(`INSERT INTO ${TABLES.translationOverrides}(resource_id,locale,translated_json,reviewed_at) VALUES (?,?,?,?) ON CONFLICT(resource_id,locale) DO UPDATE SET translated_json=excluded.translated_json,reviewed_at=excluded.reviewed_at`).bind(job.resource_id,job.target_locale,JSON.stringify(payload),reviewedAt)];
  if(blogIndexJson){
    statements.push(db.prepare(`UPDATE ${TABLES.translationOverrides} SET translated_json=?,reviewed_at=? WHERE resource_id='page:/blog/' AND locale=? AND translated_json=?`).bind(blogIndexJson,reviewedAt,job.target_locale,blogIndexOriginalJson));
    blogIndexStatementIndex=statements.length-1;
  }
  statements.push(db.prepare(`UPDATE ${TABLES.translationJobs} SET translated_json=?,status='approved',reviewed_at=?,updated_at=CURRENT_TIMESTAMP,error_message='' WHERE id=?`).bind(JSON.stringify(payload),reviewedAt,job.id));
  const results=await db.batch(statements);
  if(blogIndexStatementIndex>=0&&Number(results[blogIndexStatementIndex]?.meta?.changes||0)!==1)
    throw new Error("Target language Blog index changed during translation approval; no overwrite was applied");
  return bumpPublishRevision(db);
}



