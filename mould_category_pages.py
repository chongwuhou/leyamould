"""Compatibility facade for the canonical product-category renderer.

Product-family page logic lives in :mod:`renderer_domains.product_category`.
This root module remains only for historical imports used by content tooling;
new production code must import the canonical domain directly.
"""
from __future__ import annotations

from renderer_domains.product_category import (
    DETAILS,
    REFERENCE_HERO_DESCRIPTIONS,
    REFERENCE_ORIGIN,
    _asset,
    _catalog_text,
    _category_payload,
    _category_rows,
    _category_text,
    _lang,
    _model_text,
    _project_brief,
    _spec,
    _structured_faqs,
    _structured_sections,
    _structured_text,
    render_category_page,
    render_model_reference_section,
)

__all__ = [
    "DETAILS",
    "REFERENCE_HERO_DESCRIPTIONS",
    "REFERENCE_ORIGIN",
    "render_category_page",
    "render_model_reference_section",
]
