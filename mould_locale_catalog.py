"""Compatibility exports for the reviewed Spanish locale catalog.

Data is grouped under ``i18n/locale_catalog`` by responsibility.  This module
keeps existing imports stable; translation and HTML protection remain in
``mould_localization.py``.
"""
from i18n.locale_catalog.es_common import ES_COMMON_COPY, ES_SHARED_CTA
from i18n.locale_catalog.es_seo import ES_SEO
from i18n.locale_catalog.es_replacements import (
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
