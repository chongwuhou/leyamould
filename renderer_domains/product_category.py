"""Detailed cap-mould category pages for the LEYA MOULD public catalogue.

The reference site uses the same editorial rhythm on each category page: a
hero with production metrics, product cards, engineering advantages, process
evidence, samples, trials, quality checks, FAQs and a contact CTA.  This
module keeps that page-specific content outside the shared site header/footer
renderer so the catalogue can grow without changing the water-cup backend
contracts.
"""
from __future__ import annotations

import re

from i18n.product import spanish_model_description, spanish_model_text
from i18n.ui import spanish_ui_copy, spanish_ui_text


from .product_category_data import DETAILS, REFERENCE_HERO_DESCRIPTIONS, REFERENCE_ORIGIN, _MEDIA_MAP, _spec

def _asset(path: str) -> str:
    if path.startswith(("http://", "https://", "/assets/")):
        full = path
    else:
        full = REFERENCE_ORIGIN + path
    return _MEDIA_MAP.get(full, full)


from .product_category_content import (
    _category_payload, _category_rows, _category_text, _project_brief,
    _structured_faqs, _structured_sections, _structured_text,
)

def _lang(locale: str, key: str) -> str:
    values = {
        "en": {"our_products": "Our Products", "advantages": "Why Our Moulds", "technology": "Technology", "samples": "Samples", "videos": "Mould Trials", "quality": "Quality", "faq": "Common Questions", "feedback": "Client Feedback", "contact": "Start Your Mould Project", "learn": "Learn More →", "quote": "Request a Quote", "home": "Home", "cap_mould": "Cap Mould", "brief": "Plan the mould correctly", "scenarios": "Where it is used", "parameters": "Buyer parameters", "quote_info": "Before requesting a quote", "sources": "Standards and references", "evidence_note": "Evidence note"},
        "es": {"our_products": "Nuestros productos", "advantages": "Por qué nuestros moldes", "technology": "Tecnología", "samples": "Muestras", "videos": "Pruebas del molde", "quality": "Calidad", "faq": "Preguntas frecuentes", "feedback": "Opiniones de clientes", "contact": "Inicie su proyecto", "learn": "Ver detalles →", "quote": "Solicitar cotización", "home": "Inicio", "cap_mould": "Moldes de tapas", "brief": "Defina correctamente el molde", "scenarios": "Aplicaciones", "parameters": "Parámetros del comprador", "quote_info": "Antes de solicitar una cotización", "sources": "Normas y referencias", "evidence_note": "Nota de evidencia"},
    }
    return values.get(locale, values["en"]).get(key, values["en"].get(key, key))

def _catalog_text(item: dict, locale: str, key: str, strict: bool = False) -> str:
    if locale == "es":
        translated = item.get(key + "Es")
        if isinstance(translated, str) and translated.strip():
            return spanish_ui_text(translated.strip())
        if strict:
            return ""
    value = str(item.get(key) or "")
    return spanish_ui_text(value) if locale == "es" else value

def _model_text(item: dict, locale: str, key: str) -> str:
    """Read reviewed per-locale model copy, falling back to source English."""
    translations = item.get("translations") if isinstance(item.get("translations"), dict) else {}
    localized = translations.get(locale) if isinstance(translations.get(locale), dict) else {}
    value = localized.get(key)
    if isinstance(value, str) and value.strip():
        if locale == "es":
            return spanish_model_text(value) if key in {"title", "alt"} else spanish_model_description(value)
        return value.strip()
    source = str(item.get(key) or "").strip()
    if locale == "es":
        if key in {"title", "alt"}:
            return spanish_model_text(source)
        if key == "description":
            return spanish_model_description(source)
    return source


