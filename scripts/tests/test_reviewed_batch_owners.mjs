import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {registerHooks} from "node:module";
registerHooks({resolve(s,c,n){const r=n(s,c);return s.endsWith(".json")?{...r,importAttributes:{type:"json"}}:r;}});
const {onRequestPost:publish}=await import("../../functions/api/admin/blog-batch.js");
const {onRequestPost:approve}=await import("../../functions/api/admin/page-translations.js");
const {onRequestGet:snapshotGet}=await import("../../functions/api/build-snapshot.js");
const {ensureBlogSchema}=await import("../../functions/_shared/blog-repository.js");
const {ensureTranslationSchema}=await import("../../functions/_shared/translation-schema.js");
const {TABLES:T}=await import("../../functions/_shared/table-names.js");
const slug="fixture-mould",title="Reviewed mould buyer fixture",summary="A reviewed description with enough buyer information.";
const body="<div>"+"Buyer content. ".repeat(410)+"</div>";
const pair=x=>({en:x,es:x}), post={slug,title,titleEs:title,summary,summaryEs:summary,cover:"/media/blog/fixture.webp",editorial:{category:"machine",sections:pair(Array(7).fill({paragraph:"X".repeat(655)})),checklist:pair(Array(10).fill("x")),faqs:pair(Array(4).fill("x")),products:[1,2,3],related:[1,2,3]}};
const item={route:"/blog/"+slug+"/",locale:"es",title,description:summary,mainHtml:body};
const payload={mode:"leya-mould",posts:[{slug,post}],translations:[item],promoteDrafts:true};
const key="page:/Bottle-Cap-Machine/"+slug+".html";
async function fixture(){
 const sql=new DatabaseSync(":memory:"),opts={};
 function prepare(q,args=[]){return {bind(...a){return prepare(q,a)},async all(){return {results:sql.prepare(q).all(...args)}},async first(){return sql.prepare(q).get(...args)??null},async run(){return {meta:sql.prepare(q).run(...args)}},execute(){const s=sql.prepare(q);return s.columns().length?{results:s.all(...args)}:{meta:s.run(...args)}}};}
 const db={prepare,async batch(stmts){opts.before?.();opts.before=null;sql.exec("BEGIN");try{const results=stmts.map(s=>s.execute());sql.exec("COMMIT");return results;}catch(e){sql.exec("ROLLBACK");throw e;}}};
 await ensureBlogSchema(db);await ensureTranslationSchema(db);
 sql.exec("CREATE TABLE IF NOT EXISTS site_state(key TEXT PRIMARY KEY,value TEXT NOT NULL,updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);INSERT INTO site_state(key,value) VALUES('publish_revision','10')");
 const seed=(status,raw)=>sql.prepare("INSERT INTO "+T.blogPosts+"(slug,status,content_json) VALUES(?,?,?)").run(slug,status,raw);
 const get=()=>sql.prepare("SELECT status,content_json FROM "+T.blogPosts+" WHERE slug=?").get(slug);
 const over=k=>sql.prepare("SELECT translated_json FROM "+T.translationOverrides+" WHERE resource_id=?").get(k)?.translated_json;
 const rev=()=>sql.prepare("SELECT value FROM site_state WHERE key='publish_revision'").get().value;
 async function call(fn,req){const path=fn===publish?"blog-batch":"page-translations";const r=await fn({env:{LEYA_DB:db,ADMIN_TOKEN:"offline"},request:new Request("https://test.invalid/api/admin/"+path,{method:"POST",headers:{authorization:"Bearer offline"},body:JSON.stringify(req)})});return {status:r.status,body:await r.json()};}
 return {sql,db,seed,get,over,rev,call,opts};}
{
 const f=await fixture(); f.seed("published",'{"owner":"reviewed"}');const r=await f.call(publish,payload);
 assert.equal(r.status,409,JSON.stringify(r));assert.equal(f.get().content_json,'{"owner":"reviewed"}');assert.equal(f.rev(),"10");
}
{
 const f=await fixture();f.seed("draft",'{"old":true}');assert.equal((await f.call(publish,payload)).status,200);
 assert.equal(f.get().status,"published");assert.ok(f.over(key));assert.equal(f.rev(),"11");
 const snapshot=await snapshotGet({env:{LEYA_DB:f.db,ADMIN_TOKEN:"offline"},request:new Request("https://test.invalid/api/build-snapshot",{headers:{authorization:"Bearer offline"}})});
 assert.equal(snapshot.status,200);const routes=(await snapshot.json()).pageFields.filter(x=>x.fields?.slug===slug).map(x=>x.route);
 assert.deepEqual(routes,["/Bottle-Cap-Machine/"+slug+".html"]);
 assert.equal((await f.call(publish,payload)).status,200);assert.equal(f.rev(),"11");
}
{
 const f=await fixture();f.seed("published",JSON.stringify(post));const r=await f.call(approve,{action:"bulk-update",items:[item]});
 assert.equal(r.status,200,JSON.stringify(r));assert.ok(f.over(key));assert.equal(f.over("page:"+item.route),undefined);assert.equal(f.rev(),"11");
}
{
 const f=await fixture();f.sql.exec("UPDATE site_state SET value='bad' WHERE key='publish_revision'");
 const r=await f.call(publish,payload);assert.ok(r.status>=400);assert.equal(f.get(),undefined);assert.equal(f.over(key),undefined);assert.equal(f.rev(),"bad");
}

