"""Source renderer for the LEYA MOULD product site.

The water-cup project supplied the backend contracts, admin routes and Pages
Functions.  This module deliberately owns only the new mould site's public
source pages.  It never reads or writes the water-cup repository or its data.
"""
from __future__ import annotations

import html
import json
import os
import re
from pathlib import Path

import leya_renderer_shared as _renderer_shared
import leya_renderer_product as _renderer_product
import leya_renderer_blog as _renderer_blog
import leya_renderer_release as _renderer_release
import leya_renderer_state as _renderer_state
import leya_renderer_locale as _renderer_locale
import leya_renderer_chrome as _renderer_chrome
import leya_renderer_seo as _renderer_seo
import leya_renderer_site_pages as _renderer_site_pages
import leya_renderer_product_pages as _renderer_product_pages
import leya_renderer_news as _renderer_news
import leya_renderer_generic_page as _renderer_generic_page
from mould_static_catalog import (
    AUXILIARY_MACHINES,
    MACHINE_NEWS_ITEMS,
    NEWS_ITEMS,
    SAMPLE_ITEMS,
    SAMPLE_ITEMS_ES,
)
from mould_ui_catalog import SHARED_CTA_COPY, TEXT

from locale_registry import approved_locales
from mould_category_pages import render_category_page, render_model_reference_section
from mould_localization import ES_COMMON_COPY, ES_SEO, ES_SHARED_CTA, spanish_editorial_copy, spanish_html_text, spanish_model_description, spanish_model_text, spanish_ui_copy, spanish_ui_text
from route_manifest import LEGACY_ALIASES, PRODUCT_FAMILIES, PRODUCT_ROUTE_BY_SLUG, PRODUCT_SLUG_BY_ROUTE
from seo_schema import build_json_ld
from leya_runtime_context import RuntimeContext
from content_source_policy import ContentSourcePolicy
from leya_renderer_api import RendererAPI

ROOT = Path(__file__).resolve().parent
# The supplied logo is kept as a source asset so the published header can scale it without stretching.
CONFIG = json.loads((ROOT / "deployment/site.config.json").read_text(encoding="utf-8"))
ORIGIN = CONFIG["site"]["origin"]
INDEXING_APPROVED = CONFIG["site"].get("indexingApproved") is True
CONTENT_POLICY = ContentSourcePolicy.from_environment()
# Kept as a read-only compatibility name for existing tests and importers.
# Domain modules use CONTENT_POLICY through the runtime context.
OUTPUT = ROOT / (os.environ.get("LEYA_OUTPUT_DIR") or ".")
CATALOG = json.loads((ROOT / "data/mould-catalog.json").read_text(encoding="utf-8"))
MODEL_DATA = json.loads((ROOT / "data/mould-models.json").read_text(encoding="utf-8")) if (ROOT / "data/mould-models.json").is_file() else {"models": []}
STATIC_HMOULD_MODELS = [row for row in MODEL_DATA.get("models", []) if isinstance(row, dict)]
EDITORIAL_DATA = json.loads((ROOT / "data/mould-news-editorial.json").read_text(encoding="utf-8")) if (ROOT / "data/mould-news-editorial.json").is_file() else {"items": []}
EDITORIAL_BY_SLUG = {str(row.get("slug")): row for row in EDITORIAL_DATA.get("items", []) if isinstance(row, dict) and row.get("slug")}
# This reviewed bilingual pack is an offline authoring source for the formal
# D1 product-content endpoint. It may enrich a clean local preview, but strict
# production builds never use it as a business-content fallback.
PRODUCT_CONTENT_DRAFT = json.loads((ROOT / "data/mould-product-content-draft.json").read_text(encoding="utf-8")) if (ROOT / "data/mould-product-content-draft.json").is_file() else {}
NEWS_VISUAL_GATE = json.loads((ROOT / "data/mould-news-visual-gate.json").read_text(encoding="utf-8")) if (ROOT / "data/mould-news-visual-gate.json").is_file() else {"blocked": {}}
NEWS_SOURCE_REGISTRY = json.loads((ROOT / "data/mould-news-source-registry.json").read_text(encoding="utf-8")) if (ROOT / "data/mould-news-source-registry.json").is_file() else {}
LEGACY_MEDIA_MANIFEST = json.loads((ROOT / "data/mould-legacy-media-manifest.json").read_text(encoding="utf-8")) if (ROOT / "data/mould-legacy-media-manifest.json").is_file() else {"items": []}
LEGACY_MEDIA_MAP = {str(row.get("source")): str(row.get("target")) for row in LEGACY_MEDIA_MANIFEST.get("items", []) if isinstance(row, dict) and row.get("source") and row.get("target")}
def legacy_media_url(path: str) -> str:
    value = str(path or "")
    full = value if value.startswith(("http://", "https://")) else "https://www.cap-molds.com" + (value if value.startswith("/") else "/" + value)
    return LEGACY_MEDIA_MAP.get(full, full)

def article_visual_status(item: dict) -> dict:
    """Return the reviewed visual status for an article cover.

    The project standard requires a natural, scene-matched photograph.  A
    dimension/byte check alone cannot prove that, so covers explicitly marked
    as illustrative graphics stay out of the public image markup until the
    owner supplies a reviewed replacement through D1/R2.
    """
    slug = str(item.get("slug") or "")
    blocked = NEWS_VISUAL_GATE.get("blocked") if isinstance(NEWS_VISUAL_GATE, dict) else {}
    reason = blocked.get(slug) if isinstance(blocked, dict) else None
    if isinstance(reason, dict):
        return {"approved": False, "reason": str(reason.get("reason") or "Verified natural project photo pending.")}
    if isinstance(reason, str) and reason.strip():
        return {"approved": False, "reason": reason.strip()}
    return {"approved": True, "reason": ""}

