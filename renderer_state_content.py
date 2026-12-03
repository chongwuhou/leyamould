"""Structured page-copy domain for the LEYA renderer.

The state facade owns snapshot loading; this module owns only the normalized
D1/structured-copy read semantics and keeps the historical state API stable.
"""
from __future__ import annotations

import json
from typing import Any, Mapping

PAGE_COPY: dict = {}
_PAGE_SOURCE: dict = {}
CONTENT_POLICY: Any = None
spanish_ui_copy = lambda value: value
spanish_ui_text = lambda value: value

def bind_state(values: Mapping[str, Any]) -> None:
    global PAGE_COPY, _PAGE_SOURCE, CONTENT_POLICY, spanish_ui_copy, spanish_ui_text
    PAGE_COPY = values.get("PAGE_COPY") if isinstance(values.get("PAGE_COPY"), dict) else {}
    source = values.get("_PAGE_SOURCE")
    _PAGE_SOURCE = source if isinstance(source, dict) else {}
    CONTENT_POLICY = values.get("CONTENT_POLICY")
    spanish_ui_copy = values.get("spanish_ui_copy") or (lambda value: value)
    spanish_ui_text = values.get("spanish_ui_text") or (lambda value: value)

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

__all__ = ["bind_state", "structured_page_copy", "structured_page_value", "structured_section", "structured_section_items"]