for(const category of ["news","machine"]){
 const f=await fixture(),p={...post,editorial:{...post.editorial,category}};f.seed("published",JSON.stringify(p));
 const expected=category==="news"?"page:/news/"+slug+".html":key;
 const r=await f.call(approve,{action:"bulk-update",items:[item]});assert.equal(r.status,200);
 assert.ok(f.over(expected));assert.equal((await f.call(approve,{action:"bulk-update",items:[item]})).status,200);assert.equal(f.rev(),"11");
 const modified={...item,title:"A different reviewed title"};assert.equal((await f.call(approve,{action:"bulk-update",items:[modified]})).status,409);
 const original=f.over(expected);modified.expectedTranslatedJson=original;
 f.opts.before=()=>f.sql.prepare("UPDATE "+T.translationOverrides+" SET translated_json='owner change' WHERE resource_id=?").run(expected);
 assert.equal((await f.call(approve,{action:"bulk-update",items:[modified]})).status,409);assert.equal(f.over(expected),"owner change");assert.equal(f.rev(),"11");
 const direct=await f.call(approve,{...item,title:"Single human approval",expectedTranslatedJson:"owner change"});
 assert.equal(direct.status,200);assert.equal(direct.body.route,expected.slice(5));assert.equal(f.rev(),"12");
}
{
 const f=await fixture();f.seed("draft","old");f.opts.before=()=>f.sql.exec("UPDATE "+T.blogPosts+" SET status='published',content_json='owner edit'");
 assert.equal((await f.call(publish,payload)).status,409);assert.equal(f.over(key),undefined);assert.equal(f.get().content_json,"owner edit");assert.equal(f.rev(),"10");
}
const legacyPost={slug,category:"machine",title,description:summary,intro:"x".repeat(60),cover:"/media/blog/fixture.webp",sections:post.editorial.sections.en,checklist:Array(10).fill("x"),faqs:Array(4).fill("x"),related:Array(3).fill("x"),product_notes:Array(3).fill("x")};
const {blogCard}=await import("../../functions/_shared/blog-cards.js");
const legacyBody='<section class="page-intro"><h1>Headline</h1></section><section class="section blog-editorial">'+
  ["blog-detail__cover","blog-editorial__body","blog-meta","blog-editorial__cta","blog-buyer-matrix"].map(c=>'<div class="'+c+'"></div>').join("")+
  '<div id="primary-sources"></div>'+'<div class="blog-section"></div>'.repeat(7)+'<div class="blog-editorial__product-link"></div>'.repeat(3)+'<div class="blog-related__item"></div>'.repeat(3)+'<details></details>'.repeat(4)+body+'</section>';
