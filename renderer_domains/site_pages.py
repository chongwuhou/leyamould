"""Compatibility facade for split site-page domains.

Canonical implementations live in home_page, catalog_page, company_pages and
media_pages. This module preserves the historical import surface and remains
the production site-page entrypoint watched by the release workflow.
"""
from __future__ import annotations
from . import home_page as _home
from . import catalog_page as _catalog
from . import company_pages as _company
from . import media_pages as _media
from .home_page import home
from .catalog_page import catalog_support_sections, products_page, cap_product_page
from .company_pages import about_page, capabilities_page, service_page, contact_page, faq_page
from .media_pages import samples_page, video_card, video_page, catalog_video_section


def configure(context) -> None:
    _home.configure(context)
    _catalog.configure(context)
    _company.configure(context)
    _media.configure(context)

def set_context(context) -> None:
    """Historical alias; new runtime binding uses :func:`configure`."""
    configure(context)


__all__ = ["home", "catalog_support_sections", "products_page", "cap_product_page", "about_page", "capabilities_page", "service_page", "contact_page", "faq_page", "samples_page", "video_card", "video_page", "catalog_video_section", "configure", "set_context"]


