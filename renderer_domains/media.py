"""Canonical renderer chrome domain.

This module receives all runtime data through configure; it never reads
D1/R2 directly.
"""
from __future__ import annotations

import html
import json
import os
import re
from pathlib import Path

from .context_binding import bind_context

def spanish_sample_items() -> list[dict]:
    rows = []
    for item in _DOMAIN_STATE.SAMPLE_ITEMS:
        row = dict(item)
        translated = _DOMAIN_STATE.SAMPLE_ITEMS_ES.get(str(item.get("image") or ""))
        if translated:
            row.update(translated)
        rows.append(row)
    return rows

def editorial_news_items(category: str) -> list[dict]:
    """Flatten the reviewed bilingual registry for the existing card component."""
    result = []
    for row in _DOMAIN_STATE.EDITORIAL_DATA.get("items", []):
        if not isinstance(row, dict) or row.get("category") != category:
            continue
        title = row.get("title") if isinstance(row.get("title"), dict) else {}
        description = row.get("description") if isinstance(row.get("description"), dict) else {}
        alt = row.get("alt") if isinstance(row.get("alt"), dict) else {}
        result.append({
            "slug": str(row.get("slug")), "title": str(title.get("en") or ""), "titleEs": str(title.get("es") or ""),
            "date": str(row.get("date") or "").replace("-", "/"), "image": str(row.get("cover") or "/assets/mould-news-placeholder.svg"),
            "summary": str(description.get("en") or ""), "summaryEs": str(description.get("es") or ""),
            "alt": str(alt.get("en") or title.get("en") or "LEYA MOULD technical reference"),
            "altEs": str(alt.get("es") or title.get("es") or "Referencia técnica de LEYA MOULD"),
            "editorial": row,
        })
    return result



_DOMAIN_STATE = None

def bind(context) -> None:
    """Bind one immutable renderer state view for this build."""
    global _DOMAIN_STATE
    _DOMAIN_STATE = bind_context(context)