def article_source_links(item: dict) -> list[dict]:
    """Return topic-specific external references from the reviewed registry."""
    slug = str(item.get("slug") or "")
    row = NEWS_SOURCE_REGISTRY.get(slug) if isinstance(NEWS_SOURCE_REGISTRY, dict) else None
    if not isinstance(row, list):
        # Keep the registry compact while still separating process, quality
        # and material topics.  A new article can provide an explicit slug
        # entry at any time; this heuristic is only the reviewed default.
        if any(token in slug for token in ("pcr", "resin", "liner", "weight", "shrinkage", "material")):
            row = NEWS_SOURCE_REGISTRY.get("materials") if isinstance(NEWS_SOURCE_REGISTRY, dict) else []
        elif any(token in slug for token in ("quality", "inspection", "defect", "service-life", "wear-part", "acceptance")):
            row = NEWS_SOURCE_REGISTRY.get("quality") if isinstance(NEWS_SOURCE_REGISTRY, dict) else []
        else:
            row = NEWS_SOURCE_REGISTRY.get("process") if isinstance(NEWS_SOURCE_REGISTRY, dict) else []
    if not isinstance(row, list):
        row = NEWS_SOURCE_REGISTRY.get("default") if isinstance(NEWS_SOURCE_REGISTRY, dict) else []
    return [value for value in row if isinstance(value, dict) and value.get("label") and value.get("url")]
SNAPSHOT = ROOT / "_local_ops/build-snapshot.json"

# Only images that contain identifiable people are replaced with compressed
# LEYA-specific assets. All other About-page media continues to use the
# reference site's non-portrait images, preserving the approved page design.
ABOUT_MEDIA = {
    "team": "/assets/about/about-team-generated.webp",
    "assembly": "/assets/about/about-assembly-generated.webp",
}
STATE = {}
if SNAPSHOT.is_file():
    candidate = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    if candidate.get("site") == "leyamould":
        STATE = candidate

def _normalise_model_reference(row: dict) -> dict:
    """Normalise the D1 snapshot without allowing it to change layout code.

    D1 owns reviewed business fields; the checked-in HMould catalogue remains
    the deterministic fallback until the first published R2-backed snapshot.
    """
    value = dict(row)
    value["slug"] = str(row.get("slug") or "").strip().lower()
    value["family"] = str(row.get("family") or "").strip().lower()
    value["title"] = str(row.get("title") or "").strip()
    value["alt"] = str(row.get("alt") or value["title"]).strip()
    value["sourceUrl"] = str(row.get("sourceUrl") or row.get("source_url") or "").strip()
    value["sourceImage"] = str(row.get("sourceImage") or row.get("source_image") or "").strip()
    value["image"] = str(row.get("image") or row.get("imagePath") or row.get("image_path") or "").strip()
    value["description"] = str(row.get("description") or "").strip()
    value["reviewedAt"] = str(row.get("reviewedAt") or row.get("reviewed_at") or "").strip()
    value["pdfUrl"] = str(row.get("pdfUrl") or row.get("pdf_url") or "").strip()
    value["pdfSha256"] = str(row.get("pdfSha256") or row.get("pdf_sha256") or "").strip().lower()
    try:
        value["pdfPages"] = int(row.get("pdfPages") or row.get("pdf_pages") or 0)
    except (TypeError, ValueError):
        value["pdfPages"] = 0
    translations = row.get("translations")
    value["translations"] = translations if isinstance(translations, dict) else {}
    # Published D1 rows may predate the Spanish model fields.  Add a
    # deterministic translation only when the owner has not supplied one;
    # source numbers, family and verified media remain unchanged.
    if not isinstance(value["translations"].get("es"), dict):
        value["translations"]["es"] = {}
    es = value["translations"]["es"]
    es.setdefault("title", spanish_model_text(value["title"]))
    es.setdefault("alt", spanish_model_text(value["alt"]))
    es.setdefault("description", spanish_model_description(value["description"]))
    return value

STATIC_HMOULD_MODELS = [_normalise_model_reference(row) for row in STATIC_HMOULD_MODELS]
_SNAPSHOT_MODEL_REFERENCES = [
    _normalise_model_reference(row) for row in STATE.get("modelReferences", [])
    if isinstance(row, dict) and row.get("slug") and row.get("family") and row.get("image")
]
# D1/CMS is authoritative in production.  An authenticated production
# snapshot that contains no reviewed rows must not silently repopulate the
# public catalogue from the checked-in import.  The source catalogue remains a
# deterministic fallback only for local clean-checkout work.
HMOULD_MODELS = _SNAPSHOT_MODEL_REFERENCES if CONTENT_POLICY.strict_d1 else (_SNAPSHOT_MODEL_REFERENCES or STATIC_HMOULD_MODELS)
MODEL_REFERENCE_SOURCE = "cloudflare-d1:leya_model_references" if CONTENT_POLICY.strict_d1 or _SNAPSHOT_MODEL_REFERENCES else "source-fallback:data/mould-models.json"

# The static renderer remains the visual source of truth.  These small
# adapters make its business inputs data-driven in the same way as the
# water-cup project: a reviewed D1 snapshot can override content, while a
# clean checkout still has an auditable source fallback.  No CSS or layout is
# selected from D1, so a CMS edit cannot silently redesign the public site.
BRAND_CONFIG = STATE.get("brand") if isinstance(STATE.get("brand"), dict) else {}
CONTACT_CONFIG = STATE.get("contacts") if isinstance(STATE.get("contacts"), dict) else {}
NAVIGATION = [row for row in STATE.get("navigation", []) if isinstance(row, dict)]
COMMON_COPY = STATE.get("commonCopy") if isinstance(STATE.get("commonCopy"), dict) else {}
PAGE_COPY = STATE.get("pageCopy") if isinstance(STATE.get("pageCopy"), dict) else {}
try:
    _PAGE_SOURCE = json.loads((ROOT / "data" / "mould-page-structured.json").read_text(encoding="utf-8"))
except (OSError, ValueError):
    _PAGE_SOURCE = {}

