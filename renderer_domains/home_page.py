"""Canonical site-page rendering domain."""
from __future__ import annotations
import html
import json
import os
import re
from pathlib import Path

def home(locale: str) -> str:
    cap = "https://www.cap-molds.com"
    managed_banners = effective_banners(locale)
    first_banner = managed_banners[0] if managed_banners else {
        "img": legacy_media_url("/upload/Banner/Plastic-flip-top-mold.jpg"),
        "link": localized_href(locale, "/products/"),
        "title": "Su fabricante de" if locale == "es" else "Your Trusted", "highlight": "moldes de tapas" if locale == "es" else "Plastic Cap Mould",
        "description": text(locale, "hero_text"), "alt": "LEYA MOULD precision machining reference",
        "cta": text(locale, "hero_primary")
    }
    hero_img = first_banner["img"]
    steel_img = legacy_media_url("/upload/Home/steel-quality.jpg")
    samples = ["water-cap", "csd-cap", "hotfill-cap", "oil-cap", "soysauce-cap", "pharma-cap", "disc-top-cap", "flip-top-cap", "tamper-evident-cap", "push-pull-cap", "pull-ring-cap", "two-shot-cap", "custom-cap", "wide-mouth-cap", "squeeze-sports-cap", "motor-oil-cap", "5-gallon-cap", "bottle-handle"]
    hero_tail = "" if managed_banners or locale == "es" else " Manufacturer"
    previous_slide = "Diapositiva anterior" if locale == "es" else "Previous slide"
    next_slide = "Diapositiva siguiente" if locale == "es" else "Next slide"
    slide_status = "Diapositiva 1 de 3" if locale == "es" else "Slide 1 of 3"
    hero = '<section class="hero hero-slider" data-hero tabindex="0" aria-label="' + esc(BRAND_DISPLAY) + '"><div class="hero__backdrop"></div><div class="hero__inner shell"><div class="hero__copy"><span class="eyebrow">' + esc(text(locale, "hero_eyebrow")) + '</span><h1 id="hero-title">' + esc(first_banner["title"]) + ' <span>' + esc(first_banner["highlight"]) + '</span>' + esc(hero_tail) + '</h1><p id="hero-description">' + esc(first_banner["description"]) + '</p><div class="actions"><a id="hero-cta" class="button button--round" href="' + esc(first_banner["link"]) + '">' + esc(first_banner["cta"]) + '</a><a class="button button--outline button--round" href="' + localized_href(locale, "/contact/#inquiry") + '">' + esc(text(locale, "hero_secondary")) + '</a></div><p class="hero__note">' + esc(text(locale, "hero_note")) + '</p></div><div class="hero__art"><a class="hero__art-link" href="' + esc(first_banner["link"]) + '" aria-label="' + esc(first_banner["alt"]) + '"><img id="hero-image" src="' + esc(hero_img) + '" alt="' + esc(first_banner["alt"]) + '" loading="eager" decoding="async"></a></div></div><button class="hero__arrow hero__arrow--prev" type="button" data-hero-nav="-1" aria-label="' + esc(previous_slide) + '">‹</button><button class="hero__arrow hero__arrow--next" type="button" data-hero-nav="1" aria-label="' + esc(next_slide) + '">›</button><div class="hero__controls"><button class="hero__dot active" data-hero-go="0" aria-pressed="true" type="button">01</button><button class="hero__dot" data-hero-go="1" aria-pressed="false" type="button">02</button><button class="hero__dot" data-hero-go="2" aria-pressed="false" type="button">03</button><span id="hero-status" class="sr-only" aria-live="polite">' + esc(slide_status) + '</span></div></section>'
    if managed_banners:
        managed_json = json.dumps(managed_banners, ensure_ascii=False).replace("</", "<\\/")
        hero += '<script type="application/json" id="xuyi-home-banners">' + managed_json + '</script>'
    advantage_fallback = [{"title": title, "body": desc} for title, desc in data(locale, "advantages")]
    advantage_items = structured_section_items(locale, "/", "advantages", advantage_fallback)
    advantages = ''.join('<article class="advantage-card"><span class="advantage-card__number">0' + str(i + 1) + '</span><h3>' + esc(str(item.get("title") or item.get("label") or "")) + '</h3><p>' + esc(str(item.get("body") or "")) + '</p></article>' for i, item in enumerate(advantage_items))
    adv = structured_section(locale, "/", "advantages", "Core Advantages of LEYA MOULD", "From mould design to trial delivery, we deliver value through engineering excellence and strict quality control.", "WHY CHOOSE US")
    advantages_section = '<section class="section section--advantages"><div class="shell">' + section_heading(locale, adv["eyebrow"], adv["title"], adv["body"]) + '<div class="advantage-grid">' + advantages + '</div></div></section>'
    # The homepage keeps the product-family showcase focused on the first
    # twelve families. The full catalogue and navigation continue to expose
    # every approved family, including the remaining bottle-tooling route.
    home_series = CAP_MOULD_SERIES[:12]
    catalog_count = len(home_series)
    products_copy = structured_section(locale, "/", "products", "Mould Product Families", "Explore " + str(catalog_count) + " specialized mould product families engineered for high-volume production, dimensional accuracy and long service life.", "OUR PRODUCTS")
    cap_products = '<section class="section cap-series-section"><div class="shell">' + section_heading(locale, products_copy["eyebrow"], products_copy["title"], products_copy["body"]) + '<div class="cap-series-grid">' + ''.join(cap_series_card(locale, item) for item in home_series) + '</div></div></section>'
    sample_items = structured_section_items(locale, "/", "samples", [{"id": s, "title": s.replace("-", " ").title(), "image": "/images/samples/" + s + ".jpg", "alt": s.replace("-", " ").title() + " reference sample"} for s in samples])
    sample_cards = ''.join('<a class="sample-card" href="' + localized_href(locale, str(item.get("link") or "/samples/")) + '"><img src="' + legacy_media_url(str(item.get("image") or "")) + '" alt="' + esc(str(item.get("alt") or item.get("title") or "LEYA MOULD sample")) + '" loading="lazy" decoding="async"><span>' + esc(str(item.get("title") or item.get("label") or "")) + '</span></a>' for item in sample_items)
    samples_copy = structured_section(locale, "/", "samples", "Plastic Cap Samples", "A wide variety of cap samples for beverage, food, pharma, personal-care and industrial closures. Use the arrows to browse the collection.", "SAMPLES GALLERY")
    previous_samples = "Muestras anteriores" if locale == "es" else "Previous samples"
    next_samples = "Muestras siguientes" if locale == "es" else "Next samples"
    samples_section = '<section class="section samples-section"><div class="shell">' + section_heading(locale, samples_copy["eyebrow"], samples_copy["title"], samples_copy["body"]) + '<div class="samples-track-wrap"><button class="samples-scroll samples-scroll--prev" type="button" data-samples-scroll="-1" aria-label="' + esc(previous_samples) + '">‹</button><div class="samples-track" data-samples-track>' + sample_cards + '</div><button class="samples-scroll samples-scroll--next" type="button" data-samples-scroll="1" aria-label="' + esc(next_samples) + '">›</button></div><div class="section__more"><a class="text-link" href="' + localized_href(locale, "/samples/") + '">' + esc(text(locale, "samples")) + ' →</a></div></div></section>'
    tech = structured_section(locale, "/", "technology", "Engineering Excellence Behind Every Mould", "Precision manufacturing, premium steel and documented controls for repeatable production.", "OUR TECHNOLOGY")
    tech_items = structured_section_items(locale, "/", "technology", [{"title": "Precision Manufacturing & Strict QC", "body": "Machining, EDM, inspection and trial evidence are reviewed against the approved tooling brief.", "bullets": ["Process review before manufacturing", "Documented inspection per approved scope"]}, {"title": "Material & Modular Design", "body": "Steel selection, heat treatment and modular inserts are matched to the part, machine and changeover requirements confirmed for the project.", "bullets": ["Material traceability where included in the project brief", "Delivery timing confirmed against the approved schedule"]}])
    first_tech = tech_items[0] if tech_items else {}
    second_tech = tech_items[1] if len(tech_items) > 1 else first_tech
    tech_list = lambda item: ''.join('<li>' + esc(str(bullet)) + '</li>' for bullet in (item.get("bullets") or [])[:8])
    first_tech_image = str(first_tech.get("image") or legacy_media_url("/upload/Home/precision-machining.jpg"))
    second_tech_image = str(second_tech.get("image") or legacy_media_url("/upload/Home/steel-quality.jpg"))
    technology = '<section class="section technology-section"><div class="shell"><div class="section__head tech-section-head"><div><span class="eyebrow">' + esc(tech["eyebrow"]) + '</span><h2 class="section__title">' + esc(tech["title"]) + '</h2><p class="copy-muted">' + esc(tech["body"]) + '</p><div class="section-line"></div></div></div><div class="tech-grid"><div class="tech-img">' + image(legacy_media_url(first_tech_image), str(first_tech.get("alt") or "Precision machining"), "lazy") + '</div><div class="tech-text"><h3>' + esc(str(first_tech.get("title") or "Precision Manufacturing & Strict QC")) + '</h3><p>' + esc(str(first_tech.get("body") or "")) + '</p><ul class="tech-list">' + tech_list(first_tech) + '</ul></div></div><div class="tech-grid tech-grid--second"><div class="tech-text"><h3>' + esc(str(second_tech.get("title") or "Material & Modular Design")) + '</h3><p>' + esc(str(second_tech.get("body") or "")) + '</p><ul class="tech-list">' + tech_list(second_tech) + '</ul></div><div class="tech-img">' + image(legacy_media_url(second_tech_image), str(second_tech.get("alt") or "Mould steel"), "lazy") + '</div></div></div></section>'
    process_fallback = [{"label": num, "title": title, "body": desc.replace(" →", "")} for num, title, desc in data(locale, "process_steps")]
    process_items = structured_section_items(locale, "/", "process", process_fallback)
    steps = ''.join('<article class="process-step"><div class="step-num">' + esc(str(item.get("label") or str(i + 1)).lstrip("0") or "0") + '</div><h4>' + esc(str(item.get("title") or "")) + '</h4><p>' + esc(str(item.get("body") or "")) + '</p></article>' for i, item in enumerate(process_items))
    process_copy = structured_section(locale, "/", "process", "Your Cap Mould Journey", "From your first drawing to delivery and technical support.", "HOW WE WORK")
    process = '<section class="section workflow-section"><div class="shell">' + section_heading(locale, process_copy["eyebrow"], process_copy["title"], process_copy["body"]) + '<div class="steps">' + steps + '</div></div></section>'
    # Keep the homepage testimonial module in the same compact three-card
    # carousel rhythm as the reference site. Nine reviews are available in
    # three slides instead of making the section into a tall nine-card stack.
    testimonial_rows = _review_rows(locale)
    testimonial_slides = []
    for slide_index in range(0, len(testimonial_rows), 3):
        cards = []
        for review in testimonial_rows[slide_index:slide_index + 3]:
            company = (' · ' + review["company"]) if review.get("company") else ''
            cards.append('<article class="testimonial-card"><p class="quote">&quot;' + esc(review["quote"]) + '&quot;</p><div class="author"><span>' + esc(review["author"] + company) + '</span></div></article>')
        active = " is-active" if slide_index == 0 else ""
        testimonial_slides.append('<div class="testimonial-slide' + active + '"><div class="testimonial-grid">' + ''.join(cards) + '</div></div>')
    testimonial_dots = ''.join('<button class="tdot' + (" active" if i == 0 else "") + '" type="button" data-testimonial-go="' + str(i) + '" aria-label="Go to review group ' + str(i + 1) + '" aria-pressed="' + ("true" if i == 0 else "false") + '"></button>' for i in range(len(testimonial_slides)))
    testimonial_script = '<script>(()=>{const root=document.querySelector("[data-testimonial-carousel]");if(!root)return;const track=root.querySelector(".testimonial-track"),dots=[...root.querySelectorAll("[data-testimonial-go]")];let index=0,timer;const go=i=>{index=(i+dots.length)%dots.length;track.style.transform="translateX(-"+(index*100)+"%)";dots.forEach((dot,n)=>{dot.classList.toggle("active",n===index);dot.setAttribute("aria-pressed",n===index?"true":"false")})};const start=()=>{clearInterval(timer);timer=setInterval(()=>go(index+1),6500)};dots.forEach((dot,n)=>dot.addEventListener("click",()=>{go(n);start()}));root.addEventListener("mouseenter",()=>clearInterval(timer));root.addEventListener("mouseleave",start);root.addEventListener("focusin",()=>clearInterval(timer));root.addEventListener("focusout",start);go(0);start()})();</script>'
    testimonial_copy = structured_section(locale, "/", "testimonials", "Trusted by Packaging Leaders Worldwide", "Reviewed customer feedback will appear here after source and publication review.", "TESTIMONIALS")
    if testimonial_rows:
        testimonials = '<section class="section testimonial-section"><div class="shell">' + section_heading(locale, testimonial_copy["eyebrow"], testimonial_copy["title"], testimonial_copy["body"]) + '<div class="testimonial-carousel" data-testimonial-carousel aria-label="Customer testimonials"><div class="testimonial-track">' + ''.join(testimonial_slides) + '</div><div class="testimonial-dots">' + testimonial_dots + '</div></div></div></section>' + testimonial_script
    else:
        # Do not publish an empty testimonial promise. The module returns only
        # after a review is explicitly published in D1 with source text.
        testimonials = ""
    ref_copy = structured_section(locale, "/", "references", "Built for repeatable production decisions.", "Mould structure, steel selection, inspection evidence and trial feedback stay connected through the project.", "ENGINEERING REFERENCE")
    ref_fallback = [{"label": "01", "title": "Precision manufacturing", "body": "Machining, EDM, fitting and assembly follow the approved tooling brief."}, {"label": "02", "title": "Material & modular design", "body": "Material traceability and modular inserts keep future changes practical."}, {"label": "03", "title": "Trial & inspection", "body": "Sample results, dimensional checks and agreed revisions guide handover."}]
    ref_items = structured_section_items(locale, "/", "references", ref_fallback)
    references = '<section class="section reference-section"><div class="shell">' + section_heading(locale, ref_copy["eyebrow"], ref_copy["title"], ref_copy["body"]) + '<div class="reference-grid">' + ''.join('<article><span>' + esc(str(item.get("label") or str(i + 1).zfill(2))) + '</span><h3>' + esc(str(item.get("title") or "")) + '</h3><p>' + esc(str(item.get("body") or "")) + '</p></article>' for i, item in enumerate(ref_items)) + '</div></div></section>'
    res_copy = structured_section(locale, "/", "resources", "Latest from LEYA MOULD", "Project notes, tooling updates and practical engineering guidance.", "NEWS & INSIGHTS")
    res_fallback = [{"label": "NEWS", "title": "Cap mould project notes", "body": "Follow new category material, sample references and production lessons.", "link": "/news/"}, {"label": "ENGINEERING", "title": "Lightweight closure design", "body": "Review the design questions that influence sealing, cooling and cycle goals.", "link": "/news/"}, {"label": "QUALITY", "title": "Inspection evidence", "body": "Keep dimensions, trial results and approved revisions connected.", "link": "/news/"}, {"label": "FAQ", "title": "Prepare a useful tooling enquiry", "body": "See the drawing, resin, machine and sample information that helps a quotation move faster.", "link": "/faq/"}, {"label": "VIDEO", "title": "Mould trial and review", "body": "Use the video area for future machine, trial and inspection media.", "link": "/video/"}, {"label": "CONTACT", "title": "Send your project brief", "body": "Tell LEYA MOULD what you are making and where the tooling must run.", "link": "/contact/#inquiry"}]
    res_items = structured_section_items(locale, "/", "resources", res_fallback)
    resources = '<section class="section section--soft resource-section"><div class="shell">' + section_heading(locale, res_copy["eyebrow"], res_copy["title"], res_copy["body"]) + '<div class="resource-grid">' + ''.join('<a class="resource-card" href="' + localized_href(locale, str(item.get("link") or "/news/")) + '"><span class="eyebrow">' + esc(str(item.get("label") or "")) + '</span><h3>' + esc(str(item.get("title") or "")) + '</h3><p>' + esc(str(item.get("body") or "")) + '</p><span class="text-link">' + esc(text(locale, "learn")) + '</span></a>' for item in res_items) + '</div></div></section>'
    return hero + advantages_section + cap_products + samples_section + technology + testimonials + process + resources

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


