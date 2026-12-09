/** Fixed scope, default read-only. No raw snapshots or tokens are printed or persisted. */
import fs from "node:fs";
import {fileURLToPath} from "node:url";
import {SEED_PROFILE,trustedOldProfile,FIELDS,bodyOf,classify,digest,mergedEditorial,validPatch} from "../../functions/_shared/legacy-editorial-contract.js";
const read=path=>JSON.parse(fs.readFileSync(new URL(path,import.meta.url),"utf8").replace(/^\uFEFF/,""));
const base="../../content_batches/reviewed-legacy24/";
const old=read("../../data/mould-news-editorial.json").items;
const slugs=old.map(x=>x.slug);
function load(){
 const shards=["01-08","09-16","17-24"].map(r=>read(base+"articles-"+r+".json"));
 const source=read(base+"evidence-additions.json");
 const rows=new Map();
 for(const [i,shard] of shards.entries()){
  const expected=slugs.slice(i*8,i*8+8);
  if(Object.keys(shard).sort().join("|")!==expected.sort().join("|"))throw Error("Invalid shard ownership: "+i);
  for(const [slug,body] of Object.entries(shard))rows.set(slug,{slug,body,sources:source[slug]});
 }
 if(slugs.length!==24||Object.keys(source).sort().join("|")!==[...slugs].sort().join("|"))throw Error("Wrong reviewed release identities");
 for(const loc of ["en","es"]){
  const seen=[new Set(),new Set(),new Set()];
  for(const {slug,body,sources} of rows.values()){
   if(!validPatch(body,sources)||!sources?.length)throw Error("Invalid reviewed patch: "+slug);
   for(const [i,vals] of [body.sections[loc].map(s=>s.heading).join("|"),body.sections[loc].map(s=>s.paragraph),body.faqs[loc].map(s=>s.answer)].entries())
    for(const v of [vals].flat()){
     const n=v.toLocaleLowerCase().replace(/\s+/g," ").trim();
     if(seen[i].has(n))throw Error("Repeated "+loc+" headings/paragraph/answer: "+slug);seen[i].add(n);
    }
  }
 }
 return rows;
}
const mode=process.argv[2]||"plan";
if(!["manifest","check","plan","apply"].includes(mode))throw Error("Unknown mode");
const rows=load(), manifest={};
for(const item of old){const {body,sources}=rows.get(item.slug);manifest[item.slug]={baseline:await digest(bodyOf(item)),reviewed:await digest({body,sources})};}
// Rebuild the old six-field values only during local CI / manifest preparation.
 // Immutable source: commit 360e3153f8db4febab36c63aed749586beae587c,
 // "Publish static metadata after D1 seed"; data/mould-news-editorial.json
 // Git blob f2aaa0cdeb409d525d34524d527343e998eaf2c9. Exactly one literal
 // suffix was appended without a separator to every English paragraph there.
 // Production inputs are NEVER normalized, trimmed or altered to pass comparison.
