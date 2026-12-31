import legacyApproval from "../../../content_batches/reviewed-legacy24/approved-digests.json";
import {applyReviewedLegacy} from "../../_shared/reviewed-legacy-editorial.js";
import { TABLES } from "../../_shared/table-names.js";
// Single reviewed Blog batch writer. D1 remains the only content authority.
// The endpoint is generic and follows the configured publish-ready locales.
// Existing D1 records are never overwritten by a batch rerun.
import { authorizedReviewedBlogBatchRequest } from "../../_shared/build-auth.js";
import { ensureBlogSchema, listBlogPosts } from "../../_shared/blog-repository.js";
import { sortLocalizedBlogIndexByD1Order } from "../../_shared/blog-renderer.js";
import { ensureTranslationSchema } from "../../_shared/translation.js";
import { check, finishReview, mouldRouteForPost, readOverride, ReviewedConflict, writeOverride } from "../../_shared/reviewed-batch.js";
import { loadLanguageConfig, publicLanguages } from "../../_shared/language-settings.js";
import { reviewedMediaFields, mergeReviewedMedia, readReviewedMedia, readMediaRevision, guardMediaRevision } from "../../_shared/reviewed-media-fields.js";

const reply = (body, status = 200) => Response.json(body, {
  status,
  headers: { "cache-control": "no-store", "x-robots-tag": "noindex,nofollow,noarchive" }
});
const count = (value, part) => String(value).split(part).length - 1;
const countPattern = (value, pattern) => String(value).match(pattern)?.length || 0;
const hasClass = (html, className) => new RegExp(`<[^>]+\\bclass="[^"]*\\b${className}\\b[^"]*"[^>]*>`, "i").test(String(html));
const unsafeHtml = /<\s*(?:script|iframe|object|embed|form|style|link|base|meta|svg|math|template)\b|\bon[a-z-]+\s*=|\bsrcdoc\s*=|(?:javascript|vbscript|data)\s*:/i;
const slugPattern = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;

function configuredLocales(config) {
  return publicLanguages(config).filter(item => item.code !== config.sourceLocale).map(item => item.code);
}

function validatePayload(payload, locales) {
  if (!payload || !Array.isArray(payload.posts) || payload.posts.length < 1 || payload.posts.length > 12 ||
      !Array.isArray(payload.translations) || !Array.isArray(payload.indexCards)) {
    throw Error("A reviewed Blog batch must contain posts, translations and index cards.");
  }
  const expected = new Set();
  for (const item of payload.posts) {
    const slug = String(item?.slug || "");
    const post = item?.post;
    if (!slugPattern.test(slug) || expected.has(slug) || post?.slug !== slug) throw Error("Unexpected or duplicate reviewed article: " + slug);
    if (typeof post.title !== "string" || post.title.length < 12 ||
        typeof post.description !== "string" || post.description.length < 25 ||
        typeof post.intro !== "string" || post.intro.length < 50 ||
        !/^\/(?:assets\/(?:blog|editorial|curated-hd|products)|media\/(?:blog|ppt|excel))\/[a-z0-9_-]+\.webp$/.test(String(post.cover || "")) ||
        !Array.isArray(post.sections) || post.sections.length !== 7 || post.sections.some(section => String(section?.paragraph || "").length < 650) ||
        !Array.isArray(post.checklist) || post.checklist.length !== 10 ||
        !Array.isArray(post.faqs) || post.faqs.length !== 4 ||
        !Array.isArray(post.related) || post.related.length !== 3 ||
        !Array.isArray(post.product_notes) || post.product_notes.length !== 3 ||
        JSON.stringify(post).length > 100000) {
      throw Error("Reviewed article content failed validation: " + slug);
    }
    expected.add(slug);
  }
  const expectedCells = expected.size * locales.length;
  if (payload.translations.length !== expectedCells || payload.indexCards.length !== expectedCells) {
    throw Error("The batch must contain one reviewed article page and one index card for every configured publish-ready locale.");
  }

  const seenTranslations = new Set();
  for (const item of payload.translations) {
    const route = String(item?.route || "");
    const match = /^\/blog\/([a-z0-9-]+)\/$/.exec(route);
    const locale = String(item?.locale || "");
    const key = route + "|" + locale;
    const html = String(item?.mainHtml || "");
    const requiredPageMarkers = [
      '<section class="page-intro">',
      '<h1>',
      '<section class="section blog-editorial">',
      'class="blog-detail__cover"',
      'class="blog-editorial__body"',
      'class="blog-meta"',
      'class="blog-editorial__cta"'
    ];
    if (!match || !expected.has(match[1]) || !locales.includes(locale) || seenTranslations.has(key) ||
        String(item?.title || "").length < 12 || String(item?.description || "").length < 25 ||
        html.length < 5000 || html.length > 250000 || unsafeHtml.test(html) ||
        (!requiredPageMarkers.every(marker => marker.startsWith("class=") ? hasClass(html, marker.slice(7, -1)) : html.includes(marker))) ||
        count(html, 'id="primary-sources"') !== 1 || count(html, 'class="blog-editorial__product-link"') !== 3 ||
        count(html, 'class="blog-related__item"') !== 3 || count(html, 'class="blog-buyer-matrix"') !== 1 || count(html, "<details>") !== 4) {
      throw Error("Reviewed translation failed validation: " + key);
    }
    seenTranslations.add(key);
  }
  for (const slug of expected) for (const locale of locales) {
    if (!seenTranslations.has("/blog/" + slug + "/|" + locale)) throw Error("Missing reviewed translation: " + slug + "|" + locale);
  }

  const seenCards = new Set();
  for (const item of payload.indexCards) {
    const slug = String(item?.slug || "");
    const locale = String(item?.locale || "");
    const key = slug + "|" + locale;
    const html = String(item?.html || "");
    const hrefPattern = new RegExp('href="(?:/[^"]+)?/blog/' + slug + '/"', "g");
    if (!expected.has(slug) || !locales.includes(locale) || seenCards.has(key) || html.length < 100 || html.length > 10000 ||
        unsafeHtml.test(html) || !html.startsWith('<article class="news-card">') || !html.endsWith("</article>") || countPattern(html, hrefPattern) !== 3) {
      throw Error("Reviewed index card failed validation: " + key);
    }
    seenCards.add(key);
  }
  for (const slug of expected) for (const locale of locales) {
    if (!seenCards.has(slug + "|" + locale)) throw Error("Missing reviewed index card: " + slug + "|" + locale);
  }
  return [...expected];
}

