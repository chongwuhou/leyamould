Warning: truncated output (original token count: 71412)
Total output lines: 2764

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

from locale_registry import approved_locales
from mould_category_pages import render_category_page, render_model_reference_section
from mould_localization import ES_COMMON_COPY, ES_SEO, ES_SHARED_CTA, spanish_editorial_copy, spanish_html_text, spanish_model_description, spanish_model_text, spanish_ui_copy, spanish_ui_text
from route_manifest import LEGACY_ALIASES, PRODUCT_FAMILIES, PRODUCT_ROUTE_BY_SLUG, PRODUCT_SLUG_BY_ROUTE
from seo_schema import build_json_ld

ROOT = Path(__file__).resolve().parent
# The supplied logo is kept as a source asset so the published header can scale it without stretching.
CONFIG = json.loads((ROOT / "deployment/site.config.json").read_text(encoding="utf-8"))
ORIGIN = CONFIG["site"]["origin"]
INDEXING_APPROVED = CONFIG["site"].get("indexingApproved") is True
STRICT_D1 = os.environ.get("LEYA_REQUIRE_D1_SNAPSHOT", "").strip().lower() in {"1", "true", "yes"}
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
HMOULD_MODELS = _SNAPSHOT_MODEL_REFERENCES if STRICT_D1 else (_SNAPSHOT_MODEL_REFERENCES or STATIC_HMOULD_MODELS)
MODEL_REFERENCE_SOURCE = "cloudflare-d1:leya_model_references" if STRICT_D1 or _SNAPSHOT_MODEL_REFERENCES else "source-fallback:data/mould-models.json"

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
    source = {} if STRICT_D1 else (_PAGE_SOURCE.get("en", {}) if isinstance(_PAGE_SOURCE.get("en", {}), dict) else {})
    source_locale = {} if STRICT_D1 else (_PAGE_SOURCE.get(locale, {}) if isinstance(_PAGE_SOURCE.get(locale, {}), dict) else {})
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
    return "" if STRICT_D1 else fallback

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
        "eyebrow": str(row.get("eyebrow") or ("" if STRICT_D1 else fallback_eyebrow)).strip(),
        "title": str(row.get("title") or ("" if STRICT_D1 else fallback_title)).strip(),
        "body": str(row.get("body") or ("" if STRICT_D1 else fallback_body)).strip(),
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
    rows = [] if STRICT_D1 else list(fallback or [])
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
    rows = [] if STRICT_D1 else json.loads(json.dumps(CATALOG.get("categories", [])))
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
    if not STRICT_D1:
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

def navigation_label(url: str, fallback: str, locale: str = "en") -> str:
    """Use D1's reviewed source-language label without changing menu structure.

    The navigation table is intentionally source-language/global. Localized
    labels continue to come from the D1 common-copy map and the reviewed
    catalogue fields, so an English admin edit cannot leak into Spanish.
    """
    if locale == "es":
        route_labels = {
            "/about/": text("es", "about"), "/faq/": text("es", "faq_title"),
            "/capabilities/": text("es", "machine"), "/samples/": text("es", "samples"),
            "/news/": text("es", "news"), "/video/": text("es", "video"),
            "/contact/": text("es", "contact_us"),
            "/news/Bottle-cap-molds.html": "Noticias sobre moldes de tapas",
            "/Bottle-Cap-Machine/Bottle-Cap-Machine.html": "Máquinas para tapas de botella",
        }
        if url in route_labels:
            return route_labels[url]
        for item in CATALOG.get("categories", []):
            if isinstance(item, dict) and str(item.get("route") or "") == url:
                return spanish_ui_text(str(item.get("navTitleEs") or item.get("titleEs") or fallback))
    rows = [row for row in NAVIGATION if str(row.get("url") or "") == url]
    rows.sort(key=lambda row: (int(row.get("sort_order", row.get("sortOrder", 999)) or 999), str(row.get("id", ""))))
    if not rows:
        return fallback
    row = rows[0]
    translations = row.get("translations") if isinstance(row.get("translations"), dict) else {}
    localized = translations.get(locale) if isinstance(translations, dict) else None
    if locale == "es" and not localized:
        # Older D1 navigation rows have no translations_json column value yet.
        # Use the reviewed catalogue fields and shared labels until the seed
        # migration fills the missing D1 translations.
        route_labels = {
            "/about/": text("es", "about"), "/faq/": text("es", "faq_title"),
            "/capabilities/": text("es", "machine"), "/samples/": text("es", "samples"),
            "/news/": text("es", "news"), "/video/": text("es", "video"),
            "/contact/": text("es", "contact_us"),
            "/news/Bottle-cap-molds.html": "Noticias sobre moldes de tapas",
            "/Bottle-Cap-Machine/Bottle-Cap-Machine.html": "Máquinas para tapas de botella",
        }
        localized = route_labels.get(url)
        if not localized:
            for item in CATALOG.get("categories", []):
                if isinstance(item, dict) and str(item.get("route") or "") == url:
                    localized = item.get("navTitleEs") or item.get("titleEs")
                    break
    value = str(localized or row.get("label") or fallback)
    return spanish_ui_text(value) if locale == "es" else value

def product_navigation_items() -> list[dict]:
    """Merge D1 product children with the checked-in visual catalogue.

    D1 controls additions, order and labels; the catalogue keeps existing
    families visible when an older database has not yet been seeded with every
    child row.
    """
    by_route = {str(item.get("route") or ""): item for item in CAP_MOULD_SERIES if isinstance(item, dict)}
    children = [row for row in NAVIGATION if str(row.get("parent_id") or row.get("parentId") or "") == "products" and str(row.get("url") or "").startswith("/")]
    children.sort(key=lambda row: (int(row.get("sort_order", row.get("sortOrder", 999)) or 999), str(row.get("id", ""))))
    result = []
    seen = set()
    for row in children:
        route = str(row.get("url") or "")
        item = by_route.get(route)
        if item is None:
            match = re.fullmatch(r"/product/([a-z0-9][a-z0-9-]{1,63})\.html", route)
            if match:
                item = {"slug": match.group(1), "route": route, "title": str(row.get("label") or match.group(1).replace("-", " ").title()), "navTitle": str(row.get("label") or "")}
        if item and route not in seen:
            item = dict(item)
            item["_navLabel"] = row.get("label") or ""
            result.append(item)
            seen.add(route)
    for item in CAP_MOULD_SERIES:
        route = str(item.get("route") or "")
        if route not in seen:
            result.append(item)
    return result

def localized_override(locale: str, route: str) -> dict:
    value = TRANSLATION_OVERRIDES.get(("page:" + route, locale))
    return value if isinstance(value, dict) else {}


def product_slug_for_route(route: str) -> str:
    """Resolve a public product route to the catalogue's canonical slug."""
    manifest_slug = PRODUCT_SLUG_BY_ROUTE.get(str(route or ""))
    if manifest_slug:
        return manifest_slug
    for item in CATALOG.get("categories", []):
        if not isinstance(item, dict):
            continue
        if str(item.get("route") or "") == route:
            return str(item.get("slug") or "").strip().lower()
    match = re.fullmatch(r"/product/([^/]+)\.html", route)
    return match.group(1).strip().lower() if match else ""


def page_override_for(locale: str, route: str) -> dict:
    """Return route metadata, preferring the product SEO row for this locale."""
    value = dict(PAGE_OVERRIDES.get(route, {}))
    if locale == "es" and route in ES_SEO and not STRICT_D1:
        # site_pages stores the source-language SEO row.  Until a localized
        # page override exists, the reviewed Spanish SEO registry is the
        # correct locale-specific value; it must not inherit English metadata.
        title, description = ES_SEO[route]
        value["seoTitle"] = title
        value["metaDescription"] = description
    slug = product_slug_for_route(route)
    if slug:
        product = PRODUCT_SEO_OVERRIDES.get((slug, locale)) or PRODUCT_SEO_OVERRIDES.get((slug, "en"))
        if not product:
            # Older published product rows were seeded with reviewed localized
            # title/description fields before xuyi_product_seo was introduced.
            # They are still D1-owned values, so use them as the effective SEO
            # record rather than falling back to a source-only string.
            for row in STATE.get("products", []):
                if not isinstance(row, dict) or str(row.get("model") or "").strip().lower() != slug:
                    continue
                content = row.get("content") if isinstance(row.get("content"), dict) else {}
                suffix = "Es" if locale == "es" else ""
                title = str(content.get("seoTitle" + suffix) or content.get("titleEs" if locale == "es" else "title") or content.get("nameEs" if locale == "es" else "name") or "").strip()
                description = str(content.get("seoDescription" + suffix) or content.get("descriptionEs" if locale == "es" else "description") or content.get("shortEs" if locale == "es" else "short") or "").strip()
                if title and description:
                    product = {"seoTitle": title, "metaDescription": description}
                break
        if not product:
            if not STRICT_D1:
                fallback = PRODUCT_FALLBACK_SEO.get(slug) if locale == "es" else None
                if fallback:
                    product = fallback
                else:
                    for item in CATALOG.get("categories", []):
                        if not isinstance(item, dict) or str(item.get("slug") or "").strip().lower() != slug:
                            continue
                        title = str(item.get("title") or "").strip()
                        description = str(item.get("description") or "").strip()
                        if title and description:
                            product = {"seoTitle": title, "metaDescription": description}
                        break
            elif not product:
                raise RuntimeError("Strict D1 product SEO missing for " + slug + ":" + locale)
        if product:
            value.update(product)
    # The two aggregate catalogues previously inherited the short launch
    # labels ("Products | LEYA MOULD") from the first D1 seed.  Keep D1 as the
    # source of truth, but enforce the reviewed search-intent vocabulary when
    # a stored row is still that generic.  This is a normalization guard, not
    # a business-content fallback: an owner-authored, specific title or
    # description is left untouched.
    if route == "/" and locale == "en":
        # Keep the homepage aligned with the reviewed English search-intent
        # vocabulary. D1 remains authoritative; this only normalizes a legacy
        # row that lacks the three agreed buyer terms.
        current_title = str(value.get("seoTitle") or "").strip()
        current_description = str(value.get("metaDescription") or "").strip()
        title_lower = current_title.lower()
        description_lower = current_description.lower()
        if not all(term in title_lower for term in ("mold maker", "mold")):
            value["seoTitle"] = "Plastic Cap Mould Manufacturer & Mold Maker in China | LEYA MOULD"
        if not all(term in description_lower for term in ("mold maker", "plastic mold", "injection mold")):
            value["metaDescription"] = (
                "LEYA MOULD is a China plastic cap mould manufacturer and plastic mold maker "
                "for injection mold projects, supporting packaging from design through trial and handover."
            )
    if route in {"/products/", "/Plastic-cap-mold.html"}:
        current_title = str(value.get("seoTitle") or "").strip()
        current_description = str(value.get("metaDescription") or "").strip()
        title_lower = current_title.lower()
        description_lower = current_description.lower()
        if locale == "es":
            if not any(term in title_lower for term in ("molde", "moldes", "fabricante")):
                value["seoTitle"] = "Familias de moldes | Fabricante de moldes de plástico | LEYA MOULD"
            if not all(term in description_lower for term in ("molde", "plástico", "inyección")):
                value["metaDescription"] = (
                    "Explore familias de moldes de plástico e inyección para envases de tapas; "
                    "compare aplicaciones, cavidades y datos para cotizar con LEYA MOULD."
                )
        else:
            if not any(term in title_lower for term in ("mold", "mould", "manufacturer", "maker")):
                value["seoTitle"] = "Mould Product Families | Plastic Mold Manufacturer | LEYA MOULD"
            if not all(term in description_lower for term in ("plastic mold", "injection mold")):
                value["metaDescription"] = (
                    "Explore plastic mold and injection mold families for bottle-cap packaging projects; "
                    "compare applications, cavity plans and quotation inputs with LEYA MOULD."
                )
    return value


def effective_robots(route: str) -> str:
    """Apply the launch gate while preventing stale pre-launch D1 defaults.

    Before launch, every public route is blocked. Once indexing is approved,
    the public canonical catalogue is indexable even if an older D1 page row
    still carries the pre-launch ``noindex,nofollow`` default. Compatibility
    aliases and the 404 document remain out of the index.
    """
    if not INDEXING_APPROVED:
        return "noindex,nofollow"
    if route in CANONICAL_ALIASES or route == "/404.html":
        return "noindex,follow"
    value = str(PAGE_OVERRIDES.get(route, {}).get("robots") or "index,follow")
    if value == "noindex,nofollow":
        return "index,follow"
    return value if value in {"index,follow", "noindex,follow", "noindex,nofollow"} else "index,follow"


def sitemap_enabled(route: str) -> bool:
    """Include every public canonical route once indexing is approved.

    The D1 page registry was seeded while the site was pre-launch and many
    rows still carry ``sitemap_enabled=0`` from that safety state. The launch
    flag is the explicit owner decision to expose the full reviewed catalogue;
    legacy aliases and the 404 document remain excluded.
    """
    if not INDEXING_APPROVED:
        return False
    if route in CANONICAL_ALIASES or route == "/404.html":
        return False
    return True


def canonical_route_from_localized(route: str) -> str:
    """Strip a configured locale prefix from a generated public URL."""
    value = str(route or "")
    for lang in LOCALES:
        prefix = str(lang.get("pathPrefix") or "").strip("/")
        if prefix and value.startswith("/" + prefix + "/"):
            return value[len(prefix) + 1 :]
    return value

def effective_banners(locale: str) -> list[dict]:
    slides = BANNER_CONFIG.get("slides", []) if isinstance(BANNER_CONFIG, dict) else []
    if not isinstance(slides, list) or len(slides) != 3:
        return []
    result = []
    for slide in slides:
        if not isinstance(slide, dict):
            return []
        value = dict(slide)
        translated = slide.get("translations", {}).get(locale, {}) if isinstance(slide.get("translations"), dict) else {}
        if isinstance(translated, dict):
            value.update({key: translated[key] for key in ("title", "highlight", "description", "alt", "cta") if isinstance(translated.get(key), str) and translated[key].strip()})
        if locale == "es":
            # Keep the D1 banner row authoritative while cleaning legacy
            # English shells when an older row has no reviewed Spanish branch.
            for key in ("title", "highlight", "description", "alt", "cta"):
                if isinstance(value.get(key), str):
                    value[key] = spanish_ui_text(value[key])
        elif locale == "en" and isinstance(value.get("title"), str) and "China" not in value["title"]:
            # Keep the home H1 specific to the actual operating base without
            # changing owner-authored banner wording more broadly.
            value["title"] = value["title"].replace("Your Trusted", "Your Trusted China", 1)
        if not all(isinstance(value.get(key), str) and value[key].strip() for key in ("img", "link", "title", "highlight", "description", "alt", "cta")):
            return []
        result.append({key: value[key] for key in ("img", "link", "title", "highlight", "description", "alt", "cta")})
    return result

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

