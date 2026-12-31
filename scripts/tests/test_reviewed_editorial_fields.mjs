import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { DatabaseSync } from "node:sqlite";
import { readFile, unlink, writeFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const backendPath = fileURLToPath(new URL("../../functions/api/admin/blog-batch.js", import.meta.url));
const backendSource = await readFile(backendPath, "utf8");
let backendTestSource = backendSource
  .replace(
    /^import legacyApproval from .*?approved-digests\.json.*?\r?\nimport \{applyReviewedLegacy\} .*?reviewed-legacy-editorial\.js.*?\r?\n/m,
    "const legacyApproval = {};\nconst applyReviewedLegacy = async () => { throw new Error('legacy path is not used by this test'); };\n"
  )
  .replace(
    /^import \{ sortLocalizedBlogIndexByD1Order \} from .*?blog-renderer\.js.*?;\r?\n/m,
    "const sortLocalizedBlogIndexByD1Order = () => { throw new Error('blog index path is not used by this test'); };\n"
  )
  .replace(
    /^import \{ ensureBlogSchema, listBlogPosts \} from .*?blog-repository\.js.*?;\r?\n/m,
    "const ensureBlogSchema = async () => {}; const listBlogPosts = async () => [];\n"
  )
  .replace(
    /^import \{ ensureTranslationSchema \} from .*?translation\.js.*?;\r?\n/m,
    "const ensureTranslationSchema = async () => {};\n"
  )
  .replace(
    /^import \{ loadLanguageConfig, publicLanguages \} from .*?language-settings\.js.*?;\r?\n/m,
    "const loadLanguageConfig = async () => ({}); const publicLanguages = () => [];\n"
  )
  .replace(
    /^import \{ reviewedMediaFields, mergeReviewedMedia, readReviewedMedia, readMediaRevision, guardMediaRevision \} from .*?reviewed-media-fields\.js.*?;\r?\n/m,
    "const reviewedMediaFields = async () => {}; const mergeReviewedMedia = () => {}; const readReviewedMedia = async () => ({}); const readMediaRevision = async () => 0; const guardMediaRevision = () => {};\n"
  );
assert.notEqual(backendTestSource, backendSource, "test must only stub the unused legacy imports");
const backendTestPath = join(dirname(backendPath), ".blog-batch-reviewed-editorial-test-" + process.pid + ".mjs");
await writeFile(backendTestPath, backendTestSource, "utf8");
let onRequestPost;
try {
  ({ onRequestPost } = await import(pathToFileURL(backendTestPath).href + "?fixture=" + Date.now()));
} catch (error) {
  await unlink(backendTestPath).catch(() => {});
  throw error;
}

const SLUG = "cap-mould-review-fixture";
const ROUTE = "/news/" + SLUG + ".html";
const OLD = "¿Qué ocurre si la muestra no está identificada?";
const NEW = "¿Qué ocurre si la muestra no tiene número de cavidad?";
const AUTH = "offline-admin";

function fixture() {
  const sql = new DatabaseSync(":memory:");
  sql.exec(
    "CREATE TABLE site_state (key TEXT PRIMARY KEY, value TEXT NOT NULL DEFAULT '', updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);" +
    "CREATE TABLE xuyi_blog_posts (slug TEXT PRIMARY KEY, status TEXT NOT NULL, content_json TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, published_at TEXT);" +
    "CREATE TABLE xuyi_translation_overrides (resource_id TEXT NOT NULL, locale TEXT NOT NULL, translated_json TEXT NOT NULL, reviewed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY (resource_id, locale));" +
    "INSERT INTO site_state(key,value) VALUES ('publish_revision','74');"
  );

  function statement(query, params = []) {
    return {
      bind(...next) { return statement(query, next); },
      async first() { return sql.prepare(query).get(...params) ?? null; },
      async all() { return { results: sql.prepare(query).all(...params) }; },
      async run() {
        const result = sql.prepare(query).run(...params);
        return { meta: { changes: Number(result.changes ?? 0) } };
      },
      execute() {
        const prepared = sql.prepare(query);
        if (prepared.columns().length) return { results: prepared.all(...params) };
        const result = prepared.run(...params);
        return { results: [], meta: { changes: Number(result.changes ?? 0) } };
      }
    };
  }

  const db = {
    prepare: statement,
    async batch(statements) {
      sql.exec("BEGIN");
      try {
        const result = statements.map(item => item.execute());
        sql.exec("COMMIT");
        return result;
      } catch (error) {
        try { sql.exec("ROLLBACK"); } catch {}
        throw error;
      }
    }
  };
  return { sql, db, env: { ADMIN_TOKEN: AUTH, LEYA_DB: db } };
}

function post(slug, oldQuestion = OLD) {
  const faqs = [0, 1, 2, 3].map(index => ({
    question: index === 2 ? oldQuestion : "问题 " + index,
    answer: "回答 " + index
  }));
  return {
    slug,
    category: "news",
    title: "Reviewed mould fixture",
    faqs: { en: faqs.map(item => ({ ...item })), es: faqs.map(item => ({ ...item })) },
    editorial: {
      category: "news",
      faqs: { en: faqs.map(item => ({ ...item })), es: faqs.map(item => ({ ...item })) }
    },
    untouched: "owner-value"
  };
}

function seed(fixtureValue, slug, oldQuestion = OLD) {
  const savedPost = post(slug, oldQuestion);
  const override = {
    title: "Prueba de molde",
    mainHtml: "<section>FAQ: " + oldQuestion + "</section>"
  };
  fixtureValue.sql.prepare(
    "INSERT INTO xuyi_blog_posts(slug,status,content_json) VALUES(?,?,?)"
  ).run(slug, "published", JSON.stringify(savedPost));
  fixtureValue.sql.prepare(
    "INSERT INTO xuyi_translation_overrides(resource_id,locale,translated_json) VALUES(?,?,?)"
  ).run("page:/news/" + slug + ".html", "es", JSON.stringify(override));
  return { savedPost, override };
}

async function call(fixtureValue, payload) {
  const response = await onRequestPost({
    env: fixtureValue.env,
    request: new Request("https://fixture.invalid/api/admin/blog-batch", {
      method: "POST",
      headers: {
        authorization: "Bearer " + AUTH,
        "x-xuyi-publish-intent": "explicit-owner-approval",
        "content-type": "application/json"
      },
      body: JSON.stringify(payload)
    })
  });
  return { status: response.status, body: await response.json() };
}

function approvalPayload(plan, reorder = false) {
  const approval = reorder
    ? Object.fromEntries(Object.entries(plan.body.approval).reverse())
    : plan.body.approval;
  return {
    mode: "reviewed-editorial-fields-v1",
    action: "apply",
    slug: plan.body.slug,
    locale: "es",
    field: "faq.question",
    index: 2,
    expectedQuestion: OLD,
    replacementQuestion: NEW,
    approval,
    approvalDigest: plan.body.approvalDigest
  };
}

function digestValue(value) {
  function canonical(input) {
    if (Array.isArray(input)) return "[" + input.map(canonical).join(",") + "]";
    if (input && typeof input === "object") {
      return "{" + Object.keys(input).sort()
        .map(key => JSON.stringify(key) + ":" + canonical(input[key])).join(",") + "}";
    }
    return JSON.stringify(input);
  }
  return createHash("sha256").update(canonical(value), "utf8").digest("hex");
}

const f = fixture();
try {
  const seeded = seed(f, SLUG);
  const beforePost = f.sql.prepare("SELECT content_json FROM xuyi_blog_posts WHERE slug=?").get(SLUG).content_json;
  const beforeOverride = f.sql.prepare("SELECT translated_json FROM xuyi_translation_overrides WHERE resource_id=? AND locale=?").get("page:" + ROUTE, "es").translated_json;

  const plan = await call(f, {
    mode: "reviewed-editorial-fields-v1",
    action: "plan",
    slug: SLUG,
    locale: "es",
    field: "faq.question",
    index: 2,
    expectedQuestion: OLD,
    replacementQuestion: NEW
  });
  assert.equal(plan.status, 200, JSON.stringify(plan.body));
  assert.equal(plan.body.action, "plan");
  assert.equal(plan.body.changed, 0);
  assert.equal(plan.body.publishRevision, 74);
  assert.equal(f.sql.prepare("SELECT content_json FROM xuyi_blog_posts WHERE slug=?").get(SLUG).content_json, beforePost);
  assert.equal(f.sql.prepare("SELECT translated_json FROM xuyi_translation_overrides WHERE resource_id=? AND locale=?").get("page:" + ROUTE, "es").translated_json, beforeOverride);

  const apply = await call(f, approvalPayload(plan, true));
  assert.equal(apply.status, 200, JSON.stringify(apply.body));
  assert.equal(apply.body.action, "apply");
  assert.equal(apply.body.changed, 1);
  assert.equal(apply.body.publishRevision, 75);

  const afterPost = f.sql.prepare("SELECT content_json FROM xuyi_blog_posts WHERE slug=?").get(SLUG).content_json;
  const afterOverride = f.sql.prepare("SELECT translated_json FROM xuyi_translation_overrides WHERE resource_id=? AND locale=?").get("page:" + ROUTE, "es").translated_json;
  const afterPostObject = JSON.parse(afterPost);
  const afterOverrideObject = JSON.parse(afterOverride);
  assert.equal(afterPostObject.faqs.es[2].question, NEW);
  assert.equal(afterPostObject.editorial.faqs.es[2].question, NEW);
  assert.equal(afterPostObject.untouched, seeded.savedPost.untouched);
  assert.equal(afterOverrideObject.mainHtml, "<section>FAQ: " + NEW + "</section>");
  assert.equal(apply.body.after.postSha256, digestValue(afterPost));
  assert.equal(apply.body.after.overrideSha256, digestValue(afterOverride));
  assert.equal(f.sql.prepare("SELECT value FROM site_state WHERE key='publish_revision'").get().value, "75");

  const repeated = await call(f, approvalPayload(plan, true));
  assert.equal(repeated.status, 409, JSON.stringify(repeated.body));
  assert.equal(f.sql.prepare("SELECT value FROM site_state WHERE key='publish_revision'").get().value, "75");

  const stale = await call(f, {
    ...approvalPayload(plan),
    approvalDigest: "0".repeat(64)
  });
  assert.equal(stale.status, 409, JSON.stringify(stale.body));

  const second = "cap-mould-review-concurrency";
  seed(f, second);
  const secondPlan = await call(f, {
    mode: "reviewed-editorial-fields-v1",
    action: "plan",
    slug: second,
    locale: "es",
    field: "faq.question",
    index: 2,
    expectedQuestion: OLD,
    replacementQuestion: NEW
  });
  assert.equal(secondPlan.status, 200, JSON.stringify(secondPlan.body));
  const ownerEdit = post(second, OLD);
  ownerEdit.untouched = "owner-edited-after-plan";
  f.sql.prepare("UPDATE xuyi_blog_posts SET content_json=? WHERE slug=?")
    .run(JSON.stringify(ownerEdit), second);
  const concurrent = await call(f, approvalPayload({ body: { ...secondPlan.body, slug: second } }, true));
  assert.equal(concurrent.status, 409, JSON.stringify(concurrent.body));
  assert.equal(f.sql.prepare("SELECT value FROM site_state WHERE key='publish_revision'").get().value, "75");

  const third = "cap-mould-review-rollback";
  seed(f, third);
  const thirdPlan = await call(f, {
    mode: "reviewed-editorial-fields-v1",
    action: "plan",
    slug: third,
    locale: "es",
    field: "faq.question",
    index: 2,
    expectedQuestion: OLD,
    replacementQuestion: NEW
  });
  assert.equal(thirdPlan.status, 200, JSON.stringify(thirdPlan.body));
  const thirdBeforePost = f.sql.prepare("SELECT content_json FROM xuyi_blog_posts WHERE slug=?").get(third).content_json;
  const thirdBeforeOverride = f.sql.prepare("SELECT translated_json FROM xuyi_translation_overrides WHERE resource_id=? AND locale=?").get("page:/news/" + third + ".html", "es").translated_json;
  f.sql.exec("CREATE TRIGGER fail_review_override BEFORE UPDATE ON xuyi_translation_overrides BEGIN SELECT RAISE(ABORT, 'test rollback'); END");
  const rollback = await call(f, {
    ...approvalPayload({ body: { ...thirdPlan.body, slug: third } }, true),
    slug: third
  });
  assert.equal(rollback.status, 500, JSON.stringify(rollback.body));
  assert.equal(f.sql.prepare("SELECT content_json FROM xuyi_blog_posts WHERE slug=?").get(third).content_json, thirdBeforePost);
  assert.equal(f.sql.prepare("SELECT translated_json FROM xuyi_translation_overrides WHERE resource_id=? AND locale=?").get("page:/news/" + third + ".html", "es").translated_json, thirdBeforeOverride);
  assert.equal(f.sql.prepare("SELECT value FROM site_state WHERE key='publish_revision'").get().value, "75");

  // Metadata is edited through the same reviewed CAS transaction as body
  // fields.  It must update the English post, the structured Spanish source
  // and the Spanish page override without requiring the values to occur in
  // rendered HTML.
  const metaFixture = fixture();
  try {
    const metaSlug = "cap-mould-meta-fixture";
    const oldEn = "An old English description that is too long and not concise.";
    const oldEs = "Descripción española antigua que debe sustituirse.";
    const oldOverride = "An old translated description that leaked into Spanish metadata.";
    const newEn = "Compare cap mould quotations by output, machine fit and trial evidence.";
    const newEs = "Compare cotizaciones de moldes de tapas por producción, máquina y pruebas.";
    const sections = Array.from({ length: 7 }, (_, index) => ({ heading: "Sección " + index, paragraph: "Contenido " + index }));
    const metaPost = {
      slug: metaSlug, category: "news", title: "Metadata fixture", description: oldEn,
      sections: { en: sections.map(item => ({ ...item })), es: sections.map(item => ({ ...item })) },
      editorial: {
        description: { en: oldEn, es: oldEs },
        sections: { en: sections.map(item => ({ ...item })), es: sections.map(item => ({ ...item })) }
      },
      untouched: "keep-me"
    };
    const metaOverride = { description: oldOverride, mainHtml: "<p>Contenido 0</p><p>Contenido 0</p>" };
    metaFixture.sql.prepare("INSERT INTO xuyi_blog_posts(slug,status,content_json) VALUES(?,?,?)")
      .run(metaSlug, "published", JSON.stringify(metaPost));
    metaFixture.sql.prepare("INSERT INTO xuyi_translation_overrides(resource_id,locale,translated_json) VALUES(?,?,?)")
      .run("page:/news/" + metaSlug + ".html", "es", JSON.stringify(metaOverride));
    const metadataItem = {
      slug: metaSlug, locale: "es", sections: [
        { locale: "en", index: 0, expectedParagraph: "Contenido 0", replacementParagraph: "English reviewed section" },
        { locale: "es", index: 0, expectedParagraph: "Contenido 0", replacementParagraph: "Sección española revisada" }
      ], fields: [
        { path: "descriptionEn", expected: oldEn, replacement: newEn },
        { path: "descriptionEs", expected: oldEs, replacement: newEs },
        { path: "translation.description", expected: oldOverride, replacement: newEs }
      ]
    };
    const metaPlan = await call(metaFixture, { mode: "reviewed-editorial-content-v1", action: "plan", items: [metadataItem] });
    assert.equal(metaPlan.status, 200, JSON.stringify(metaPlan.body));
    assert.equal(metaPlan.body.action, "plan");
    assert.equal(metaPlan.body.changed, 0);
    const badApproval = await call(metaFixture, {
      mode: "reviewed-editorial-content-v1", action: "apply", items: [metadataItem],
      approval: metaPlan.body.approval, approvalDigest: "0".repeat(64)
    });
    assert.equal(badApproval.status, 409, JSON.stringify(badApproval.body));
    assert.equal(metaFixture.sql.prepare("SELECT value FROM site_state WHERE key='publish_revision'").get().value, "74");
    const metaApply = await call(metaFixture, {
      mode: "reviewed-editorial-content-v1", action: "apply", items: [metadataItem],
      approval: metaPlan.body.approval, approvalDigest: metaPlan.body.approvalDigest
    });
    assert.equal(metaApply.status, 200, JSON.stringify(metaApply.body));
    assert.equal(metaApply.body.changed, 1);
    assert.equal(metaApply.body.publishRevision, 75);
    const metaAfter = JSON.parse(metaFixture.sql.prepare("SELECT content_json FROM xuyi_blog_posts WHERE slug=?").get(metaSlug).content_json);
    const metaOverrideAfter = JSON.parse(metaFixture.sql.prepare("SELECT translated_json FROM xuyi_translation_overrides WHERE resource_id=? AND locale=?").get("page:/news/" + metaSlug + ".html", "es").translated_json);
    assert.equal(metaAfter.description, newEn);
    assert.equal(metaAfter.editorial.description.en, newEn);
    assert.equal(metaAfter.editorial.description.es, newEs);
    assert.equal(metaAfter.sections.en[0].paragraph, "English reviewed section");
    assert.equal(metaAfter.sections.es[0].paragraph, "Sección española revisada");
    assert.equal(metaAfter.editorial.sections.en[0].paragraph, "English reviewed section");
    assert.equal(metaAfter.editorial.sections.es[0].paragraph, "Sección española revisada");
    assert.equal(metaAfter.untouched, "keep-me");
    assert.equal(metaOverrideAfter.description, newEs);
    assert.equal(metaOverrideAfter.mainHtml, "<p>Sección española revisada</p><p>Sección española revisada</p>");
  } finally {
    metaFixture.sql.close();
  }
} finally {
  f.sql.close();
  await unlink(backendTestPath).catch(() => {});
}
console.log("LEYA_REVIEWED_EDITORIAL_FIELDS_D1_ATOMIC_OK plan/apply/CAS/repeat/concurrency/rollback");
