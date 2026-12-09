// Translation queue and job orchestration.
//
// D1 schema, approval writes and provider payloads are deliberately kept in
// their own modules; this file only coordinates queue state transitions.

import { blogCard, blogHtml } from "./blog-renderer.js";
import { machineTranslatePayload } from "./translation-providers.js";
import { ensureTranslationSchema } from "./translation-schema.js";
import { applyTranslationOverride, TranslationConflict, jobVersionWhere, jobVersionArgs } from "./translation-approval.js";
import { clean, json, languageAndTranslationSettings, sha256 } from "./translation-core.js";
import { TABLES } from "./table-names.js";

export async function readModelLocalePayload(db, id, locale) {
  await ensureTranslationSchema(db);
  const override = await db.prepare(`SELECT translated_json FROM ${TABLES.translationOverrides} WHERE resource_id=? AND locale=?`).bind(id,locale).first();
  if (override) return json(override.translated_json,{});
  const source = await db.prepare(`SELECT source_json FROM ${TABLES.translationSources} WHERE resource_id=?`).bind(id).first();
  return source ? json(source.source_json,{}) : null;
}
export async function queueModelTranslationJobs(db, modelId, { force = false } = {}) {
  await ensureTranslationSchema(db);
  const model = await db.prepare(`SELECT resource_id,source_json FROM ${TABLES.translationSources} WHERE resource_id=?`).bind(modelId).first();
  if (!model) throw new Error("XUYI product source not found in D1. Import product sources first.");
  const { languages, translation } = await languageAndTranslationSettings(db);
  if (!translation.autoQueue && !force) return { queued: 0, skipped: true };
  const sourceLocale = translation.sourceLocale;
  const sourcePayload = json(model.source_json,{});
  const sourceJson = JSON.stringify(sourcePayload);
  const sourceHash = await sha256(sourceJson);
  let queued = 0;
  for (const target of languages.languages.filter(item => item.enabled && item.code !== sourceLocale)) {
    const id = "tr_" + (await sha256("product|" + modelId + "|" + sourceLocale + "|" + target.code)).slice(0, 24);
    const existing = await db.prepare(`SELECT source_hash,status FROM ${TABLES.translationJobs} WHERE id=?`).bind(id).first();
    if (existing?.source_hash === sourceHash && !force) continue;
    await db.prepare(`INSERT INTO ${TABLES.translationJobs}
      (id,resource_type,resource_id,source_locale,target_locale,source_hash,source_json,translated_json,provider,status,error_message,updated_at)
      VALUES (?,'product',?,?,?,?,?,'{}',?,'queued','',CURRENT_TIMESTAMP)
      ON CONFLICT(id) DO UPDATE SET source_hash=excluded.source_hash,source_json=excluded.source_json,
      translated_json='{}',provider=excluded.provider,status='queued',error_message='',updated_at=CURRENT_TIMESTAMP,reviewed_at=NULL`)
      .bind(id,modelId,sourceLocale,target.code,sourceHash,sourceJson,translation.provider).run();
    queued++;
  }
  return { queued,sourceLocale,model:sourcePayload?.localization?.name||modelId };
}

