"""Article detail rendering domain."""
from __future__ import annotations
from contextvars import ContextVar
import json
import re
from urllib.parse import urlsplit
from .news_listing import effective_news_items, localized_item_text, published_editorial_for_slug, _editorial_route


from .context_binding import bind_context
from i18n.article_fields import source_label
from i18n.reviewed_editorial import native_words, verified_revision_date
from seo_schema import article_dates


_SECTION_TAILS = (
    "Record the decision in the project file, link it to the drawing revision and name the person responsible for confirmation. If the evidence is not available yet, keep the item open and schedule it for the trial review instead of turning an assumption into a specification. This small discipline keeps a later quotation or change request auditable.",
    "Registre la decisión en el expediente del proyecto, relaciónela con la revisión del plano e indique quién debe confirmarla. Si la evidencia aún no está disponible, mantenga el punto abierto y prográmelo para la revisión de la prueba en lugar de convertir un supuesto en una especificación. Esta disciplina sencilla mantiene auditable cualquier cotización o solicitud de cambio posterior.",
)

def _clean_section_paragraph(value: object) -> str:
    text = str(value or "").strip()
    changed = True
    while changed:
        changed = False
        for tail in _SECTION_TAILS:
            if text.endswith(tail):
                text = text[: -len(tail)].rstrip()
                changed = True
    return text


