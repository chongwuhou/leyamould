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
from leya_renderer_api import RendererAPI, RendererOperation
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
def _operations() -> dict[str, RendererOperation]:
    """Resolve the stable public surface once; no string dispatch at call time."""
    shared = _renderer_chrome_domain
    pages = _site_pages
    products = _product_pages
    news = _news
    generic = _generic_page
    release = _release
    state = _state_domain
    return {
        name: RendererOperation(domain, getattr(module, name))
        for domain, module, names in (
            ("shared", shared, ("navigation_label", "product_navigation_items", "localized_override", "product_slug_for_route", "page_override_for", "effective_robots", "sitemap_enabled", "canonical_route_from_localized", "effective_banners", "esc", "text", "data", "route_for", "local_link", "localized_href", "catalog_text", "image", "seo_page_title", "render_template", "spanish_sample_items", "editorial_news_items", "header", "footer", "_product_item_for_route", "_product_image_url", "_absolute_social_image", "_product_faq_pairs", "_json_ld", "head", "rail", "shell", "intro", "section_heading", "cap_series_card", "shared_cta", "_review_rows")),
            ("site_pages", pages, ("home", "catalog_support_sections", "about_page", "capabilities_page", "service_page", "contact_page", "faq_page", "samples_page", "video_card", "video_page", "catalog_video_section")),
            ("product_pages", products, ("products_page", "cap_product_page")),
            ("news", news, ("localized_item_text", "effective_news_items", "published_editorial_by_slug", "published_editorial_for_slug", "news_card", "news_listing_page", "_editorial_route", "rich_news_body", "news_detail_page")),
            ("generic_page", generic, ("simple_page",)),
            ("release", release, ("write", "add_alias_page", "generate")),
            ("state", state, ("structured_page_copy", "structured_page_value", "structured_section", "structured_section_items")),
        )
        for name in names
    }


_PUBLIC_OPERATIONS = _operations()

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
    for name in _PUBLIC_OPERATIONS:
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
    operation = _PUBLIC_OPERATIONS[name]
    def call(*args, **kwargs):
        _ensure_runtime_context()
        assert _RENDERER_API is not None
        return _RENDERER_API.call(operation, *args, **kwargs)
    call.__name__ = name
    call.__qualname__ = name
    return call

def __getattr__(name: str):
    if name in _STATE_EXPORTS:
        return getattr(_state, name)
    if name in _PUBLIC_OPERATIONS:
        return _public(name)
    raise AttributeError(name)

__all__ = ["RendererState", "RENDERER_STATE", *_STATE_EXPORTS, *_PUBLIC_OPERATIONS]