def _merge_copy(base: dict, override: dict) -> dict:
    result = json.loads(json.dumps(base)) if isinstance(base, dict) else {}
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _merge_copy(result[key], value)
        else:
            result[key] = value
    return result

def structured_page_copy(locale: str, route: str) -> dict:
    """Return the reviewed structured copy for one route and locale.

    D1 owns the editable words, while this renderer continues to own the DOM,
    spacing and responsive layout. Local development may use the checked-in
    fixture; production never falls back to it.
    """
    # In a production snapshot the translated page override is the only
    # accepted locale source.  Checked-in Spanish copy remains available for a
    # local clean checkout, but it must never silently fill a production page.
    # A production snapshot is the only business-copy source.  The checked-in
    # page JSON is intentionally available only to a local, non-production
    # checkout; otherwise a missing D1 field would silently reappear online.
    source = {} if CONTENT_POLICY.strict_d1 else (_PAGE_SOURCE.get("en", {}) if isinstance(_PAGE_SOURCE.get("en", {}), dict) else {})
    source_locale = {} if CONTENT_POLICY.strict_d1 else (_PAGE_SOURCE.get(locale, {}) if isinstance(_PAGE_SOURCE.get(locale, {}), dict) else {})
    d1_source = PAGE_COPY.get("en", {}) if isinstance(PAGE_COPY.get("en", {}), dict) else {}
    d1_localized = PAGE_COPY.get(locale, {}) if isinstance(PAGE_COPY.get(locale, {}), dict) else {}
    row = source.get(route) if isinstance(source.get(route), dict) else {}
    row = _merge_copy(row, source_locale.get(route) if isinstance(source_locale.get(route), dict) else {})
    # A source-language D1 row must not overwrite the reviewed Spanish branch.
    # In production both branches are D1-owned; a missing field is handled by
    # the completeness gate instead of a checked-in locale baseline.
    if locale == "en":
        row = _merge_copy(row, d1_source.get(route) if isinstance(d1_source.get(route), dict) else {})
    row = _merge_copy(row, d1_localized.get(route) if isinstance(d1_localized.get(route), dict) else {})
    return row

def structured_page_value(locale: str, route: str, key: str, fallback: str = "") -> str:
    value = structured_page_copy(locale, route).get(key)
    if isinstance(value, str) and value.strip():
        value = value.strip()
        return spanish_ui_text(value) if locale == "es" else value
    return "" if CONTENT_POLICY.strict_d1 else fallback

def structured_section(locale: str, route: str, section_id: str, fallback_title: str = "", fallback_body: str = "", fallback_eyebrow: str = "") -> dict:
    """Read one small, text-only section override from D1.

    Older About rows use an object keyed by section id while newer editors use
    an array of ``{id,title,body,eyebrow}`` rows.  Accept both shapes so the
    public templates remain backwards compatible without storing HTML/CSS in
    the CMS.
    """
    raw = structured_page_copy(locale, route).get("sections")
    row = {}
    if isinstance(raw, dict):
        candidate = raw.get(section_id)
        row = candidate if isinstance(candidate, dict) else {}
    elif isinstance(raw, list):
        for candidate in raw:
            if isinstance(candidate, dict) and str(candidate.get("id") or "").strip() == section_id:
                row = candidate
                break
    result = {
        "eyebrow": str(row.get("eyebrow") or ("" if CONTENT_POLICY.strict_d1 else fallback_eyebrow)).strip(),
        "title": str(row.get("title") or ("" if CONTENT_POLICY.strict_d1 else fallback_title)).strip(),
        "body": str(row.get("body") or ("" if CONTENT_POLICY.strict_d1 else fallback_body)).strip(),
        "bullets": [str(item).strip() for item in row.get("bullets", []) if str(item).strip()][:8] if isinstance(row.get("bullets"), list) else [],
        "items": [item for item in row.get("items", []) if isinstance(item, dict)][:48] if isinstance(row.get("items"), list) else [],
    }
    return spanish_ui_copy(result) if locale == "es" else result

def structured_section_items(locale: str, route: str, section_id: str, fallback: list[dict] | None = None) -> list[dict]:
    """Return editable text-only cards/steps for a D1 structured section."""
    section = structured_section(locale, route, section_id)
    items = section.get("items") if isinstance(section, dict) else []
    if isinstance(items, list) and items:
        rows = [item for item in items if isinstance(item, dict)][:48]
        return spanish_ui_copy(rows) if locale == "es" else rows
    rows = [] if CONTENT_POLICY.strict_d1 else list(fallback or [])
    return spanish_ui_copy(rows) if locale == "es" else rows
def _normalise_page_row(row: dict) -> dict:
    """Accept the D1 snapshot's snake_case fields and the admin API's camelCase.

    The build snapshot is deliberately a thin D1 export, so it currently carries
    ``seo_title``/``meta_description``/``sitemap_enabled``.  Normalising here
    keeps the renderer independent from the storage naming convention and makes
    the page SEO controls authoritative at build time.
    """
    value = dict(row)
    def boolish(raw):
        if isinstance(raw, str):
            return raw.strip().lower() not in {"", "0", "false", "no", "off"}
        return bool(raw)
    value["seoTitle"] = str(row.get("seoTitle") or row.get("seo_title") or "")
    value["metaDescription"] = str(row.get("metaDescription") or row.get("meta_description") or "")
    value["robots"] = str(row.get("robots") or "")
    if "sitemapEnabled" in row:
        value["sitemapEnabled"] = boolish(row.get("sitemapEnabled"))
    elif "sitemap_enabled" in row:
        value["sitemapEnabled"] = boolish(row.get("sitemap_enabled"))
    else:
        value["sitemapEnabled"] = None
    return value