function contentForTranslation(item) {
  return JSON.stringify({ title: item.title, description: item.description, mainHtml: item.mainHtml });
}

// LEYA MOULD keeps its mould-news articles in the same reviewed D1 Blog table
// as the water-cup project, but renders them through the mould template's
// canonical /news/*.html (or /Bottle-Cap-Machine/*.html) routes.  The water-cup
// batch contract also carries localized index HTML; that contract is not the
// source of truth for this site's bilingual mould renderer because the full
// English/Spanish editorial object is stored on the D1 post itself.  Keeping
// this explicit mode here avoids forcing a placeholder /blog/ index override
// into the mould site and lets the normal snapshot/build pipeline publish it.
function isMouldEditorialPost(post) {
  const category = String(post?.editorial?.category || post?.category || "").toLowerCase();
  return category === "news" || category === "machine" || category === "machines" || category === "cap-machine";
}

// The LEYA renderer sends unspecified/legacy categories to News. They cannot
// enter the old generic insert path and bypass a fresh media review. Existing
// exact published reruns remain unchanged, including their historical labels.
function categoryOf(value){
 // New writer inputs must use the exact shared canonical spelling. Legacy
 // aliases, case-folding and trimming disagree across the stored route and
 // renderer projections, so only old byte-identical reruns retain them.
 return value==="news"||value==="machine"?value:null;
}
function requireNewMouldCategories(post){
 // Only the flat canonical row is valid for new automatic publication.
 // The old renderer deliberately merges historical object wrappers, which
 // can override this exact category (and cover/source) after D1 routing.
 const legacyObject=value=>value!==null&&typeof value==="object"&&!Array.isArray(value);
 let encoded=post?.content_json;
 if(typeof encoded==="string"){try{encoded=JSON.parse(encoded)}catch{encoded=null}}
 if(legacyObject(post?.post)||legacyObject(post?.content)||legacyObject(encoded))
   throw new ReviewedConflict("New mould article must use the canonical flat source, not a legacy wrapper");
 const top=categoryOf(post?.category), editorial=categoryOf(post?.editorial?.category);
 const hasTop=Object.hasOwn(post,"category"), hasEditorial=post?.editorial!=null&&Object.hasOwn(post.editorial,"category");
 if((hasTop&&!top)||(hasEditorial&&!editorial)||(top&&editorial&&top!==editorial))
   throw new ReviewedConflict("New mould article categories must be exact canonical values and agree");
 const effective=top||editorial;
 if(!effective||effective==="news"&&(post.category!=="news"||post.editorial?.category!=="news"))
   throw new ReviewedConflict("New mould News requires the reviewed bilingual News category");
 return effective;
}
async function ensureMouldRouteRegistry(db) {
  await db.prepare(`CREATE TABLE IF NOT EXISTS site_pages(
    route TEXT PRIMARY KEY,label TEXT NOT NULL,seo_title TEXT NOT NULL DEFAULT '',
    meta_description TEXT NOT NULL DEFAULT '',robots TEXT NOT NULL DEFAULT 'noindex,nofollow',
    sitemap_enabled INTEGER NOT NULL DEFAULT 0,updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
  )`).run();
}

function assertNoRepeatedMechanicalSpanishTail(post, slug) {
  const paragraphs = Array.isArray(post?.editorial?.sections?.es) ? post.editorial.sections.es.map(section => String(section?.paragraph || "")) : [];
  const repeatedTail = new Map();
  for (const paragraph of paragraphs) {
    const sentences = paragraph.split(/(?<=[.!?])\s+/).map(value => value.trim()).filter(Boolean);
    const tail = sentences.slice(-2).join(" ");
    if (sentences.length >= 2 && tail.length >= 45 && !/decisiones finales|resultado final|approved drawing|registros de confirmación/i.test(tail)) {
      repeatedTail.set(tail, (repeatedTail.get(tail) || 0) + 1);
    }
  }
  if ([...repeatedTail.values()].some(value => value > 1)) {
    throw new ReviewedConflict("Spanish editorial sections contain a repeated mechanical tail: " + slug);
  }
}

function validateMouldPayload(payload) {
  if (!payload || !Array.isArray(payload.posts) || payload.posts.length < 1 || payload.posts.length > 12 ||
      (payload.translations != null && !Array.isArray(payload.translations)) ||
      (payload.indexCards != null && !Array.isArray(payload.indexCards))) {
    throw Error("A LEYA mould batch must contain reviewed posts.");
  }
  const expected = new Set();
  for (const item of payload.posts) {
    const slug = String(item?.slug || "");
    const post = item?.post;
    if (!slugPattern.test(slug) || expected.has(slug) || post?.slug !== slug || !isMouldEditorialPost(post)) {
      throw Error("Unexpected or duplicate LEYA mould article: " + slug);
    }
    const editorial = post.editorial || {};
    const sections = editorial.sections || {};
    const checklists = editorial.checklist || {};
    const faqs = editorial.faqs || {};
    if (typeof post.title !== "string" || post.title.length < 12 ||
        typeof post.titleEs !== "string" || post.titleEs.length < 12 ||
        typeof post.summary !== "string" || post.summary.length < 25 ||
        typeof post.summaryEs !== "string" || post.summaryEs.length < 25 ||
        !/^\/media\/blog\/[a-z0-9_-]+\.webp$/.test(String(post.cover || "")) ||
        !Array.isArray(sections.en) || sections.en.length !== 7 || sections.en.some(section => String(section?.paragraph || "").length < 650) ||
        !Array.isArray(sections.es) || sections.es.length !== 7 || sections.es.some(section => String(section?.paragraph || "").length < 650) ||
        !Array.isArray(checklists.en) || checklists.en.length !== 10 ||
        !Array.isArray(checklists.es) || checklists.es.length !== 10 ||
        !Array.isArray(faqs.en) || faqs.en.length !== 4 ||
        !Array.isArray(faqs.es) || faqs.es.length !== 4 ||
        !Array.isArray(editorial.products) || editorial.products.length !== 3 ||
        !Array.isArray(editorial.related) || editorial.related.length !== 3 ||
        JSON.stringify(post).length > 100000) {
      throw Error("LEYA mould article content failed validation: " + slug);
    }
    expected.add(slug);
  }
  return [...expected];
}

