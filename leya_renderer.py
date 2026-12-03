"""Thin public renderer facade.

State/source loading lives in :mod:`leya_renderer_state`; page domains are
semantic modules under :mod:`renderer_domains`. The ``legacy`` tree is
compatibility-only. This file owns only explicit dispatch and the stable
import surface used by the release builder.
"""
from __future__ import annotations

from typing import Any

import leya_renderer_state as _state
from content_source_policy import ContentSourcePolicy
from leya_runtime_context import RuntimeContext
from leya_renderer_api import RendererAPI
from renderer_domains import (
    site_chrome as _renderer_chrome_domain,
    site_pages as _renderer_site_pages_domain,
    news as _renderer_news_domain,
    release as _renderer_release_domain,
)
import leya_renderer_site_pages as _site_pages
import leya_renderer_product_pages as _product_pages
import leya_renderer_news as _news
import leya_renderer_generic_page as _generic_page
import leya_renderer_chrome as _chrome
import leya_renderer_seo as _seo
import leya_renderer_locale as _locale
import leya_renderer_state as _state_domain
import leya_renderer_release as _release

CONTENT_POLICY = _state.CONTENT_POLICY
_STATE_EXPORTS: tuple[str, ...] = tuple(_state.__all__)


class RendererState:
    """Explicit read-only view of the state domain's public exports."""

    __slots__ = ("_module",)

    def __init__(self, module: Any):
        self._module = module

    def __getattr__(self, name: str) -> Any:
        if name not in _STATE_EXPORTS:
            raise AttributeError(name)
        return getattr(self._module, name)


RENDERER_STATE = RendererState(_state)
PUBLIC_RENDERER_MODULES = {
    "shared": _renderer_chrome_domain,
    "site_pages": _site_pages,
    "product_pages": _product_pages,
    "news": _news,
    "generic_page": _generic_page,
    "chrome": _chrome,
    "seo": _seo,
    "locale": _locale,
    "state": _state_domain,
    "release": _release,
}
_RENDERER_API: RendererAPI | None = None
_RUNTIME_CONTEXT: RuntimeContext | None = None

# Names are intentionally explicit. New public operations must be added here
# and assigned to a semantic domain; no state namespace copying or dynamic
# globals injection is allowed in the production facade.
_PUBLIC_DISPATCH = {
    "navigation_label": ("shared", "navigation_label"),
    "product_navigation_items": ("shared", "product_navigation_items"),
    "localized_override": ("shared", "localized_override"),
    "product_slug_for_route": ("shared", "product_slug_for_route"),
    "page_override_for": ("shared", "page_override_for"),
    "effective_robots": ("shared", "effective_robots"),
    "sitemap_enabled": ("shared", "sitemap_enabled"),
    "canonical_route_from_localized": ("shared", "canonical_route_from_localized"),
    "effective_banners": ("shared", "effective_banners"),
    "esc": ("shared", "esc"),
    "text": ("shared", "text"),
    "data": ("shared", "data"),
    "route_for": ("shared", "route_for"),
    "local_link": ("shared", "local_link"),
    "localized_href": ("shared", "localized_href"),
    "catalog_text": ("shared", "catalog_text"),
    "image": ("shared", "image"),
    "seo_page_title": ("shared", "seo_page_title"),
    "render_template": ("shared", "render_template"),
    "spanish_sample_items": ("shared", "spanish_sample_items"),
    "editorial_news_items": ("shared", "editorial_news_items"),
    "header": ("shared", "header"),
    "footer": ("shared", "footer"),
    "_product_item_for_route": ("shared", "_product_item_for_route"),
    "_product_image_url": ("shared", "_product_image_url"),
    "_absolute_social_image": ("shared", "_absolute_social_image"),
    "_product_faq_pairs": ("shared", "_product_faq_pairs"),
    "_json_ld": ("shared", "_json_ld"),
    "head": ("shared", "head"),
    "rail": ("shared", "rail"),
    "shell": ("shared", "shell"),
    "intro": ("shared", "intro"),
    "section_heading": ("shared", "section_heading"),
    "cap_series_card": ("shared", "cap_series_card"),
    "shared_cta": ("shared", "shared_cta"),
    "_review_rows": ("shared", "_review_rows"),
    "home": ("site_pages", "home"),
    "catalog_support_sections": ("site_pages", "catalog_support_sections"),
    "about_page": ("site_pages", "about_page"),
    "capabilities_page": ("site_pages", "capabilities_page"),
    "service_page": ("site_pages", "service_page"),
    "contact_page": ("site_pages", "contact_page"),
    "faq_page": ("site_pages", "faq_page"),
    "samples_page": ("site_pages", "samples_page"),
    "video_card": ("site_pages", "video_card"),
    "video_page": ("site_pages", "video_page"),
    "catalog_video_section": ("site_pages", "catalog_video_section"),
    "products_page": ("product_pages", "products_page"),
    "cap_product_page": ("product_pages", "cap_product_page"),
    "localized_item_text": ("news", "localized_item_text"),
    "effective_news_items": ("news", "effective_news_items"),
    "published_editorial_by_slug": ("news", "published_editorial_by_slug"),
    "published_editorial_for_slug": ("news", "published_editorial_for_slug"),
    "news_card": ("news", "news_card"),
    "news_listing_page": ("news", "news_listing_page"),
    "_editorial_route": ("news", "_editorial_route"),
    "rich_news_body": ("news", "rich_news_body"),
    "news_detail_page": ("news", "news_detail_page"),
    "simple_page": ("generic_page", "simple_page"),
    "write": ("release", "write"),
    "add_alias_page": ("release", "add_alias_page"),
    "generate": ("release", "generate"),
    "structured_page_copy": ("state", "structured_page_copy"),
    "structured_page_value": ("state", "structured_page_value"),
    "structured_section": ("state", "structured_section"),
    "structured_section_items": ("state", "structured_section_items"),
}