TEXT = {
    "en": {
        "home": "Home", "about": "About us", "products": "Products", "capabilities": "Capabilities",
        "process": "How We Work", "news": "News", "samples": "Samples", "video": "Video", "cap_mould": "Cap Mould", "machine": "Machine", "contact_us": "Contact Us", "contact": "Contact", "quote": "Request a Quote",
        "hero_eyebrow": "PRECISION MOULDING · ENGINEERING · SUPPORT",
        "hero_title": "Your Trusted China Plastic Cap Mould Manufacturer",
        "hero_text": "LEYA MOULD is a China plastic cap mould maker and plastic mold maker for global packaging projects, with injection mold review and clear engineering control from design through trial and handover.",
        "hero_primary": "Explore Mould Categories →", "hero_secondary": "Tell Us About Your Project",
        "hero_note": "LEYA MOULD · Huangyan, Taizhou, Zhejiang, China",
        "categories_eyebrow": "MOULD CATEGORIES", "categories_title": "Tooling directions for packaging and product makers.",
        "categories_text": "Start with a product family. We will confirm the drawing, material, cavity plan, machine interface and evidence required for a responsible quotation.",
        "why_eyebrow": "WHY LEYA MOULD", "why_title": "A practical engineering conversation before steel is cut.",
        "why_text": "A mould project is easier to control when the product drawing, resin, machine, quality points and sample plan are discussed together. LEYA MOULD keeps the workflow clear and project-specific.",
        "advantages": [("Design review", "Part geometry, parting line, cooling and ejection are checked against the intended process."), ("Project matching", "The tooling brief records the mould family, material, machine interface and target output information supplied by the buyer."), ("Sample-led decisions", "Trial parts and agreed inspection points guide optimisation before production handover."), ("Clear communication", "Drawings, PDFs, photos and revision notes stay attached to the enquiry." )],
        "process_eyebrow": "HOW WE WORK", "process_title": "From drawing to a controlled tooling handover.",
        "process_steps": [("01", "Share Design", "Send your drawing or sample for an initial technical review."), ("02", "DFM Analysis", "Review mould flow, parting, cooling and optimisation opportunities."), ("03", "Manufacturing", "Coordinate precision machining, EDM, fitting and heat treatment."), ("04", "Trial & Inspection", "Complete trial runs, dimensional checks and agreed inspection evidence."), ("05", "Delivery & Support", "Keep approved files, delivery notes and technical support connected.")],
        "technical_eyebrow": "TECHNICAL CONTENT", "technical_title": "Built around evidence, not generic promises.",
        "technical_text": "Product drawings, high-resolution images and PDFs will be added to the relevant category as they are approved. Until then, category pages clearly show which information is still to be confirmed.",
        "technical_cta": "Send a Drawing or PDF →", "resources_title": "Mould project resources", "resources_text": "Share the part drawing, target resin, expected cavities, machine model, sample or PDF. We will return with the questions needed for a useful quotation.",
        "footer_tagline": "Bottle, cap, preform and custom product mould support for international buyers.", "footer_products": "Products", "footer_capabilities": "Capabilities", "footer_contact": "Contact Us", "footer_quick_links": "Quick Links", "footer_sitemap": "Sitemap", "footer_design": "Mould Design & Engineering", "footer_manufacturing": "Precision Manufacturing", "footer_quality": "Quality & Inspection", "footer_support": "Trial & Technical Support", "footer_quote": "Request a Quote →", "footer_faq": "FAQs", "footer_privacy": "Privacy Policy", "footer_sticky": "Mould Project Enquiries", "footer_cta_title": "Ready to discuss your mould project?", "footer_cta_text": "Send your drawing, sample or PDF and tell us the production target.", "footer_eyebrow": "LEYA MOULD · ENGINEERING · MANUFACTURING", "form_required": "Company name, work email and project requirements are required. Technical drawings, samples and documents can be attached later by email or WhatsApp.", "form_company": "Company Name", "form_email": "Work Email", "form_category": "Mould Category", "form_quantity": "Estimated Quantity", "form_country": "Destination Country", "form_type": "Inquiry Type", "form_quote": "Request a Quote", "form_new": "New Mould Design", "form_review": "Existing Mould Review", "form_tech": "Technical Consultation", "form_material": "Target Material", "form_advise": "Please advise", "form_other": "Other / to be confirmed", "form_requirements": "Your Requirements", "form_consent": "I agree to the", "form_privacy": "privacy policy", "form_submit": "Send Project Enquiry →", "form_aria": "Mould project enquiry form", "back": "Back to Home →", "learn": "Learn More →", "view": "View Category →", "category_note": "Technical specifications, images and PDF references are added after project review.", "contact_title": "Tell us about your mould project.", "contact_intro": "Send the part drawing, sample, target material, cavity plan, machine information and delivery market. We will reply with the next technical questions.", "faq_title": "Mould project questions", "faq_intro": "A short starting point for buyers preparing a tooling enquiry.", "about_title": "About LEYA MOULD", "about_text": "LEYA MOULD Co.,Ltd is a mould-project brand based in Huangyan, Taizhou, Zhejiang Province, China. The site is being prepared around an evidence-led catalogue for packaging and product tooling.", "privacy_title": "Privacy & enquiry data", "privacy_text": "We use the information you submit to respond to mould project enquiries, technical questions and quotation requests. Contact amyhu@leyamould.com for data questions.", "blog_title": "Mould project resources", "blog_text": "Technical articles and approved project resources will be added as the mould catalogue is reviewed.",
    },
    "es": {}, "pt": {}, "ru": {}, "tr": {}
}
TEXT["es"] = {**TEXT["en"], "home":"Inicio", "about":"Sobre nosotros", "products":"Productos", "capabilities":"Capacidades", "process":"Cómo trabajamos", "news":"Recursos", "contact":"Contacto", "quote":"Solicitar cotización", "hero_eyebrow":"MOLDES DE PRECISIÓN · INGENIERÍA · SOPORTE", "hero_title":"Moldes preparados para su próxima producción.", "hero_text":"LEYA MOULD acompaña proyectos de moldes para preformas, tapones, botellas y cubiertos desde la revisión del diseño hasta las pruebas.", "hero_primary":"Explorar categorías →", "hero_secondary":"Cuéntenos su proyecto", "categories_eyebrow":"CATEGORÍAS DE MOLDES", "categories_title":"Direcciones de utillaje para fabricantes de envases y productos.", "categories_text":"Comience con una familia de productos. Confirmaremos el plano, material, cavidades, máquina y evidencias necesarias.", "why_eyebrow":"POR QUÉ LEYA MOULD", "why_title":"Una conversación técnica antes de fabricar el acero.", "why_text":"Un proyecto de moldes se controla mejor cuando se revisan juntos el plano, la resina, la máquina, los puntos de calidad y el plan de muestras.", "technical_eyebrow":"CONTENIDO TÉCNICO", "technical_title":"Basado en evidencias, no en promesas genéricas.", "technical_text":"Las imágenes de alta resolución y los PDF aprobados se añadirán a cada categoría cuando estén disponibles.", "technical_cta":"Enviar plano o PDF →", "resources_title":"Recursos del proyecto", "resources_text":"Comparta el plano, resina, cavidades, máquina, muestra o PDF. Responderemos con las preguntas necesarias.", "footer_tagline":"Soporte para moldes de botellas, tapones, preformas y productos a medida.", "footer_products":"Productos", "footer_capabilities":"Capacidades", "footer_contact":"Contacto", "footer_design":"Diseño e ingeniería", "footer_manufacturing":"Fabricación de precisión", "footer_quality":"Calidad e inspección", "footer_support":"Pruebas y soporte técnico", "footer_quote":"Solicitar cotización →", "footer_faq":"Preguntas frecuentes", "footer_privacy":"Privacidad", "footer_sticky":"Consultas de moldes", "footer_cta_title":"¿Hablamos de su proyecto?", "footer_cta_text":"Envíe su plano, muestra o PDF y el objetivo de producción.", "footer_eyebrow":"LEYA MOULD · INGENIERÍA · FABRICACIÓN", "contact_title":"Cuéntenos su proyecto de moldes.", "contact_intro":"Envíe el plano, muestra, material, cavidades, máquina y mercado de destino.", "faq_title":"Preguntas sobre moldes", "faq_intro":"Puntos iniciales para preparar una consulta técnica.", "about_title":"Sobre LEYA MOULD", "about_text":"LEYA MOULD Co.,Ltd es una marca de proyectos de moldes con sede en Huangyan, Taizhou, Zhejiang, China.", "privacy_title":"Privacidad y consultas", "privacy_text":"Usamos los datos enviados para responder consultas técnicas y solicitudes de cotización. Contacte con amyhu@leyamould.com.", "blog_title":"Recursos de moldes", "blog_text":"Los artículos técnicos y recursos aprobados se añadirán al revisar el catálogo."}
TEXT["pt"] = {**TEXT["en"], "home":"Início", "about":"Sobre nós", "products":"Produtos", "capabilities":"Capacidades", "process":"Como trabalhamos", "news":"Recursos", "contact":"Contato", "quote":"Solicitar cotação", "hero_eyebrow":"MOLDES DE PRECISÃO · ENGENHARIA · SUPORTE", "hero_title":"Moldes preparados para a sua próxima produção.", "hero_text":"A LEYA MOULD apoia projetos de moldes para pré-formas, tampas, garrafas e talheres desde a revisão do desenho até os testes.", "hero_primary":"Explorar categorias →", "hero_secondary":"Fale sobre o seu projeto", "categories_eyebrow":"CATEGORIAS DE MOLDES", "categories_title":"Soluções de ferramentaria para fabricantes de embalagens e produtos.", "categories_text":"Comece por uma família de produtos. Confirmaremos desenho, material, cavidades, máquina e evidências necessárias.", "why_eyebrow":"POR QUE LEYA MOULD", "why_title":"Uma conversa de engenharia antes de cortar o aço.", "why_text":"Um projeto de moldes é mais controlável quando desenho, resina, máquina, qualidade e amostras são analisados juntos.", "technical_eyebrow":"CONTEÚDO TÉCNICO", "technical_title":"Construído com evidências, não promessas genéricas.", "technical_text":"Imagens em alta resolução e PDFs aprovados serão adicionados a cada categoria quando disponíveis.", "technical_cta":"Enviar desenho ou PDF →", "resources_title":"Recursos do projeto", "resources_text":"Envie desenho, resina, cavidades, máquina, amostra ou PDF. Retornaremos com as perguntas técnicas necessárias.", "footer_tagline":"Suporte para moldes de garrafas, tampas, pré-formas e produtos personalizados.", "footer_products":"Produtos", "footer_capabilities":"Capacidades", "footer_contact":"Contato", "footer_design":"Projeto e engenharia", "footer_manufacturing":"Fabricação de precisão", "footer_quality":"Qualidade e inspeção", "footer_support":"Testes e suporte técnico", "footer_quote":"Solicitar cotação →", "footer_faq":"Perguntas frequentes", "footer_privacy":"Privacidade", "footer_sticky":"Consultas de moldes", "footer_cta_title":"Vamos conversar sobre o seu projeto?", "footer_cta_text":"Envie desenho, amostra ou PDF e a meta de produção.", "footer_eyebrow":"LEYA MOULD · ENGENHARIA · FABRICAÇÃO", "contact_title":"Fale sobre o seu projeto de moldes.", "contact_intro":"Envie desenho, amostra, material, cavidades, máquina e mercado de destino.", "faq_title":"Perguntas sobre moldes", "faq_intro":"Pontos iniciais para preparar uma consulta técnica.", "about_title":"Sobre a LEYA MOULD", "about_text":"A LEYA MOULD Co.,Ltd é uma marca de projetos de moldes sediada em Huangyan, Taizhou, Zhejiang, China.", "privacy_title":"Privacidade e consultas", "privacy_text":"Usamos os dados enviados para responder consultas técnicas e pedidos de cotação. Contacte amyhu@leyamould.com.", "blog_title":"Recursos de moldes", "blog_text":"Artigos técnicos e recursos aprovados serão adicionados após a revisão do catálogo."}
TEXT["ru"] = {**TEXT["en"], "home":"Главная", "about":"О компании", "products":"Продукция", "capabilities":"Возможности", "process":"Как мы работаем", "news":"Ресурсы", "contact":"Контакты", "quote":"Запросить расчёт", "hero_eyebrow":"ПРЕЦИЗИОННЫЕ ПРЕСС-ФОРМЫ · ИНЖИНИРИНГ · ПОДДЕРЖКА", "hero_title":"Пресс-формы для вашего следующего производства.", "hero_text":"LEYA MOULD сопровождает проекты пресс-форм для преформ, крышек, бутылок и столовых приборов от проверки чертежа до испытаний.", "hero_primary":"Категории пресс-форм →", "hero_secondary":"Обсудить проект", "categories_eyebrow":"КАТЕГОРИИ ПРЕСС-ФОРМ", "categories_title":"Оснастка для производителей упаковки и изделий.", "categories_text":"Выберите семейство изделий. Мы уточним чертёж, материал, число гнёзд, машину и необходимые подтверждения.", "why_eyebrow":"ПОЧЕМУ LEYA MOULD", "why_title":"Практический инженерный диалог до изготовления стали.", "why_text":"Проект проще контролировать, когда чертёж, полимер, машина, контроль качества и образцы рассматриваются вместе.", "technical_eyebrow":"ТЕХНИЧЕСКИЕ МАТЕРИАЛЫ", "technical_title":"Опора на подтверждённые данные, а не общие обещания.", "technical_text":"Одобренные изображения высокого разрешения и PDF будут добавлены к категориям после проверки.", "technical_cta":"Отправить чертёж или PDF →", "resources_title":"Материалы проекта", "resources_text":"Отправьте чертёж, полимер, число гнёзд, данные машины, образец или PDF. Мы вернёмся с необходимыми вопросами.", "footer_tagline":"Пресс-формы для бутылок, крышек, преформ и изделий по индивидуальному проекту.", "footer_products":"Продукция", "footer_capabilities":"Возможности", "footer_contact":"Контакты", "footer_design":"Проектирование и инжиниринг", "footer_manufacturing":"Прецизионное производство", "footer_quality":"Качество и контроль", "footer_support":"Испытания и техническая поддержка", "footer_quote":"Запросить расчёт →", "footer_faq":"Вопросы", "footer_privacy":"Конфиденциальность", "footer_sticky":"Запрос по пресс-форме", "footer_cta_title":"Обсудим ваш проект пресс-формы?", "footer_cta_text":"Отправьте чертёж, образец или PDF и цель производства.", "footer_eyebrow":"LEYA MOULD · ИНЖИНИРИНГ · ПРОИЗВОДСТВО", "contact_title":"Расскажите о проекте пресс-формы.", "contact_intro":"Отправьте чертёж, образец, материал, число гнёзд, данные машины и рынок.", "faq_title":"Вопросы о пресс-формах", "faq_intro":"Краткая основа для подготовки технического запроса.", "about_title":"О компании LEYA MOULD", "about_text":"LEYA MOULD Co.,Ltd — бренд проектов пресс-форм из Хуанъяня, Тайчжоу, провинция Чжэцзян, Китай.", "privacy_title":"Конфиденциальность и запросы", "privacy_text":"Мы используем отправленные данные для ответа на технические запросы и расчёты. Свяжитесь с amyhu@leyamould.com.", "blog_title":"Ресурсы по пресс-формам", "blog_text":"Технические статьи и одобренные материалы будут добавлены после проверки каталога."}
TEXT["tr"] = {**TEXT["en"], "home":"Ana Sayfa", "about":"Hakkımızda", "products":"Ürünler", "capabilities":"Yetenekler", "process":"Nasıl Çalışıyoruz", "news":"Kaynaklar", "contact":"İletişim", "quote":"Teklif İste", "hero_eyebrow":"HASSAS KALIPLAMA · MÜHENDİSLİK · DESTEK", "hero_title":"Bir sonraki üretiminiz için kalıplar.", "hero_text":"LEYA MOULD; preform, kapak, şişe ve çatal-bıçak kalıp projelerine tasarım incelemesinden denemeye kadar destek verir.", "hero_primary":"Kalıp Kategorilerini Gör →", "hero_secondary":"Projenizi Anlatın", "categories_eyebrow":"KALIP KATEGORİLERİ", "categories_title":"Ambalaj ve ürün üreticileri için kalıp yönleri.", "categories_text":"Bir ürün ailesi seçin. Çizim, malzeme, göz sayısı, makine ve gerekli kanıtları birlikte netleştirelim.", "why_eyebrow":"NEDEN LEYA MOULD", "why_title":"Çelik işlenmeden önce pratik mühendislik görüşmesi.", "why_text":"Çizim, reçine, makine, kalite noktaları ve numune planı birlikte incelendiğinde proje daha iyi kontrol edilir.", "technical_eyebrow":"TEKNİK İÇERİK", "technical_title":"Genel vaatler yerine kanıta dayalı çalışma.", "technical_text":"Onaylanan yüksek çözünürlüklü görseller ve PDF'ler inceleme sonrasında ilgili kategoriye eklenir.", "technical_cta":"Çizim veya PDF Gönder →", "resources_title":"Proje kaynakları", "resources_text":"Çizim, reçine, göz sayısı, makine, numune veya PDF gönderin. Gerekli teknik sorularla geri dönelim.", "footer_tagline":"Şişe, kapak, preform ve özel ürün kalıpları için uluslararası proje desteği.", "footer_products":"Ürünler", "footer_capabilities":"Yetenekler", "footer_contact":"İletişim", "footer_design":"Kalıp tasarımı ve mühendislik", "footer_manufacturing":"Hassas üretim", "footer_quality":"Kalite ve kontrol", "footer_support":"Deneme ve teknik destek", "footer_quote":"Teklif İste →", "footer_faq":"SSS", "footer_privacy":"Gizlilik", "footer_sticky":"Kalıp proje talepleri", "footer_cta_title":"Kalıp projenizi görüşelim mi?", "footer_cta_text":"Çiziminizi, numunenizi veya PDF'inizi ve üretim hedefinizi gönderin.", "footer_eyebrow":"LEYA MOULD · MÜHENDİSLİK · ÜRETİM", "contact_title":"Kalıp projenizi anlatın.", "contact_intro":"Parça çizimini, numuneyi, malzemeyi, göz sayısını, makineyi ve hedef pazarı gönderin.", "faq_title":"Kalıp projesi soruları", "faq_intro":"Teknik bir talep hazırlayan alıcılar için kısa başlangıç bilgileri.", "about_title":"LEYA MOULD Hakkında", "about_text":"LEYA MOULD Co.,Ltd, Huangyan, Taizhou, Zhejiang, Çin merkezli bir kalıp proje markasıdır.", "privacy_title":"Gizlilik ve talepler", "privacy_text":"Gönderdiğiniz bilgileri teknik sorulara ve teklif taleplerine yanıt vermek için kullanırız. amyhu@leyamould.com adresinden ulaşabilirsiniz.", "blog_title":"Kalıp proje kaynakları", "blog_text":"Teknik makaleler ve onaylı proje kaynakları katalog incelendikçe eklenecektir."}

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

def esc(value: object) -> str:
    return html.escape(str(value or ""), quote=True)

def text(locale: str, key: str) -> str:
    localized = COMMON_COPY.get(locale) if isinstance(COMMON_COPY.get(locale), dict) else {}
    source = COMMON_COPY.get("en") if isinstance(COMMON_COPY.get("en"), dict) else {}
    value = localized.get(key) if key in localized else None
    if isinstance(value, str) and value.strip():
        if locale == "en" and key == "hero_title" and "China" not in value and "Your Trusted" in value:
            value = value.replace("Your Trusted", "Your Trusted China", 1)
        return spanish_ui_text(value) if locale == "es" else value
    if locale != "en" and STRICT_D1:
        raise RuntimeError("Strict D1 common copy missing for " + locale + ":" + key)
    if locale != "en":
        fallback_value = TEXT.get(locale, {}).get(key)
        if isinstance(fallback_value, str) and fallback_value.strip():
            return fallback_value
    value = source.get(key)
    if isinstance(value, str) and value.strip():
        if locale == "en" and key == "hero_title" and "China" not in value and "Your Trusted" in value:
            value = value.replace("Your Trusted", "Your Trusted China", 1)
        return value
    if STRICT_D1:
        raise RuntimeError("Strict D1 common copy missing for " + locale + ":" + key)
    return str(TEXT.get(locale, TEXT["en"]).get(key, TEXT["en"].get(key, key)))

def data(locale: str, key: str):
    return TEXT.get(locale, TEXT["en"]).get(key, TEXT["en"].get(key, []))

def route_for(locale: str, route: str) -> str:
    prefix = next((row["pathPrefix"] for row in LOCALES if row["code"] == locale), "")
    return route if not prefix else "/" + prefix + route

def local_link(locale: str, route: str) -> str:
    return route_for(locale, route)

def localized_href(locale: str, route: str) -> str:
    return local_link(locale, route)

def catalog_text(locale: str, item: dict, key: str) -> str:
    """Return the reviewed Spanish catalogue field when one exists."""
    if locale == "es":
        translated = item.get(key + "Es")
        if isinstance(translated, str) and translated.strip():
            return spanish_ui_text(translated.strip())
    value = str(item.get(key) or "")
    return spanish_ui_text(value) if locale == "es" else value

def image(path: str, alt: str, loading: str = "lazy") -> str:
    return '<img src="' + esc(path) + '" alt="' + esc(alt) + '" loading="' + loading + '" decoding="async">'


def seo_page_title(value: str) -> str:
    """Return one clean brand-suffixed title for every canonical page.

    Older D1 SEO rows may already contain the shared brand suffix.  Removing
    only repeated trailing suffixes keeps the editor's actual title intact
    while preventing ``LEYA MOULD | LEYA MOULD`` from reaching SERPs and
    structured data.
    """
    title = str(value or "").strip()
    suffix = re.escape(BRAND_DISPLAY)
    title = re.sub(r"(?:\s*\|\s*" + suffix + r")+\s*$", "", title, flags=re.I)
    return (title + " | " + BRAND_DISPLAY).strip(" |")

def render_template(name: str, **values: str) -> str:
    content = (ROOT / "templates/site" / (name + ".html")).read_text(encoding="utf-8").rstrip("\n")
    for key, value in values.items():
        content = content.replace("{{" + key + "}}", str(value))
    if "{{" in content:
        raise ValueError("Unfilled mould template placeholder: " + name)
    return content

TEXT["en"].update({"contact_title": "Contact LEYA MOULD", "contact_intro": "Your trusted partner for high-quality plastic cap moulds. Send your project details and we will reply promptly."})