async function publishMouldBatch(db, payload, bucket) {
  const slugs = validateMouldPayload(payload);
  // Draft rows from an earlier reviewed import can be promoted only when
  // this explicitly owner-approved batch opts in. Ordinary reruns still
  // preserve a changed draft instead of overwriting it.
  const promoteDrafts = payload.promoteDrafts === true;
  await ensureMouldRouteRegistry(db);
  const guards=[], writes=[], draftPromotions=new Set();
  let postsInserted=0,translationsInserted=0;
  let mediaRevision=null;const mediaChecks=[],mediaPaths=new Set(),mediaHashes=new Set();
  for (const item of payload.posts) {
    let post=item.post;const slug=item.slug, route=mouldRouteForPost(post);
    if(!route)throw new ReviewedConflict("Mould category has no canonical route");
    const old=await db.prepare(`SELECT status,content_json FROM ${TABLES.blogPosts} WHERE slug=?`).bind(slug).first();
    const exactHistorical=old?.status==="published"&&old.content_json===JSON.stringify(post)&&!item.mediaReview;
    if(!old || (old.status==="draft" && promoteDrafts)) assertNoRepeatedMechanicalSpanishTail(post,slug);
    if(!exactHistorical)requireNewMouldCategories(post);
    if(route.startsWith("/news/")){
      // New reviewed News requires actual visual/legal evidence; an unchanged
      // historical rerun does not rewrite an owner row or fabricate a review.
      if(item.mediaReview){
        if(item.mediaReview.credit?.fit!=="approved"||item.mediaReview.replacement)throw new ReviewedConflict("New News requires an approved final cover review");
        if(mediaRevision===null){mediaRevision=await readMediaRevision(db);guards.push(guardMediaRevision(db,mediaRevision));}
        let prior=null;try{prior=old?.status==="published"?JSON.parse(old.content_json).editorial?.evidenceSources?.find(r=>r?.reviewedMedia)?.reviewedMedia:null}catch{}
        post=mergeReviewedMedia(post,item.mediaReview,prior?.revision??(Number(mediaRevision)+1));
        const media=item.mediaReview.current;
        if(mediaPaths.has(media.path)||mediaHashes.has(media.sha256))throw new ReviewedConflict("Duplicate reviewed News image");
        mediaPaths.add(media.path);mediaHashes.add(media.sha256);
        const proof=await readReviewedMedia(bucket,media);
        mediaChecks.push({media,proof});
      }else if(!old||(old.status==="draft"&&promoteDrafts)){
        throw new ReviewedConflict("A newly published News article requires a reviewed media attribution and visual-fit record");
      }
    }
    const content=JSON.stringify(post);
    if(!old){
      guards.push(check(db,`NOT EXISTS(SELECT 1 FROM ${TABLES.blogPosts} WHERE slug=?)`,slug));
      writes.push(db.prepare(`INSERT INTO ${TABLES.blogPosts}(slug,status,content_json,published_at) VALUES(?,'published',?,?)`).bind(slug,content,item.publishedAt||new Date().toISOString()));
      postsInserted++;
    }else{
      guards.push(check(db,`EXISTS(SELECT 1 FROM ${TABLES.blogPosts} WHERE slug=? AND status=? AND content_json=?)`,slug,old.status,old.content_json));
      if(old.status==="draft" && promoteDrafts){
        draftPromotions.add(slug);
        writes.push(db.prepare(`UPDATE ${TABLES.blogPosts} SET status='published',content_json=?,published_at=COALESCE(published_at,?),updated_at=CURRENT_TIMESTAMP WHERE slug=?`).bind(content,item.publishedAt||new Date().toISOString(),slug));
        postsInserted++;
      }else if(old.status!=="published"||old.content_json!==content){
        // Publishing an existing owner's reviewed edit is a separate explicit
        // action through the CMS; a draft-promotion flag never authorizes it.
        throw new ReviewedConflict("Existing article differs from reviewed batch");
      }
    }
    const prior=await db.prepare("SELECT route FROM site_pages WHERE route=?").bind(route).first();
    guards.push(check(db,"(SELECT route FROM site_pages WHERE route=?) IS ?",route,prior?.route??null));
    if(!prior){
      writes.push(db.prepare("INSERT INTO site_pages(route,label,seo_title,meta_description,robots,sitemap_enabled,updated_at) VALUES(?,?,?,?,'noindex,nofollow',0,CURRENT_TIMESTAMP)").bind(route,post.title,post.title,post.summary));
    }
  }
  // Store the reviewed Spanish page body on the canonical mould route so
  // the strict production build never falls back to English or /blog/ aliases.
  const mouldTranslations = Array.isArray(payload.translations) ? payload.translations : [];
  const seenMouldTranslations = new Set();
  for (const item of mouldTranslations) {
    const match = /^\/blog\/([a-z0-9-]+)\/$/.exec(String(item?.route || ""));
    const locale = String(item?.locale || "").trim().toLowerCase();
    if (!match || !slugs.includes(match[1]) || locale !== "es" || seenMouldTranslations.has(match[1])) {
      throw Error("Invalid LEYA mould translation route or locale: " + String(item?.route || "") + "|" + locale);
    }
    const post = payload.posts.find(candidate => String(candidate?.slug || "") === match[1])?.post;
    const canonicalRoute = mouldRouteForPost(post);
    const translated = contentForTranslation(item);
    if (String(item?.title || "").length < 12 || String(item?.description || "").length < 25 ||
        String(item?.mainHtml || "").length < 5000) {
      throw Error("LEYA mould translation content is incomplete: " + match[1]);
    }
    const key="page:"+canonicalRoute;
    const existing=await readOverride(db,key,locale,guards);
    if(existing!==translated){
      if(existing!==null && !(draftPromotions.has(match[1]) && item.expectedTranslatedJson===existing))
        throw new ReviewedConflict("Existing translation differs from reviewed batch");
      writes.push(writeOverride(db,key,locale,translated));translationsInserted++;
    }
    seenMouldTranslations.add(match[1]);
  }
  if (seenMouldTranslations.size !== slugs.length) throw Error("Each LEYA mould article requires one reviewed Spanish translation");
  const publishedCount=Number((await db.prepare(`SELECT count(*) AS n FROM ${TABLES.blogPosts} WHERE status='published'`).first()).n);
  const d1PublishedCount=publishedCount+postsInserted;
  guards.push(check(db,`(SELECT count(*) FROM ${TABLES.blogPosts} WHERE status='published')=?`,publishedCount));
  for(const entry of mediaChecks){
    if(JSON.stringify(await readReviewedMedia(bucket,entry.media))!==JSON.stringify(entry.proof))
      throw new ReviewedConflict("Reviewed News media changed before commit");
  }
  const revision=await finishReview(db,guards,writes);
  for(const entry of mediaChecks){
    try{if(JSON.stringify(await readReviewedMedia(bucket,entry.media))!==JSON.stringify(entry.proof))throw Error("R2 changed");}
    catch{return {success:false,committed:writes.length>0,publishRevision:revision.revision,verified:false,error:"Committed News media readback changed; do not trigger build or replay"};}
  }
  return {success:true,postsInserted,translationsInserted,indexCardsAdded:0,localizedIndexesReordered:0,publishRevision:revision.revision,publishedSlugs:slugs,indexOrderVerified:["en","es"],d1PublishedCount,mouldRoutesRegistered:slugs.length};

}

