import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {registerHooks} from "node:module";
registerHooks({resolve(s,c,next){const r=next(s,c);return s.endsWith(".json")?{...r,importAttributes:{type:"json"}}:r}});
const {applyReviewedLegacy}=await import("../../functions/_shared/reviewed-legacy-editorial.js");
const {bodyOf,digest}=await import("../../functions/_shared/legacy-editorial-contract.js");
const {onRequestPost}=await import("../../functions/api/admin/blog-batch.js");
const {ensureBlogSchema}=await import("../../functions/_shared/blog-repository.js");
const {TABLES:T}=await import("../../functions/_shared/table-names.js");
const pair=f=>Object.fromEntries(["en","es"].map(l=>[l,f(l)])),list=(n,f)=>Array.from({length:n},(_,i)=>f(i));
const content=(slug,tag)=>({
 intro:pair(l=>tag+l+slug),cta:pair(l=>tag+l+"inquiry"),sections:pair(l=>list(7,i=>({heading:slug+l+i,paragraph:tag+slug+l+i}))),
 checklist:pair(l=>list(10,i=>"check"+l+i)),matrix:{headers:pair(l=>["owner","evidence",l+"rule"]),rows:[pair(l=>["yes","no",l])]},faqs:pair(l=>list(4,i=>({question:slug+l+i,answer:tag+slug+l+i})))
});
const sources=[{url:"https://www.iso.org/standard/fixture.html",label:pair(l=>"name "+l),boundary:pair(l=>"scope "+l)}];
async function fixture(){
 const sql=new DatabaseSync(":memory:"), opts={};
 function prepare(q,args=[]){return {bind(...a){return prepare(q,a)},async all(){return {results:sql.prepare(q).all(...args)}},async first(){return sql.prepare(q).get(...args)??null},async run(){return {meta:sql.prepare(q).run(...args)}},execute(){const st=sql.prepare(q);return st.columns().length?{results:st.all(...args)}:{meta:st.run(...args)}}}}
 const db={prepare,async batch(stmts){opts.before?.();opts.before=null;sql.exec("BEGIN");try{const v=stmts.map(s=>s.execute());sql.exec("COMMIT");return v}catch(e){sql.exec("ROLLBACK");throw e}}};
 await ensureBlogSchema(db);sql.exec("CREATE TABLE site_state(key TEXT PRIMARY KEY,value TEXT NOT NULL,updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);INSERT INTO site_state(key,value) VALUES('publish_revision','55')");
 const approved={},items=[], get=s=>sql.prepare("SELECT * FROM "+T.blogPosts+" WHERE slug=?").get(s), revision=()=>sql.prepare("SELECT value FROM site_state WHERE key='publish_revision'").get().value;
 for(let i=0;i<24;i++){
  const slug="topic-"+i, body=content(slug,"new"),old=content(slug,"old");
  const original={slug,category:"news",seoTitle:"retained owner SEO",cover:"/media/blog/site.webp",editorial:{...old,lastReviewed:i===0?"2026-12-06":"2026-11-24",products:[1,2,3],related:[3,4,5],evidenceSources:["Owner source"]}};
  sql.prepare("INSERT INTO "+T.blogPosts+"(slug,status,content_json,published_at,updated_at) VALUES(?,'published',?,'2025-01-01','2025-02-02')").run(slug,JSON.stringify(original));
  items.push({slug,body,sources,expected:await digest({...original,slug,status:"published",published_at:"2025-01-01",updated_at:"2025-02-02"})});
  approved[slug]={baseline:await digest(old),reviewed:await digest({body,sources})};
 }
 sql.prepare("INSERT INTO "+T.blogPosts+"(slug,status,content_json) VALUES('unrelated','published','{}')").run();
 return {sql,db,items,approved,get,revision,opts};
}
{
 const f=await fixture();const r=await onRequestPost({request:new Request("https://example.invalid/api/admin/blog-batch",{method:"POST",headers:{authorization:"Bearer local-admin"},body:JSON.stringify({mode:"reviewed-legacy24-v1",items:[]})}),env:{LEYA_DB:f.db,ADMIN_TOKEN:"local-admin"}});
 assert.equal(r.status,409,"real handler rejects incomplete approved release");assert.equal(f.revision(),"55");
}
{
 const f=await fixture();const r=await applyReviewedLegacy(f.db,f.items,f.approved);
 assert.equal(r.changed,24);assert.equal(r.publishRevision,56);
 for(const entry of f.items){
  const row=f.get(entry.slug),p=JSON.parse(row.content_json);
  assert.equal(row.published_at,"2025-01-01");assert.equal(p.editorial.lastReviewed,entry.slug==="topic-0"?"2026-12-06":"2026-12-09");assert.equal(p.seoTitle,"retained owner SEO");assert.equal(p.cover,"/media/blog/site.webp");assert.deepEqual(p.editorial.related,[3,4,5]);assert.deepEqual(p.editorial.evidenceSources,["Owner source",...sources]);assert.deepEqual(bodyOf(p.editorial),entry.body);
  entry.expected=await digest({...p,slug:entry.slug,status:row.status,published_at:row.published_at,updated_at:row.updated_at});
 }
 assert.equal(f.get("unrelated").content_json,"{}");
 assert.equal((await applyReviewedLegacy(f.db,f.items,f.approved)).changed,0);assert.equal(f.revision(),"56");
}
for(const mode of ["owner-change","late-failure","rogue-source","unapproved-body","intervening-edit"]){
 const f=await fixture();
 const edit=()=>f.sql.prepare("UPDATE "+T.blogPosts+" SET content_json=? WHERE slug='topic-23'").run('{"owner":"edited"}');
 if(mode==="owner-change")edit();if(mode==="intervening-edit")f.opts.before=edit;
 if(mode==="late-failure")f.sql.exec("UPDATE site_state SET value='bad' WHERE key='publish_revision'");
 if(mode==="rogue-source"){const v=f.items[23];v.sources=[{...sources[0],url:"https://www.iso.org.example.net/run"}];f.approved[v.slug].reviewed=await digest({body:v.body,sources:v.sources});}
 if(mode==="unapproved-body")f.items[23].body.cta.en="unapproved";
 const old=f.get("topic-0").content_json;
 await assert.rejects(applyReviewedLegacy(f.db,f.items,f.approved));
 assert.equal(f.get("topic-0").content_json,old);assert.equal(f.revision(),mode==="late-failure"?"bad":"55");
 if(mode.endsWith("edit")||mode==="owner-change")assert.equal(f.get("topic-23").content_json,'{"owner":"edited"}');
}
// New approval branch is digest-only. Each existing slug must match all six
// fields of one explicitly pinned source; mutated owner copy is never normalized.
{
 const {readFileSync}=await import("node:fs");
 const {classify,SEED_PROFILE,trustedOldProfile}=await import("../../functions/_shared/legacy-editorial-contract.js");
 const read=name=>JSON.parse(readFileSync(new URL("../../"+name,import.meta.url),"utf8").replace(/^\uFEFF/,""));
 const base="content_batches/reviewed-legacy24/", approved=read(base+"approved-digests.json");
 const edits=Object.assign({},...["01-08","09-16","17-24"].map(g=>read(base+"articles-"+g+".json")));
 const refs=read(base+"evidence-additions.json");
 const tail="Record the decision in the project file, link it to the drawing revision and name the person responsible for confirmation. If the evidence is not available yet, keep the item open and schedule it for the trial review instead of turning an assumption into a specification. This small discipline keeps a later quotation or change request auditable.";
 const pinned={};
 for(const item of read("data/mould-news-editorial.json").items){
  const seed=structuredClone(item), slug=item.slug;
  for(const row of seed.sections.en)row.paragraph+=tail;
  const source={status:"published",editorial:seed};
  pinned[slug]=await digest(bodyOf(seed));
  assert.equal(trustedOldProfile(pinned[slug],approved[slug]),SEED_PROFILE);
  assert.equal(await classify(source,approved[slug],edits[slug],refs[slug]),"ready");
  seed.sections.es[0].paragraph+=" ";
  assert.equal(await classify(source,approved[slug],edits[slug],refs[slug]),"owner-conflict");
 }
 assert.equal(await digest(pinned),"1cf16ccb57d494488648b1bd281c7de0fc98cc9c06eb62ec464f26e4fe1f3c8a");
}
console.log("LEYA_LEGACY24_ATOMIC_SOURCE_CONTRACT_OK");
