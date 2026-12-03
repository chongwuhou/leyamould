"""LEYA renderer product domain.

This module owns render-time functions only.  It never reads D1/R2 directly;
the canonical facade binds the current D1 snapshot and owner overrides before
each call.  The binding keeps the historical import surface compatible while
allowing the domain to be tested and maintained independently.
"""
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


def catalog_support_sections(locale: str) -> str:
    """Render the supporting modules that exist on the reference catalogue page.

    The catalogue route used to stop after the product cards and video strip.
    Keep these modules in one renderer so the aggregate page stays complete,
    while the individual routes and the shared shell remain untouched.
    """
    route = "/Plastic-cap-mold.html"
    es = locale == "es"
    advantages_copy = structured_section(locale, route, "advantages")
    samples_copy = structured_section(locale, route, "samples")
    technology_copy = structured_section(locale, route, "technology")
    quality_copy = structured_section(locale, route, "quality")
    workflow_copy = structured_section(locale, route, "workflow")
    faq_copy = structured_section(locale, route, "faq")
    testimonial_copy = structured_section(locale, route, "testimonials")
    video_copy = structured_section(locale, route, "videos")
    if es:
        advantages_copy = spanish_ui_copy(advantages_copy)
        samples_copy = spanish_ui_copy(samples_copy)
        technology_copy = spanish_ui_copy(technology_copy)
        quality_copy = spanish_ui_copy(quality_copy)
        workflow_copy = spanish_ui_copy(workflow_copy)
        faq_copy = spanish_ui_copy(faq_copy)
        testimonial_copy = spanish_ui_copy(testimonial_copy)
        video_copy = spanish_ui_copy(video_copy)
    advantages_title, advantages_desc = advantages_copy["title"], advantages_copy["body"]
    samples_title, samples_desc = samples_copy["title"], samples_copy["body"]
    technology_title, technology_desc = technology_copy["title"], technology_copy["body"]
    quality_title, quality_desc = quality_copy["title"], quality_copy["body"]
    workflow_title, workflow_desc = workflow_copy["title"], workflow_copy["body"]
    faq_title, faq_desc = faq_copy["title"], faq_copy["body"]
    testimonial_title, testimonial_desc = testimonial_copy["title"], testimonial_copy["body"]

    advantage_items = [row for row in advantages_copy.get("items", []) if isinstance(row, dict)]
    advantages = ''.join('<article class="advantage-card"><span class="advantage-card__number">' + str(i + 1).zfill(2) + '</span><h3>' + esc(str(row.get("title") or row.get("label") or "")) + '</h3><p>' + esc(str(row.get("body") or "")) + '</p></article>' for i, row in enumerate(advantage_items))
    advantages_section = '<section id="catalog-advantages" class="section section--advantages"><div class="shell">' + section_heading(locale, advantages_copy.get("eyebrow") or ("WHY CHOOSE US" if not es else "POR QUÉ ELEGIRNOS"), advantages_title, advantages_desc) + '<div class="advantage-grid catalog-advantage-grid">' + advantages + '</div></div></section>'

    sample_rows = [row for row in samples_copy.get("items", []) if isinstance(row, dict)]
    sample_cards = ''.join('<button class="catalog-sample-item" type="button" data-sample-img="' + legacy_media_url(str(row.get("image") or "")) + '" aria-label="' + esc(str(row.get("alt") or row.get("title") or ("Muestra de tapa " if es else "Bottle cap sample"))) + '"><img src="' + legacy_media_url(str(row.get("image") or "")) + '" alt="' + esc(str(row.get("alt") or row.get("title") or "LEYA MOULD cap sample")) + '" loading="lazy" decoding="async"></button>' for row in sample_rows if row.get("image"))
    samples_section = '<section id="catalog-samples" class="section samples-section"><div class="shell">' + section_heading(locale, samples_copy.get("eyebrow") or ("CAP SAMPLES" if not es else "MUESTRAS DE TAPAS"), samples_title, samples_desc) + '<div class="catalog-sample-grid" id="catalogSampleGrid">' + sample_cards + '</div></div></section><div class="catalog-lightbox" id="catalogLightbox" aria-hidden="true"><button type="button" class="catalog-lightbox__close" data-sample-close aria-label="Close sample">×</button><img id="catalogLightboxImg" src="" alt=""></div><script>(()=>{const grid=document.getElementById("catalogSampleGrid"),box=document.getElementById("catalogLightbox"),img=document.getElementById("catalogLightboxImg");if(!grid||!box||!img)return;const close=()=>{box.classList.remove("is-open");box.setAttribute("aria-hidden","true");img.src=""};grid.addEventListener("click",e=>{const b=e.target.closest("[data-sample-img]");if(!b)return;img.src=b.dataset.sampleImg;box.classList.add("is-open");box.setAttribute("aria-hidden","false")});box.addEventListener("click",e=>{if(e.target===box||e.target.closest("[data-sample-close]"))close()});document.addEventListener("keydown",e=>{if(e.key==="Escape")close()})})();</script>'

    technical_items = [row for row in technology_copy.get("items", []) if isinstance(row, dict)]
    tech_cards = ''.join('<article class="tech-card"><div class="tech-icon">' + str(i + 1).zfill(2) + '</div><div><h4>' + esc(str(row.get("title") or "")) + '</h4><p>' + esc(str(row.get("body") or "")) + '</p></div></article>' for i, row in enumerate(technical_items))
    technology = '<section id="catalog-technology" class="technical-section"><div class="shell"><div class="section-header"><div class="section-tag">' + esc(technology_copy.get("eyebrow") or ("TECNOLOGÍA" if es else "TECHNOLOGY")) + '</div><h2 class="section-title">' + esc(technology_title) + '</h2><p class="section-sub">' + esc(technology_desc) + '</p><div class="section-line"></div></div><div class="tech-grid">' + tech_cards + '</div></div></section>'

    quality_items = [row for row in quality_copy.get("items", []) if isinstance(row, dict)]
    quality_cards = ''.join('<article class="quality-item"><div class="quality-icon">' + esc(str(row.get("label") or str(i + 1).zfill(2))) + '</div><h4>' + esc(str(row.get("title") or "")) + '</h4><p>' + esc(str(row.get("body") or "")) + '</p></article>' for i, row in enumerate(quality_items))
    quality = '<section id="catalog-quality" class="quality-section"><div class="shell"><div class="section-header"><div class="section-tag">' + esc(quality_copy.get("eyebrow") or ("CALIDAD" if es else "QUALITY")) + '</div><h2 class="section-title">' + esc(quality_title) + '</h2><p class="section-sub">' + esc(quality_desc) + '</p><div class="section-line"></div></div><div class="quality-list">' + quality_cards + '</div></div></section>'

    workflow_items = [row for row in workflow_copy.get("items", []) if isinstance(row, dict)]
    steps = ''.join('<article class="step"><strong>' + esc(str(row.get("label") or str(i + 1).zfill(2))) + '</strong><h3>' + esc(str(row.get("title") or "")) + '</h3><p>' + esc(str(row.get("body") or "")) + '</p></article>' for i, row in enumerate(workflow_items))
    process = '<section id="catalog-workflow" class="process-section"><div class="shell"><div class="section-header"><div class="section-tag">' + esc(workflow_copy.get("eyebrow") or ("FLUJO DE TRABAJO" if es else "WORKFLOW")) + '</div><h2 class="section-title">' + esc(workflow_title) + '</h2><p class="section-sub">' + esc(workflow_desc) + '</p><div class="section-line"></div></div><div class="process-steps">' + steps + '</div></div></section>'

    faq_pairs = [(str(row.get("question") or ""), str(row.get("answer") or "")) for row in faq_copy.get("items", []) if isinstance(row, dict) and row.get("question") and row.get("answer")]
    faq_rows = ''.join('<details' + (' open' if i == 0 else '') + '><summary>' + esc(question) + '</summary><p class="faq-answer">' + esc(answer) + '</p></details>' for i, (question, answer) in enumerate(faq_pairs))
    # Never invent customer names, countries or performance claims. The
    # catalogue may show only reviews explicitly approved in D1; otherwise it
    # keeps the reference section compact and transparently empty.
    catalog_reviews = _review_rows(locale)
    if catalog_reviews:
        review_cards = ''.join('<article class="testimonial-card"><div class="quote">&quot;' + esc(row["quote"]) + '&quot;</div><div class="author">' + esc(row["author"]) + '</div>' + ('<div class="company">' + esc(row["company"]) + '</div>' if row.get("company") else '') + '</article>' for row in catalog_reviews[:3])
        testimonials = '<div id="catalog-testimonials" class="testimonials"><h3><span class="testimonial-star">★</span> ' + esc(testimonial_title) + '</h3>' + review_cards + '</div>'
    else:
        # Keep the catalogue honest: an empty review ledger is not a trust
        # module. It is omitted until a source-backed D1 review is published.
        testimonials = ''
    faq = '<section id="catalog-faq" class="faq-section"><div class="shell"><div class="faq-grid"><div class="faq-list"><h3 id="faq-heading"><span class="faq-star">?</span> ' + esc(faq_title) + '</h3>' + faq_rows + '</div>' + testimonials + '</div></div></section>'

    contact = shared_cta(locale, "catalog", element_id="catalog-contact")

    # Order follows the reference page: products → advantages → samples →
    # trials → technology → quality → workflow → FAQ → testimonials → CTA.
    return advantages_section + samples_section + catalog_video_section(locale) + technology + quality + process + faq + contact


