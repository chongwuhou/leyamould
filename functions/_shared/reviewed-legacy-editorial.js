import {TABLES} from "./table-names.js";
import {check,finishReview,ReviewedConflict} from "./reviewed-batch.js";
import {classify,digest,mergedEditorial} from "./legacy-editorial-contract.js";

// Operates on the fixed, reviewed release only. No arbitrary slug/patch mode.
export async function applyReviewedLegacy(db,items,approved){
 const slugs=Object.keys(approved).sort();
 if(slugs.length!==24||!Array.isArray(items)||items.length!==24||
    items.map(r=>r?.slug).sort().join("|")!==slugs.join("|"))throw new ReviewedConflict("Incomplete reviewed release");
 const guards=[],writes=[],receipt=[];
 for(const {slug,expected,body,sources} of items){
  const row=await db.prepare(`SELECT status,content_json,published_at,updated_at FROM ${TABLES.blogPosts} WHERE slug=?`).bind(slug).first();
  if(!row||row.status!=="published")throw new ReviewedConflict("Missing published source: "+slug);
  let post;try{post=JSON.parse(row.content_json)}catch{throw new ReviewedConflict("Invalid source: "+slug)}
  const published={...post,slug,status:row.status,published_at:row.published_at||"",updated_at:row.updated_at||""};
  if(await digest(published)!==expected)throw new ReviewedConflict("Source changed since preview: "+slug);
  const state=await classify(published,approved[slug],body,sources);
  if(state!=="ready"&&state!=="already-applied")throw new ReviewedConflict("Source not approved: "+slug);
  guards.push(check(db,`EXISTS(SELECT 1 FROM ${TABLES.blogPosts} WHERE slug=? AND status='published' AND content_json=? AND published_at IS ? AND updated_at IS ?)`,slug,row.content_json,row.published_at,row.updated_at));
  if(state==="ready"){
   const next=JSON.stringify({...post,editorial:mergedEditorial(post.editorial,body,sources)});
   writes.push(db.prepare(`UPDATE ${TABLES.blogPosts} SET content_json=?,updated_at=CURRENT_TIMESTAMP WHERE slug=?`).bind(next,slug));
  }
  receipt.push({slug,state});
 }
 const {revision}=await finishReview(db,guards,writes);
 return {success:true,changed:writes.length,publishRevision:revision,items:receipt};
}