const generic={posts:[{slug,post:legacyPost}],translations:[{...item,mainHtml:legacyBody}],indexCards:[{slug,locale:"es",html:blogCard(legacyPost)}]};
const grid=JSON.stringify({mainHtml:'<section><div><div class="blog-listing__grid">'+blogCard({...legacyPost,slug:"existing-article"})+'</div></div></section>'});
const noncanonical=[" machine ","machine "," MACHINE ","MACHINE","Machine","machines","cap-machine","bottle-cap-machine","capabilities"," news ","NEWS","",null];
function validGenericIndex(f){
 f.sql.prepare("INSERT INTO "+T.blogPosts+"(slug,status,content_json) VALUES(?,?,?)").run("existing-article","published","{}");
 f.sql.prepare("INSERT INTO site_state(key,value) VALUES('language_config',?)").run(JSON.stringify({sourceLocale:"en",defaultLocale:"en",languages:[{code:"en",enabled:true,publishReady:true,pathPrefix:""},{code:"es",enabled:true,publishReady:true,pathPrefix:"es"}]}));
 f.sql.prepare("INSERT INTO "+T.translationOverrides+"(resource_id,locale,translated_json) VALUES('page:/blog/','es',?)").run(grid);
}
const variants=[
 ["missing-category",p=>delete p.category],["explicit-news",p=>{p.category="news"}],
 ["unknown-category",p=>{p.category="Buyer Resources"}],["category-mismatch",p=>{p.category="machine";p.editorial={category:"news"}}],
 ...noncanonical.map(v=>["top:"+JSON.stringify(v),p=>{p.category=v}]),
 ...noncanonical.map(v=>["editorial:"+JSON.stringify(v),p=>{p.editorial={category:v}}]),
 ["legacy-post-object",p=>{p.post={category:"news"}}],
 ["legacy-content-object",p=>{p.content={category:"news"}}],
 ["legacy-content-json-object",p=>{p.content_json={category:"news"}}],
 ["legacy-content-json-string",p=>{p.content_json=JSON.stringify({category:"news"})}],
 ["legacy-content-json-nested-post",p=>{p.content_json=JSON.stringify({post:{category:"news"}})}]
];
for(const [variant,change] of variants){
 const f=await fixture(),p=structuredClone(generic);change(p.posts[0].post);
 // A real valid existing owner index is essential: without it the old
 // permissive writer could fail for unrelated index validation, hiding this bypass.
 validGenericIndex(f);
 const r=await f.call(publish,p);assert.equal(r.status,409,variant+JSON.stringify(r));
 assert.equal(f.get(),undefined);assert.equal(f.rev(),"10");assert.equal(f.over("page:"+item.route),undefined);assert.equal(f.over("page:/blog/"),grid);
}
console.log("LEYA_CANONICAL_GENERIC_CATEGORY_NEGATIVES_PASS",variants.length,"actual endpoint cases with valid existing owner index");

