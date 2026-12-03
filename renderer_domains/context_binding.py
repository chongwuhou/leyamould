"""Shared explicit dependency binding for renderer domains."""
from __future__ import annotations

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

def bind_context(namespace, context) -> None:
    state = context.state
    for name in _CONTEXT_NAMES:
        namespace[name] = getattr(state, name)