# The samples page follows the reference site's editorial list: one product at a
# time, with its image, application notes and the mould used to make it.
SAMPLE_ITEMS = [
    {"image": "water-cap.jpg", "alt": "29/25mm water bottle cap sample", "name": "29/25mm Water Bottle Cap", "description": "This lightweight, tamper-evident cap is the industry standard for still and mineral water bottles. It features a clean break-ring for consumer safety, a smooth top surface for high-speed inkjet coding, and a reliable inner plug seal. The cap is injection molded from food-grade PP with a precise thread profile that fits all standard 29/25mm neck finishes.", "mold": "Manufactured with: 96-Cavity High-Speed Water Cap Mold (Model SH-W96)", "applications": ["Mineral water", "Flavored water", "Sparkling water", "Small PET bottles"]},
    {"image": "csd-cap.jpg", "alt": "PCO 1881 carbonated soft drink cap sample", "name": "PCO 1881 Carbonated Soft Drink Cap", "description": "Designed to safely contain pressurized beverages, this PCO 1881 cap combines a deep tamper-evident band with a triple-seal design that prevents gas escape. The cap is molded in a vibrant blue using UV-resistant pigments that will not fade. The knurled sidewall offers a secure grip, and the venting slots prevent blow-off during capping.", "mold": "Manufactured with: 72-Cavity PCO 1881 High-Pressure Cap Mold (Model SH-CSD72)", "applications": ["Cola & lemonade", "Sparkling juice", "Soda water", "Energy drinks"]},
    {"image": "hotfill-cap.jpg", "alt": "38mm hot fill cap sample", "name": "38mm Hot Fill Cap with Tapered Seal", "description": "Engineered for juices and teas filled at up to 90°C, this cap uses a thick, flexible sealing plug that compensates for vacuum build-up as the liquid cools. The tamper-evident band includes six break points that snap evenly, leaving no sharp edges. The top is recessed to accommodate a foil induction seal, and the side ribs provide a confident grip.", "mold": "Manufactured with: 48-Cavity Hot Fill Cap Mold (Model SH-HF48)", "applications": ["Fruit juices", "Iced tea", "Sports drinks", "Flavored milk"]},
    {"image": "oil-cap.jpg", "alt": "Pull-ring edible oil cap sample", "name": "Pull-Ring Edible Oil Cap with Pourer", "description": "A convenient two-piece closure combining a tamper-evident pull-ring and an integrated hinged pourer. Once the ring is removed, the pourer can be flipped open to allow smooth, drip-free dispensing. The cap body is molded in FDA-compliant PP, while the pourer hinge uses a living-hinge design tested for over 10,000 cycles.", "mold": "Manufactured with: 32-Cavity Oil Cap Mold with Integrated Pourer (Model SH-OC32)", "applications": ["Olive oil", "Sunflower oil", "Soybean oil", "Canola oil"]},
    {"image": "soysauce-cap.jpg", "alt": "Soy sauce dispensing cap sample", "name": "Dispensing Cap for Soy Sauce & Condiments", "description": "A compact flip-top cap featuring a silicone valve that opens under slight pressure and closes instantly to prevent dripping. The transparent PP body allows users to see the remaining sauce level, while the over-cap provides hygiene protection. The orifice is precisely laser-drilled for consistent flow, and the snap-fit hinge is robust enough for daily use.", "mold": "Manufactured with: 24-Cavity Condiment Dispensing Cap Mold (Model SH-CD24)", "applications": ["Soy sauce", "Vinegar", "Ketchup", "Hot sauce"]},
    {"image": "pharma-cap.jpg", "alt": "Child-resistant medical cap sample", "name": "Child-Resistant Pharma Cap with Desiccant Chamber", "description": "A dual-function closure requiring simultaneous push and turn to open, preventing accidental child access. The integrated desiccant chamber holds a silica gel canister that absorbs moisture, keeping tablets dry. The cap is molded in medical-grade PP and meets USP <671> and ISO 8317 standards.", "mold": "Manufactured with: 16-Cavity Child-Resistant Medical Cap Mold (Model SH-CR16)", "applications": ["Pharmaceutical tablets", "Vitamins & supplements", "Effervescent tubes", "Diagnostic kits"]},
    {"image": "disc-top-cap.jpg", "alt": "High-gloss disc-top cap sample", "name": "High-Gloss Disc-Top Cap for Shampoo Bottles", "description": "An elegant disc-top closure with a mirror-polished surface achieved through diamond-polished mold cavities. The actuator opens with a light press and snaps back into place silently, thanks to a spring-loaded mechanism. The cap is molded in crystal-clear PETG, offering glass-like transparency and scratch resistance.", "mold": "Manufactured with: 8-Cavity Cosmetic Disc-Top Cap Mold (Model SH-CT8)", "applications": ["Shampoo & conditioner", "Body wash", "Hand soap", "Lotions & creams"]},
    {"image": "flip-top-cap.jpg", "alt": "Living-hinge flip-top cap sample", "name": "Living-Hinge Flip-Top Cap for Household Products", "description": "A robust flip-top cap with a living hinge that has been tested to withstand more than 50,000 open-close cycles without failure. The cap features an audible snap when closed and a wide dispensing orifice for easy pouring of thick liquids. The top surface is flat and smooth, suitable for labeling or hot-foil stamping.", "mold": "Manufactured with: 32-Cavity Flip-Top Cap Mold (Model SH-FT32)", "applications": ["Hand sanitizer", "Dish soap", "Shampoo", "Liquid detergent"]},
    {"image": "tamper-evident-cap.jpg", "alt": "Tamper-evident cap sample", "name": "Break-Ring Tamper-Evident Cap for Beverage", "description": "This cap features a clearly visible break-ring that separates upon opening, providing immediate evidence of tampering. The bridges are precisely molded to ensure a uniform break force of 12-18 N·m, compliant with beverage industry standards. The cap is designed for high-speed capping lines and includes internal knurling for a secure grip during application.", "mold": "Manufactured with: 72-Cavity Tamper-Evident Cap Mold (Model SH-TE72)", "applications": ["Juice bottles", "Water bottles", "Milk bottles", "Sauce jars"]},
    {"image": "push-pull-cap.jpg", "alt": "Push-pull sports cap sample", "name": "Push-Pull Sports Cap with Dust Shield", "description": "A convenient push-pull cap that allows one-hand drinking without removing the closure. The soft PE poppet provides a smooth, quiet action, while the rigid PP base ensures a tight seal on the bottle neck. The dust cover snaps over the nozzle to keep it clean during outdoor activities.", "mold": "Manufactured with: 24-Cavity Two-Shot Sports Cap Mold (Model SH-SC24)", "applications": ["Sports water bottles", "Bike bottles", "Juice bottles", "Kids' water bottles"]},
    {"image": "pull-ring-cap.jpg", "alt": "Pull-ring cap sample", "name": "Tamper-Evident Pull-Ring Cap for Dairy", "description": "An easy-open cap that requires no tool — simply pull the ring to break the tamper band and lift the cap off. The ring is molded with a textured grip for comfortable use, and the break path is designed to leave a smooth, safe edge. The HDPE material provides toughness and a secure seal even on wide-mouth dairy bottles.", "mold": "Manufactured with: 16-Cavity Pull-Ring Cap Mold (Model SH-PR16)", "applications": ["Milk bottles", "Yogurt drinks", "Olive oil", "Jam & sauce jars"]},
    {"image": "two-shot-cap.jpg", "alt": "Two-shot overmold cap sample", "name": "Two-Shot Soft-Touch Overmold Cap", "description": "A premium cap that combines a transparent PP body with a soft TPE overmold on the grip area. The two materials are chemically bonded during the injection cycle, creating a seamless surface that is both visually striking and highly functional. The transparent core allows branding elements to show through, while the soft-touch exterior provides a luxurious feel.", "mold": "Manufactured with: 8-Cavity Bi-Injection Overmold Cap Mold (Model SH-BI8)", "applications": ["Premium cosmetics", "Luxury water bottles", "Perfume bottles", "Car care products"]},
    {"image": "wide-mouth-cap.jpg", "alt": "Wide-mouth jar cap sample", "name": "Wide-Mouth Jar Cap (110mm)", "description": "This large-diameter cap is designed for wide-mouth PET jars used for snacks, pickles, and instant food. It features a deep thread engagement that ensures an airtight seal even after repeated opening. The ribbed sidewall provides excellent grip for consumers, and the top can be hot-foil stamped for branding. Molded from clear PET or PP, the cap offers excellent clarity and chemical resistance.", "mold": "Manufactured with: 12-Cavity Wide-Mouth Cap Mold (Model SH-WM12)", "applications": ["Pickle jars", "Snack containers", "Instant food jars", "Candy & nut jars"]},
    {"image": "squeeze-sports-cap.jpg", "alt": "Squeeze-type sports cap sample", "name": "Squeeze-Type Sports Cap with Valve", "description": "Unlike standard push-pull caps, this squeeze-type sports cap dispenses liquid when the bottle is squeezed, thanks to a silicone slit valve. It automatically seals when pressure is released, preventing leaks even when the bottle is upside down. The cap is molded in two components — a rigid PP base and a soft silicone valve — assembled in-mold for a permanent bond. Ideal for cycling, running, and gym bottles.", "mold": "Manufactured with: 16-Cavity Squeeze Sports Cap Mold (Model SH-SQ16)", "applications": ["Cycling bottles", "Running flasks", "Gym water bottles", "Outdoor hydration packs"]},
    {"image": "motor-oil-cap.jpg", "alt": "Motor oil cap sample", "name": "Heavy-Duty Motor Oil Cap with Pouring Spout", "description": "Designed for automotive lubricant bottles, this cap features an integrated extendable pouring spout that allows precise filling without spillage. The cap body is molded from high-density polyethylene (HDPE) for excellent chemical resistance, while the tamper-evident band provides product security. The spout retracts neatly after use, and the dust cap keeps the opening clean. Suitable for 1-liter and 4-liter oil containers.", "mold": "Manufactured with: 24-Cavity Motor Oil Cap Mold with Spout (Model SH-MO24)", "applications": ["Engine oil bottles", "Transmission fluid containers", "Coolant bottles", "Diesel exhaust fluid (DEF) jugs"]},
    {"image": "5-gallon-cap.jpg", "alt": "5-gallon water bottle cap sample", "name": "Tamper-Evident 5-Gallon Water Bottle Cap", "description": "This heavy-gauge cap is specifically engineered for reusable 5-gallon (18.9L) polycarbonate water bottles. It features a dual tamper-evident system — an outer tear-band and an inner plug seal — ensuring water quality until first use. The cap is molded from high-strength PP with UV stabilizers to withstand repeated sanitization cycles. A flat top allows easy stacking and storage in water coolers.", "mold": "Manufactured with: 8-Cavity 5-Gallon Water Cap Mold (Model SH-5G8)", "applications": ["Water cooler bottles", "Dispenser jugs", "Beverage syrup containers", "Bulk water storage"]},
    {"image": "bottle-handle.jpg", "alt": "Oil bottle handle sample", "name": "Integrated Oil Bottle Handle (Carry Handle)", "description": "This ergonomic handle is molded as a separate part that snaps onto the neck of edible oil or chemical bottles. It provides a comfortable carrying grip, reducing the risk of slipping. The handle is injection molded from high-strength PP, with a textured finish for a secure hold. The design includes a tamper-evident break-tab that locks the handle onto the bottle during filling, preventing removal without evidence.", "mold": "Manufactured with: 32-Cavity Bottle Handle Mold (Model SH-BH32)", "applications": ["5L edible oil bottles", "Chemical jugs", "Large vinegar containers", "Laundry detergent bottles"]},
    {"image": "custom-cap.jpg", "alt": "Custom cap sample", "name": "Custom Closure — Your Design, Our Mold", "description": "This sample represents our ability to produce entirely custom caps based on unique client specifications. Whether you need a proprietary thread profile, a child-proof mechanism, a dispensing valve, or a multi-material assembly, our engineering team will design and manufacture the precise mold to bring your concept to life.", "mold": "Manufactured with: Fully Custom Mold (cavitation & features according to your design)", "applications": ["Proprietary closures", "Multi-functional caps", "Any shape or function", "Small & large volumes"]},
]

# The reference catalogue contains long English sample descriptions.  Keep an
# explicit Spanish branch for these public cards instead of applying a word
# substitution to technical prose; this prevents mixed-language sentences and
# keeps the claims bounded to the reviewed sample data.
SAMPLE_ITEMS_ES = {
    "water-cap.jpg": {"alt": "Muestra de tapa de botella de agua de 29/25 mm", "name": "Tapa de botella de agua de 29/25 mm", "description": "Tapa ligera con precinto para botellas de agua mineral y otros envases PET. El anillo de rotura, el sellado interior y la rosca se revisan para el acabado de cuello aprobado.", "mold": "Fabricada con: molde de tapas de agua de alta velocidad de 96 cavidades (modelo SH-W96)", "applications": ["Agua mineral", "Agua saborizada", "Agua con gas", "Botellas PET pequeñas"]},
    "csd-cap.jpg": {"alt": "Muestra de tapa PCO 1881 para bebidas carbonatadas", "name": "Tapa PCO 1881 para bebidas carbonatadas", "description": "Cierre para bebidas presurizadas con banda de precinto profunda y sellado múltiple. El moleteado lateral facilita el agarre y las ranuras de ventilación ayudan a evitar el desprendimiento durante el taponado.", "mold": "Fabricada con: molde de tapas PCO 1881 de alta presión de 72 cavidades (modelo SH-CSD72)", "applications": ["Refrescos", "Zumos con gas", "Agua con gas", "Bebidas energéticas"]},
    "hotfill-cap.jpg": {"alt": "Muestra de tapa hot-fill de 38 mm", "name": "Tapa hot-fill de 38 mm con sellado cónico", "description": "Diseñada para zumos y tés llenados hasta 90 °C. El tapón de sellado, los puntos de rotura y el alojamiento para sello de inducción se ajustan al proceso de llenado en caliente.", "mold": "Fabricada con: molde de tapas hot-fill de 48 cavidades (modelo SH-HF48)", "applications": ["Zumos", "Té frío", "Bebidas deportivas", "Leche saborizada"]},
    "oil-cap.jpg": {"alt": "Muestra de tapa de aceite comestible con anilla", "name": "Tapa de aceite comestible con anilla y vertedor", "description": "Cierre de dos piezas con anilla de precinto y vertedor abatible integrado. La geometría de la bisagra, el sellado y el vertido sin goteo se revisan con el material y el envase del comprador.", "mold": "Fabricada con: molde de tapas de aceite de 32 cavidades con vertedor integrado (modelo SH-OC32)", "applications": ["Aceite de oliva", "Aceite de girasol", "Aceite de soja", "Aceite de colza"]},
    "soysauce-cap.jpg": {"alt": "Muestra de tapa dosificadora para salsa de soja", "name": "Tapa dosificadora para salsa de soja y condimentos", "description": "Tapa abatible compacta con válvula de silicona para abrir con una ligera presión y cerrar sin goteo. El cuerpo transparente, la abertura y la bisagra a presión se ajustan al producto.", "mold": "Fabricada con: molde de tapas dosificadoras para condimentos de 24 cavidades (modelo SH-CD24)", "applications": ["Salsa de soja", "Vinagre", "Kétchup", "Salsa picante"]},
    "pharma-cap.jpg": {"alt": "Muestra de tapa médica resistente a niños", "name": "Tapa farmacéutica resistente a niños con cámara desecante", "description": "Cierre de seguridad que requiere presionar y girar simultáneamente. La cámara desecante, el material médico y los requisitos USP e ISO se confirman con el comprador.", "mold": "Fabricada con: molde de tapas médicas resistentes a niños de 16 cavidades (modelo SH-CR16)", "applications": ["Comprimidos farmacéuticos", "Vitaminas y suplementos", "Tubos efervescentes", "Kits de diagnóstico"]},
    "disc-top-cap.jpg": {"alt": "Muestra de tapa disc-top de alto brillo", "name": "Tapa disc-top de alto brillo para champú", "description": "Cierre de superficie pulida con actuador de presión y retorno silencioso. El acabado de la cavidad y la resistencia al rayado se revisan para el envase de cuidado personal.", "mold": "Fabricada con: molde de tapas disc-top cosméticas de 8 cavidades (modelo SH-CT8)", "applications": ["Champú y acondicionador", "Gel de baño", "Jabón de manos", "Lociones y cremas"]},
    "flip-top-cap.jpg": {"alt": "Muestra de tapa abatible con bisagra integrada", "name": "Tapa abatible con bisagra integrada para productos domésticos", "description": "Tapa abatible con bisagra de larga duración, cierre audible y abertura amplia para líquidos espesos. La superficie superior admite etiquetado o estampado en caliente.", "mold": "Fabricada con: molde de tapas abatibles de 32 cavidades (modelo SH-FT32)", "applications": ["Gel hidroalcohólico", "Lavavajillas", "Champú", "Detergente líquido"]},
    "tamper-evident-cap.jpg": {"alt": "Muestra de tapa con anillo de precinto", "name": "Tapa con anillo de precinto para bebidas", "description": "El anillo visible se separa al abrir el envase y proporciona evidencia inmediata de manipulación. Los puentes y el moleteado se diseñan para líneas de taponado de alta velocidad.", "mold": "Fabricada con: molde de tapas con precinto de 72 cavidades (modelo SH-TE72)", "applications": ["Botellas de zumo", "Botellas de agua", "Botellas de leche", "Tarros de salsa"]},
    "push-pull-cap.jpg": {"alt": "Muestra de tapa deportiva push-pull", "name": "Tapa deportiva push-pull con protección contra polvo", "description": "Cierre para beber con una sola mano sin retirar la tapa. La base rígida, el obturador flexible y la cubierta antipolvo se revisan para un sellado seguro en actividades al aire libre.", "mold": "Fabricada con: molde deportivo bicomponente de 24 cavidades (modelo SH-SC24)", "applications": ["Botellas deportivas", "Botellas de bicicleta", "Botellas de zumo", "Botellas infantiles"]},
    "pull-ring-cap.jpg": {"alt": "Muestra de tapa con anilla de apertura", "name": "Tapa con anilla de apertura para productos lácteos", "description": "Tapa de apertura fácil que rompe la banda al tirar de la anilla. El recorrido de rotura deja un borde seguro y el material HDPE mantiene la resistencia y el sellado.", "mold": "Fabricada con: molde de tapas con anilla de 16 cavidades (modelo SH-PR16)", "applications": ["Botellas de leche", "Bebidas de yogur", "Aceite de oliva", "Tarros de mermelada y salsa"]},
    "two-shot-cap.jpg": {"alt": "Muestra de tapa sobremoldeada de tacto suave", "name": "Tapa sobremoldeada bicomponente de tacto suave", "description": "Cuerpo transparente de PP con sobremoldeado de TPE en la zona de agarre. La unión de materiales y el acabado exterior se ajustan a envases premium y productos de cuidado del automóvil.", "mold": "Fabricada con: molde de sobremoldeo por biinyección de 8 cavidades (modelo SH-BI8)", "applications": ["Cosmética premium", "Botellas de agua de lujo", "Frascos de perfume", "Productos de cuidado del automóvil"]},
    "wide-mouth-cap.jpg": {"alt": "Muestra de tapa para tarro de boca ancha de 110 mm", "name": "Tapa para tarro de boca ancha (110 mm)", "description": "Cierre de gran diámetro para tarros PET de aperitivos, encurtidos y alimentos instantáneos. La rosca profunda, el agarre lateral y el sellado se revisan para aperturas repetidas.", "mold": "Fabricada con: molde de tapas de boca ancha de 12 cavidades (modelo SH-WM12)", "applications": ["Tarros de encurtidos", "Envases de aperitivos", "Tarros de alimentos instantáneos", "Tarros de caramelos y frutos secos"]},
    "squeeze-sports-cap.jpg": {"alt": "Muestra de tapa deportiva de compresión con válvula", "name": "Tapa deportiva de compresión con válvula", "description": "La válvula de silicona dosifica el líquido al comprimir la botella y se cierra al liberar la presión. La base de PP y la válvula se revisan como un conjunto para evitar fugas.", "mold": "Fabricada con: molde de tapas deportivas de compresión de 16 cavidades (modelo SH-SQ16)", "applications": ["Botellas de ciclismo", "Frascos para correr", "Botellas de gimnasio", "Mochilas de hidratación"]},
    "motor-oil-cap.jpg": {"alt": "Muestra de tapa para aceite de motor con vertedor", "name": "Tapa de aceite de motor con vertedor", "description": "Tapa para lubricantes de automoción con vertedor extensible para llenar sin derrames. El HDPE, la banda de precinto y la protección contra polvo se seleccionan para el envase de aceite.", "mold": "Fabricada con: molde de tapas de aceite de motor con vertedor de 24 cavidades (modelo SH-MO24)", "applications": ["Botellas de aceite de motor", "Envases de fluido de transmisión", "Envases de refrigerante", "Garrafas de DEF"]},
    "5-gallon-cap.jpg": {"alt": "Muestra de tapa de garrafón de agua de cinco galones", "name": "Tapa con precinto para garrafón de cinco galones", "description": "Tapa robusta para botellas reutilizables de policarbonato de 18,9 litros. La banda exterior, el sellado interior y la resistencia a los ciclos de sanitización se revisan antes de la entrega.", "mold": "Fabricada con: molde de tapas de agua de cinco galones de 8 cavidades (modelo SH-5G8)", "applications": ["Botellas de dispensador", "Garrafones de agua", "Envases de jarabe", "Almacenamiento de agua a granel"]},
    "bottle-handle.jpg": {"alt": "Muestra de asa para botella de aceite", "name": "Asa integrada para botella de aceite", "description": "Asa ergonómica que encaja en el cuello de botellas de aceite comestible o productos químicos. La geometría, la resistencia y la pestaña de precinto se comprueban con la botella real.", "mold": "Fabricada con: molde de asas para botellas de 32 cavidades (modelo SH-BH32)", "applications": ["Botellas de aceite de 5 L", "Garrafas químicas", "Envases grandes de vinagre", "Botellas de detergente"]},
    "custom-cap.jpg": {"alt": "Muestra de tapa personalizada", "name": "Cierre personalizado: su diseño, nuestro molde", "description": "Referencia de nuestra capacidad para desarrollar cierres a partir de especificaciones del cliente. La rosca, el mecanismo de seguridad, la válvula y la combinación de materiales se definen mediante revisión de ingeniería.", "mold": "Fabricada con: molde totalmente personalizado (cavidades y funciones según su diseño)", "applications": ["Cierres propios", "Tapas multifunción", "Cualquier forma o función", "Volúmenes pequeños y grandes"]},
}

def spanish_sample_items() -> list[dict]:
    rows = []
    for item in SAMPLE_ITEMS:
        row = dict(item)
        translated = SAMPLE_ITEMS_ES.get(str(item.get("image") or ""))
        if translated:
            row.update(translated)
        rows.append(row)
    return rows

