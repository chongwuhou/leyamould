import assert from "node:assert/strict";
import { registerHooks } from "node:module";
import { DatabaseSync } from "node:sqlite";
registerHooks({resolve(s,c,next){const r=next(s,c);return s.endsWith(".json")?{...r,importAttributes:{type:"json"}}:r;}});
const {onRequestGet}=await import("../../functions/api/build-snapshot.js");
const {TABLES}=await import("../../functions/_shared/table-names.js");
const testToken="offline-fixture";
async function snapshot({revision="0",blog,product,draft=false,slug="trial-report",model="medical-cap-mould"}={}){
  const sqlite=new DatabaseSync(":memory:");
  try{
    sqlite.exec(`CREATE TABLE site_state(key TEXT PRIMARY KEY,value TEXT);
      CREATE TABLE ${TABLES.blogPosts}(slug,status,content_json,updated_at,published_at);
      CREATE TABLE ${TABLES.productContent}(model,content_json,publication_status);`);
    if(revision!==null)sqlite.prepare("INSERT INTO site_state VALUES ('publish_revision',?)").run(revision);
    if(blog!==undefined)sqlite.prepare(`INSERT INTO ${TABLES.blogPosts} VALUES (?,?,?,'','')`).run(slug,draft?"draft":"published",blog);
    if(product!==undefined)sqlite.prepare(`INSERT INTO ${TABLES.productContent} VALUES (?,?,?)`).run(model,product,draft?"draft":"published");
    sqlite.exec("PRAGMA query_only=ON");
    const db={prepare(sql){return {async all(){return {results:sqlite.prepare(sql).all()};}};}};
    const request=new Request("https://fixture.invalid/api/build-snapshot",{headers:{authorization:"Bearer "+testToken}});
    const response=await onRequestGet({request,env:{LEYA_PUBLISH_TOKEN:testToken,LEYA_DB:db}});
    return {status:response.status,data:await response.json()};
  }finally{sqlite.close();}
}
const empty=await snapshot();
assert.equal(empty.status,200);assert.equal(empty.data.publishRevision,0);assert.deepEqual(empty.data.products,[]);assert.deepEqual(empty.data.blogPosts,[]);
const ok=await snapshot({revision:"55",blog:'{"title":"Approved bilingual trial","unknownField":17}',product:'{"category":{"owner":"original"}}'});
assert.equal(ok.status,200);assert.equal(ok.data.blogPosts[0].unknownField,17);assert.equal(ok.data.products[0].structured.owner,"original");
assert.equal((await snapshot({draft:true,blog:"broken",product:"broken"})).status,200);
for(const [label,opts] of [
  ...[null,""," ","n/a","1.5","-1","9007199254740992"].map(revision=>["revision "+JSON.stringify(revision),{revision}]),
  ...["owner-private-invalid-json","null","[]","false",JSON.stringify({body:"x".repeat(100001)})].map(blog=>["published article",{blog}]),
  ...["owner-private-invalid-json","null","[]","false"].map(product=>["published product",{product}]),
]){
  const r=await snapshot(opts);assert.equal(r.status,503,label);assert.deepEqual(r.data,{error:"LEYA build snapshot unavailable"});
}
console.log("LEYA_SNAPSHOT_INTEGRITY_PASS");
