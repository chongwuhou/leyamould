"""Lazy compatibility exports for the canonical renderer state.

The historical module name remains import-compatible, but importing it no longer
loads the reviewed D1 snapshot, page bodies or model catalogue.  The canonical
assembly is loaded only when a state value is actually requested by the release
composition boundary or a legacy content tool.
"""
from __future__ import annotations

from importlib import import_module
from types import ModuleType
from typing import Any

_ASSEMBLY_MODULE: ModuleType | None = None

# Keep the historical export contract stable without importing the assembly.
__all__ = (
    "ABOUT_MEDIA", "ADDRESS", "AUXILIARY_MACHINES", "BANNER_CONFIG",
    "BODY_OVERRIDES", "BRAND_CONFIG", "BRAND_DISPLAY", "BRAND_LEGAL",
    "CANONICAL_ALIASES", "CAP_MOULD_ORDER", "CAP_MOULD_SERIES", "CATALOG",
    "COMMON_COPY", "CONFIG", "CONTACT_CONFIG", "CONTENT_POLICY",
    "EDITORIAL_BY_SLUG", "EDITORIAL_DATA", "EMAIL", "ES_COMMON_COPY",
    "ES_SEO", "ES_SHARED_CTA", "HMOULD_MODELS", "INDEXING_APPROVED",
    "LEGACY_ALIASES", "LEGACY_MEDIA_MANIFEST", "LEGACY_MEDIA_MAP", "LOCALES",
    "LOGO_ALT", "LOGO_SRC", "MACHINE_NEWS_ITEMS", "MODEL_DATA",
    "MODEL_REFERENCE_SOURCE", "NAVIGATION", "NEWS_ITEMS", "NEWS_SOURCE_REGISTRY",
    "NEWS_VISUAL_GATE", "ORIGIN", "OUTPUT", "PAGE_COPY", "PAGE_OVERRIDES",
    "PRODUCT_CONTENT_DRAFT", "PRODUCT_FALLBACK_SEO", "PRODUCT_FAMILIES",
    "PRODUCT_ROUTE_BY_SLUG", "PRODUCT_SEO_OVERRIDES", "PRODUCT_SLUG_BY_ROUTE",
    "ROOT", "SAMPLE_ITEMS", "SAMPLE_ITEMS_ES", "SHARED_CTA_COPY", "SNAPSHOT",
    "STATE", "STATIC_HMOULD_MODELS", "TEXT", "TOPBAR_ICONS",
    "TRANSLATION_OVERRIDES", "VIDEO_SEED", "WA_URL", "WHATSAPP",
    "_brand_contact", "article_source_links", "article_visual_status", "build_json_ld",
    "legacy_media_url", "migrate_legacy_media_urls", "migrate_legacy_route_urls",
    "render_category_page", "render_model_reference_section",
    "spanish_editorial_copy", "spanish_html_text", "spanish_model_description",
    "spanish_model_text", "spanish_ui_copy", "spanish_ui_text",
    "structured_page_copy", "structured_page_value", "structured_section",
    "structured_section_items", "topbar_icon",
)


def _assembly() -> ModuleType:
    """Load the canonical state exactly once at first value access."""
    global _ASSEMBLY_MODULE
    if _ASSEMBLY_MODULE is None:
        _ASSEMBLY_MODULE = import_module("renderer_state_assembly")
    return _ASSEMBLY_MODULE


def __getattr__(name: str) -> Any:
    """Delegate historical exports without doing work during module import."""
    if name.startswith("__"):
        raise AttributeError(name)
    module = _assembly()
    try:
        return getattr(module, name)
    except AttributeError as exc:
        raise AttributeError(name) from exc


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(__all__))


def _catalog_from_state() -> list[dict]:
    """Rebuild the catalogue while honoring historical module overrides."""
    module = _assembly()

    def value(name: str) -> Any:
        return globals()[name] if name in globals() else getattr(module, name)

    return module._build_catalog(
        catalog=value("CATALOG"),
        state=value("STATE"),
        content_policy=value("CONTENT_POLICY"),
        draft=value("PRODUCT_CONTENT_DRAFT"),
        route_by_slug=value("PRODUCT_ROUTE_BY_SLUG"),
    )


def _compat_value(module: ModuleType, name: str) -> Any:
    """Prefer a historical module override over the canonical assembly value."""
    return globals()[name] if name in globals() else getattr(module, name)


def structured_page_copy(locale: str, route: str) -> dict:
    module = _assembly()
    return module._structured_page_copy(
        locale,
        route,
        page_copy=_compat_value(module, "PAGE_COPY"),
        page_source=module._PAGE_SOURCE,
        content_policy=_compat_value(module, "CONTENT_POLICY"),
    )


def structured_page_value(
    locale: str,
    route: str,
    key: str,
    fallback: str = "",
) -> str:
    module = _assembly()
    return module._structured_page_value(
        locale,
        route,
        key,
        fallback,
        page_copy=_compat_value(module, "PAGE_COPY"),
        page_source=module._PAGE_SOURCE,
        content_policy=_compat_value(module, "CONTENT_POLICY"),
        spanish_text=module.spanish_ui_text,
    )


def structured_section(
    locale: str,
    route: str,
    section_id: str,
    fallback_title: str = "",
    fallback_body: str = "",
    fallback_eyebrow: str = "",
) -> dict:
    module = _assembly()
    return module._structured_section(
        locale,
        route,
        section_id,
        fallback_title,
        fallback_body,
        fallback_eyebrow,
        page_copy=_compat_value(module, "PAGE_COPY"),
        page_source=module._PAGE_SOURCE,
        content_policy=_compat_value(module, "CONTENT_POLICY"),
        spanish_copy=module.spanish_ui_copy,
    )


def structured_section_items(
    locale: str,
    route: str,
    section_id: str,
    fallback: list[dict] | None = None,
) -> list[dict]:
    module = _assembly()
    return module._structured_section_items(
        locale,
        route,
        section_id,
        fallback,
        page_copy=_compat_value(module, "PAGE_COPY"),
        page_source=module._PAGE_SOURCE,
        content_policy=_compat_value(module, "CONTENT_POLICY"),
        spanish_copy=module.spanish_ui_copy,
    )