const suffix="Record the decision in the project file, link it to the drawing revision and name the person responsible for confirmation. If the evidence is not available yet, keep the item open and schedule it for the trial review instead of turning an assumption into a specification. This small discipline keeps a later quotation or change request auditable.";
const seedBody=item=>{
 const body=structuredClone(bodyOf(item));
 for(const section of body.sections.en)section.paragraph+=suffix;
 return body;
};
const historical={};
for(const item of old)historical[item.slug]=await digest(seedBody(item));
if(await digest(historical)!=="1cf16ccb57d494488648b1bd281c7de0fc98cc9c06eb62ec464f26e4fe1f3c8a")throw Error("Historical Git blob profile mismatch");
for(const slug of slugs)manifest[slug].oldProfiles={[SEED_PROFILE]:historical[slug]};
const manifestPath=fileURLToPath(new URL(base+"approved-digests.json",import.meta.url));
if(mode==="manifest"){
 // Local release preparation only, never records the live owner as a baseline.
 fs.writeFileSync(manifestPath,JSON.stringify(manifest,null,2)+"\n"); console.log("LEYA_LEGACY24_MANIFEST",slugs.length);process.exit(0);
}
const approved=read(base+"approved-digests.json");
if(await digest(approved)!==await digest(manifest))throw Error("Approved digest manifest differs from versioned reviewed content");
if(mode==="check"){console.log("LEYA_LEGACY24_REVIEWED_INPUTS_OK",slugs.length);process.exit(0);}
const token=process.env.CLOUDFLARE_API_TOKEN;
if(!token)throw Error("Missing approved CI credential");
const origin="https://leyamould.com";
async function api(path,body){
 const response=await fetch(origin+path,{method:body?"POST":"GET",redirect:"error",signal:AbortSignal.timeout(90000),headers:{authorization:"Bearer "+token,"cache-control":"no-store","user-agent":"LEYA-CI-Reviewed-Editorial/1.0",...(body?{"content-type":"application/json","x-xuyi-publish-intent":"explicit-owner-approval"}:{})},...(body?{body:JSON.stringify(body)}:{})});
 if(!response.ok)throw Error("LEYA authenticated request failed: "+response.status);
 return await response.json();
}
const snapshot=()=>api("/api/build-snapshot");
const before=await snapshot(), payload=[],expectedRows=new Map();let blocked=0;
if(!Number.isSafeInteger(before.publishRevision)||before.publishRevision<0)throw Error("Invalid snapshot revision");
console.log("LEYA_LEGACY24_BEFORE_PUBLISH_REVISION",before.publishRevision);
const published=new Map(before.blogPosts.map(v=>[v.slug,v]));
for(const slug of slugs){
 const row=published.get(slug),{body,sources}=rows.get(slug);
 const state=await classify(row,approved[slug],body,sources);
 console.log(slug,state);
 if(!["ready","already-applied"].includes(state)){
  const original=old.find(x=>x.slug===slug);
  for(const field of FIELDS){
   const raw=row?.editorial;
   const sha=raw && Object.hasOwn(raw,field)?await digest(raw[field]):null;
   console.log(JSON.stringify({slug,field,sha256:sha,matchesOld:sha===await digest(original[field]),matchesSeed:sha===await digest(seedBody(original)[field]),matchesNew:sha===await digest(body[field])}));
  }
  blocked++;continue;
 }
 // Metadata only: the versioned old body plus these receipts can be kept on the
 // operator's own disk. No raw D1 evidence or unknown owner text is exported.
 const original=old.find(v=>v.slug===slug), previous=row.editorial;
 const next=mergedEditorial(previous,body,sources);
 const oldFields=Object.fromEntries(await Promise.all(FIELDS.map(async f=>[f,await digest(previous[f])])));
 const appended=state==="ready"?next.evidenceSources.slice(previous.evidenceSources.length):[];
 const oldProfile=trustedOldProfile(await digest(bodyOf(previous)),approved[slug]);
 if(state==="ready"&&!oldProfile)throw Error("Missing recovery profile: "+slug);
 console.log("LOCAL_ROLLBACK_META "+JSON.stringify({slug,state,oldProfile,oldFields,
   priorRowSha256:await digest(row),oldBodyMatchesVersioned:oldProfile!==null,
   priorSourcesSha256:await digest(previous.evidenceSources),priorSourceCount:previous.evidenceSources.length,
   appendedUrls:appended.map(v=>v.url),priorLastReviewedIsLegacy:previous.lastReviewed==="2026-11-24",
   restoreLastReviewed:state==="ready"&&next.lastReviewed!==previous.lastReviewed?"2026-11-24":null,
   expectedEditorialAfterSha256:await digest(next)}));
 payload.push({slug,expected:await digest(row),body,sources});
 expectedRows.set(slug,{...row,editorial:mergedEditorial(row.editorial,body,sources)});
}
if(blocked)throw Error("Blocked; no write: "+blocked);
const planHash=await digest(payload.map(v=>[v.slug,v.expected,approved[v.slug].reviewed]));
console.log("LEYA_LEGACY24_PLAN_SHA256",planHash);
if(mode==="plan")process.exit(0);
if(process.env.GITHUB_REF!=="refs/heads/main"||process.env.GITHUB_EVENT_NAME!=="workflow_dispatch"||process.env.REVIEWED_PLAN_SHA256!==planHash)throw Error("Apply requires main manual dispatch with exact previous plan digest");
const result=await api("/api/admin/blog-batch",{mode:"reviewed-legacy24-v1",items:payload});
if(result.success!==true||result.items?.length!==24)throw Error("Incomplete atomic commit receipt; re-run plan before any other action");
const after=await snapshot();
for(const slug of slugs){
 const row=after.blogPosts.find(v=>v.slug===slug);if(!row)throw Error("Readback missing "+slug);
 const expected=expectedRows.get(slug);
 if(await digest({...row,updated_at:null})!==await digest({...expected,updated_at:null}))throw Error("Readback differs: "+slug);
}
if(after.publishRevision<result.publishRevision)throw Error("Readback revision precedes receipt");
console.log("LEYA_LEGACY24_VERIFIED_D1",result.changed,result.publishRevision,"24/24; separate deployment and public acceptance required");
