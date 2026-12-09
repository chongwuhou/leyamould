import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import * as pages from "../../functions/api/admin/pages.js";
import * as site from "../../functions/api/admin/site-config.js";
import * as security from "../../functions/api/admin/security.js";
import {TABLES} from "../../functions/_shared/table-names.js";
import {verifyAdminPassword} from "../../functions/_shared/admin-security.js";

const product="/product/5-Gallon-Water-Cap-Mould.html";
const actions={
  pages:[pages,"pages",v=>({action:"save_pages",pages:[{route:product,label:v,seoTitle:v,metaDescription:v,robots:"index,follow"}]})],
  redirects:[site,"site-config",v=>({action:"save_redirects",redirects:[{sourcePath:"/old-owner-path",targetPath:"/"+v,statusCode:302}]})],
  navigation:[site,"site-config",v=>({action:"save_navigation",navigation:[{id:"home",label:v,url:"/",translations:{es:v}}]})],
  path:[security,"security",v=>({action:"save_path",adminPath:v})],
};
const password="offline-test-passphrase",newPass={action:"set_password",password,confirmPassword:password};
function fixture(){
  const sql=new DatabaseSync(":memory:"), hooks={}, batches=[];
  sql.exec("CREATE TABLE site_state(key TEXT PRIMARY KEY,value TEXT NOT NULL DEFAULT '',updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)");
  function prepared(q,args=[]){return {
    bind(...v){return prepared(q,v);},async first(){return sql.prepare(q).get(...args)??null;},
    async all(){return {results:sql.prepare(q).all(...args)};},
    async run(){if (hooks.beforeRun && q.includes("admin_security_config") && q.includes("INSERT")){const h=hooks.beforeRun;delete hooks.beforeRun;await h();}return {meta:sql.prepare(q).run(...args)};},
    execute(){const st=sql.prepare(q);return st.columns().length?{results:st.all(...args)}:{meta:st.run(...args)};},q
  };}
  const db={prepare:prepared,async batch(stmts){
    if(hooks.beforeBatch){const h=hooks.beforeBatch;delete hooks.beforeBatch;await h();}
    batches.push(stmts.map(x=>x.q));
    sql.exec("BEGIN");let res;
    try{res=stmts.map(s=>s.execute());sql.exec("COMMIT");}catch(e){sql.exec("ROLLBACK");throw e;}
    if(hooks.afterCommit && stmts.some(s=>s.q.includes("'publish_revision'"))){
      const h=hooks.afterCommit;delete hooks.afterCommit;await h();
    }
    return res;
  }};
  const put=(k,v)=>sql.prepare("INSERT INTO site_state(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value").run(k,v);
  const get=k=>sql.prepare("SELECT value FROM site_state WHERE key=?").get(k)?.value;
  const raw=async(module,name,data,token="offline")=>{
    const method=data?"POST":"GET",headers={"content-type":"application/json"};if(token)headers.authorization="Bearer "+token;
    const req=new Request("https://unit.invalid/api/admin/"+name,{method,headers,...(data?{body:JSON.stringify(data)}:{})});
    const r=await module["onRequest"+(data?"Post":"Get")]({request:req,env:{ADMIN_TOKEN:"offline",LEYA_DB:db}});
    return {status:r.status,json:await r.json()};
  };
  const call=(key,v,token)=>{const [mod,name,payload]=actions[key];return raw(mod,name,payload(v),token);};
  return {sql,hooks,batches,db,put,get,raw,call};
}
async function seeded(){
  const f=fixture();for(const [key] of Object.entries(actions))assert.equal((await f.call(key,"old-owner")).status,200);
  // A newly registered product gets a dedicated SEO row only on a later update.
  assert.equal((await f.call("pages","prior-title")).status,200);
  f.put("publish_revision","10");f.put("publish_requested_at","old-time");f.put("publish_request_reason","owner-reason");
  f.batches.length=0;return f;
}
function snapshot(f){const all=t=>f.sql.prepare("SELECT * FROM "+t+" ORDER BY 1").all();return {pages:all("site_pages"),seo:all(TABLES.productSeo),redirects:all("site_redirects"),nav:all("site_navigation"),state:all("site_state")};}
const fields=(o,names)=>assert.deepEqual(Object.keys(o).sort(),names.split(" ").sort());
const responseFields={pages:"saved count revision requestedAt",redirects:"saved kind count revision requestedAt",navigation:"saved kind count revision requestedAt",path:"saved adminPath adminUrl publishQueued revision requestedAt"};
for(const key of Object.keys(actions)){
  const f=await seeded();
  try{
    // An unrelated writer commits immediately after this request's tx, before
    // JS receives its result. The receipt must describe this request, not it.
    f.hooks.afterCommit=()=>{f.put("publish_revision","12");f.put("publish_requested_at","other-time");};
    const r=await f.call(key,"new-owner");assert.equal(r.status,200,key);fields(r.json,responseFields[key]);
    assert.equal(r.json.revision,11,"receipt for "+key);assert.match(r.json.requestedAt,/^\d{4}-/);
    assert.equal(f.get("publish_revision"),"12");assert.equal(f.get("publish_requested_at"),"other-time");
    assert.equal(f.batches.length,1,"all writes must share one batch: "+key);
    if(key==="pages")assert.equal(f.sql.prepare("SELECT seo_title FROM "+TABLES.productSeo).get().seo_title,"new-owner");
    if(key==="path")assert.equal(f.get("publish_request_reason"),"admin-path-changed");
    if(key==="redirects"||key==="navigation")assert.equal(r.json.kind,key);
  }finally{f.sql.close();}
  for(const fail of ["invalid","ceiling","late"]){
    const f=await seeded();
    try{
      if(fail==="invalid")f.put("publish_revision","10bad");
      if(fail==="ceiling")f.put("publish_revision","9007199254740991");
      if(fail==="late")f.sql.exec("CREATE TRIGGER fail_time BEFORE UPDATE ON site_state WHEN OLD.key='publish_requested_at' BEGIN SELECT RAISE(ABORT,'fixture timestamp rejected'); END");
      const before=snapshot(f),r=await f.call(key,"uncommitted");assert.equal(r.status,400,key+": "+fail);fields(r.json,"error");
      assert.deepEqual(snapshot(f),before,key+": "+fail);
    }finally{f.sql.close();}
  }
}
for(const initial of [undefined,"0"]){
 const f=fixture();try{
   if(initial!==undefined)f.put("publish_revision",initial);
   const r=await f.call("navigation","first");assert.equal(r.status,200);assert.equal(r.json.revision,1);assert.equal(r.json.requestedAt,f.get("publish_requested_at"));
 }finally{f.sql.close();}
}
{
 const f=await seeded();try{
   const before=snapshot(f);for(const [key,[mod,name]] of Object.entries(actions)){
     assert.equal((await f.call(key,"forbidden","")).status,401);assert.equal((await f.raw(mod,name,null,"")).status,401);
     assert.equal((await f.raw(mod,name,null)).status,200);assert.equal((await f.raw(mod,name,{action:"unknown"})).status,400);
   }
   assert.deepEqual(snapshot(f),before);
   const same=await f.call("path","old-owner");fields(same.json,"saved unchanged adminPath adminUrl");assert.equal(same.json.unchanged,true);
   const pw=await f.raw(security,"security",newPass);assert.equal(pw.status,200);fields(pw.json,"saved passwordConfigured passwordUpdatedAt sessionsInvalidated");
   assert.equal(f.get("publish_revision"),"10");assert.equal(f.get("publish_requested_at"),"old-time");assert.equal(f.get("publish_request_reason"),"owner-reason");
 }finally{f.sql.close();}
}
// Real password handler interleaved with real path handler in both orders.
// Assert the password still verifies, the published path is retained, unknown
// settings survive, and neither route sends credential data to the caller.
for(const order of ["password-first","path-first"]){
 const f=await seeded();try{
   const cfg=JSON.parse(f.get("admin_security_config"));cfg.ownerExtension="retain";f.put("admin_security_config",JSON.stringify(cfg));
   let pw,change;
   if(order==="password-first"){
     f.hooks.beforeBatch=async()=>{pw=await f.raw(security,"security",newPass);};
     change=await f.call("path","safe-panel");
   }else{
     f.hooks.beforeRun=async()=>{change=await f.call("path","safe-panel");};
     pw=await f.raw(security,"security",newPass);
   }
   assert.equal(pw.status,200);assert.equal(change.status,200);
   fields(change.json,responseFields.path);fields(pw.json,"saved passwordConfigured passwordUpdatedAt sessionsInvalidated");
   const stored=JSON.parse(f.get("admin_security_config"));assert.equal(stored.adminPath,"safe-panel");assert.equal(stored.ownerExtension,"retain");
   assert.ok(await verifyAdminPassword(password,stored.password));assert.equal(stored.passwordUpdatedAt,pw.json.passwordUpdatedAt);
   const get=await f.raw(security,"security",null);for(const response of [pw,change,get])for(const secret of [password,stored.password.hash,stored.password.salt])assert.ok(!JSON.stringify(response).includes(secret));
   assert.equal(f.get("publish_revision"),"11");assert.equal(f.get("publish_request_reason"),"admin-path-changed");
 }finally{f.sql.close();}
}
for(const bad of ["broken JSON","[]","null","42"]){
 const f=await seeded();try{
   f.put("admin_security_config",bad);const before=snapshot(f);
   for(const value of ["admin","new-path"])assert.equal((await f.call("path",value)).status,400);
   assert.equal((await f.raw(security,"security",newPass)).status,400);assert.deepEqual(snapshot(f),before);
 }finally{f.sql.close();}
}
{
 const f=await seeded();try{
   for(const setting of ["not-json",JSON.stringify({languages:[{enabled:true,pathPrefix:"owner-locale"}]})]){
     f.put("language_config",setting);const before=snapshot(f);assert.equal((await f.call("path","owner-locale")).status,400);assert.deepEqual(snapshot(f),before);
   }
 }finally{f.sql.close();}
}
console.log("LEYA_ADMIN_PUBLISH_WRITERS_OK pages/product SEO, redirects, navigation, path, receipts, bad/late rollback, auth, password interleavings");
