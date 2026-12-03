"""Canonical Service page domain.

This module owns only the service route; shared rendering helpers are
injected through the explicit runtime context by ``set_context``.
"""
from __future__ import annotations
import html
import json
import os
import re
from pathlib import Path

def service_page(locale: str, service: dict) -> str:
    # Keep the three capability pages fully authored in Spanish.  These are
    # high-intent landing pages, so a word glossary alone is not sufficient:
    # it can leave English sentence order in the public copy.  The English
    # source remains the canonical reference; this map is the reviewed locale
    # owner copy used by the static build and the D1 snapshot gate.
    service_es = {
        "mould-design": (
            "Diseño e ingeniería de moldes",
            "Revisamos planos, líneas de partición, refrigeración, expulsión e interfaz de la máquina de producción antes de aprobar el utillaje."
        ),
        "precision-manufacturing": (
            "Fabricación de precisión",
            "El mecanizado, EDM, ajuste e inspección siguen el documento técnico de utillaje aprobado y los puntos de control acordados."
        ),
        "trial-sampling": (
            "Pruebas, muestras y optimización",
            "Las pruebas de molde, las muestras, las comprobaciones dimensionales y las revisiones acordadas guían la entrega final."
        ),
    }
    if locale == "es" and service.get("slug") in service_es:
        service_title, service_text = service_es[service["slug"]]
    else:
        service_title = service["title"]
        service_text = service["text"]
    body = intro(locale, service_title, service_text, "/capabilities/" + service["slug"] + "/")
    body += '<section class="section"><div class="shell"><div class="split"><div><h2 class="section__title">' + esc(service_title) + '</h2><p class="copy-muted">' + esc(service_text) + '</p><p class="copy-muted">' + esc(text(locale, "technical_text")) + '</p></div><div class="split__placeholder"><strong>' + esc("ARCHIVOS DEL PROYECTO POR REVISAR" if locale == "es" else "PROJECT FILES TO BE REVIEWED") + '</strong><p>' + esc("Plano · muestra · PDF · notas de revisión" if locale == "es" else "Drawing · sample · PDF · revision notes") + '</p></div></div><p style="margin-top:28px"><a class="button" href="' + localized_href(locale, "/contact/#inquiry") + '">' + esc(text(locale, "quote")) + ' →</a></p></div></section>'
    return body

def set_context(context) -> None:
    """Bind explicit render state for this site-page domain."""
    global ABOUT_MEDIA, ADDRESS, AUXILIARY_MACHINES, BRAND_DISPLAY, CAP_MOULD_SERIES, CONTENT_POLICY, EMAIL, HMOULD_MODELS, ORIGIN, SAMPLE_ITEMS, STATE, VIDEO_SEED, WA_URL, _product_faq_pairs, _review_rows, cap_series_card, data, effective_banners, esc, image, intro, legacy_media_url, local_link, localized_href, render_category_page, render_model_reference_section, render_template, section_heading, shared_cta, spanish_sample_items, spanish_ui_copy, spanish_ui_text, structured_page_copy, structured_page_value, structured_section, structured_section_items, text
    state = context.state
    ABOUT_MEDIA = state.ABOUT_MEDIA
    ADDRESS = state.ADDRESS
    AUXILIARY_MACHINES = state.AUXILIARY_MACHINES
    BRAND_DISPLAY = state.BRAND_DISPLAY
    CAP_MOULD_SERIES = state.CAP_MOULD_SERIES
    CONTENT_POLICY = state.CONTENT_POLICY
    EMAIL = state.EMAIL
    HMOULD_MODELS = state.HMOULD_MODELS
    ORIGIN = state.ORIGIN
    SAMPLE_ITEMS = state.SAMPLE_ITEMS
    STATE = state.STATE
    VIDEO_SEED = state.VIDEO_SEED
    WA_URL = state.WA_URL
    _product_faq_pairs = state._product_faq_pairs
    _review_rows = state._review_rows
    cap_series_card = state.cap_series_card
    data = state.data
    effective_banners = state.effective_banners
    esc = state.esc
    image = state.image
    intro = state.intro
    legacy_media_url = state.legacy_media_url
    local_link = state.local_link
    localized_href = state.localized_href
    render_category_page = state.render_category_page
    render_model_reference_section = state.render_model_reference_section
    render_template = state.render_template
    section_heading = state.section_heading
    shared_cta = state.shared_cta
    spanish_sample_items = state.spanish_sample_items
    spanish_ui_copy = state.spanish_ui_copy
    spanish_ui_text = state.spanish_ui_text
    structured_page_copy = state.structured_page_copy
    structured_page_value = state.structured_page_value
    structured_section = state.structured_section
    structured_section_items = state.structured_section_items
    text = state.text