AUXILIARY_MACHINES = [
    {"image": "202105282235237950.jpg", "alt": "Automated Assembly Machine for Wine Bottle Cap", "name": "Automated Assembly Machine for Wine Bottle Cap", "description": "LEYA MOULD supplies automated cap cutting and assembly equipment for stable, repeatable post-moulding production.", "model": "machine802"},
    {"image": "202105282229313184.jpg", "alt": "Automated Assembly Machine for Wine Bottle Cap", "name": "Automated Assembly Machine for Wine Bottle Cap", "description": "A cost-effective automated assembly solution for high output. The machine can replace the manual work of several operators while keeping the process consistent.", "model": "machine801"},
    {"image": "202105282218332662.jpg", "alt": "Cap Assembling Machine", "name": "Cap Assembling Machine", "description": "Automatically inserts gaskets into bottle caps, improving work efficiency, seating accuracy, product safety and production consistency.", "model": "machine800"},
    {"image": "202105282203156019.jpg", "alt": "Cap lining machine", "name": "Cap Lining Machine", "description": "A precision-built automatic wad inserting and cap lining machine on a sturdy enclosed stainless-steel frame for reliable servicing and operation.", "model": "machine799"},
    {"image": "202105282144214354.jpg", "alt": "Cap Assembling Machine", "name": "Cap Assembling Machine", "description": "Three-part plastic sport-cap assembly equipment for bottle, gasket, pharmaceutical, food, daily chemical and oil production lines.", "model": "machine798"},
    {"image": "202105282109294423.jpg", "alt": "5 Gallon Cap Labeling Machine", "name": "5 Gallon Cap Labeling Machine", "description": "A non-spill five-gallon water-cap labeling and sealing solution for stable, clean and efficient cap production.", "model": "machine797"},
]

# The reference site separates the News archive from its two topic archives.
# Keep the catalogue static and auditable here; article pages are lightweight
# technical briefs until the corresponding approved content is entered in CMS.
NEWS_ITEMS = [
    {"slug": "case-study-cap-line-expansion-southeast-asia", "title": "Case Study: Supporting a Beverage Manufacturer's Cap Line Expansion in Southeast Asia", "date": "2026/11/20", "image": "/media/page/be686954eb4b9c536d45de2870376df4.webp", "summary": "A practical review of closure tooling, output targets and engineering support for a growing beverage line."},
    {"slug": "cap-mold-demand-growth-global-markets", "title": "Cap Mold Demand Growth in Asia-Pacific, Europe, and North America: Key Drivers and Opportunities", "date": "2026/11/19", "image": "/media/page/63e2d1b48d595c11784ef8b9ad16fb0a.webp", "summary": "The tooling decisions that help packaging makers respond to regional demand and shorter product cycles."},
    {"slug": "global-bottle-cap-mould-market-outlook", "title": "Global Bottle Cap Mould Market Outlook 2026-2032: Regional Demand Analysis", "date": "2026/11/18", "image": "/media/page/48702e17e5e3e48a5faa299c28edc4c9.webp", "summary": "A market-oriented view of high-cavity, lightweight and sustainable closure tooling requirements."},
    {"slug": "reducing-cap-weight-seal-performance", "title": "Case Study: Reducing Cap Weight Without Compromising Seal Performance", "date": "2026/11/13", "image": "/media/page/75b9f3d934eb062e6b0f2e90006860ab.webp", "summary": "How part design, cooling and inspection evidence work together when a closure is lightweighted."},
    {"slug": "micro-conformal-cooling-lightweight-caps", "title": "How Micro-Conformal Cooling Prevents Thin Spots and Gas Permeability", "date": "2026/11/12", "image": "/media/page/cc83af4ddc8f461772bc048a85114609.webp", "summary": "Cooling layout and steel decisions that protect sealing surfaces in thin-wall cap production."},
    {"slug": "ultra-thin-wall-cap-molding", "title": "Ultra-Thin Wall Cap Molding: Cooling Efficiency and Warpage Control", "date": "2026/11/11", "image": "/media/page/5e007052eb9c45715e2c00d364fdf675.webp", "summary": "A checklist for balancing cycle time, dimensional stability and structural integrity."},
    {"slug": "cap-mold-service-life-maintenance", "title": "Case Study: Extending Cap Mold Service Life Through Structured Maintenance", "date": "2026/11/06", "image": "/media/page/24c644d20765717870fa3bad921c728b.webp", "summary": "Maintenance evidence and replacement planning that keep high-cavity tooling production-ready."},
    {"slug": "wear-part-management-high-cavity-caps", "title": "Wear Part Management in High-Cavity Cap Molds", "date": "2026/11/05", "image": "/media/page/7d29be14045b8dec05afec9d094344b5.webp", "summary": "Inspection intervals, interchangeable components and planned replacement for stable uptime."},
    {"slug": "snap-in-bushing-replacement-design", "title": "Snap-In Bushing Replacement Design: Reducing Maintenance Downtime", "date": "2026/11/04", "image": "/media/page/6e0c267ed555cc04b82cb825265f6733.webp", "summary": "A service-friendly component approach for faster changeovers on high-volume lines."},
    {"slug": "running-pcr-content-cap-molds", "title": "Case Study: Running PCR Content Without Seal Lip Quality Degradation", "date": "2026/10/30", "image": "/media/page/3dcda362ede87a732da88a8727f0e751.webp", "summary": "Material variability, runner design and inspection controls for recycled resin programs."},
    {"slug": "larger-runners-recycled-plastics", "title": "How Larger Runners and Gates Improve Recycled Plastic Moldability", "date": "2026/10/29", "image": "/media/page/14b24b801b9d78225732c7a1f56c7420.webp", "summary": "Design considerations that reduce shear and improve repeatability with PCR materials."},
    {"slug": "processing-pcr-hdpe-pp-cap-molds", "title": "Processing PCR HDPE and PP in Cap Molds: Managing Variation", "date": "2026/10/28", "image": "/media/page/74fe329efc19dfcb4d95700cc640ba63.webp", "summary": "A production brief on shrinkage variation, contamination risk and process windows."},
]

