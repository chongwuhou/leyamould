import {TABLES} from "./table-names.js";
import {check,finishReview,mouldRouteForPost,readOverride,ReviewedConflict} from "./reviewed-batch.js";

// The existing reviewed endpoint may edit only the bilingual credit/cover fields
// of explicitly reviewed published mould articles. No ordinary published overwrite.
const mode="reviewed-media-fields-v1", shaPattern=/^[a-f0-9]{64}$/, mediaPath=/^\/media\/blog\/[a-z0-9_-]{20,70}\.webp$/, slugPattern=/^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const requireValue=(condition,message)=>{if(!condition)throw new ReviewedConflict(message)};
const object=value=>value!==null&&typeof value==="object"&&!Array.isArray(value);
function keys(value,required,optional=[]){
 requireValue(object(value)&&required.every(k=>Object.hasOwn(value,k))&&Object.keys(value).every(k=>required.includes(k)||optional.includes(k)),"Unexpected reviewed media fields");
}
const canonical=value=>Array.isArray(value)?value.map(canonical):object(value)?Object.fromEntries(Object.keys(value).sort().map(k=>[k,canonical(value[k])])):value;
const same=(a,b)=>JSON.stringify(canonical(a))===JSON.stringify(canonical(b));
const hex=bytes=>Array.from(new Uint8Array(bytes),b=>b.toString(16).padStart(2,"0")).join("");
const sha=async data=>hex(await crypto.subtle.digest("SHA-256",typeof data==="string"?new TextEncoder().encode(data):data));
const digest=value=>sha(JSON.stringify(canonical(value)));
function text(value,max){
 requireValue(typeof value==="string"&&value.length>=2&&value.length<=max&&value===value.trim()&&!/[\x00-\x1f\x7f<>]/.test(value),"Invalid reviewed credit text");
 return value;
}
function bilingual(value,max){
 keys(value,["en","es"]);text(value.en,max);text(value.es,max);return value;
}
function https(value){
 text(value,1000);
 let u;try{u=new URL(value)}catch{throw new ReviewedConflict("Invalid media evidence URL")}
 requireValue(u.protocol==="https:"&&!u.username&&!u.password&&!u.port&&!u.search&&!u.hash&&
  !/\s|\\/.test(value)&&/^[a-z0-9.-]+\.[a-z]{2,}$/i.test(u.hostname)&&!/(?:^|\.)(?:localhost|local|internal|invalid|test)$/i.test(u.hostname),"Unsafe media evidence URL");
 return value;
}
const licenses=Object.freeze({
 "CC BY 2.0":"https://creativecommons.org/licenses/by/2.0/",
 "CC BY 2.5":"https://creativecommons.org/licenses/by/2.5/",
 "CC BY 3.0":"https://creativecommons.org/licenses/by/3.0/",
 "CC BY 4.0":"https://creativecommons.org/licenses/by/4.0/",
 "CC BY-SA 2.0":"https://creativecommons.org/licenses/by-sa/2.0/",
 "CC BY-SA 2.5":"https://creativecommons.org/licenses/by-sa/2.5/",
 "CC BY-SA 3.0":"https://creativecommons.org/licenses/by-sa/3.0/",
 "CC BY-SA 4.0":"https://creativecommons.org/licenses/by-sa/4.0/",
 "CC0 1.0":"https://creativecommons.org/publicdomain/zero/1.0/",
 "Public domain":"https://creativecommons.org/publicdomain/mark/1.0/"
});
function creditOf(credit){
 keys(credit,["title","author","sourceUrl","license","licenseUrl","changes","boundary","visualReview","fit"]);
 text(credit.title,300);text(credit.author,300);https(credit.sourceUrl);text(credit.license,40);
 requireValue((credit.license==="Owner-authorized"||credit.license==="Public domain")?credit.licenseUrl===null:Object.hasOwn(licenses,credit.license)&&credit.licenseUrl===licenses[credit.license],"Unverified license reference");
 bilingual(credit.changes,800);bilingual(credit.boundary,800);bilingual(credit.visualReview,800);
 requireValue(["approved","pending"].includes(credit.fit),"Missing actual editorial visual review decision");
 return credit;
}
function mediaOf(media,replacement=false){
 keys(media,replacement?["path","sha256","alt"]:["path","sha256"]);
 requireValue(typeof media.path==="string"&&mediaPath.test(media.path)&&typeof media.sha256==="string"&&shaPattern.test(media.sha256),"Invalid reviewed Blog media identity");
 if(replacement)bilingual(media.alt,400);
 return media;
}
function sourceUrl(row){return object(row)?row.url:typeof row==="string"?row.match(/https:\/\/\S+$/)?.[0]:undefined}
function sourceRow(credit){
 return {url:credit.sourceUrl,label:{en:credit.title+" — "+credit.author,es:credit.title+" — "+credit.author},boundary:credit.boundary};
}
function licenseRow(credit){
 return {url:credit.licenseUrl,label:{en:credit.license,es:credit.license},boundary:{en:"License reference for the credited image.",es:"Referencia de licencia de la imagen acreditada."}};
}
function disclosure(credit){
 const literal=credit.title+" — "+credit.author+" — "+credit.license+". ";
 return {en:literal+credit.changes.en+" "+credit.boundary.en,es:literal+credit.changes.es+" "+credit.boundary.es};
}
function checkMirrors(post){
 const e=post.editorial;
 requireValue(object(e)&&post.category==="news"&&e.category==="news"&&post.slug===e.slug&&mouldRouteForPost(post)&&
  mediaPath.test(post.cover)&&post.image===post.cover&&e.image===post.image&&e.cover===post.cover&&object(post.alt)&&same(post.alt,e.alt)&&post.altEs===post.alt.es&&(!Object.hasOwn(e,"altEs")||e.altEs===post.alt.es)&&
  object(post.imageDisclosure)&&same(post.imageDisclosure,e.imageDisclosure)&&Array.isArray(post.evidenceSources)&&same(post.evidenceSources,e.evidenceSources),"Published bilingual media owner fields differ");
 bilingual(post.alt,400);bilingual(post.imageDisclosure,3000);
 requireValue(e.sections?.en?.length===7&&e.sections?.es?.length===7&&e.faqs?.en?.length===4&&e.faqs?.es?.length===4,"Not a reviewed bilingual mould News article");
}
function itemOf(item){
 keys(item,["slug","current","credit","expectedDisclosure"],["replacement"]);
 requireValue(typeof item.slug==="string"&&item.slug.length<=120&&slugPattern.test(item.slug),"Invalid reviewed slug");
 mediaOf(item.current);creditOf(item.credit);bilingual(item.expectedDisclosure,3000);
 if(Object.hasOwn(item,"replacement")){
   mediaOf(item.replacement,true);
   requireValue(item.replacement.path!==item.current.path&&item.replacement.sha256!==item.current.sha256&&item.credit.fit==="approved","Replacement requires new, approved evidence and local path");
 }
 return item;
}
function priorMetadata(row){
 const m=row.reviewedMedia;
 keys(m,["path","sha256","credit","revision","sourceAdded","licenseAdded"]);mediaOf({path:m.path,sha256:m.sha256});creditOf(m.credit);
 requireValue(Number.isSafeInteger(m.revision)&&m.revision>0&&typeof m.sourceAdded==="boolean"&&typeof m.licenseAdded==="boolean"&&row.url===m.credit.sourceUrl,"Invalid existing review metadata");return m;
}
// Credit fields are generated from one literal name/author/authorization record;
// the public renderer consumes its existing bilingual disclosure and source arrays.
export function mergeReviewedMedia(post,rawItem,nextRevision){
 const item=itemOf(rawItem), credit=item.credit;
 checkMirrors(post);requireValue(post.slug===item.slug&&post.image===item.current.path&&same(post.imageDisclosure,item.expectedDisclosure),"Published cover or disclosure has changed");
 const target=item.replacement||item.current, next=structuredClone(post), sources=next.editorial.evidenceSources;
 const prior=sources.filter(r=>object(r)&&Object.hasOwn(r,"reviewedMedia"));
 requireValue(prior.length<=1,"More than one current media credit");
 let previous=prior.length?priorMetadata(prior[0]):null;
 if(previous)requireValue(previous.path===item.current.path&&previous.sha256===item.current.sha256,"Existing reviewed media is not current");
 const sameMedia=previous&&previous.path===target.path&&previous.sha256===target.sha256&&same(previous.credit,credit);
 let sourceAdded=false, licenseAdded=false;
 if(previous&&!sameMedia){
   const previousSource=prior[0], restored={...previousSource};delete restored.reviewedMedia;
   const index=sources.indexOf(previousSource);
   if(previous.sourceAdded&&same(restored,sourceRow(previous.credit)))sources.splice(index,1);
   else sources[index]=restored;
   if(previous.licenseAdded&&previous.credit.licenseUrl){
     const i=sources.findIndex(r=>same(r,licenseRow(previous.credit)));if(i>=0)sources.splice(i,1);
   }
 }
 const sourceMatches=sources.map((r,i)=>sourceUrl(r)===credit.sourceUrl?i:-1).filter(i=>i>=0);
 requireValue(sourceMatches.length<=1,"Duplicate existing media source");
 let index=sourceMatches[0];
 if(index===undefined){index=sources.length;sources.push(sourceRow(credit));sourceAdded=true;}
 else requireValue(object(sources[index])&&object(sources[index].label)&&object(sources[index].boundary),"Existing media source requires owner review");
 if(credit.licenseUrl&&credit.licenseUrl!==credit.sourceUrl){
   const matches=sources.filter(r=>sourceUrl(r)===credit.licenseUrl);
   requireValue(matches.length<=1,"Duplicate existing license source");
   if(!matches.length){sources.push(licenseRow(credit));licenseAdded=true;}
 }
 const metadata=sameMedia?previous:{path:target.path,sha256:target.sha256,credit,revision:nextRevision,sourceAdded,licenseAdded};
 sources[index]={...sources[index],reviewedMedia:metadata};
 next.editorial.imageDisclosure=disclosure(credit);
 next.imageDisclosure=structuredClone(next.editorial.imageDisclosure);
 next.evidenceSources=structuredClone(sources);
 if(item.replacement){
   next.image=next.cover=next.editorial.image=next.editorial.cover=target.path;
   next.alt=structuredClone(target.alt);next.editorial.alt=structuredClone(target.alt);next.altEs=target.alt.es;if(Object.hasOwn(next.editorial,"altEs"))next.editorial.altEs=target.alt.es;
 }
 checkMirrors(next);
 return next;
}
function sizeOfWebp(bytes){
 const view=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength),tag=i=>String.fromCharCode(...bytes.subarray(i,i+4));
 requireValue(bytes.length>=30&&tag(0)==="RIFF"&&view.getUint32(4,true)+8===bytes.length&&tag(8)==="WEBP","Invalid WebP container");
 const sizes=[];let picture=false;
 for(let i=12;i+8<=bytes.length;){
  const n=view.getUint32(i+4,true),start=i+8;requireValue(start+n<=bytes.length,"Truncated WebP");
  if(tag(i)==="VP8X"&&n===10){const v=j=>bytes[j]|(bytes[j+1]<<8)|(bytes[j+2]<<16);sizes.push([1+v(start+4),1+v(start+7)]);}
  if(tag(i)==="VP8 "&&n>=10&&bytes[start+3]===157&&bytes[start+4]===1&&bytes[start+5]===42){picture=true;sizes.push([view.getUint16(start+6,true)&16383,view.getUint16(start+8,true)&16383]);}
  if(tag(i)==="VP8L"&&n>=5&&bytes[start]===47){picture=true;const v=view.getUint32(start+1,true);sizes.push([1+(v&16383),1+((v>>>14)&16383)]);}
  i=start+n+(n%2);
 }
 requireValue(picture&&sizes.length>0&&sizes.every(([w,h])=>w===1200&&h===800),"Reviewed Blog cover must be 1200x800 WebP");
}
export async function readReviewedMedia(bucket,media){
 mediaOf(media,"alt" in media);requireValue(bucket&&typeof bucket.get==="function","R2 media binding unavailable");
 const r=await bucket.get("site-blog/"+media.path.slice("/media/blog/".length));
 requireValue(r&&typeof r.etag==="string"&&r.etag&&typeof r.version==="string"&&r.version&&Number.isInteger(r.size)&&
  r.size>=30000&&r.size<=350*1024&&r.httpMetadata?.contentType==="image/webp","Reviewed R2 object missing or metadata changed");
 const bytes=new Uint8Array(await r.arrayBuffer());
 requireValue(bytes.length===r.size&&await sha(bytes)===media.sha256,"Reviewed R2 bytes changed");
 sizeOfWebp(bytes);
 return {path:media.path,sha256:media.sha256,etag:r.etag,version:r.version,size:r.size};
}
// Only native in-place writes to a currently D1-reviewed Blog object are
// constrained. Old unreviewed rows, product/page media and new unique keys
// retain their existing workflows; a changed reviewed photo uses a new key
// and the existing explicitly reviewed article CAS, not a stale credit.
export async function guardReviewedMediaReplacement(db,path,bytes){
 if(typeof path!=="string"||!mediaPath.test(path))return;
 requireValue(db,"D1 reviewed media verification unavailable");
 const matches=(await db.prepare("SELECT content_json FROM "+TABLES.blogPosts+" WHERE status='published' AND instr(content_json,?)>0 AND instr(content_json,'reviewedMedia')>0").bind(path).all()).results;
 requireValue(Array.isArray(matches),"D1 reviewed media verification unavailable");
 let incoming;
 for(const row of matches){
  let post;try{post=JSON.parse(row.content_json)}catch{throw new ReviewedConflict("Cannot verify existing reviewed media owner");}
  const a=post?.editorial?.evidenceSources,b=post?.evidenceSources;
  const actual=Array.isArray(a)?a.filter(r=>r?.reviewedMedia?.path===path):[];
  const mirror=Array.isArray(b)?b.filter(r=>r?.reviewedMedia?.path===path):[];
  if(!actual.length&&!mirror.length)continue;
  requireValue(actual.length===1&&mirror.length===1&&same(actual[0],mirror[0]),"Current image attribution requires owner review");
  const reviewed=priorMetadata(actual[0]);
  requireValue(reviewed.path===path&&post.image===path&&post.cover===path&&post.editorial?.image===path&&post.editorial?.cover===path,"Current image attribution requires owner review");
  incoming??=await sha(bytes);
  requireValue(incoming===reviewed.sha256,"Reviewed Blog image bytes are immutable at this path; upload a new unique key and review the article media");
 }
}

