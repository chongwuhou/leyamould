// Blog publisher: localized payload validation and the publication transaction boundary.
import { TABLES } from "./table-names.js";
import { bumpPublishRevision } from "./settings-repository.js";
import { publishableLanguageCodes } from "./language-settings.js";
import { ensureBlogSchema } from "./blog-repository.js";
import { AUTOMATIC_PUBLICATION_ENABLED, ensurePublishScheduler, localizedBlogLocales } from "./publish-queue-schema.js";
import { localClock, taskPublishedToday, dailyRemaining } from "./publish-queue-runner.js";
export async function scheduleBlogLocalePost(db,{slug,locale,scheduledAt,approved,payloadJson}){
 await ensurePublishScheduler(db);
 const key=String(slug||""),loc=String(locale||"").toLowerCase(),time=Date.parse(String(scheduledAt||""));
 if(!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(key))throw Error("Localized schedule slug is invalid");
 if(!(await localizedBlogLocales(db)).includes(loc))throw Error("Localized schedule locale is not enabled in D1 language configuration");
 if(!Number.isFinite(time)||time<=Date.now())throw Error("Localized publication time must be in the future");
 if(approved!==true)throw Error("Localized article requires explicit owner authorization");
 const payload=String(payloadJson||"");
 if(payload.length<1000||payload.length>300000)throw Error("Localized payload size is invalid");
 let parsed;try{parsed=JSON.parse(payload)}catch{throw Error("Localized payload JSON is invalid")}
 if(parsed?.locale!==loc||!parsed?.translated?.title||!parsed?.translated?.description||!parsed?.translated?.mainHtml||!parsed?.indexCardHtml)
  throw Error("Localized payload fields are incomplete");
 const digest=await crypto.subtle.digest("SHA-256",new TextEncoder().encode(payload));
 const hash=Array.from(new Uint8Array(digest),x=>x.toString(16).padStart(2,"0")).join("");
 const iso=new Date(time).toISOString();
 const existing=await db.prepare(`SELECT status,scheduled_at,approved,payload_json,content_sha256 FROM ${TABLES.blogLocaleSchedule} WHERE slug=? AND locale=?`).bind(key,loc).first();
 if(existing){
  if(existing.status==="scheduled"&&Number(existing.approved)===1&&existing.scheduled_at===iso&&existing.payload_json===payload&&existing.content_sha256===hash)
   return {slug:key,locale:loc,scheduledAt:iso,approved:true,reused:true};
  throw Error("Existing localized schedule conflicts with the approved payload: "+key+" "+loc);
 }
 await db.prepare(`INSERT INTO ${TABLES.blogLocaleSchedule}(slug,locale,scheduled_at,status,approved,payload_json,content_sha256) VALUES(?,?,?,'scheduled',1,?,?)`).bind(key,loc,iso,payload,hash).run();
 const saved=await db.prepare(`SELECT status,scheduled_at,approved,content_sha256 FROM ${TABLES.blogLocaleSchedule} WHERE slug=? AND locale=?`).bind(key,loc).first();
 if(saved?.status!=="scheduled"||Number(saved.approved)!==1||saved.scheduled_at!==iso||saved.content_sha256!==hash)
  throw Error("Localized schedule verification failed: "+key+" "+loc);
 return {slug:key,locale:loc,scheduledAt:iso,approved:true,reused:false};
}
export async function publishDueBlogPosts(db,task,now=new Date()){
 if(!AUTOMATIC_PUBLICATION_ENABLED)return {published:0,skipped:0,needsReview:0,disabled:true};
 await ensurePublishScheduler(db);await ensureBlogSchema(db);
 const active=(await db.prepare(`SELECT daily_limit FROM ${TABLES.publishTasks} WHERE content_type='blog' AND enabled=1`).all()).results||[];
 const dailyLimit=active.reduce((sum,x)=>sum+Number(x.daily_limit||0),0);
 const dueCount=Number((await db.prepare(`SELECT COUNT(*) AS n FROM ${TABLES.blogSchedule} WHERE status='scheduled' AND approved=1 AND scheduled_at<=?`).bind(now.toISOString()).first())?.n||0);
 await db.prepare(`UPDATE ${TABLES.blogSchedule} SET status='cancelled',approved=0,updated_at=CURRENT_TIMESTAMP WHERE status='scheduled' AND EXISTS (SELECT 1 FROM ${TABLES.blogPosts} WHERE slug=${TABLES.blogSchedule}.slug AND status IN ('published','retired'))`).run();
 await db.prepare(`UPDATE ${TABLES.blogLocaleSchedule} SET status='cancelled',approved=0,updated_at=CURRENT_TIMESTAMP WHERE status='scheduled' AND EXISTS (SELECT 1 FROM ${TABLES.blogSchedule} WHERE slug=${TABLES.blogLocaleSchedule}.slug AND status IN ('cancelled','needs_review'))`).run();
 const quotaDate=localClock(now,"Asia/Shanghai").date;
 const publishedRows=(await db.prepare(`SELECT published_at FROM ${TABLES.blogSchedule} WHERE status='published' AND published_at IS NOT NULL`).all()).results||[];
 const already=publishedRows.filter(x=>{try{return localClock(new Date(x.published_at),"Asia/Shanghai").date===quotaDate}catch{return false}}).length;
 const taskRuns=(await db.prepare(`SELECT task_id,started_at,published_count,status FROM ${TABLES.publishRuns} WHERE task_id=? AND status IN ('success','partial')`).bind(task.id).all()).results||[];
 const taskAlready=taskPublishedToday(taskRuns,task.id,quotaDate);
 const remaining=dailyRemaining(dailyLimit,already,task.daily_limit,taskAlready);
 if(!remaining||!dueCount)return {published:0,skipped:dueCount,needsReview:0};
 const rows=(await db.prepare(`SELECT q.slug,q.scheduled_at,q.content_sha256,p.status,p.content_json FROM ${TABLES.blogSchedule} q JOIN ${TABLES.blogPosts} p ON p.slug=q.slug WHERE q.status='scheduled' AND q.approved=1 AND q.scheduled_at<=? AND p.status='draft' ORDER BY q.scheduled_at,q.slug LIMIT ?`).bind(now.toISOString(),Math.min(10,remaining)).all()).results||[];
 let published=0,needsReview=0;
 const locales=await localizedBlogLocales(db),tail="</div></div></section>";
 const blocked=/<\s*(?:script|iframe|object|embed|form|style|link|base|meta|svg|math|template)\b|\bon[a-z-]+\s*=|\bsrcdoc\s*=|(?:javascript|vbscript|data)\s*:/i;
 const count=(v,n)=>String(v).split(n).length-1;
 const hash=async v=>Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(v))),x=>x.toString(16).padStart(2,"0")).join("");
 const markReview=async slug=>db.batch([
  db.prepare(`UPDATE ${TABLES.blogSchedule} SET status='needs_review',approved=0,updated_at=CURRENT_TIMESTAMP WHERE slug=? AND status='scheduled'`).bind(slug),
  db.prepare(`UPDATE ${TABLES.blogLocaleSchedule} SET status='needs_review',approved=0,updated_at=CURRENT_TIMESTAMP WHERE slug=? AND status='scheduled'`).bind(slug)
 ]);
 for(const row of rows){
  if(await hash(row.content_json)!==row.content_sha256){needsReview++;await markReview(row.slug);continue;}
  let post;try{post=JSON.parse(row.content_json)}catch{needsReview++;await markReview(row.slug);continue;}
  const localeRows=(await db.prepare(`SELECT locale,scheduled_at,status,approved,payload_json,content_sha256 FROM ${TABLES.blogLocaleSchedule} WHERE slug=?`).bind(row.slug).all()).results||[];
  if(localeRows.length!==locales.length||locales.some(loc=>!localeRows.some(x=>x.locale===loc&&x.status==="scheduled"&&Number(x.approved)===1&&x.scheduled_at===row.scheduled_at))){
   needsReview++;await markReview(row.slug);continue;
  }
  const prepared=[];let invalid=false;
  for(const loc of locales){
   const q=localeRows.find(x=>x.locale===loc);
   if(await hash(q.payload_json)!==q.content_sha256){invalid=true;break;}
   let payload;try{payload=JSON.parse(q.payload_json)}catch{invalid=true;break;}
   const translated=payload?.translated,html=String(translated?.mainHtml||""),card=String(payload?.indexCardHtml||"");
   if(payload?.locale!==loc||String(translated?.title||"").length<12||String(translated?.description||"").length<25||
      html.length<5000||html.length>250000||blocked.test(html)||count(html,'class="blog-section"')!==7||
      count(html,'class="blog-editorial__product-link"')!==3||count(html,'class="blog-related__item"')!==3||
      count(html,'class="blog-buyer-matrix"')!==1||count(html,"<details>")!==4||!html.includes('src="'+post.cover+'"')||
      !card.startsWith('<article class="news-card">')||!card.endsWith("</article>")||blocked.test(card)||
      count(card,'href="/blog/'+row.slug+'/"')!==3||!card.includes('src="'+post.cover+'"')){invalid=true;break;}
   const resource="page:/blog/"+row.slug+"/",detailJson=JSON.stringify({title:translated.title,description:translated.description,mainHtml:html});
   const existing=await db.prepare(`SELECT translated_json FROM ${TABLES.translationOverrides} WHERE resource_id=? AND locale=?`).bind(resource,loc).first();
   if(existing){let saved;try{saved=JSON.parse(existing.translated_json)}catch{invalid=true;break;}if(saved.title!==translated.title||saved.description!==translated.description||saved.mainHtml!==html){invalid=true;break;}}
   const indexRow=await db.prepare(`SELECT translated_json FROM ${TABLES.translationOverrides} WHERE resource_id='page:/blog/' AND locale=?`).bind(loc).first();
   if(!indexRow){invalid=true;break;}
   let index;try{index=JSON.parse(indexRow.translated_json)}catch{invalid=true;break;}
   const oldHtml=String(index.mainHtml||""),href='href="/blog/'+row.slug+'/"',n=count(oldHtml,href);
   if(n===0&&!oldHtml.endsWith(tail)){invalid=true;break;}
   if(n!==0&&(n!==3||!oldHtml.includes(card))){invalid=true;break;}
   if(n===0)index.mainHtml=oldHtml.slice(0,-tail.length)+card+tail;
   prepared.push({locale:loc,q,resource,detailJson,card,indexOld:indexRow.translated_json,indexNew:n===0?JSON.stringify(index):indexRow.translated_json,updateIndex:n===0,existingDetail:Boolean(existing)});
  }
  if(invalid||prepared.length!==locales.length){needsReview++;await markReview(row.slug);continue;}
  let preGate=`EXISTS (SELECT 1 FROM ${TABLES.blogSchedule} q WHERE q.slug=? AND q.status='scheduled' AND q.approved=1 AND q.scheduled_at=? AND q.content_sha256=?) AND EXISTS (SELECT 1 FROM ${TABLES.blogPosts} p WHERE p.slug=? AND p.status='draft' AND p.content_json=?)`;
  const preArgs=[row.slug,row.scheduled_at,row.content_sha256,row.slug,row.content_json];
  for(const x of prepared){
   preGate+=` AND EXISTS (SELECT 1 FROM ${TABLES.blogLocaleSchedule} l WHERE l.slug=? AND l.locale=? AND l.status='scheduled' AND l.approved=1 AND l.scheduled_at=? AND l.content_sha256=? AND l.payload_json=?)`;
   preArgs.push(row.slug,x.locale,row.scheduled_at,x.q.content_sha256,x.q.payload_json);
   preGate+=` AND EXISTS (SELECT 1 FROM ${TABLES.translationOverrides} i WHERE i.resource_id='page:/blog/' AND i.locale=? AND i.translated_json IN (?,?))`;
   preArgs.push(x.locale,x.indexOld,x.indexNew);
   preGate+=` AND NOT EXISTS (SELECT 1 FROM ${TABLES.translationOverrides} d WHERE d.resource_id=? AND d.locale=? AND d.translated_json<>?)`;
   preArgs.push(x.resource,x.locale,x.detailJson);
  }
  const statements=[];
  for(const x of prepared){
   if(!x.existingDetail)statements.push(db.prepare(`INSERT INTO ${TABLES.translationOverrides}(resource_id,locale,translated_json,reviewed_at) SELECT ?,?,?,? WHERE `+preGate+" ON CONFLICT(resource_id,locale) DO NOTHING").bind(x.resource,x.locale,x.detailJson,quotaDate,...preArgs));
   if(x.updateIndex)statements.push(db.prepare(`UPDATE ${TABLES.translationOverrides} SET translated_json=?,reviewed_at=? WHERE resource_id='page:/blog/' AND locale=? AND translated_json=? AND `+preGate).bind(x.indexNew,quotaDate,x.locale,x.indexOld,...preArgs));
  }
  let publishGate=`EXISTS (SELECT 1 FROM ${TABLES.blogSchedule} q WHERE q.slug=? AND q.status='scheduled' AND q.approved=1 AND q.scheduled_at=? AND q.content_sha256=?) AND EXISTS (SELECT 1 FROM ${TABLES.blogPosts} p WHERE p.slug=? AND p.status='draft' AND p.content_json=?)`;
  const publishArgs=[row.slug,row.scheduled_at,row.content_sha256,row.slug,row.content_json];
  for(const x of prepared){
   publishGate+=` AND EXISTS (SELECT 1 FROM ${TABLES.blogLocaleSchedule} l WHERE l.slug=? AND l.locale=? AND l.status='scheduled' AND l.approved=1 AND l.scheduled_at=? AND l.content_sha256=?)`;
   publishArgs.push(row.slug,x.locale,row.scheduled_at,x.q.content_sha256);
   publishGate+=` AND EXISTS (SELECT 1 FROM ${TABLES.translationOverrides} d WHERE d.resource_id=? AND d.locale=? AND d.translated_json=?)`;
   publishArgs.push(x.resource,x.locale,x.detailJson);
   publishGate+=` AND EXISTS (SELECT 1 FROM ${TABLES.translationOverrides} i WHERE i.resource_id='page:/blog/' AND i.locale=? AND instr(json_extract(i.translated_json,'$.mainHtml'),?)>0)`;
   publishArgs.push(x.locale,x.card);
  }
  statements.push(db.prepare(`UPDATE ${TABLES.blogPosts} SET status='published',published_at=?,updated_at=CURRENT_TIMESTAMP WHERE slug=? AND status='draft' AND content_json=? AND `+publishGate).bind(now.toISOString(),row.slug,row.content_json,...publishArgs));
  statements.push(db.prepare(`UPDATE ${TABLES.blogSchedule} SET status='published',published_at=?,updated_at=CURRENT_TIMESTAMP WHERE slug=? AND status='scheduled' AND approved=1 AND content_sha256=? AND EXISTS (SELECT 1 FROM ${TABLES.blogPosts} WHERE slug=? AND status='published')`).bind(now.toISOString(),row.slug,row.content_sha256,row.slug));
  for(const x of prepared)statements.push(db.prepare(`UPDATE ${TABLES.blogLocaleSchedule} SET status='published',published_at=?,updated_at=CURRENT_TIMESTAMP WHERE slug=? AND locale=? AND status='scheduled' AND approved=1 AND content_sha256=? AND EXISTS (SELECT 1 FROM ${TABLES.blogPosts} WHERE slug=? AND status='published')`).bind(now.toISOString(),row.slug,x.locale,x.q.content_sha256,row.slug));
  await db.batch(statements);
  const postState=await db.prepare(`SELECT status FROM ${TABLES.blogPosts} WHERE slug=?`).bind(row.slug).first();
  const enState=await db.prepare(`SELECT status FROM ${TABLES.blogSchedule} WHERE slug=?`).bind(row.slug).first();
  const locState=(await db.prepare(`SELECT locale,status FROM ${TABLES.blogLocaleSchedule} WHERE slug=?`).bind(row.slug).all()).results||[];
  if(postState?.status==="published"&&enState?.status==="published"&&locState.length===locales.length&&locState.every(x=>x.status==="published"))published++;
  else{
   needsReview++;await markReview(row.slug);
   if(postState?.status==="published"){
    await db.prepare(`UPDATE ${TABLES.blogPosts} SET status='draft',published_at=NULL,updated_at=CURRENT_TIMESTAMP WHERE slug=? AND status='published'`).bind(row.slug).run();
    await db.prepare(`UPDATE ${TABLES.blogSchedule} SET status='needs_review',approved=0,published_at=NULL,updated_at=CURRENT_TIMESTAMP WHERE slug=?`).bind(row.slug).run();
   }
  }
 }
 if(published)await bumpPublishRevision(db);
 const left=Number((await db.prepare(`SELECT COUNT(*) AS n FROM ${TABLES.blogSchedule} WHERE status='scheduled' AND approved=1 AND scheduled_at<=?`).bind(now.toISOString()).first())?.n||0);
 return {published,skipped:left,needsReview};
}