const canonicalJson = value => {
  if (Array.isArray(value)) return "[" + value.map(canonicalJson).join(",") + "]";
  if (value && typeof value === "object") return "{" + Object.keys(value).sort().map(key => JSON.stringify(key) + ":" + canonicalJson(value[key])).join(",") + "}";
  return JSON.stringify(value);
};
const digestText = async value => {
  const bytes = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(canonicalJson(value)));
  return [...new Uint8Array(bytes)].map(byte => byte.toString(16).padStart(2, "0")).join("");
};

async function reviewedEditorialFields(db, payload) {
  const action = String(payload?.action || "");
  const slug = String(payload?.slug || "");
  const locale = String(payload?.locale || "").toLowerCase();
  const field = String(payload?.field || "");
  const index = Number(payload?.index);
  const expectedQuestion = String(payload?.expectedQuestion || "");
  const replacementQuestion = String(payload?.replacementQuestion || "");
  if (!["plan", "apply"].includes(action) ||
      !slugPattern.test(slug) || !["en", "es"].includes(locale) || field !== "faq.question" ||
      !Number.isInteger(index) || index < 0 || index > 3 || !expectedQuestion || !replacementQuestion ||
      expectedQuestion === replacementQuestion) {
    throw new ReviewedConflict("Invalid reviewed editorial field patch");
  }
  const row = await db.prepare(`SELECT status,content_json FROM ${TABLES.blogPosts} WHERE slug=?`).bind(slug).first();
  if (!row || row.status !== "published") throw new ReviewedConflict("Published article not found");
  let post;
  try { post = JSON.parse(row.content_json); } catch { throw new ReviewedConflict("Published article JSON is invalid"); }
  const postFaq = post?.faqs?.[locale];
  const editorialFaq = post?.editorial?.faqs?.[locale];
  if (!Array.isArray(postFaq) || !Array.isArray(editorialFaq) ||
      !postFaq[index] || !editorialFaq[index] ||
      postFaq[index].question !== expectedQuestion ||
      editorialFaq[index].question !== expectedQuestion) {
    throw new ReviewedConflict("Published FAQ no longer matches the approved old value");
  }
  const route = mouldRouteForPost(post);
  if (!route) throw new ReviewedConflict("Published article has no canonical mould route");
  const resourceId = "page:" + route;
  const overrideRow = await db.prepare(`SELECT translated_json FROM ${TABLES.translationOverrides} WHERE resource_id=? AND locale=?`)
    .bind(resourceId, locale).first();
  const overrideRaw = overrideRow?.translated_json ?? null;
  if (!overrideRaw) throw new ReviewedConflict("Spanish page override not found");
  let override;
  try { override = JSON.parse(overrideRaw); } catch { throw new ReviewedConflict("Spanish page override JSON is invalid"); }
  const currentHtml = String(override?.mainHtml || "");
  if (currentHtml.split(expectedQuestion).length - 1 !== 1) {
    throw new ReviewedConflict("Spanish page override does not contain exactly one approved old FAQ question");
  }
  const currentRevisionRow = await db.prepare("SELECT value FROM site_state WHERE key='publish_revision'").first();
  const currentRevision = Number(currentRevisionRow?.value);
  if (!Number.isSafeInteger(currentRevision)) throw new ReviewedConflict("Invalid publication revision");
  const postBefore = String(row.content_json);
  const postAfterObject = JSON.parse(postBefore);
  postAfterObject.faqs[locale][index].question = replacementQuestion;
  postAfterObject.editorial.faqs[locale][index].question = replacementQuestion;
  const postAfter = JSON.stringify(postAfterObject);
  const overrideAfterObject = {...override, mainHtml: currentHtml.replace(expectedQuestion, replacementQuestion)};
  const overrideAfter = JSON.stringify(overrideAfterObject);
  const approval = {
    mode: "reviewed-editorial-fields-v1",
    slug, locale, field, index,
    expectedPublishRevision: currentRevision,
    expectedQuestion, replacementQuestion,
    postSha256: await digestText(postBefore),
    overrideSha256: await digestText(overrideRaw)
  };
  const approvalDigest = await digestText(approval);
  if (action === "plan") {
    return {
      success: true, action: "plan", changed: 0, publishRevision: currentRevision,
      slug, resourceId, before: {postSha256: approval.postSha256, overrideSha256: approval.overrideSha256},
      after: {postSha256: await digestText(postAfter), overrideSha256: await digestText(overrideAfter)},
      approval, approvalDigest
    };
  }
  const approvalKeys = ["mode", "slug", "locale", "field", "index", "expectedPublishRevision",
    "expectedQuestion", "replacementQuestion", "postSha256", "overrideSha256"];
  if (!payload.approval || typeof payload.approval !== "object" ||
      Object.keys(payload.approval).sort().join("|") !== approvalKeys.slice().sort().join("|") ||
      await digestText(payload.approval) !== approvalDigest ||
      String(payload.approvalDigest || "") !== approvalDigest) {
    throw new ReviewedConflict("Reviewed editorial approval receipt does not match current D1");
  }
  const guards = [
    check(db, `EXISTS(SELECT 1 FROM ${TABLES.blogPosts} WHERE slug=? AND status='published' AND content_json=?)`, slug, postBefore),
    check(db, `(SELECT value FROM site_state WHERE key='publish_revision')=?`, String(currentRevision))
  ];
  const confirmedOverride = await readOverride(db, resourceId, locale, guards);
  if (confirmedOverride !== overrideRaw) throw new ReviewedConflict("Spanish page override changed before commit");
  const writes = [
    db.prepare(`UPDATE ${TABLES.blogPosts} SET content_json=?,updated_at=CURRENT_TIMESTAMP WHERE slug=?`)
      .bind(postAfter, slug),
    writeOverride(db, resourceId, locale, overrideAfter)
  ];
  const revision = await finishReview(db, guards, writes);
  return {
    success: true, action: "apply", changed: 1, publishRevision: revision.revision,
    slug, resourceId, before: {postSha256: approval.postSha256, overrideSha256: approval.overrideSha256},
    after: {postSha256: await digestText(postAfter), overrideSha256: await digestText(overrideAfter)}
  };
}

