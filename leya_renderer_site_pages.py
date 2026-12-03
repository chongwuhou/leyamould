"""Canonical static-page renderer boundary."""
from __future__ import annotations
from renderer_domains.home_page import home, bind as bind_home
from renderer_domains.catalog_page import catalog_support_sections, products_page, cap_product_page, bind as bind_catalog
from renderer_domains.company_pages import about_page, capabilities_page, service_page, contact_page, faq_page, bind as bind_company
from renderer_domains.media_pages import samples_page, video_card, video_page, catalog_video_section, bind as bind_media
def bind(context):
    bind_home(context); bind_catalog(context); bind_company(context); bind_media(context)
__all__ = ["home","catalog_support_sections","products_page","cap_product_page","about_page","capabilities_page","service_page","contact_page","faq_page","samples_page","video_card","video_page","catalog_video_section","bind"]
