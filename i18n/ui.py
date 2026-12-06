"""Spanish UI, HTML and shared-copy transformations."""
from __future__ import annotations

import copy
import html
import re
from typing import Any

from i18n._glossary import _EDITORIAL_REPLACEMENTS, _GENERAL_REPLACEMENTS, _MIXED_CLEANUP_REPLACEMENTS, _UI_REPLACEMENTS, replace


def spanish_ui_text(value: Any) -> str:
    text = str(value or "")
    if re.fullmatch(r"(?:https?://|/|[A-Za-z]:[\\/])\S+\.(?:svg|png|jpe?g|webp|gif|pdf)(?:\?\S*)?", text.strip(), flags=re.I):
        return text
    # Evidence/source copy often contains an external URL in the same text
    # node as a translated label. Translate only the prose and reinsert the
    # exact URL bytes; otherwise glossary replacements turn ``/standard/``
    # into ``/estándar/`` and break the cited source.
    url_pattern = re.compile(r"https?://[^\s<>\"']+", flags=re.I)
    urls = url_pattern.findall(text)
    if urls:
        chunks = url_pattern.split(text)
        translated_chunks = []
        for chunk in chunks:
            chunk = replace(chunk, _MIXED_CLEANUP_REPLACEMENTS)
            chunk = replace(chunk, _UI_REPLACEMENTS + _EDITORIAL_REPLACEMENTS + _GENERAL_REPLACEMENTS)
            translated_chunks.append(replace(chunk, _MIXED_CLEANUP_REPLACEMENTS))
        return "".join(part + (urls[index] if index < len(urls) else "") for index, part in enumerate(translated_chunks))
    value = replace(text, _MIXED_CLEANUP_REPLACEMENTS)
    value = replace(value, _UI_REPLACEMENTS + _EDITORIAL_REPLACEMENTS + _GENERAL_REPLACEMENTS)
    return replace(value, _MIXED_CLEANUP_REPLACEMENTS)


def spanish_html_text(value: Any) -> str:
    raw = str(value or "")
    parts = re.split(r"(<[^>]*>)", raw)
    hidden = 0
    output: list[str] = []
    for part in parts:
        if not part:
            continue
        if part.startswith("<"):
            opening = re.match(r"<\s*(script|style|noscript|template)\b", part, flags=re.I)
            closing = re.match(r"<\s*/\s*(script|style|noscript|template)\b", part, flags=re.I)
            if opening:
                hidden += 1
            elif closing and hidden:
                hidden -= 1
            output.append(part)
        elif hidden:
            output.append(part)
        else:
            output.append(html.escape(spanish_ui_text(html.unescape(part)), quote=False))
    return "".join(output)


def spanish_ui_copy(value: Any) -> Any:
    if isinstance(value, str):
        return spanish_ui_text(value)
    if isinstance(value, tuple):
        return tuple(spanish_ui_copy(item) for item in value)
    if isinstance(value, list):
        return [spanish_ui_copy(item) for item in value]
    if isinstance(value, dict):
        opaque_keys = {"image", "hero_image", "src", "href", "route", "slug", "model", "videoId", "publishedAt", "date", "source", "sourceUrl", "sourceImage", "pdfUrl", "pdfSha256", "imagePath", "cover", "canonical", "ogImage", "og_image", "url", "link", "id", "key", "code"}
        return {key: (copy.deepcopy(item) if str(key) in opaque_keys else spanish_ui_copy(item)) for key, item in value.items()}
    return copy.deepcopy(value)


def repair_es_common_copy(current: Any) -> dict:
    result = copy.deepcopy(current) if isinstance(current, dict) else {}
    result.setdefault("es", {})
    if not isinstance(result["es"], dict):
        result["es"] = {}
    return result


__all__ = ["spanish_ui_text", "spanish_html_text", "spanish_ui_copy", "repair_es_common_copy"]