MACHINE_NEWS_ITEMS = [
    {"slug": "cooling-water-quality-cap-mold-performance", "title": "The Role of Cooling Water Quality in Cap Mold Performance and Longevity", "titleEs": "El papel de la calidad del agua de refrigeración en el rendimiento y la vida útil del molde de tapas", "date": "2026/07/09", "image": "/media/page/46b0f8965aa376613adb468d666c8e48.webp", "summary": "Water treatment and circuit checks that protect cycle stability and mould life.", "summaryEs": "Tratamiento del agua y comprobaciones de los circuitos para proteger la estabilidad del ciclo y la vida útil del molde."},
    {"slug": "mold-temperature-cap-mechanical-properties", "title": "The Effect of Mold Temperature on Cap Mechanical Properties", "titleEs": "Efecto de la temperatura del molde en las propiedades mecánicas de las tapas", "date": "2026/07/08", "image": "/media/page/efb7a6c796f3658f7e9803cec7df97a4.webp", "summary": "How temperature balance affects shrinkage, stiffness and sealing performance.", "summaryEs": "Cómo el equilibrio térmico afecta la contracción, la rigidez…21412 tokens truncated…,
        ("Quality Assurance", "Trial runs, dimensional checks and sample approval create a documented handover.", '<path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-2 15l-5-5 1.41-1.41L10 14.17l7.59-7.59L19 8l-9 9z"></path>'),
        ("Fast Delivery", "A staged tooling plan keeps machining, fitting, trial and delivery milestones visible.", '<path d="M11.99 2C6.47 2 2 6.48 2 12s4.47 10 9.99 10C17.52 22 22 17.52 22 12S17.52 2 11.99 2zM12 20c-4.42 0-8-3.58-8-8s3.58-8 8-8 8 3.58 8 8-3.58 8-8 8zm.5-13H11v6l5.25 3.15.75-1.23-4.5-2.67V7z"></path>'),
        ("Integrated Solutions", "Mould design, production evidence and auxiliary-process requirements remain in one project conversation.", '<path d="M3.9 12c0-1.71 1.39-3.1 3.1-3.1h4V7H7c-2.76 0-5 2.24-5 5s2.24 5 5 5h4v-1.9H7c-1.71 0-3.1-1.39-3.1-3.1zM8 13h8v-2H8v2zm9-6h-4v1.9h4c1.71 0 3.1 1.39 3.1 3.1s-1.39 3.1-3.1 3.1h-4V17h4c2.76 0 5-2.24 5-5s-2.24-5-5-5z"></path>'),
        ("Lifetime Support", "Approved drawings, inspection records and technical notes make future support easier.", '<path d="M16 1H4c-1.1 0-2 .9-2 2v14h2V3h12V1zm3 4H8c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h11c1.1 0 2-.9 2-2V7c0-1.1-.9-2-2-2zm0 16H8V7h11v14z"></path>')
    ]
    equipment = ["5-Axis CNC Machining Centers", "High-Speed EDM Machines", "Wire-Cut EDM Machines", "Precision Grinding Machines", "CNC Lathes & Milling Machines", "Injection Molding Trial Machines", "3D Coordinate Measuring Machines (CMM)", "Hardness Testers & Spectrometers"]
    # Do not publish named certifications or regulatory claims until a reviewed
    # D1 evidence record is attached to this site. These labels describe the
    # evidence workflow without claiming an unverified certificate.
    certifications = ["Project quality records", "Material traceability", "Trial and inspection evidence", "Buyer-specific documentation"]
    if es:
        timeline = [
            ("01", "Base de diseño", "Un documento técnico claro conecta el plano, el material, el acabado del cuello y el proceso de producción previsto."),
            ("02", "Asignación del proyecto", "La familia del molde, el plan de cavidades, la interfaz de máquina y la producción objetivo se confirman antes de cortar el acero."),
            ("03", "Revisión tecnológica", "La refrigeración, los canales calientes, la línea de partición y la expulsión se revisan frente a la geometría de la pieza."),
            ("04", "Fabricación de precisión", "El mecanizado, EDM, pulido, ajuste e inspección siguen el documento técnico de utillaje aprobado."),
            ("05", "Prueba y validación", "Las muestras de prueba, las comprobaciones dimensionales y los cambios acordados guían la entrega final."),
            ("06", "Soporte de proyectos internacionales", "Los archivos aprobados, las notas de entrega y el soporte técnico permanecen disponibles después del envío."),
        ]
        advantages = [
            ("Ingeniería de precisión", "La revisión CAD/CAM, el mecanizado CNC y la inspección mantienen bajo control las dimensiones críticas del cierre.", advantages[0][2]),
            ("Soluciones personalizadas", "Adaptamos la estructura del molde al diseño del cierre, la resina, la máquina y los requisitos de producción.", advantages[1][2]),
            ("Garantía de calidad", "Las pruebas, las comprobaciones dimensionales y la aprobación de muestras crean una entrega documentada.", advantages[2][2]),
            ("Entrega rápida", "Un plan de utillaje escalonado mantiene visibles los hitos de mecanizado, ajuste, prueba y entrega.", advantages[3][2]),
            ("Soluciones integradas", "El diseño del molde, la evidencia de producción y los requisitos de procesos auxiliares permanecen en una sola conversación del proyecto.", advantages[4][2]),
            ("Soporte durante toda la vida útil", "Los planos aprobados, los registros de inspección y las notas técnicas facilitan el soporte futuro.", advantages[5][2]),
        ]
        equipment = ["Centros de mecanizado CNC de 5 ejes", "Máquinas EDM de alta velocidad", "Máquinas EDM de corte por hilo", "Máquinas rectificadoras de precisión", "Tornos y fresadoras CNC", "Máquinas de prueba de moldeo por inyección", "Máquinas de medición por coordenadas 3D (CMM)", "Durómetros y espectrómetros"]
        certifications = ["Registros de calidad del proyecto", "Trazabilidad del material", "Evidencia de pruebas e inspección", "Documentación específica del comprador"]
    reference_images = "https://www.cap-molds.com/images/"
    facility_images = [
        (legacy_media_url("/images/CNC-machining-workshop.jpg"), "CNC machining workshop"),
        (ABOUT_MEDIA["assembly"], "EDM machine area"),
        (legacy_media_url("/images/Quality-inspection-room.jpg"), "Quality inspection room"),
        (ABOUT_MEDIA["assembly"], "Mould assembly area"),
        (legacy_media_url("/images/Injection-trial-machine.jpg"), "Injection trial machine"),
        (legacy_media_url("/images/Warehouse-and-shipping-area.jpg"), "Warehouse and shipping area"),
        (ABOUT_MEDIA["assembly"], "5-axis machining center"),
        (legacy_media_url("/images/Engineering-design-office.jpg"), "Engineering design office"),
        (legacy_media_url("/images/Showroom01.jpg"), "Showroom 01"),
        (legacy_media_url("/images/Showroom02.jpg"), "Showroom 02"),
        (legacy_media_url("/images/Showroom03.jpg"), "Showroom 03"),
        (legacy_media_url("/images/Showroom04.jpg"), "Showroom 04"),
        (legacy_media_url("/images/Showroom05.jpg"), "Showroom 05"),
        (legacy_media_url("/images/Showroom06.jpg"), "Showroom 06"),
        (legacy_media_url("/images/Showroom07.jpg"), "Showroom 07"),
        (legacy_media_url("/images/Showroom08.jpg"), "Showroom 08"),
    ]
    intro_body = intro(locale, title, subtitle, "/about/")
    about_stats = structured_page_copy(locale, "/about/").get("stats")
    if not isinstance(about_stats, list) or not about_stats:
        about_stats = [{"label": value, "title": label} for value, label in [("15+", "Years of Experience"), ("60+", "Countries Served"), ("500+", "Moulds Delivered"), ("80+", "Skilled Team Members")]]
    if es:
        # D1 may contain the English baseline for a statistic row.  Keep the
        # number but always pass the visible label through the reviewed UI
        # glossary before rendering the Spanish page.
        about_stats = spanish_ui_copy(about_stats)
    team_alt = "Equipo de ingeniería de LEYA MOULD revisando un proyecto de moldes" if es else "LEYA MOULD engineering team reviewing a mould project"
    overview = '<section class="mould-about-block"><div class="mould-about-overview"><div class="mould-about-overview-image"><img src="' + ABOUT_MEDIA["team"] + '" alt="' + esc(team_alt) + '" loading="eager" decoding="async"></div><div><h2>' + esc(who) + '</h2>' + ''.join('<p>' + esc(p) + '</p>' for p in who_paras) + '</div></div><div class="mould-about-stats">' + ''.join('<div class="mould-about-stat"><span class="number">' + esc(str(item.get("label") or "")) + '</span><span class="label">' + esc(str(item.get("title") or "")) + '</span></div>' for item in about_stats[:4] if isinstance(item, dict)) + '</div></section>'
    journey_html = '<section class="mould-about-block"><h2>' + esc(journey) + '</h2><div class="mould-about-timeline">' + ''.join('<div class="mould-about-timeline-item"><span class="year">' + esc(year) + '</span><div><h3>' + esc(head) + '</h3><p>' + esc(desc) + '</p></div></div>' for year, head, desc in timeline) + '</div></section>'
    advantages_html = '<section class="mould-about-block"><h2>' + esc(why) + '</h2><div class="mould-about-advantages">' + ''.join('<article><div class="icon"><svg viewBox="0 0 24 24" aria-hidden="true">' + icon + '</svg></div><h3>' + esc(head) + '</h3><p>' + esc(desc) + '</p></article>' for head, desc, icon in advantages) + '</div></section>'
    equipment_intro = "Nuestros recursos de fabricación utilizan mecanizado, inspección y equipos de prueba modernos para que cada decisión de utillaje pueda comprobarse frente al documento técnico de producción." if es else "Our manufacturing references use modern machining, inspection and trial equipment so every tooling decision can be checked against the production brief."
    equipment_html = '<section class="mould-about-block"><h2>' + esc(facility) + '</h2><p>' + equipment_intro + '</p><ul class="mould-about-equipment">' + ''.join('<li><span>✓</span>' + esc(item) + '</li>' for item in equipment) + '</ul></section>'
    cert_intro = "La evidencia de calidad se conserva con el proyecto y se revisa antes del envío. La documentación final sigue los requisitos confirmados por el comprador." if es else "Quality evidence is kept with the project and reviewed before shipment. The final documentation follows the confirmed buyer requirements."
    facility_intro = "Las referencias de producción de LEYA MOULD muestran el trabajo de ingeniería, inspección y revisión de muestras que respalda cada proyecto de utillaje." if es else "LEYA MOULD production references show the engineering, inspection and sample-review work behind each tooling project."
    if es:
        cert_intro = spanish_ui_text(cert_intro)
        facility_intro = spanish_ui_text(facility_intro)
    cert_html = '<section class="mould-about-block"><h2>' + esc(certs) + '</h2><p>' + esc(cert_intro) + '</p><div class="mould-about-certifications">' + ''.join('<span>' + esc(item) + '</span>' for item in certifications) + '</div></section>'
    facilities_html = '<section class="mould-about-block"><h2>' + esc(production) + '</h2><p>' + esc(facility_intro) + '</p><div class="mould-about-facilities">' + ''.join('<figure><img src="' + esc(file_name) + '" alt="' + esc(spanish_ui_text(alt) if es else alt) + '" loading="lazy" decoding="async"></figure>' for file_name, alt in facility_images) + '</div></section>'
    contact_html = shared_cta(locale, "about", title_override=together, text_override=together_text)
    return '<div class="mould-about-page">' + intro_body + overview + journey_html + advantages_html + equipment_html + cert_html + facilities_html + contact_html + '</div>'

def capabilities_page(locale: str) -> str:
    title = "Cap Auxiliary Machines" if locale == "en" else ("Máquinas auxiliares para tapas" if locale == "es" else text(locale, "capabilities"))
    subtitle = "Complete su línea de producción de tapas con nuestras máquinas auxiliares especializadas. Diseñadas para trabajar con nuestros moldes de tapas de plástico, realizan operaciones posteriores críticas como revestimiento, plegado, corte, impresión y colocación de juntas." if locale == "es" else "Complete your cap production line with our specialized auxiliary machines. Designed to work seamlessly with our plastic cap molds, these machines handle critical post-molding operations such as lining, folding, slitting, printing, and wadding."
    intro_image = "/media/page/e60d307101686212f51ca482b73b56cf.webp"
    intro_copy = (
        ("<p>Aunque los moldes de inyección producen la forma básica de la tapa, muchos cierres modernos necesitan procesos adicionales para funcionar correctamente. Las bandas de precinto deben plegarse o cortarse con precisión para romperse limpiamente al abrirse. Los revestimientos de sellado por inducción deben insertarse con exactitud para crear envases estancos. Los logotipos y códigos de fecha se imprimen a menudo en la superficie para trazabilidad y marketing. Estas operaciones requieren máquinas auxiliares dedicadas que ayuden a mantener una calidad estricta.</p>"
        "<p>En LEYA MOULD no solo fabricamos los moldes que dan forma a sus tapas; también ofrecemos una gama completa de máquinas auxiliares para completar la producción. Al proporcionar el molde y el equipo posterior, ayudamos a crear una célula integrada con calidad constante, cambios más rápidos y soporte posventa simplificado. A continuación se muestran seis máquinas habituales.</p>") if locale == "es" else
        "<p>While injection molds produce the basic cap shape, many modern closures require additional processing to achieve full functionality. "
        "Tamper-evident bands must be precisely folded or slit to break cleanly upon opening. Induction seal liners need to be inserted accurately "
        "to create leak-proof containers. Brand logos and date codes are often printed on the cap surface for traceability and marketing. "
        "These operations demand dedicated auxiliary machines that ensure every cap meets strict quality standards.</p>"
        "<p>At LEYA MOULD, we not only manufacture the molds that shape your caps but also offer a comprehensive range of auxiliary machines "
        "to complete your production. By providing both mold and post-molding equipment, we help you build a fully integrated manufacturing cell "
        "with consistent quality, faster changeovers, and simplified after-sales support. Below are six popular cap auxiliary machines.</p>"
    )
    machine_rows = spanish_ui_copy(AUXILIARY_MACHINES) if locale == "es" else AUXILIARY_MACHINES
    machine_cards = ''.join(
        '<article class="machine-card"><img class="machine-card-image" src="' + legacy_media_url('/upload/product/month_2105/' + str(item["image"])) + '" alt="' + esc(spanish_ui_text(item["alt"]) if locale == "es" else item["alt"]) + '" loading="lazy" decoding="async">'
        '<div class="machine-card-body"><h2 class="machine-card-name">' + esc(item["name"]) + '</h2><p class="machine-card-desc">' + esc(item["description"]) + '</p>'
        '<a href="' + localized_href(locale, "/contact/?model=" + item["model"] + "#inquiry") + '" class="machine-link">Learn More <span aria-hidden="true">→</span></a></div></article>'
        for item in machine_rows
    )
    contact = shared_cta(locale, "auxiliary")
    body = intro(locale, title, subtitle, "/capabilities/")
    machine_heading = "Por qué son esenciales las máquinas auxiliares para tapas" if locale == "es" else "Why Cap Auxiliary Machines Are Essential"
    body += '<section class="aux-page"><section class="intro-section"><div class="intro-image"><img src="' + intro_image + '" alt="' + ("Tapas de plástico producidas por LEYA MOULD" if locale == "es" else "Various plastic bottle caps produced by LEYA MOULD") + '" loading="lazy" decoding="async"></div><div class="intro-content"><h2>' + machine_heading + '</h2>' + intro_copy + '</div></section><div class="machine-grid">' + machine_cards.replace('>Learn More <span', '>Ver más <span' if locale == "es" else '>Learn More <span') + '</div>' + contact + '</section>'
    return body

def service_page(locale: str, service: dict) -> str:
    # Keep the three capability pages fully authored in Spanish.  These are
    # high-intent landing pages, so a word glossary alone is not sufficient:
    # it can leave English sentence order in the public copy.  The English
    # source remains the canonical reference; this map is the reviewed locale
    # owner copy used by the static build and the D1 snapshot gate.
    service_es = {
        "mould-design": (
            "Diseño e ingeniería de moldes",
            "Revisamos planos, líneas de partición, refrigeración, expulsión e interfaz de la máquina de producción antes de aprobar el utillaje."
        ),
        "precision-manufacturing": (
            "Fabricación de precisión",
            "El mecanizado, EDM, ajuste e inspección siguen el documento técnico de utillaje aprobado y los puntos de control acordados."
        ),
        "trial-sampling": (
            "Pruebas, muestras y optimización",
            "Las pruebas de molde, las muestras, las comprobaciones dimensionales y las revisiones acordadas guían la entrega final."
        ),
    }
    if locale == "es" and service.get("slug") in service_es:
        service_title, service_text = service_es[service["slug"]]
    else:
        service_title = service["title"]
        service_text = service["text"]
    body = intro(locale, service_title, service_text, "/capabilities/" + service["slug"] + "/")
    body += '<section class="section"><div class="shell"><div class="split"><div><h2 class="section__title">' + esc(service_title) + '</h2><p class="copy-muted">' + esc(service_text) + '</p><p class="copy-muted">' + esc(text(locale, "technical_text")) + '</p></div><div class="split__placeholder"><strong>' + esc("ARCHIVOS DEL PROYECTO POR REVISAR" if locale == "es" else "PROJECT FILES TO BE REVIEWED") + '</strong><p>' + esc("Plano · muestra · PDF · notas de revisión" if locale == "es" else "Drawing · sample · PDF · revision notes") + '</p></div></div><p style="margin-top:28px"><a class="button" href="' + localized_href(locale, "/contact/#inquiry") + '">' + esc(text(locale, "quote")) + ' →</a></p></div></section>'
    return body

def contact_page(locale: str) -> str:
    labels = {"FORM_ARIA": text(locale, "form_aria"), "FORM_NAME": "Full Name" if locale == "en" else "Nombre completo", "FORM_PHONE": "Phone / WhatsApp" if locale == "en" else "Teléfono / WhatsApp", "FORM_COMPANY": text(locale, "form_company"), "FORM_EMAIL": text(locale, "form_email"), "FORM_CATEGORY": "Cap Mould Type" if locale == "en" else "Tipo de molde de tapa", "FORM_CATEGORY_PLACEHOLDER": "— Select cap mould type —" if locale == "en" else "— Seleccione el tipo de molde —", "FORM_REQUIREMENTS": "Your Message" if locale == "en" else "Su mensaje", "FORM_PRIVACY_NOTE": "Your information is secure." if locale == "en" else "Su información está protegida.", "FORM_PRIVACY": text(locale, "form_privacy"), "FORM_SUBMIT": "Send Inquiry Now" if locale == "en" else "Enviar consulta", "FORM_COMPANY_PLACEHOLDER": "Your company" if locale == "en" else "Su empresa", "FORM_REQUIREMENTS_PLACEHOLDER": "Share cap design, material, cavity count and production volume." if locale == "en" else "Comparta el diseño de la tapa, el material, el número de cavidades y el volumen de producción.", "FORM_MINERAL_WATER": "Mineral Water Cap Mould" if locale == "en" else "Molde de tapas de agua mineral", "FORM_BEVERAGE": "Beverage Bottle Cap Mould" if locale == "en" else "Molde de tapas para botellas de bebidas", "FORM_EDIBLE_OIL": "Edible Oil Bottle Cap Mould" if locale == "en" else "Molde de tapas para aceite comestible", "FORM_MEDICAL": "Medical Bottle Cap Mould" if locale == "en" else "Molde de tapas médicas", "FORM_COSMETIC": "Cosmetic Cap Mould" if locale == "en" else "Molde de tapas cosméticas", "FORM_FLIP_TOP": "Flip Top Cap Mould" if locale == "en" else "Molde de tapas abatibles", "FORM_TAMPER": "Tamper-Evident Cap Mould" if locale == "en" else "Molde de tapas con precinto", "FORM_CUSTOM": "Custom Closure Mould" if locale == "en" else "Molde de cierres personalizados", "FORM_OTHER": "Other / Not Sure" if locale == "en" else "Otro / No estoy seguro"}
    form = render_template("contact-form", **{key: esc(value) for key, value in labels.items()})
    body = intro(locale, text(locale, "contact_title"), text(locale, "contact_intro"), "/contact/")
    stats_rows = structured_page_copy(locale, "/contact/").get("stats")
    if not isinstance(stats_rows, list) or not stats_rows:
        labels_fallback = ["Years Experience", "Countries Served", "Moulds Delivered", "Quote Response"] if locale == "en" else ["Años de experiencia", "Países atendidos", "Moldes entregados", "Respuesta de cotización"]
        stats_rows = [{"label": value, "title": label} for value, label in zip(["15+", "60+", "500+", "24h"], labels_fallback)]
    if locale == "es":
        stats_rows = spanish_ui_copy(stats_rows)
    stats = '<div class="trust-row" aria-label="LEYA MOULD at a glance">' + ''.join('<div class="trust-badge"><span class="badge-number">' + esc(str(item.get("label") or "")) + '</span><span class="badge-label">' + esc(str(item.get("title") or "")) + '</span></div>' for item in stats_rows[:4] if isinstance(item, dict)) + '</div>'
    info_labels = ("Dirección de fábrica", "Métodos de contacto", "TELÉFONO / WHATSAPP", "CORREO", "SITIO WEB") if locale == "es" else ("Factory Address", "Contact Methods", "PHONE / WHATSAPP", "EMAIL", "WEBSITE")
    info = '<div class="contact-info-card"><div class="contact-info-block"><span class="contact-info-icon">⌖</span><h3>' + info_labels[0] + '</h3><strong>LEYA MOULD Co.,Ltd</strong><p>' + esc(ADDRESS) + '</p></div><div class="contact-info-block"><h3>' + info_labels[1] + '</h3><dl class="contact-methods"><div><dt>' + info_labels[2] + '</dt><dd><a href="tel:+8613606727715">+86 136 0672 7715</a></dd></div><div><dt>' + info_labels[3] + '</dt><dd><a href="mailto:' + EMAIL + '">' + EMAIL + '</a></dd></div><div><dt>' + info_labels[4] + '</dt><dd><a href="https://leyamould.com/">leyamould.com</a></dd></div></dl></div>' + stats + '</div>'
    quick_answers = [("⏱️ How fast can I get a quote?", "We respond within 24 hours. Use WhatsApp/WeChat for urgent requests."), ("📐 What info do I need to provide?", "Share cap design, material, cavity count, and production volume."), ("🌍 Do you ship internationally?", "Yes, we serve 60+ countries worldwide."), ("📱 How do I add you on WhatsApp/WeChat?", "Scan the QR codes on this page or click to enlarge them.")]
    if locale == "es":
        quick_answers = [("⏱️ ¿Cuánto tardan en enviar una cotización?", "Respondemos en 24 horas. Use WhatsApp/WeChat para solicitudes urgentes."), ("📐 ¿Qué información debo proporcionar?", "Comparta el diseño de la tapa, material, número de cavidades y volumen de producción."), ("🌍 ¿Realizan envíos internacionales?", "Sí, atendemos a más de 60 países."), ("📱 ¿Cómo puedo añadirles en WhatsApp/WeChat?", "Escanee los códigos QR de esta página o haga clic para ampliarlos.")]
    structured_answers = structured_page_copy(locale, "/contact/").get("quickAnswers")
    if isinstance(structured_answers, list) and structured_answers:
        reviewed = []
        for entry in structured_answers[:8]:
            if not isinstance(entry, dict):
                continue
            question = str(entry.get("question") or "").strip()
            answer = str(entry.get("answer") or "").strip()
            if question and answer:
                reviewed.append((question, answer))
        if reviewed:
            quick_answers = [(spanish_ui_text(q), spanish_ui_text(a)) for q, a in reviewed] if locale == "es" else reviewed
    quick_title = "Quick Answers" if locale == "en" else "Respuestas rápidas"
    quick = '<section class="faq-teaser" aria-labelledby="quick-answers-title"><h2 id="quick-answers-title">' + quick_title + '</h2><div class="faq-list">' + ''.join('<div class="faq-item"><p class="faq-q">' + esc(question) + '</p><p class="faq-a">' + esc(answer) + '</p></div>' for question, answer in quick_answers) + '</div></section>'
    form_title = "Envíenos su consulta" if locale == "es" else "Send Us Your Inquiry"
    form_intro = "Complete el formulario y le responderemos lo antes posible." if locale == "es" else "Fill out the form and we will reply as soon as possible."
    body += '<section class="section contact-section"><div class="shell"><div class="contact-layout">' + info + '<div class="contact-form-panel"><h2>' + form_title + '</h2><p>' + form_intro + '</p>' + form + '</div></div>' + quick + '</div></section>'
    return body

def faq_page(locale: str) -> str:
    cap = "https://www.cap-molds.com"
    if locale == "es":
        page_eyebrow = "CENTRO DE AYUDA"
        page_title = "Preguntas <span class=\"reference-title-accent\">frecuentes</span>"
        page_subtitle = "Encuentre respuestas rápidas sobre nuestros moldes de tapas, máquinas auxiliares, proceso de pedido y soporte técnico. Si no encuentra lo que busca, contacte con nosotros directamente."
        groups = [
            ("Productos y capacidades", [
                ("¿Qué tipos de moldes para tapas de plástico fabrica LEYA MOULD?", "Fabricamos moldes para tapas de agua y bebidas, tapas hot-fill, aceite comestible, salsas y condimentos, tapas médicas, cosméticas, flip-top, precintos, deportivas, bicomponente, boca ancha, aceite de motor, garrafas y diseños de cierre personalizados."),
                ("¿También suministran máquinas auxiliares para tapas?", "Sí. Podemos coordinar máquinas de lining, plegado, corte, impresión, wadding y soluciones combinadas para completar una célula de producción integrada."),
                ("¿Pueden diseñar un molde personalizado para mi cierre?", "Sí. Envíe un plano 2D/3D o una muestra y revisaremos la geometría, el material, las cavidades, la máquina y las necesidades de prueba antes de confirmar el diseño.")
            ]),
            ("Pedidos y entrega", [
                ("¿Qué información necesito para recibir una cotización?", "Necesitamos el tipo de tapa, planos 2D/3D, material, número de cavidades, especificaciones de la máquina, volumen previsto y requisitos especiales como precinto o hot runner."),
                ("¿Cuál es el plazo habitual para un molde nuevo?", "Depende de la complejidad y de las cavidades. Los moldes de muestra sencillos suelen requerir 15–25 días y los moldes de producción multicavidad normalmente 35–55 días. El calendario se confirma con la cotización."),
                ("¿Realizan pruebas y validación de muestras antes del envío?", "Sí. Realizamos pruebas, comprobaciones dimensionales y revisión de muestras antes del envío, y mantenemos conectados el informe de prueba y las revisiones aprobadas."),
                ("¿Qué condiciones de pago aceptan?", "Las condiciones se confirman en la cotización según el proyecto, el alcance y la relación comercial. Nuestro equipo puede revisar una estructura adecuada para cada pedido.")
            ]),
            ("Técnica y soporte", [
                ("¿Qué materiales utilizan para los moldes?", "Seleccionamos aceros de molde de calidad, como S136, NAK80, H13 y equivalentes, según la resina, el ciclo, la cavidad y la vida útil esperada."),
                ("¿Qué garantía ofrecen para los moldes?", "La garantía y el alcance de soporte se definen en la oferta del proyecto. También mantenemos disponibles los registros técnicos para facilitar el mantenimiento posterior."),
                ("¿Realizan envíos internacionales?", "Sí. Coordinamos embalaje y transporte internacional según el destino y el calendario del comprador, con documentación del proyecto para la entrega."),
                ("¿Cómo comienzo un proyecto con LEYA MOULD?", "Envíe el plano, muestra, material, cavidades, máquina y mercado de destino por correo electrónico o WhatsApp. Responderemos con las siguientes preguntas técnicas.")
            ])
        ]
        contact_title, contact_text = "¿Todavía tiene preguntas?", "Nuestro equipo está listo para ayudarle. Escríbanos y responderemos en un plazo de 24 horas."
        labels = ("Teléfono", "Correo electrónico", "WhatsApp", "WeChat")
        values = ("+86 136 0672 7715", EMAIL, "Chat con LEYA MOULD", "Consulte por WeChat")
    else:
        page_eyebrow = "HELP CENTER"
        page_title = "Frequently Asked <span class=\"reference-title-accent\">Questions</span>"
        page_subtitle = "Find quick answers to common questions about our plastic cap molds, auxiliary machines, ordering process, and more. Can't find what you're looking for? Contact us directly."
        groups = [
            ("Products & Capabilities", [
                ("What types of plastic cap molds does LEYA MOULD manufacture?", "We specialize in water and beverage cap molds, hot fill caps, edible oil caps, soy sauce and condiment closures, medical and cosmetic caps, flip-top, tamper-evident, sports, two-color, wide-mouth, motor oil, 5-gallon, pull-ring and fully custom closure molds."),
                ("Do you provide auxiliary machines along with cap molds?", "Yes. We can coordinate cap lining, folding, slitting, pad printing, wadding and combined folding and slitting machines to complete an integrated production cell."),
                ("Can you design a custom cap mold for my unique closure design?", "Absolutely. Provide your 2D/3D drawings or a sample cap and our engineering team will review the geometry, material, cavity plan, machine interface and trial requirements before confirming the design.")
            ]),
            ("Ordering & Delivery", [
                ("What information do I need to provide to get a mold quotation?", "To prepare an accurate quotation, we typically need the cap type, 2D/3D design drawings, material, cavity number, injection machine specifications, target production volume and any special requirements such as tamper-evident features or hot runner preferences."),
                ("What is the typical lead time for a new cap mold?", "Lead times depend on mold complexity and cavity count. A standard sample mold often requires 15–25 days, while multi-cavity production molds typically require 35–55 days. A detailed timeline is confirmed with your quotation."),
                ("Do you offer mold trials and sample testing before shipment?", "Yes. Every project includes trial planning, dimensional checks and sample review before shipment. Approved trial results and revision notes remain connected to the tooling handover."),
                ("What payment terms do you accept?", "Payment terms are confirmed in the project quotation according to scope, schedule and commercial requirements. Our team can discuss a practical structure for each order.")
            ]),
            ("Technical & Support", [
                ("What materials are used for your cap molds?", "We select quality mold steels such as S136, NAK80, H13 and equivalent grades according to the resin, cycle target, cavity plan and expected service life."),
                ("What is the warranty on your cap molds?", "Warranty scope and support terms are defined in the project quotation. We also keep technical records available to make maintenance and future support practical."),
                ("Do you ship molds internationally?", "Yes. We coordinate export packing and international shipping according to the destination and schedule, with the approved project documentation prepared for handover."),
                ("How do I start a project with LEYA MOULD?", "Contact us by email or WhatsApp with the drawing, sample, material, cavity plan, machine information and destination market. We will reply with the next technical questions.")
            ])
        ]
        contact_title, contact_text = "Still Have Questions?", "Our team is ready to help. Reach out and we'll respond within 24 hours."
        labels = ("Phone", "Email", "WhatsApp", "WeChat")
        values = ("+86 136 0672 7715", EMAIL, "Chat with LEYA MOULD", "Ask about WeChat")

    structured = structured_page_copy(locale, "/faq/")
    structured_groups = structured.get("groups")
    if isinstance(structured_groups, list) and structured_groups:
        reviewed_groups = []
        for group in structured_groups[:8]:
            if not isinstance(group, dict):
                continue
            group_title = str(group.get("title") or "").strip()
            if locale == "es":
                group_title = spanish_ui_text(group_title)
            pairs = []
            for entry in (group.get("items") if isinstance(group.get("items"), list) else [])[:12]:
                if not isinstance(entry, dict):
                    continue
                question = str(entry.get("question") or "").strip()
                answer = str(entry.get("answer") or "").strip()
                if locale == "es":
                    question, answer = spanish_ui_text(question), spanish_ui_text(answer)
                if question and answer:
                    pairs.append((question, answer))
            if group_title and pairs:
                reviewed_groups.append((group_title, pairs))
        if reviewed_groups:
            groups = reviewed_groups
    if structured.get("eyebrow"):
        page_eyebrow = spanish_ui_text(str(structured["eyebrow"])) if locale == "es" else str(structured["eyebrow"])
    if structured.get("title"):
        page_title = esc(str(structured["title"]))
    if structured.get("subtitle"):
        page_subtitle = spanish_ui_text(str(structured["subtitle"])) if locale == "es" else str(structured["subtitle"])

    prefix = '<section class="reference-banner reference-banner--compact"><img src="' + legacy_media_url('/upload/Banner/pheader-faq.jpg') + '" alt="LEYA MOULD FAQ" loading="eager" decoding="async"></section>'
    prefix += '<nav class="reference-breadcrumb faq-breadcrumb" aria-label="Breadcrumb"><div class="shell"><a href="' + local_link(locale, "/") + '">' + esc(text(locale, "home")) + '</a><span>›</span><span>' + esc("FAQs" if locale == "en" else "Preguntas frecuentes") + '</span></div></nav>'
    header_html = '<header class="page-header"><span class="badge">' + esc(page_eyebrow) + '</span><h1>' + page_title + '</h1><p class="subtitle">' + esc(page_subtitle) + '</p></header>'
    item_index = 0
    groups_html = []
    for group_title, pairs in groups:
        rows = []
        for question, answer in pairs:
            item_index += 1
            # Native details keep every answer visible to crawlers and
            # keyboard users without depending on a client-side click script.
            rows.append('<details class="faq-item"><summary class="faq-question">' + esc(question) + '<span class="icon" aria-hidden="true">+</span></summary><div class="faq-answer"><p>' + esc(answer) + '</p></div></details>')
        groups_html.append('<section class="faq-group"><h2 class="faq-group-title">' + esc(group_title) + '</h2><div class="faq-list">' + ''.join(rows) + '</div></section>')
    phone_svg = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6.62 10.79a15.05 15.05 0 0 0 6.59 6.59l2.2-2.2a1 1 0 0 1 1.02-.24 11.36 11.36 0 0 0 3.57.57 1 1 0 0 0 1 1V20a1 1 0 0 1-1 1A17 17 0 0 1 3 4a1 1 0 0 1 1-1h3.5a1 1 0 0 1 1 1 11.36 11.36 0 0 0 .57 3.57 1 1 0 0 0-.24 1.02z"></path></svg>'
    mail_svg = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 4H4a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V6a2 2 0 0 0-2-2zm0 4-8 5-8-5V6l8 5 8-5v2z"></path></svg>'
    chat_svg = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20.5 11.2a8.4 8.4 0 0 1-12.4 7.4L4 20l1.4-4A8.4 8.4 0 1 1 20.5 11.2Z"></path></svg>'
    contact_cards = ''.join('<a class="contact-card" href="' + href + '"><span class="icon-circle' + (' whatsapp' if index == 2 else (' wechat' if index == 3 else '')) + '">' + icon + '</span><div class="info"><span class="label">' + esc(label) + '</span><span class="value">' + esc(value) + '</span></div></a>' for index, (label, value, href, icon) in enumerate(((labels[0], values[0], "tel:+8613606727715", phone_svg), (labels[1], values[1], "mailto:" + EMAIL, mail_svg), (labels[2], values[2], WA_URL, chat_svg), (labels[3], values[3], localized_href(locale, "/contact/"), chat_svg))))
    contact_html = shared_cta(locale, "faq", title_override=contact_title, text_override=contact_text)
    faq_schema = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "@id": ORIGIN + localized_href(locale, "/faq/") + "#faq",
        "url": ORIGIN + localized_href(locale, "/faq/"),
        "inLanguage": locale,
        "mainEntity": [
            {"@type": "Question", "name": question,
             "acceptedAnswer": {"@type": "Answer", "text": answer}}
            for _group_title, pairs in groups for question, answer in pairs
        ],
    }
    schema_html = '<script type="application/ld+json">' + json.dumps(faq_schema, ensure_ascii=False).replace("</", "<\\/") + '</script>'
    return '<div class="faq-route">' + prefix + '<div class="faq-page" data-faq-page>' + header_html + ''.join(groups_html) + contact_html + '</div>' + schema_html + '</div>'

