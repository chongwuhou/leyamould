"""Canonical product-catalogue state domain for the LEYA renderer.

This module owns catalogue assembly and reviewed model/SEO normalization.  It
accepts explicit named inputs and never copies a caller namespace.
"""
from __future__ import annotations

import json
import re
from typing import Any, Callable

CATALOG: dict = {}
STATE: dict = {}
CONTENT_POLICY: Any = None
PRODUCT_CONTENT_DRAFT: dict = {}
PRODUCT_ROUTE_BY_SLUG: dict = {}


def configure(*, catalog: dict, state: dict, content_policy: Any,
              draft: dict, route_by_slug: dict) -> None:
    """Configure catalogue normalization from explicit named values."""
    global CATALOG, STATE, CONTENT_POLICY, PRODUCT_CONTENT_DRAFT, PRODUCT_ROUTE_BY_SLUG
    CATALOG = catalog if isinstance(catalog, dict) else {}
    STATE = state if isinstance(state, dict) else {}
    CONTENT_POLICY = content_policy
    PRODUCT_CONTENT_DRAFT = draft if isinstance(draft, dict) else {}
    PRODUCT_ROUTE_BY_SLUG = route_by_slug if isinstance(route_by_slug, dict) else {}


def published_content(row: object) -> dict:
    if not isinstance(row, dict):
        return {}
    content = row.get("content")
    return content if isinstance(content, dict) else {}


def build_catalog() -> list[dict]:
    """Build the public category registry from the configured source."""
    strict = bool(getattr(CONTENT_POLICY, "strict_d1", False))
    rows = [] if strict else json.loads(json.dumps(CATALOG.get("categories", [])))
    by_slug = {str(item.get("slug")): item for item in rows}
    for row in STATE.get("products", []):
        if not isinstance(row, dict):
            continue
        model = str(row.get("model") or "")
        content = published_content(row)
        item = by_slug.get(model)
        if item is None:
            item = by_slug.get(str(content.get("slug") or ""))
        if item is None and content:
            route = str(content.get("route") or f"/product/{model}.html").strip()
            if re.fullmatch(r"/product/[a-z0-9][a-z0-9-]{1,63}\.html", route, re.IGNORECASE) and re.fullmatch(r"[a-z0-9][a-z0-9-]{1,63}", model, re.IGNORECASE):
                title = str(content.get("title") or content.get("name") or model.replace("-", " ").title()).strip()
                description = str(content.get("description") or content.get("short") or "Custom mould family for plastic packaging projects.").strip()
                item = {
                    "slug": model, "title": title, "navTitle": str(content.get("navTitle") or title),
                    "description": description, "short": str(content.get("short") or description),
                    "detail": str(content.get("detail") or description), "meta": str(content.get("meta") or description),
                    "route": route, "image": str(content.get("image") or ""),
                    "checks": content.get("checks") if isinstance(content.get("checks"), list) else [],
                }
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
    if not strict:
        for item in rows:
            draft = PRODUCT_CONTENT_DRAFT.get(str(item.get("slug") or ""))
            if not isinstance(draft, dict):
                continue
            for field in ("faqs", "faqsEs", "sections", "sectionsEs", "projectBrief", "projectBriefEs", "category", "categoryEs", "structured", "structuredEs"):
                if field not in item and field in draft:
                    item[field] = json.loads(json.dumps(draft[field]))
    for item in rows:
        slug = str(item.get("slug") or "").strip().lower()
        if slug in PRODUCT_ROUTE_BY_SLUG:
            item["slug"] = slug
            item["route"] = PRODUCT_ROUTE_BY_SLUG[slug]
    return rows


def normalize_model_reference(
    row: dict,
    *,
    spanish_model_text: Callable[[str], str],
    spanish_model_description: Callable[[str], str],
) -> dict:
    """Normalize one reviewed D1/R2 model row without changing its facts."""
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
    es = value["translations"].setdefault("es", {})
    if not isinstance(es, dict):
        es = value["translations"]["es"] = {}
    es.setdefault("title", spanish_model_text(value["title"]))
    es.setdefault("alt", spanish_model_text(value["alt"]))
    es.setdefault("description", spanish_model_description(value["description"]))
    return value


def build_model_state(
    snapshot_state: dict,
    static_models: list[dict],
    *,
    strict_d1: bool,
    spanish_model_text: Callable[[str], str],
    spanish_model_description: Callable[[str], str],
) -> tuple[list[dict], list[dict], list[dict], str]:
    """Return normalized static rows, snapshot rows, public rows and provenance."""
    def normalize(row: dict) -> dict:
        return normalize_model_reference(
            row,
            spanish_model_text=spanish_model_text,
            spanish_model_description=spanish_model_description,
        )

    static = [normalize(row) for row in static_models]
    snapshot = [
        normalize(row)
        for row in snapshot_state.get("modelReferences", [])
        if isinstance(row, dict) and row.get("slug") and row.get("family") and row.get("image")
    ]
    public = snapshot if strict_d1 else (snapshot or static)
    source = "cloudflare-d1:leya_model_references" if strict_d1 or snapshot else "source-fallback:data/mould-models.json"
    return static, snapshot, public, source


def build_product_seo_overrides(state: dict) -> dict[tuple[str, str], dict]:
    """Normalize localized product SEO rows from the read-only snapshot."""
    result: dict[tuple[str, str], dict] = {}
    for row in state.get("productSeo", []):
        if not isinstance(row, dict) or not row.get("slug"):
            continue
        slug = str(row.get("slug")).strip().lower()
        locale = str(row.get("locale") or "en").strip().lower()
        title = str(row.get("seoTitle") or row.get("seo_title") or "").strip()
        description = str(row.get("metaDescription") or row.get("meta_description") or "").strip()
        if title or description:
            result[(slug, locale)] = {"seoTitle": title, "metaDescription": description}
    return result


__all__ = [
    "build_catalog", "build_model_state", "build_product_seo_overrides",
    "configure", "normalize_model_reference", "published_content",
]

