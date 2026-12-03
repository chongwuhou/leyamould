"""Structured D1 content normalization for product-family pages.

The renderer consumes these small, policy-aware adapters; HTML composition
remains in :mod:`product_category` and catalogue constants in
:mod:`product_category_data`.
"""
from __future__ import annotations

from i18n.ui import spanish_ui_copy, spanish_ui_text

def _structured_text(item: dict, locale: str, key: str, fallback: str, strict: bool = False) -> str:
    """Read an owner-edited structured product field with a safe locale fallback."""
    localized = item.get(key + "Es") if locale == "es" else item.get(key)
    if isinstance(localized, str) and localized.strip():
        return spanish_ui_text(localized.strip()) if locale == "es" else localized.strip()
    if strict:
        return ""
    value = item.get(key)
    value = value.strip() if isinstance(value, str) and value.strip() else fallback
    return spanish_ui_text(value) if locale == "es" else value


def _structured_faqs(item: dict, locale: str, fallback: list[tuple[str, str]], strict: bool = False) -> list[tuple[str, str]]:
    raw = item.get("faqsEs") if locale == "es" else item.get("faqs")
    if strict and locale == "es" and not isinstance(raw, list):
        return []
    if not isinstance(raw, list) or not raw:
        raw = item.get("faqs") if isinstance(item.get("faqs"), list) else []
    rows = []
    for entry in raw[:12]:
        if not isinstance(entry, dict):
            continue
        question = str(entry.get("question") or "").strip()
        answer = str(entry.get("answer") or "").strip()
        if locale == "es":
            question, answer = spanish_ui_text(question), spanish_ui_text(answer)
        if question and answer:
            rows.append((question, answer))
    return [] if strict else (rows or fallback)


def _structured_sections(item: dict, locale: str, fallback: list[tuple[str, str, str, list[str]]]) -> list[tuple[str, str, str, list[str]]]:
    """Read editable product sections while retaining the catalogue media layout."""
    raw = item.get("sectionsEs") if locale == "es" else item.get("sections")
    if not isinstance(raw, list) or not raw:
        raw = item.get("sections") if isinstance(item.get("sections"), list) else []
    rows = []
    for index, entry in enumerate(raw[:8]):
        if not isinstance(entry, dict):
            continue
        title = str(entry.get("title") or "").strip()
        body = str(entry.get("body") or "").strip()
        if locale == "es":
            title, body = spanish_ui_text(title), spanish_ui_text(body)
        if not title or not body:
            continue
        previous = fallback[min(index, len(fallback) - 1)] if fallback else (title, body, "", [])
        bullets = entry.get("bullets")
        if not isinstance(bullets, list):
            bullets = previous[3] if len(previous) > 3 else []
        bullets = [str(value).strip() for value in bullets[:8] if str(value).strip()]
        rows.append((title, body, previous[2], bullets))
    return rows or fallback


def _category_payload(item: dict, locale: str = "en") -> dict:
    """Return the published D1 category payload, with source fallback only on a clean checkout."""
    value = item.get("categoryCopyEs") if locale == "es" else item.get("categoryCopy")
    if not isinstance(value, dict):
        return {}
    # D1 remains the sole production source.  A reviewed Spanish row can
    # still contain a legacy UI label copied from the English baseline; clean
    # that label at the locale boundary instead of falling back to checked-in
    # category content or weakening the Spanish completeness gate.  The
    # glossary only translates reviewed UI/category phrases and leaves model
    # numbers, standards and media paths intact.
    return spanish_ui_copy(value) if locale == "es" else value


def _category_rows(value: object, fallback: list[dict] | None = None, limit: int = 24) -> list[dict]:
    if isinstance(value, list) and value:
        return [row for row in value if isinstance(row, dict)][:limit]
    return list(fallback or [])[:limit]


def _category_text(value: dict, key: str, fallback: str = "") -> str:
    candidate = value.get(key)
    if not isinstance(candidate, str) or not candidate.strip():
        return fallback
    # Media paths and identifiers are data, not user-facing copy.  They may
    # contain words such as ``gallon`` or ``water`` and must never pass
    # through the Spanish glossary, otherwise a reviewed asset URL becomes a
    # different (and usually broken) filename.
    if key.lower() in {"image", "hero_image", "src", "href", "route", "slug", "url", "cover", "imagepath"}:
        return candidate.strip()
    return candidate.strip()


def _project_brief(value: dict) -> dict:
    """Normalize the buyer-facing project brief stored with a product family."""
    raw = value.get("projectBrief") if isinstance(value, dict) else None
    if not isinstance(raw, dict):
        return {"scenarios": [], "parameters": [], "quoteChecklist": [], "sources": [], "evidenceNote": ""}
    def cards(key: str, limit: int) -> list[dict]:
        rows = raw.get(key)
        if not isinstance(rows, list):
            return []
        out = []
        for row in rows[:limit]:
            if not isinstance(row, dict):
                continue
            title = str(row.get("title") or "").strip()
            body = str(row.get("body") or "").strip()
            if title and body:
                out.append({"title": title, "body": body})
        return out
    checklist = raw.get("quoteChecklist")
    checklist = [str(row).strip() for row in checklist[:8] if str(row).strip()] if isinstance(checklist, list) else []
    sources = []
    for row in (raw.get("sources") if isinstance(raw.get("sources"), list) else [])[:6]:
        if not isinstance(row, dict):
            continue
        label = str(row.get("label") or "").strip()
        url = str(row.get("url") or "").strip()
        note = str(row.get("note") or "").strip()
        if label and url:
            sources.append({"label": label, "url": url, "note": note})
    return {"scenarios": cards("scenarios", 6), "parameters": cards("parameters", 8),
            "quoteChecklist": checklist, "sources": sources,
            "evidenceNote": str(raw.get("evidenceNote") or "").strip()}




__all__ = [
    "_structured_text", "_structured_faqs", "_structured_sections",
    "_category_payload", "_category_rows", "_category_text", "_project_brief",
]