_STATE_CONTEXT_NAMES = (
    "ROOT", "CONFIG", "ORIGIN", "INDEXING_APPROVED", "OUTPUT", "CATALOG",
    "MODEL_DATA", "STATIC_HMOULD_MODELS", "EDITORIAL_DATA", "EDITORIAL_BY_SLUG",
    "PRODUCT_CONTENT_DRAFT", "NEWS_VISUAL_GATE", "NEWS_SOURCE_REGISTRY",
    "LEGACY_MEDIA_MANIFEST", "LEGACY_MEDIA_MAP", "SNAPSHOT", "ABOUT_MEDIA",
    "STATE", "HMOULD_MODELS", "MODEL_REFERENCE_SOURCE", "BRAND_CONFIG",
    "CONTACT_CONFIG", "NAVIGATION", "COMMON_COPY", "PAGE_COPY", "PAGE_OVERRIDES",
    "PRODUCT_SEO_OVERRIDES", "PRODUCT_FALLBACK_SEO", "CANONICAL_ALIASES",
    "BRAND_DISPLAY", "BRAND_LEGAL", "ADDRESS", "EMAIL", "WHATSAPP", "WA_URL",
    "TEXT", "ES_SEO", "ES_COMMON_COPY", "ES_SHARED_CTA", "TRANSLATION_OVERRIDES",
    "CAP_MOULD_ORDER", "CAP_MOULD_SERIES", "SHARED_CTA_COPY", "VIDEO_SEED",
    "LOCALES", "LOGO_SRC", "LOGO_ALT", "CONTENT_POLICY",
    "AUXILIARY_MACHINES", "MACHINE_NEWS_ITEMS", "NEWS_ITEMS", "SAMPLE_ITEMS",
    "SAMPLE_ITEMS_ES", "LEGACY_ALIASES", "PRODUCT_FAMILIES",
    "PRODUCT_ROUTE_BY_SLUG", "PRODUCT_SLUG_BY_ROUTE", "BANNER_CONFIG", "BODY_OVERRIDES",
)

_STATE_FUNCTION_NAMES = (
    "legacy_media_url", "migrate_legacy_media_urls", "migrate_legacy_route_urls",
    "article_visual_status", "article_source_links",
    "structured_page_copy", "structured_page_value", "structured_section",
    "structured_section_items", "topbar_icon", "_brand_contact",
    "build_json_ld",
    "render_category_page", "render_model_reference_section",
    "spanish_ui_text", "spanish_ui_copy", "spanish_editorial_copy",
    "spanish_html_text", "spanish_model_text", "spanish_model_description",
)

def _context_values() -> dict[str, Any]:
    values: dict[str, Any] = {}
    for name in _STATE_CONTEXT_NAMES:
        if hasattr(_state, name):
            values[name] = getattr(_state, name)
    for name in _STATE_FUNCTION_NAMES:
        if hasattr(_state, name):
            values[name] = getattr(_state, name)
    for name in _PUBLIC_DISPATCH:
        values[name] = _public(name)
    return values

def _ensure_runtime_context() -> RuntimeContext:
    global _RUNTIME_CONTEXT, _RENDERER_API
    if _RUNTIME_CONTEXT is None:
        _RUNTIME_CONTEXT = RuntimeContext.from_state(_context_values())
        _RUNTIME_CONTEXT.bind(
            _renderer_chrome_domain,
            _renderer_site_pages_domain,
            _renderer_news_domain,
            _renderer_release_domain,
            _site_pages,
            _product_pages,
            _news,
            _generic_page,
            _chrome,
            _seo,
            _locale,
        )
        _RENDERER_API = RendererAPI(_RUNTIME_CONTEXT, PUBLIC_RENDERER_MODULES)
    return _RUNTIME_CONTEXT

def _public(name: str):
    domain, operation = _PUBLIC_DISPATCH[name]
    def call(*args, **kwargs):
        _ensure_runtime_context()
        assert _RENDERER_API is not None
        return _RENDERER_API.call(domain, operation, *args, **kwargs)
    call.__name__ = name
    call.__qualname__ = name
    return call

def __getattr__(name: str):
    if name in _STATE_EXPORTS:
        return getattr(_state, name)
    if name in _PUBLIC_DISPATCH:
        return _public(name)
    raise AttributeError(name)

__all__ = ["RendererState", "RENDERER_STATE", *_STATE_EXPORTS, *_PUBLIC_DISPATCH]


