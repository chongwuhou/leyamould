"""Explicit public renderer facade for the LEYA MOULD site.

The state assembly and every page domain are named here once. Compatibility
modules are not part of this production import graph.
"""
from __future__ import annotations
from typing import Any
import leya_renderer_state as _state
from leya_runtime_context import RenderContext
from renderer_bootstrap import RendererSnapshot, assemble_context, exported_names, snapshot_from_state
from renderer_domains.context_binding import DomainBinding, bind_domains
from renderer_domains.compat.operation_facade import build_operation_callers
from renderer_domains import (
    navigation as _navigation, media as _media, chrome as _chrome, cta as _cta, seo as _seo,
    home_page as _home, catalog_page as _catalog, company_pages as _company, media_pages as _media_pages,
    news_listing as _news_listing, article_page as _article, generic_page as _generic,
    release_renderer as _release,
)
_STATE_EXPORTS = frozenset({"CONTENT_POLICY", "CATALOG", "ES_SEO", "HMOULD_MODELS", "RENDERER_SNAPSHOT", "RENDERER_STATE"})
_STATE_FIELDS: tuple[str, ...] | None = None
_RENDERER_SNAPSHOT: RendererSnapshot | None = None
_CANONICAL_BINDINGS = (
    DomainBinding("navigation", _navigation.bind),
    DomainBinding("media", _media.bind),
    DomainBinding("chrome", _chrome.bind),
    DomainBinding("cta", _cta.bind),
    DomainBinding("seo", _seo.bind),
    DomainBinding("home_page", _home.bind),
    DomainBinding("catalog_page", _catalog.bind),
    DomainBinding("company_pages", _company.bind),
    DomainBinding("media_pages", _media_pages.bind),
    DomainBinding("news_listing", _news_listing.bind),
    DomainBinding("article_page", _article.bind),
    DomainBinding("generic_page", _generic.bind),
    DomainBinding("release_renderer", _release.bind),
)
PUBLIC_RENDERER_MODULES = {
    "navigation": _navigation, "media": _media, "chrome": _chrome, "cta": _cta,
    "seo": _seo, "home": _home, "catalog": _catalog, "company": _company,
    "media_pages": _media_pages, "news_listing": _news_listing, "article": _article,
    "generic": _generic, "release": _release, "state": _state,
}
_RUNTIME_CONTEXT: RenderContext | None = None

_RENDERER_OPERATIONS = {}\n_COMPAT_OPERATION_CALLER = None\n\n\ndef _operation_callable(name: str):\n    """Return one stable compatibility callable for a named operation."""\n    if _COMPAT_OPERATION_CALLER is None:\n        raise RuntimeError("renderer operation facade is not initialized")\n    return _COMPAT_OPERATION_CALLER(name)\n\ndef _load_renderer_snapshot() -> RendererSnapshot:
    """Load reviewed state only at the explicit renderer composition boundary."""
    global _STATE_FIELDS, _RENDERER_SNAPSHOT
    if _RENDERER_SNAPSHOT is None:
        _STATE_FIELDS = exported_names(_state)
        _RENDERER_SNAPSHOT = snapshot_from_state(_state, _STATE_FIELDS)
    return _RENDERER_SNAPSHOT


def _ensure_runtime_context() -> RenderContext:
    global _RUNTIME_CONTEXT
    if _RUNTIME_CONTEXT is None:
        _RUNTIME_CONTEXT = assemble_context(
            _state,
            _RENDERER_OPERATIONS,
            _operation_callable,
            snapshot=_load_renderer_snapshot(),
        )
        bind_domains(_RUNTIME_CONTEXT, *_CANONICAL_BINDINGS)
    return _RUNTIME_CONTEXT


# The historical operation table lives in the compatibility module; only the\n# stable callable adapter remains visible in this production facade.\n_RENDERER_OPERATIONS, _COMPAT_OPERATION_CALLER = build_operation_callers(_ensure_runtime_context)\n\n\ndef __getattr__(name: str):
    """Resolve historical state exports only when a caller asks for them."""
    if name in _STATE_EXPORTS:
        snapshot = _load_renderer_snapshot()
        if name in {"RENDERER_SNAPSHOT", "RENDERER_STATE"}:
            return snapshot
        value = getattr(_state, name)
        globals()[name] = value
        return value
    raise AttributeError(name)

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