// Operates on the same already-read, published snapshot; only newly reviewed
// rows beyond the last actually deployed revision fetch raw R2 bytes.
export async function verifyNewReviewedMedia(posts,bucket,since,revision){
 requireValue(Number.isSafeInteger(since)&&since>=0&&Number.isSafeInteger(revision)&&since<=revision,"Invalid reviewed media revision boundary");
 const rows=[];
 for(const post of posts){
  const sources=post?.editorial?.evidenceSources;
  const marked=Array.isArray(sources)?sources.filter(r=>r&&Object.hasOwn(r,"reviewedMedia")):[];
  if(!marked.length)continue;
  requireValue(marked.length===1,"Ambiguous reviewed media provenance");
  const media=priorMetadata(marked[0]);
  requireValue(media.revision<=revision,"Reviewed media revision exceeds snapshot");
  if(media.revision<=since)continue;
  checkMirrors(post);
  requireValue(post.image===media.path,"Reviewed snapshot cover changed");
  requireValue(rows.length<12,"New reviewed media release must use a bounded batch");
  rows.push({slug:post.slug,revision:media.revision,...await readReviewedMedia(bucket,{path:media.path,sha256:media.sha256})});
 }
 return {since,publishRevision:revision,rows};
}
export async function readMediaRevision(db){
 const row=await db.prepare("SELECT value FROM site_state WHERE key='publish_revision'").first();
 requireValue(row&&typeof row.value==="string"&&/^\d+$/.test(row.value)&&Number.isSafeInteger(Number(row.value))&&Number(row.value)<Number.MAX_SAFE_INTEGER,"Invalid current publication revision");
 return row.value;
}
export function guardMediaRevision(db,revision){return check(db,"(SELECT value FROM site_state WHERE key='publish_revision') IS ?",revision)}

