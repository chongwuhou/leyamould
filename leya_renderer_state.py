"""Compatibility exports for the canonical renderer state assembly.

New production code imports renderer_state_assembly directly. This module
remains only for historical imports and contains no state assembly.
"""
from __future__ import annotations
from renderer_state_assembly import (
    ABOUT_MEDIA,
    ADDRESS,
    AUXILIARY_MACHINES,
    BANNER_CONFIG,
    BODY_OVERRIDES,
    BRAND_CONFIG,
    BRAND_DISPLAY,
    BRAND_LEGAL,
    CANONICAL_ALIASES,
    CAP_MOULD_ORDER,
    CAP_MOULD_SERIES,
    CATALOG,
    COMMON_COPY,
    CONFIG,
    CONTACT_CONFIG,
    CONTENT_POLICY,
    EDITORIAL_BY_SLUG,
    EDITORIAL_DATA,
    EMAIL,
    ES_COMMON_COPY,
    ES_SEO,
    ES_SHARED_CTA,
    HMOULD_MODELS,
    INDEXING_APPROVED,
    LEGACY_ALIASES,
    LEGACY_MEDIA_MANIFEST,
    LEGACY_MEDIA_MAP,
    LOCALES,
    LOGO_ALT,
    LOGO_SRC,
    MACHINE_NEWS_ITEMS,
    MODEL_DATA,
    MODEL_REFERENCE_SOURCE,
    NAVIGATION,
    NEWS_ITEMS,
    NEWS_SOURCE_REGISTRY,
    NEWS_VISUAL_GATE,
    ORIGIN,
    OUTPUT,
    PAGE_COPY,
    PAGE_OVERRIDES,
    PRODUCT_CONTENT_DRAFT,
    PRODUCT_FALLBACK_SEO,
    PRODUCT_FAMILIES,
    PRODUCT_ROUTE_BY_SLUG,
    PRODUCT_SEO_OVERRIDES,
    PRODUCT_SLUG_BY_ROUTE,
    ROOT,
    SAMPLE_ITEMS,
    SAMPLE_ITEMS_ES,
    SHARED_CTA_COPY,
    SNAPSHOT,
    STATE,
    STATIC_HMOULD_MODELS,
    TEXT,
    TOPBAR_ICONS,
    TRANSLATION_OVERRIDES,
    VIDEO_SEED,
    WA_URL,
    WHATSAPP,
    _brand_contact,
    article_source_links,
    article_visual_status,
    build_json_ld,
    legacy_media_url,
    migrate_legacy_media_urls,
    migrate_legacy_route_urls,
    render_category_page,
    render_model_reference_section,
    spanish_editorial_copy,
    spanish_html_text,
    spanish_model_description,
    spanish_model_text,
    spanish_ui_copy,
    spanish_ui_text,
    structured_page_copy,
    structured_page_value,
    structured_section,
    structured_section_items,
    topbar_icon,
)
from renderer_state_assembly import __all__, _catalog_domain, _build_catalog, _content, _PAGE_SOURCE, spanish_ui_copy, spanish_ui_text, _structured_page_copy, _structured_page_value, _structured_section, _structured_section_items


def _catalog_from_state() -> list[dict]:
    """Rebuild the catalog from this compatibility module's replaceable state."""
    _catalog_domain.configure(
        catalog=CATALOG,
        state=STATE,
        content_policy=CONTENT_POLICY,
        draft=PRODUCT_CONTENT_DRAFT,
        route_by_slug=PRODUCT_ROUTE_BY_SLUG,
    )
    return _build_catalog()

def _bind_content_domain() -> None:
    _content.configure(
        page_copy=PAGE_COPY,
        page_source=_PAGE_SOURCE,
        content_policy=CONTENT_POLICY,
        spanish_copy=spanish_ui_copy,
        spanish_text=spanish_ui_text,
    )

def structured_page_copy(locale: str, route: str) -> dict:
    _bind_content_domain()
    return _structured_page_copy(locale, route)

def structured_page_value(locale: str, route: str, key: str, fallback: str = "") -> str:
    _bind_content_domain()
    return _structured_page_value(locale, route, key, fallback)

def structured_section(locale: str, route: str, section_id: str, fallback_title: str = "", fallback_body: str = "", fallback_eyebrow: str = "") -> dict:
    _bind_content_domain()
    return _structured_section(locale, route, section_id, fallback_title, fallback_body, fallback_eyebrow)

def structured_section_items(locale: str, route: str, section_id: str, fallback: list[dict] | None = None) -> list[dict]:
    _bind_content_domain()
    return _structured_section_items(locale, route, section_id, fallback)