def _source_href(value):
    url = str(value or "").strip()
    try:
        parsed = urlsplit(url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.port not in (None, 443):
            return ""
    except ValueError:
        return ""
    return "" if any(ch.isspace() or ord(ch) < 32 for ch in url) else url


def has_localized_citation_boundary(editorial):
    return any(isinstance(row, dict) and isinstance(row.get("label"), dict)
               and isinstance(row.get("boundary"), dict) for row in editorial.get("evidenceSources") or [])


def visible_citations(markup):
    """Only cite HTTPS anchors a reader can actually open in the evidence section."""
    from html.parser import HTMLParser

    class Links(HTMLParser):
        def __init__(self):
            super().__init__()
            self.depth = 0
            self.urls = []

        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            if tag == "section" and (self.depth or attrs.get("id") == "primary-sources"):
                self.depth += 1
            if self.depth and tag == "a":
                url = _source_href(attrs.get("href"))
                if url and url not in self.urls:
                    self.urls.append(url)

        def handle_endtag(self, tag):
            if tag == "section" and self.depth:
                self.depth -= 1

    parser = Links()
    parser.feed(markup)
    return parser.urls


_SOURCE_ES_LABELS = {
    "https://www.injeform.com/insights/injection-mold-tooling-sign-off-acceptance-checklist": "InjeForm — lista de comprobación de aprobación y aceptación de moldes de inyección",
    "https://www.injeform.com/insights/how-buyers-run-factory-acceptance-test-injection-mold": "InjeForm — prueba de aceptación en fábrica para compradores de moldes de inyección",
    "https://www.aberymould.com/resources/injection-mold-maintenance-checklist/": "Abery Mould — lista de mantenimiento de moldes de inyección",
    "https://www.sunmolds.com/news/how-to-specify-a-custom-pet-preform-a-buyer-s-technical-brief.html": "Sunmolds — resumen técnico para especificar una preforma PET personalizada",
    "https://www.sunmolds.com/news/what-information-should-you-provide-when-requesting-a-pet-preform-quote.html": "Sunmolds — información para solicitar una cotización de preforma PET",
    "https://hwamdaglobal.com/en/resources/what-is-a-pet-preform/": "Hwamda — qué es una preforma PET",
    "https://www.shunyoumould.com/blog/pet-neck-finish-cap-compatibility-before-tooling": "Shunyou Mould — compatibilidad entre acabado de cuello PET y tapa antes del utillaje",
    "https://mincongmould.cn/bottle-cap-mold-maintenance-checklist/": "Mincong Mould — lista de mantenimiento de moldes de tapas",
}


def _source_row(value: object, lang: str) -> dict:
    if isinstance(value, dict):
        stored_label = value.get("label")
        if isinstance(stored_label, dict):
            boundary = value.get("boundary") or {}
            label_en = str(stored_label.get("en") or "").strip()
            label_es = str(stored_label.get("es") or "").strip()
            boundary_en = str(boundary.get("en") or "").strip()
            boundary_es = str(boundary.get("es") or "").strip()
            # Some reviewed batches used a four-column source tuple
            # (url, English label, English boundary, Spanish boundary) while
            # serialising it as label/boundary objects. Detect that shape
            # without touching correctly localised owner rows: the misplaced
            # Spanish label starts with an English imperative and the Spanish
            # boundary is empty. The original English boundary is then in
            # label.es and the Spanish boundary in boundary.en.
            malformed_tuple = (
                not boundary_es
                and (label_es.startswith("Use it") or label_es.startswith("Úselo"))
            )
            if malformed_tuple:
                url = _source_href(value.get("url"))
                label_es = _SOURCE_ES_LABELS.get(url, label_es)
                boundary_es = boundary_en
                boundary_en = str(stored_label.get("es") or "").strip()
            return {
                "label": label_es if lang == "es" else label_en,
                "url": _source_href(value.get("url")),
                "boundary": boundary_es if lang == "es" else boundary_en,
            }
        label = str(stored_label or "").strip()
        url = str(value.get("url") or "").strip()
    else:
        text = str(value or "").strip()
        match = re.match(r"^(.*?)\s*(https?://\S+)$", text)
        if not match:
            return {"label": text, "url": ""}
        label = match.group(1).rstrip(" :—-").strip()
        url = match.group(2)
    if lang == "es":
        label = source_label(label)
    return {"label": label, "url": _source_href(url)}


def canonical_article_schema(locale: str, item: dict, route: str, title: str,
                             summary: str, citations: list[str]) -> dict:
    canonical = _domain_state().ORIGIN + _domain_state().localized_href(locale, route)
    schema = {
        "@type": "Article", "@id": canonical + "#article",
        "headline": title, "description": summary,
        **article_dates(item, verified_content_revision=verified_revision_date(item.get('slug'), item.get('editorial'))), "inLanguage": "es" if locale == "es" else "en",
        "mainEntityOfPage": canonical,
        "author": {"@type": "Person", "name": "Amy Hu", "worksFor": {
            "@type": "Organization", "name": "LEYA MOULD Co.,Ltd",
            "url": _domain_state().ORIGIN + "/about/"}},
        "citation": citations,
    }
    if _domain_state().article_visual_status(item)["approved"]:
        schema["image"] = [_domain_state().ORIGIN + str(item.get("image") or "")]
    return schema


def rich_news_body(locale: str, item: dict, category_label: str) -> str:
    """Render the seven-part GEO article without changing the shared shell."""
    editorial = item.get("editorial") if isinstance(item.get("editorial"), dict) else {}
    lang = "es" if locale == "es" else "en"
    if lang == "es":
        # Existing D1/editorial rows remain authoritative, but their Spanish
        # branches may contain the old mixed English baseline. Clean only the
        # Spanish-facing branches at render time so English/owner content is
        # preserved only for local preview; production requires translated D1 content.
        editorial = _domain_state().spanish_editorial_copy(editorial, native_words(item.get("slug")))
    # Reviewed mould News rows created by the formal batch endpoint can carry
    # the flat bilingual post shape used by the editor (title/titleEs,
    # intro/introEs, and a matrix keyed by locale).  Older rows use localized
    # objects.  Normalize only this read-only projection so both approved
    # shapes render identically; never mutate the D1 owner row here.
    if isinstance(editorial.get("intro"), str):
        editorial = {**editorial, "intro": {
            "en": editorial.get("intro") or item.get("intro") or "",
            "es": item.get("introEs") or editorial.get("intro") or "",
        }}
    if isinstance(editorial.get("matrix"), dict) and "headers" not in editorial["matrix"]:
        localized_matrix = editorial["matrix"].get(lang)
        if isinstance(localized_matrix, dict):
            editorial = {**editorial, "matrix": localized_matrix}
    title = localized_item_text(item, locale, "title")
    summary = localized_item_text(item, locale, "summary")
    cover_alt = item.get("altEs" if lang == "es" else "alt") or title
    sections = (editorial.get("sections") or {}).get(lang, [])
    checklist = (editorial.get("checklist") or {}).get(lang, [])
    faqs = (editorial.get("faqs") or {}).get(lang, [])
    matrix = editorial.get("matrix") or {}
    products = editorial.get("products") or item.get("products") or []
    related_slugs = editorial.get("related") or []
    # Related links must be drawn from the same strict-D1 collections that
    # release_routes.py emits.  Older editorial rows can retain a related slug
    # from a retired route; rendering that slug as a generic card creates a
    # link which passes through the page template but has no generated target.
    # Resolve such entries to the next published article instead of emitting
    # a broken link.  This is a read-only projection: the reviewed D1 row is
    # unchanged, and the authored order is preserved whenever its target is
    # still a published route.
    emitted_related = {}
    for related_category in ("news", "machine"):
        for candidate in effective_news_items(related_category):
            candidate_slug = str(candidate.get("slug") or "").strip()
            if candidate_slug and candidate_slug != str(item.get("slug") or "").strip() and candidate_slug not in emitted_related:
                emitted_related[candidate_slug] = candidate
    normalized_related = []
    used_related = {str(item.get("slug") or "").strip()}
    for raw_slug in related_slugs:
        candidate_slug = str(raw_slug or "").strip()
        if candidate_slug not in emitted_related or candidate_slug in used_related:
            continue
        normalized_related.append(candidate_slug)
        used_related.add(candidate_slug)
        if len(normalized_related) == 3:
            break
    if len(normalized_related) < 3:
        for candidate_slug in emitted_related:
            if candidate_slug in used_related:
                continue
            normalized_related.append(candidate_slug)
            used_related.add(candidate_slug)
            if len(normalized_related) == 3:
                break
    related_slugs = normalized_related
    if not sections:
        boundary = "The final outcome is subject to the approved drawing, mould trial and project confirmation records." if lang == "en" else "El resultado final queda sujeto al plano aprobado, la prueba del molde y los registros de confirmación del proyecto."
        return '<p class="blog-editorial__byline"><strong>' + _domain_state().esc("Author" if lang == "en" else "Autora") + ':</strong> ' + _domain_state().esc("Amy Hu · LEYA MOULD engineering review" if lang == "en" else "Amy Hu · revisión de ingeniería de LEYA MOULD") + '</p><p>' + _domain_state().esc(summary) + '</p><p class="blog-editorial__boundary">' + _domain_state().esc(boundary) + '</p>'
    section_html = []
    for number, section in enumerate(sections, 1):
        paragraph = _clean_section_paragraph(section.get("paragraph"))
        section_html.append('<section class="blog-section"><h2><span class="blog-section__number">0' + str(number) + '</span>' + _domain_state().esc(section.get("heading") or "") + '</h2><p>' + _domain_state().esc(paragraph) + '</p></section>')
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
        # A normalized row can exist but still lack the localized title or
        # excerpt needed for a card. Treat that as incomplete and resolve the
        # same published D1 row below rather than silently dropping the link.
        if related:
            probe_title = related.get("title")
            probe_excerpt = related.get("description") or related.get("summary")
            if not probe_title or not probe_excerpt:
                related = {}
        if not related:
            # A normalized published item is a safer source than a legacy
            # registry row when this article was selected as a replacement for
            # a retired related slug.
            candidate = emitted_related.get(str(slug).strip())
            if candidate:
                related = dict(candidate.get("editorial") or candidate)
                for field in ("title", "titleEs", "summary", "summaryEs", "description", "cover", "image", "alt", "altEs"):
                    if field not in related and candidate.get(field):
                        related[field] = candidate[field]
        if not related:
            # Keep the D1 row usable when an older published article is not
            # present in the normalized index (for example during a route
            # category migration). This is still read-only D1 content; it
            # never resurrects repository fixtures in strict production.
            wanted = str(slug).strip()
            for raw in (_domain_state().STATE.get("blogPosts") or []):
                if not isinstance(raw, dict):
                    continue
                candidate = raw
                nested = raw.get("content_json")
                if isinstance(nested, str) and nested.strip():
                    try:
                        parsed = json.loads(nested)
                    except (TypeError, ValueError):
                        parsed = None
                    if isinstance(parsed, dict):
                        candidate = {**raw, **parsed}
                elif isinstance(nested, dict):
                    candidate = {**raw, **nested}
                if str(candidate.get("slug") or raw.get("slug") or "").strip() != wanted:
                    continue
                related = dict(candidate.get("editorial") or candidate)
                for field in ("title", "titleEs", "summary", "summaryEs", "description", "cover", "image", "alt", "altEs"):
                    if field not in related and candidate.get(field):
                        related[field] = candidate[field]
                break
        if not related:
            # A legacy article may be registered as a published page even
            # when its older Blog row is not in the normalized editorial map.
            # Reuse the D1 page registry's title/description as card metadata;
            # this remains a read-only production source, not a static seed.
            route_candidates = (
                "/news/" + str(slug).strip() + ".html",
                "/news/" + str(slug).strip() + "/",
                "/news/" + str(slug).strip(),
            )
            for registry_key in ("pageRegistry", "pageFields"):
                for page in (_domain_state().STATE.get(registry_key) or []):
                    if not isinstance(page, dict) or str(page.get("route") or "").strip() not in route_candidates:
                        continue
                    title_value = page.get("seo_title") or page.get("label") or ""
                    summary_value = page.get("meta_description") or ""
                    if title_value and summary_value:
                        related = {"slug": str(slug).strip(), "title": title_value, "description": summary_value}
                        break
                if related:
                    break
        if not related:
            # Preserve the authored URL when an old D1 row has no display
            # metadata. The neutral label makes no technical claim; the
            # destination remains the reviewed, published article route.
            related = {
                "slug": str(slug).strip(),
                "title": "Related published mould decision guide" if lang == "en" else "Guía publicada relacionada sobre decisiones de moldes",
                "description": "Open the published guide for the related buyer decision." if lang == "en" else "Abra la guía publicada para la decisión relacionada de compras.",
            }
        if lang == "es":
            related = _domain_state().spanish_editorial_copy(related)
        def related_text(field: str) -> str:
            # A published row may expose the English scalar together with a
            # sibling titleEs/summaryEs. Prefer that explicit reviewed
            # translation before the generic glossary; otherwise the card
            # becomes mechanical English-Spanish word substitution.
            if lang == "es":
                localized = related.get(field + "Es")
                if isinstance(localized, dict):
                    localized = localized.get("es") or localized.get("en")
                if str(localized or "").strip():
                    return str(localized).strip()
            value = related.get(field)
            if isinstance(value, dict):
                return str(value.get(lang) or ("" if lang == "es" else value.get("en") or "")).strip()
            return str(value or "").strip()
        rtitle = related_text("title")
        # Older published editorials may carry a localized summary but no
        # description object. Use that already-published summary as the
        # card excerpt instead of silently dropping an otherwise valid link.
        if lang == "es":
            # Prefer an explicit reviewed Spanish excerpt. Older rows often
            # carry an English description plus a localized summaryEs; taking
            # description first reintroduced mixed-language related cards.
            localized_summary = related.get("descriptionEs") or related.get("summaryEs")
            if isinstance(localized_summary, dict):
                localized_summary = localized_summary.get("es") or localized_summary.get("en")
            rsummary = str(localized_summary or "").strip()
            if not rsummary:
                rsummary = related_text("description") or related_text("summary")
        else:
            rsummary = related_text("description") or related_text("summary")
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
    source_items = []
    seen_source_keys = set()
    citation_urls = []
    for value in sources:
        row = _source_row(value, lang)
        key = row["url"] or "text:" + row["label"]
        if not row["label"] or key in seen_source_keys:
            continue
        seen_source_keys.add(key)
        if row["url"]:
            citation_urls.append(row["url"])
            boundary_note = " " + _domain_state().esc(row["boundary"]) if row.get("boundary") else ""
            source_items.append('<li><a href="' + _domain_state().esc(row["url"]) + '" rel="nofollow noopener" target="_blank">' + _domain_state().esc(row["label"]) + '</a>' + boundary_note + '</li>')
        else:
            source_items.append('<li>' + _domain_state().esc(row["label"]) + '</li>')
    for value in external_sources:
        row = _source_row(value, lang)
        url, label = row["url"], row["label"]
        if not url or not label or url in seen_source_keys:
            continue
        seen_source_keys.add(url)
        citation_urls.append(url)
        source_items.append('<li><a href="' + _domain_state().esc(url) + '" rel="nofollow noopener" target="_blank">' + _domain_state().esc(label) + '</a></li>')
    source_items = ''.join(source_items)
    sources_html = '<section id="primary-sources" class="blog-sources"><h2>' + sources_title + '</h2><ul>' + source_items + '</ul><p class="blog-image-disclosure">' + _domain_state().esc(disclosure) + '</p><p class="blog-sources__note">' + _domain_state().esc("External links are reference material for buyer verification; they do not certify LEYA MOULD or replace the approved project record." if lang == "en" else "Los enlaces externos son material de referencia para la verificación del comprador; no certifican a LEYA MOULD ni sustituyen el registro aprobado del proyecto.") + '</p></section>'
    byline_title = "Author" if lang == "en" else "Autora"
    byline_value = "Amy Hu · LEYA MOULD engineering review" if lang == "en" else "Amy Hu · revisión de ingeniería de LEYA MOULD"
    byline_html = '<p class="blog-editorial__byline"><strong>' + _domain_state().esc(byline_title) + ':</strong> ' + _domain_state().esc(byline_value) + '</p>'
    boundary = "The final outcome is subject to the approved drawing, mould trial and project confirmation records." if lang == "en" else "El resultado final queda sujeto al plano aprobado, la prueba del molde y los registros de confirmación del proyecto."
    boundary_html = '<p class="blog-editorial__boundary">' + _domain_state().esc(boundary) + '</p>'
    cta = (editorial.get("cta") or {}).get(lang) or ("Send your project brief" if lang == "en" else "Envíe su brief de proyecto")
    detail_route = _editorial_route(str(item.get("slug"))) + str(item.get("slug")) + ".html"
    article_schema = canonical_article_schema(locale, item, detail_route, title, summary,
        citation_urls if has_localized_citation_boundary(editorial) else [value["url"] for value in external_sources])
    schema = {"@context": "https://schema.org", "@graph": [article_schema, {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": faq.get("question"), "acceptedAnswer": {"@type": "Answer", "text": faq.get("answer")}} for faq in faqs]}]}
    schema_html = '<script type="application/ld+json">' + json.dumps(schema, ensure_ascii=False).replace("</", "<\\/") + '</script>'
    rendered = ('<article class="blog-editorial__body" data-editorial-source="mould-registry">' + byline_html + '<p class="blog-editorial__intro">' + _domain_state().esc(editorial.get("intro", {}).get(lang) or summary) + '</p>' + ''.join(section_html) + checklist_html + matrix_html + faq_html + product_html + related_html + sources_html + boundary_html + '<p class="blog-editorial__cta"><a class="button" href="' + _domain_state().localized_href(locale, "/contact/#inquiry") + '">' + _domain_state().esc(cta) + ' →</a></p>' + schema_html + '</article>')
    return rendered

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