const selection="slug,status,content_json,created_at,updated_at,published_at";
const getRow=(db,slug)=>db.prepare("SELECT "+selection+" FROM "+TABLES.blogPosts+" WHERE slug=?").bind(slug).first();
const guardRow=(db,r)=>check(db,"EXISTS(SELECT 1 FROM "+TABLES.blogPosts+" WHERE slug=? AND status=? AND content_json=? AND created_at IS ? AND updated_at IS ? AND published_at IS ?) AND NOT EXISTS(SELECT 1 FROM "+TABLES.blogDrafts+" WHERE slug=?)",r.slug,r.status,r.content_json,r.created_at,r.updated_at,r.published_at,r.slug);
function rowPost(row){
 requireValue(row&&row.status==="published"&&typeof row.published_at==="string"&&row.published_at&&typeof row.content_json==="string"&&row.content_json.length<=100000,"Missing published article");
 try{return JSON.parse(row.content_json)}catch{throw new ReviewedConflict("Invalid reviewed article JSON")}
}
export async function reviewedMediaFields(db,bucket,payload){
 keys(payload,["mode","action","items"],["approval"]);
 requireValue(payload.mode===mode&&["plan","apply"].includes(payload.action)&&Array.isArray(payload.items)&&payload.items.length>=1&&payload.items.length<=12&&
  Object.hasOwn(payload,"approval")===(payload.action==="apply"),"A bounded reviewed media plan or explicit apply is required");
 const items=payload.items.map(itemOf);
 requireValue(new Set(items.map(i=>i.slug)).size===items.length,"Duplicate reviewed article");
 const revision=await readMediaRevision(db), guards=[guardMediaRevision(db,revision)], writes=[], rows=[], planRows=[];
 for(const item of items){
  const row=await getRow(db,item.slug),post=rowPost(row);
  requireValue(!await db.prepare("SELECT slug FROM "+TABLES.blogDrafts+" WHERE slug=?").bind(item.slug).first(),"Owner has an editable draft");
  const override=await readOverride(db,"page:"+mouldRouteForPost(post),"es",guards);
  requireValue(typeof override==="string"&&override,"Missing reviewed Spanish page");
  const next=mergeReviewedMedia(post,item,Number(revision)+1),nextRaw=JSON.stringify(next);
  requireValue(nextRaw.length<=100000,"Reviewed article too large");
  const before=await readReviewedMedia(bucket,item.current),after=item.replacement?await readReviewedMedia(bucket,item.replacement):before;
  guards.push(guardRow(db,row));
  if(!same(next,post))writes.push(db.prepare("UPDATE "+TABLES.blogPosts+" SET content_json=? WHERE slug=?").bind(nextRaw,item.slug));
  rows.push({item,row,nextRaw,override,before,after,changed:!same(next,post)});
  planRows.push({slug:item.slug,rowSha256:await digest(row),translationSha256:await sha(override),before,after,
   nextContentSha256:await sha(same(next,post)?row.content_json:nextRaw),beforeDisclosure:post.imageDisclosure,afterDisclosure:next.imageDisclosure,changed:!same(next,post)});
 }
 const plan={revision,rows:planRows}, planDigest=await digest({mode,items,plan});
 if(payload.action==="apply"){
   keys(payload.approval,["plan","planDigest"]);
   requireValue(payload.approval.planDigest===planDigest&&same(payload.approval.plan,plan),"Reviewed media plan or owner data changed; preview again");
 }
 // R2 and D1 cannot share a transaction. Recheck identity immediately before
 // the native guarded transaction and again after commit before releasing build.
 for(const r of rows){
  requireValue(same(r.before,await readReviewedMedia(bucket,r.item.current))&&same(r.after,r.item.replacement?await readReviewedMedia(bucket,r.item.replacement):r.before),"R2 identity changed after plan");
 }
 if(payload.action==="plan"){
  await finishReview(db,guards,[]);
  return {success:true,action:"plan",publishRevision:Number(revision),changed:0,planned:writes.length,approval:{plan,planDigest}};
 }
 const result=await finishReview(db,guards,writes);
 try{
   requireValue(result.revision===Number(revision)+(writes.length?1:0),"Unexpected committed revision");
   for(const r of rows){
     const current=await getRow(db,r.item.slug),over=await db.prepare("SELECT translated_json FROM "+TABLES.translationOverrides+" WHERE resource_id=? AND locale='es'").bind("page:"+mouldRouteForPost(JSON.parse(r.row.content_json))).first();
     requireValue(same(current,{...r.row,content_json:r.changed?r.nextRaw:r.row.content_json})&&over?.translated_json===r.override&&
       same(r.before,await readReviewedMedia(bucket,r.item.current))&&same(r.after,r.item.replacement?await readReviewedMedia(bucket,r.item.replacement):r.before),"Committed media readback changed");
   }
   requireValue(Number(await readMediaRevision(db))===result.revision,"Publication revision changed after committed edit");
 }catch(error){
   return {success:false,action:"apply",committed:writes.length>0,publishRevision:result.revision,changed:writes.length,verified:false,error:"Committed state could not be verified; do not trigger build or replay"};
 }
 return {success:true,action:"apply",committed:writes.length>0,verified:true,publishRevision:result.revision,changed:writes.length,items:planRows};
}