def products_page(locale: str) -> str:
    catalog_count = len(CAP_MOULD_SERIES)
    hero_title = "Precisión <span>MOLDEADO</span><br>En " + str(catalog_count) + " familias de productos" if locale == "es" else "Precision <span>MOULDING</span><br>Across " + str(catalog_count) + " Product Families"
    hero_text = "Fabricante profesional de moldes de plástico con más de 15 años de experiencia: moldes de inyección para cierres, preformas y botellas, con revisión técnica y trazabilidad del proyecto." if locale == "es" else "Professional plastic mould manufacturer and plastic mold maker with 15+ years of experience. From closures and preforms to bottle tooling, we deliver high-precision injection mold solutions with a documented project review."
    stat_labels = ("AÑOS DE EXPERIENCIA", "FAMILIAS DE PRODUCTOS", "PAÍSES ATENDIDOS", "MOLDES ENTREGADOS") if locale == "es" else ("YEARS EXPERIENCE", "PRODUCT FAMILIES", "COUNTRIES SERVED", "MOULDS DELIVERED")
    hero = '<section class="catalog-hero"><div class="shell"><h1>' + hero_title + '</h1><p>' + hero_text + '</p><a class="button button--round" href="' + localized_href(locale, "/contact/#inquiry") + '">' + esc(text(locale, "quote")) + ' →</a><div class="catalog-stats"><div><strong>15+</strong><span>' + stat_labels[0] + '</span></div><div><strong>' + str(catalog_count) + '</strong><span>' + stat_labels[1] + '</span></div><div><strong>40+</strong><span>' + stat_labels[2] + '</span></div><div><strong>2000+</strong><span>' + stat_labels[3] + '</span></div></div></div></section>'
    crumb = '<nav class="reference-breadcrumb" aria-label="Breadcrumb"><div class="shell"><a href="' + local_link(locale, "/") + '">' + esc(text(locale, "home")) + '</a><span>›</span><span>' + esc(text(locale, "products")) + '</span></div></nav>'
    cards = ''.join(cap_series_card(locale, c) for c in CAP_MOULD_SERIES)
    products_eyebrow = "NUESTROS PRODUCTOS" if locale == "es" else "OUR PRODUCTS"
    products_title = "Familias de productos de moldes" if locale == "es" else "Mould Product Families"
    products_body = "Explore nuestra gama completa de " + str(len(CAP_MOULD_SERIES)) + " familias especializadas de productos de moldes. Cada molde está diseñado para producción de gran volumen, precisión dimensional y una vida útil prolongada." if locale == "es" else "Explore our comprehensive range of " + str(len(CAP_MOULD_SERIES)) + " specialized mould product families. Each mould is engineered for high-volume production, dimensional accuracy and extended service life."
    products = '<section class="section cap-series-section"><div class="shell">' + section_heading(locale, products_eyebrow, products_title, products_body) + '<div class="cap-series-grid">' + cards + '</div></div></section>'
    model_helpers = {"esc": esc, "image": image, "localized_href": localized_href}
    general_models = [row for row in HMOULD_MODELS if row.get("family") == "general-cap-mould"]
    model_references = render_model_reference_section(locale, general_models, model_helpers, "Referencias adicionales de modelos de tapas" if locale == "es" else "Additional Cap Model References")
    return hero + crumb + products + model_references + catalog_support_sections(locale)


