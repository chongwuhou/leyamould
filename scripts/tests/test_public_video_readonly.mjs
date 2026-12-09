/** Offline contract for the actual Pages video API, with isolated SQLite/D1 fixtures. */
import assert from "node:assert/strict";
import { registerHooks } from "node:module";
import { DatabaseSync } from "node:sqlite";

// Pages bundles JSON imports; attach the standard attribute for Node's native loader.
registerHooks({resolve(specifier,context,next){
  const result=next(specifier,context);
  return specifier.endsWith(".json") ? {...result,importAttributes:{type:"json"}} : result;
}});
const { onRequestGet }=await import("../../functions/api/youtube-videos.js");
const { ensureYoutubeVideos, VIDEO_SEED, YOUTUBE_TABLE_SQL }=await import("../../functions/_shared/youtube-videos.js");

function fixture(){
  const sqlite=new DatabaseSync(":memory:");
  const calls=[];
  const db={prepare(sql){
    const make=(params)=>({
      bind(...args){return make(args);},
      async all(){ calls.push(sql);return {results:sqlite.prepare(sql).all(...params)}; },
      async first(){ calls.push(sql);return sqlite.prepare(sql).get(...params); },
      async run(){ calls.push(sql);return {meta:sqlite.prepare(sql).run(...params)}; }
    });
    return make([]);
  }};
  const request=locale=>onRequestGet({env:{LEYA_DB:db},request:new Request("https://example.invalid/api/youtube-videos?locale="+locale)});
  return {sqlite,db,calls,request};
}
const reviewed=VIDEO_SEED.find(x=>x.titleEn&&x.titleEs);
assert.ok(reviewed);
const ownerTitle="Independent English title approved by the gallery editor";
function seed(f){
  f.sqlite.exec(YOUTUBE_TABLE_SQL);
  f.sqlite.exec("CREATE TABLE leya_youtube_video_meta (key TEXT PRIMARY KEY,value TEXT NOT NULL); INSERT INTO leya_youtube_video_meta VALUES('seeded','3')");
  const put=f.sqlite.prepare("INSERT INTO leya_youtube_videos(id,video_id,youtube_url,title,title_en,title_es,status,sort_order) VALUES(?,?,?,?,?,?,?,?)");
  [[reviewed.videoId,ownerTitle,"English fallback","published"],["00123456789","Another approved EN title","Fallback to English","published"],["10123456789","Untranslated English","","published"],["20123456789","Independent EN","Título aprobado por el editor","published"],["30123456789","Draft English","Borrador","draft"]].forEach(([id,en,es,status],i)=>put.run(id,id,"https://www.youtube.com/watch?v="+id,en,en,es,status,i));
}
const f=fixture(); seed(f);
const existing=()=>f.sqlite.prepare("SELECT * FROM leya_youtube_videos ORDER BY id").all();
const rowsBefore=existing(); const es=await f.request("es");
assert.equal(es.status,200);
assert.equal(f.calls.filter(sql=>!/^\s*SELECT\b/i.test(sql)).length,0,"public read executed schema/data writes");
assert.deepEqual(existing(),rowsBefore,"public read changed owner data");
const items=(await es.json()).items;
assert.deepEqual(items.map(x=>x.videoId),[reviewed.videoId,"20123456789"]);
assert.equal(items[0].title,reviewed.titleEs);assert.equal(items[0].titleEn,ownerTitle);
assert.equal(items[1].title,"Título aprobado por el editor");
assert.equal((await (await f.request("en")).json()).items.length,4);
assert.deepEqual(existing(),rowsBefore);
const empty=fixture(); assert.equal((await empty.request("es")).status,503);
assert.deepEqual(empty.sqlite.prepare("SELECT name FROM sqlite_master WHERE type='table'").all(),[]);
// A fresh empty but initialized table is an empty list, not a trigger to seed.
const readyEmpty=fixture();readyEmpty.sqlite.exec(YOUTUBE_TABLE_SQL);
const emptyResponse=await readyEmpty.request("es");assert.equal(emptyResponse.status,200);
assert.deepEqual((await emptyResponse.json()).items,[]);
const edge=fixture();seed(edge);
edge.sqlite.prepare("UPDATE leya_youtube_videos SET title_es='',title_en='   ' WHERE id=?").run(reviewed.videoId);
// Unknown legacy placeholders must not fill the 500 public slots before filtering.
const addUnknown=edge.sqlite.prepare("INSERT INTO leya_youtube_videos(id,video_id,youtube_url,title_en,title_es,sort_order) VALUES(?,?,?,'EN','English fallback',-1)");
for(let i=0;i<501;i++){const id="x"+String(i).padStart(10,"0"); addUnknown.run(id,id,"https://www.youtube.com/watch?v="+id);}
edge.sqlite.exec("PRAGMA query_only=ON");
const edgeEs=await edge.request("es");assert.equal(edgeEs.status,200);
const visible=(await edgeEs.json()).items;
assert.deepEqual(visible.map(x=>x.videoId),[reviewed.videoId,"20123456789"]);
assert.equal(visible[0].title,reviewed.titleEs);assert.equal(visible[0].titleEn,ownerTitle);
const admin=fixture();seed(admin);
await ensureYoutubeVideos(admin.db);
const repaired=admin.sqlite.prepare("SELECT title_en,title_es FROM leya_youtube_videos WHERE video_id=?").get(reviewed.videoId);
assert.equal(repaired.title_en,ownerTitle,"Spanish legacy repair overwrote approved English field");
assert.equal(repaired.title_es,reviewed.titleEs);
console.log("LEYA_PUBLIC_VIDEO_READONLY_AND_LANGUAGE_OWNER_PASS");