PAGE_OVERRIDES = {
    str(row.get("route")): _normalise_page_row(row)
    for row in STATE.get("pages", [])
    if isinstance(row, dict) and row.get("route")
}
PRODUCT_SEO_OVERRIDES = {}
for _seo in STATE.get("productSeo", []):
    if not isinstance(_seo, dict) or not _seo.get("slug"):
        continue
    _slug = str(_seo.get("slug")).strip().lower()
    _locale = str(_seo.get("locale") or "en").strip().lower()
    _title = str(_seo.get("seoTitle") or _seo.get("seo_title") or "").strip()
    _description = str(_seo.get("metaDescription") or _seo.get("meta_description") or "").strip()
    if _title or _description:
        PRODUCT_SEO_OVERRIDES[(_slug, _locale)] = {
            "seoTitle": _title,
            "metaDescription": _description,
        }

# Reviewed source fallback for the two currently published locales. This is
# derived from the canonical catalogue only when D1 has no row; an editor's
# D1 value always replaces it.
PRODUCT_FALLBACK_SEO = {
    str(item.get("slug")): {"seoTitle": str(item.get("titleEs") or "").strip(), "metaDescription": str(item.get("descriptionEs") or "").strip()}
    for item in CATALOG.get("categories", [])
    if isinstance(item, dict) and item.get("slug") and item.get("titleEs") and item.get("descriptionEs")
}

CANONICAL_ALIASES = {
    "/about/about_us.html", "/about/ABOUT_US.html", "/machine/Cap-Auxiliary-Machines.html",
    "/contact/contact_us.html", "/cap-samples/Sample.html", "/news/news.html",
    "/videolist/Cap-Mold-Video.html", "/about/FAQs.html",
}
def migrate_legacy_media_urls(value: str) -> str:
    result = str(value or "")
    for source, target in LEGACY_MEDIA_MAP.items():
        result = result.replace(source, target)
    return result


def migrate_legacy_route_urls(value: str) -> str:
    """Keep imported editor HTML from linking back to the retired /blog/ tree."""
    result = str(value or "")
    def article_target(slug: str, spanish: bool, host: str = "") -> str:
        row = EDITORIAL_BY_SLUG.get(slug) if isinstance(EDITORIAL_BY_SLUG, dict) else None
        section = "/Bottle-Cap-Machine/" if isinstance(row, dict) and str(row.get("category") or "") == "machine" else "/news/"
        prefix = "/es" if spanish else ""
        return host + prefix + section + slug + ".html"
    # D1 translations can retain either a relative route or an absolute LEYA
    # URL from the copied water-cup template.  Both must resolve to the public
    # LEYA /news/ hub; the /blog/ redirect remains only as a compatibility
    # boundary and is never emitted as an internal content link.
    # Imported cards often used `/blog/<slug>/`; LEYA article files are
    # canonical `.html` routes, so migrate the complete detail path rather
    # than leaving a broken `/news/<slug>/` link behind.
    result = re.sub(
        r"(?i)(https?://(?:www\.)?leyamould\.com)?/es/blog/([a-z0-9-]+)/",
        lambda match: article_target(match.group(2), True, match.group(1) or ""),
        result,
    )
    result = re.sub(
        r"(?i)(https?://(?:www\.)?leyamould\.com)?/blog/([a-z0-9-]+)/",
        lambda match: article_target(match.group(2), False, match.group(1) or ""),
        result,
    )
    # A prior migration pass may already have changed `/blog/<slug>/` to
    # `/news/<slug>.html`; correct machine-category slugs to their canonical
    # section as well.
    result = re.sub(
        r"(?i)(https?://(?:www\.)?leyamould\.com)?/es/news/([a-z0-9-]+)\.html",
        lambda match: article_target(match.group(2), True, match.group(1) or "")
        if isinstance(EDITORIAL_BY_SLUG.get(match.group(2)), dict)
        and str(EDITORIAL_BY_SLUG.get(match.group(2), {}).get("category") or "") == "machine"
        else match.group(0),
        result,
    )
    result = re.sub(
        r"(?i)(https?://(?:www\.)?leyamould\.com)?/news/([a-z0-9-]+)\.html",
        lambda match: article_target(match.group(2), False, match.group(1) or "")
        if isinstance(EDITORIAL_BY_SLUG.get(match.group(2)), dict)
        and str(EDITORIAL_BY_SLUG.get(match.group(2), {}).get("category") or "") == "machine"
        else match.group(0),
        result,
    )
    for source, target in (
        ("https://www.leyamould.com/es/blog/", "https://leyamould.com/es/news/"),
        ("https://leyamould.com/es/blog/", "https://leyamould.com/es/news/"),
        ("https://www.leyamould.com/blog/", "https://leyamould.com/news/"),
        ("https://leyamould.com/blog/", "https://leyamould.com/news/"),
        ("/es/blog/", "/es/news/"),
        ("/blog/", "/news/"),
    ):
        result = result.replace(source, target)
    return result

BODY_OVERRIDES = {
    str(row.get("route")): migrate_legacy_route_urls(migrate_legacy_media_urls(str(row.get("mainHtml", ""))))
    for row in STATE.get("pageBodies", []) if isinstance(row, dict) and row.get("route")
}
TRANSLATION_OVERRIDES = {(str(row.get("resourceId")), str(row.get("locale"))): row.get("content") for row in STATE.get("translations", []) if isinstance(row, dict)}
BANNER_CONFIG = STATE.get("banners") if isinstance(STATE.get("banners"), dict) else {}

def _first_contact() -> dict:
    contacts = CONTACT_CONFIG.get("contacts", []) if isinstance(CONTACT_CONFIG, dict) else []
    return next((row for row in contacts if isinstance(row, dict) and row.get("enabled", True) and row.get("isDefault")), None) or next((row for row in contacts if isinstance(row, dict) and row.get("enabled", True)), {})

