import assert from "node:assert/strict";
import { DatabaseSync } from "node:sqlite";
import { registerHooks } from "node:module";
registerHooks({resolve(specifier,ctx,next){const r=next(specifier,ctx);return specifier.endsWith(".json")?{...r,importAttributes:{type:"json"}}:r;}});
const {onRequestPost}=await import("../../functions/api/admin/translations.js");
const {autoTranslateQueuedBlogJobs}=await import("../../functions/_shared/translation-jobs.js");
const {ensureTranslationSchema}=await import("../../functions/_shared/translation-schema.js");
const {ensureBlogSchema}=await import("../../functions/_shared/blog-repository.js");
const {blogCard}=await import("../../functions/_shared/blog-cards.js");
const {TABLES:T}=await import("../../functions/_shared/table-names.js");

const slug="fixture-article",rid="page:/blog/"+slug+"/",idx="page:/blog/",locale="es",rawOld='{"old":true}';
const ownerIndex='{"owner":"intervening edit"}';
const post={slug,title:"Original article title for a buyer",description:"A reviewed original description that is long enough.",cover:"/assets/fixture.webp"};
const payload={...post,title:"Revised article title for a buyer",mainHtml:"<main>"+"Texto del comprador. ".repeat(70)+"</main>"};
const index=JSON.stringify({mainHtml:'<section><div><div class="blog-listing__grid">'+blogCard(post)+'</div></div></section>'});
async function fixture({status="review",review=false}={}) {
  const sql=new DatabaseSync(":memory:");
  const opts={beforeBatch:null,beforeClaim:null};
  const batches=[];
  function prepared(q,args=[]){return {
    bind(...values){return prepared(q,values);},
    async first(){if(opts.beforeClaim && q.includes("RETURNING *")){const fn=opts.beforeClaim;opts.beforeClaim=null;fn();}return sql.prepare(q).get(...args)??null;},
    async all(){return {results:sql.prepare(q).all(...args)};},
    async run(){return {meta:sql.prepare(q).run(...args)};},
    execute(){const st=sql.prepare(q);return st.columns().length?{results:st.all(...args)}:{meta:st.run(...args)};},
    q
  };}
  const db={prepare:prepared,async batch(stmts){
    if(opts.beforeBatch){const fn=opts.beforeBatch;opts.beforeBatch=null;fn();}
    batches.push(stmts.map(s=>s.q));sql.exec("BEGIN");
    try{const res=stmts.map(s=>s.execute());sql.exec("COMMIT");return res;}
    catch(error){sql.exec("ROLLBACK");throw new Error("D1_ERROR: "+error.message+": SQLITE_ERROR",{cause:error});}
  }};
  await ensureTranslationSchema(db);await ensureBlogSchema(db);
  sql.exec("CREATE TABLE site_state(key TEXT PRIMARY KEY,value TEXT NOT NULL,updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)");
  const put=sql.prepare("INSERT INTO site_state(key,value) VALUES(?,?)");put.run("publish_revision","10");put.run("publish_requested_at","original-time");
  put.run("translation_config",JSON.stringify({provider:"openai-compatible",endpoint:"https://fixture.invalid/translate",model:"mock",autoTranslate:true,requireHumanReview:review}));
  sql.prepare("INSERT INTO "+T.blogPosts+"(slug,status,content_json) VALUES(?,?,?)").run(slug,"published",JSON.stringify(post));
  const insert=sql.prepare("INSERT INTO "+T.translationOverrides+"(resource_id,locale,translated_json) VALUES(?,?,?)");
  insert.run(rid,locale,rawOld);insert.run(idx,locale,index);
  sql.prepare("INSERT INTO "+T.translationJobs+"(id,resource_type,resource_id,source_locale,target_locale,source_hash,translated_json,status,updated_at) VALUES(?,?,?,?,?,?,?,?,?)").run("j","blog",rid,"en",locale,"hash-1",rawOld,status,"original-date");
  const env={LEYA_DB:db,ADMIN_TOKEN:"offline-admin",TRANSLATION_API_KEY:"offline-fake"};
  const detail=(id)=>sql.prepare("SELECT translated_json FROM "+T.translationOverrides+" WHERE resource_id=? AND locale=?").get(id,locale)?.translated_json;
  const job=()=>sql.prepare("SELECT * FROM "+T.translationJobs+" WHERE id='j'").get();
  const state=()=>sql.prepare("SELECT value FROM site_state WHERE key IN ('publish_revision','publish_requested_at') ORDER BY key").all().map(r=>r.value);
  const call=async (action,translated=payload)=>{const r=await onRequestPost({env,request:new Request("https://fixture.invalid/api/admin/translations",{method:"POST",headers:{authorization:"Bearer offline-admin","content-type":"application/json"},body:JSON.stringify({action,id:"j",translated})})});return {http:r.status,...await r.json()};};
  return {sql,env,db,opts,batches,detail,job,state,call};
}
const nativeFetch=globalThis.fetch;
const provider=()=>{globalThis.fetch=async url=>{assert.equal(url,"https://fixture.invalid/translate");return Response.json({choices:[{message:{content:JSON.stringify(payload)}}]});};};
const original=fx=>{assert.equal(fx.detail(rid),rawOld);assert.deepEqual(fx.state(),["original-time","10"]);};
try {
  for(const mode of ["index-edit","index-delete","job-status","job-payload","job-delete","job-source","job-review-date"]){
    const f=await fixture();
    try{
      f.opts.beforeBatch=()=>{
        if(mode==="index-edit")f.sql.prepare("UPDATE "+T.translationOverrides+" SET translated_json=? WHERE resource_id=?").run(ownerIndex,idx);
        if(mode==="index-delete")f.sql.prepare("DELETE FROM "+T.translationOverrides+" WHERE resource_id=?").run(idx);
        if(mode==="job-status")f.sql.exec("UPDATE "+T.translationJobs+" SET status='stale'");
        if(mode==="job-payload")f.sql.exec("UPDATE "+T.translationJobs+" SET translated_json='owner-payload'");
        if(mode==="job-delete")f.sql.exec("DELETE FROM "+T.translationJobs);
        if(mode==="job-review-date")f.sql.exec("UPDATE "+T.translationJobs+" SET reviewed_at='another review'");
        if(mode==="job-source")f.sql.exec("UPDATE "+T.translationJobs+" SET source_hash='new-hash'");
      };
      const result=await f.call("approve_job");assert.equal(result.http,400,mode);assert.match(result.error,/changed during translation approval|job changed during approval/);
      original(f);assert.equal(f.detail(idx),mode==="index-edit"?ownerIndex:mode==="index-delete"?undefined:index,mode);
      if(mode==="job-delete")assert.equal(f.job(),undefined);
      else {assert.equal(f.job().status,mode==="job-status"?"stale":"review");assert.equal(f.job().translated_json,mode==="job-payload"?"owner-payload":rawOld);assert.equal(f.job().source_hash,mode==="job-source"?"new-hash":"hash-1");assert.equal(f.job().reviewed_at,mode==="job-review-date"?"another review":null);}
    }finally{f.sql.close();}
  }
  // Non-blog approvals have no listing CAS; keep the model path working and
  // still bind its body, job and publication revision to the same transaction.
  for(const stale of [false,true]){
    const f=await fixture();
    try{
      f.sql.exec("UPDATE "+T.translationJobs+" SET resource_type='product',resource_id='model:fixture'");
      if(stale)f.opts.beforeBatch=()=>f.sql.exec("UPDATE "+T.translationJobs+" SET status='stale'");
      const result=await f.call("approve_job",{localization:{name:"Approved model label"}});
      assert.equal(result.http,stale?400:200);
      assert.equal(f.batches.length,1);assert.equal(f.batches[0].length,4);
      assert.equal(f.job().status,stale?"stale":"approved");assert.equal(f.state()[1],stale?"10":"11");
      if(stale)assert.equal(f.detail("model:fixture"),undefined);
      else assert.equal(JSON.parse(f.detail("model:fixture")).localization.name,"Approved model label");
    }finally{f.sql.close();}
  }
  for(const action of ["approve_job","run_job","queue"]){
    const f=await fixture({status:action==="queue"?"queued":"review"});provider();
    try{
      if(action==="queue"){const r=await autoTranslateQueuedBlogJobs(f.db,slug,f.env);assert.equal(r.completed,1);assert.equal(r.errors,0);}
      else{const r=await f.call(action);assert.equal(r.http,200,JSON.stringify(r));assert.equal(r.revision,11);}
      assert.equal(f.batches.length,1);assert.equal(f.batches[0].length,5);
      assert.equal(f.job().status,"approved");assert.equal(JSON.parse(f.detail(rid)).title,payload.title);assert.ok(f.detail(idx).includes(payload.title));
      assert.equal(f.state()[1],"11");assert.notEqual(f.state()[0],"original-time");
    }finally{f.sql.close();}
  }
  for(const action of ["run_job","queue"]){
    for(const mode of ["index-conflict","job-conflict","provider-error","database-error","review","review-conflict","claim-conflict","late-failure-conflict"]){
      const status=action==="queue"?"queued":"review",f=await fixture({status,review:mode.startsWith("review")});provider();
      const prior={...f.job()};
      try{
        if(mode==="claim-conflict"){
          f.opts.beforeClaim=()=>f.sql.exec("UPDATE "+T.translationJobs+" SET status='stale',error_message='new owner'");
          globalThis.fetch=async()=>assert.fail("must not invoke the provider after a lost claim");
        }
        if(mode==="late-failure-conflict")globalThis.fetch=async()=>{
          f.sql.exec("UPDATE "+T.translationJobs+" SET status='stale',error_message='new owner'");
          throw Error("fixture provider failed");
        };
        if(mode==="index-conflict") f.opts.beforeBatch=()=>f.sql.prepare("UPDATE "+T.translationOverrides+" SET translated_json=? WHERE resource_id=?").run(ownerIndex,idx);
        if(mode==="job-conflict") f.opts.beforeBatch=()=>f.sql.exec("UPDATE "+T.translationJobs+" SET status='stale',error_message='new owner'");
        if(mode==="provider-error")globalThis.fetch=async()=>Response.json({error:{message:"fixture provider failed"}},{status:500});
        if(mode==="database-error")f.sql.exec("CREATE TRIGGER fail_time BEFORE UPDATE ON site_state WHEN OLD.key='publish_requested_at' BEGIN SELECT RAISE(ABORT,'fixture timestamp failed'); END");
        if(mode==="review-conflict"){const mock=globalThis.fetch;globalThis.fetch=async(...args)=>{f.sql.exec("UPDATE "+T.translationJobs+" SET status='stale',error_message='new owner'");return mock(...args);};}
        const ok=mode==="review";
        if(action==="queue"){const r=await autoTranslateQueuedBlogJobs(f.db,slug,f.env);assert.equal(r.errors,ok?0:1,mode);assert.equal(r.review,ok?1:0,mode);}
        else {const r=await f.call(action);assert.equal(r.http,ok?200:400,mode);if(mode==="database-error")assert.match(r.error,/fixture timestamp failed/);}
        original(f);assert.equal(f.detail(idx),mode==="index-conflict"?ownerIndex:index,mode);
        if(["job-conflict","review-conflict","claim-conflict","late-failure-conflict"].includes(mode)){assert.equal(f.job().status,"stale");assert.equal(f.job().error_message,"new owner");}
        if(mode==="index-conflict")assert.deepEqual({...f.job()},prior,"restore only our claim");
        if(mode.endsWith("-error")){assert.equal(f.job().status,"error");assert.match(f.job().error_message,/fixture .*failed/);}
        if(ok){assert.equal(f.job().status,"review");assert.equal(JSON.parse(f.job().translated_json).title,payload.title);}
      }finally{f.sql.close();}
    }
  }
}finally{globalThis.fetch=nativeFetch;}
console.log("LEYA_TRANSLATION_APPROVAL_ATOMIC_OK: manual + interactive + queue, CAS/deletion/late rollback; offline only");
