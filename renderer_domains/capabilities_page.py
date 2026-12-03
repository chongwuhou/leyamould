"""Canonical Capabilities page domain.

This module owns only the capabilities route; shared rendering helpers are
injected through the explicit runtime context by ``set_context``.
"""
from __future__ import annotations
import html
import json
import os
import re
from pathlib import Path

def capabilities_page(locale: str) -> str:
    title = "Cap Auxiliary Machines" if locale == "en" else ("Máquinas auxiliares para tapas" if locale == "es" else text(locale, "capabilities"))
    subtitle = "Complete su línea de producción de tapas con nuestras máquinas auxiliares especializadas. Diseñadas para trabajar con nuestros moldes de tapas de plástico, realizan operaciones posteriores críticas como revestimiento, plegado, corte, impresión y colocación de juntas." if locale == "es" else "Complete your cap production line with our specialized auxiliary machines. Designed to work seamlessly with our plastic cap molds, these machines handle critical post-molding operations such as lining, folding, slitting, printing, and wadding."
    intro_image = "/media/page/e60d307101686212f51ca482b73b56cf.webp"
    intro_copy = (
        ("<p>Aunque los moldes de inyección producen la forma básica de la tapa, muchos cierres modernos necesitan procesos adicionales para funcionar correctamente. Las bandas de precinto deben plegarse o cortarse con precisión para romperse limpiamente al abrirse. Los revestimientos de sellado por inducción deben insertarse con exactitud para crear envases estancos. Los logotipos y códigos de fecha se imprimen a menudo en la superficie para trazabilidad y marketing. Estas operaciones requieren máquinas auxiliares dedicadas que ayuden a mantener una calidad estricta.</p>"
        "<p>En LEYA MOULD no solo fabricamos los moldes que dan forma a sus tapas; también ofrecemos una gama completa de máquinas auxiliares para completar la producción. Al proporcionar el molde y el equipo posterior, ayudamos a crear una célula integrada con calidad constante, cambios más rápidos y soporte posventa simplificado. A continuación se muestran seis máquinas habituales.</p>") if locale == "es" else
        "<p>While injection molds produce the basic cap shape, many modern closures require additional processing to achieve full functionality. "
        "Tamper-evident bands must be precisely folded or slit to break cleanly upon opening. Induction seal liners need to be inserted accurately "
        "to create leak-proof containers. Brand logos and date codes are often printed on the cap surface for traceability and marketing. "
        "These operations demand dedicated auxiliary machines that ensure every cap meets strict quality standards.</p>"
        "<p>At LEYA MOULD, we not only manufacture the molds that shape your caps but also offer a comprehensive range of auxiliary machines "
        "to complete your production. By providing both mold and post-molding equipment, we help you build a fully integrated manufacturing cell "
        "with consistent quality, faster changeovers, and simplified after-sales support. Below are six popular cap auxiliary machines.</p>"
    )
    machine_rows = spanish_ui_copy(AUXILIARY_MACHINES) if locale == "es" else AUXILIARY_MACHINES
    machine_cards = ''.join(
        '<article class="machine-card"><img class="machine-card-image" src="' + legacy_media_url('/upload/product/month_2105/' + str(item["image"])) + '" alt="' + esc(spanish_ui_text(item["alt"]) if locale == "es" else item["alt"]) + '" loading="lazy" decoding="async">'
        '<div class="machine-card-body"><h2 class="machine-card-name">' + esc(item["name"]) + '</h2><p class="machine-card-desc">' + esc(item["description"]) + '</p>'
        '<a href="' + localized_href(locale, "/contact/?model=" + item["model"] + "#inquiry") + '" class="machine-link">Learn More <span aria-hidden="true">→</span></a></div></article>'
        for item in machine_rows
    )
    contact = shared_cta(locale, "auxiliary")
    body = intro(locale, title, subtitle, "/capabilities/")
    machine_heading = "Por qué son esenciales las máquinas auxiliares para tapas" if locale == "es" else "Why Cap Auxiliary Machines Are Essential"
    body += '<section class="aux-page"><section class="intro-section"><div class="intro-image"><img src="' + intro_image + '" alt="' + ("Tapas de plástico producidas por LEYA MOULD" if locale == "es" else "Various plastic bottle caps produced by LEYA MOULD") + '" loading="lazy" decoding="async"></div><div class="intro-content"><h2>' + machine_heading + '</h2>' + intro_copy + '</div></section><div class="machine-grid">' + machine_cards.replace('>Learn More <span', '>Ver más <span' if locale == "es" else '>Learn More <span') + '</div>' + contact + '</section>'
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