def cap_product_page(locale: str, item: dict) -> str:
    helpers = {"esc": esc, "image": image, "localized_href": localized_href, "shared_cta": shared_cta,
               "hmould_models": HMOULD_MODELS, "strict_d1": CONTENT_POLICY.strict_d1,
               "verified_reviews": _review_rows(locale, item.get("slug")),
               # Keep the visible FAQ list on the exact same D1-backed rows
               # used by Product/FAQPage JSON-LD.
               "d1_faqs": _product_faq_pairs(item, locale)}
    return render_category_page(locale, item, helpers)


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


def samples_page(locale: str) -> str:
    cap = "https://www.cap-molds.com"
    title = "Plastic Cap Samples" if locale == "en" else ("Muestras de tapas de plástico" if locale == "es" else text(locale, "samples"))
    subtitle = ("Explore una amplia variedad de tapas de plástico fabricadas con nuestros moldes de inyección de alta precisión. Cada tapa muestra lo que pueden producir nuestros moldes, desde cierres estándar de agua hasta diseños complejos con precinto." if locale == "es" else "Explore a wide variety of plastic bottle caps that we manufacture using our high-precision injection molds. Each cap is a sample of what our molds can produce — from standard water closures to complex tamper-evident designs.")
    cards = []
    sample_rows = spanish_sample_items() if locale == "es" else SAMPLE_ITEMS
    for item in sample_rows:
        applications = ''.join('<li>' + esc(app) + '</li>' for app in item["applications"])
        cards.append(
            '<article class="sample-card">'
            '<img class="sample-image" src="' + legacy_media_url('/images/samples/' + str(item["image"])) + '" alt="' + esc(item["alt"]) + '" loading="lazy" decoding="async">'
            '<div class="sample-body"><h2 class="sample-name">' + esc(item["name"]) + '</h2>'
            '<p class="sample-desc">' + esc(item["description"]) + '</p>'
            '<div class="sample-mold">🛠️ ' + esc(item["mold"]) + '</div>'
            '<div class="sample-applications"><h4>' + ("Aplicaciones" if locale == "es" else "Applications") + '</h4><ul>' + applications + '</ul></div></div></article>'
        )
    contact = shared_cta(locale, "samples")
    return intro(locale, title, subtitle, "/samples/") + '<section class="samples-page"><div class="sample-list">' + ''.join(cards) + '</div>' + contact + '</section>'