{
 for(const historical of [undefined," machine ","machines","MACHINE","legacy-wrapper"]){
 const f=await fixture(),p=structuredClone(generic);
 if(historical===undefined)delete p.posts[0].post.category;
 else if(historical==="legacy-wrapper")p.posts[0].post.content={category:"news"};
 else p.posts[0].post.category=historical;
 const raw=JSON.stringify(p.posts[0].post);f.seed("published",raw);
 f.sql.prepare("INSERT INTO "+T.blogPosts+"(slug,status,content_json) VALUES(?,?,?)").run("existing-article","published","{}");
 f.sql.prepare("INSERT INTO site_state(key,value) VALUES('language_config',?)").run(JSON.stringify({sourceLocale:"en",defaultLocale:"en",languages:[{code:"en",enabled:true,publishReady:true,pathPrefix:""},{code:"es",enabled:true,publishReady:true,pathPrefix:"es"}]}));
 f.sql.prepare("INSERT INTO "+T.translationOverrides+"(resource_id,locale,translated_json) VALUES('page:/blog/','es',?)").run(grid);
 const r=await f.call(publish,p);assert.equal(r.status,200,JSON.stringify(r));assert.equal(f.get().content_json,raw);
 const revision=f.rev();assert.equal((await f.call(publish,p)).status,200);assert.equal(f.rev(),revision);assert.equal(f.get().content_json,raw);
 }
}
{
 const f=await fixture(),p=structuredClone(generic);p.posts[0].post.content="A plain scalar legacy-compatible field, not a routing wrapper.";
 validGenericIndex(f);
 assert.equal((await f.call(publish,p)).status,200);assert.equal(f.rev(),"11");
 const snapshot=await snapshotGet({env:{LEYA_DB:f.db,ADMIN_TOKEN:"offline"},request:new Request("https://test.invalid/api/build-snapshot",{headers:{authorization:"Bearer offline"}})});
 assert.equal(snapshot.status,200);
 assert.deepEqual((await snapshot.json()).pageFields.filter(x=>x.fields?.slug===slug).map(x=>x.route),["/Bottle-Cap-Machine/"+slug+".html"]);
}
for(const state of ["missing","malformed","bad-grid","index-race","valid"]){
 const f=await fixture();
 f.sql.prepare("INSERT INTO "+T.blogPosts+"(slug,status,content_json) VALUES(?,?,?)").run("existing-article","published","{}");
 f.sql.prepare("INSERT INTO site_state(key,value) VALUES('language_config',?)").run(JSON.stringify({sourceLocale:"en",defaultLocale:"en",languages:["en","es"].map(code=>({code,pathPrefix:code==="en"?"":code,publishReady:true,enabled:true}))}));
 if(state!=="missing")f.sql.prepare("INSERT INTO "+T.translationOverrides+"(resource_id,locale,translated_json) VALUES('page:/blog/','es',?)").run(state==="malformed"?"bad":state==="bad-grid"?"{}":grid);
 if(state==="index-race")f.opts.before=()=>f.sql.exec("UPDATE "+T.translationOverrides+" SET translated_json='owner index' WHERE resource_id='page:/blog/'");
 const r=await f.call(publish,generic);
 if(state==="valid"){
  assert.equal(r.status,200,JSON.stringify(r));assert.equal(f.rev(),"11");assert.equal(f.get().status,"published");assert.ok(f.over("page:"+item.route));
  const snapshot=await snapshotGet({env:{LEYA_DB:f.db,ADMIN_TOKEN:"offline"},request:new Request("https://test.invalid/api/build-snapshot",{headers:{authorization:"Bearer offline"}})});
  assert.equal(snapshot.status,200);const routes=(await snapshot.json()).pageFields.filter(x=>x.fields?.slug===slug).map(x=>x.route);
  assert.deepEqual(routes,["/Bottle-Cap-Machine/"+slug+".html"]);
 }
 else{assert.equal(r.status,409,JSON.stringify(r));assert.equal(f.get(),undefined);assert.equal(f.over("page:"+item.route),undefined);assert.equal(f.rev(),"10");if(state==="index-race")assert.equal(f.over("page:/blog/"),"owner index");}
}
{
 const f=await fixture();f.seed("published",JSON.stringify(post));
 const existing='{"title":"owner"}';
 f.sql.prepare("INSERT INTO "+T.translationOverrides+"(resource_id,locale,translated_json) VALUES(?,?,?)").run(key,"es",existing);
 // Owner deletion after approval preflight must never resurrect the row.
 f.opts.before=()=>f.sql.prepare("DELETE FROM "+T.translationOverrides+" WHERE resource_id=?").run(key);
 const r=await f.call(approve,{action:"bulk-update",items:[{...item,expectedTranslatedJson:existing}]});
 assert.equal(r.status,409);assert.equal(f.over(key),undefined);assert.equal(f.rev(),"10");
}
console.log("LEYA_REVIEWED_BATCH_OWNERS_PASS");
