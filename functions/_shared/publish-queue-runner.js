// Queue runner: quota accounting and the fail-closed automatic runner boundary.
import { TABLES } from "./table-names.js";
import { ensureBlogSchema } from "./blog-repository.js";
import { AUTOMATIC_PUBLICATION_ENABLED, ensurePublishScheduler } from "./publish-queue-schema.js";
export function localClock(now,timezone){const p=Object.fromEntries(new Intl.DateTimeFormat("en-GB",{timeZone:timezone,year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",hourCycle:"h23"}).formatToParts(now).map(x=>[x.type,x.value]));return {date:p.year+"-"+p.month+"-"+p.day,time:p.hour+":"+p.minute};}
export function taskPublishedToday(rows,taskId,date){
 return rows.filter(x=>{
  if(x.task_id!==taskId||!["success","partial"].includes(x.status))return false;
  try{return localClock(new Date(String(x.started_at).replace(" ","T")+"Z"),"Asia/Shanghai").date===date}catch{return false;}
 }).reduce((sum,x)=>sum+Math.max(0,Number(x.published_count||0)),0);
}
export function dailyRemaining(globalLimit,globalPublished,taskLimit,taskPublished){
 return Math.max(0,Math.min(Number(globalLimit)-Number(globalPublished),Number(taskLimit)-Number(taskPublished)));
}

function nextRunLabel(task,now,runs){
 return "自动发布已关闭 · 仅保留手动队列记录";
}
export async function claimDuePublishTasks(db,now=new Date()){
 if(!AUTOMATIC_PUBLICATION_ENABLED)return {claimed:[],globalReviewLimit:0,disabled:true};
 await ensurePublishScheduler(db);
 const tasks=(await db.prepare(`SELECT * FROM ${TABLES.publishTasks} WHERE enabled=1 ORDER BY content_type,schedule_time`).all()).results||[];
 const claimed=[];
 const blogTasks=tasks.filter(t=>t.content_type==="blog");
 let blogPublishedRows=[];
 if(blogTasks.length){
  await ensureBlogSchema(db);
  await db.prepare(`UPDATE ${TABLES.blogSchedule} SET status='cancelled',approved=0,updated_at=CURRENT_TIMESTAMP WHERE status='scheduled' AND EXISTS (SELECT 1 FROM ${TABLES.blogPosts} WHERE slug=${TABLES.blogSchedule}.slug AND status IN ('published','retired'))`).run();
  blogPublishedRows=(await db.prepare(`SELECT published_at FROM ${TABLES.blogSchedule} WHERE status='published' AND published_at IS NOT NULL`).all()).results||[];
 }
 for(const task of tasks){
  let clock;try{clock=localClock(now,task.timezone)}catch{continue}
  let scheduledFor=clock.date;
  if(task.content_type==="reviews"&&task.created_at){try{const created=localClock(new Date(String(task.created_at).replace(" ","T")+"Z"),task.timezone);if(created.date===clock.date&&created.time>=task.schedule_time)continue;}catch{}}
  if(task.content_type==="reviews"){
   if(clock.time<task.schedule_time)continue;
  }else{
   if(clock.time<task.schedule_time)continue;
   const due=await db.prepare(`SELECT COUNT(*) AS n FROM ${TABLES.blogSchedule} WHERE status='scheduled' AND approved=1 AND scheduled_at<=?`).bind(now.toISOString()).first();
   if(Number(due?.n||0)<1)continue;
   const active=blogTasks.reduce((sum,t)=>sum+Number(t.daily_limit||0),0);
   const quotaDate=localClock(now,"Asia/Shanghai").date;
   const already=blogPublishedRows.filter(x=>{try{return localClock(new Date(x.published_at),"Asia/Shanghai").date===quotaDate}catch{return false}}).length;
   const taskRuns=(await db.prepare(`SELECT task_id,started_at,published_count,status FROM ${TABLES.publishRuns} WHERE task_id=? AND status IN ('success','partial')`).bind(task.id).all()).results||[];
   const taskAlready=taskPublishedToday(taskRuns,task.id,quotaDate);
   if(already>=active||taskAlready>=Number(task.daily_limit||0))continue;
   const [hh,mm]=clock.time.split(":").map(Number),bucket=Math.floor((hh*60+mm)/5)*5;
   scheduledFor=clock.date+"T"+String(Math.floor(bucket/60)).padStart(2,"0")+":"+String(bucket%60).padStart(2,"0");
  }
  const id=crypto.randomUUID(),result=await db.prepare(`INSERT OR IGNORE INTO ${TABLES.publishRuns}(id,task_id,scheduled_for,status) VALUES(?,?,?,'running')`).bind(id,task.id,scheduledFor).run();
  if(Number(result.meta?.changes||0)===1)claimed.push({...task,run_id:id,scheduled_for:scheduledFor});
 }
 const reviewTasks=tasks.filter(t=>t.content_type==="reviews");
 return {claimed,globalReviewLimit:reviewTasks.reduce((sum,t)=>sum+Number(t.daily_limit||0),0)};
}
export async function finishPublishRun(db,runId,result){
 const status=result?.error?"failed":(Number(result?.skipped||0)||Number(result?.needsReview||0)?"partial":"success");
 const r=await db.prepare(`UPDATE ${TABLES.publishRuns} SET finished_at=CURRENT_TIMESTAMP,status=?,published_count=?,skipped_count=?,error=? WHERE id=? AND status='running'`).bind(status,Math.max(0,Number(result?.published||0)),Math.max(0,Number(result?.skipped||0)+Number(result?.needsReview||0)),String(result?.error||"").slice(0,500),String(runId||"")).run();
 return {updated:Number(r.meta?.changes||0)===1,status};
}
