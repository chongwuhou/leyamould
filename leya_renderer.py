"""Explicit public renderer facade for the LEYA MOULD site.

The state assembly and every page domain are named here once. Compatibility
modules are not part of this production import graph.
"""
from __future__ import annotations
from typing import Any
import leya_renderer_state as _state
from leya_runtime_context import RuntimeContext
from leya_renderer_api import RendererAPI, RendererOperation
from renderer_bootstrap import RendererSnapshot, exported_names, runtime_values, snapshot_from_state
from renderer_domains.context_binding import DomainBinding, bind_domains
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
_CANONICAL_BINDINGS = (
    DomainBinding("navigation", _navigation.configure),
    DomainBinding("media", _media.configure),
    DomainBinding("chrome", _chrome.configure),
    DomainBinding("cta", _cta.configure),
    DomainBinding("seo", _seo.configure),
    DomainBinding("home_page", _home.configure),
    DomainBinding("catalog_page", _catalog.configure),
    DomainBinding("company_pages", _company.configure),
    DomainBinding("media_pages", _media_pages.configure),
    DomainBinding("news_listing", _news_listing.configure),
    DomainBinding("article_page", _article.configure),
    DomainBinding("generic_page", _generic.configure),
    DomainBinding("release_renderer", _release.configure),
)
PUBLIC_RENDERER_MODULES = {
    "navigation": _navigation, "media": _media, "chrome": _chrome, "cta": _cta,
    "seo": _seo, "home": _home, "catalog": _catalog, "company": _company,
    "media_pages": _media_pages, "news_listing": _news_listing, "article": _article,
    "generic": _generic, "release": _release, "state": _state,
}
_RENDERER_API: RendererAPI | None = None
_RUNTIME_CONTEXT: RuntimeContext | None = None