export async function queueBlogTranslationJobs(db, slug, { force = false } = {}) {
  await ensureTranslationSchema(db);
  const blogSlug = clean(slug, 140).toLowerCase();
  if (!/^[a-z0-9](?:[a-z0-9-]{1,118}[a-z0-9])?$/.test(blogSlug)) throw new Error("Invalid Blog slug");
  const row = await db.prepare(`SELECT status,content_json FROM ${TABLES.blogPosts} WHERE slug=?`).bind(blogSlug).first();
  if (!row) throw new Error("Blog article not found in D1");
  if (row.status !== "published") throw new Error("Only a published Blog article can enter the translation workflow");
  let post; try { post = JSON.parse(row.content_json || "{}"); } catch { throw new Error("Blog source JSON is invalid"); }
  const resourceId = "page:/blog/" + blogSlug + "/";
  const sourcePayload = { title: String(post.title || ""), description: String(post.description || ""), mainHtml: blogHtml({ ...post, slug: blogSlug }), indexCardHtml: blogCard({ ...post, slug: blogSlug }) };
  if (sourcePayload.title.length < 12 || sourcePayload.description.length < 25 || sourcePayload.mainHtml.length < 1000) {
    throw new Error("Published Blog source is incomplete");
  }
  const { languages, translation } = await languageAndTranslationSettings(db);
  if (!translation.autoQueue && !force) return { queued: 0, skipped: true };
  const sourceLocale = translation.sourceLocale;
  const sourceJson = JSON.stringify(sourcePayload);
  const sourceHash = await sha256(sourceJson);
  let queued = 0;
  for (const target of languages.languages.filter(item => item.enabled && item.code !== sourceLocale)) {
    const id = "tr_" + (await sha256("blog|" + resourceId + "|" + sourceLocale + "|" + target.code)).slice(0, 24);
    const existing = await db.prepare(`SELECT source_hash FROM ${TABLES.translationJobs} WHERE id=?`).bind(id).first();
    if (existing?.source_hash === sourceHash && !force) continue;
    await db.prepare(`INSERT INTO ${TABLES.translationJobs} (id,resource_type,resource_id,source_locale,target_locale,source_hash,source_json,translated_json,provider,status,error_message,updated_at) VALUES (?,'blog',?,?,?,?,?,'{}',?,'queued','',CURRENT_TIMESTAMP) ON CONFLICT(id) DO UPDATE SET source_hash=excluded.source_hash,source_json=excluded.source_json,translated_json='{}',provider=excluded.provider,status='queued',error_message='',updated_at=CURRENT_TIMESTAMP,reviewed_at=NULL`)
      .bind(id,resourceId,sourceLocale,target.code,sourceHash,sourceJson,translation.provider).run();
    queued++;
  }
  return { queued, sourceLocale, slug: blogSlug };
}
// Claim the exact version read, and return the actual stored version. A second
// worker must not join an already-running translation or overwrite its result.
export async function claimTranslationJob(db,job,provider) {
  const claimed=await db.prepare(`UPDATE ${TABLES.translationJobs} SET status='translating',provider=?,error_message='',updated_at=CURRENT_TIMESTAMP
    WHERE ${jobVersionWhere} AND status<>'translating' RETURNING *`).bind(provider,...jobVersionArgs(job)).first();
  if(!claimed) throw new TranslationConflict("Translation job changed or is already running; retry with the current job");
  return claimed;
}
export async function saveTranslationForReview(db,job,translated) {
  const result=await db.prepare(`UPDATE ${TABLES.translationJobs} SET translated_json=?,status='review',updated_at=CURRENT_TIMESTAMP
    WHERE ${jobVersionWhere}`).bind(JSON.stringify(translated),...jobVersionArgs(job)).run();
  if(result.meta?.changes!==1) throw new TranslationConflict("Translation job changed during review; no overwrite was applied");
}
export async function recordTranslationFailure(db,job,pending,error) {
  // If the editor replaced our job we no longer own its status. An index
  // conflict with our claim still intact is retryable, not a provider failure.
  if(error instanceof TranslationConflict) {
    await db.prepare(`UPDATE ${TABLES.translationJobs} SET status=?,provider=?,error_message=?,updated_at=?
      WHERE ${jobVersionWhere}`).bind(pending.status,pending.provider,pending.error_message,pending.updated_at,...jobVersionArgs(job)).run();
  } else {
    await db.prepare(`UPDATE ${TABLES.translationJobs} SET status='error',error_message=?,updated_at=CURRENT_TIMESTAMP
      WHERE ${jobVersionWhere}`).bind(clean(error?.message || error,2000),...jobVersionArgs(job)).run();
  }
}
async function processQueuedTranslationJobs(db, resourceType, resourceId, env, limit = 12) {
  await ensureTranslationSchema(db);
  const { translation } = await languageAndTranslationSettings(db);
  if (!translation.autoTranslate || translation.provider === "manual") {
    return { attempted: 0, completed: 0, review: 0, errors: 0, skipped: true };
  }
  const rows = await db.prepare(`SELECT * FROM ${TABLES.translationJobs} WHERE resource_type=? AND resource_id=? AND status='queued' ORDER BY target_locale LIMIT ?`)
    .bind(resourceType, resourceId, Math.max(1, Math.min(30, Number(limit) || 12))).all();
  let completed = 0, review = 0, errors = 0;
  for (const pending of rows.results || []) {
    let job;
    try {
      job=await claimTranslationJob(db,pending,translation.provider);
      const source=JSON.parse(job.source_json || "{}");
      const translated=await machineTranslatePayload(source,job.source_locale,job.target_locale,translation,env);
      if(translation.requireHumanReview) {
        await saveTranslationForReview(db,job,translated);
        review++;
      } else {
        await applyTranslationOverride(db,job,translated);
        completed++;
      }
    } catch(error) {
      errors++;
      if(job) await recordTranslationFailure(db,job,pending,error);
      else if(!(error instanceof TranslationConflict)) throw error;
    }
  }
  return { attempted: (rows.results || []).length, completed, review, errors, skipped: false };
}

export async function autoTranslateQueuedModelJobs(db, modelId, env, limit = 12) {
  return processQueuedTranslationJobs(db, "product", modelId, env, limit);
}

export async function autoTranslateQueuedBlogJobs(db, slug, env, limit = 12) {
  const blogSlug = clean(slug, 140).toLowerCase();
  if (!/^[a-z0-9](?:[a-z0-9-]{1,118}[a-z0-9])?$/.test(blogSlug)) throw new Error("Invalid Blog slug");
  return processQueuedTranslationJobs(db, "blog", "page:/blog/" + blogSlug + "/", env, limit);
}