def render_model_reference_section(locale: str, models: list[dict], helpers: dict, heading: str | None = None) -> str:
    """Render imported HMould model references inside the existing catalogue shell.

    The records are labelled as references so a catalogue image or model name
    never silently becomes an unverified LEYA production claim. Each card still
    feeds the existing enquiry route, preserving the site's current conversion
    and admin workflow.
    """
    if not models:
        return ""
    esc = helpers["esc"]
    href = helpers["localized_href"]
    image = helpers["image"]
    es = locale == "es"
    section_heading = heading or ("Referencias de modelos" if es else "Model References")
    section_copy = (
        "Modelos de referencia organizados para revisar geometría, cavidades, máquina y evidencia antes de cotizar."
        if es else
        "Imported model references organised for a technical review of geometry, cavities, machine interface and evidence before quotation."
    )
    inquire = "Consultar este modelo →" if es else "Discuss this model →"
    source_label = "Referencia HMould" if es else "HMould reference"
    cards = []
    for model in models:
        title = _model_text(model, locale, "title") or "Model reference"
        alt = _model_text(model, locale, "alt") or title
        model_url = href(locale, "/contact/?model=" + str(model.get("slug") or "") + "#inquiry")
        model_image = str(model.get("image") or "/assets/mould-placeholder.svg")
        description = _model_text(model, locale, "description")
        pdf_url = str(model.get("pdfUrl") or model.get("pdf_url") or "").strip()
        pdf_link = ('<a class="mould-model-card__pdf" href="' + esc(pdf_url) + '" target="_blank" rel="noopener">' + esc("Ficha PDF" if es else "PDF datasheet") + '</a>') if re.match(r"^(?:/media/|https://)", pdf_url) else ""
        cards.append(
            '<article class="mould-model-card">'
            '<div class="mould-model-card__image">' + image(model_image, alt) + '</div>'
            '<div class="mould-model-card__body">'
            '<span class="mould-model-card__source">' + esc(source_label) + '</span>'
            '<h3>' + esc(title) + '</h3>'
            '<p>' + esc(description if not es else "Referencia de catálogo para revisar geometría, cavidades, máquina y requisitos de producción.") + '</p>'
            '<a href="' + esc(model_url) + '">' + esc(inquire) + '</a>' + pdf_link
            + '</div></article>'
        )
    return (
        '<section class="mould-model-references" id="model-references">'
        '<div class="mould-detail-container">'
        '<div class="mould-section-heading"><span>' + esc(section_heading.upper()) + '</span>'
        '<h2>' + esc(section_heading) + '</h2><p>' + esc(section_copy) + '</p><i></i></div>'
        '<div class="mould-model-grid">' + ''.join(cards) + '</div>'
        '</div></section>'
    )


