"""Canonical About page domain.

This module owns only the about route; shared rendering helpers are
injected through the explicit runtime context by ``set_context``.
"""
from __future__ import annotations
import html
import json
import os
import re
from pathlib import Path

def about_page(locale: str) -> str:
    # The reference About page is a long, editorial company page rather than a
    # short text card. Keep the structure local to this route so the shared
    # water-cup/template pages remain untouched.
    es = locale == "es"
    if es:
        story, title, subtitle = "Nuestra historia", "Sobre LEYA MOULD", "LEYA MOULD es una marca de proyectos de moldes con sede en Huangyan, Taizhou, Zhejiang, China. Acompañamos a compradores internacionales con precisión, claridad técnica y soporte durante todo el proyecto."
        who = "Quiénes somos"
        who_paras = [
            "LEYA MOULD desarrolla proyectos de moldes para tapones, preformas, botellas y componentes de envases. Nuestro trabajo conecta el diseño de la pieza, el acero, la refrigeración, la expulsión y las pruebas de producción.",
            "Revisamos moldes de agua, bebidas, aceite, alimentación, medicina, cuidado personal y cierres funcionales. El alcance se adapta al material, el cuello, las cavidades, la máquina y el objetivo de ciclo del comprador.",
            "El equipo mantiene una comunicación de proyecto clara: dibujo, muestra, revisión DFM, informe de prueba y cambios aprobados permanecen conectados hasta la entrega."
        ]
        journey, why, facility, certs, production, together = "Nuestro recorrido", "Por qué elegir LEYA MOULD", "Instalaciones y equipos", "Certificaciones y calidad", "Nuestras instalaciones de producción", "Trabajemos juntos"
        together_text = "¿Tiene un proyecto de moldes? Póngase en contacto con nuestro equipo para una conversación técnica y una cotización."
    else:
        story, title, subtitle = "Our Story", "About LEYA MOULD", "LEYA MOULD is a mould-project brand based in Huangyan, Taizhou, Zhejiang Province, China. We support international buyers with precision, clear engineering communication and practical project support."
        who = "Who We Are"
        who_paras = [
            "LEYA MOULD develops mould projects for caps, preforms, bottles and packaging components. Our work connects part design, steel, cooling, ejection and production trials.",
            "We review water, beverage, oil, food, medical, personal-care and functional closures. The scope is matched to the material, neck finish, cavity plan, machine interface and cycle target supplied by the buyer.",
            "The team keeps the project conversation clear: drawing, sample, DFM review, trial report and approved revisions stay connected through handover."
        ]
        journey, why, facility, certs, production, together = "Our Journey", "Why Choose LEYA MOULD", "Our Facility & Equipment", "Certifications & Quality", "Our Production Facilities", "Let's Work Together"
        together_text = "Have a mould project? Contact our team for a practical technical conversation and quotation."

    structured = structured_page_copy(locale, "/about/")
    structured_sections = structured.get("sections", {}) if isinstance(structured.get("sections", {}), dict) else {}
    def section_title(key: str, fallback: str) -> str:
        row = structured_sections.get(key, {})
        value = str(row.get("title") or fallback) if isinstance(row, dict) else fallback
        return spanish_ui_text(value) if es else value
    story = structured_page_value(locale, "/about/", "story", story)
    title = structured_page_value(locale, "/about/", "title", title)
    subtitle = structured_page_value(locale, "/about/", "subtitle", subtitle)
    who = section_title("overview", who)
    journey = section_title("journey", journey)
    why = section_title("advantages", why)
    facility = section_title("facility", facility)
    certs = section_title("quality", certs)
    production = section_title("production", production)

    timeline = [
        ("01", "Design foundation", "A clear product brief connects the drawing, material, neck finish and intended production process."),
        ("02", "Project matching", "Mould family, cavity plan, machine interface and target output are confirmed before steel is cut."),
        ("03", "Technology review", "Cooling, hot runner, parting line and ejection are reviewed against the part geometry."),
        ("04", "Precision manufacturing", "Machining, EDM, polishing, fitting and inspection follow the approved tooling brief."),
        ("05", "Trial and validation", "Trial samples, dimensional checks and agreed changes guide the final handover."),
        ("06", "Global project support", "Approved files, delivery notes and technical support stay available after shipment.")
    ]
    advantages = [
        ("Precision Engineering", "CAD/CAM review, CNC machining and inspection keep critical closure dimensions under control.", '<path d="M12 2l3.09 6.26L22 9.27l-5 4.87L18.18 22 12 18.56 5.82 22 7 14.14l-5-4.87 6.91-1.01L12 2z"></path>'),
        ("Custom Solutions", "We adapt the mould structure to the closure design, resin, machine and production requirements.", '<path d="M3 18v-6a9 9 0 1 1 18 0v6h-2v-6a7 7 0 1 0-14 0v6H3zm6 2h6v2H9v-2zm-4-2h2v-2H5v2zm12 0h2v-2h-2v2z"></path>'),
        ("Quality Assurance", "Trial runs, dimensional checks and sample approval create a documented handover.", '<path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-2 15l-5-5 1.41-1.41L10 14.17l7.59-7.59L19 8l-9 9z"></path>'),
        ("Fast Delivery", "A staged tooling plan keeps machining, fitting, trial and delivery milestones visible.", '<path d="M11.99 2C6.47 2 2 6.48 2 12s4.47 10 9.99 10C17.52 22 22 17.52 22 12S17.52 2 11.99 2zM12 20c-4.42 0-8-3.58-8-8s3.58-8 8-8 8 3.58 8 8-3.58 8-8 8zm.5-13H11v6l5.25 3.15.75-1.23-4.5-2.67V7z"></path>'),
        ("Integrated Solutions", "Mould design, production evidence and auxiliary-process requirements remain in one project conversation.", '<path d="M3.9 12c0-1.71 1.39-3.1 3.1-3.1h4V7H7c-2.76 0-5 2.24-5 5s2.24 5 5 5h4v-1.9H7c-1.71 0-3.1-1.39-3.1-3.1zM8 13h8v-2H8v2zm9-6h-4v1.9h4c1.71 0 3.1 1.39 3.1 3.1s-1.39 3.1-3.1 3.1h-4V17h4c2.76 0 5-2.24 5-5s-2.24-5-5-5z"></path>'),
        ("Lifetime Support", "Approved drawings, inspection records and technical notes make future support easier.", '<path d="M16 1H4c-1.1 0-2 .9-2 2v14h2V3h12V1zm3 4H8c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h11c1.1 0 2-.9 2-2V7c0-1.1-.9-2-2-2zm0 16H8V7h11v14z"></path>')
    ]
    equipment = ["5-Axis CNC Machining Centers", "High-Speed EDM Machines", "Wire-Cut EDM Machines", "Precision Grinding Machines", "CNC Lathes & Milling Machines", "Injection Molding Trial Machines", "3D Coordinate Measuring Machines (CMM)", "Hardness Testers & Spectrometers"]
    # Do not publish named certifications or regulatory claims until a reviewed
    # D1 evidence record is attached to this site. These labels describe the
    # evidence workflow without claiming an unverified certificate.
    certifications = ["Project quality records", "Material traceability", "Trial and inspection evidence", "Buyer-specific documentation"]
    if es:
        timeline = [
            ("01", "Base de diseño", "Un documento técnico claro conecta el plano, el material, el acabado del cuello y el proceso de producción previsto."),
            ("02", "Asignación del proyecto", "La familia del molde, el plan de cavidades, la interfaz de máquina y la producción objetivo se confirman antes de cortar el acero."),
            ("03", "Revisión tecnológica", "La refrigeración, los canales calientes, la línea de partición y la expulsión se revisan frente a la geometría de la pieza."),
            ("04", "Fabricación de precisión", "El mecanizado, EDM, pulido, ajuste e inspección siguen el documento técnico de utillaje aprobado."),
            ("05", "Prueba y validación", "Las muestras de prueba, las comprobaciones dimensionales y los cambios acordados guían la entrega final."),
            ("06", "Soporte de proyectos internacionales", "Los archivos aprobados, las notas de entrega y el soporte técnico permanecen disponibles después del envío."),
        ]
        advantages = [
            ("Ingeniería de precisión", "La revisión CAD/CAM, el mecanizado CNC y la inspección mantienen bajo control las dimensiones críticas del cierre.", advantages[0][2]),
            ("Soluciones personalizadas", "Adaptamos la estructura del molde al diseño del cierre, la resina, la máquina y los requisitos de producción.", advantages[1][2]),
            ("Garantía de calidad", "Las pruebas, las comprobaciones dimensionales y la aprobación de muestras crean una entrega documentada.", advantages[2][2]),
            ("Entrega rápida", "Un plan de utillaje escalonado mantiene visibles los hitos de mecanizado, ajuste, prueba y entrega.", advantages[3][2]),
            ("Soluciones integradas", "El diseño del molde, la evidencia de producción y los requisitos de procesos auxiliares permanecen en una sola conversación del proyecto.", advantages[4][2]),
            ("Soporte durante toda la vida útil", "Los planos aprobados, los registros de inspección y las notas técnicas facilitan el soporte futuro.", advantages[5][2]),
        ]
        equipment = ["Centros de mecanizado CNC de 5 ejes", "Máquinas EDM de alta velocidad", "Máquinas EDM de corte por hilo", "Máquinas rectificadoras de precisión", "Tornos y fresadoras CNC", "Máquinas de prueba de moldeo por inyección", "Máquinas de medición por coordenadas 3D (CMM)", "Durómetros y espectrómetros"]
        certifications = ["Registros de calidad del proyecto", "Trazabilidad del material", "Evidencia de pruebas e inspección", "Documentación específica del comprador"]
    reference_images = "https://www.cap-molds.com/images/"
    facility_images = [
        (legacy_media_url("/images/CNC-machining-workshop.jpg"), "CNC machining workshop"),
        (ABOUT_MEDIA["assembly"], "EDM machine area"),
        (legacy_media_url("/images/Quality-inspection-room.jpg"), "Quality inspection room"),
        (ABOUT_MEDIA["assembly"], "Mould assembly area"),
        (legacy_media_url("/images/Injection-trial-machine.jpg"), "Injection trial machine"),
        (legacy_media_url("/images/Warehouse-and-shipping-area.jpg"), "Warehouse and shipping area"),
        (ABOUT_MEDIA["assembly"], "5-axis machining center"),
        (legacy_media_url("/images/Engineering-design-office.jpg"), "Engineering design office"),
        (legacy_media_url("/images/Showroom01.jpg"), "Showroom 01"),
        (legacy_media_url("/images/Showroom02.jpg"), "Showroom 02"),
        (legacy_media_url("/images/Showroom03.jpg"), "Showroom 03"),
        (legacy_media_url("/images/Showroom04.jpg"), "Showroom 04"),
        (legacy_media_url("/images/Showroom05.jpg"), "Showroom 05"),
        (legacy_media_url("/images/Showroom06.jpg"), "Showroom 06"),
        (legacy_media_url("/images/Showroom07.jpg"), "Showroom 07"),
        (legacy_media_url("/images/Showroom08.jpg"), "Showroom 08"),
    ]
    intro_body = intro(locale, title, subtitle, "/about/")
    about_stats = structured_page_copy(locale, "/about/").get("stats")
    if not isinstance(about_stats, list) or not about_stats:
        about_stats = [{"label": value, "title": label} for value, label in [("15+", "Years of Experience"), ("60+", "Countries Served"), ("500+", "Moulds Delivered"), ("80+", "Skilled Team Members")]]
    if es:
        # D1 may contain the English baseline for a statistic row.  Keep the
        # number but always pass the visible label through the reviewed UI
        # glossary before rendering the Spanish page.
        about_stats = spanish_ui_copy(about_stats)
    team_alt = "Equipo de ingeniería de LEYA MOULD revisando un proyecto de moldes" if es else "LEYA MOULD engineering team reviewing a mould project"
    overview = '<section class="mould-about-block"><div class="mould-about-overview"><div class="mould-about-overview-image"><img src="' + ABOUT_MEDIA["team"] + '" alt="' + esc(team_alt) + '" loading="eager" decoding="async"></div><div><h2>' + esc(who) + '</h2>' + ''.join('<p>' + esc(p) + '</p>' for p in who_paras) + '</div></div><div class="mould-about-stats">' + ''.join('<div class="mould-about-stat"><span class="number">' + esc(str(item.get("label") or "")) + '</span><span class="label">' + esc(str(item.get("title") or "")) + '</span></div>' for item in about_stats[:4] if isinstance(item, dict)) + '</div></section>'
    journey_html = '<section class="mould-about-block"><h2>' + esc(journey) + '</h2><div class="mould-about-timeline">' + ''.join('<div class="mould-about-timeline-item"><span class="year">' + esc(year) + '</span><div><h3>' + esc(head) + '</h3><p>' + esc(desc) + '</p></div></div>' for year, head, desc in timeline) + '</div></section>'
    advantages_html = '<section class="mould-about-block"><h2>' + esc(why) + '</h2><div class="mould-about-advantages">' + ''.join('<article><div class="icon"><svg viewBox="0 0 24 24" aria-hidden="true">' + icon + '</svg></div><h3>' + esc(head) + '</h3><p>' + esc(desc) + '</p></article>' for head, desc, icon in advantages) + '</div></section>'
    equipment_intro = "Nuestros recursos de fabricación utilizan mecanizado, inspección y equipos de prueba modernos para que cada decisión de utillaje pueda comprobarse frente al documento técnico de producción." if es else "Our manufacturing references use modern machining, inspection and trial equipment so every tooling decision can be checked against the production brief."
    equipment_html = '<section class="mould-about-block"><h2>' + esc(facility) + '</h2><p>' + equipment_intro + '</p><ul class="mould-about-equipment">' + ''.join('<li><span>✓</span>' + esc(item) + '</li>' for item in equipment) + '</ul></section>'
    cert_intro = "La evidencia de calidad se conserva con el proyecto y se revisa antes del envío. La documentación final sigue los requisitos confirmados por el comprador." if es else "Quality evidence is kept with the project and reviewed before shipment. The final documentation follows the confirmed buyer requirements."
    facility_intro = "Las referencias de producción de LEYA MOULD muestran el trabajo de ingeniería, inspección y revisión de muestras que respalda cada proyecto de utillaje." if es else "LEYA MOULD production references show the engineering, inspection and sample-review work behind each tooling project."
    if es:
        cert_intro = spanish_ui_text(cert_intro)
        facility_intro = spanish_ui_text(facility_intro)
    cert_html = '<section class="mould-about-block"><h2>' + esc(certs) + '</h2><p>' + esc(cert_intro) + '</p><div class="mould-about-certifications">' + ''.join('<span>' + esc(item) + '</span>' for item in certifications) + '</div></section>'
    facilities_html = '<section class="mould-about-block"><h2>' + esc(production) + '</h2><p>' + esc(facility_intro) + '</p><div class="mould-about-facilities">' + ''.join('<figure><img src="' + esc(file_name) + '" alt="' + esc(spanish_ui_text(alt) if es else alt) + '" loading="lazy" decoding="async"></figure>' for file_name, alt in facility_images) + '</div></section>'
    contact_html = shared_cta(locale, "about", title_override=together, text_override=together_text)
    return '<div class="mould-about-page">' + intro_body + overview + journey_html + advantages_html + equipment_html + cert_html + facilities_html + contact_html + '</div>'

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

