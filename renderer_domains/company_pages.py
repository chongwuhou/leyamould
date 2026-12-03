"""Canonical site-page rendering domain."""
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

def contact_page(locale: str) -> str:
    labels = {"FORM_ARIA": text(locale, "form_aria"), "FORM_NAME": "Full Name" if locale == "en" else "Nombre completo", "FORM_PHONE": "Phone / WhatsApp" if locale == "en" else "Teléfono / WhatsApp", "FORM_COMPANY": text(locale, "form_company"), "FORM_EMAIL": text(locale, "form_email"), "FORM_CATEGORY": "Cap Mould Type" if locale == "en" else "Tipo de molde de tapa", "FORM_CATEGORY_PLACEHOLDER": "— Select cap mould type —" if locale == "en" else "— Seleccione el tipo de molde —", "FORM_REQUIREMENTS": "Your Message" if locale == "en" else "Su mensaje", "FORM_PRIVACY_NOTE": "Your information is secure." if locale == "en" else "Su información está protegida.", "FORM_PRIVACY": text(locale, "form_privacy"), "FORM_SUBMIT": "Send Inquiry Now" if locale == "en" else "Enviar consulta", "FORM_COMPANY_PLACEHOLDER": "Your company" if locale == "en" else "Su empresa", "FORM_REQUIREMENTS_PLACEHOLDER": "Share cap design, material, cavity count and production volume." if locale == "en" else "Comparta el diseño de la tapa, el material, el número de cavidades y el volumen de producción.", "FORM_MINERAL_WATER": "Mineral Water Cap Mould" if locale == "en" else "Molde de tapas de agua mineral", "FORM_BEVERAGE": "Beverage Bottle Cap Mould" if locale == "en" else "Molde de tapas para botellas de bebidas", "FORM_EDIBLE_OIL": "Edible Oil Bottle Cap Mould" if locale == "en" else "Molde de tapas para aceite comestible", "FORM_MEDICAL": "Medical Bottle Cap Mould" if locale == "en" else "Molde de tapas médicas", "FORM_COSMETIC": "Cosmetic Cap Mould" if locale == "en" else "Molde de tapas cosméticas", "FORM_FLIP_TOP": "Flip Top Cap Mould" if locale == "en" else "Molde de tapas abatibles", "FORM_TAMPER": "Tamper-Evident Cap Mould" if locale == "en" else "Molde de tapas con precinto", "FORM_CUSTOM": "Custom Closure Mould" if locale == "en" else "Molde de cierres personalizados", "FORM_OTHER": "Other / Not Sure" if locale == "en" else "Otro / No estoy seguro"}
    form = render_template("contact-form", **{key: esc(value) for key, value in labels.items()})
    body = intro(locale, text(locale, "contact_title"), text(locale, "contact_intro"), "/contact/")
    stats_rows = structured_page_copy(locale, "/contact/").get("stats")
    if not isinstance(stats_rows, list) or not stats_rows:
        labels_fallback = ["Years Experience", "Countries Served", "Moulds Delivered", "Quote Response"] if locale == "en" else ["Años de experiencia", "Países atendidos", "Moldes entregados", "Respuesta de cotización"]
        stats_rows = [{"label": value, "title": label} for value, label in zip(["15+", "60+", "500+", "24h"], labels_fallback)]
    if locale == "es":
        stats_rows = spanish_ui_copy(stats_rows)
    stats = '<div class="trust-row" aria-label="LEYA MOULD at a glance">' + ''.join('<div class="trust-badge"><span class="badge-number">' + esc(str(item.get("label") or "")) + '</span><span class="badge-label">' + esc(str(item.get("title") or "")) + '</span></div>' for item in stats_rows[:4] if isinstance(item, dict)) + '</div>'
    info_labels = ("Dirección de fábrica", "Métodos de contacto", "TELÉFONO / WHATSAPP", "CORREO", "SITIO WEB") if locale == "es" else ("Factory Address", "Contact Methods", "PHONE / WHATSAPP", "EMAIL", "WEBSITE")
    info = '<div class="contact-info-card"><div class="contact-info-block"><span class="contact-info-icon">⌖</span><h3>' + info_labels[0] + '</h3><strong>LEYA MOULD Co.,Ltd</strong><p>' + esc(ADDRESS) + '</p></div><div class="contact-info-block"><h3>' + info_labels[1] + '</h3><dl class="contact-methods"><div><dt>' + info_labels[2] + '</dt><dd><a href="tel:+8613606727715">+86 136 0672 7715</a></dd></div><div><dt>' + info_labels[3] + '</dt><dd><a href="mailto:' + EMAIL + '">' + EMAIL + '</a></dd></div><div><dt>' + info_labels[4] + '</dt><dd><a href="https://leyamould.com/">leyamould.com</a></dd></div></dl></div>' + stats + '</div>'
    quick_answers = [("⏱️ How fast can I get a quote?", "We respond within 24 hours. Use WhatsApp/WeChat for urgent requests."), ("📐 What info do I need to provide?", "Share cap design, material, cavity count, and production volume."), ("🌍 Do you ship internationally?", "Yes, we serve 60+ countries worldwide."), ("📱 How do I add you on WhatsApp/WeChat?", "Scan the QR codes on this page or click to enlarge them.")]
    if locale == "es":
        quick_answers = [("⏱️ ¿Cuánto tardan en enviar una cotización?", "Respondemos en 24 horas. Use WhatsApp/WeChat para solicitudes urgentes."), ("📐 ¿Qué información debo proporcionar?", "Comparta el diseño de la tapa, material, número de cavidades y volumen de producción."), ("🌍 ¿Realizan envíos internacionales?", "Sí, atendemos a más de 60 países."), ("📱 ¿Cómo puedo añadirles en WhatsApp/WeChat?", "Escanee los códigos QR de esta página o haga clic para ampliarlos.")]
    structured_answers = structured_page_copy(locale, "/contact/").get("quickAnswers")
    if isinstance(structured_answers, list) and structured_answers:
        reviewed = []
        for entry in structured_answers[:8]:
            if not isinstance(entry, dict):
                continue
            question = str(entry.get("question") or "").strip()
            answer = str(entry.get("answer") or "").strip()
            if question and answer:
                reviewed.append((question, answer))
        if reviewed:
            quick_answers = [(spanish_ui_text(q), spanish_ui_text(a)) for q, a in reviewed] if locale == "es" else reviewed
    quick_title = "Quick Answers" if locale == "en" else "Respuestas rápidas"
    quick = '<section class="faq-teaser" aria-labelledby="quick-answers-title"><h2 id="quick-answers-title">' + quick_title + '</h2><div class="faq-list">' + ''.join('<div class="faq-item"><p class="faq-q">' + esc(question) + '</p><p class="faq-a">' + esc(answer) + '</p></div>' for question, answer in quick_answers) + '</div></section>'
    form_title = "Envíenos su consulta" if locale == "es" else "Send Us Your Inquiry"
    form_intro = "Complete el formulario y le responderemos lo antes posible." if locale == "es" else "Fill out the form and we will reply as soon as possible."
    body += '<section class="section contact-section"><div class="shell"><div class="contact-layout">' + info + '<div class="contact-form-panel"><h2>' + form_title + '</h2><p>' + form_intro + '</p>' + form + '</div></div>' + quick + '</div></section>'
    return body