# The operation registry is deliberately explicit: each public name points to
# one canonical domain function. It is the only compatibility table in this
# facade; page logic never lives here.
_RENDERER_OPERATIONS: dict[str, RendererOperation] = {
    "navigation_label": RendererOperation("navigation", _navigation.navigation_label),
    "product_navigation_items": RendererOperation("navigation", _navigation.product_navigation_items),
    "localized_override": RendererOperation("navigation", _navigation.localized_override),
    "product_slug_for_route": RendererOperation("navigation", _navigation.product_slug_for_route),
    "page_override_for": RendererOperation("navigation", _navigation.page_override_for),
    "effective_robots": RendererOperation("navigation", _navigation.effective_robots),
    "sitemap_enabled": RendererOperation("navigation", _navigation.sitemap_enabled),
    "canonical_route_from_localized": RendererOperation("navigation", _navigation.canonical_route_from_localized),
    "effective_banners": RendererOperation("navigation", _navigation.effective_banners),
    "esc": RendererOperation("navigation", _navigation.esc),
    "text": RendererOperation("navigation", _navigation.text),
    "data": RendererOperation("navigation", _navigation.data),
    "route_for": RendererOperation("navigation", _navigation.route_for),
    "local_link": RendererOperation("navigation", _navigation.local_link),
    "localized_href": RendererOperation("navigation", _navigation.localized_href),
    "catalog_text": RendererOperation("navigation", _navigation.catalog_text),
    "image": RendererOperation("navigation", _navigation.image),
    "spanish_sample_items": RendererOperation("media", _media.spanish_sample_items),
    "editorial_news_items": RendererOperation("media", _media.editorial_news_items),
    "render_template": RendererOperation("chrome", _chrome.render_template),
    "header": RendererOperation("chrome", _chrome.header),
    "footer": RendererOperation("chrome", _chrome.footer),
    "rail": RendererOperation("chrome", _chrome.rail),
    "shell": RendererOperation("chrome", _chrome.shell),
    "intro": RendererOperation("chrome", _chrome.intro),
    "section_heading": RendererOperation("chrome", _chrome.section_heading),
    "cap_series_card": RendererOperation("chrome", _chrome.cap_series_card),
    "_review_rows": RendererOperation("chrome", _chrome._review_rows),
    "shared_cta": RendererOperation("cta", _cta.shared_cta),
    "seo_page_title": RendererOperation("seo", _seo.seo_page_title),
    "_product_item_for_route": RendererOperation("seo", _seo._product_item_for_route),
    "_product_image_url": RendererOperation("seo", _seo._product_image_url),
    "_absolute_social_image": RendererOperation("seo", _seo._absolute_social_image),
    "_product_faq_pairs": RendererOperation("seo", _seo._product_faq_pairs),
    "_json_ld": RendererOperation("seo", _seo._json_ld),
    "head": RendererOperation("seo", _seo.head),
    "home": RendererOperation("site_pages", _home.home),
    "catalog_support_sections": RendererOperation("site_pages", _catalog.catalog_support_sections),
    "products_page": RendererOperation("site_pages", _catalog.products_page),
    "cap_product_page": RendererOperation("site_pages", _catalog.cap_product_page),
    "about_page": RendererOperation("site_pages", _company.about_page),
    "capabilities_page": RendererOperation("site_pages", _company.capabilities_page),
    "service_page": RendererOperation("site_pages", _company.service_page),
    "contact_page": RendererOperation("site_pages", _company.contact_page),
    "faq_page": RendererOperation("site_pages", _company.faq_page),
    "samples_page": RendererOperation("site_pages", _media_pages.samples_page),
    "video_card": RendererOperation("site_pages", _media_pages.video_card),
    "video_page": RendererOperation("site_pages", _media_pages.video_page),
    "catalog_video_section": RendererOperation("site_pages", _media_pages.catalog_video_section),
    "localized_item_text": RendererOperation("news", _news_listing.localized_item_text),
    "effective_news_items": RendererOperation("news", _news_listing.effective_news_items),
    "published_editorial_by_slug": RendererOperation("news", _news_listing.published_editorial_by_slug),
    "published_editorial_for_slug": RendererOperation("news", _news_listing.published_editorial_for_slug),
    "news_card": RendererOperation("news", _news_listing.news_card),
    "news_listing_page": RendererOperation("news", _news_listing.news_listing_page),
    "_editorial_route": RendererOperation("news", _news_listing._editorial_route),
    "rich_news_body": RendererOperation("news", _article.rich_news_body),
    "news_detail_page": RendererOperation("news", _article.news_detail_page),
    "simple_page": RendererOperation("generic_page", _generic.simple_page),
    "write": RendererOperation("release", _release.write),
    "add_alias_page": RendererOperation("release", _release.add_alias_page),
    "generate": RendererOperation("release", _release.generate),
    "structured_page_copy": RendererOperation("state", _state.structured_page_copy),
    "structured_page_value": RendererOperation("state", _state.structured_page_value),
    "structured_section": RendererOperation("state", _state.structured_section),
    "structured_section_items": RendererOperation("state", _state.structured_section_items),
}

def _operation_callable(name: str):
    """Return one stable compatibility callable for a named operation."""
    operation = _RENDERER_OPERATIONS[name]
    def call(*args, **kwargs):
        _ensure_runtime_context()
        assert _RENDERER_API is not None
        return _RENDERER_API.call(operation, *args, **kwargs)
    call.__name__ = name
    call.__qualname__ = name
    return call

def _context_values() -> dict[str, Any]:
    return runtime_values(_state, _RENDERER_OPERATIONS, _operation_callable)

def _ensure_runtime_context() -> RuntimeContext:
    global _RUNTIME_CONTEXT, _RENDERER_API
    if _RUNTIME_CONTEXT is None:
        _RUNTIME_CONTEXT = RuntimeContext.from_state(_context_values(), snapshot=RENDERER_SNAPSHOT)
        bind_domains(_RUNTIME_CONTEXT, *_CANONICAL_BINDINGS)
        _RENDERER_API = RendererAPI(_RUNTIME_CONTEXT, PUBLIC_RENDERER_MODULES)
    return _RUNTIME_CONTEXT