def video_card(item: dict, locale: str) -> str:
    raw_title = item.get("titleEs" if locale == "es" else "titleEn") or item.get("titleEn", "LEYA MOULD video")
    raw_description = item.get("descriptionEs" if locale == "es" else "description") or item.get("description", "")
    if locale == "es":
        raw_title = spanish_ui_text(raw_title)
        raw_description = spanish_ui_text(raw_description)
    title = esc(raw_title)
    description = esc(raw_description)
    video_id = esc(item.get("videoId", ""))
    published = esc(item.get("publishedAt", ""))
    date_text = "" if not item.get("publishedAt") else item["publishedAt"][:10]
    if locale == "es" and date_text:
        try:
            year, month, day = date_text.split("-")
            date_text = f"{day}/{month}/{year}"
        except ValueError:
            pass
    play_label = "Reproducir vídeo" if locale == "es" else "Play video"
    return ('<article class="video-card" data-video-id="' + video_id + '">'
        '<div class="video-thumb" data-video-id="' + video_id + '" role="button" tabindex="0" aria-label="' + esc(play_label + ': ' + raw_title) + '">'
        '<img src="https://i.ytimg.com/vi/' + video_id + '/mqdefault.jpg" alt="' + title + '" loading="lazy" decoding="async">'
        '<span class="play-icon" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z"></path></svg></span></div>'
        '<div class="video-body"><time class="video-date" datetime="' + published + '"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10 10-4.5 10-10S17.5 2 12 2zm0 18c-4.41 0-8-3.59-8-8s3.59-8 8-8 8 3.59 8 8-3.59 8-8 8zm.5-13H11v6l5.25 3.15.75-1.23-.75-1.23-4.5-2.67V7z"></path></svg>' + esc(date_text) + '</time>'
        '<h2 class="video-title"><button type="button" class="video-title-link" data-video-id="' + video_id + '">' + title + '</button></h2>'
        '<p class="video-desc">' + description + '</p></div></article>')


