"""Canonical site-page rendering domain."""
from __future__ import annotations
from contextvars import ContextVar
import html
import json
import os
import re
from pathlib import Path

from . import media_pages
from .media_pages import catalog_video_section


from .context_binding import bind_context
def catalog_support_sections(locale: str) -> str:
    """Render the supporting modules that exist on the reference catalogue page.

    The catalogue route used to stop after the product cards and video strip.
    Keep these modules in one renderer so the aggregate page stays complete,
    while the individual routes and the shared shell remain untouched.
    """
    route = "/Plastic-cap-mold.html"
    es = locale == "es"
    advantages_copy = _domain_state().structured_section(locale, route, "advantages")
    samples_copy = _domain_state().structured_section(locale, route, "samples")
    technology_copy = _domain_state().structured_section(locale, route, "technology")
    quality_copy = _domain_state().structured_section(locale, route, "quality")
    workflow_copy = _domain_state().structured_section(locale, route, "workflow")
    faq_copy = _domain_state().structured_section(locale, route, "faq")
    testimonial_copy = _domain_state().structured_section(locale, route, "testimonials")
    video_copy = _domain_state().structured_section(locale, route, "videos")
    if es:
        advantages_copy = _domain_state().spanish_ui_copy(advantages_copy)
        samples_copy = _domain_state().spanish_ui_copy(samples_copy)
        technology_copy = _domain_state().spanish_ui_copy(technology_copy)
        quality_copy = _domain_state().spanish_ui_copy(quality_copy)
        workflow_copy = _domain_state().spanish_ui_copy(workflow_copy)
        faq_copy = _domain_state().spanish_ui_copy(faq_copy)
        testimonial_copy = _domain_state().spanish_ui_copy(testimonial_copy)
        video_copy = _domain_state().spanish_ui_copy(video_copy)
    advantages_title, advantages_desc = advantages_copy["title"], advantages_copy["body"]
    samples_title, samples_desc = samples_copy["title"], samples_copy["body"]
    technology_title, technology_desc = technology_copy["title"], technology_copy["body"]
    quality_title, quality_desc = quality_copy["title"], quality_copy["body"]
    workflow_title, workflow_desc = workflow_copy["title"], workflow_copy["body"]
    faq_title, faq_desc = faq_copy["title"], faq_copy["body"]
    testimonial_title, testimonial_desc = testimonial_copy["title"], testimonial_copy["body"]

    advantage_items = [row for row in advantages_copy.get("items", []) if isinstance(row, dict)]
    advantages = ''.join('<article class="advantage-card"><span class="advantage-card__number">' + str(i + 1).zfill(2) + '</span><h3>' + _domain_state().esc(str(row.get("title") or row.get("label") or "")) + '</h3><p>' + _domain_state().esc(str(row.get("body") or "")) + '</p></article>' for i, row in enumerate(advantage_items))
    advantages_section = '<section id="catalog-advantages" class="section section--advantages"><div class="shell">' + _domain_state().section_heading(locale, advantages_copy.get("eyebrow") or ("WHY CHOOSE US" if not es else "POR QUÉ ELEGIRNOS"), advantages_title, advantages_desc) + '<div class="advantage-grid catalog-advantage-grid">' + advantages + '</div></div></section>'

    sample_rows = [row for row in samples_copy.get("items", []) if isinstance(row, dict)]
    sample_cards = ''.join('<button class="catalog-sample-item" type="button" data-sample-img="' + _domain_state().legacy_media_url(str(row.get("image") or "")) + '" aria-label="' + _domain_state().esc(str(row.get("alt") or row.get("title") or ("Muestra de tapa " if es else "Bottle cap sample"))) + '"><img src="' + _domain_state().legacy_media_url(str(row.get("image") or "")) + '" alt="' + _domain_state().esc(str(row.get("alt") or row.get("title") or "LEYA MOULD cap sample")) + '" loading="lazy" decoding="async"></button>' for row in sample_rows if row.get("image"))
    samples_section = '<section id="catalog-samples" class="section samples-section"><div class="shell">' + _domain_state().section_heading(locale, samples_copy.get("eyebrow") or ("CAP SAMPLES" if not es else "MUESTRAS DE TAPAS"), samples_title, samples_desc) + '<div class="catalog-sample-grid" id="catalogSampleGrid">' + sample_cards + '</div></div></section><div class="catalog-lightbox" id="catalogLightbox" aria-hidden="true"><button type="button" class="catalog-lightbox__close" data-sample-close aria-label="Close sample">×</button><img id="catalogLightboxImg" src="" alt=""></div><script>(()=>{const grid=document.getElementById("catalogSampleGrid"),box=document.getElementById("catalogLightbox"),img=document.getElementById("catalogLightboxImg");if(!grid||!box||!img)return;const close=()=>{box.classList.remove("is-open");box.setAttribute("aria-hidden","true");img.src=""};grid.addEventListener("click",e=>{const b=e.target.closest("[data-sample-img]");if(!b)return;img.src=b.dataset.sampleImg;box.classList.add("is-open");box.setAttribute("aria-hidden","false")});box.addEventListener("click",e=>{if(e.target===box||e.target.closest("[data-sample-close]"))close()});document.addEventListener("keydown",e=>{if(e.key==="Escape")close()})})();</script>'

    technical_items = [row for row in technology_copy.get("items", []) if isinstance(row, dict)]
    tech_cards = ''.join('<article class="tech-card"><div class="tech-icon">' + str(i + 1).zfill(2) + '</div><div><h4>' + _domain_state().esc(str(row.get("title") or "")) + '</h4><p>' + _domain_state().esc(str(row.get("body") or "")) + '</p></div></article>' for i, row in enumerate(technical_items))
    technology = '<section id="catalog-technology" class="technical-section"><div class="shell"><div class="section-header"><div class="section-tag">' + _domain_state().esc(technology_copy.get("eyebrow") or ("TECNOLOGÍA" if es else "TECHNOLOGY")) + '</div><h2 class="section-title">' + _domain_state().esc(technology_title) + '</h2><p class="section-sub">' + _domain_state().esc(technology_desc) + '</p><div class="section-line"></div></div><div class="tech-grid">' + tech_cards + '</div></div></section>'

    quality_items = [row for row in quality_copy.get("items", []) if isinstance(row, dict)]
    quality_cards = ''.join('<article class="quality-item"><div class="quality-icon">' + _domain_state().esc(str(row.get("label") or str(i + 1).zfill(2))) + '</div><h4>' + _domain_state().esc(str(row.get("title") or "")) + '</h4><p>' + _domain_state().esc(str(row.get("body") or "")) + '</p></article>' for i, row in enumerate(quality_items))
    quality = '<section id="catalog-quality" class="quality-section"><div class="shell"><div class="section-header"><div class="section-tag">' + _domain_state().esc(quality_copy.get("eyebrow") or ("CALIDAD" if es else "QUALITY")) + '</div><h2 class="section-title">' + _domain_state().esc(quality_title) + '</h2><p class="section-sub">' + _domain_state().esc(quality_desc) + '</p><div class="section-line"></div></div><div class="quality-list">' + quality_cards + '</div></div></section>'

    workflow_items = [row for row in workflow_copy.get("items", []) if isinstance(row, dict)]
    steps = ''.join('<article class="step"><strong>' + _domain_state().esc(str(row.get("label") or str(i + 1).zfill(2))) + '</strong><h3>' + _domain_state().esc(str(row.get("title") or "")) + '</h3><p>' + _domain_state().esc(str(row.get("body") or "")) + '</p></article>' for i, row in enumerate(workflow_items))
    process = '<section id="catalog-workflow" class="process-section"><div class="shell"><div class="section-header"><div class="section-tag">' + _domain_state().esc(workflow_copy.get("eyebrow") or ("FLUJO DE TRABAJO" if es else "WORKFLOW")) + '</div><h2 class="section-title">' + _domain_state().esc(workflow_title) + '</h2><p class="section-sub">' + _domain_state().esc(workflow_desc) + '</p><div class="section-line"></div></div><div class="process-steps">' + steps + '</div></div></section>'

    faq_pairs = [(str(row.get("question") or ""), str(row.get("answer") or "")) for row in faq_copy.get("items", []) if isinstance(row, dict) and row.get("question") and row.get("answer")]
    faq_rows = ''.join('<details' + (' open' if i == 0 else '') + '><summary>' + _domain_state().esc(question) + '</summary><p class="faq-answer">' + _domain_state().esc(answer) + '</p></details>' for i, (question, answer) in enumerate(faq_pairs))
    # Never invent customer names, countries or performance claims. The
    # catalogue may show only reviews explicitly approved in D1; otherwise it
    # keeps the reference section compact and transparently empty.
    catalog_reviews = _domain_state()._review_rows(locale)
    if catalog_reviews:
        review_cards = ''.join('<article class="testimonial-card"><div class="quote">&quot;' + _domain_state().esc(row["quote"]) + '&quot;</div><div class="author">' + _domain_state().esc(row["author"]) + '</div>' + ('<div class="company">' + _domain_state().esc(row["company"]) + '</div>' if row.get("company") else '') + '</article>' for row in catalog_reviews[:3])
        testimonials = '<div id="catalog-testimonials" class="testimonials"><h3><span class="testimonial-star">★</span> ' + _domain_state().esc(testimonial_title) + '</h3>' + review_cards + '</div>'
    else:
        # Keep the catalogue honest: an empty review ledger is not a trust
        # module. It is omitted until a source-backed D1 review is published.
        testimonials = ''
    faq = '<section id="catalog-faq" class="faq-section"><div class="shell"><div class="faq-grid"><div class="faq-list"><h3 id="faq-heading"><span class="faq-star">?</span> ' + _domain_state().esc(faq_title) + '</h3>' + faq_rows + '</div>' + testimonials + '</div></div></section>'

    contact = _domain_state().shared_cta(locale, "catalog", element_id="catalog-contact")

    # Order follows the reference page: products → advantages → samples →
    # trials → technology → quality → workflow → FAQ → testimonials → CTA.
    return advantages_section + samples_section + catalog_video_section(locale) + technology + quality + process + faq + contact