_brand_identity = BRAND_CONFIG.get("identity", {}) if isinstance(BRAND_CONFIG, dict) else {}
_brand_contact = BRAND_CONFIG.get("contact", {}) if isinstance(BRAND_CONFIG, dict) else {}
_default_contact = _first_contact()
ADDRESS = str(_brand_contact.get("address") or "4-55,Xicheng New Village,Huangyan Taizhou,Zhejiang Province, China")
EMAIL = str(_brand_contact.get("email") or _default_contact.get("email") or "amyhu@leyamould.com")
WHATSAPP = str(_brand_contact.get("phoneDisplay") or _brand_contact.get("phoneE164") or _default_contact.get("phoneDisplay") or _default_contact.get("phoneE164") or "+8613606727715")
_wa_candidate = str(_brand_contact.get("whatsappShortUrl") or _brand_contact.get("whatsappUrl") or _default_contact.get("whatsappUrl") or "https://wa.me/8613606727715")
WA_URL = _wa_candidate if _wa_candidate.startswith(("https://", "http://")) else "https://wa.me/8613606727715"
BRAND_DISPLAY = str(_brand_identity.get("displayName") or "LEYA MOULD")
BRAND_LEGAL = str(_brand_identity.get("legalName") or "LEYA MOULD Co.,Ltd")

TOPBAR_ICONS = {
    "email": "M20 4H4c-1.1 0-2 .9-2 2v12c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V6c0-1.1-.9-2-2-2zm0 4l-8 5-8-5V6l8 5 8-5v2z",
    "phone": "M6.62 10.79a15.05 15.05 0 006.59 6.59l2.2-2.2a1 1 0 011.01-.24 11.36 11.36 0 003.58.57 1 1 0 011 1V20a1 1 0 01-1 1A17 17 0 013 4a1 1 0 011-1h3.5a1 1 0 011 1 11.36 11.36 0 00.57 3.58 1 1 0 01-.25 1.01l-2.2 2.2z",
    "pin": "M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5c-1.38 0-2.5-1.12-2.5-2.5S10.62 6.5 12 6.5s2.5 1.12 2.5 2.5S13.38 11.5 12 11.5z",
}

def topbar_icon(name: str) -> str:
    return '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="' + TOPBAR_ICONS[name] + '" fill="currentColor"></path></svg>'

def _published_content(row: object) -> dict:
    if not isinstance(row, dict):
        return {}
    content = row.get("content")
    return content if isinstance(content, dict) else {}

def _catalog_from_state() -> list[dict]:
    """Build the public category registry from D1, with a clean source fallback.

    The checked-in catalogue supplies only the visual fallback for a clean
    checkout. Published D1 rows own the structured family content and may also
    introduce a new safe
    family; it receives the same category template instead of disappearing
    from menus and generated routes.
    """
    # Static catalogue data is useful for a clean local checkout only.  A
    # production build must not keep a deleted/unpublished family alive by
    # starting from the repository catalogue and overlaying D1 rows.
    rows = [] if CONTENT_POLICY.strict_d1 else json.loads(json.dumps(CATALOG.get("categories", [])))
    by_slug = {str(item.get("slug")): item for item in rows}
    for row in STATE.get("products", []):
        if not isinstance(row, dict):
            continue
        model = str(row.get("model") or "")
        content = _published_content(row)
        item = by_slug.get(model)
        if item is None:
            item = by_slug.get(str(content.get("slug") or ""))
        if item is None and content:
            route = str(content.get("route") or f"/product/{model}.html").strip()
            # D1 stores the canonical product route with title-case family
            # slugs (for example /product/PET-Preform-Mould.html).  Route
            # ownership is still the D1 row; matching must therefore be
            # case-insensitive instead of silently dropping every family in
            # strict production builds.
            if re.fullmatch(r"/product/[a-z0-9][a-z0-9-]{1,63}\.html", route, re.IGNORECASE) and re.fullmatch(r"[a-z0-9][a-z0-9-]{1,63}", model, re.IGNORECASE):
                title = str(content.get("title") or content.get("name") or model.replace("-", " ").title()).strip()
                description = str(content.get("description") or content.get("short") or "Custom mould family for plastic packaging projects.").strip()
                item = {"slug": model, "title": title, "navTitle": str(content.get("navTitle") or title), "description": description,
                        "short": str(content.get("short") or description), "detail": str(content.get("detail") or description),
                        "meta": str(content.get("meta") or description), "route": route, "image": str(content.get("image") or ""),
                        "checks": content.get("checks") if isinstance(content.get("checks"), list) else []}
                rows.append(item)
                by_slug[model] = item
        if item is None or not content:
            continue
        for field in ("title", "titleEs", "navTitle", "navTitleEs", "description", "descriptionEs", "short", "shortEs", "detail", "detailEs", "meta", "metaEs", "body", "bodyEs", "sections", "sectionsEs", "faqs", "faqsEs", "projectBrief", "projectBriefEs", "image", "route"):
            if isinstance(content.get(field), str) and content[field].strip():
                item[field] = content[field].strip()
        for field in ("sections", "sectionsEs", "faqs", "faqsEs"):
            if isinstance(content.get(field), list):
                item[field] = content[field]
        for field in ("projectBrief", "projectBriefEs"):
            if isinstance(content.get(field), dict):
                item[field] = content[field]
        if isinstance(content.get("checks"), list):
            item["checks"] = [str(value).strip() for value in content["checks"] if str(value).strip()][:12]
        structured = content.get("structured") if isinstance(content.get("structured"), dict) else content.get("category")
        if isinstance(structured, dict):
            item["categoryCopy"] = structured
        structured_es = content.get("structuredEs") if isinstance(content.get("structuredEs"), dict) else content.get("categoryEs")
        if isinstance(structured_es, dict):
            item["categoryCopyEs"] = structured_es
    if not CONTENT_POLICY.strict_d1:
        # Make the clean checkout preview show the same reviewed FAQ contract
        # that the migration pack will write through the D1 admin endpoint.
        # Existing owner fields still win; this branch is never reachable in a
        # production snapshot build.
        for item in rows:
            draft = PRODUCT_CONTENT_DRAFT.get(str(item.get("slug") or ""))
            if not isinstance(draft, dict):
                continue
            for field in ("faqs", "faqsEs", "sections", "sectionsEs", "projectBrief", "projectBriefEs", "category", "categoryEs", "structured", "structuredEs"):
                if field not in item and field in draft:
                    item[field] = json.loads(json.dumps(draft[field]))
    # Route ownership is a code contract, not a mutable copy field.  Existing
    # families always use the manifest route; genuinely new D1 families may
    # introduce only a safe lowercase /product/<slug>.html route.
    for item in rows:
        slug = str(item.get("slug") or "").strip().lower()
        if slug in PRODUCT_ROUTE_BY_SLUG:
            item["slug"] = slug
            item["route"] = PRODUCT_ROUTE_BY_SLUG[slug]
    return rows