def video_page(locale: str) -> str:
    title = "Video Gallery" if locale == "en" else "Galería de vídeos"
    subtitle = ("Watch our latest mould demonstrations, factory tours, and technical insights. See LEYA MOULD in action."
                if locale == "en" else "Vea nuestras demostraciones de moldes, recorridos de fábrica y conocimientos técnicos. Descubra LEYA MOULD en acción.")
    videos = STATE.get("youtubeVideos") if isinstance(STATE.get("youtubeVideos"), list) else []
    videos = [item for item in videos if isinstance(item, dict) and re.fullmatch(r"[A-Za-z0-9_-]{11}", str(item.get("videoId") or ""))]
    if not videos:
        videos = VIDEO_SEED
    if locale == "es":
        videos = [dict(item, titleEs=spanish_ui_text(item.get("titleEs") or item.get("titleEn") or item.get("title") or "LEYA MOULD video"), descriptionEs=spanish_ui_text(item.get("descriptionEs") or item.get("description") or "")) for item in videos]
    cards = ''.join(video_card(item, locale) for item in videos)
    empty = "No videos found yet." if locale == "en" else "Todavía no hay vídeos."
    labels = {"close": "Close video" if locale == "en" else "Cerrar vídeo", "play": "Play video" if locale == "en" else "Reproducir vídeo"}
    payload = json.dumps(videos, ensure_ascii=False).replace("</", "<\\/")
    body = ('<section class="video-gallery-page" data-video-gallery data-public-api="/api/youtube-videos">'
        '<div class="video-grid" id="videoGrid">' + cards + '</div>'
        '<p class="video-empty" id="videoEmpty" hidden>' + empty + '</p>'
        '<div class="video-modal" id="videoModal" aria-hidden="true"><div class="video-modal-inner" role="dialog" aria-modal="true" aria-label="' + esc(title) + '">'
        '<button type="button" class="close-modal" id="closeVideoModal" aria-label="' + esc(labels["close"]) + '">×</button><iframe id="videoIframe" title="' + esc(labels["play"]) + '" allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe></div></div>'
        '<script type="application/json" id="videoSeed">' + payload + '</script>'
        '<script>(()=>{const root=document.querySelector("[data-video-gallery]");if(!root)return;const grid=document.getElementById("videoGrid"),empty=document.getElementById("videoEmpty"),modal=document.getElementById("videoModal"),frame=document.getElementById("videoIframe"),close=document.getElementById("closeVideoModal");const lang=document.documentElement.lang||"en";const esc=v=>String(v??"").replace(/[&<>"\']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",\"":"&quot;","\'":"&#39;"}[c]));const date=v=>{try{return new Intl.DateTimeFormat(lang,{year:"numeric",month:"long",day:"numeric"}).format(new Date(v))}catch{return v||""}};const card=v=>{const id=esc(v.videoId||"");if(!/^[A-Za-z0-9_-]{11}$/.test(id))return "";const title=v.title||((lang==="es"?v.titleEs:v.titleEn)||"LEYA MOULD video");return `<article class="video-card" data-video-id="${id}"><div class="video-thumb" data-video-id="${id}" role="button" tabindex="0" aria-label="Play video"><img src="https://i.ytimg.com/vi/${id}/mqdefault.jpg" alt="${esc(title)}" loading="lazy" decoding="async"><span class="play-icon" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z"></path></svg></span></div><div class="video-body"><time class="video-date" datetime="${esc(v.publishedAt||"")}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10 10-4.5 10-10S17.5 2 12 2zm0 18c-4.41 0-8-3.59-8-8s3.59-8 8-8 8 3.59 8 8-3.59 8-8 8zm.5-13H11v6l5.25 3.15.75-1.23-.75-1.23-4.5-2.67V7z"></path></svg>${date(v.publishedAt)}</time><h2 class="video-title"><button type="button" class="video-title-link" data-video-id="${id}">${esc(title)}</button></h2><p class="video-desc">${esc(v.description||"")}</p></div></article>`};const render=items=>{grid.innerHTML=(items||[]).map(card).join("");empty.hidden=Boolean(items&&items.length);};const play=id=>{if(!/^[A-Za-z0-9_-]{11}$/.test(id))return;frame.src="https://www.youtube.com/embed/"+id+"?autoplay=1&rel=0";modal.classList.add("active");modal.setAttribute("aria-hidden","false");};const stop=()=>{modal.classList.remove("active");modal.setAttribute("aria-hidden","true");frame.src="";};grid.addEventListener("click",e=>{const t=e.target.closest("[data-video-id]");if(t)play(t.dataset.videoId)});grid.addEventListener("keydown",e=>{if((e.key==="Enter"||e.key===" ")&&e.target.closest("[data-video-id]")){e.preventDefault();play(e.target.closest("[data-video-id]").dataset.videoId)}});close.addEventListener("click",stop);modal.addEventListener("click",e=>{if(e.target===modal)stop()});document.addEventListener("keydown",e=>{if(e.key==="Escape")stop()});fetch(root.dataset.publicApi+"?locale="+encodeURIComponent(lang),{cache:"no-store"}).then(r=>r.ok?r.json():Promise.reject()).then(d=>render(d.items||[])).catch(()=>{});})();</script></section>')
    return intro(locale, title, subtitle, "/video/") + body