def generate(*args, **kwargs):
    return _operation_callable("generate")(*args, **kwargs)

def render_template(*args, **kwargs):
    return _operation_callable("render_template")(*args, **kwargs)

# Stable explicit aliases used by the release builder and semantic tests.
navigation_label = _operation_callable("navigation_label")
product_navigation_items = _operation_callable("product_navigation_items")
localized_override = _operation_callable("localized_override")
product_slug_for_route = _operation_callable("product_slug_for_route")
page_override_for = _operation_callable("page_override_for")
effective_robots = _operation_callable("effective_robots")
sitemap_enabled = _operation_callable("sitemap_enabled")
canonical_route_from_localized = _operation_callable("canonical_route_from_localized")
effective_banners = _operation_callable("effective_banners")
esc = _operation_callable("esc")
text = _operation_callable("text")
data = _operation_callable("data")
route_for = _operation_callable("route_for")
local_link = _operation_callable("local_link")
localized_href = _operation_callable("localized_href")
catalog_text = _operation_callable("catalog_text")
image = _operation_callable("image")
seo_page_title = _operation_callable("seo_page_title")
spanish_sample_items = _operation_callable("spanish_sample_items")
editorial_news_items = _operation_callable("editorial_news_items")
header = _operation_callable("header")
footer = _operation_callable("footer")
rail = _operation_callable("rail")
shell = _operation_callable("shell")
intro = _operation_callable("intro")
section_heading = _operation_callable("section_heading")
cap_series_card = _operation_callable("cap_series_card")
shared_cta = _operation_callable("shared_cta")
_review_rows = _operation_callable("_review_rows")
_product_item_for_route = _operation_callable("_product_item_for_route")
_product_image_url = _operation_callable("_product_image_url")
_absolute_social_image = _operation_callable("_absolute_social_image")
_product_faq_pairs = _operation_callable("_product_faq_pairs")
_json_ld = _operation_callable("_json_ld")
head = _operation_callable("head")
home = _operation_callable("home")
catalog_support_sections = _operation_callable("catalog_support_sections")
about_page = _operation_callable("about_page")
capabilities_page = _operation_callable("capabilities_page")
service_page = _operation_callable("service_page")
contact_page = _operation_callable("contact_page")
faq_page = _operation_callable("faq_page")
samples_page = _operation_callable("samples_page")
video_card = _operation_callable("video_card")
video_page = _operation_callable("video_page")
catalog_video_section = _operation_callable("catalog_video_section")
products_page = _operation_callable("products_page")
cap_product_page = _operation_callable("cap_product_page")
localized_item_text = _operation_callable("localized_item_text")
effective_news_items = _operation_callable("effective_news_items")
published_editorial_by_slug = _operation_callable("published_editorial_by_slug")
published_editorial_for_slug = _operation_callable("published_editorial_for_slug")
news_card = _operation_callable("news_card")
news_listing_page = _operation_callable("news_listing_page")
_editorial_route = _operation_callable("_editorial_route")
rich_news_body = _operation_callable("rich_news_body")
news_detail_page = _operation_callable("news_detail_page")
simple_page = _operation_callable("simple_page")
write = _operation_callable("write")
add_alias_page = _operation_callable("add_alias_page")
structured_page_copy = _operation_callable("structured_page_copy")
structured_page_value = _operation_callable("structured_page_value")
structured_section = _operation_callable("structured_section")
structured_section_items = _operation_callable("structured_section_items")

__all__ = ["CATALOG", "CONTENT_POLICY", "ES_SEO", "HMOULD_MODELS", "RendererSnapshot", "RENDERER_SNAPSHOT", "RENDERER_STATE", "generate", "render_template"]
