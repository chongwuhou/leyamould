"""Explicit public renderer facade for the LEYA MOULD site.

The state assembly and every page domain are named here once. Compatibility
modules are not part of this production import graph.
"""
from __future__ import annotations
from typing import Any
import renderer_state_assembly as _state
from leya_runtime_context import RuntimeContext
from leya_renderer_api import RendererAPI, RendererOperation
from renderer_bootstrap import RendererSnapshot, exported_names, runtime_values, snapshot_from_state
from renderer_domains import (
    navigation as _navigation, media as _media, chrome as _chrome, cta as _cta, seo as _seo,
    home_page as _home, catalog_page as _catalog, company_pages as _company, media_pages as _media_pages,
    news_listing as _news_listing, article_page as _article, generic_page as _generic,
    release_renderer as _release,
)
CONTENT_POLICY = _state.CONTENT_POLICY
_STATE_FIELDS: tuple[str, ...] = exported_names(_state)
RENDERER_SNAPSHOT: RendererSnapshot = snapshot_from_state(_state, _STATE_FIELDS)
RENDERER_STATE = RENDERER_SNAPSHOT
CATALOG = _state.CATALOG
ES_SEO = _state.ES_SEO
HMOULD_MODELS = _state.HMOULD_MODELS
_CANONICAL_MODULES = (
    _navigation, _media, _chrome, _cta, _seo, _home, _catalog,
    _company, _media_pages, _news_listing, _article, _generic, _release,
)
PUBLIC_RENDERER_MODULES = {
    "navigation": _navigation, "media": _media, "chrome": _chrome, "cta": _cta,
    "seo": _seo, "home": _home, "catalog": _catalog, "company": _company,
    "media_pages": _media_pages, "news_listing": _news_listing, "article": _article,
    "generic": _generic, "release": _release, "state": _state,
}
_RENDERER_API: RendererAPI | None = None
_RUNTIME_CONTEXT: RuntimeContext | None = None

def _operations() -> dict[str, RendererOperation]:
    """Build the explicit operation table from canonical domain modules."""
    groups = (
        ("navigation", _navigation, ("navigation_label", "product_navigation_items", "localized_override", "product_slug_for_route", "page_override_for", "effective_robots", "sitemap_enabled", "canonical_route_from_localized", "effective_banners", "esc", "text", "data", "route_for", "local_link", "localized_href", "catalog_text", "image")),
        ("media", _media, ("spanish_sample_items", "editorial_news_items")),
        ("chrome", _chrome, ("render_template", "header", "footer", "rail", "shell", "intro", "section_heading", "cap_series_card", "_review_rows")),
        ("cta", _cta, ("shared_cta",)),
        ("seo", _seo, ("seo_page_title", "_product_item_for_route", "_product_image_url", "_absolute_social_image", "_product_faq_pairs", "_json_ld", "head")),
        ("site_pages", _home, ("home",)),
        ("site_pages", _catalog, ("catalog_support_sections", "products_page", "cap_product_page")),
        ("site_pages", _company, ("about_page", "capabilities_page", "service_page", "contact_page", "faq_page")),
        ("site_pages", _media_pages, ("samples_page", "video_card", "video_page", "catalog_video_section")),
        ("news", _news_listing, ("localized_item_text", "effective_news_items", "published_editorial_by_slug", "published_editorial_for_slug", "news_card", "news_listing_page", "_editorial_route")),
        ("news", _article, ("rich_news_body", "news_detail_page")),
        ("generic_page", _generic, ("simple_page",)),
        ("release", _release, ("write", "add_alias_page", "generate")),
        ("state", _state, ("structured_page_copy", "structured_page_value", "structured_section", "structured_section_items")),
    )
    return {
        name: RendererOperation(domain, getattr(module, name))
        for domain, module, names in groups
        for name in names
    }

_RENDERER_OPERATIONS = _operations()

