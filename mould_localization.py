"""Compatibility facade for the canonical ``i18n`` transformation modules."""
from i18n.editorial import spanish_editorial_copy
from i18n.product import spanish_model_description, spanish_model_text
from i18n.ui import repair_es_common_copy, spanish_html_text, spanish_ui_copy, spanish_ui_text
from i18n.catalog import ES_COMMON_COPY, ES_SHARED_CTA
from i18n.seo import ES_SEO

__all__ = [
    "ES_COMMON_COPY", "ES_SHARED_CTA", "ES_SEO", "spanish_editorial_copy",
    "spanish_html_text", "spanish_model_description", "spanish_model_text",
    "spanish_ui_copy", "spanish_ui_text", "repair_es_common_copy",
]