CATALOG["categories"] = _catalog_from_state()
_header_logo = (BRAND_CONFIG.get("logos", {}).get("header", {}) if isinstance(BRAND_CONFIG, dict) else {})
LOGO_SRC = str(_header_logo.get("src") or "/assets/leyamould-logo.svg?v=logo1")
if not (LOGO_SRC.startswith("/") or LOGO_SRC.startswith("https://")):
    LOGO_SRC = "/assets/leyamould-logo.svg?v=logo1"
LOGO_ALT = str(_header_logo.get("alt") or BRAND_DISPLAY)


# Domain facades: public imports remain stable; implementations live in modules.
# The context is lazy because the renderer finishes loading all state tables
# before any public domain function is called. It is then bound once for the
# build rather than copying the full renderer namespace for every call.
_RUNTIME_CONTEXT: RuntimeContext | None = None
_RENDERER_API: RendererAPI | None = None


def _ensure_runtime_context() -> RuntimeContext:
    global _RUNTIME_CONTEXT, _RENDERER_API
    if _RUNTIME_CONTEXT is None:
        _RUNTIME_CONTEXT = RuntimeContext.from_namespace({"CONTENT_POLICY": CONTENT_POLICY})
        _RUNTIME_CONTEXT.bind(
            _renderer_shared,
            _renderer_product,
            _renderer_blog,
            _renderer_release,
            _renderer_state,
            _renderer_locale,
            _renderer_chrome,
            _renderer_seo,
            _renderer_site_pages,
            _renderer_product_pages,
            _renderer_news,
            _renderer_generic_page,
        )
        _RENDERER_API = RendererAPI(
            _RUNTIME_CONTEXT,
            {
                "shared": _renderer_shared,
                "product": _renderer_product,
                "blog": _renderer_blog,
                "release": _renderer_release,
                "state": _renderer_state,
                "locale": _renderer_locale,
                "chrome": _renderer_chrome,
                "seo": _renderer_seo,
                "site_pages": _renderer_site_pages,
                "product_pages": _renderer_product_pages,
                "news": _renderer_news,
                "generic_page": _renderer_generic_page,
            },
        )
    return _RUNTIME_CONTEXT


def _dispatch(module, name: str, *args, **kwargs):
    _ensure_runtime_context()
    domain = next((key for key, value in (getattr(_RENDERER_API, "domains", {}) or {}).items() if value is module), None)
    if domain and _RENDERER_API:
        return _RENDERER_API.call(domain, name, *args, **kwargs)
    return getattr(module, name)(*args, **kwargs)

def navigation_label(*args, **kwargs):
    return _dispatch(_renderer_shared, 'navigation_label', *args, **kwargs)

def product_navigation_items(*args, **kwargs):
    return _dispatch(_renderer_shared, 'product_navigation_items', *args, **kwargs)

def localized_override(*args, **kwargs):
    return _dispatch(_renderer_shared, 'localized_override', *args, **kwargs)

def product_slug_for_route(*args, **kwargs):
    return _dispatch(_renderer_shared, 'product_slug_for_route', *args, **kwargs)

def page_override_for(*args, **kwargs):
    return _dispatch(_renderer_shared, 'page_override_for', *args, **kwargs)

def effective_robots(*args, **kwargs):
    return _dispatch(_renderer_shared, 'effective_robots', *args, **kwargs)

def sitemap_enabled(*args, **kwargs):
    return _dispatch(_renderer_shared, 'sitemap_enabled', *args, **kwargs)

def canonical_route_from_localized(*args, **kwargs):
    return _dispatch(_renderer_shared, 'canonical_route_from_localized', *args, **kwargs)

def effective_banners(*args, **kwargs):
    return _dispatch(_renderer_shared, 'effective_banners', *args, **kwargs)

def esc(*args, **kwargs):
    return _dispatch(_renderer_shared, 'esc', *args, **kwargs)

def text(*args, **kwargs):
    return _dispatch(_renderer_shared, 'text', *args, **kwargs)

def data(*args, **kwargs):
    return _dispatch(_renderer_shared, 'data', *args, **kwargs)

def route_for(*args, **kwargs):
    return _dispatch(_renderer_shared, 'route_for', *args, **kwargs)

def local_link(*args, **kwargs):
    return _dispatch(_renderer_shared, 'local_link', *args, **kwargs)

def localized_href(*args, **kwargs):
    return _dispatch(_renderer_shared, 'localized_href', *args, **kwargs)

def catalog_text(*args, **kwargs):
    return _dispatch(_renderer_shared, 'catalog_text', *args, **kwargs)

def image(*args, **kwargs):
    return _dispatch(_renderer_shared, 'image', *args, **kwargs)

def seo_page_title(*args, **kwargs):
    return _dispatch(_renderer_shared, 'seo_page_title', *args, **kwargs)

def render_template(*args, **kwargs):
    return _dispatch(_renderer_shared, 'render_template', *args, **kwargs)

def spanish_sample_items(*args, **kwargs):
    return _dispatch(_renderer_shared, 'spanish_sample_items', *args, **kwargs)

def editorial_news_items(*args, **kwargs):
    return _dispatch(_renderer_shared, 'editorial_news_items', *args, **kwargs)

def header(*args, **kwargs):
    return _dispatch(_renderer_shared, 'header', *args, **kwargs)

def footer(*args, **kwargs):
    return _dispatch(_renderer_shared, 'footer', *args, **kwargs)