// A reviewed content patch is the owner-safe path for a small, already
// published bilingual correction that spans several paragraphs.  It is
// deliberately narrower than the normal mould batch: the caller must provide
// the exact old/new paragraph text, the endpoint re-reads both D1 projections
// and the Spanish page override, and one CAS transaction updates all items.
async function reviewedEditorialContent(db, payload) {
  const action = String(payload?.action || "");
  const items = Array.isArray(payload?.items) ? payload.items : [];
  if (!["plan", "apply"].includes(action) || items.length < 1 || items.length > 12) {
    throw new ReviewedConflict("Invalid reviewed editorial content patch");
  }
  const currentRevisionRow = await db.prepare("SELECT value FROM site_state WHERE key='publish_revision'").first();
  const currentRevision = Number(currentRevisionRow?.value);
  if (!Number.isSafeInteger(currentRevision)) throw new ReviewedConflict("Invalid publication revision");
  const seen = new Set();
  const rows = [];
  const guards = [];
  for (const item of items) {
    const slug = String(item?.slug || "");
    const locale = String(item?.locale || "").toLowerCase();
    const patches = Array.isArray(item?.sections) ? item.sections : [];
    const fields = Array.isArray(item?.fields) ? item.fields : [];
    if (!slugPattern.test(slug) || locale !== "es" || seen.has(slug) || (patches.length < 1 && fields.length < 1) || patches.length > 14 ||
        patches.some(p => !Number.isInteger(Number(p?.index)) || Number(p.index) < 0 || Number(p.index) > 6 ||
          !["en", "es"].includes(String(p?.locale || locale).toLowerCase()) ||
          typeof p?.expectedParagraph !== "string" || typeof p?.replacementParagraph !== "string" ||
          !p.expectedParagraph || !p.replacementParagraph || p.expectedParagraph === p.replacementParagraph ||
          /<[^>]+>|[\x00-\x08\x0b\x0c\x0e-\x1f]/.test(p.expectedParagraph + p.replacementParagraph)) ||
        fields.some(p => !/^(?:introEs|ctaEs|checklist\.es\.\d+|descriptionEn|descriptionEs|translation\.description)$/.test(String(p?.path || "")) ||
          typeof p?.expected !== "string" || typeof p?.replacement !== "string" ||
          !p.expected || !p.replacement || p.expected === p.replacement ||
          /<[^>]+>|[\x00-\x08\x0b\x0c\x0e-\x1f]/.test(p.expected + p.replacement))) {
      throw new ReviewedConflict("Invalid reviewed Spanish section patch: " + slug);
    }
    seen.add(slug);
    const row = await db.prepare(`SELECT status,content_json FROM ${TABLES.blogPosts} WHERE slug=?`).bind(slug).first();
    if (!row || row.status !== "published") throw new ReviewedConflict("Published article not found: " + slug);
    let post;
    try { post = JSON.parse(row.content_json); } catch { throw new ReviewedConflict("Published article JSON is invalid: " + slug); }
    const route = mouldRouteForPost(post);
    if (!route) throw new ReviewedConflict("Published article has no canonical mould route: " + slug);
    const overrideRow = await db.prepare(`SELECT translated_json FROM ${TABLES.translationOverrides} WHERE resource_id=? AND locale=?`)
      .bind("page:" + route, locale).first();
    const overrideRaw = overrideRow?.translated_json ?? null;
    if (!overrideRaw) throw new ReviewedConflict("Spanish page override not found: " + slug);
    let override;
    try { override = JSON.parse(overrideRaw); } catch { throw new ReviewedConflict("Spanish page override JSON is invalid: " + slug); }
    const currentHtml = String(override?.mainHtml || "");
    const postBefore = String(row.content_json);
    const postAfterObject = JSON.parse(postBefore);
    const sourceSections = postAfterObject?.sections;
    const editorialSourceSections = postAfterObject?.editorial?.sections;
    if (!["en", "es"].every(code => Array.isArray(sourceSections?.[code]) && sourceSections[code].length === 7 &&
        Array.isArray(editorialSourceSections?.[code]) && editorialSourceSections[code].length === 7)) {
      throw new ReviewedConflict("Published article sections are not bilingual arrays: " + slug);
    }
    const normalized = patches.map(p => ({
      locale: String(p.locale || locale).toLowerCase(),
      path: `sections.${String(p.locale || locale).toLowerCase()}.${Number(p.index)}.paragraph`, index: Number(p.index), expectedParagraph: p.expectedParagraph, replacementParagraph: p.replacementParagraph
    }));
    if (new Set(normalized.map(p => p.locale + ":" + p.index)).size !== normalized.length) throw new ReviewedConflict("Duplicate section index: " + slug);
    const overrideAfterObject = {...override};
    let overrideAfterHtml = currentHtml;
    for (const patch of normalized) {
      const sections = sourceSections[patch.locale];
      const editorialSections = editorialSourceSections[patch.locale];
      if (sections[patch.index]?.paragraph !== patch.expectedParagraph || editorialSections[patch.index]?.paragraph !== patch.expectedParagraph) {
        throw new ReviewedConflict("Published " + patch.locale + " section no longer matches the approved old value: " + slug + "#" + patch.index);
      }
      const expectedHtmlCount = overrideAfterHtml.split(patch.expectedParagraph).length - 1;
      if (patch.locale === "es" && ![1, 2].includes(expectedHtmlCount)) {
        throw new ReviewedConflict("Spanish page override does not contain exactly one approved paragraph (expected one or two): " + slug + "#" + patch.index);
      }
      sections[patch.index].paragraph = patch.replacementParagraph;
      editorialSections[patch.index].paragraph = patch.replacementParagraph;
      if (patch.locale === "es") overrideAfterHtml = overrideAfterHtml.split(patch.expectedParagraph).join(patch.replacementParagraph);
    }
    const normalizedFields = fields.map(p => ({path: String(p.path), expected: p.expected, replacement: p.replacement}));
    const fieldPaths = new Set();
    for (const patch of normalizedFields) {
      if (fieldPaths.has(patch.path)) throw new ReviewedConflict("Duplicate editorial field path: " + slug + " " + patch.path);
      fieldPaths.add(patch.path);
      let current;
      const intro = patch.path === "introEs" ? true : false;
      const cta = patch.path === "ctaEs" ? true : false;
      const checklistMatch = /^checklist\\.es\\.(\\d+)$/.exec(patch.path);
      const descriptionEn = patch.path === "descriptionEn";
      const descriptionEs = patch.path === "descriptionEs";
      const translationDescription = patch.path === "translation.description";
      if (intro) {
        current = postAfterObject.introEs;
        const editorialIntro = postAfterObject?.editorial?.intro;
        const editorialEs = editorialIntro && typeof editorialIntro === "object" ? editorialIntro.es : undefined;
        // Flat and editorial-shaped rows are both live D1 forms. A reviewed
        // intro patch must prove the old text still exists in at least one
        // owner field, then synchronize every existing Spanish copy so the
        // structured renderer cannot resurrect a stale lede.
        if (current !== patch.expected && editorialEs !== patch.expected) {
          throw new ReviewedConflict("Published Spanish intro no longer matches the approved old value: " + slug);
        }
        if (current !== patch.expected && current !== patch.replacement) {
          throw new ReviewedConflict("Published Spanish flat intro was edited outside the approved patch: " + slug);
        }
        if (editorialEs !== undefined && editorialEs !== patch.expected && editorialEs !== patch.replacement) {
          throw new ReviewedConflict("Published Spanish editorial intro was edited outside the approved patch: " + slug);
        }
        postAfterObject.introEs = patch.replacement;
        if (editorialIntro && typeof editorialIntro === "object" && Object.prototype.hasOwnProperty.call(editorialIntro, "es")) {
          editorialIntro.es = patch.replacement;
        }
      } else if (cta) {
        const flatCta = postAfterObject?.cta;
        const editorialCta = postAfterObject?.editorial?.cta;
        const flatEs = flatCta && typeof flatCta === "object" ? flatCta.es : undefined;
        const editorialEs = editorialCta && typeof editorialCta === "object" ? editorialCta.es : undefined;
        if (flatEs !== patch.expected && editorialEs !== patch.expected) {
          throw new ReviewedConflict("Published Spanish CTA no longer matches the approved old value: " + slug);
        }
        if (flatEs !== patch.expected && flatEs !== patch.replacement) {
          throw new ReviewedConflict("Published Spanish flat CTA was edited outside the approved patch: " + slug);
        }
        if (editorialEs !== undefined && editorialEs !== patch.expected && editorialEs !== patch.replacement) {
          throw new ReviewedConflict("Published Spanish editorial CTA was edited outside the approved patch: " + slug);
        }
        if (flatCta && typeof flatCta === "object" && Object.prototype.hasOwnProperty.call(flatCta, "es")) flatCta.es = patch.replacement;
        if (editorialCta && typeof editorialCta === "object" && Object.prototype.hasOwnProperty.call(editorialCta, "es")) editorialCta.es = patch.replacement;
      } else if (checklistMatch) {
        const index = Number(checklistMatch[1]);
        if (!Array.isArray(postAfterObject?.checklist?.es) || !Array.isArray(postAfterObject?.editorial?.checklist?.es) ||
            postAfterObject.checklist.es[index] !== patch.expected || postAfterObject.editorial.checklist.es[index] !== patch.expected) {
          throw new ReviewedConflict("Published Spanish checklist no longer matches the approved old value: " + slug + "#" + index);
        }
        postAfterObject.checklist.es[index] = patch.replacement;
        postAfterObject.editorial.checklist.es[index] = patch.replacement;
      } else if (descriptionEn) {
        const flat = postAfterObject.description;
        const editorialDescription = postAfterObject?.editorial?.description;
        const editorialEn = editorialDescription && typeof editorialDescription === "object" ? editorialDescription.en : undefined;
        if (flat !== patch.expected && editorialEn !== patch.expected) {
          throw new ReviewedConflict("Published English description no longer matches the approved old value: " + slug);
        }
        if (flat !== patch.expected && flat !== patch.replacement) {
          throw new ReviewedConflict("Published flat description was edited outside the approved patch: " + slug);
        }
        if (editorialEn !== undefined && editorialEn !== patch.expected && editorialEn !== patch.replacement) {
          throw new ReviewedConflict("Published editorial English description was edited outside the approved patch: " + slug);
        }
        postAfterObject.description = patch.replacement;
        if (editorialDescription && typeof editorialDescription === "object" && Object.prototype.hasOwnProperty.call(editorialDescription, "en")) {
          editorialDescription.en = patch.replacement;
        }
      } else if (descriptionEs) {
        const editorialDescription = postAfterObject?.editorial?.description;
        const editorialEs = editorialDescription && typeof editorialDescription === "object" ? editorialDescription.es : undefined;
        if (editorialEs !== patch.expected && editorialEs !== patch.replacement) {
          throw new ReviewedConflict("Published editorial Spanish description no longer matches the approved old value: " + slug);
        }
        if (editorialDescription && typeof editorialDescription === "object" && Object.prototype.hasOwnProperty.call(editorialDescription, "es")) {
          editorialDescription.es = patch.replacement;
        }
      } else if (translationDescription) {
        const currentDescription = overrideAfterObject.description;
        if (currentDescription !== patch.expected && currentDescription !== patch.replacement) {
          throw new ReviewedConflict("Spanish translation description no longer matches the approved old value: " + slug);
        }
        overrideAfterObject.description = patch.replacement;
      }
      if (descriptionEn || descriptionEs || translationDescription) continue;
      const expectedFieldCount = overrideAfterHtml.split(patch.expected).length - 1;
      const replacementFieldCount = overrideAfterHtml.split(patch.replacement).length - 1;
      if (!((expectedFieldCount === 1) || (expectedFieldCount === 0 && replacementFieldCount === 1))) {
        throw new ReviewedConflict("Spanish page override does not contain exactly one approved field value: " + slug + " " + patch.path);
      }
      if (expectedFieldCount === 1) overrideAfterHtml = overrideAfterHtml.replace(patch.expected, patch.replacement);
    }
    const postAfter = JSON.stringify(postAfterObject);
    overrideAfterObject.mainHtml = overrideAfterHtml;
    const overrideAfter = JSON.stringify(overrideAfterObject);
    const patchDigests = [];
    for (const patch of normalized) {
      patchDigests.push({path: patch.path, expectedSha256: await digestText(patch.expectedParagraph), replacementSha256: await digestText(patch.replacementParagraph)});
    }
    for (const patch of normalizedFields) {
      patchDigests.push({path: patch.path, expectedSha256: await digestText(patch.expected), replacementSha256: await digestText(patch.replacement)});
    }
    rows.push({
      slug, locale, route, postBefore, postAfter, overrideRaw, overrideAfter,
      beforePostSha256: await digestText(postBefore), beforeOverrideSha256: await digestText(overrideRaw),
      afterPostSha256: await digestText(postAfter), afterOverrideSha256: await digestText(overrideAfter),
      patches: patchDigests
    });
  }
  const approval = {
    mode: "reviewed-editorial-content-v1", expectedPublishRevision: currentRevision,
    items: rows.map(row => ({slug: row.slug, locale: row.locale, route: row.route,
      patches: row.patches, beforePostSha256: row.beforePostSha256, beforeOverrideSha256: row.beforeOverrideSha256,
      afterPostSha256: row.afterPostSha256, afterOverrideSha256: row.afterOverrideSha256}))
  };
  const approvalDigest = await digestText(approval);
  if (action === "plan") {
    return {success: true, action: "plan", changed: 0, publishRevision: currentRevision,
      items: approval.items, approval, approvalDigest};
  }
  if (!payload.approval || typeof payload.approval !== "object" || await digestText(payload.approval) !== approvalDigest ||
      String(payload.approvalDigest || "") !== approvalDigest) {
    throw new ReviewedConflict("Reviewed editorial content approval receipt does not match current D1");
  }
  for (const row of rows) {
    guards.push(check(db, `EXISTS(SELECT 1 FROM ${TABLES.blogPosts} WHERE slug=? AND status='published' AND content_json=?)`, row.slug, row.postBefore));
    guards.push(check(db, `(SELECT translated_json FROM ${TABLES.translationOverrides} WHERE resource_id=? AND locale=?)=?`, "page:" + row.route, row.locale, row.overrideRaw));
  }
  guards.push(check(db, `(SELECT value FROM site_state WHERE key='publish_revision')=?`, String(currentRevision)));
  const writes = rows.flatMap(row => [
    db.prepare(`UPDATE ${TABLES.blogPosts} SET content_json=?,updated_at=CURRENT_TIMESTAMP WHERE slug=?`).bind(row.postAfter, row.slug),
    writeOverride(db, "page:" + row.route, row.locale, row.overrideAfter)
  ]);
  const revision = await finishReview(db, guards, writes);
  return {success: true, action: "apply", changed: rows.length, publishRevision: revision.revision,
    items: approval.items};
}

