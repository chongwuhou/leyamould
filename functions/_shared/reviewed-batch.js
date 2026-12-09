import {TABLES} from "./table-names.js";
import {bumpPublishRevision} from "./settings-repository.js";

export class ReviewedConflict extends Error {}

// Same projection as the snapshot for reviewed mould sections. A legacy /blog/
// article with no mould category retains its existing /blog/ resource owner.
export function mouldRouteForPost(post){
  const category=String(post?.category || post?.editorial?.category || "").toLowerCase();
  if(["machine","machines","cap-machine"].includes(category))return "/Bottle-Cap-Machine/"+post.slug+".html";
  return category==="news"?"/news/"+post.slug+".html":null;
}

// A CAS miss must throw *inside* the transaction; a zero-row UPDATE by itself
// would commit its siblings. SQLite lazy CASE only evaluates the guaranteed
// integer-overflow expression on a stale precondition. No schema/data sentinel.
export const check=(db,predicate,...args)=>db.prepare(
  "SELECT CASE WHEN ("+predicate+") THEN 1 ELSE abs(-9223372036854775808) END AS reviewed_precondition"
).bind(...args);

export async function finishReview(db,guards,writes){
  try{
    if(writes.length)return await bumpPublishRevision(db,{statements:[...guards,...writes]});
    const rows=await db.batch([...guards,db.prepare("SELECT key,value FROM site_state WHERE key IN ('publish_revision','publish_requested_at')")]);
    const state=Object.fromEntries(rows.at(-1).results.map(r=>[r.key,r.value]));
    if(!/^\d+$/.test(String(state.publish_revision??"").trim())||!Number.isSafeInteger(Number(state.publish_revision)))throw Error("Invalid publication revision");
    return {revision:Number(state.publish_revision),requestedAt:state.publish_requested_at||""};
  }catch(e){
    if([e?.message,e?.cause?.message].some(m=>String(m).includes("integer overflow")))throw new ReviewedConflict("Reviewed input changed before commit");
    throw e;
  }
}

export async function readOverride(db,key,locale,guards){
  const row=await db.prepare(`SELECT translated_json FROM ${TABLES.translationOverrides} WHERE resource_id=? AND locale=?`).bind(key,locale).first();
  guards.push(check(db,`(SELECT translated_json FROM ${TABLES.translationOverrides} WHERE resource_id=? AND locale=?) IS ?`,key,locale,row?.translated_json??null));
  return row?.translated_json??null;
}
export function writeOverride(db,key,locale,raw){
  return db.prepare(`INSERT INTO ${TABLES.translationOverrides}(resource_id,locale,translated_json,reviewed_at)
    VALUES(?,?,?,CURRENT_TIMESTAMP) ON CONFLICT(resource_id,locale) DO UPDATE SET translated_json=excluded.translated_json,reviewed_at=CURRENT_TIMESTAMP`)
    .bind(key,locale,raw);
}