def render_category_page(locale: str, item: dict, helpers: dict) -> str:
    """Render a full reference-style page while reusing shared site helpers."""
    esc = helpers["esc"]
    href = helpers["localized_href"]
    strict_d1 = bool(helpers.get("strict_d1"))
    # D1 can add a reviewed family without a Python deploy.  Unknown families
    # use the same DOM/CSS contract with conservative copy and no invented
    # media; existing families continue to use their rich reference spec.
    details = DETAILS.get(item["slug"])
    image = ""
    body = ""
    if strict_d1:
        # DETAILS is a clean-checkout reference fixture. It must never supply
        # business copy to a production page when a D1 field is absent.
        details = _spec("", "", "", "", [], [], [], ("", []), [], [], [], [], [])
    if details is None:
        title = str(item.get("title") or item.get("name") or item.get("slug") or "Custom Mould").strip()
        image = str(item.get("image") or "/assets/catalog/catalog-placeholder.webp").strip()
        description = str(item.get("description") or item.get("short") or "Custom plastic packaging moulds engineered around the buyer's drawing, material and production target.").strip()
        details = _spec(
            title, "Cap Mould", "Solutions", image,
            [("Custom", "Project Format"), ("DFM", "Technical Review"), ("QC", "Inspection"), ("5M+", "Mould Life")],
            [(title, image, description)],
            [("Precision Engineering", "The tooling brief connects the part drawing, material, machine and quality target."),
             ("Documented Trials", "Samples and inspection evidence remain attached to the project handover.")],
            ("Engineering for Your Mould", [("Design Review", description, image, ["Drawing review", "Material check", "Trial approval"])]),
            [image], [("Dimensional Inspection", "Critical dimensions are checked against the approved drawing."), ("Trial Samples", "Agreed samples guide the final approval.")],
            [("Can you review a custom mould?", "Yes. Send the drawing, sample, material and production target for a technical review."), ("Do you provide trial samples?", "Agreed trial samples and inspection evidence are included before handover.")],
            [], [])
    if locale == "es":
        # D1 is still the production source, but older Spanish rows can carry
        # English baseline fragments inside structured cards (for example
        # ``reported for each cavity``).  Clean the visible Spanish branch at
        # the shared renderer boundary so production never publishes mixed
        # language copy, while preserving media paths and identifiers.
        details = spanish_ui_copy(details)
    category = _category_payload(item, locale)
    if locale == "es":
        # Apply the same boundary normalization to D1 category fields.  This
        # does not replace D1 values or fall back to English; it only translates
        # legacy English fragments in the selected Spanish record.
        category = spanish_ui_copy(category)
    hero_data = category.get("hero") if isinstance(category.get("hero"), dict) else {}
    title = _catalog_text(item, locale, "title", strict_d1)
    description = _catalog_text(item, locale, "description", strict_d1)
    detail = _structured_text(item, locale, "body", _catalog_text(item, locale, "detail", strict_d1), strict_d1)
    hero_title_text = _category_text(hero_data, "title", "" if strict_d1 else details["hero_title"])
    hero_accent = _category_text(hero_data, "accent", "" if strict_d1 else details["hero_accent"])
    hero_subtitle = _category_text(hero_data, "subtitle", "" if strict_d1 else details["hero_subtitle"])
    hero_image = _category_text(hero_data, "image", "" if strict_d1 else details["hero_image"])
    if locale == "es":
        # The reference template splits the hero into three visual spans. A
        # literal word-by-word conversion of the English spans can produce
        # awkward fragments (for example “sanitaria sanitaria envases”). Keep
        # the Spanish headline as reviewed family copy instead.
        spanish_hero = {
            "mineral-water-closure-cap-molds": ("Moldes de tapas de agua y bebidas", "Soluciones", "para líneas de alta producción"),
            "five-gallon-water-cap-mould": ("Molde de tapas de 5 galones", "Soluciones", "para botellas reutilizables de 18,9 litros"),
            "oil-bottle-cap-mould": ("Molde de tapas para aceite comestible", "Soluciones", "para envases de aceite"),
            "flip-top-caps-mould": ("Molde de tapas abatibles", "para", "envases cosméticos"),
            "engine-oil-cap-mould": ("Molde de tapas para aceite de motor", "para", "fluidos de automoción"),
            "food-packaging-cap-mould": ("Molde de tapas para envases alimentarios", "para", "productos seguros y frescos"),
            "medical-cap-mould": ("Molde de tapas médicas", "para", "envases sanitarios estériles"),
            "personal-care-cap-mould": ("Molde de tapas para cuidado personal", "para", "marcas de belleza e higiene"),
            "functional-cap-mould": ("Molde de tapas funcionales", "para", "cierres multicomponente"),
            "plastic-handle-cap-mould": ("Molde de asas de plástico", "para", "transporte duradero de botellas"),
            "wine-cap-mould": ("Molde de tapas para vino", "para", "bebidas espirituosas y especiales"),
            "pet-preform-mould": ("Moldes de preformas PET", "para", "envases de bebidas y aceites"),
            "blow-bottle-mould": ("Moldes de soplado de botellas", "para", "envases PET y formas especiales"),
        }
        if item["slug"] in spanish_hero:
            hero_title_text, hero_accent, hero_subtitle = spanish_hero[item["slug"]]
    image = hero_image
    stats = _category_rows(hero_data.get("stats"), [{"number": number, "label": label} for number, label in details["stats"]], 8)
    reference_description = _category_text(category, "heroDescriptionEs" if locale == "es" else "heroDescription", "" if strict_d1 else (detail or description))
    if locale == "es" and not strict_d1 and not reference_description:
        reference_description = _catalog_text(item, locale, "description") or detail or description
    hero_title = esc(hero_title_text) + ' <span class="highlight">' + esc(hero_accent) + '</span> ' + esc(hero_subtitle)
    hero = '<section class="mould-detail-hero" style="--mould-hero:url(\'' + esc(_asset(hero_image)) + '\')"><div class="mould-detail-container"><h1>' + hero_title + '</h1><p class="mould-hero-subtitle">' + esc(reference_description) + '</p><a href="#contact" class="mould-hero-cta">' + esc(_lang(locale, "quote")) + ' →</a><div class="mould-hero-stats">' + ''.join('<div class="mould-hero-stat"><div class="number">' + esc(str(row.get("number") or "")) + '</div><div class="label">' + esc(str(row.get("label") or "")) + '</div></div>' for row in stats) + '</div></div></section>'
    hero = hero.replace('class="mould-detail-hero"', 'class="mould-detail-hero mould-detail-hero--' + item["slug"] + '"', 1)
    crumb = '<nav class="mould-breadcrumb" aria-label="Breadcrumb"><div class="mould-detail-container"><a href="' + href(locale, "/") + '">' + esc(_lang(locale, "home")) + '</a><span>/</span><a href="' + href(locale, "/Plastic-cap-mold.html") + '">' + esc(_lang(locale, "cap_mould")) + '</a><span>/</span><span>' + esc(title) + '</span></div></nav>'

    product_rows = _category_rows(category.get("products"), [{"title": title, "image": image, "body": body} for title, image, body in details["products"]], 12)
    if locale == "es":
        product_rows = spanish_ui_copy(product_rows)
    products_heading = _category_text(category, "productsTitle", "" if strict_d1 else hero_title_text + " " + hero_accent + " Types")
    if locale == "es":
        products_heading = spanish_ui_text(products_heading)
    products = '<section class="mould-products" id="products"><div class="mould-detail-container"><div class="mould-section-heading"><span>' + esc(_lang(locale, "our_products")) + '</span><h2>' + esc(products_heading) + '</h2><p>' + esc(detail) + '</p><i></i></div><div class="mould-products-grid">'
    for row in product_rows:
        product_title = str(row.get("title") or "").strip()
        product_image = str(row.get("image") or "").strip()
        product_desc = str(row.get("body") or row.get("description") or "").strip()
        products += '<a href="#contact" class="mould-product-card"><div class="mould-card-img">' + helpers["image"](_asset(product_image), product_title) + '</div><div class="mould-card-body"><h3>' + esc(product_title) + '</h3><p>' + esc(product_desc) + '</p><span>' + esc(_lang(locale, "learn")) + '</span></div></a>'
    products += '</div></div></section>'
    model_references = render_model_reference_section(
        locale,
        [row for row in helpers.get("hmould_models", []) if row.get("family") == item["slug"]],
        helpers,
    )

    # Buyer brief fields are authored per family and per locale in D1.  They
    # deliberately stay separate from the visual advantages/technology cards:
    # a buyer can scan the application, input requirements and quotation
    # checklist without mistaking an industry reference for a LEYA guarantee.
    brief_data = _project_brief(category)
    brief_blocks = []
    for heading_key, rows, icon in (("scenarios", brief_data["scenarios"], "01"), ("parameters", brief_data["parameters"], "02")):
        if not rows:
            continue
        cards = ''.join('<article class="mould-advantage-card"><div class="mould-adv-icon">' + esc(icon) + '</div><h4>' + esc(str(row["title"])) + '</h4><p>' + esc(str(row["body"])) + '</p></article>' for row in rows)
        brief_blocks.append('<div class="mould-brief-column"><h3>' + esc(_lang(locale, heading_key)) + '</h3><div class="mould-advantages-grid mould-brief-grid">' + cards + '</div></div>')
    checklist = brief_data["quoteChecklist"]
    if checklist:
        list_html = ''.join('<li>✓ ' + esc(row) + '</li>' for row in checklist)
        brief_blocks.append('<div class="mould-brief-column"><h3>' + esc(_lang(locale, "quote_info")) + '</h3><ul class="mould-brief-checklist">' + list_html + '</ul></div>')
    source_html = ''
    if brief_data["sources"]:
        source_items = []
        for source in brief_data["sources"]:
            url = source["url"]
            if not re.match(r"^https://", url):
                continue
            note = (' <span>' + esc(source["note"]) + '</span>') if source["note"] else ''
            source_items.append('<li><a href="' + esc(url) + '" target="_blank" rel="noopener noreferrer">' + esc(source["label"]) + '</a>' + note + '</li>')
        if source_items:
            source_html = '<div class="mould-brief-sources"><h3>' + esc(_lang(locale, "sources")) + '</h3><ul>' + ''.join(source_items) + '</ul></div>'
    evidence_note = brief_data["evidenceNote"]
    brief = ''
    if brief_blocks or source_html or evidence_note:
        note_html = '<p class="mould-brief-note"><strong>' + esc(_lang(locale, "evidence_note")) + ':</strong> ' + esc(evidence_note) + '</p>' if evidence_note else ''
        brief = '<section class="mould-project-brief" id="project-brief"><div class="mould-detail-container"><div class="mould-section-heading"><span>' + esc(_lang(locale, "brief")) + '</span><h2>' + esc(title) + '</h2><p>' + esc(detail) + '</p><i></i></div><div class="mould-brief-grid-wrap">' + ''.join(brief_blocks) + '</div>' + source_html + note_html + '</div></section>'

    advantage_rows = _category_rows(category.get("advantages"), [{"title": adv_title, "body": adv_text} for adv_title, adv_text in details["advantages"]], 12)
    advantages_title = _category_text(category, "advantagesTitle", "" if strict_d1 else "Key Advantages of Our " + title)
    advantages_body = _category_text(category, "advantagesBody", "" if strict_d1 else "Engineered for repeatable production, stable quality and a clear technical handover.")
    if locale == "es":
        advantages_title, advantages_body = spanish_ui_text(advantages_title), spanish_ui_text(advantages_body)
    advantages = '<section class="mould-advantages" id="advantages"><div class="mould-detail-container"><div class="mould-section-heading"><span>' + esc(_lang(locale, "advantages")) + '</span><h2>' + esc(advantages_title) + '</h2><p>' + esc(advantages_body) + '</p><i></i></div><div class="mould-advantages-grid">'
    for row in advantage_rows:
        advantages += '<article class="mould-advantage-card"><div class="mould-adv-icon">✓</div><h4>' + esc(str(row.get("title") or "")) + '</h4><p>' + esc(str(row.get("body") or row.get("description") or "")) + '</p></article>'
    advantages += '</div></div></section>'

    category_technology = category.get("technology") if isinstance(category.get("technology"), dict) else {}
    technology_fallback = [{"title": row[0], "body": row[1], "image": row[2], "bullets": row[3]} for row in details["technology"][1]]
    structured_technology = _category_rows(category_technology.get("items"), technology_fallback, 8)
    tech_heading = _category_text(category_technology, "title", "" if strict_d1 else details["technology"][0])
    if locale == "es":
        structured_technology = spanish_ui_copy(structured_technology)
        tech_heading = spanish_ui_text(tech_heading)
    tech = '<section class="mould-technology" id="technical"><div class="mould-detail-container"><div class="mould-section-heading"><span>' + esc(_lang(locale, "technology")) + '</span><h2>' + esc(tech_heading) + '</h2><i></i></div>'
    for index, row in enumerate(structured_technology):
        tech_title = str(row.get("title") or "")
        tech_text = str(row.get("body") or "")
        tech_image = str(row.get("image") or "")
        bullets = row.get("bullets") if isinstance(row.get("bullets"), list) else []
        media = '<div class="mould-tech-image">' + helpers["image"](_asset(tech_image), tech_title) + '</div>'
        copy = '<div class="mould-tech-copy"><h3>' + esc(tech_title) + '</h3><p>' + esc(tech_text) + '</p><ul>' + ''.join('<li>✓ ' + esc(bullet) + '</li>' for bullet in bullets) + '</ul></div>'
        tech += '<div class="mould-tech-grid' + (' mould-tech-grid--reverse' if index % 2 else '') + '">' + (copy + media if index % 2 else media + copy) + '</div>'
    tech += '</div></section>'

    sample_rows = _category_rows(category.get("samples"), [{"image": sample} for sample in details["samples"]], 24)
    if locale == "es":
        sample_rows = spanish_ui_copy(sample_rows)
    samples_title = _category_text(category, "samplesTitle", "" if strict_d1 else title + " Gallery")
    samples_body = _category_text(category, "samplesBody", "" if strict_d1 else "Click any image to enlarge. Samples and reference parts are shown for technical discussion.")
    if locale == "es":
        samples_title, samples_body = spanish_ui_text(samples_title), spanish_ui_text(samples_body)
    samples = '<section class="mould-samples" id="samples"><div class="mould-detail-container"><div class="mould-section-heading"><span>' + esc(_lang(locale, "samples")) + '</span><h2>' + esc(samples_title) + '</h2><p>' + esc(samples_body) + '</p><i></i></div><div class="mould-samples-grid">'
    for row in sample_rows:
        sample = str(row.get("image") or "").strip()
        sample_alt = str(row.get("alt") or (title + " sample")).strip()
        samples += '<button class="mould-sample" type="button" data-mould-lightbox="' + esc(_asset(sample)) + '">' + helpers["image"](_asset(sample), sample_alt) + '</button>'
    samples += '</div></div></section>'

    video_rows = _category_rows(category.get("videos"), [{"videoId": video_id, "title": video_title} for video_id, video_title in details["videos"]], 24)
    if locale == "es":
        video_rows = spanish_ui_copy(video_rows)
    videos = ''
    if video_rows:
        videos_title = _category_text(category, "videosTitle", "" if strict_d1 else title + ' Trial Videos')
        videos_body = _category_text(category, "videosBody", "" if strict_d1 else "Watch the mould trial and production references in full screen.")
        if locale == "es":
            videos_title, videos_body = spanish_ui_text(videos_title), spanish_ui_text(videos_body)
        videos = '<section class="mould-videos" id="videos"><div class="mould-detail-container"><div class="mould-section-heading"><span>' + esc(_lang(locale, "videos")) + '</span><h2>' + esc(videos_title) + '</h2><p>' + esc(videos_body) + '</p><i></i></div><div class="mould-videos-grid">'
        for row in video_rows:
            video_id = str(row.get("videoId") or "").strip()
            video_title = str(row.get("title") or "").strip()
            if not video_id or not video_title:
                continue
            videos += '<button class="mould-video-card" type="button" data-mould-video="' + esc(video_id) + '"><div class="mould-video-thumb"><img src="https://img.youtube.com/vi/' + esc(video_id) + '/mqdefault.jpg" alt="' + esc(video_title) + '"><b>▶</b></div><span>' + esc(video_title) + '</span></button>'
        videos += '</div></div></section>'

    quality_rows = _category_rows(category.get("quality"), [{"title": q, "body": a} for q, a in details["quality"]], 12)
    if locale == "es":
        quality_rows = spanish_ui_copy(quality_rows)
    quality_title = _category_text(category, "qualityTitle", "" if strict_d1 else "Quality Control & Inspection")
    quality_body = _category_text(category, "qualityBody", "" if strict_d1 else "Every mould passes a documented inspection path before shipment.")
    if locale == "es":
        quality_title, quality_body = spanish_ui_text(quality_title), spanish_ui_text(quality_body)
    quality = '<section class="mould-quality" id="quality"><div class="mould-detail-container"><div class="mould-section-heading"><span>' + esc(_lang(locale, "quality")) + '</span><h2>' + esc(quality_title) + '</h2><p>' + esc(quality_body) + '</p><i></i></div><div class="mould-quality-list">' + ''.join('<article><b>✓</b><h4>' + esc(str(row.get("title") or "")) + '</h4><p>' + esc(str(row.get("body") or "")) + '</p></article>' for row in quality_rows) + '</div></div></section>'

    faq_pairs = helpers.get("d1_faqs")
    if not isinstance(faq_pairs, list):
        faq_pairs = _structured_faqs(item, locale, details["faqs"], strict_d1)
    if locale == "es":
        faq_pairs = spanish_ui_copy(faq_pairs)
    faq_rows = ''.join('<details><summary>' + esc(q) + '</summary><p>' + esc(a) + '</p></details>' for q, a in faq_pairs)
    # Category structured copy is not a customer-review ledger. Only the
    # publication-filtered D1 review rows passed by the shared builder may be
    # rendered here; otherwise the section stays transparently empty.
    testimonial_rows = list(helpers.get("verified_reviews") or [])[:12]
    if locale == "es":
        testimonial_rows = spanish_ui_copy(testimonial_rows)
    feedback = ''.join('<article class="mould-testimonial"><p>“' + esc(str(row.get("quote") or "")) + '”</p><b>' + esc(str(row.get("author") or "")) + '</b><span>' + esc(str(row.get("country") or "")) + '</span></article>' for row in testimonial_rows)
    feedback_title = _category_text(category, "feedbackTitle", "" if strict_d1 else "What Buyers Say")
    if locale == "es":
        feedback_title = spanish_ui_text(feedback_title)
    # Reviews are a separate verified D1 ledger. Never leave an empty
    # testimonial promise on a product page: until a source-backed review is
    # published, the FAQ column uses the full width of the module.
    feedback_column = ""
    if testimonial_rows:
        feedback_column = '<div><div class="mould-section-heading mould-section-heading--left"><span>' + esc(_lang(locale, "feedback")) + '</span><h2>' + esc(feedback_title) + '</h2><i></i></div><div class="mould-testimonials">' + feedback + '</div></div>'
    grid_class = "mould-faq-grid" + (" mould-faq-grid--single" if not testimonial_rows else "")
    faq = '<section class="mould-faq" id="faq"><div class="mould-detail-container"><div class="' + grid_class + '"><div><div class="mould-section-heading mould-section-heading--left"><span>' + esc(_lang(locale, "faq")) + '</span><h2>' + esc(title) + ' FAQ</h2><i></i></div><div class="mould-faq-list">' + faq_rows + '</div></div>' + feedback_column + '</div></div></section>'

    shared_cta = helpers.get("shared_cta")
    fallback_cta_copy = "Envíenos su dibujo, muestra, material objetivo, plan de cavidades y mercado de entrega. Le responderemos con las próximas preguntas técnicas." if locale == "es" else "Send us your drawing, sample, target material, cavity plan and delivery market. We will reply with the next technical questions."
    if strict_d1 and not shared_cta:
        raise RuntimeError("Strict D1 category CTA helper missing")
    cta = shared_cta(locale, "category", element_id="contact") if shared_cta else '<section class="mould-cta" id="contact"><div class="mould-detail-container"><div class="mould-cta-box"><h2>' + esc(_lang(locale, "contact")) + '</h2><p>' + esc(fallback_cta_copy) + '</p><div class="mould-cta-row"><a href="mailto:amyhu@leyamould.com" class="mould-cta-item">✉ amyhu@leyamould.com</a><a href="https://wa.me/8613606727715" class="mould-cta-item" target="_blank" rel="noopener">WhatsApp +8613606727715</a><a href="' + href(locale, "/contact/#inquiry") + '" class="mould-cta-item mould-cta-item--accent">' + esc(_lang(locale, "quote")) + ' →</a></div></div></div></section>'

    lightbox = '<div class="mould-lightbox" id="mould-lightbox" aria-hidden="true"><button type="button" aria-label="Close" data-mould-close>×</button><img alt=""></div><div class="mould-video-lightbox" id="mould-video-lightbox" aria-hidden="true"><button type="button" aria-label="Close" data-mould-video-close>×</button><iframe title="Mould trial video" allow="autoplay; encrypted-media" allowfullscreen></iframe></div><script>(()=>{const l=document.getElementById("mould-lightbox"),li=l?.querySelector("img"),v=document.getElementById("mould-video-lightbox"),f=v?.querySelector("iframe");const close=()=>{l?.classList.remove("active");v?.classList.remove("active");if(f)f.src=""};document.addEventListener("click",e=>{const s=e.target.closest("[data-mould-lightbox]");if(s&&li){li.src=s.dataset.mouldLightbox;l.classList.add("active")};const b=e.target.closest("[data-mould-video]");if(b&&f){f.src="https://www.youtube.com/embed/"+b.dataset.mouldVideo+"?autoplay=1&rel=0";v.classList.add("active")};if(e.target.closest("[data-mould-close],[data-mould-video-close]")||e.target===l||e.target===v)close()});document.addEventListener("keydown",e=>{if(e.key==="Escape")close()})})();</script>'
    return '<div class="mould-detail-page mould-detail-page--' + item["slug"] + '">' + hero + crumb + products + model_references + brief + advantages + tech + samples + videos + quality + faq + cta + lightbox + '</div>'