def _context_values() -> dict[str, Any]:
    return runtime_values(_state, _RENDERER_OPERATIONS, _public)

def _ensure_runtime_context() -> RuntimeContext:
    global _RUNTIME_CONTEXT, _RENDERER_API
    if _RUNTIME_CONTEXT is None:
        _RUNTIME_CONTEXT = RuntimeContext.from_state(_context_values())
        _RUNTIME_CONTEXT.bind(*_CANONICAL_MODULES)
        _RENDERER_API = RendererAPI(_RUNTIME_CONTEXT, PUBLIC_RENDERER_MODULES)
    return _RUNTIME_CONTEXT

def _public(name: str):
    operation = _RENDERER_OPERATIONS[name]
    def call(*args, **kwargs):
        _ensure_runtime_context()
        assert _RENDERER_API is not None
        return _RENDERER_API.call(operation, *args, **kwargs)
    call.__name__ = name
    call.__qualname__ = name
    return call

def generate(*args, **kwargs):
    return _public("generate")(*args, **kwargs)

def render_template(*args, **kwargs):
    return _public("render_template")(*args, **kwargs)

# Stable explicit aliases used by the release builder and semantic tests.
navigation_label = _public("navigation_label")
product_navigation_items = _public("product_navigation_items")
localized_override = _public("localized_override")
product_slug_for_route = _public("product_slug_for_route")
page_override_for = _public("page_override_for")
effective_robots = _public("effective_robots")
sitemap_enabled = _public("sitemap_enabled")
canonical_route_from_localized = _public("canonical_route_from_localized")
effective_banners = _public("effective_banners")
esc = _public("esc")
text = _public("text")
data = _public("data")
route_for = _public("route_for")
local_link = _public("local_link")
localized_href = _public("localized_href")
catalog_text = _public("catalog_text")
image = _public("image")
seo_page_title = _public("seo_page_title")
spanish_sample_items = _public("spanish_sample_items")
editorial_news_items = _public("editorial_news_items")
header = _public("header")
footer = _public("footer")
rail = _public("rail")
shell = _public("shell")
intro = _public("intro")
section_heading = _public("section_heading")
cap_series_card = _public("cap_series_card")
shared_cta = _public("shared_cta")
_review_rows = _public("_review_rows")
_product_item_for_route = _public("_product_item_for_route")
_product_image_url = _public("_product_image_url")
_absolute_social_image = _public("_absolute_social_image")
_product_faq_pairs = _public("_product_faq_pairs")
_json_ld = _public("_json_ld")
head = _public("head")
home = _public("home")
catalog_support_sections = _public("catalog_support_sections")
about_page = _public("about_page")
capabilities_page = _public("capabilities_page")
service_page = _public("service_page")
contact_page = _public("contact_page")
faq_page = _public("faq_page")
samples_page = _public("samples_page")
video_card = _public("video_card")
video_page = _public("video_page")
catalog_video_section = _public("catalog_video_section")
products_page = _public("products_page")
cap_product_page = _public("cap_product_page")
localized_item_text = _public("localized_item_text")
effective_news_items = _public("effective_news_items")
published_editorial_by_slug = _public("published_editorial_by_slug")
published_editorial_for_slug = _public("published_editorial_for_slug")
news_card = _public("news_card")
news_listing_page = _public("news_listing_page")
_editorial_route = _public("_editorial_route")
rich_news_body = _public("rich_news_body")
news_detail_page = _public("news_detail_page")
simple_page = _public("simple_page")
write = _public("write")
add_alias_page = _public("add_alias_page")
structured_page_copy = _public("structured_page_copy")
structured_page_value = _public("structured_page_value")
structured_section = _public("structured_section")
structured_section_items = _public("structured_section_items")

__all__ = ["CATALOG", "CONTENT_POLICY", "ES_SEO", "HMOULD_MODELS", "RendererSnapshot", "RENDERER_SNAPSHOT", "RENDERER_STATE", "generate", "render_template"]