def catalog_video_section(locale: str) -> str:
    """Show the five current trial videos on the catalogue page.

    The cards are seeded from the same build snapshot as /video/ and then
    refreshed from the public YouTube-video endpoint, so an admin edit appears
    here without maintaining a second catalogue-specific video list.
    """
    videos = STATE.get("youtubeVideos") if isinstance(STATE.get("youtubeVideos"), list) else []
    videos = [item for item in videos if isinstance(item, dict) and re.fullmatch(r"[A-Za-z0-9_-]{11}", str(item.get("videoId") or ""))]
    if not videos:
        videos = VIDEO_SEED
    if locale == "es":
        videos = [dict(item, titleEs=spanish_ui_text(item.get("titleEs") or item.get("titleEn") or item.get("title") or "LEYA MOULD video"), descriptionEs=spanish_ui_text(item.get("descriptionEs") or item.get("description") or "")) for item in videos]
    videos = videos[:5]
    cards = ''.join(video_card(item, locale) for item in videos)
    payload = json.dumps(videos, ensure_ascii=False).replace("</", "<\\/")
    video_copy = structured_section(locale, "/Plastic-cap-mold.html", "videos", "Cap Mould Trial Videos", "Watch the latest mould trial videos managed from the YouTube video module.", "MOULD TRIALS")
    title = video_copy["title"] or ("Cap Mould Trial Videos" if locale == "en" else "Vídeos de pruebas de moldes")
    description = video_copy["body"] or ("Watch the latest mould trial videos managed from the YouTube video module."
                   if locale == "en" else "Vea los últimos vídeos de pruebas gestionados desde el módulo de vídeos de YouTube.")
    close_label = "Close video" if locale == "en" else "Cerrar vídeo"
    play_label = "Play video" if locale == "en" else "Reproducir vídeo"
    empty_label = "No videos found yet." if locale == "en" else "Todavía no hay vídeos."
    script = '''<script>(()=>{const root=document.querySelector("[data-catalog-videos]");if(!root)return;const grid=document.getElementById("catalogVideoGrid"),empty=document.getElementById("catalogVideoEmpty"),modal=document.getElementById("catalogVideoModal"),frame=document.getElementById("catalogVideoIframe"),close=document.getElementById("catalogVideoClose"),lang=document.documentElement.lang||"en";const esc=v=>String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;","\\\"":"&quot;","'":"&#39;"}[c]));const date=v=>{try{return new Intl.DateTimeFormat(lang,{year:"numeric",month:"long",day:"numeric"}).format(new Date(v))}catch{return v||""}};const card=v=>{const id=String(v.videoId||"");if(!/^[A-Za-z0-9_-]{11}$/.test(id))return "";const title=(lang==="es"?v.titleEs:v.titleEn)||v.title||"LEYA MOULD video";return `<article class="video-card" data-video-id="${esc(id)}"><div class="video-thumb" data-video-id="${esc(id)}" role="button" tabindex="0" aria-label="${esc(lang==="es"?"Reproducir vídeo":"Play video")}"><img src="https://i.ytimg.com/vi/${esc(id)}/mqdefault.jpg" alt="${esc(title)}" loading="lazy" decoding="async"><span class="play-icon" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z"></path></svg></span></div><div class="video-body"><time class="video-date" datetime="${esc(v.publishedAt||"")}">${date(v.publishedAt)}</time><h3 class="video-title"><button type="button" class="video-title-link" data-video-id="${esc(id)}">${esc(title)}</button></h3><p class="video-desc">${esc(v.description||"")}</p></div></article>`};const render=items=>{const visible=(items||[]).slice(0,5);grid.innerHTML=visible.map(card).join("");empty.hidden=visible.length>0};const play=id=>{if(!/^[A-Za-z0-9_-]{11}$/.test(id))return;frame.src="https://www.youtube.com/embed/"+id+"?autoplay=1&rel=0";modal.classList.add("active");modal.setAttribute("aria-hidden","false")};const stop=()=>{modal.classList.remove("active");modal.setAttribute("aria-hidden","true");frame.src=""};grid.addEventListener("click",e=>{const target=e.target.closest("[data-video-id]");if(target)play(target.dataset.videoId)});grid.addEventListener("keydown",e=>{if((e.key==="Enter"||e.key===" ")&&e.target.closest("[data-video-id]")){e.preventDefault();play(e.target.closest("[data-video-id]").dataset.videoId)}});close.addEventListener("click",stop);modal.addEventListener("click",e=>{if(e.target===modal)stop()});document.addEventListener("keydown",e=>{if(e.key==="Escape")stop()});fetch(root.dataset.publicApi+"?locale="+encodeURIComponent(lang),{cache:"no-store"}).then(r=>r.ok?r.json():Promise.reject()).then(d=>render(d.items||[])).catch(()=>{});})();</script>'''
    return ('<section class="section catalog-video-section" data-catalog-videos data-public-api="/api/youtube-videos"><div class="shell">'
        + section_heading(locale, video_copy.get("eyebrow") or "MOULD TRIALS", title, description)
        + '<div class="video-gallery-page catalog-video-gallery"><div class="video-grid" id="catalogVideoGrid">' + cards + '</div><p class="video-empty" id="catalogVideoEmpty" hidden>' + esc(empty_label) + '</p></div>'
        + '<div class="video-modal" id="catalogVideoModal" aria-hidden="true"><div class="video-modal-inner" role="dialog" aria-modal="true" aria-label="' + esc(title) + '"><button type="button" class="close-modal" id="catalogVideoClose" aria-label="' + esc(close_label) + '">×</button><iframe id="catalogVideoIframe" title="' + esc(play_label) + '" allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe></div></div>'
        + '<script type="application/json" id="catalogVideoSeed">' + payload + '</script>' + script + '</div></section>')



