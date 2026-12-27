import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {registerHooks} from "node:module";
import {readFileSync,writeFileSync} from "node:fs";
import {createHash} from "node:crypto";
registerHooks({resolve(s,c,next){const r=next(s,c);return s.endsWith(".json")?{...r,importAttributes:{type:"json"}}:r}});
const {onRequestPost:handler}=await import("../../functions/api/admin/blog-batch.js");
const {mergeReviewedMedia,verifyNewReviewedMedia}=await import("../../functions/_shared/reviewed-media-fields.js");
const {onRequestGet:snapshotGet}=await import("../../functions/api/build-snapshot.js");
const {onRequestPost:replaceBlog}=await import("../../functions/api/admin/blog-media-replace.js");
const {onRequestPost:batchBlog}=await import("../../functions/api/admin/blog-media-batch.js");
const {onRequestPut:replaceMedia,onRequestPost:restoreMedia}=await import("../../functions/api/admin/media-replace.js");
const {ensureBlogSchema}=await import("../../functions/_shared/blog-repository.js");
const {ensureTranslationSchema}=await import("../../functions/_shared/translation-schema.js");
const {ensureLeyaSystemSchema}=await import("../../functions/_shared/leya-system.js");
const {TABLES:T}=await import("../../functions/_shared/table-names.js");
const read=p=>JSON.parse(readFileSync(new URL("../../"+p,import.meta.url),"utf8"));
const plan=read("content_batches/reviewed-media-20261227/plan.json");
const dates=["2026-12-23","2026-12-26"].map(d=>"content_batches/"+d+"-b2b-procurement-articles/");
const source=dates.flatMap(d=>{const p=read(d+"payload.json");return p.posts.map(row=>({...row,translation:p.translations.find(t=>t.route==="/blog/"+row.slug+"/"),bytes:Buffer.from(readFileSync(new URL("../../"+d+row.slug+".webp.b64",import.meta.url),"utf8"),"base64")}))});
const getSource=slug=>source.find(s=>s.slug===slug);
const sh=bytes=>createHash("sha256").update(bytes).digest("hex");
assert.equal(source.length,6);assert.equal(plan.items.length,6);
for(const item of plan.items){const r=getSource(item.slug);assert.equal(sh(r.bytes),item.current.sha256);assert.deepEqual(r.post.imageDisclosure,item.expectedDisclosure);}
const clone=structuredClone;
const fixtureRows=()=>plan.items.map(item=>({...mergeReviewedMedia(getSource(item.slug).post,item,73),status:"published"}));
if(process.argv.includes("--render-fixture")){
 const rows=fixtureRows(),bucket={async get(key){
  const r=source.find(x=>x.post.cover===key.replace(/^site-blog\//,"/media/blog/"));
  if(!r)return null;
  return {etag:sh(r.bytes),version:"fixture-"+r.slug,size:r.bytes.length,httpMetadata:{contentType:"image/webp"},async arrayBuffer(){return r.bytes}};
 }};
 writeFileSync(1,JSON.stringify({rows,reviewedMediaAudit:await verifyNewReviewedMedia(rows,bucket,72,73)}));process.exit(0)
}
// Only the real D1 SQL transaction semantics are emulated by SQLite; object
// binding returns the six exact versioned repository image bytes, not a network.
globalThis.fetch=()=>{throw Error("Offline test attempted network")};
async function fixture(seed=true){
 const sql=new DatabaseSync(":memory:"),opts={calls:0,before:null,after:null,writes:[],allowR2:false},assets=new Map();
 function prepare(q,args=[]){return {bind(...a){return prepare(q,a)},async all(){return {results:sql.prepare(q).all(...args)}},async first(){return sql.prepare(q).get(...args)??null},async run(){return {meta:sql.prepare(q).run(...args)}},execute(){const s=sql.prepare(q);return s.columns().length?{results:s.all(...args)}:{meta:s.run(...args)}}}}
 const db={prepare,async batch(stmts){opts.before?.();opts.before=null;sql.exec("BEGIN");let result;try{result=stmts.map(s=>s.execute());sql.exec("COMMIT")}catch(e){sql.exec("ROLLBACK");throw e}opts.after?.();opts.after=null;return result}};
 await ensureLeyaSystemSchema(db);await ensureBlogSchema(db);await ensureTranslationSchema(db);
 sql.prepare("INSERT INTO site_state(key,value) VALUES('publish_revision','72')").run();
 for(const r of source){
  if(seed){
   sql.prepare("INSERT INTO "+T.blogPosts+"(slug,status,content_json,created_at,updated_at,published_at) VALUES(?,'published',?,'2026-12-22','2026-12-22',?)").run(r.slug,JSON.stringify(r.post),r.publishedAt||r.post.publishedAt);
   sql.prepare("INSERT INTO "+T.translationOverrides+"(resource_id,locale,translated_json) VALUES(?,'es',?)").run("page:/news/"+r.slug+".html",JSON.stringify(r.translation));
  }
  assets.set(r.post.cover.slice("/media/blog/".length),{bytes:r.bytes,etag:sh(r.bytes),version:"fixture-"+r.slug});
 }
 sql.prepare("INSERT INTO "+T.blogPosts+"(slug,status,content_json) VALUES('unrelated','published','{\"owner\":\"untouched\"}')").run();
 const keyOf=key=>key.replace(/^site-blog\//,"");
 const itemOf=v=>v?{etag:v.etag,version:v.version,size:v.bytes.length,httpMetadata:{contentType:"image/webp"},async arrayBuffer(){return v.bytes}}:null;
 const bucket={async get(key){opts.calls++;return itemOf(assets.get(keyOf(key)))},async head(key){return itemOf(assets.get(keyOf(key)))},
  async put(key,bytes){if(!opts.allowR2)throw Error("Unexpected R2 write");const data=Buffer.from(bytes);opts.writes.push(key);assets.set(keyOf(key),{bytes:data,etag:sh(data),version:"put-"+opts.writes.length});return itemOf(assets.get(keyOf(key)))},
  async list(){return {objects:[],truncated:false}},delete(){throw Error("Unexpected R2 delete")}};
 const get=slug=>sql.prepare("SELECT * FROM "+T.blogPosts+" WHERE slug=?").get(slug);
 const rev=()=>sql.prepare("SELECT value FROM site_state WHERE key='publish_revision'").get().value;
 const all=()=>Object.fromEntries(sql.prepare("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").all().map(r=>[r.name,sql.prepare('SELECT * FROM "'+r.name+'" ORDER BY rowid').all()]));
 async function call(payload,intent=true){const response=await handler({env:{LEYA_DB:db,LEYA_ASSETS:bucket,ADMIN_TOKEN:"offline-only"},request:new Request("https://test.invalid/api/admin/blog-batch",{method:"POST",headers:{authorization:"Bearer offline-only",...(intent?{"x-xuyi-publish-intent":"explicit-owner-approval"}:{})},body:JSON.stringify(payload)})});return {status:response.status,body:await response.json()}}
 return {sql,db,bucket,opts,assets,get,rev,all,call};
}
const apply=(p,approval)=>({...p,action:"apply",approval});
function protectedFields(post){
 const p=clone(post);for(const key of ["imageDisclosure","evidenceSources","image","cover","alt","altEs"]){delete p[key];delete p.editorial[key]}return p;
}
let cases=0;
{
 const f=await fixture(),before=f.all(), preview=await f.call(plan);
 assert.equal(preview.status,200,JSON.stringify(preview));assert.equal(preview.body.planned,6);assert.equal(preview.body.changed,0);assert.deepEqual(f.all(),before);
 const done=await f.call(apply(plan,preview.body.approval));assert.equal(done.status,200,JSON.stringify(done));assert.equal(done.body.changed,6);assert.equal(done.body.verified,true);assert.equal(f.rev(),"73");
 for(const item of plan.items){
  const row=f.get(item.slug),p=JSON.parse(row.content_json),old=getSource(item.slug).post;
  assert.deepEqual(protectedFields(p),protectedFields(old));assert.equal(p.image,old.image);assert.equal(p.cover,old.cover);assert.deepEqual(p.alt,old.alt);
  assert.equal(row.published_at,before[T.blogPosts].find(r=>r.slug===item.slug).published_at);assert.equal(row.updated_at,"2026-12-22");
  assert.deepEqual(p,mergeReviewedMedia(old,item,73));assert.deepEqual(p.evidenceSources,p.editorial.evidenceSources);
  for(const l of ["en","es"]){assert.ok(p.imageDisclosure[l].includes(item.credit.author));assert.ok(p.imageDisclosure[l].includes(item.credit.title));assert.ok(p.imageDisclosure[l].includes(item.credit.license))}
  assert.equal(p.evidenceSources.filter(r=>r.url===item.credit.sourceUrl).length,1);
  assert.equal(p.evidenceSources.filter(r=>r.reviewedMedia).length,1);
 }
 assert.deepEqual(f.all()[T.translationOverrides],before[T.translationOverrides]);assert.equal(f.get("unrelated").content_json,'{"owner":"untouched"}');
 const after=f.all();assert.equal((await f.call(apply(plan,preview.body.approval))).status,409);assert.deepEqual(f.all(),after);
 const p=clone(plan);for(const item of p.items)item.expectedDisclosure=JSON.parse(f.get(item.slug).content_json).imageDisclosure;
 const np=await f.call(p);assert.equal(np.body.planned,0,JSON.stringify(np));const noop=await f.call(apply(p,np.body.approval));assert.equal(noop.body.changed,0,JSON.stringify(noop));assert.equal(f.rev(),"73");assert.deepEqual(f.all(),after);
 cases++;
}
for(const kind of ["no-intent","empty","duplicate","unsafe-url","wrong-license","wrong-sha","wrong-caption","extra-field","draft","missing-translation","unapproved-replacement"]){
 const f=await fixture(),p=clone(plan);let intent=true;
 if(kind==="no-intent")intent=false;
 if(kind==="empty")p.items=[];
 if(kind==="duplicate")p.items.push(clone(p.items[0]));
 if(kind==="unsafe-url")p.items[0].credit.sourceUrl="https://user:pass@localhost/source";
 if(kind==="wrong-license")p.items[0].credit.licenseUrl="https://fake.example/unauthorized";
 if(kind==="wrong-sha")p.items[0].current.sha256="a".repeat(64);
 if(kind==="wrong-caption")p.items[0].expectedDisclosure.en="Previously edited owner disclosure";
 if(kind==="extra-field")p.items[0].title="attempted body overwrite";
 if(kind==="draft")f.sql.prepare("INSERT INTO "+T.blogDrafts+"(slug,draft_json) VALUES(?,'{}')").run(p.items[0].slug);
 if(kind==="missing-translation")f.sql.prepare("DELETE FROM "+T.translationOverrides+" WHERE resource_id=?").run("page:/news/"+p.items[0].slug+".html");
 if(kind==="unapproved-replacement")p.items[0].replacement={...p.items[1].current,alt:{en:"Approved image alternative",es:"Imagen alternativa aprobada"}};
 const before=f.all(),r=await f.call(p,intent);assert.ok(r.status===409||r.status===401,kind+JSON.stringify(r));assert.deepEqual(f.all(),before);cases++;
}
for(const kind of ["wrong-approval","stale-revision","owner-prior","owner-race","translation-race","r2-version","late-r2","late-row"]){
 const f=await fixture(),p=clone(plan),preview=await f.call(p);assert.equal(preview.status,200,JSON.stringify(preview));const a=apply(p,clone(preview.body.approval));
 let race=false;
 if(kind==="wrong-approval")a.approval.planDigest="0".repeat(64);
 if(kind==="stale-revision")f.sql.exec("UPDATE site_state SET value='73' WHERE key='publish_revision'");
 const slug=p.items.at(-1).slug;
 const ownerEdit=()=>{const row=f.get(slug),post=JSON.parse(row.content_json);post.title+=" owner edited";f.sql.prepare("UPDATE "+T.blogPosts+" SET content_json=? WHERE slug=?").run(JSON.stringify(post),slug)};
 if(kind==="owner-prior")ownerEdit();
 if(kind==="owner-race"){f.opts.before=ownerEdit;race=true;}
 if(kind==="translation-race"){f.opts.before=()=>f.sql.prepare("UPDATE "+T.translationOverrides+" SET translated_json='owner change' WHERE resource_id=?").run("page:/news/"+slug+".html");race=true;}
 if(kind==="r2-version")f.assets.get(p.items[0].current.path.slice(12)).version+="owner change";
 if(kind==="late-r2")f.opts.after=()=>{f.assets.get(p.items[0].current.path.slice(12)).version+="late change"};
 if(kind==="late-row")f.opts.after=ownerEdit;
 const before=f.all(),r=await f.call(a);
 if(kind.startsWith("late-")){assert.equal(r.status,503,kind+JSON.stringify(r));assert.equal(r.body.committed,true);assert.equal(r.body.verified,false);assert.equal(f.rev(),"73");}
 else{assert.equal(r.status,409,kind+JSON.stringify(r));assert.deepEqual(f.get(p.items[0].slug),before[T.blogPosts].find(x=>x.slug===p.items[0].slug));assert.equal(f.rev(),kind==="stale-revision"?"73":"72");if(!race)assert.deepEqual(f.all(),before);}
 cases++;
}
{
 const f=await fixture();const p={...clone(plan),items:[clone(plan.items[0])]};const prior=await f.call(p);assert.equal(prior.status,200,JSON.stringify(prior));assert.equal((await f.call(apply(p,prior.body.approval))).status,200);
 const item=p.items[0],old=JSON.parse(f.get(item.slug).content_json),image=getSource(plan.items[1].slug).bytes;
 const filename="fixture-owner-different-media-image.webp",target={path:"/media/blog/"+filename,sha256:sh(image),alt:{en:"Owner illustration for closure shape",es:"Ilustración del propietario de la forma del cierre"}};
 f.assets.set(filename,{bytes:image,etag:sh(image),version:"fixture-new-image"});
 item.expectedDisclosure=old.imageDisclosure;item.replacement=target;item.credit={...item.credit,title:"Fixture owner reference",author:"Fixture owner",sourceUrl:"https://owner.example.org/illustration.jpg",license:"Owner-authorized",licenseUrl:null,fit:"approved"};
 const preview=await f.call(p);assert.equal(preview.status,200,JSON.stringify(preview));const r=await f.call(apply(p,preview.body.approval));assert.equal(r.status,200,JSON.stringify(r));assert.equal(f.rev(),"74");
 const after=JSON.parse(f.get(item.slug).content_json);assert.equal(after.cover,target.path);assert.equal(after.image,target.path);assert.equal(after.editorial.cover,target.path);assert.equal(after.editorial.image,target.path);assert.deepEqual(after.alt,target.alt);assert.deepEqual(after.editorial.alt,target.alt);assert.equal(after.altEs,target.alt.es);assert.deepEqual(protectedFields(old),protectedFields(after));assert.equal(after.evidenceSources.filter(r=>r.reviewedMedia).length,1);assert.equal(f.assets.has(item.current.path.slice(12)),true);cases++;
}
{
 const f=await fixture(false),item=clone(plan.items[1]),r=getSource(item.slug),base={mode:"leya-mould",posts:[{slug:r.slug,post:r.post,publishedAt:r.post.publishedAt}],translations:[r.translation]};
 const missing=await f.call(base);assert.equal(missing.status,409,JSON.stringify(missing));assert.equal(f.get(r.slug),undefined);assert.equal(f.rev(),"72");
 base.posts[0].mediaReview={...item,credit:{...item.credit,fit:"pending"}};
 assert.equal((await f.call(base)).status,409);assert.equal(f.get(r.slug),undefined);
 base.posts[0].mediaReview=item;
 const done=await f.call(base);assert.equal(done.status,200,JSON.stringify(done));assert.equal(f.rev(),"73");assert.equal((await f.call(base)).status,200);assert.equal(f.rev(),"73");
 const content=JSON.parse(f.get(r.slug).content_json);assert.deepEqual(protectedFields(content),protectedFields(r.post));cases++;
}
console.log("LEYA_REVIEWED_MEDIA_CAS_PASS",cases,"cases; actual source 6, owner/CAS/revision/translation/r2 races, no network, no R2 writes");
let protections=0;
async function credited(){
 const f=await fixture(),p=await f.call(plan);assert.equal(p.status,200);
 assert.equal((await f.call(apply(plan,p.body.approval))).status,200);
 f.opts.calls=0;f.opts.allowR2=true;return f;
}
async function http(f,handler,url,method,value,auth=true){
 const request=new Request("https://test.invalid"+url,{method,
  headers:auth?{authorization:"Bearer offline-only","x-xuyi-publish-intent":"explicit-owner-approval"}:{},
  ...value!==undefined?{body:value instanceof FormData?value:JSON.stringify(value)}:{}});
 const response=await handler({env:{LEYA_DB:f.db,LEYA_ASSETS:f.bucket,ADMIN_TOKEN:"offline-only"},request});
 return {status:response.status,body:await response.json()};
}
const first=plan.items[0], firstPath=first.current.path, file=firstPath.slice(12), good=getSource(first.slug).bytes, other=source.find(r=>r.slug!==first.slug).bytes;
const encoded=(path,bytes)=>({path,contentType:"image/webp",contentBase64:bytes.toString("base64")});
const unreviewedPath="/media/blog/fixture-unused-unreviewed-file.webp";
for(const handler of [replaceBlog,batchBlog]){
 const f=await credited(),r=await http(f,handler,"/api/admin/"+(handler===replaceBlog?"blog-media-replace":"blog-media-batch"),"POST",{replaceExisting:true,media:[encoded(unreviewedPath,other),encoded(firstPath,other)]});
 assert.equal(r.status,409,JSON.stringify(r));assert.deepEqual(f.opts.writes,[]);assert.equal(f.rev(),"73");protections++;
 const identical=await http(f,handler,"/api/admin/"+(handler===replaceBlog?"blog-media-replace":"blog-media-batch"),"POST",{replaceExisting:true,media:[encoded(firstPath,good)]});
 assert.equal(identical.status,200,JSON.stringify(identical));assert.equal(sh(f.assets.get(file).bytes),first.current.sha256);
 assert.equal((await http(f,handler,"/api/admin/"+(handler===replaceBlog?"blog-media-replace":"blog-media-batch"),"POST",{media:[encoded(unreviewedPath,other)]})).status,200);
 protections++;
}
{
 const f=await credited(),url="/api/admin/media-replace?kind=blog&filename="+file;
 const form=new FormData();form.set("image",new File([other],"different.webp",{type:"image/webp"}));form.set("confirm","same-subject");form.set("etag",f.assets.get(file).etag);
 const r=await http(f,replaceMedia,url,"PUT",form);assert.equal(r.status,409,JSON.stringify(r));assert.deepEqual(f.opts.writes,[]);assert.equal(f.rev(),"73");protections++;
 const version="1760000000000-"+"a".repeat(32);f.assets.set("site-image-versions/blog/"+file+"/"+version,{bytes:other,etag:sh(other),version:"old-backup"});
 const restore=await http(f,restoreMedia,url,"POST",{action:"restore",confirm:"restore",version,etag:f.assets.get(file).etag});
 assert.equal(restore.status,409,JSON.stringify(restore));assert.deepEqual(f.opts.writes,[]);assert.equal(f.rev(),"73");protections++;
 // A genuinely unreviewed Blog image still uses the existing backup/version path.
 const oldFile=unreviewedPath.slice(12);f.assets.set(oldFile,{bytes:other,etag:sh(other),version:"legacy"});
 const oldForm=new FormData();oldForm.set("image",new File([good],"same-subject.webp",{type:"image/webp"}));oldForm.set("confirm","same-subject");oldForm.set("etag",sh(other));
 const old=await http(f,replaceMedia,"/api/admin/media-replace?kind=blog&filename="+oldFile,"PUT",oldForm);
 assert.equal(old.status,200,JSON.stringify(old));assert.equal(f.rev(),"74");assert.equal(sh(f.assets.get(oldFile).bytes),sh(good));protections++;
}
{
 const f=await credited(),scope="/api/build-snapshot?reviewedMediaSince=";
 const denied=await http(f,snapshotGet,scope+"72","GET",undefined,false);assert.equal(denied.status,401);assert.equal(f.opts.calls,0);protections++;
 const bad=await http(f,snapshotGet,scope+"abc","GET");assert.equal(bad.status,400);assert.equal(f.opts.calls,0);
 const newer=await http(f,snapshotGet,scope+"72","GET");assert.equal(newer.status,200,JSON.stringify(newer));
 assert.equal(newer.body.reviewedMediaAudit.since,72);assert.equal(newer.body.reviewedMediaAudit.publishRevision,73);assert.equal(newer.body.reviewedMediaAudit.rows.length,6);assert.equal(f.opts.calls,6);
 assert.deepEqual(newer.body.reviewedMediaAudit.rows.map(r=>r.sha256).sort(),plan.items.map(r=>r.current.sha256).sort());protections++;
 const historical=await http(f,snapshotGet,scope+"73","GET");assert.equal(historical.status,200,JSON.stringify(historical));assert.deepEqual(historical.body.reviewedMediaAudit.rows,[]);assert.equal(f.opts.calls,6);protections++;
 // No guessing or trusting HEAD when the actual current bytes differ.
 f.assets.get(file).bytes=other;
 const stale=await http(f,snapshotGet,scope+"72","GET");assert.equal(stale.status,503,JSON.stringify(stale));assert.equal(f.rev(),"73");protections++;
 const ordinary=await http(f,snapshotGet,"/api/build-snapshot","GET");assert.equal(ordinary.status,200);assert.equal(ordinary.body.reviewedMediaAudit,undefined);protections++;
 const future=await http(f,snapshotGet,scope+"74","GET");assert.equal(future.status,503,JSON.stringify(future));protections++;
 f.assets.get(file).bytes=good;
 const buildRequest=new Request("https://test.invalid"+scope+"72",{headers:{authorization:"Bearer offline-build-only"}});
 const buildRead=await snapshotGet({request:buildRequest,env:{LEYA_DB:f.db,LEYA_ASSETS:f.bucket,LEYA_PUBLISH_TOKEN:"offline-build-only"}});
 assert.equal(buildRead.status,200);assert.equal((await buildRead.json()).reviewedMediaAudit.rows.length,6);protections++;
}
for(const target of ["machine","unknown","missing"]){
 const f=await fixture(false),item=clone(plan.items[1]),r=getSource(item.slug),p=clone(r.post);
 if(target==="machine")p.category="machine";
 if(target==="unknown")p.category="other";
 if(target==="missing")delete p.category;
 const attempt=await f.call({mode:"leya-mould",posts:[{slug:p.slug,post:p,publishedAt:r.publishedAt}],translations:[r.translation]});
 assert.equal(attempt.status,409,JSON.stringify(attempt));assert.equal(f.get(p.slug),undefined);assert.equal(f.rev(),"72");protections++;
}
console.log("LEYA_REVIEWED_MEDIA_V2_PROTECTIONS_PASS",protections,"cases; checked existing R2 writes, restore, new review snapshot auth/hash and category bypasses (in-memory only)");
const badCategories=[" machine ","machine ","MACHINE","Machine","machines","cap-machine","bottle-cap-machine","capabilities"," news ","NEWS","",null];
let newCategoryNegatives=0;
for(const field of ["top","editorial"]){
 for(const invalid of badCategories){
  const f=await fixture(false),r=getSource(plan.items[1].slug),p=clone(r.post);
  // A machine-shaped reviewed payload must not be published through a
  // noncanonical spelling and thereby bypass the News review on snapshot.
  p.category="machine";p.editorial.category="machine";
  if(field==="top")p.category=invalid;else p.editorial.category=invalid;
  const attempt=await f.call({mode:"leya-mould",posts:[{slug:p.slug,post:p,publishedAt:r.publishedAt}],translations:[r.translation]});
  assert.ok(attempt.status===409||attempt.status===500,field+JSON.stringify(invalid)+JSON.stringify(attempt));
  assert.equal(f.get(p.slug),undefined);assert.equal(f.rev(),"72");newCategoryNegatives++;
 }
}
for(const wrapper of ["post","content","content_json_object","content_json","content_json_nested_post"]){
 const f=await fixture(false),r=getSource(plan.items[1].slug),p=clone(r.post);
 p.category=p.editorial.category="machine";
 if(wrapper==="content_json")p.content_json=JSON.stringify({category:"news"});
 else if(wrapper==="content_json_nested_post")p.content_json=JSON.stringify({post:{category:"news"}});
 else if(wrapper==="content_json_object")p.content_json={category:"news"};
 else p[wrapper]={category:"news"};
 const attempt=await f.call({mode:"leya-mould",posts:[{slug:p.slug,post:p,publishedAt:r.publishedAt}],translations:[r.translation]});
 assert.equal(attempt.status,409,wrapper+JSON.stringify(attempt));assert.equal(f.get(p.slug),undefined);assert.equal(f.rev(),"72");newCategoryNegatives++;
}
const canonical=await fixture(false),machineSource=getSource(plan.items[1].slug),machine=clone(machineSource.post);
machine.category=machine.editorial.category="machine";
const accepted=await canonical.call({mode:"leya-mould",posts:[{slug:machine.slug,post:machine,publishedAt:machineSource.publishedAt}],translations:[machineSource.translation]});
assert.equal(accepted.status,200,JSON.stringify(accepted));
const actualMachine=await http(canonical,snapshotGet,"/api/build-snapshot","GET");
assert.equal(actualMachine.status,200,JSON.stringify(actualMachine));assert.deepEqual(actualMachine.body.pageFields.filter(x=>x.fields?.slug===machine.slug).map(x=>x.route),["/Bottle-Cap-Machine/"+machine.slug+".html"]);
console.log("LEYA_CANONICAL_REVIEWED_CATEGORY_NEGATIVES_PASS",newCategoryNegatives,"actual endpoint negatives plus exact machine native route");
