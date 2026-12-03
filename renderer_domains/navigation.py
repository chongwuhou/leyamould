"""Canonical navigation/chrome facade.

Route policy, locale copy and banner policy are kept in dedicated domains. This
module preserves the stable import surface used by the renderer and build.
"""
from __future__ import annotations

from .context_binding import bind_context
from . import navigation_locale as _locale
from . import navigation_routes as _routes
from . import navigation_banners as _banners
from .navigation_locale import (
    navigation_label, product_navigation_items, esc, text, data, route_for,
    local_link, localized_href, catalog_text, image,
)
from .navigation_routes import (
    localized_override, product_slug_for_route, page_override_for,
    effective_robots, sitemap_enabled, canonical_route_from_localized,
)
from .navigation_banners import effective_banners

def configure(context) -> None:
    """Bind one explicit context across the navigation subdomains."""
    bindings = bind_context(context)
    _locale.configure(bindings)
    _routes.configure(bindings)
    _banners.configure(bindings)

__all__ = [
    "navigation_label", "product_navigation_items", "localized_override",
    "product_slug_for_route", "page_override_for", "effective_robots",
    "sitemap_enabled", "canonical_route_from_localized", "effective_banners",
    "esc", "text", "data", "route_for", "local_link", "localized_href",
    "catalog_text", "image", "configure",
]


