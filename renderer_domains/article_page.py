"""Article detail rendering domain."""
from __future__ import annotations
from contextvars import ContextVar
import json
from .news_listing import localized_item_text, published_editorial_for_slug, _editorial_route


from .context_binding import bind_context
def rich_news_body(locale: str, item: dict, category_label: str) -> str:
    """Render the seven-part GEO article without changing the shared shell."""
    editorial = item.get("editorial") if isinstance(item.get("editorial"), dict) else {}
    lang = "es" if locale == "es" else "en"
    if lang == "es":
        # Existing D1/editorial rows remain authoritative, but their Spanish
        # branches may contain the old mixed English baseline. Clean only the
        # Spanish-facing branches at render time so English/owner content is
        # preserved only for local preview; production requires translated D1 content.
        editorial = _domain_state().spanish_editorial_copy(editorial)
    title = localized_item_text(item, locale, "title")
    summary = localized_item_text(item, locale, "summary")
    cover_alt = item.get("altEs" if lang == "es" else "alt") or title
    sections = (editorial.get("sections") or {}).get(lang, [])
    checklist = (editorial.get("checklist") or {}).get(lang, [])
    faqs = (editorial.get("faqs") or {}).get(lang, [])
    matrix = editorial.get("matrix") or {}
    products = editorial.get("products") or item.get("products") or []
    related_slugs = editorial.get("related") or []
    if not sections:
        boundary = "The final outcome is subject to the approved drawing, mould trial and project confirmation records." if lang == "en" else "El resultado final queda sujeto al plano aprobado, la prueba del molde y los registros de confirmación del proyecto."
        return '<p class="blog-editorial__byline"><strong>' + _domain_state().esc("Author" if lang == "en" else "Autora") + ':</strong> ' + _domain_state().esc("Amy Hu · LEYA MOULD engineering review" if lang == "en" else "Amy Hu · revisión de ingeniería de LEYA MOULD") + '</p><p>' + _domain_state().esc(summary) + '</p><p class="blog-editorial__boundary">' + _domain_state().esc(boundary) + '</p>'
    section_html = []
    for number, section in enumerate(sections, 1):
        section_html.append('<section class="blog-section"><h2><span class="blog-section__number">0' + str(number) + '</span>' + _domain_state().esc(section.get("heading") or "") + '</h2><p>' + _domain_state().esc(section.get("paragraph") or "") + '</p></section>')
    checklist_title = "Buyer checklist" if lang == "en" else "Lista de comprobación del comprador"
    checklist_html = '<section class="blog-checklist"><h2>' + checklist_title + '</h2><ol>' + ''.join('<li>' + _domain_state().esc(value) + '</li>' for value in checklist) + '</ol></section>'
    matrix_title = "Decision matrix" if lang == "en" else "Matriz de decisión"
    raw_headers = matrix.get("headers") or {}
    headers = raw_headers.get(lang, []) if isinstance(raw_headers, dict) else (raw_headers if isinstance(raw_headers, list) else [])
    raw_rows = matrix.get("rows") or []
    # Accept both the native mould shape (rows: {en: [...], es: [...]}) and
    # the shared water-cup editorial shape (rows: [{en: [...], es: [...]}]).
    # D1 remains authoritative; this normalisation only keeps the renderer
    # compatible with either reviewed payload representation.
    if isinstance(raw_rows, dict):
        en_rows = raw_rows.get("en") if isinstance(raw_rows.get("en"), list) else []
        es_rows = raw_rows.get("es") if isinstance(raw_rows.get("es"), list) else []
        rows = [{"en": en_rows[i] if i < len(en_rows) else [], "es": es_rows[i] if i < len(es_rows) else []}
                for i in range(max(len(en_rows), len(es_rows)))]
    else:
        rows = raw_rows if isinstance(raw_rows, list) else []
    matrix_html = '<section class="blog-buyer-matrix"><h2>' + matrix_title + '</h2><div class="blog-buyer-matrix__scroll"><table><thead><tr>' + ''.join('<th>' + _domain_state().esc(value) + '</th>' for value in headers) + '</tr></thead><tbody>'
    for row in rows:
        cells = (row or {}).get(lang, []) if isinstance(row, dict) else (row if isinstance(row, list) else [])
        matrix_html += '<tr>' + ''.join('<td>' + _domain_state().esc(value) + '</td>' for value in cells) + '</tr>'
    matrix_html += '</tbody></table></div></section>'
    faq_title = "Frequently asked questions" if lang == "en" else "Preguntas frecuentes"
    faq_html = '<section class="blog-faq"><h2>' + faq_title + '</h2>' + ''.join('<details><summary>' + _domain_state().esc(faq.get("question") or "") + '</summary><p>' + _domain_state().esc(faq.get("answer") or "") + '</p></details>' for faq in faqs) + '</section>'
    product_title = "Relevant mould categories" if lang == "en" else "Categorías de moldes relacionadas"
    product_links = []
    for product in products[:3]:
        label = (product.get("label") or {}).get(lang) or ("" if lang == "es" else (product.get("label") or {}).get("en") or "")
        reason = (product.get("reason") or {}).get(lang) or ("" if lang == "es" else (product.get("reason") or {}).get("en") or "")
        if label and reason:
            product_links.append('<a class="blog-editorial__product-link" href="' + _domain_state().localized_href(locale, product.get("route") or "/products/") + '"><strong>' + _domain_state().esc(label) + '</strong><span>' + _domain_state().esc(reason) + '</span></a>')
    product_html = '<section class="blog-products"><h2>' + product_title + '</h2><div class="blog-product-links">' + ''.join(product_links) + '</div></section>'
    related_title = "Related reading" if lang == "en" else "Lecturas relacionadas"
    related_cards = []
    for slug in related_slugs[:3]:
        related = published_editorial_for_slug(str(slug))
        if not related:
            continue
        if lang == "es":
            related = _domain_state().spanish_editorial_copy(related)
        rtitle = (related.get("title") or {}).get(lang) or ("" if lang == "es" else (related.get("title") or {}).get("en"))
        rsummary = (related.get("description") or {}).get(lang) or ("" if lang == "es" else (related.get("description") or {}).get("en"))
        if not rtitle or not rsummary:
            continue
        related_visual = _domain_state().article_visual_status({"slug": str(slug)})
        if related_visual["approved"]:
            related_media = '<img src="' + _domain_state().esc(str(related.get("cover") or "/assets/mould-news-placeholder.svg")) + '" alt="' + _domain_state().esc(rtitle) + '" loading="lazy" decoding="async">'
        else:
            related_pending = "Verified photo pending" if lang == "en" else "Fotografía verificada pendiente"
            related_media = '<span class="blog-related__media-pending" role="img" aria-label="' + _domain_state().esc(related_pending) + '">' + _domain_state().esc(related_pending) + '</span>'
        related_cards.append('<a class="blog-related__item" href="' + _domain_state().localized_href(locale, _editorial_route(str(slug)) + str(slug) + ".html") + '">' + related_media + '<span><strong>' + _domain_state().esc(rtitle) + '</strong><small>' + _domain_state().esc(rsummary) + '</small></span></a>')
    related_html = '<section class="blog-related"><h2>' + related_title + '</h2><div class="blog-related__grid">' + ''.join(related_cards) + '</div></section>'
    sources_title = "Sources and disclosure" if lang == "en" else "Fuentes y transparencia"
    sources = editorial.get("evidenceSources") or []
    disclosure = (editorial.get("imageDisclosure") or {}).get(lang) or ""
    external_sources = _domain_state().article_source_links(item)
    source_items = ''.join('<li>' + _domain_state().esc(value) + '</li>' for value in sources)
    source_items += ''.join('<li><a href="' + _domain_state().esc(value["url"]) + '" rel="nofollow noopener" target="_blank">' + _domain_state().esc(value["label"]) + '</a></li>' for value in external_sources)
    sources_html = '<section id="primary-sources" class="blog-sources"><h2>' + sources_title + '</h2><ul>' + source_items + '</ul><p>' + _domain_state().esc(disclosure) + '</p><p class="blog-sources__note">' + _domain_state().esc("External links are reference material for buyer verification; they do not certify LEYA MOULD or replace the approved project record." if lang == "en" else "Los enlaces externos son material de referencia para la verificación del comprador; no certifican a LEYA MOULD ni sustituyen el registro aprobado del proyecto.") + '</p></section>'
    byline_title = "Author" if lang == "en" else "Autora"
    byline_value = "Amy Hu · LEYA MOULD engineering review" if lang == "en" else "Amy Hu · revisión de ingeniería de LEYA MOULD"
    byline_html = '<p class="blog-editorial__byline"><strong>' + _domain_state().esc(byline_title) + ':</strong> ' + _domain_state().esc(byline_value) + '</p>'
    boundary = "The final outcome is subject to the approved drawing, mould trial and project confirmation records." if lang == "en" else "El resultado final queda sujeto al plano aprobado, la prueba del molde y los registros de confirmación del proyecto."
    boundary_html = '<p class="blog-editorial__boundary">' + _domain_state().esc(boundary) + '</p>'
    cta = (editorial.get("cta") or {}).get(lang) or ("Send your project brief" if lang == "en" else "Envíe su brief de proyecto")
    article_schema = {"@type": "Article", "headline": title, "description": summary, "datePublished": item.get("date", "").replace("/", "-"), "dateModified": editorial.get("lastReviewed"), "inLanguage": lang, "mainEntityOfPage": _domain_state().ORIGIN + _domain_state().localized_href(locale, ("/news/" if editorial.get("category") == "news" else "/Bottle-Cap-Machine/") + str(item.get("slug")) + ".html"), "author": {"@type": "Person", "name": "Amy Hu", "worksFor": {"@type": "Organization", "name": "LEYA MOULD Co.,Ltd", "url": _domain_state().ORIGIN + "/about/"}}, "citation": [value["url"] for value in external_sources]}
    if _domain_state().article_visual_status(item)["approved"]:
        article_schema["image"] = [_domain_state().ORIGIN + str(item.get("image") or "")]
    schema = {"@context": "https://schema.org", "@graph": [article_schema, {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": faq.get("question"), "acceptedAnswer": {"@type": "Answer", "text": faq.get("answer")}} for faq in faqs]}]}
    schema_html = '<script type="application/ld+json">' + json.dumps(schema, ensure_ascii=False).replace("</", "<\\/") + '</script>'
    return ('<article class="blog-editorial__body" data-editorial-source="mould-registry">' + byline_html + '<p class="blog-editorial__intro">' + _domain_state().esc(editorial.get("intro", {}).get(lang) or summary) + '</p>' + ''.join(section_html) + checklist_html + matrix_html + faq_html + product_html + related_html + sources_html + boundary_html + '<p class="blog-editorial__cta"><a class="button" href="' + _domain_state().localized_href(locale, "/contact/#inquiry") + '">' + _domain_state().esc(cta) + ' →</a></p>' + schema_html + '</article>')

def news_detail_page(locale: str, route: str, item: dict, category_route: str, category_label: str) -> str:
    back = "Back to News" if locale == "en" else "Volver a noticias"
    title = localized_item_text(item, locale, "title")
    summary = localized_item_text(item, locale, "summary")
    editorial_body = rich_news_body(locale, item, category_label)
    visual = _domain_state().article_visual_status(item)
    if visual["approved"]:
        detail_media = '<img class="news-detail-image" src="' + _domain_state().esc(item["image"]) + '" alt="' + _domain_state().esc(item.get("altEs" if locale == "es" else "alt") or title) + '" loading="eager" decoding="async">'
    else:
        pending = "Verified natural project photo pending" if locale == "en" else "Fotografía natural verificada pendiente"
        detail_media = '<div class="news-detail-image news-detail-image--pending" role="img" aria-label="' + _domain_state().esc(pending) + '">' + _domain_state().esc(pending) + '</div>'
    body = ('<section class="section news-detail-page"><div class="shell"><article class="article">'
        + detail_media
        + '<div class="news-detail-meta"><span class="eyebrow">' + _domain_state().esc(category_label) + '</span><time datetime="' + _domain_state().esc(item["date"]) + '">' + _domain_state().esc(item["date"]) + '</time></div>'
        + '<h1>' + _domain_state().esc(title) + '</h1><p class="news-detail-summary">' + _domain_state().esc(summary) + '</p>' + editorial_body
        + '<p><a class="text-link" href="' + _domain_state().localized_href(locale, category_route) + '">← ' + _domain_state().esc(back) + '</a></p>'
        + '</article></div></section>')
    # The article body owns the single semantic H1; the shared banner remains
    # visual/breadcrumb-only so article pages do not publish duplicate H1s.
    return _domain_state().intro(locale, title, summary, route, include_heading=False) + body



_DOMAIN_STATE: ContextVar = ContextVar("renderer_domain_state")

def _domain_state():
    try:
        return _DOMAIN_STATE.get()
    except LookupError as exc:
        raise RuntimeError("renderer domain is not bound") from exc

def bind(context) -> None:
    """Bind one immutable renderer state view for this build."""
    _DOMAIN_STATE.set(bind_context(context))
