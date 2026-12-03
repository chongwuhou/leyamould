"""Compatibility exports for the reviewed Spanish locale catalog.

Data is grouped under ``i18n/locale_catalog`` by responsibility.  This module
keeps existing imports stable; translation and HTML protection remain in
``i18n/ui.py``, ``i18n/product.py`` and ``i18n/editorial.py``.
"""
from i18n.catalog import (
    _MODEL_REPLACEMENTS,
    _EDITORIAL_REPLACEMENTS,
    _GENERAL_REPLACEMENTS,
    _UI_REPLACEMENTS,
    _MIXED_CLEANUP_REPLACEMENTS,
)

__all__ = [
    "ES_COMMON_COPY", "ES_SHARED_CTA", "ES_SEO",
    "_MODEL_REPLACEMENTS", "_EDITORIAL_REPLACEMENTS", "_GENERAL_REPLACEMENTS",
    "_UI_REPLACEMENTS", "_MIXED_CLEANUP_REPLACEMENTS",
]