def samples_page(locale: str) -> str:
    cap = "https://www.cap-molds.com"
    title = "Plastic Cap Samples" if locale == "en" else ("Muestras de tapas de plástico" if locale == "es" else text(locale, "samples"))
    subtitle = ("Explore una amplia variedad de tapas de plástico fabricadas con nuestros moldes de inyección de alta precisión. Cada tapa muestra lo que pueden producir nuestros moldes, desde cierres estándar de agua hasta diseños complejos con precinto." if locale == "es" else "Explore a wide variety of plastic bottle caps that we manufacture using our high-precision injection molds. Each cap is a sample of what our molds can produce — from standard water closures to complex tamper-evident designs.")
    cards = []
    sample_rows = spanish_sample_items() if locale == "es" else SAMPLE_ITEMS
    for item in sample_rows:
        applications = ''.join('<li>' + esc(app) + '</li>' for app in item["applications"])
        cards.append(
            '<article class="sample-card">'
            '<img class="sample-image" src="' + legacy_media_url('/images/samples/' + str(item["image"])) + '" alt="' + esc(item["alt"]) + '" loading="lazy" decoding="async">'
            '<div class="sample-body"><h2 class="sample-name">' + esc(item["name"]) + '</h2>'
            '<p class="sample-desc">' + esc(item["description"]) + '</p>'
            '<div class="sample-mold">🛠️ ' + esc(item["mold"]) + '</div>'
            '<div class="sample-applications"><h4>' + ("Aplicaciones" if locale == "es" else "Applications") + '</h4><ul>' + applications + '</ul></div></div></article>'
        )
    contact = shared_cta(locale, "samples")
    return intro(locale, title, subtitle, "/samples/") + '<section class="samples-page"><div class="sample-list">' + ''.join(cards) + '</div>' + contact + '</section>'

VIDEO_SEED = json.loads((ROOT / "data/leya-youtube-seed.json").read_text(encoding="utf-8"))
def video_card(item: dict, locale: str) -> str:
    raw_title = item.get("titleEs" if locale == "es" else "titleEn") or item.get("titleEn", "LEYA MOULD video")
    raw_description = item.get("descriptionEs" if locale == "es" else "description") or item.get("description", "")
    if locale == "es":
        raw_title = spanish_ui_text(raw_title)
        raw_description = spanish_ui_text(raw_description)
    title = esc(raw_title)
    description = esc(raw_description)
    video_id = esc(item.get("videoId", ""))
    published = esc(item.get("publishedAt", ""))
    date_text = "" if not item.get("publishedAt") else item["publishedAt"][:10]
    if locale == "es" and date_text:
        try:
            year, month, day = date_text.split("-")
            date_text = f"{day}/{month}/{year}"
        except ValueError:
            pass
    play_label = "Reproducir vídeo" if locale == "es" else "Play video"
    return ('<article class="video-card" data-video-id="' + video_id + '">'
        '<div class="video-thumb" data-video-id="' + video_id + '" role="button" tabindex="0" aria-label="' + esc(play_label + ': ' + raw_title) + '">'
        '<img src="https://i.ytimg.com/vi/' + video_id + '/mqdefault.jpg" alt="' + title + '" loading="lazy" decoding="async">'
        '<span class="play-icon" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z"></path></svg></span></div>'
        '<div class="video-body"><time class="video-date" datetime="' + published + '"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10 10-4.5 10-10S17.5 2 12 2zm0 18c-4.41 0-8-3.59-8-8s3.59-8 8-8 8 3.59 8 8-3.59 8-8 8zm.5-13H11v6l5.25 3.15.75-1.23-.75-1.23-4.5-2.67V7z"></path></svg>' + esc(date_text) + '</time>'
        '<h2 class="video-title"><button type="button" class="video-title-link" data-video-id="' + video_id + '">' + title + '</button></h2>'
        '<p class="video-desc">' + description + '</p></div></article>')

def video_page(locale: str) -> str:
    title = "Video Gallery" if locale == "en" else "Galería de vídeos"
    subtitle = ("Watch our latest mould demonstrations, factory tours, and technical insights. See LEYA MOULD in action."
                if locale == "en" else "Vea nuestras demostraciones de moldes, recorridos de fábrica y conocimientos técnicos. Descubra LEYA MOULD en acción.")
    videos = STATE.get("youtubeVideos") if isinstance(STATE.get("youtubeVideos"), list) else []
    videos = [item for item in videos if isinstance(item, dict) and re.fullmatch(r"[A-Za-z0-9_-]{11}", str(item.get("videoId") or ""))]
    if not videos:
        videos = VIDEO_SEED
    if locale == "es":
        videos = [dict(item, titleEs=spanish_ui_text(item.get("titleEs") or item.get("titleEn") or item.get("title") or "LEYA MOULD video"), descriptionEs=spanish_ui_text(item.get("descriptionEs") or item.get("description") or "")) for item in videos]
    cards = ''.join(video_card(item, locale) for item in videos)
    empty = "No videos found yet." if locale == "en" else "Todavía no hay vídeos."
    labels = {"close": "Close video" if locale == "en" else "Cerrar vídeo", "play": "Play video" if locale == "en" else "Reproducir vídeo"}
    payload = json.dumps(videos, ensure_ascii=False).replace("</", "<\\/")
    body = ('<section class="video-gallery-page" data-video-gallery data-public-api="/api/youtube-videos">'
        '<div class="video-grid" id="videoGrid">' + cards + '</div>'
        '<p class="video-empty" id="videoEmpty" hidden>' + empty + '</p>'
        '<div class="video-modal" id="videoModal" aria-hidden="true"><div class="video-modal-inner" role="dialog" aria-modal="true" aria-label="' + esc(title) + '">'
        '<button type="button" class="close-modal" id="closeVideoModal" aria-label="' + esc(labels["close"]) + '">×</button><iframe id="videoIframe" title="' + esc(labels["play"]) + '" allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe></div></div>'
        '<script type="application/json" id="videoSeed">' + payload + '</script>'
        '<script>(()=>{const root=document.querySelector("[data-video-gallery]");if(!root)return;const grid=document.getElementById("videoGrid"),empty=document.getElementById("videoEmpty"),modal=document.getElementById("videoModal"),frame=document.getElementById("videoIframe"),close=document.getElementById("closeVideoModal");const lang=document.documentElement.lang||"en";const esc=v=>String(v??"").replace(/[&<>"\']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",\"":"&quot;","\'":"&#39;"}[c]));const date=v=>{try{return new Intl.DateTimeFormat(lang,{year:"numeric",month:"long",day:"numeric"}).format(new Date(v))}catch{return v||""}};const card=v=>{const id=esc(v.videoId||"");if(!/^[A-Za-z0-9_-]{11}$/.test(id))return "";const title=v.title||((lang==="es"?v.titleEs:v.titleEn)||"LEYA MOULD video");return `<article class="video-card" data-video-id="${id}"><div class="video-thumb" data-video-id="${id}" role="button" tabindex="0" aria-label="Play video"><img src="https://i.ytimg.com/vi/${id}/mqdefault.jpg" alt="${esc(title)}" loading="lazy" decoding="async"><span class="play-icon" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z"></path></svg></span></div><div class="video-body"><time class="video-date" datetime="${esc(v.publishedAt||"")}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10 10-4.5 10-10S17.5 2 12 2zm0 18c-4.41 0-8-3.59-8-8s3.59-8 8-8 8 3.59 8 8-3.59 8-8 8zm.5-13H11v6l5.25 3.15.75-1.23-.75-1.23-4.5-2.67V7z"></path></svg>${date(v.publishedAt)}</time><h2 class="video-title"><button type="button" class="video-title-link" data-video-id="${id}">${esc(title)}</button></h2><p class="video-desc">${esc(v.description||"")}</p></div></article>`};const render=items=>{grid.innerHTML=(items||[]).map(card).join("");empty.hidden=Boolean(items&&items.length);};const play=id=>{if(!/^[A-Za-z0-9_-]{11}$/.test(id))return;frame.src="https://www.youtube.com/embed/"+id+"?autoplay=1&rel=0";modal.classList.add("active");modal.setAttribute("aria-hidden","false");};const stop=()=>{modal.classList.remove("active");modal.setAttribute("aria-hidden","true");frame.src="";};grid.addEventListener("click",e=>{const t=e.target.closest("[data-video-id]");if(t)play(t.dataset.videoId)});grid.addEventListener("keydown",e=>{if((e.key==="Enter"||e.key===" ")&&e.target.closest("[data-video-id]")){e.preventDefault();play(e.target.closest("[data-video-id]").dataset.videoId)}});close.addEventListener("click",stop);modal.addEventListener("click",e=>{if(e.target===modal)stop()});document.addEventListener("keydown",e=>{if(e.key==="Escape")stop()});fetch(root.dataset.publicApi+"?locale="+encodeURIComponent(lang),{cache:"no-store"}).then(r=>r.ok?r.json():Promise.reject()).then(d=>render(d.items||[])).catch(()=>{});})();</script></section>')
    return intro(locale, title, subtitle, "/video/") + body

def catalog_video_section(locale: str) -> str:
    """Show the five current trial videos on the catalogue page.

    The cards are seeded from the same build snapshot as /video/ and then
    refreshed from the public YouTube-video endpoint, so an admin edit appears
    here without maintaining a second catalogue-specific video list.
    """
    videos = STATE.get("youtubeVideos") if isinstance(STATE.get("youtubeVideos"), list) else []
    videos = [item for item in videos if isinstance(item, dict) and re.fullmatch(r"[A-Za-z0-9_-]{11}", str(item.get("videoId") or ""))]
    if not videos:
        videos = VIDEO_SEED
    if locale == "es":
        videos = [dict(item, titleEs=spanish_ui_text(item.get("titleEs") or item.get("titleEn") or item.get("title") or "LEYA MOULD video"), descriptionEs=spanish_ui_text(item.get("descriptionEs") or item.get("description") or "")) for item in videos]
    videos = videos[:5]
    cards = ''.join(video_card(item, locale) for item in videos)
    payload = json.dumps(videos, ensure_ascii=False).replace("</", "<\\/")
    video_copy = structured_section(locale, "/Plastic-cap-mold.html", "videos", "Cap Mould Trial Videos", "Watch the latest mould trial videos managed from the YouTube video module.", "MOULD TRIALS")
    title = video_copy["title"] or ("Cap Mould Trial Videos" if locale == "en" else "Vídeos de pruebas de moldes")
    description = video_copy["body"] or ("Watch the latest mould trial videos managed from the YouTube video module."
                   if locale == "en" else "Vea los últimos vídeos de pruebas gestionados desde el módulo de vídeos de YouTube.")
    close_label = "Close video" if locale == "en" else "Cerrar vídeo"
    play_label = "Play video" if locale == "en" else "Reproducir vídeo"
    empty_label = "No videos found yet." if locale == "en" else "Todavía no hay vídeos."
    script = '''<script>(()=>{const root=document.querySelector("[data-catalog-videos]");if(!root)return;const grid=document.getElementById("catalogVideoGrid"),empty=document.getElementById("catalogVideoEmpty"),modal=document.getElementById("catalogVideoModal"),frame=document.getElementById("catalogVideoIframe"),close=document.getElementById("catalogVideoClose"),lang=document.documentElement.lang||"en";const esc=v=>String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;","\\\"":"&quot;","'":"&#39;"}[c]));const date=v=>{try{return new Intl.DateTimeFormat(lang,{year:"numeric",month:"long",day:"numeric"}).format(new Date(v))}catch{return v||""}};const card=v=>{const id=String(v.videoId||"");if(!/^[A-Za-z0-9_-]{11}$/.test(id))return "";const title=(lang==="es"?v.titleEs:v.titleEn)||v.title||"LEYA MOULD video";return `<article class="video-card" data-video-id="${esc(id)}"><div class="video-thumb" data-video-id="${esc(id)}" role="button" tabindex="0" aria-label="${esc(lang==="es"?"Reproducir vídeo":"Play video")}"><img src="https://i.ytimg.com/vi/${esc(id)}/mqdefault.jpg" alt="${esc(title)}" loading="lazy" decoding="async"><span class="play-icon" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z"></path></svg></span></div><div class="video-body"><time class="video-date" datetime="${esc(v.publishedAt||"")}">${date(v.publishedAt)}</time><h3 class="video-title"><button type="button" class="video-title-link" data-video-id="${esc(id)}">${esc(title)}</button></h3><p class="video-desc">${esc(v.description||"")}</p></div></article>`};const render=items=>{const visible=(items||[]).slice(0,5);grid.innerHTML=visible.map(card).join("");empty.hidden=visible.length>0};const play=id=>{if(!/^[A-Za-z0-9_-]{11}$/.test(id))return;frame.src="https://www.youtube.com/embed/"+id+"?autoplay=1&rel=0";modal.classList.add("active");modal.setAttribute("aria-hidden","false")};const stop=()=>{modal.classList.remove("active");modal.setAttribute("aria-hidden","true");frame.src=""};grid.addEventListener("click",e=>{const target=e.target.closest("[data-video-id]");if(target)play(target.dataset.videoId)});grid.addEventListener("keydown",e=>{if((e.key==="Enter"||e.key===" ")&&e.target.closest("[data-video-id]")){e.preventDefault();play(e.target.closest("[data-video-id]").dataset.videoId)}});close.addEventListener("click",stop);modal.addEventListener("click",e=>{if(e.target===modal)stop()});document.addEventListener("keydown",e=>{if(e.key==="Escape")stop()});fetch(root.dataset.publicApi+"?locale="+encodeURIComponent(lang),{cache:"no-store"}).then(r=>r.ok?r.json():Promise.reject()).then(d=>render(d.items||[])).catch(()=>{});})();</script>'''
    return ('<section class="section catalog-video-section" data-catalog-videos data-public-api="/api/youtube-videos"><div class="shell">'
        + section_heading(locale, video_copy.get("eyebrow") or "MOULD TRIALS", title, description)
        + '<div class="video-gallery-page catalog-video-gallery"><div class="video-grid" id="catalogVideoGrid">' + cards + '</div><p class="video-empty" id="catalogVideoEmpty" hidden>' + esc(empty_label) + '</p></div>'
        + '<div class="video-modal" id="catalogVideoModal" aria-hidden="true"><div class="video-modal-inner" role="dialog" aria-modal="true" aria-label="' + esc(title) + '"><button type="button" class="close-modal" id="catalogVideoClose" aria-label="' + esc(close_label) + '">×</button><iframe id="catalogVideoIframe" title="' + esc(play_label) + '" allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe></div></div>'
        + '<script type="application/json" id="catalogVideoSeed">' + payload + '</script>' + script + '</div></section>')

def localized_item_text(item: dict, locale: str, field: str) -> str:
    """Read an article's translated field without replacing CMS-owned values."""
    if locale == "es":
        value = item.get(field + "Es") or ("" if STRICT_D1 else item.get(field, ""))
        # D1 summaries/titles can contain the same legacy mixed-language
        # fragments as the rich editorial branch.  Apply the reviewed Spanish
        # glossary at the final render boundary so listing cards and the
        # Article schema cannot expose an English fallback.
        return spanish_ui_text(value)
    return item.get(field, "")

def effective_news_items(category: str = "news") -> list[dict]:
    """Project reviewed mould editorial (or a matching D1 row) into cards.

    The registry is the auditable source fallback for this site. A D1 row only
    replaces it when it carries the same reviewed rich article payload; an
    unrelated water-cup Blog snapshot must never erase mould news.
    """
    # The checked-in editorial registry is a local fixture only.  In a strict
    # production build the published D1 rows are the complete list; no deleted
    # or unpublished article may be resurrected from the repository.
    reviewed = [] if STRICT_D1 else editorial_news_items(category)
    rows = STATE.get("blogPosts") if isinstance(STATE.get("blogPosts"), list) else []
    mapped = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        # The build-snapshot endpoint normally flattens the published
        # `content_json` object. During a Pages/Functions rollout, however,
        # one build can briefly receive the older row-shaped response (or a
        # batch wrapper with a nested `post`). Normalize both shapes here so
        # the public News hub never silently falls back to the old 12-card
        # repository fixture while the detail routes are already live.
        d1_editorial = row.get("editorial") if isinstance(row.get("editorial"), dict) else None
        source = dict(row)
        for nested_key in ("post", "content"):
            nested = row.get(nested_key)
            if isinstance(nested, dict):
                source = {**source, **nested}
        raw_content = row.get("content_json")
        if isinstance(raw_content, dict):
            nested = raw_content
        elif isinstance(raw_content, str) and raw_content.strip():
            try:
                nested = json.loads(raw_content)
            except (TypeError, ValueError):
                nested = None
        else:
            nested = None
        if isinstance(nested, dict):
            source = {**source, **nested}
            # Some early batch exports wrapped the article one level deeper.
            if isinstance(nested.get("post"), dict):
                source = {**source, **nested["post"]}
        slug = str(source.get("slug") or row.get("slug") or "")
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            continue
        editorial_candidate = source.get("editorial") if isinstance(source.get("editorial"), dict) else {}
        def article_text(value, default=""):
            if isinstance(value, dict):
                return str(value.get("en") or value.get("es") or default).strip()
            return str(value or default).strip()
        title = article_text(source.get("title"), article_text(editorial_candidate.get("title")))
        summary = article_text(source.get("summary") or source.get("description"), article_text(editorial_candidate.get("description") or editorial_candidate.get("intro")))
        if not title or not summary:
            continue
        date = str(source.get("date") or source.get("publishedAt") or source.get("published_at") or source.get("updated_at") or "")[:10].replace("-", "/")
        image_src = str(source.get("image") or source.get("cover") or "/assets/mould-news-placeholder.svg")
        d1_editorial = source.get("editorial") if isinstance(source.get("editorial"), dict) else None
        editorial = d1_editorial or EDITORIAL_BY_SLUG.get(slug)
        d1_category = str((editorial or {}).get("category") or source.get("category") or "news").strip().lower()
        machine_categories = {"machine", "machines", "cap-machine", "bottle-cap-machine", "capabilities"}
        if category == "news":
            # Treat unknown/legacy labels as News unless they explicitly
            # identify the machine section. This keeps a newly published D1
            # article visible on /news/ during schema migrations.
            if d1_category in machine_categories:
                continue
        elif d1_category not in machine_categories:
            continue
        if not editorial:
            # New D1 articles do not need a Python registry entry.  The shared
            # detail template can still render a safe structured brief until
            # the editor adds richer sections.
            editorial = {"slug": slug, "category": category, "intro": {"en": summary, "es": str(source.get("summaryEs") or summary)}, "sections": {"en": [], "es": []}, "checklist": {"en": [], "es": []}, "faqs": {"en": [], "es": []}, "products": [], "related": [], "evidenceSources": []}
        mapped.append({
            "slug": slug, "title": title, "titleEs": str(row.get("titleEs") or row.get("title_es") or ""),
            "date": date, "image": image_src, "summary": summary,
            "summaryEs": str(row.get("summaryEs") or row.get("summary_es") or ""),
            "alt": str(row.get("alt") or title), "altEs": str(row.get("altEs") or row.get("alt_es") or title),
            "editorial": editorial,
        })
    if reviewed:
        # Keep the full 24-article registry in the archive. A partial D1
        # snapshot may contain owner-edited rows for only some slugs; those
        # rows override their own fields, while the remaining reviewed items
        # must not silently disappear from the list or routes.
        overrides = {row["slug"]: row for row in mapped}
        merged = []
        for base in reviewed:
            value = dict(base)
            if base["slug"] in overrides:
                value.update({key: overrides[base["slug"]][key] for key in ("title", "titleEs", "date", "image", "summary", "summaryEs", "alt", "altEs") if overrides[base["slug"]].get(key)})
                value["editorial"] = overrides[base["slug"]].get("editorial") or base.get("editorial")
            merged.append(value)
        known = {row["slug"] for row in merged}
        merged.extend(row for row in mapped if row["slug"] not in known)
        merged.sort(key=lambda row: (str(row.get("date") or ""), str(row.get("slug") or "")), reverse=True)
        return merged
    if mapped:
        return mapped
    # A strict D1 build must fail its completeness gate rather than resurrect
    # deleted/unpublished repository articles from a static fixture.
    return [] if STRICT_D1 else (NEWS_ITEMS if category == "news" else MACHINE_NEWS_ITEMS)

