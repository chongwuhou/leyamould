"""Compatibility-only renderer operation registry.

The registry preserves historical public operation names while keeping the
production facade focused on composition and stable entry points.  Page logic
belongs to the canonical renderer domains; add new operations only when a
legacy caller or the release builder requires the name.
"""
from __future__ import annotations

from renderer_operations import RendererOperation
from renderer_domains import (
    navigation as _navigation,
    media as _media,
    chrome as _chrome,
    cta as _cta,
    seo as _seo,
    home_page as _home,
    catalog_page as _catalog,
    company_pages as _company,
    media_pages as _media_pages,
    news_listing as _news_listing,
    article_page as _article,
    generic_page as _generic,
    release_renderer as _release,
)


def _state_operation(name: str) -> RendererOperation:
    """Resolve one historical state helper only when that operation is called."""
    def call(*args, **kwargs):
        import leya_renderer_state as compat_state
        return getattr(compat_state, name)(*args, **kwargs)

    call.__name__ = name
    call.__qualname__ = name
    return RendererOperation("state", call)


def build_operation_registry() -> dict[str, RendererOperation]:
    """Return the stable historical operation-name registry."""
    return {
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
        "structured_page_copy": _state_operation("structured_page_copy"),
        "structured_page_value": _state_operation("structured_page_value"),
        "structured_section": _state_operation("structured_section"),
        "structured_section_items": _state_operation("structured_section_items"),
    }


__all__ = ["build_operation_registry"]
