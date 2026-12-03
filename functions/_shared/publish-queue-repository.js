// Queue repository: durable task/run records and manual scheduling mutations.
import { TABLES } from "./table-names.js";
import { ensurePublishScheduler } from "./publish-queue-schema.js";

function nextRunLabel(task, now, runs) {
  return "自动发布已关闭 · 仅保留手动队列记录";
}
export async function getPublishTasks(db){
 await ensurePublishScheduler(db);
 const tasks=(await db.prepare(`SELECT * FROM ${TABLES.publishTasks} ORDER BY content_type,name,id`).all()).results||[];
 const runs=(await db.prepare(`SELECT * FROM ${TABLES.publishRuns} ORDER BY started_at DESC LIMIT 100`).all()).results||[];
 const now=new Date();
 return {tasks:tasks.map(t=>({...t,enabled:Boolean(t.enabled),nextRun:nextRunLabel(t,now,runs)})),runs};
}export async function savePublishTask(db,input){
 await ensurePublishScheduler(db);
 const id=String(input?.id||"").trim()||("task-"+crypto.randomUUID());
 if(!/^[a-z0-9][a-z0-9-]{2,70}$/.test(id))throw Error("任务 ID 格式无效");
 const type=String(input?.content_type||"");if(!["reviews","blog"].includes(type))throw Error("任务类型只能是产品评价或 Blog");
 const name=String(input?.name||"").trim().slice(0,100);if(name.length<2)throw Error("请填写任务名称");
 const timezone=String(input?.timezone||"Asia/Shanghai");try{new Intl.DateTimeFormat("en-US",{timeZone:timezone}).format(new Date())}catch{throw Error("时区无效")}
 if(type==="reviews"&&timezone!=="Asia/Shanghai")throw Error("产品评价日期和每日发布上限按北京时间统计，评价任务时区固定为 Asia/Shanghai");
 const time=String(input?.schedule_time||"");if(!/^([01]\d|2[0-3]):[0-5]\d$/.test(time))throw Error("执行时间必须为 HH:mm");
 const limit=Number(input?.daily_limit),max=type==="reviews"?20:10;if(!Number.isInteger(limit)||limit<1||limit>max)throw Error("每日数量超出允许范围 1–"+max);
 const existing=await db.prepare(`SELECT content_type FROM ${TABLES.publishTasks} WHERE id=?`).bind(id).first();
 if(["reviews-daily","blog-daily"].includes(id)&&existing&&existing.content_type!==type)throw Error("系统默认任务类型不能更改");
 if(input?.enabled===true||input?.enabled===1)throw Error("自动发布已关闭；任务只能保存为手动队列");
 await db.prepare(`INSERT INTO ${TABLES.publishTasks}(id,content_type,name,enabled,timezone,schedule_time,daily_limit) VALUES(?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET content_type=excluded.content_type,name=excluded.name,enabled=0,timezone=excluded.timezone,schedule_time=excluded.schedule_time,daily_limit=excluded.daily_limit,updated_at=CURRENT_TIMESTAMP`).bind(id,type,name,0,timezone,time,limit).run();
 return {id};
}export async function mutatePublishTask(db,action,id){
 await ensurePublishScheduler(db);const key=String(id||"");if(!/^[a-z0-9][a-z0-9-]{2,70}$/.test(key))throw Error("任务 ID 无效");
 if(action==="delete"){if(["reviews-daily","blog-daily"].includes(key))throw Error("系统默认任务不能删除，可以暂停");await db.prepare(`DELETE FROM ${TABLES.publishTasks} WHERE id=?`).bind(key).run();return {deleted:true};}
 if(action==="pause"||action==="resume"){
  if(action==="resume")throw Error("自动发布已关闭；不能恢复自动执行");
  const task=await db.prepare(`SELECT content_type,daily_limit FROM ${TABLES.publishTasks} WHERE id=?`).bind(key).first();if(!task)throw Error("任务不存在");
  const enabled=action==="resume"?1:0;
  if(enabled){const max=task.content_type==="reviews"?20:10;const active=(await db.prepare(`SELECT daily_limit FROM ${TABLES.publishTasks} WHERE content_type=? AND enabled=1 AND id<>?`).bind(task.content_type,key).all()).results||[];const total=active.reduce((sum,x)=>sum+Number(x.daily_limit||0),0);if(total+Number(task.daily_limit||0)>max)throw Error("恢复后同类型每日总上限会超过 "+max+" 条");}
  const r=await db.prepare(`UPDATE ${TABLES.publishTasks} SET enabled=?,updated_at=CURRENT_TIMESTAMP WHERE id=?`).bind(enabled,key).run();if(!r.meta?.changes)throw Error("任务不存在");return {enabled:Boolean(enabled)};
 }
 throw Error("未知任务操作");
}
export async function scheduleBlogPost(db,{slug,scheduledAt,approved,contentJson}){
 await ensurePublishScheduler(db);const time=Date.parse(String(scheduledAt||""));if(!Number.isFinite(time)||time<=Date.now())throw Error("计划时间必须是未来时间");if(approved!==true)throw Error("保存发布计划前必须确认文章已完成正文、产品内链、相关阅读和封面审核");
 const content=String(contentJson||""),digest=await crypto.subtle.digest("SHA-256",new TextEncoder().encode(content)),hash=Array.from(new Uint8Array(digest),x=>x.toString(16).padStart(2,"0")).join("");
 await db.prepare(`INSERT INTO ${TABLES.blogSchedule}(slug,scheduled_at,status,approved,content_sha256) VALUES(?,?,'scheduled',1,?) ON CONFLICT(slug) DO UPDATE SET scheduled_at=excluded.scheduled_at,status='scheduled',approved=1,content_sha256=excluded.content_sha256,updated_at=CURRENT_TIMESTAMP,published_at=NULL`).bind(slug,new Date(time).toISOString(),hash).run();return {slug,scheduledAt:new Date(time).toISOString(),approved:true};
}
export async function cancelBlogSchedule(db,slug){
 await ensurePublishScheduler(db);
 const r=await db.prepare(`UPDATE ${TABLES.blogSchedule} SET status='cancelled',approved=0,updated_at=CURRENT_TIMESTAMP WHERE slug=? AND status='scheduled'`).bind(slug).run();
 await db.prepare(`UPDATE ${TABLES.blogLocaleSchedule} SET status='cancelled',approved=0,updated_at=CURRENT_TIMESTAMP WHERE slug=? AND status='scheduled'`).bind(slug).run();
 return {cancelled:Number(r.meta?.changes||0)===1};
}