def news_card(locale: str, item: dict, detail_prefix: str, category_label: str) -> str:
    detail_route = detail_prefix + item["slug"] + ".html"
    read_more = "Read More" if locale == "en" else "Leer más"
    title = localized_item_text(item, locale, "title")
    summary = localized_item_text(item, locale, "summary")
    alt = item.get("altEs" if locale == "es" else "alt") or title
    visual = article_visual_status(item)
    if visual["approved"]:
        media = '<img src="' + esc(item["image"]) + '" alt="' + esc(alt) + '" loading="lazy" decoding="async">'
    else:
        pending = "Verified natural project photo pending" if locale == "en" else "Fotografía natural verificada pendiente"
        media = '<span class="news-card__media-pending" role="img" aria-label="' + esc(pending) + '">' + esc(pending) + '</span>'
    return ('<article class="news-card">'
        '<a class="news-card__media" href="' + localized_href(locale, detail_route) + '">' + media + '</a>'
        '<div class="news-card__content"><span class="eyebrow">' + esc(category_label) + '</span><time datetime="' + esc(item["date"]) + '">' + esc(item["date"]) + '</time>'
        '<h2><a href="' + localized_href(locale, detail_route) + '">' + esc(title) + '</a></h2><p>' + esc(summary) + '</p>'
        '<a class="news-card__link" href="' + localized_href(locale, detail_route) + '">' + esc(read_more) + ' →</a></div></article>')

def news_listing_page(locale: str, route: str, title: str, subtitle: str, items: list[dict], detail_prefix: str, category_label: str) -> str:
    cards = ''.join(news_card(locale, item, detail_prefix, category_label) for item in items)
    return intro(locale, title, subtitle, route) + '<section class="section news-listing-page"><div class="shell"><div class="blog-listing__grid">' + cards + '</div></div></section>'

def _editorial_route(slug: str) -> str:
    row = EDITORIAL_BY_SLUG.get(slug) or {}
    if not row:
        for candidate in STATE.get("blogPosts", []) if isinstance(STATE.get("blogPosts"), list) else []:
            if str(candidate.get("slug") or "") != str(slug):
                continue
            row = candidate.get("editorial") if isinstance(candidate.get("editorial"), dict) else candidate
            break
    return "/news/" if row.get("category") == "news" else "/Bottle-Cap-Machine/"

