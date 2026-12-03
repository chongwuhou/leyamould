"""Typed dependency hand-off for renderer domains.

The old implementation accepted a module namespace mapping and copied
state values into it.  That made the true dependency surface invisible and
allowed unrelated names to leak between domains.  Domains now ask for a
read-only state view and assign only their declared dependencies explicitly.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from leya_runtime_context import RenderContext, RendererStateView

_CONTEXT_NAMES = [
    "ADDRESS",
    "BANNER_CONFIG",
    "BRAND_CONFIG",
    "BRAND_DISPLAY",
    "BRAND_LEGAL",
    "CANONICAL_ALIASES",
    "CAP_MOULD_SERIES",
    "CATALOG",
    "COMMON_COPY",
    "CONFIG",
    "CONTENT_POLICY",
    "EDITORIAL_BY_SLUG",
    "EDITORIAL_DATA",
    "EMAIL",
    "ES_SEO",
    "INDEXING_APPROVED",
    "LEGACY_MEDIA_MAP",
    "LOCALES",
    "LOGO_ALT",
    "LOGO_SRC",
    "NAVIGATION",
    "ORIGIN",
    "PAGE_OVERRIDES",
    "PRODUCT_FALLBACK_SEO",
    "PRODUCT_SEO_OVERRIDES",
    "PRODUCT_SLUG_BY_ROUTE",
    "ROOT",
    "SAMPLE_ITEMS",
    "SAMPLE_ITEMS_ES",
    "SHARED_CTA_COPY",
    "STATE",
    "TEXT",
    "TRANSLATION_OVERRIDES",
    "WA_URL",
    "WHATSAPP",
    "_brand_contact",
    "article_visual_status",
    "build_json_ld",
    "effective_news_items",
    "legacy_media_url",
    "published_editorial_for_slug",
    "spanish_ui_text",
    "structured_page_value",
    "topbar_icon"
]

@dataclass(frozen=True, slots=True)
class DomainBindings:
    """Read-only state view used by one renderer domain."""

    state: RendererStateView

    def __getattr__(self, name: str) -> Any:
        return getattr(self.state, name)


def bind_context(context: RenderContext) -> DomainBindings:
    """Validate and return explicit bindings; never mutate a module namespace."""
    if not isinstance(context, RenderContext):
        raise TypeError("renderer domains require a RenderContext")
    return DomainBindings(context.state)


__all__ = ["DomainBindings", "bind_context"]



