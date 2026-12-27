"""Spanish UI, HTML and shared-copy transformations."""
from __future__ import annotations

import copy
import html
from html.parser import HTMLParser
from i18n.article_fields import section_heading, source_label
from i18n.reviewed_editorial import CLASSES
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


_OPAQUE = {"script", "style", "noscript", "template", "textarea", "code", "pre"}
_VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}


class _VisibleCopy(HTMLParser):
    """Splice only visible text ranges; never reserialize HTML or its attributes."""
    def __init__(self, raw: str, native=None):
        super().__init__(convert_charrefs=False)
        self.raw = raw
        self.native = native or {}
        self.native_scope = []
        self.lines = [0] + [m.end() for m in re.finditer("\n", raw)]
        self.stack = []
        self.edits = []

    def raw_offset(self):
        line, col = self.getpos()
        return self.lines[line - 1] + col

    def handle_starttag(self, tag, attrs):
        if tag in _VOID:
            return
        _, hidden, sources, section, protected, _, _ = self.stack[-1] if self.stack else ("", False, False, False, False, "", 0)
        attrs = dict(attrs)
        classes = (attrs.get("class") or "").split()
        scope = self.native_scope[-1] if self.native_scope else None
        if tag == "article" and "blog-editorial__body" in classes:
            scope = ""  # Only the D1 article body, never the page shell.
        if scope is not None:
            scope = next((CLASSES[c] for c in classes if c in CLASSES),scope)
        self.native_scope.append(scope)
        sources = sources or attrs.get("id") == "primary-sources" or "blog-sources" in classes
        section = section or "blog-section" in classes
        field = "source" if sources and tag == "a" else "heading" if section and tag == "h2" else ""
        # URL-containing legacy list text, publication names and audited editor headings
        # stay opaque to the word glossary. A complete plain label can be reviewed below.
        protected = protected or bool(field) or (sources and tag == "li") or (sources and "blog-image-disclosure" in classes)
        self.stack.append((tag, hidden or tag in _OPAQUE, sources, section, protected, field,
                           self.raw_offset() + len(self.get_starttag_text())))

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        for i in range(len(self.stack)-1, -1, -1):
            if self.stack[i][0] != tag:
                continue
            _, hidden, _, _, _, field, start = self.stack[i]
            native_field = self.native_scope[i]
            del self.native_scope[i:]
            del self.stack[i:]
            if field and not hidden:
                end = self.raw_offset()
                raw = self.raw[start:end]
                # Never edit a nested owner label, trailing notes, numbering spans or inline markup.
                if "<" not in raw:
                    value = html.unescape(raw)
                    if value in self.native.get(native_field, ()):
                        return
                    fixed = source_label(value) if field == "source" else section_heading(value)
                    if fixed != value:
                        self.edits.append((start, end, html.escape(fixed, quote=False)))
            return

    def handle_data(self, data):
        if not data.strip() or (self.stack and (self.stack[-1][1] or self.stack[-1][4])):
            return
        approved = self.native.get(self.native_scope[-1], ()) if self.native_scope else ()
        if approved:
            # Compare one complete text node including decoded entities, not a
            # substring or a case-folded token. Attribute bytes stay untouched.
            pos = self.raw_offset()
            start = self.raw.rfind(">", 0, pos) + 1
            end = self.raw.find("<", pos)
            text = html.unescape(self.raw[start:end if end != -1 else len(self.raw)])
            if text in approved or (self.native_scope[-1] == "cta" and text.removesuffix(" \u2192") in approved):
                return
        value = spanish_ui_text(data)
        if value != data:
            start = self.raw_offset()
            self.edits.append((start, start + len(data), html.escape(value, quote=False)))

    def result(self):
        pieces, prev = [], 0
        for start, end, replacement in self.edits:
            pieces.extend((self.raw[prev:start], replacement))
            prev = end
        return "".join(pieces) + self.raw[prev:]


def spanish_html_text(value: Any, native=None) -> str:
    raw = str(value or "")
    parser = _VisibleCopy(raw,native)
    parser.feed(raw)
    parser.close()
    return parser.result()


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