export async function onRequestPost(context) {
  if (!(await authorizedReviewedBlogBatchRequest(context.request, context.env))) return reply({ error: "Unauthorized reviewed batch request" }, 401);
  const db = context.env.LEYA_DB;
  if (!db) return reply({ error: "LEYA_DB binding missing" }, 503);
  let payload;
  try { payload = await context.request.json(); } catch { return reply({ error: "Invalid JSON" }, 400); }

  try {
    if(payload?.mode==="reviewed-editorial-fields-v1"){
      if(context.request.headers.get("x-xuyi-publish-intent")!=="explicit-owner-approval")return reply({error:"Explicit reviewed editorial owner intent required"},401);
      return reply(await reviewedEditorialFields(db,payload));
    }
    if(payload?.mode==="reviewed-editorial-content-v1"){
      if(context.request.headers.get("x-xuyi-publish-intent")!=="explicit-owner-approval")return reply({error:"Explicit reviewed editorial owner intent required"},401);
      return reply(await reviewedEditorialContent(db,payload));
    }
    if(payload?.mode==="reviewed-media-fields-v1"){
      if(context.request.headers.get("x-xuyi-publish-intent")!=="explicit-owner-approval")return reply({error:"Explicit reviewed media owner intent required"},401);
      const result=await reviewedMediaFields(db,context.env.LEYA_ASSETS,payload);
      return reply(result,result.success?200:503);
    }
    if(payload?.mode==="reviewed-legacy24-v1")return reply(await applyReviewedLegacy(db,payload.items,legacyApproval));
    await ensureBlogSchema(db);
    await ensureTranslationSchema(db);
    if (payload?.mode === "leya-mould") {const result=await publishMouldBatch(db,payload,context.env.LEYA_ASSETS);return reply(result,result.success?200:503);}
    const languageConfig = await loadLanguageConfig(db);
    const locales = configuredLocales(languageConfig);
    const slugs = validatePayload(payload, locales);
    const now = new Date().toISOString();

    // Preflight conflicts before any write. A rerun is idempotent only when
    // the current D1 record is byte-for-byte the same reviewed record.
    const guards=[], additional=[], newPostStatements = [];
    for (const item of payload.posts) {
      const content = JSON.stringify(item.post);
      const existing = await db.prepare(`SELECT status,content_json FROM ${TABLES.blogPosts} WHERE slug=?`).bind(item.slug).first();
      if (existing && existing.status !== "published") {
        return reply({ error: "Existing D1 article was changed; batch preserved the owner edit: " + item.slug }, 409);
      }
      if(existing) guards.push(check(db,`EXISTS(SELECT 1 FROM ${TABLES.blogPosts} WHERE slug=? AND status='published' AND content_json=?)`,item.slug,content));
      if(!existing&&requireNewMouldCategories(item.post)!=="machine")
        throw new ReviewedConflict("New LEYA News must use the existing reviewed mould publication mode");
      if (!existing) additional.push({slug:item.slug,stamp:item.publishedAt||now});
      if (!existing) newPostStatements.push(db.prepare(`INSERT INTO ${TABLES.blogPosts}(slug,status,content_json,published_at) VALUES(?,'published',?,?)`).bind(item.slug, content, item.publishedAt || now));
      else if (existing.content_json !== content) return reply({ error: "Existing D1 article was changed; batch preserved the owner edit: " + item.slug }, 409);
    }

    const newTranslationStatements = [];
    for (const item of payload.translations) {
      const resource = "page:" + item.route;
      const translated = contentForTranslation(item);
      const existing=await readOverride(db,resource,item.locale,guards);
      if(existing!==null && existing!==translated)throw new ReviewedConflict("Existing translation differs from reviewed batch");
      if(existing===null)newTranslationStatements.push(writeOverride(db,resource,item.locale,translated));
      if(count(item.mainHtml,'class="blog-section"')!==7)throw new ReviewedConflict("Reviewed translation is incomplete");
    }
    const orderSql=`SELECT slug,COALESCE(published_at,updated_at) AS stamp FROM ${TABLES.blogPosts} WHERE status='published'`;
    const currentOrder=(await db.prepare(orderSql+" ORDER BY stamp DESC,slug").all()).results;
    guards.push(check(db,`(SELECT json_group_array(json_array(slug,stamp)) FROM (${orderSql} ORDER BY stamp DESC,slug))=?`,JSON.stringify(currentOrder.map(r=>[r.slug,r.stamp]))));
    const d1Order=(await db.prepare(`SELECT slug FROM (${orderSql} UNION ALL SELECT json_extract(value,'$.slug'),json_extract(value,'$.stamp') FROM json_each(?)) ORDER BY stamp DESC,slug`).bind(JSON.stringify(additional)).all()).results.map(r=>r.slug);
    const indexCards = new Map(payload.indexCards.map(item => [item.locale + "|" + item.slug, item.html]));
    const orderStatements = [];
    for (const locale of locales) {
      const row={translated_json:await readOverride(db,"page:/blog/",locale,guards)};
      if (!row?.translated_json) return reply({ error: "Localized Blog index override missing: " + locale }, 409);
      let index; try { index = JSON.parse(row.translated_json); } catch { return reply({ error: "Localized Blog index JSON invalid: " + locale }, 409); }
      const replacements = new Map(slugs.map(slug => [slug, indexCards.get(locale + "|" + slug)]));
      if ([...replacements.values()].some(value => !value)) return reply({ error: "Localized Blog index card missing: " + locale }, 409);
      let ordered;
      try{ordered=sortLocalizedBlogIndexByD1Order(String(index?.mainHtml||""),d1Order,replacements);
        if(sortLocalizedBlogIndexByD1Order(ordered,d1Order)!==ordered)throw Error("Unexpected index order");
      }catch{throw new ReviewedConflict("Localized Blog index has invalid structure or order");}
      if (ordered !== index.mainHtml) {
        orderStatements.push(db.prepare(`UPDATE ${TABLES.translationOverrides} SET translated_json=?,reviewed_at=CURRENT_TIMESTAMP WHERE resource_id='page:/blog/' AND locale=? AND translated_json=?`).bind(JSON.stringify({ ...index, mainHtml: ordered }), locale, row.translated_json));
      }
    }
    const revision=await finishReview(db,guards,[...newPostStatements,...newTranslationStatements,...orderStatements]);
    return reply({success:true,postsInserted:newPostStatements.length,translationsInserted:newTranslationStatements.length,indexCardsAdded:payload.indexCards.length,localizedIndexesReordered:orderStatements.length,publishRevision:revision.revision,publishedSlugs:slugs,indexOrderVerified:locales,d1PublishedCount:d1Order.length});

  } catch (error) {
    if(error instanceof ReviewedConflict)return reply({error:error.message},409);
    return reply({ error: "D1 batch operation failed: " + String(error?.message || "unknown error").slice(0, 240) }, 500);
  }
}