def _product_item_for_route(*args, **kwargs):
    return _dispatch(_renderer_shared, '_product_item_for_route', *args, **kwargs)

def _product_image_url(*args, **kwargs):
    return _dispatch(_renderer_shared, '_product_image_url', *args, **kwargs)

def _absolute_social_image(*args, **kwargs):
    return _dispatch(_renderer_shared, '_absolute_social_image', *args, **kwargs)

def _product_faq_pairs(*args, **kwargs):
    return _dispatch(_renderer_shared, '_product_faq_pairs', *args, **kwargs)

def _json_ld(*args, **kwargs):
    return _dispatch(_renderer_shared, '_json_ld', *args, **kwargs)

def head(*args, **kwargs):
    return _dispatch(_renderer_shared, 'head', *args, **kwargs)

def rail(*args, **kwargs):
    return _dispatch(_renderer_shared, 'rail', *args, **kwargs)

def shell(*args, **kwargs):
    return _dispatch(_renderer_shared, 'shell', *args, **kwargs)

def intro(*args, **kwargs):
    return _dispatch(_renderer_shared, 'intro', *args, **kwargs)

def section_heading(*args, **kwargs):
    return _dispatch(_renderer_shared, 'section_heading', *args, **kwargs)

def cap_series_card(*args, **kwargs):
    return _dispatch(_renderer_shared, 'cap_series_card', *args, **kwargs)

def shared_cta(*args, **kwargs):
    return _dispatch(_renderer_shared, 'shared_cta', *args, **kwargs)

def _review_rows(*args, **kwargs):
    return _dispatch(_renderer_shared, '_review_rows', *args, **kwargs)

def home(*args, **kwargs):
    return _dispatch(_renderer_site_pages, 'home', *args, **kwargs)

def catalog_support_sections(*args, **kwargs):
    return _dispatch(_renderer_site_pages, 'catalog_support_sections', *args, **kwargs)

def products_page(*args, **kwargs):
    return _dispatch(_renderer_product_pages, 'products_page', *args, **kwargs)

def cap_product_page(*args, **kwargs):
    return _dispatch(_renderer_product_pages, 'cap_product_page', *args, **kwargs)

def about_page(*args, **kwargs):
    return _dispatch(_renderer_site_pages, 'about_page', *args, **kwargs)

def capabilities_page(*args, **kwargs):
    return _dispatch(_renderer_site_pages, 'capabilities_page', *args, **kwargs)

def service_page(*args, **kwargs):
    return _dispatch(_renderer_site_pages, 'service_page', *args, **kwargs)

def contact_page(*args, **kwargs):
    return _dispatch(_renderer_site_pages, 'contact_page', *args, **kwargs)

def faq_page(*args, **kwargs):
    return _dispatch(_renderer_site_pages, 'faq_page', *args, **kwargs)

def samples_page(*args, **kwargs):
    return _dispatch(_renderer_site_pages, 'samples_page', *args, **kwargs)

def video_card(*args, **kwargs):
    return _dispatch(_renderer_site_pages, 'video_card', *args, **kwargs)

def video_page(*args, **kwargs):
    return _dispatch(_renderer_site_pages, 'video_page', *args, **kwargs)

def catalog_video_section(*args, **kwargs):
    return _dispatch(_renderer_site_pages, 'catalog_video_section', *args, **kwargs)

def localized_item_text(*args, **kwargs):
    return _dispatch(_renderer_news, 'localized_item_text', *args, **kwargs)

def effective_news_items(*args, **kwargs):
    return _dispatch(_renderer_news, 'effective_news_items', *args, **kwargs)

def published_editorial_by_slug(*args, **kwargs):
    return _dispatch(_renderer_news, 'published_editorial_by_slug', *args, **kwargs)

def published_editorial_for_slug(*args, **kwargs):
    return _dispatch(_renderer_news, 'published_editorial_for_slug', *args, **kwargs)

def news_card(*args, **kwargs):
    return _dispatch(_renderer_news, 'news_card', *args, **kwargs)

def news_listing_page(*args, **kwargs):
    return _dispatch(_renderer_news, 'news_listing_page', *args, **kwargs)

def _editorial_route(*args, **kwargs):
    return _dispatch(_renderer_news, '_editorial_route', *args, **kwargs)

def rich_news_body(*args, **kwargs):
    return _dispatch(_renderer_news, 'rich_news_body', *args, **kwargs)

def news_detail_page(*args, **kwargs):
    return _dispatch(_renderer_news, 'news_detail_page', *args, **kwargs)

def simple_page(*args, **kwargs):
    return _dispatch(_renderer_generic_page, 'simple_page', *args, **kwargs)

def write(*args, **kwargs):
    return _dispatch(_renderer_release, 'write', *args, **kwargs)

def add_alias_page(*args, **kwargs):
    return _dispatch(_renderer_release, 'add_alias_page', *args, **kwargs)

def generate(*args, **kwargs):
    return _dispatch(_renderer_release, 'generate', *args, **kwargs)















LOCALES = approved_locales(STATE, require_resources=False)
if not LOCALES:
    # A clean GitHub checkout may not contain the read-only D1 snapshot. Keep
    # the deployment-configured public locales in the static source build so
    # a missing snapshot cannot silently drop the Spanish route tree.
    names = {"en": "English", "es": "Español", "pt": "Português", "ru": "Русский", "tr": "Türkçe"}
    configured = CONFIG["site"].get("publishedLocales") or ["en"]
    LOCALES = [{"code": "en", "pathPrefix": "", "nativeName": "English", "sortOrder": 10}]
    for index, code in enumerate(configured, start=20):
        if code == "en":
            continue
        LOCALES.append({"code": code, "pathPrefix": code, "nativeName": names.get(code, code), "sortOrder": index})