def rich_news_body(locale: str, item: dict, category_label: str) -> str:
    """Render the seven-part GEO article without changing the shared shell."""
    editorial = item.get("editorial") if isinstance(item.get("editorial"), dict) else {}
    lang = "es" if locale == "es" else "en"
    if lang == "es":
        # Existing D1/editorial rows remain authoritative, but their Spanish
        # branches may contain the old mixed English baseline. Clean only the
        # Spanish-facing branches at render time so English/owner content is
        # preserved only for local preview; production requires translated D1 content.
        editorial = spanish_editorial_copy(editorial)
    title = localized_item_text(item, locale, "title")
    summary = localized_item_text(item, locale, "summary")
    cover_alt = item.get("altEs" if lang == "es" else "alt") or title
    sections = (editorial.get("sections") or {}).get(lang, [])
    checklist = (editorial.get("checklist") or {}).get(lang, [])
    faqs = (editorial.get("faqs") or {}).get(lang, [])
    matrix = editorial.get("matrix") or {}
    products = editorial.get("products") or []
    related_slugs = editorial.get("related") or []
    if not sections:
        boundary = "The final outcome is subject to the approved drawing, mould trial and project confirmation records." if lang == "en" else "El resultado final queda sujeto al plano aprobado, la prueba del molde y los registros de confirmación del proyecto."
        return '<p class="blog-editorial__byline"><strong>' + esc("Author" if lang == "en" else "Autora") + ':</strong> ' + esc("Amy Hu · LEYA MOULD engineering review" if lang == "en" else "Amy Hu · revisión de ingeniería de LEYA MOULD") + '</p><p>' + esc(summary) + '</p><p class="blog-editorial__boundary">' + esc(boundary) + '</p>'
    section_html = []
    for number, section in enumerate(sections, 1):
        section_html.append('<section class="blog-section"><h2><span class="blog-section__number">0' + str(number) + '</span>' + esc(section.get("heading") or "") + '</h2><p>' + esc(section.get("paragraph") or "") + '</p></section>')
    checklist_title = "Buyer checklist" if lang == "en" else "Lista de comprobación del comprador"
    checklist_html = '<section class="blog-checklist"><h2>' + checklist_title + '</h2><ol>' + ''.join('<li>' + esc(value) + '</li>' for value in checklist) + '</ol></section>'
    matrix_title = "Decision matrix" if lang == "en" else "Matriz de decisión"
    raw_headers = matrix.get("headers") or {}
    headers = raw_headers.get(lang, []) if isinstance(raw_headers, dict) else (raw_headers if isinstance(raw_headers, list) else [])
    raw_rows = matrix.get("rows") or []
    # Accept both the native mould shape (rows: {en: [...], es: [...]}) and
    # the shared water-cup editorial shape (rows: [{en: [...], es: [...]}]).
    # D1 remains authoritative; this normalisation only keeps the renderer
    # compatible with either reviewed payload representation.
    if isinstance(raw_rows, dict):
        en_rows = raw_rows.get("en") if isinstance(raw_rows.get("en"), list) else []
        es_rows = raw_rows.get("es") if isinstance(raw_rows.get("es"), list) else []
        rows = [{"en": en_rows[i] if i < len(en_rows) else [], "es": es_rows[i] if i < len(es_rows) else []}
                for i in range(max(len(en_rows), len(es_rows)))]
    else:
        rows = raw_rows if isinstance(raw_rows, list) else []
    matrix_html = '<section class="blog-buyer-matrix"><h2>' + matrix_title + '</h2><div class="blog-buyer-matrix__scroll"><table><thead><tr>' + ''.join('<th>' + esc(value) + '</th>' for value in headers) + '</tr></thead><tbody>'
    for row in rows:
        cells = (row or {}).get(lang, []) if isinstance(row, dict) else (row if isinstance(row, list) else [])
        matrix_html += '<tr>' + ''.join('<td>' + esc(value) + '</td>' for value in cells) + '</tr>'
    matrix_html += '</tbody></table></div></section>'
    faq_title = "Frequently asked questions" if lang == "en" else "Preguntas frecuentes"
    faq_html = '<section class="blog-faq"><h2>' + faq_title + '</h2>' + ''.join('<details><summary>' + esc(faq.get("question") or "") + '</summary><p>' + esc(faq.get("answer") or "") + '</p></details>' for faq in faqs) + '</section>'
    product_title = "Relevant mould categories" if lang == "en" else "Categorías de moldes relacionadas"
    product_links = []
    for product in products[:3]:
        label = (product.get("label") or {}).get(lang) or ("" if lang == "es" else (product.get("label") or {}).get("en") or "")
        reason = (product.get("reason") or {}).get(lang) or ("" if lang == "es" else (product.get("reason") or {}).get("en") or "")
        if label and reason:
            product_links.append('<a class="blog-editorial__product-link" href="' + localized_href(locale, product.get("route") or "/products/") + '"><strong>' + esc(label) + '</strong><span>' + esc(reason) + '</span></a>')
    product_html = '<section class="blog-products"><h2>' + product_title + '</h2><div class="blog-product-links">' + ''.join(product_links) + '</div></section>'
    related_title = "Related reading" if lang == "en" else "Lecturas relacionadas"
    related_cards = []
    for slug in related_slugs[:3]:
        related = EDITORIAL_BY_SLUG.get(str(slug))
        if not related:
            continue
        if lang == "es":
            related = spanish_editorial_copy(related)
        rtitle = (related.get("title") or {}).get(lang) or ("" if lang == "es" else (related.get("title") or {}).get("en"))
        rsummary = (related.get("description") or {}).get(lang) or ("" if lang == "es" else (related.get("description") or {}).get("en"))
        if not rtitle or not rsummary:
            continue
        related_visual = article_visual_status({"slug": str(slug)})
        if related_visual["approved"]:
            related_media = '<img src="' + esc(str(related.get("cover") or "/assets/mould-news-placeholder.svg")) + '" alt="' + esc(rtitle) + '" loading="lazy" decoding="async">'
        else:
            related_pending = "Verified photo pending" if lang == "en" else "Fotografía verificada pendiente"
            related_media = '<span class="blog-related__media-pending" role="img" aria-label="' + esc(related_pending) + '">' + esc(related_pending) + '</span>'
        related_cards.append('<a class="blog-related__item" href="' + localized_href(locale, _editorial_route(str(slug)) + str(slug) + ".html") + '">' + related_media + '<span><strong>' + esc(rtitle) + '</strong><small>' + esc(rsummary) + '</small></span></a>')
    related_html = '<section class="blog-related"><h2>' + related_title + '</h2><div class="blog-related__grid">' + ''.join(related_cards) + '</div></section>'
    sources_title = "Sources and disclosure" if lang == "en" else "Fuentes y transparencia"
    sources = editorial.get("evidenceSources") or []
    disclosure = (editorial.get("imageDisclosure") or {}).get(lang) or ""
    external_sources = article_source_links(item)
    source_items = ''.join('<li>' + esc(value) + '</li>' for value in sources)
    source_items += ''.join('<li><a href="' + esc(value["url"]) + '" rel="nofollow noopener" target="_blank">' + esc(value["label"]) + '</a></li>' for value in external_sources)
    sources_html = '<section id="primary-sources" class="blog-sources"><h2>' + sources_title + '</h2><ul>' + source_items + '</ul><p>' + esc(disclosure) + '</p><p class="blog-sources__note">' + esc("External links are reference material for buyer verification; they do not certify LEYA MOULD or replace the approved project record." if lang == "en" else "Los enlaces externos son material de referencia para la verificación del comprador; no certifican a LEYA MOULD ni sustituyen el registro aprobado del proyecto.") + '</p></section>'
    byline_title = "Author" if lang == "en" else "Autora"
    byline_value = "Amy Hu · LEYA MOULD engineering review" if lang == "en" else "Amy Hu · revisión de ingeniería de LEYA MOULD"
    byline_html = '<p class="blog-editorial__byline"><strong>' + esc(byline_title) + ':</strong> ' + esc(byline_value) + '</p>'
    boundary = "The final outcome is subject to the approved drawing, mould trial and project confirmation records." if lang == "en" else "El resultado final queda sujeto al plano aprobado, la prueba del molde y los registros de confirmación del proyecto."
    boundary_html = '<p class="blog-editorial__boundary">' + esc(boundary) + '</p>'
    cta = (editorial.get("cta") or {}).get(lang) or ("Send your project brief" if lang == "en" else "Envíe su brief de proyecto")
    article_schema = {"@type": "Article", "headline": title, "description": summary, "datePublished": item.get("date", "").replace("/", "-"), "dateModified": editorial.get("lastReviewed"), "inLanguage": lang, "mainEntityOfPage": ORIGIN + localized_href(locale, ("/news/" if editorial.get("category") == "news" else "/Bottle-Cap-Machine/") + str(item.get("slug")) + ".html"), "author": {"@type": "Person", "name": "Amy Hu", "worksFor": {"@type": "Organization", "name": "LEYA MOULD Co.,Ltd", "url": ORIGIN + "/about/"}}, "citation": [value["url"] for value in external_sources]}
    if article_visual_status(item)["approved"]:
        article_schema["image"] = [ORIGIN + str(item.get("image") or "")]
    schema = {"@context": "https://schema.org", "@graph": [article_schema, {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": faq.get("question"), "acceptedAnswer": {"@type": "Answer", "text": faq.get("answer")}} for faq in faqs]}]}
    schema_html = '<script type="application/ld+json">' + json.dumps(schema, ensure_ascii=False).replace("</", "<\\/") + '</script>'
    return ('<article class="blog-editorial__body" data-editorial-source="mould-registry">' + byline_html + '<p class="blog-editorial__intro">' + esc(editorial.get("intro", {}).get(lang) or summary) + '</p>' + ''.join(section_html) + checklist_html + matrix_html + faq_html + product_html + related_html + sources_html + boundary_html + '<p class="blog-editorial__cta"><a class="button" href="' + localized_href(locale, "/contact/#inquiry") + '">' + esc(cta) + ' →</a></p>' + schema_html + '</article>')

def news_detail_page(locale: str, route: str, item: dict, category_route: str, category_label: str) -> str:
    back = "Back to News" if locale == "en" else "Volver a noticias"
    title = localized_item_text(item, locale, "title")
    summary = localized_item_text(item, locale, "summary")
    editorial_body = rich_news_body(locale, item, category_label)
    visual = article_visual_status(item)
    if visual["approved"]:
        detail_media = '<img class="news-detail-image" src="' + esc(item["image"]) + '" alt="' + esc(item.get("altEs" if locale == "es" else "alt") or title) + '" loading="eager" decoding="async">'
    else:
        pending = "Verified natural project photo pending" if locale == "en" else "Fotografía natural verificada pendiente"
        detail_media = '<div class="news-detail-image news-detail-image--pending" role="img" aria-label="' + esc(pending) + '">' + esc(pending) + '</div>'
    body = ('<section class="section news-detail-page"><div class="shell"><article class="article">'
        + detail_media
        + '<div class="news-detail-meta"><span class="eyebrow">' + esc(category_label) + '</span><time datetime="' + esc(item["date"]) + '">' + esc(item["date"]) + '</time></div>'
        + '<h1>' + esc(title) + '</h1><p class="news-detail-summary">' + esc(summary) + '</p>' + editorial_body
        + '<p><a class="text-link" href="' + localized_href(locale, category_route) + '">← ' + esc(back) + '</a></p>'
        + '</article></div></section>')
    # The article body owns the single semantic H1; the shared banner remains
    # visual/breadcrumb-only so article pages do not publish duplicate H1s.
    return intro(locale, title, summary, route, include_heading=False) + body

def simple_page(locale: str, route: str, title: str, description: str, body: str) -> str:
    return intro(locale, title, description, route) + '<section class="section"><div class="shell"><div class="article">' + body + '</div></div></section>'

def write(path: str, content: str) -> None:
    target = OUTPUT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")

def add_alias_page(locale: str, alias_route: str, canonical_route: str, title: str, description: str, body: str, routes: dict[str, str]) -> None:
    """Emit a reference-site URL alias while keeping the clean route canonical."""
    localized_alias = route_for(locale, alias_route)
    if localized_alias.endswith(".html"):
        file_path = localized_alias.strip("/")
    else:
        file_path = localized_alias.strip("/") + "/index.html"
    write(file_path, shell(locale, title + " | " + BRAND_DISPLAY, description, canonical_route, body))
    routes[localized_alias] = title

def generate() -> dict:
    routes: dict[str, str] = {}
    route_lastmod: dict[str, str] = {}
    redirects: list[str] = []
    legacy_aliases = tuple((str(row.get("from")), str(row.get("to"))) for row in LEGACY_ALIASES if row.get("from") and row.get("to"))
    for locale in LOCALES:
        code = locale["code"]
        for source_route, target_route in legacy_aliases:
            redirects.append(route_for(code, source_route) + " " + route_for(code, target_route) + " 301")
    news_items = effective_news_items("news")
    machine_news_items = effective_news_items("machine")
    def normalized_lastmod(value: object) -> str:
        match = re.search(r"(20\d{2})[-/](\d{2})[-/](\d{2})", str(value or ""))
        return "-".join(match.groups()) if match else "2026-11-30"

    def lastmod_for(route: str, page_override: dict) -> str:
        detail = re.fullmatch(r"/(?:news|Bottle-Cap-Machine)/([a-z0-9-]+)\.html", route)
        if detail:
            editorial = EDITORIAL_BY_SLUG.get(detail.group(1))
            if editorial:
                return normalized_lastmod(editorial.get("lastReviewed") or editorial.get("date"))
        item = _product_item_for_route(route)
        if item:
            return normalized_lastmod(item.get("updatedAt") or item.get("lastReviewed") or item.get("date"))
        return normalized_lastmod(page_override.get("updatedAt") or page_override.get("updated_at") or STATE.get("publishRevision", {}).get("updatedAt") if isinstance(STATE.get("publishRevision"), dict) else "2026-11-30")

    def add(locale: str, route: str, title: str, description: str, body: str) -> None:
        localized = route_for(locale, route)
        if localized == "/":
            file_path = "index.html"
        elif localized.endswith(".html"):
            file_path = localized.strip("/")
        else:
            file_path = localized.strip("/") + "/index.html"
        page_override = page_override_for(locale, route)
        translated = localized_override(locale, route)
        if STRICT_D1 and locale != "en":
            required = ("title", "description", "mainHtml")
            missing = [key for key in required if not str(translated.get(key) or "").strip()]
            if missing:
                raise RuntimeError("Strict D1 translation missing for " + route + ":" + locale + ":" + ",".join(missing))
        final_title = str(translated.get("title") or page_override.get("seoTitle") or title)
        final_description = str(translated.get("description") or page_override.get("metaDescription") or description)
        # D1 translation rows are authoritative, but older rows may have been
        # seeded from the English SEO baseline.  Keep the D1 value while
        # applying the same reviewed Spanish boundary glossary used by the
        # visible renderer; otherwise an English title/description can leak
        # into <title>, Open Graph and JSON-LD even when the page body is
        # localized.
        if locale == "es":
            final_title = spanish_ui_text(final_title)
            final_description = spanish_ui_text(final_description)
        # xuyi_page_content stores the reviewed source-language body. A
        # localized D1 override wins for that locale; otherwise Spanish keeps
        # the renderer's translated baseline instead of silently showing an
        # English body from the source-language CMS row.
        source_body = BODY_OVERRIDES.get(route) if locale == "en" else ""
        localized_body = migrate_legacy_route_urls(str(translated.get("mainHtml") or ""))
        if locale == "es" and localized_body:
            # D1 page overrides are owner-authored HTML fragments.  Normalize
            # only their visible text nodes so stale English fragments cannot
            # bypass the structured renderer, while URLs, media attributes and
            # embedded scripts remain byte-for-byte intact.
            localized_body = spanish_html_text(localized_body)
        if locale == "es" and localized_body:
            # The first D1 translation seed stored the English reference HTML
            # in several Spanish overrides. Keep a genuinely Spanish owner
            # edit, but reject that known baseline so the structured renderer
            # can supply the reviewed locale page instead.
            plain = re.sub(r"<[^>]+>", " ", localized_body)
            # These are headings and sentence fragments from the first seed
            # that accidentally copied the English body into the Spanish D1
            # override.  Any one of them is enough to discard that stale
            # snapshot; the structured renderer below is the reviewed locale
            # fallback and keeps genuine Spanish owner edits intact.
            english_markers = (
                "OUR STORY", "PRECISION TOOLING", "OUR PRODUCTS", "Mould Product Families",
                "Factory Address", "Trial samples", "BOTTLE CAP MOULDS", "EXPLORE OUR WORK",
                "Quality Assurance", "What Buyers Say", "Common Questions", "Mould Trials",
                "Quality Control & Inspection", "Trial and validation", "Our Journey",
                "Why Choose LEYA MOULD", "Our Facility & Equipment", "Certifications & Quality",
                "Our Production Facilities", "Let's Work Together", "Plastic Cap Samples",
                "Engineering Excellence Behind Every Mould", "Start Your Cap Mould Project",
                "Want to See More Samples or Request a Quote", "Need Auxiliary Equipment for Your Cap Line?",
                "Mould Design & Engineering", "Mould Design and Engineering", "PROJECT FILES TO BE REVIEWED",
                "Drawing · sample · PDF · revision notes", "review drawings, parting lines, cooling",
            )
            if any(marker.lower() in plain.lower() for marker in english_markers):
                localized_body = ""
        final_body = str(localized_body or source_body or body)
        # News and machine archive pages are generated from the published D1
        # article rows on every release. An older xuyi_page_content snapshot
        # may contain a frozen 12-card HTML fragment; letting it win here makes
        # newly published articles disappear from the aggregate page even while
        # their detail routes are live.
        if route in {"/news/", "/news/Bottle-cap-molds.html", "/Bottle-Cap-Machine/Bottle-Cap-Machine.html"}:
            final_body = body
        if route == "/":
            # A previous homepage snapshot contained an empty testimonial
            # promise. Remove that whole module at the shared render boundary
            # until D1 contains explicitly published, source-backed reviews.
            final_body = re.sub(r'<section class="section testimonial-section testimonial-section--empty">.*?</section>', "", final_body, flags=re.S)
            if locale == "en":
                # Keep the production D1 homepage body aligned with the
                # reviewed SEO H1 even when an older page-body snapshot wins.
                final_body = re.sub(r"Your Trusted(?:\s+China)?\s*<span>Plastic Cap Mould</span> Manufacturer", "Your Trusted China <span>Plastic Cap Mould</span> Manufacturer", final_body, count=1)
        # Older D1 page-body snapshots could retain a heading-only
        # ``catalog-testimonials`` wrapper even after the verified review
        # ledger was emptied. Remove that stale wrapper at the shared render
        # boundary; a populated block is kept only when it contains an actual
        # review card emitted from the verified D1 rows.
        def remove_empty_catalog_testimonials(markup: str) -> str:
            marker = re.compile(r'<div\b[^>]*\bid=["\']catalog-testimonials["\'][^>]*>', re.I)
            cursor = 0
            chunks = []
            while True:
                match = marker.search(markup, cursor)
                if not match:
                    chunks.append(markup[cursor:])
                    break
                chunks.append(markup[cursor:match.start()])
                start = match.start()
                token_re = re.compile(r'<div\b[^>]*>|</div\s*>', re.I)
                depth = 0
                end = None
                for token in token_re.finditer(markup, match.end()):
                    if token.group(0).lower().startswith('<div'):
                        depth += 1
                    else:
                        if depth == 0:
                            end = token.end()
                            break
                        depth -= 1
                if end is None:
                    chunks.append(markup[start:])
                    break
                block = markup[start:end]
                if re.search(r'class=["\'][^"\']*(?:testimonial-card|mould-testimonial)[^"\']*["\']', block, re.I):
                    chunks.append(block)
                # Otherwise omit the empty/heading-only block.
                cursor = end
            return ''.join(chunks)

        final_body = remove_empty_catalog_testimonials(final_body)
        # Some older localized D1 article bodies contain a JSON-LD script with
        # an Article node but no localized headline (or the old editorial-team
        # author). Keep the owner-authored body, but add a canonical localized
        # Article node from the same published D1 article row so the page has
        # one usable headline, Amy Hu attribution, image and citations.
        detail_match = re.fullmatch(r"/(news|Bottle-Cap-Machine)/([a-z0-9-]+)\.html", route)
        if detail_match:
            category = "news" if detail_match.group(1) == "news" else "machine"
            detail_item = next((row for row in effective_news_items(category) if str(row.get("slug") or "") == detail_match.group(2)), None)
            if detail_item:
                # D1 article-body overrides intentionally contain the body
                # fragment only; the old snapshot omitted the shared detail
                # cover. Reattach the published row's reviewed image at the
                # render boundary so localized detail pages cannot lose their
                # natural cover when an owner edits the body.
                if 'class="news-detail-image"' not in final_body and 'news-detail-image--pending' not in final_body:
                    cover_src = str(detail_item.get("image") or "").strip()
                    cover_alt = str(detail_item.get("altEs" if locale == "es" else "alt") or localized_item_text(detail_item, locale, "title")).strip()
                    if cover_src:
                        final_body = '<img class="news-detail-image" src="' + esc(cover_src) + '" alt="' + esc(cover_alt) + '" loading="eager" decoding="async">' + final_body
                # Capture visible FAQ pairs before replacing any stale D1
                # JSON-LD block. The published body remains the source for
                # the questions and answers; only the machine-readable wrapper
                # is normalized here.
                visible_faq_pairs = []
                for faq_match in re.finditer(r"<details[^>]*>\s*<summary[^>]*>(.*?)</summary>\s*<p[^>]*>(.*?)</p>\s*</details>", final_body, flags=re.S | re.I):
                    question = html.unescape(re.sub(r"<[^>]+>", " ", faq_match.group(1))).strip()
                    answer = html.unescape(re.sub(r"<[^>]+>", " ", faq_match.group(2))).strip()
                    if question and answer:
                        visible_faq_pairs.append({"@type": "Question", "name": question, "acceptedAnswer": {"@type": "Answer", "text": answer}})
                # Remove legacy Article/FAQPage scripts from this owner body
                # so an English/organization-only schema cannot compete with
                # the localized canonical node below. Breadcrumb and page
                # schemas in the shared shell are left untouched.
                script_re = re.compile(r'<script\b[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', flags=re.S | re.I)
                def keep_non_editorial_schema(match: re.Match) -> str:
                    payload = html.unescape(match.group(1))
                    if re.search(r'"@type"\s*:\s*"(?:Article|BlogPosting|FAQPage)"', payload):
                        return ""
                    return match.group(0)
                final_body = script_re.sub(keep_non_editorial_schema, final_body)
                article_title = localized_item_text(detail_item, locale, "title")
                article_summary = localized_item_text(detail_item, locale, "summary")
                detail_editorial = detail_item.get("editorial") if isinstance(detail_item.get("editorial"), dict) else {}
                article_schema = {
                    "@context": "https://schema.org",
                    "@type": "Article",
                    "headline": article_title,
                    "description": article_summary,
                    "datePublished": str(detail_item.get("date") or "").replace("/", "-"),
                    "dateModified": detail_editorial.get("lastReviewed"),
                    "inLanguage": "es" if locale == "es" else "en",
                    "mainEntityOfPage": ORIGIN + localized_href(locale, route),
                    "author": {"@type": "Person", "name": "Amy Hu", "worksFor": {"@type": "Organization", "name": "LEYA MOULD Co.,Ltd", "url": ORIGIN + "/about/"}},
                    "citation": [value["url"] for value in article_source_links(detail_item)],
                }
                if article_visual_status(detail_item)["approved"]:
                    article_schema["image"] = [ORIGIN + str(detail_item.get("image") or "")]
                final_body += '<script type="application/ld+json">' + json.dumps(article_schema, ensure_ascii=False).replace("</", "<\\/") + "</script>"
                if visible_faq_pairs:
                    faq_schema = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": visible_faq_pairs}
                    final_body += '<script type="application/ld+json">' + json.dumps(faq_schema, ensure_ascii=False).replace("</", "<\\/") + "</script>"
                boundary_text = ("El resultado final queda sujeto al plano aprobado, la prueba del molde y los registros de confirmación del proyecto."
                                 if locale == "es" else
                                 "The final outcome is subject to the approved drawing, mould trial and project confirmation records.")
                if "blog-editorial__boundary" not in final_body:
                    final_body += '<p class="blog-editorial__boundary">' + esc(boundary_text) + "</p>"
                if "Amy Hu" not in final_body:
                    byline_label = "Autora" if locale == "es" else "Author"
                    byline_value = "Amy Hu · revisión de ingeniería de LEYA MOULD" if locale == "es" else "Amy Hu · LEYA MOULD engineering review"
                    final_body = '<p class="blog-editorial__byline"><strong>' + esc(byline_label) + ":</strong> " + esc(byline_value) + "</p>" + final_body
        if locale == "es":
            # Apply one last visible-text pass to the selected body as well.
            # This covers legacy D1 fragments and source-rendered sections that
            # were assembled after the earlier override check, without
            # translating URLs, attributes or embedded script payloads.
            final_body = spanish_html_text(final_body)
        if route == "/faq/" and '"@type": "FAQPage"' not in final_body and '"@type":"FAQPage"' not in final_body:
            # D1 editors may supply the FAQ markup without the historical
            # renderer's JSON-LD block. Derive the schema from the visible
            # question/answer pairs so the page remains eligible without
            # inventing any content.
            faq_pairs = []
            for match in re.finditer(r"<details[^>]*>\s*<summary[^>]*>(.*?)</summary>(.*?)</details>", final_body, flags=re.S | re.I):
                question = html.unescape(re.sub(r"<[^>]+>", " ", match.group(1))).strip()
                answer = html.unescape(re.sub(r"<[^>]+>", " ", match.group(2))).strip()
                if question and answer:
                    faq_pairs.append({"@type": "Question", "name": question, "acceptedAnswer": {"@type": "Answer", "text": answer}})
            # The published D1 FAQ snapshot predates the native <details>
            # renderer and uses a button/answer pair inside .faq-item. Keep
            # that owner-authored markup intact and derive the same schema
            # from it instead of silently replacing the page with a static
            # fallback.
            if not faq_pairs:
                for match in re.finditer(r'<(?:div|article)[^>]*class=["\'][^"\']*faq-item[^"\']*["\'][^>]*>(.*?)</(?:div|article)>', final_body, flags=re.S | re.I):
                    item_html = match.group(1)
                    question_match = re.search(r'<(?:button|p|summary)[^>]*class=["\'][^"\']*(?:faq-question|faq-q)[^"\']*["\'][^>]*>(.*?)</(?:button|p|summary)>', item_html, flags=re.S | re.I)
                    answer_match = re.search(r'<(?:div|p)[^>]*class=["\'][^"\']*(?:faq-answer|faq-a)[^"\']*["\'][^>]*>(.*?)</(?:div|p)>', item_html, flags=re.S | re.I)
                    if not question_match or not answer_match:
                        continue
                    question = html.unescape(re.sub(r"<[^>]+>", " ", question_match.group(1))).strip()
                    answer = html.unescape(re.sub(r"<[^>]+>", " ", answer_match.group(1))).strip()
                    if question and answer:
                        faq_pairs.append({"@type": "Question", "name": question, "acceptedAnswer": {"@type": "Answer", "text": answer}})
            if faq_pairs:
                faq_schema = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": faq_pairs}
                final_body += '<script type="application/ld+json">' + json.dumps(faq_schema, ensure_ascii=False).replace("</", "<\\/") + "</script>"
        rendered = shell(locale, seo_page_title(final_title), final_description, route, final_body)
        if locale == "es":
            # Final shell boundary: shared header/footer, title text and any
            # owner-authored fragment must use the same Spanish visible-text
            # rules. Attributes and embedded scripts remain untouched.
            rendered = spanish_html_text(rendered)
            # A legacy D1 row may place one isolated technical label in an
            # attribute or malformed fragment where the text-node splitter
            # cannot see it. Keep this single known label localized without
            # touching URLs or executable payloads.
            rendered = re.sub(r"(?i)(?<![A-Za-z])specification(?![A-Za-z])", "especificación", rendered)
        write(file_path, rendered)
        routes[localized] = title
        route_lastmod[localized] = lastmod_for(route, page_override)
    for locale in LOCALES:
        code = locale["code"]
        add(code, "/", text(code, "hero_title"), text(code, "hero_text"), home(code))
        add(code, "/products/", text(code, "products"), text(code, "categories_text"), products_page(code))
        # Reference-compatible aggregate route; keep /products/ as a stable alias.
        add(code, "/Plastic-cap-mold.html", text(code, "products"), text(code, "categories_text"), products_page(code))
        for cap_item in CAP_MOULD_SERIES:
            add(code, cap_item["route"], catalog_text(code, cap_item, "title"), catalog_text(code, cap_item, "description"), cap_product_page(code, cap_item))
        about_body = about_page(code)
        add(code, "/about/", text(code, "about_title"), text(code, "about_text"), about_body)
        add(code, "/capabilities/", text(code, "capabilities"), text(code, "technical_text"), capabilities_page(code))
        capabilities_body = capabilities_page(code)
        for service in CATALOG["services"]:
            add(code, "/capabilities/" + service["slug"] + "/", service["title"], service["text"], service_page(code, service))
        add(code, "/manufacturing/", text(code, "process"), text(code, "process_title"), simple_page(code, "/manufacturing/", text(code, "process"), text(code, "process_title"), '<p>' + esc(text(code, "process_title")) + '</p><p>' + esc(text(code, "technical_text")) + '</p>'))
        add(code, "/quality-control/", text(code, "footer_quality"), text(code, "technical_text"), simple_page(code, "/quality-control/", text(code, "footer_quality"), text(code, "technical_text"), '<p>' + esc(text(code, "technical_text")) + '</p>'))
        add(code, "/request-sample/", text(code, "quote"), text(code, "resources_text"), contact_page(code))
        contact_body = contact_page(code)
        add(code, "/contact/", text(code, "contact"), text(code, "contact_intro"), contact_body)
        samples_title = "Plastic Cap Samples" if code == "en" else ("Muestras de tapas de plástico" if code == "es" else text(code, "samples"))
        samples_body = samples_page(code)
        add(code, "/samples/", samples_title, "Explore plastic bottle cap samples manufactured with precision moulds.", samples_body)
        news_title = "News & Updates" if code == "en" else "Noticias y novedades"
        news_description = "Stay informed with LEYA MOULD mould technology, project notes and engineering insights." if code == "en" else "Conozca las novedades técnicas y los proyectos de LEYA MOULD."
        news_category_label = "NOTICIAS Y NOVEDADES" if code == "es" else "NEWS & INSIGHTS"
        machine_category_label = "MÁQUINAS PARA TAPAS" if code == "es" else "BOTTLE CAP MACHINE"
        bottle_news_category_label = "NOTICIAS SOBRE MOLDES DE TAPAS" if code == "es" else "BOTTLE CAP MOULDS"
        news_body = news_listing_page(code, "/news/", news_title, news_description, news_items, "/news/", news_category_label)
        add(code, "/news/", news_title, news_description, news_body)
        add(code, "/news/Bottle-cap-molds.html", "Bottle Cap Mould News" if code == "en" else "Noticias sobre moldes de tapas", "Bottle cap mould project notes, market observations and practical production guidance." if code == "en" else "Notas de proyectos y orientación práctica sobre moldes de tapas.", news_listing_page(code, "/news/Bottle-cap-molds.html", "Bottle Cap Mould News" if code == "en" else "Noticias sobre moldes de tapas", "Bottle cap mould project notes, market observations and practical production guidance." if code == "en" else "Notas de proyectos y orientación práctica sobre moldes de tapas.", news_items, "/news/", bottle_news_category_label))
        add(code, "/Bottle-Cap-Machine/Bottle-Cap-Machine.html", "Bottle Cap Machine" if code == "en" else "Máquinas para tapas de botella", "Machine, process and quality notes for complete bottle-cap production lines." if code == "en" else "Notas de máquinas, procesos y calidad para líneas de tapas.", news_listing_page(code, "/Bottle-Cap-Machine/Bottle-Cap-Machine.html", "Bottle Cap Machine" if code == "en" else "Máquinas para tapas de botella", "Machine, process and quality notes for complete bottle-cap production lines." if code == "en" else "Notas de máquinas, procesos y calidad para líneas de tapas.", machine_news_items, "/Bottle-Cap-Machine/", machine_category_label))
        for item in news_items:
            detail_route = "/news/" + item["slug"] + ".html"
            add(code, detail_route, localized_item_text(item, code, "title"), localized_item_text(item, code, "summary"), news_detail_page(code, detail_route, item, "/news/Bottle-cap-molds.html", bottle_news_category_label))
        for item in machine_news_items:
            detail_route = "/Bottle-Cap-Machine/" + item["slug"] + ".html"
            add(code, detail_route, localized_item_text(item, code, "title"), localized_item_text(item, code, "summary"), news_detail_page(code, detail_route, item, "/Bottle-Cap-Machine/Bottle-Cap-Machine.html", machine_category_label))
        video_title = "Video Gallery" if code == "en" else "Galería de vídeos"
        video_description = "Watch our latest mould demonstrations, factory tours, and technical insights." if code == "en" else "Vea nuestras demostraciones de moldes y conocimientos técnicos."
        video_body = video_page(code)
        add(code, "/video/", video_title, video_description, video_body)
        add(code, "/faq/", text(code, "faq_title"), text(code, "faq_intro"), faq_page(code))
        add(code, "/privacy-policy/", text(code, "privacy_title"), text(code, "privacy_text"), simple_page(code, "/privacy-policy/", text(code, "privacy_title"), text(code, "privacy_text"), '<p>' + esc(text(code, "privacy_text")) + '</p>'))
    not_found = shell("en", "Page Not Found | LEYA MOULD", "The requested page could not be found.", "/404.html", intro("en", "Page Not Found", "The requested page could not be found.", "/404.html") + '<section class="section"><div class="shell"><a class="button" href="/">Back to Home →</a></div></section>')
    write("404.html", not_found)
    write("robots.txt", "User-agent: *\n" + ("Allow: /\nSitemap: " + ORIGIN + "/sitemap.xml\n" if INDEXING_APPROVED else "Disallow: /\n"))
    sitemap = ['<?xml version="1.0" encoding="utf-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for route in sorted(routes):
        # A pre-launch build intentionally emits an empty sitemap. Once
        # indexing is approved, only routes enabled in the page registry (or
        # generated routes without an explicit registry row) are listed.
        if INDEXING_APPROVED and sitemap_enabled(canonical_route_from_localized(route)):
            sitemap.append("  <url><loc>" + esc(ORIGIN + route) + "</loc><lastmod>" + route_lastmod.get(route, "2026-11-30") + "</lastmod></url>")
    sitemap.append("</urlset>")
    write("sitemap.xml", "\n".join(sitemap) + "\n")
    manifest = {"schemaVersion": 1, "locales": [{**row, "enabled": True, "publishReady": True} for row in LOCALES], "routes": sorted(routes)}
    write("locale-manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    write("_redirects", "\n".join(redirects) + "\n")
    return {"routes": routes, "locales": LOCALES}

if __name__ == "__main__":
    result = generate()
    print("LEYA_MOULD_SOURCE_BUILD_OK", "HTML_FILES", len(result["routes"]), "LOCALES", ",".join(x["code"] for x in result["locales"]))