def products_page(locale: str) -> str:
    catalog_count = len(_domain_state().CAP_MOULD_SERIES)
    hero_title = "Precisión <span>MOLDEADO</span><br>En " + str(catalog_count) + " familias de productos" if locale == "es" else "Precision <span>MOULDING</span><br>Across " + str(catalog_count) + " Product Families"
    hero_text = "Fabricante profesional de moldes de plástico con más de 15 años de experiencia: moldes de inyección para cierres, preformas y botellas, con revisión técnica y trazabilidad del proyecto." if locale == "es" else "Professional plastic mould manufacturer and plastic mold maker with 15+ years of experience. From closures and preforms to bottle tooling, we deliver high-precision injection mold solutions with a documented project review."
    stat_labels = ("AÑOS DE EXPERIENCIA", "FAMILIAS DE PRODUCTOS", "PAÍSES ATENDIDOS", "MOLDES ENTREGADOS") if locale == "es" else ("YEARS EXPERIENCE", "PRODUCT FAMILIES", "COUNTRIES SERVED", "MOULDS DELIVERED")
    hero = '<section class="catalog-hero"><div class="shell"><h1>' + hero_title + '</h1><p>' + hero_text + '</p><a class="button button--round" href="' + _domain_state().localized_href(locale, "/contact/#inquiry") + '">' + _domain_state().esc(_domain_state().text(locale, "quote")) + ' →</a><div class="catalog-stats"><div><strong>15+</strong><span>' + stat_labels[0] + '</span></div><div><strong>' + str(catalog_count) + '</strong><span>' + stat_labels[1] + '</span></div><div><strong>40+</strong><span>' + stat_labels[2] + '</span></div><div><strong>2000+</strong><span>' + stat_labels[3] + '</span></div></div></div></section>'
    crumb = '<nav class="reference-breadcrumb" aria-label="Breadcrumb"><div class="shell"><a href="' + _domain_state().local_link(locale, "/") + '">' + _domain_state().esc(_domain_state().text(locale, "home")) + '</a><span>›</span><span>' + _domain_state().esc(_domain_state().text(locale, "products")) + '</span></div></nav>'
    cards = ''.join(_domain_state().cap_series_card(locale, c) for c in _domain_state().CAP_MOULD_SERIES)
    products_eyebrow = "NUESTROS PRODUCTOS" if locale == "es" else "OUR PRODUCTS"
    products_title = "Familias de productos de moldes" if locale == "es" else "Mould Product Families"
    products_body = "Explore nuestra gama completa de " + str(len(_domain_state().CAP_MOULD_SERIES)) + " familias especializadas de productos de moldes. Cada molde está diseñado para producción de gran volumen, precisión dimensional y una vida útil prolongada." if locale == "es" else "Explore our comprehensive range of " + str(len(_domain_state().CAP_MOULD_SERIES)) + " specialized mould product families. Each mould is engineered for high-volume production, dimensional accuracy and extended service life."
    products = '<section class="section cap-series-section"><div class="shell">' + _domain_state().section_heading(locale, products_eyebrow, products_title, products_body) + '<div class="cap-series-grid">' + cards + '</div></div></section>'
    model_helpers = {"esc": _domain_state().esc, "image": _domain_state().image, "localized_href": _domain_state().localized_href}
    general_models = [row for row in _domain_state().HMOULD_MODELS if row.get("family") == "general-cap-mould"]
    model_references = _domain_state().render_model_reference_section(locale, general_models, model_helpers, "Referencias adicionales de modelos de tapas" if locale == "es" else "Additional Cap Model References")
    return hero + crumb + products + model_references + catalog_support_sections(locale)

def cap_product_page(locale: str, item: dict) -> str:
    helpers = {"esc": _domain_state().esc, "image": _domain_state().image, "localized_href": _domain_state().localized_href, "shared_cta": _domain_state().shared_cta,
               "hmould_models": _domain_state().HMOULD_MODELS, "strict_d1": _domain_state().CONTENT_POLICY.strict_d1,
               "verified_reviews": _domain_state()._review_rows(locale, item.get("slug")),
               # Keep the visible FAQ list on the exact same D1-backed rows
               # used by Product/FAQPage JSON-LD.
               "d1_faqs": _domain_state()._product_faq_pairs(item, locale)}
    return _domain_state().render_category_page(locale, item, helpers)


_DOMAIN_STATE: ContextVar = ContextVar("renderer_domain_state")

def _domain_state():
    try:
        return _domain_state().get()
    except LookupError as exc:
        raise RuntimeError("renderer domain is not bound") from exc

def bind(context) -> None:
    """Bind one immutable renderer state view for this build."""
    _domain_state().set(bind_context(context))