def set_context(context) -> None:
    """Bind explicit dependencies for this archived compatibility module."""
    global ABOUT_MEDIA, ADDRESS, AUXILIARY_MACHINES, BRAND_DISPLAY, CAP_MOULD_SERIES, CONTENT_POLICY, EMAIL, HMOULD_MODELS, ORIGIN, SAMPLE_ITEMS, STATE, VIDEO_SEED, WA_URL, _product_faq_pairs, _review_rows, cap_series_card, data, effective_banners, esc, image, intro, legacy_media_url, local_link, localized_href, render_category_page, render_model_reference_section, render_template, section_heading, shared_cta, spanish_sample_items, spanish_ui_copy, spanish_ui_text, structured_page_copy, structured_page_value, structured_section, structured_section_items, structured_sections, text
    values = getattr(context, "namespace", context)
    ABOUT_MEDIA = values.get("ABOUT_MEDIA")
    ADDRESS = values.get("ADDRESS")
    AUXILIARY_MACHINES = values.get("AUXILIARY_MACHINES")
    BRAND_DISPLAY = values.get("BRAND_DISPLAY")
    CAP_MOULD_SERIES = values.get("CAP_MOULD_SERIES")
    CONTENT_POLICY = values.get("CONTENT_POLICY")
    EMAIL = values.get("EMAIL")
    HMOULD_MODELS = values.get("HMOULD_MODELS")
    ORIGIN = values.get("ORIGIN")
    SAMPLE_ITEMS = values.get("SAMPLE_ITEMS")
    STATE = values.get("STATE")
    VIDEO_SEED = values.get("VIDEO_SEED")
    WA_URL = values.get("WA_URL")
    _product_faq_pairs = values.get("_product_faq_pairs")
    _review_rows = values.get("_review_rows")
    cap_series_card = values.get("cap_series_card")
    data = values.get("data")
    effective_banners = values.get("effective_banners")
    esc = values.get("esc")
    image = values.get("image")
    intro = values.get("intro")
    legacy_media_url = values.get("legacy_media_url")
    local_link = values.get("local_link")
    localized_href = values.get("localized_href")
    render_category_page = values.get("render_category_page")
    render_model_reference_section = values.get("render_model_reference_section")
    render_template = values.get("render_template")
    section_heading = values.get("section_heading")
    shared_cta = values.get("shared_cta")
    spanish_sample_items = values.get("spanish_sample_items")
    spanish_ui_copy = values.get("spanish_ui_copy")
    spanish_ui_text = values.get("spanish_ui_text")
    structured_page_copy = values.get("structured_page_copy")
    structured_page_value = values.get("structured_page_value")
    structured_section = values.get("structured_section")
    structured_section_items = values.get("structured_section_items")
    structured_sections = values.get("structured_sections")
    text = values.get("text")