TEXT["es"].update({"samples": "Muestras", "video": "Vídeo"})
TEXT["pt"].update({"samples": "Amostras", "video": "Vídeo"})
TEXT["ru"].update({"samples": "Образцы", "video": "Видео"})
TEXT["tr"].update({"samples": "Numuneler", "video": "Video"})
TEXT["es"].update({"cap_mould": "Moldes de tapones", "machine": "Máquina", "contact_us": "Contacto"})
# The D1 common-copy row remains authoritative for owner-edited values, but a
# missing value or the old English baseline must never leak into the Spanish
# build.  This is also the clean-checkout fallback used before the first D1
# snapshot is available.
for _key, _value in ES_COMMON_COPY.items():
    if not TEXT["es"].get(_key) or TEXT["es"].get(_key) == TEXT["en"].get(_key):
        TEXT["es"][_key] = _value
TEXT["es"].update({"samples": "Muestras", "video": "Vídeo", "news": "Noticias", "contact": "Contacto", "cap_mould": "Moldes de tapones", "machine": "Máquina", "contact_us": "Contacto"})

def _repair_d1_spanish_copy() -> None:
    """Repair only known English baseline values in the in-memory D1 copy."""
    if not isinstance(COMMON_COPY, dict):
        return
    current = COMMON_COPY.setdefault("es", {})
    if not isinstance(current, dict):
        COMMON_COPY["es"] = current = {}
    for key, value in ES_COMMON_COPY.items():
        if not current.get(key) or current.get(key) == TEXT["en"].get(key):
            current[key] = value
    ctas = current.setdefault("shared_cta", {})
    if not isinstance(ctas, dict):
        COMMON_COPY["es"]["shared_cta"] = ctas = {}
    for variant, value in ES_SHARED_CTA.items():
        row = ctas.setdefault(variant, {})
        if not isinstance(row, dict):
            ctas[variant] = row = {}
        for key, localized in value.items():
            if not row.get(key) or row.get(key) == COMMON_COPY.get("en", {}).get("shared_cta", {}).get(variant, {}).get(key):
                row[key] = localized

_repair_d1_spanish_copy()












TEXT["en"].update({"contact_title": "Contact LEYA MOULD", "contact_intro": "Your trusted partner for high-quality plastic cap moulds. Send your project details and we will reply promptly."})




# One canonical list in data/mould-catalog.json drives the aggregate page,
# home cards, navigation, footer and every dedicated product route.  The
# explicit order keeps the reference cap menu first, then the adjacent bottle
# and preform product families added from the HMould catalogue review.
CAP_MOULD_ORDER = [str(row.get("slug")) for row in PRODUCT_FAMILIES]
CAP_MOULD_SERIES = sorted(CATALOG["categories"], key=lambda item: (CAP_MOULD_ORDER.index(item["slug"]) if item.get("slug") in CAP_MOULD_ORDER else 1000, str(item.get("slug") or "")))



















# One shared CTA component is used by the catalogue, sample, machine, About,
# FAQ and every dedicated product page.  The copy varies by page purpose, but
# the DOM, contact actions and accessibility labels stay identical so a CMS
# edit cannot make one route drift away from the others.
SHARED_CTA_COPY = {
    "catalog": {
        "en": ("Start Your Cap Mould Project", "Send your drawing, sample or production requirements. We will reply with the next technical questions and a clear path forward.", "Contact us for a quote and technical consultation — we will reply within 24 hours."),
        "es": ("Empiece su proyecto de moldes", "Envíenos su dibujo, muestra o requisitos de producción. Responderemos con las siguientes preguntas técnicas y un camino claro.", "Contáctenos para una cotización y consulta técnica; responderemos en 24 horas."),
    },
    "samples": {
        "en": ("Want to See More Samples or Request a Quote?", "Contact LEYA MOULD today. We will send you the right samples and a practical proposal for your project.", "Tell us about your mould"),
        "es": ("¿Quiere ver más muestras o solicitar una cotización?", "Contacte hoy con LEYA MOULD. Le enviaremos las muestras adecuadas y una propuesta práctica para su proyecto.", "Cuéntenos sobre su molde"),
    },
    "auxiliary": {
        "en": ("Need Auxiliary Equipment for Your Cap Line?", "Contact LEYA MOULD to discuss your cap size, production volume and the auxiliary operations you require. We will recommend a practical machine setup for your factory.", "Tell us about your line"),
        "es": ("¿Necesita equipos auxiliares para su línea de tapas?", "Contacte con LEYA MOULD para hablar del tamaño de la tapa, el volumen de producción y las operaciones auxiliares que necesita. Le recomendaremos una configuración práctica.", "Cuéntenos sobre su línea"),
    },
    "about": {
        "en": ("Let's Work Together", "Share your drawing, sample or production brief and we will help shape the next technical step.", "Chat with LEYA MOULD"),
        "es": ("Trabajemos juntos", "Comparta su plano, muestra o requisitos de producción y le ayudaremos a definir el siguiente paso técnico.", "Hable con LEYA MOULD"),
    },
    "faq": {
        "en": ("Still Have Questions?", "Our team is ready to help. Reach out and we'll respond within 24 hours.", "Ask about your project"),
        "es": ("¿Todavía tiene preguntas?", "Nuestro equipo está listo para ayudarle. Escríbanos y responderemos en un plazo de 24 horas.", "Consulte su proyecto"),
    },
    "category": {
        "en": ("Start Your Cap Mould Project", "Send us your drawing, sample, target material, cavity plan and delivery market. We will reply with the next technical questions.", "Tell us about your mould"),
        "es": ("Inicie su proyecto de moldes", "Envíenos el plano, la muestra, el material, las cavidades y el mercado de destino. Responderemos con las siguientes preguntas técnicas.", "Cuéntenos sobre su molde"),
    },
}














VIDEO_SEED = json.loads((ROOT / "data/leya-youtube-seed.json").read_text(encoding="utf-8"))


















if __name__ == "__main__":
    result = generate()
    print("LEYA_MOULD_SOURCE_BUILD_OK", "HTML_FILES", len(result["routes"]), "LOCALES", ",".join(x["code"] for x in result["locales"]))