def faq_page(locale: str) -> str:
    cap = "https://www.cap-molds.com"
    if locale == "es":
        page_eyebrow = "CENTRO DE AYUDA"
        page_title = "Preguntas <span class=\"reference-title-accent\">frecuentes</span>"
        page_subtitle = "Encuentre respuestas rápidas sobre nuestros moldes de tapas, máquinas auxiliares, proceso de pedido y soporte técnico. Si no encuentra lo que busca, contacte con nosotros directamente."
        groups = [
            ("Productos y capacidades", [
                ("¿Qué tipos de moldes para tapas de plástico fabrica LEYA MOULD?", "Fabricamos moldes para tapas de agua y bebidas, tapas hot-fill, aceite comestible, salsas y condimentos, tapas médicas, cosméticas, flip-top, precintos, deportivas, bicomponente, boca ancha, aceite de motor, garrafas y diseños de cierre personalizados."),
                ("¿También suministran máquinas auxiliares para tapas?", "Sí. Podemos coordinar máquinas de lining, plegado, corte, impresión, wadding y soluciones combinadas para completar una célula de producción integrada."),
                ("¿Pueden diseñar un molde personalizado para mi cierre?", "Sí. Envíe un plano 2D/3D o una muestra y revisaremos la geometría, el material, las cavidades, la máquina y las necesidades de prueba antes de confirmar el diseño.")
            ]),
            ("Pedidos y entrega", [
                ("¿Qué información necesito para recibir una cotización?", "Necesitamos el tipo de tapa, planos 2D/3D, material, número de cavidades, especificaciones de la máquina, volumen previsto y requisitos especiales como precinto o hot runner."),
                ("¿Cuál es el plazo habitual para un molde nuevo?", "Depende de la complejidad y de las cavidades. Los moldes de muestra sencillos suelen requerir 15–25 días y los moldes de producción multicavidad normalmente 35–55 días. El calendario se confirma con la cotización."),
                ("¿Realizan pruebas y validación de muestras antes del envío?", "Sí. Realizamos pruebas, comprobaciones dimensionales y revisión de muestras antes del envío, y mantenemos conectados el informe de prueba y las revisiones aprobadas."),
                ("¿Qué condiciones de pago aceptan?", "Las condiciones se confirman en la cotización según el proyecto, el alcance y la relación comercial. Nuestro equipo puede revisar una estructura adecuada para cada pedido.")
            ]),
            ("Técnica y soporte", [
                ("¿Qué materiales utilizan para los moldes?", "Seleccionamos aceros de molde de calidad, como S136, NAK80, H13 y equivalentes, según la resina, el ciclo, la cavidad y la vida útil esperada."),
                ("¿Qué garantía ofrecen para los moldes?", "La garantía y el alcance de soporte se definen en la oferta del proyecto. También mantenemos disponibles los registros técnicos para facilitar el mantenimiento posterior."),
                ("¿Realizan envíos internacionales?", "Sí. Coordinamos embalaje y transporte internacional según el destino y el calendario del comprador, con documentación del proyecto para la entrega."),
                ("¿Cómo comienzo un proyecto con LEYA MOULD?", "Envíe el plano, muestra, material, cavidades, máquina y mercado de destino por correo electrónico o WhatsApp. Responderemos con las siguientes preguntas técnicas.")
            ])
        ]
        contact_title, contact_text = "¿Todavía tiene preguntas?", "Nuestro equipo está listo para ayudarle. Escríbanos y responderemos en un plazo de 24 horas."
        labels = ("Teléfono", "Correo electrónico", "WhatsApp", "WeChat")
        values = ("+86 136 0672 7715", EMAIL, "Chat con LEYA MOULD", "Consulte por WeChat")
    else:
        page_eyebrow = "HELP CENTER"
        page_title = "Frequently Asked <span class=\"reference-title-accent\">Questions</span>"
        page_subtitle = "Find quick answers to common questions about our plastic cap molds, auxiliary machines, ordering process, and more. Can't find what you're looking for? Contact us directly."
        groups = [
            ("Products & Capabilities", [
                ("What types of plastic cap molds does LEYA MOULD manufacture?", "We specialize in water and beverage cap molds, hot fill caps, edible oil caps, soy sauce and condiment closures, medical and cosmetic caps, flip-top, tamper-evident, sports, two-color, wide-mouth, motor oil, 5-gallon, pull-ring and fully custom closure molds."),
                ("Do you provide auxiliary machines along with cap molds?", "Yes. We can coordinate cap lining, folding, slitting, pad printing, wadding and combined folding and slitting machines to complete an integrated production cell."),
                ("Can you design a custom cap mold for my unique closure design?", "Absolutely. Provide your 2D/3D drawings or a sample cap and our engineering team will review the geometry, material, cavity plan, machine interface and trial requirements before confirming the design.")
            ]),
            ("Ordering & Delivery", [
                ("What information do I need to provide to get a mold quotation?", "To prepare an accurate quotation, we typically need the cap type, 2D/3D design drawings, material, cavity number, injection machine specifications, target production volume and any special requirements such as tamper-evident features or hot runner preferences."),
                ("What is the typical lead time for a new cap mold?", "Lead times depend on mold complexity and cavity count. A standard sample mold often requires 15–25 days, while multi-cavity production molds typically require 35–55 days. A detailed timeline is confirmed with your quotation."),
                ("Do you offer mold trials and sample testing before shipment?", "Yes. Every project includes trial planning, dimensional checks and sample review before shipment. Approved trial results and revision notes remain connected to the tooling handover."),
                ("What payment terms do you accept?", "Payment terms are confirmed in the project quotation according to scope, schedule and commercial requirements. Our team can discuss a practical structure for each order.")
            ]),
            ("Technical & Support", [
                ("What materials are used for your cap molds?", "We select quality mold steels such as S136, NAK80, H13 and equivalent grades according to the resin, cycle target, cavity plan and expected service life."),
                ("What is the warranty on your cap molds?", "Warranty scope and support terms are defined in the project quotation. We also keep technical records available to make maintenance and future support practical."),
                ("Do you ship molds internationally?", "Yes. We coordinate export packing and international shipping according to the destination and schedule, with the approved project documentation prepared for handover."),
                ("How do I start a project with LEYA MOULD?", "Contact us by email or WhatsApp with the drawing, sample, material, cavity plan, machine information and destination market. We will reply with the next technical questions.")
            ])
        ]
        contact_title, contact_text = "Still Have Questions?", "Our team is ready to help. Reach out and we'll respond within 24 hours."
        labels = ("Phone", "Email", "WhatsApp", "WeChat")
        values = ("+86 136 0672 7715", EMAIL, "Chat with LEYA MOULD", "Ask about WeChat")

    structured = structured_page_copy(locale, "/faq/")
    structured_groups = structured.get("groups")
    if isinstance(structured_groups, list) and structured_groups:
        reviewed_groups = []
        for group in structured_groups[:8]:
            if not isinstance(group, dict):
                continue
            group_title = str(group.get("title") or "").strip()
            if locale == "es":
                group_title = spanish_ui_text(group_title)
            pairs = []
            for entry in (group.get("items") if isinstance(group.get("items"), list) else [])[:12]:
                if not isinstance(entry, dict):
                    continue
                question = str(entry.get("question") or "").strip()
                answer = str(entry.get("answer") or "").strip()
                if locale == "es":
                    question, answer = spanish_ui_text(question), spanish_ui_text(answer)
                if question and answer:
                    pairs.append((question, answer))
            if group_title and pairs:
                reviewed_groups.append((group_title, pairs))
        if reviewed_groups:
            groups = reviewed_groups
    if structured.get("eyebrow"):
        page_eyebrow = spanish_ui_text(str(structured["eyebrow"])) if locale == "es" else str(structured["eyebrow"])
    if structured.get("title"):
        page_title = esc(str(structured["title"]))
    if structured.get("subtitle"):
        page_subtitle = spanish_ui_text(str(structured["subtitle"])) if locale == "es" else str(structured["subtitle"])

    prefix = '<section class="reference-banner reference-banner--compact"><img src="' + legacy_media_url('/upload/Banner/pheader-faq.jpg') + '" alt="LEYA MOULD FAQ" loading="eager" decoding="async"></section>'
    prefix += '<nav class="reference-breadcrumb faq-breadcrumb" aria-label="Breadcrumb"><div class="shell"><a href="' + local_link(locale, "/") + '">' + esc(text(locale, "home")) + '</a><span>›</span><span>' + esc("FAQs" if locale == "en" else "Preguntas frecuentes") + '</span></div></nav>'
    header_html = '<header class="page-header"><span class="badge">' + esc(page_eyebrow) + '</span><h1>' + page_title + '</h1><p class="subtitle">' + esc(page_subtitle) + '</p></header>'
    item_index = 0
    groups_html = []
    for group_title, pairs in groups:
        rows = []
        for question, answer in pairs:
            item_index += 1
            # Native details keep every answer visible to crawlers and
            # keyboard users without depending on a client-side click script.
            rows.append('<details class="faq-item"><summary class="faq-question">' + esc(question) + '<span class="icon" aria-hidden="true">+</span></summary><div class="faq-answer"><p>' + esc(answer) + '</p></div></details>')
        groups_html.append('<section class="faq-group"><h2 class="faq-group-title">' + esc(group_title) + '</h2><div class="faq-list">' + ''.join(rows) + '</div></section>')
    phone_svg = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6.62 10.79a15.05 15.05 0 0 0 6.59 6.59l2.2-2.2a1 1 0 0 1 1.02-.24 11.36 11.36 0 0 0 3.57.57 1 1 0 0 0 1 1V20a1 1 0 0 1-1 1A17 17 0 0 1 3 4a1 1 0 0 1 1-1h3.5a1 1 0 0 1 1 1 11.36 11.36 0 0 0 .57 3.57 1 1 0 0 0-.24 1.02z"></path></svg>'
    mail_svg = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 4H4a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V6a2 2 0 0 0-2-2zm0 4-8 5-8-5V6l8 5 8-5v2z"></path></svg>'
    chat_svg = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20.5 11.2a8.4 8.4 0 0 1-12.4 7.4L4 20l1.4-4A8.4 8.4 0 1 1 20.5 11.2Z"></path></svg>'
    contact_cards = ''.join('<a class="contact-card" href="' + href + '"><span class="icon-circle' + (' whatsapp' if index == 2 else (' wechat' if index == 3 else '')) + '">' + icon + '</span><div class="info"><span class="label">' + esc(label) + '</span><span class="value">' + esc(value) + '</span></div></a>' for index, (label, value, href, icon) in enumerate(((labels[0], values[0], "tel:+8613606727715", phone_svg), (labels[1], values[1], "mailto:" + EMAIL, mail_svg), (labels[2], values[2], WA_URL, chat_svg), (labels[3], values[3], localized_href(locale, "/contact/"), chat_svg))))
    contact_html = shared_cta(locale, "faq", title_override=contact_title, text_override=contact_text)
    faq_schema = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "@id": ORIGIN + localized_href(locale, "/faq/") + "#faq",
        "url": ORIGIN + localized_href(locale, "/faq/"),
        "inLanguage": locale,
        "mainEntity": [
            {"@type": "Question", "name": question,
             "acceptedAnswer": {"@type": "Answer", "text": answer}}
            for _group_title, pairs in groups for question, answer in pairs
        ],
    }
    schema_html = '<script type="application/ld+json">' + json.dumps(faq_schema, ensure_ascii=False).replace("</", "<\\/") + '</script>'
    return '<div class="faq-route">' + prefix + '<div class="faq-page" data-faq-page>' + header_html + ''.join(groups_html) + contact_html + '</div>' + schema_html + '</div>'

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


