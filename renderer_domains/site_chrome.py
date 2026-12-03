"""Compatibility facade for the canonical shared renderer domains.

The implementation is split by responsibility:
* navigation: route, locale and catalogue helpers
* media: sample/editorial media registries
* chrome: header, footer, banner and shell composition
* cta: shared conversion blocks
* seo: metadata and structured data

This module preserves the historical import surface used by the build while
making each domain discoverable and independently testable.
"""
from __future__ import annotations

from . import navigation as _navigation
from . import media as _media
from . import chrome as _chrome
from . import cta as _cta
from . import seo as _seo

from .navigation import (
    navigation_label, product_navigation_items, localized_override,
    product_slug_for_route, page_override_for, effective_robots,
    sitemap_enabled, canonical_route_from_localized, effective_banners,
    esc, text, data, route_for, local_link, localized_href, catalog_text,
    image,
)
from .media import spanish_sample_items, editorial_news_items
from .chrome import (
    render_template, header, footer, rail, shell, intro, section_heading,
    cap_series_card, _review_rows,
)
from .cta import shared_cta
from .seo import (
    seo_page_title, _product_item_for_route, _product_image_url,
    _absolute_social_image, _product_faq_pairs, _json_ld, head,
)

def configure(context) -> None:
    """Bind one explicit runtime context to every shared renderer domain."""
    _navigation.configure(context)
    _media.configure(context)
    _chrome.configure(context)
    _cta.configure(context)
    _seo.configure(context)

def set_context(context) -> None:
    """Historical alias; new runtime binding uses :func:`configure`."""
    configure(context)

__all__ = [
    "navigation_label", "product_navigation_items", "localized_override",
    "product_slug_for_route", "page_override_for", "effective_robots",
    "sitemap_enabled", "canonical_route_from_localized", "effective_banners",
    "esc", "text", "data", "route_for", "local_link", "localized_href",
    "catalog_text", "image", "spanish_sample_items", "editorial_news_items",
    "render_template", "header", "footer", "rail", "shell", "intro",
    "section_heading", "cap_series_card", "_review_rows", "shared_cta",
    "seo_page_title", "_product_item_for_route", "_product_image_url",
    "_absolute_social_image", "_product_faq_pairs", "_json_ld", "head",
    "configure", "set_context",
]

