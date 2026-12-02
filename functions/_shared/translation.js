import { blogCard, blogHtml } from "./blog-renderer.js";
import {
  defaultLanguageConfig,
  defaultTranslationConfig,
  loadSiteSetting,
  normalizeLanguageConfig,
  normalizeTranslationConfig
} from "./site-settings.js";
import { machineTranslatePayload } from "./translation-providers.js";
import { ensureTranslationSchema } from "./translation-schema.js";
import { applyTranslationOverride } from "./translation-approval.js";

export { ensureTranslationSchema, TRANSLATION_SCHEMA } from "./translation-schema.js";
export { applyTranslationOverride } from "./translation-approval.js";

// Keep the historical import surface stable while provider implementation
// lives in its own module.
export { machineTranslatePayload } from "./translation-providers.js";

const clean = (value, max = 12000) => String(value ?? "").replace(/\0/g, "").trim().slice(0, max);
const json = (value, fallback) => {
  try { return typeof value === "string" ? JSON.parse(value || JSON.stringify(fallback)) : (value ?? fallback); }
  catch { return fallback; }
};

async function sha256(value) {
  const bytes = new TextEncoder().encode(value);
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

async function languageAndTranslationSettings(db) {
  const languageRaw = await loadSiteSetting(db, "language_config", defaultLanguageConfig());
  const languages = normalizeLanguageConfig(languageRaw.value);
  const translationRaw = await loadSiteSetting(db, "translation_config", defaultTranslationConfig());
  const translation = normalizeTranslationConfig(translationRaw.value, languages);
  return { languages, translation };
}

export async function readModelLocalePayload(db, id, locale) {
  await ensureTranslationSchema(db);
  const override = await db.prepare("SELECT translated_json FROM xuyi_translation_overrides WHERE resource_id=? AND locale=?").bind(id,locale).first();
  if (override) return json(override.translated_json,{});
  const source = await db.prepare("SELECT source_json FROM xuyi_translation_sources WHERE resource_id=?").bind(id).first();
  return source ? json(source.source_json,{}) : null;
}
export async function queueModelTranslationJobs(db, modelId, { force = false } = {}) {
  await ensureTranslationSchema(db);
  const model = await db.prepare("SELECT resource_id,source_json FROM xuyi_translation_sources WHERE resource_id=?").bind(modelId).first();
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
    const existing = await db.prepare("SELECT source_hash,status FROM translation_jobs WHERE id=?").bind(id).first();
    if (existing?.source_hash === sourceHash && !force) continue;
    await db.prepare(`INSERT INTO translation_jobs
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
  const row = await db.prepare("SELECT status,content_json FROM xuyi_blog_posts WHERE slug=?").bind(blogSlug).first();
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
    const existing = await db.prepare("SELECT source_hash FROM translation_jobs WHERE id=?").bind(id).first();
    if (existing?.source_hash === sourceHash && !force) continue;
    await db.prepare("INSERT INTO translation_jobs (id,resource_type,resource_id,source_locale,target_locale,source_hash,source_json,translated_json,provider,status,error_message,updated_at) VALUES (?,'blog',?,?,?,?,?,'{}',?,'queued','',CURRENT_TIMESTAMP) ON CONFLICT(id) DO UPDATE SET source_hash=excluded.source_hash,source_json=excluded.source_json,translated_json='{}',provider=excluded.provider,status='queued',error_message='',updated_at=CURRENT_TIMESTAMP,reviewed_at=NULL")
      .bind(id,resourceId,sourceLocale,target.code,sourceHash,sourceJson,translation.provider).run();
    queued++;
  }
  return { queued, sourceLocale, slug: blogSlug };
}
async function processQueuedTranslationJobs(db, resourceType, resourceId, env, limit = 12) {
  await ensureTranslationSchema(db);
  const { translation } = await languageAndTranslationSettings(db);
  if (!translation.autoTranslate || translation.provider === "manual") {
    return { attempted: 0, completed: 0, review: 0, errors: 0, skipped: true };
  }
  const rows = await db.prepare("SELECT * FROM translation_jobs WHERE resource_type=? AND resource_id=? AND status='queued' ORDER BY target_locale LIMIT ?")
    .bind(resourceType, resourceId, Math.max(1, Math.min(30, Number(limit) || 12))).all();
  let completed = 0, review = 0, errors = 0;
  for (const job of rows.results || []) {
    await db.prepare("UPDATE translation_jobs SET status='translating',provider=?,error_message='',updated_at=CURRENT_TIMESTAMP WHERE id=?")
      .bind(translation.provider, job.id).run();
    try {
      const source = JSON.parse(job.source_json || "{}");
      const translated = await machineTranslatePayload(source, job.source_locale, job.target_locale, translation, env);
      if (translation.requireHumanReview) {
        await db.prepare("UPDATE translation_jobs SET translated_json=?,status='review',provider=?,updated_at=CURRENT_TIMESTAMP WHERE id=?")
          .bind(JSON.stringify(translated), translation.provider, job.id).run();
        review++;
      } else {
        await applyTranslationOverride(db, job, translated);
        completed++;
      }
    } catch (error) {
      errors++;
      await db.prepare("UPDATE translation_jobs SET status='error',error_message=?,updated_at=CURRENT_TIMESTAMP WHERE id=?")
        .bind(clean(error?.message || error, 2000), job.id).run();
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

export { languageAndTranslationSettings, json };
