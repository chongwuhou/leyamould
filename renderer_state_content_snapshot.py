"""Canonical structured-page content state domain.

This module owns D1 page-copy configuration, field normalization and legacy
URL/media migration.  It never accepts a module namespace; all dependencies
enter through named arguments.  The renderer facade only imports this domain.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

def _merge_copy(base: dict, override: dict) -> dict:
    result = json.loads(json.dumps(base)) if isinstance(base, dict) else {}
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _merge_copy(result[key], value)
        else:
            result[key] = value
    return result


def load_page_source(root: Path) -> dict:
    try:
        value = json.loads((root / "data" / "mould-page-structured.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


def normalize_page_row(row: dict) -> dict:
    """Normalize D1 snake_case and admin camelCase page fields."""
    value = dict(row)

    def boolish(raw: Any) -> bool:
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


def build_page_overrides(state: dict) -> dict[str, dict]:
    return {
        str(row.get("route")): normalize_page_row(row)
        for row in state.get("pages", [])
        if isinstance(row, dict) and row.get("route")
    }


def migrate_legacy_media_urls(value: str, media_map: dict[str, str]) -> str:
    result = str(value or "")
    for source, target in media_map.items():
        result = result.replace(source, target)
    return result


def migrate_legacy_route_urls(value: str, editorial_by_slug: dict | None = None) -> str:
    """Move imported /blog links to the canonical News or Machine route."""
    result = str(value or "")
    editorial_by_slug = editorial_by_slug if isinstance(editorial_by_slug, dict) else {}

    def article_target(slug: str, spanish: bool, host: str = "") -> str:
        row = editorial_by_slug.get(slug) if isinstance(editorial_by_slug, dict) else None
        section = "/Bottle-Cap-Machine/" if isinstance(row, dict) and str(row.get("category") or "") == "machine" else "/news/"
        return host + ("/es" if spanish else "") + section + slug + ".html"

    result = re.sub(
        r"(?i)(https?://(?:www\.)?leyamould\.com)?/es/blog/([a-z0-9-]+)/",
        lambda m: article_target(m.group(2), True, m.group(1) or ""), result,
    )
    result = re.sub(
        r"(?i)(https?://(?:www\.)?leyamould\.com)?/blog/([a-z0-9-]+)/",
        lambda m: article_target(m.group(2), False, m.group(1) or ""), result,
    )
    result = re.sub(
        r"(?i)(https?://(?:www\.)?leyamould\.com)?/es/news/([a-z0-9-]+)\.html",
        lambda m: article_target(m.group(2), True, m.group(1) or "")
        if isinstance(editorial_by_slug.get(m.group(2)), dict)
        and str(editorial_by_slug.get(m.group(2), {}).get("category") or "") == "machine" else m.group(0), result,
    )
    result = re.sub(
        r"(?i)(https?://(?:www\.)?leyamould\.com)?/news/([a-z0-9-]+)\.html",
        lambda m: article_target(m.group(2), False, m.group(1) or "")
        if isinstance(editorial_by_slug.get(m.group(2)), dict)
        and str(editorial_by_slug.get(m.group(2), {}).get("category") or "") == "machine" else m.group(0), result,
    )
    for source, target in (
        ("https://www.leyamould.com/es/blog/", "https://leyamould.com/es/news/"),
        ("https://leyamould.com/es/blog/", "https://leyamould.com/es/news/"),
        ("https://www.leyamould.com/blog/", "https://leyamould.com/news/"),
        ("https://leyamould.com/blog/", "https://leyamould.com/news/"),
        ("/es/blog/", "/es/news/"), ("/blog/", "/news/"),
    ):
        result = result.replace(source, target)
    return result


def build_body_overrides(state: dict, *, media_map: dict[str, str], editorial_by_slug: dict) -> dict[str, str]:
    return {
        str(row.get("route")): migrate_legacy_route_urls(
            migrate_legacy_media_urls(str(row.get("mainHtml", "")), media_map), editorial_by_slug
        )
        for row in state.get("pageBodies", [])
        if isinstance(row, dict) and row.get("route")
    }


def structured_page_copy(
    locale: str,
    route: str,
    *,
    page_copy: dict,
    page_source: dict,
    content_policy: Any,
) -> dict:
    """Return reviewed structured copy from explicit state values."""
    strict = bool(getattr(content_policy, "strict_d1", False))
    source = {} if strict else (page_source.get("en", {}) if isinstance(page_source.get("en", {}), dict) else {})
    source_locale = {} if strict else (page_source.get(locale, {}) if isinstance(page_source.get(locale, {}), dict) else {})
    d1_source = page_copy.get("en", {}) if isinstance(page_copy.get("en", {}), dict) else {}
    d1_localized = page_copy.get(locale, {}) if isinstance(page_copy.get(locale, {}), dict) else {}
    row = source.get(route) if isinstance(source.get(route), dict) else {}
    row = _merge_copy(row, source_locale.get(route) if isinstance(source_locale.get(route), dict) else {})
    if locale == "en":
        row = _merge_copy(row, d1_source.get(route) if isinstance(d1_source.get(route), dict) else {})
    row = _merge_copy(row, d1_localized.get(route) if isinstance(d1_localized.get(route), dict) else {})
    return row


def structured_page_value(
    locale: str,
    route: str,
    key: str,
    fallback: str = "",
    *,
    page_copy: dict,
    page_source: dict,
    content_policy: Any,
    spanish_text,
) -> str:
    value = structured_page_copy(locale, route, page_copy=page_copy, page_source=page_source, content_policy=content_policy).get(key)
    if isinstance(value, str) and value.strip():
        value = value.strip()
        return spanish_text(value) if locale == "es" else value
    return "" if getattr(content_policy, "strict_d1", False) else fallback


def structured_section(
    locale: str,
    route: str,
    section_id: str,
    fallback_title: str = "",
    fallback_body: str = "",
    fallback_eyebrow: str = "",
    *,
    page_copy: dict,
    page_source: dict,
    content_policy: Any,
    spanish_copy,
) -> dict:
    raw = structured_page_copy(locale, route, page_copy=page_copy, page_source=page_source, content_policy=content_policy).get("sections")
    row = {}
    if isinstance(raw, dict):
        candidate = raw.get(section_id)
        row = candidate if isinstance(candidate, dict) else {}
    elif isinstance(raw, list):
        for candidate in raw:
            if isinstance(candidate, dict) and str(candidate.get("id") or "").strip() == section_id:
                row = candidate
                break
    strict = bool(getattr(content_policy, "strict_d1", False))
    result = {
        "eyebrow": str(row.get("eyebrow") or ("" if strict else fallback_eyebrow)).strip(),
        "title": str(row.get("title") or ("" if strict else fallback_title)).strip(),
        "body": str(row.get("body") or ("" if strict else fallback_body)).strip(),
        "bullets": [str(item).strip() for item in row.get("bullets", []) if str(item).strip()][:8] if isinstance(row.get("bullets"), list) else [],
        "items": [item for item in row.get("items", []) if isinstance(item, dict)][:48] if isinstance(row.get("items"), list) else [],
    }
    return spanish_copy(result) if locale == "es" else result


def structured_section_items(
    locale: str,
    route: str,
    section_id: str,
    fallback: list[dict] | None = None,
    *,
    page_copy: dict,
    page_source: dict,
    content_policy: Any,
    spanish_copy,
) -> list[dict]:
    section = structured_section(
        locale, route, section_id,
        page_copy=page_copy,
        page_source=page_source,
        content_policy=content_policy,
        spanish_copy=spanish_copy,
    )
    items = section.get("items") if isinstance(section, dict) else []
    if isinstance(items, list) and items:
        rows = [item for item in items if isinstance(item, dict)][:48]
        return spanish_copy(rows) if locale == "es" else rows
    rows = [] if getattr(content_policy, "strict_d1", False) else list(fallback or [])
    return spanish_copy(rows) if locale == "es" else rows


__all__ = [
    "structured_page_copy", "structured_page_value",
    "structured_section", "structured_section_items", "build_body_overrides",
    "build_page_overrides", "load_page_source", "migrate_legacy_media_urls",
    "migrate_legacy_route_urls", "normalize_page_row",
]

