// Queue schema and scheduler policy. Automatic execution is intentionally disabled;
// queue tables remain available for explicit, authenticated manual operations.
import { TABLES } from "./table-names.js";
// LEGACY COMPATIBILITY ONLY: import publish-queue.js for the canonical name.
import {publishableLanguageCodes} from "./language-settings.js";
const TASKS_SQL=`CREATE TABLE IF NOT EXISTS ${TABLES.publishTasks} (id TEXT PRIMARY KEY,content_type TEXT NOT NULL CHECK(content_type IN ('reviews','blog')),name TEXT NOT NULL,enabled INTEGER NOT NULL DEFAULT 1 CHECK(enabled IN (0,1)),timezone TEXT NOT NULL DEFAULT 'Asia/Shanghai',schedule_time TEXT NOT NULL,daily_limit INTEGER NOT NULL DEFAULT 1,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)`;
const RUNS_SQL=`CREATE TABLE IF NOT EXISTS ${TABLES.publishRuns} (id TEXT PRIMARY KEY,task_id TEXT NOT NULL,scheduled_for TEXT NOT NULL,started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,finished_at TEXT,status TEXT NOT NULL CHECK(status IN ('running','success','partial','failed')),published_count INTEGER NOT NULL DEFAULT 0,skipped_count INTEGER NOT NULL DEFAULT 0,error TEXT NOT NULL DEFAULT '',UNIQUE(task_id,scheduled_for))`;
const BLOG_QUEUE_SQL=`CREATE TABLE IF NOT EXISTS ${TABLES.blogSchedule} (slug TEXT PRIMARY KEY,scheduled_at TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'scheduled' CHECK(status IN ('scheduled','published','cancelled','needs_review')),approved INTEGER NOT NULL DEFAULT 0 CHECK(approved IN (0,1)),content_sha256 TEXT NOT NULL,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,published_at TEXT)`;
const BLOG_LOCALE_QUEUE_SQL=`CREATE TABLE IF NOT EXISTS ${TABLES.blogLocaleSchedule} (slug TEXT NOT NULL,locale TEXT NOT NULL,scheduled_at TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'scheduled' CHECK(status IN ('scheduled','published','cancelled','needs_review')),approved INTEGER NOT NULL DEFAULT 0 CHECK(approved IN (0,1)),payload_json TEXT NOT NULL,content_sha256 TEXT NOT NULL,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,published_at TEXT,PRIMARY KEY(slug,locale))`;
// Automatic publication is retired. Queue tables/history remain available
// for manual planning, but every execution path fails closed.
export const AUTOMATIC_PUBLICATION_ENABLED=false;
const DEFAULTS=[{id:"reviews-daily",content_type:"reviews",name:"产品评价发布队列（手动）",enabled:0,timezone:"Asia/Shanghai",schedule_time:"09:17",daily_limit:3},{id:"blog-daily",content_type:"blog",name:"Blog 发布队列（手动）",enabled:0,timezone:"Asia/Shanghai",schedule_time:"00:00",daily_limit:3}];
async function ensureLocaleQueue(db){
 const row=await db.prepare(`SELECT sql FROM sqlite_master WHERE type='table' AND name='${TABLES.blogLocaleSchedule}'`).first();
 const sql=String(row?.sql||"").toLowerCase();
 if(sql&&sql.includes("locale in ('es','pt','ru','tr')")){
  const legacy=`${TABLES.blogLocaleSchedule}_legacy`;
  const legacyRow=await db.prepare("SELECT name FROM sqlite_master WHERE type='table' AND name=?").bind(legacy).first();
  if(!legacyRow)await db.prepare(`ALTER TABLE ${TABLES.blogLocaleSchedule} RENAME TO `+legacy).run();
  await db.prepare(BLOG_LOCALE_QUEUE_SQL).run();
  await db.prepare(`INSERT OR IGNORE INTO ${TABLES.blogLocaleSchedule}(slug,locale,scheduled_at,status,approved,payload_json,content_sha256,created_at,updated_at,published_at) SELECT slug,locale,scheduled_at,status,approved,payload_json,content_sha256,created_at,updated_at,published_at FROM `+legacy).run();
  await db.prepare("DROP TABLE "+legacy).run();
 }else await db.prepare(BLOG_LOCALE_QUEUE_SQL).run();
}
export async function localizedBlogLocales(db){return publishableLanguageCodes(db,{excludeSource:true});}
export async function ensurePublishScheduler(db){
 await db.prepare(TASKS_SQL).run();await db.prepare(RUNS_SQL).run();await db.prepare(BLOG_QUEUE_SQL).run();await ensureLocaleQueue(db);
 await db.prepare(`CREATE INDEX IF NOT EXISTS idx_${TABLES.blogSchedule}_due ON ${TABLES.blogSchedule}(status,scheduled_at)`).run();
 await db.prepare(`CREATE INDEX IF NOT EXISTS idx_${TABLES.blogLocaleSchedule}_due ON ${TABLES.blogLocaleSchedule}(status,scheduled_at,slug)`).run();
 for(const t of DEFAULTS)await db.prepare(`INSERT OR IGNORE INTO ${TABLES.publishTasks}(id,content_type,name,enabled,timezone,schedule_time,daily_limit) VALUES(?,?,?,?,?,?,?)`).bind(t.id,t.content_type,t.name,t.enabled,t.timezone,t.schedule_time,t.daily_limit).run();
 await db.prepare(`UPDATE ${TABLES.publishTasks} SET enabled=0 WHERE enabled<>0`).run();
 }