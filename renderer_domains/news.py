"""LEYA renderer blog domain.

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

def localized_item_text(item: dict, locale: str, field: str) -> str:
    """Read an article's translated field without replacing CMS-owned values."""
    if locale == "es":
        value = item.get(field + "Es") or ("" if CONTENT_POLICY.strict_d1 else item.get(field, ""))
        # D1 summaries/titles can contain the same legacy mixed-language
        # fragments as the rich editorial branch.  Apply the reviewed Spanish
        # glossary at the final render boundary so listing cards and the
        # Article schema cannot expose an English fallback.
        return spanish_ui_text(value)
    return item.get(field, "")


def effective_news_items(category: str = "news") -> list[dict]:
    """Project reviewed mould editorial (or a matching D1 row) into cards.

    The registry is the auditable source fallback for this site. A D1 row only
    replaces it when it carries the same reviewed rich article payload; an
    unrelated water-cup Blog snapshot must never erase mould news.
    """
    # The checked-in editorial registry is a local fixture only.  In a strict
    # production build the published D1 rows are the complete list; no deleted
    # or unpublished article may be resurrected from the repository.
    reviewed = [] if CONTENT_POLICY.strict_d1 else editorial_news_items(category)
    rows = STATE.get("blogPosts") if isinstance(STATE.get("blogPosts"), list) else []
    mapped = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        # The build-snapshot endpoint normally flattens the published
        # `content_json` object. During a Pages/Functions rollout, however,
        # one build can briefly receive the older row-shaped response (or a
        # batch wrapper with a nested `post`). Normalize both shapes here so
        # the public News hub never silently falls back to the old 12-card
        # repository fixture while the detail routes are already live.
        d1_editorial = row.get("editorial") if isinstance(row.get("editorial"), dict) else None
        source = dict(row)
        for nested_key in ("post", "content"):
            nested = row.get(nested_key)
            if isinstance(nested, dict):
                source = {**source, **nested}
        raw_content = row.get("content_json")
        if isinstance(raw_content, dict):
            nested = raw_content
        elif isinstance(raw_content, str) and raw_content.strip():
            try:
                nested = json.loads(raw_content)
            except (TypeError, ValueError):
                nested = None
        else:
            nested = None
        if isinstance(nested, dict):
            source = {**source, **nested}
            # Some early batch exports wrapped the article one level deeper.
            if isinstance(nested.get("post"), dict):
                source = {**source, **nested["post"]}
        slug = str(source.get("slug") or row.get("slug") or "")
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            continue
        editorial_candidate = source.get("editorial") if isinstance(source.get("editorial"), dict) else {}
        def article_text(value, default=""):
            if isinstance(value, dict):
                return str(value.get("en") or value.get("es") or default).strip()
            return str(value or default).strip()
        title = article_text(source.get("title"), article_text(editorial_candidate.get("title")))
        summary = article_text(source.get("summary") or source.get("description"), article_text(editorial_candidate.get("description") or editorial_candidate.get("intro")))
        if not title or not summary:
            continue
        date = str(source.get("date") or source.get("publishedAt") or source.get("published_at") or source.get("updated_at") or "")[:10].replace("-", "/")
        image_src = str(source.get("image") or source.get("cover") or "/assets/mould-news-placeholder.svg")
        d1_editorial = source.get("editorial") if isinstance(source.get("editorial"), dict) else None
        editorial = d1_editorial or ({} if CONTENT_POLICY.strict_d1 else EDITORIAL_BY_SLUG.get(slug))
        d1_category = str((editorial or {}).get("category") or source.get("category") or "news").strip().lower()
        machine_categories = {"machine", "machines", "cap-machine", "bottle-cap-machine", "capabilities"}
        if category == "news":
            # Treat unknown/legacy labels as News unless they explicitly
            # identify the machine section. This keeps a newly published D1
            # article visible on /news/ during schema migrations.
            if d1_category in machine_categories:
                continue
        elif d1_category not in machine_categories:
            continue
        if not editorial:
            # New D1 articles do not need a Python registry entry.  The shared
            # detail template can still render a safe structured brief until
            # the editor adds richer sections.
            editorial = {"slug": slug, "category": category, "intro": {"en": summary, "es": str(source.get("summaryEs") or summary)}, "sections": {"en": [], "es": []}, "checklist": {"en": [], "es": []}, "faqs": {"en": [], "es": []}, "products": [], "related": [], "evidenceSources": []}
        mapped.append({
            "slug": slug, "title": title, "titleEs": str(row.get("titleEs") or row.get("title_es") or ""),
            "date": date, "image": image_src, "summary": summary,
            "summaryEs": str(row.get("summaryEs") or row.get("summary_es") or ""),
            "alt": str(row.get("alt") or title), "altEs": str(row.get("altEs") or row.get("alt_es") or title),
            "editorial": editorial,
        })
    if reviewed:
        # Keep the full 24-article registry in the archive. A partial D1
        # snapshot may contain owner-edited rows for only some slugs; those
        # rows override their own fields, while the remaining reviewed items
        # must not silently disappear from the list or routes.
        overrides = {row["slug"]: row for row in mapped}
        merged = []
        for base in reviewed:
            value = dict(base)
            if base["slug"] in overrides:
                value.update({key: overrides[base["slug"]][key] for key in ("title", "titleEs", "date", "image", "summary", "summaryEs", "alt", "altEs") if overrides[base["slug"]].get(key)})
                value["editorial"] = overrides[base["slug"]].get("editorial") or base.get("editorial")
            merged.append(value)
        known = {row["slug"] for row in merged}
        merged.extend(row for row in mapped if row["slug"] not in known)
        merged.sort(key=lambda row: (str(row.get("date") or ""), str(row.get("slug") or "")), reverse=True)
        return merged
    if mapped:
        return mapped
    # A strict D1 build must fail its completeness gate rather than resurrect
    # deleted/unpublished repository articles from a static fixture.
    return [] if CONTENT_POLICY.strict_d1 else (NEWS_ITEMS if category == "news" else MACHINE_NEWS_ITEMS)


def published_editorial_by_slug() -> dict[str, dict]:
    """Return the editorial index for the *current* build projection.

    The old renderer looked up article metadata from the checked-in editorial
    registry even after a strict D1 snapshot had supplied a different set of
    published rows. That made article detection, canonical images, route
    selection and last-modified dates disagree with the News cards. Keep the
    registry as a local-preview fallback only; production derives this index
    from the same effective D1 projection used by the page renderer.
    """
    index: dict[str, dict] = {}
    for category in ("news", "machine"):
        for item in effective_news_items(category):
            slug = str(item.get("slug") or "").strip()
            if not slug:
                continue
            editorial = item.get("editorial") if isinstance(item.get("editorial"), dict) else {}
            row = dict(editorial)
            row.setdefault("slug", slug)
            row.setdefault("category", category)
            for key in ("title", "titleEs", "summary", "summaryEs", "date", "image", "alt", "altEs"):
                if item.get(key) and key not in row:
                    row[key] = item[key]
            index[slug] = row
    if index or CONTENT_POLICY.strict_d1:
        return index
    # Local clean-checkout previews retain the reviewed source registry so
    # historical tools that render without a snapshot remain deterministic.
    return dict(EDITORIAL_BY_SLUG)


def published_editorial_for_slug(slug: str) -> dict:
    return published_editorial_by_slug().get(str(slug or "").strip(), {})


def news_card(locale: str, item: dict, detail_prefix: str, category_label: str) -> str:
    detail_route = detail_prefix + item["slug"] + ".html"
    read_more = "Read More" if locale == "en" else "Leer más"
    title = localized_item_text(item, locale, "title")
    summary = localized_item_text(item, locale, "summary")
    alt = item.get("altEs" if locale == "es" else "alt") or title
    visual = article_visual_status(item)
    if visual["approved"]:
        media = '<img src="' + esc(item["image"]) + '" alt="' + esc(alt) + '" loading="lazy" decoding="async">'
    else:
        pending = "Verified natural project photo pending" if locale == "en" else "Fotografía natural verificada pendiente"
        media = '<span class="news-card__media-pending" role="img" aria-label="' + esc(pending) + '">' + esc(pending) + '</span>'
    return ('<article class="news-card">'
        '<a class="news-card__media" href="' + localized_href(locale, detail_route) + '">' + media + '</a>'
        '<div class="news-card__content"><span class="eyebrow">' + esc(category_label) + '</span><time datetime="' + esc(item["date"]) + '">' + esc(item["date"]) + '</time>'
        '<h2><a href="' + localized_href(locale, detail_route) + '">' + esc(title) + '</a></h2><p>' + esc(summary) + '</p>'
        '<a class="news-card__link" href="' + localized_href(locale, detail_route) + '">' + esc(read_more) + ' →</a></div></article>')


def news_listing_page(locale: str, route: str, title: str, subtitle: str, items: list[dict], detail_prefix: str, category_label: str) -> str:
    cards = ''.join(news_card(locale, item, detail_prefix, category_label) for item in items)
    return intro(locale, title, subtitle, route) + '<section class="section news-listing-page"><div class="shell"><div class="blog-listing__grid">' + cards + '</div></div></section>'


def _editorial_route(slug: str) -> str:
    row = published_editorial_for_slug(slug)
    if not row:
        for candidate in STATE.get("blogPosts", []) if isinstance(STATE.get("blogPosts"), list) else []:
            if str(candidate.get("slug") or "") != str(slug):
                continue
            row = candidate.get("editorial") if isinstance(candidate.get("editorial"), dict) else candidate
            break
    return "/news/" if row.get("category") == "news" else "/Bottle-Cap-Machine/"


def rich_news_body(locale: str, item: dict, category_label: str) -> str:
    """Render the seven-part GEO article without changing the shared shell."""
    editorial = item.get("editorial") if isinstance(item.get("editorial"), dict) else {}
    lang = "es" if locale == "es" else "en"
    if lang == "es":
        # Existing D1/editorial rows remain authoritative, but their Spanish
        # branches may contain the old mixed English baseline. Clean only the
        # Spanish-facing branches at render time so English/owner content is
        # preserved only for local preview; production requires translated D1 content.
        editorial = spanish_editorial_copy(editorial)
    title = localized_item_text(item, locale, "title")
    summary = localized_item_text(item, locale, "summary")
    cover_alt = item.get("altEs" if lang == "es" else "alt") or title
    sections = (editorial.get("sections") or {}).get(lang, [])
    checklist = (editorial.get("checklist") or {}).get(lang, [])
    faqs = (editorial.get("faqs") or {}).get(lang, [])
    matrix = editorial.get("matrix") or {}
    products = editorial.get("products") or []
    related_slugs = editorial.get("related") or []
    if not sections:
        boundary = "The final outcome is subject to the approved drawing, mould trial and project confirmation records." if lang == "en" else "El resultado final queda sujeto al plano aprobado, la prueba del molde y los registros de confirmación del proyecto."
        return '<p class="blog-editorial__byline"><strong>' + esc("Author" if lang == "en" else "Autora") + ':</strong> ' + esc("Amy Hu · LEYA MOULD engineering review" if lang == "en" else "Amy Hu · revisión de ingeniería de LEYA MOULD") + '</p><p>' + esc(summary) + '</p><p class="blog-editorial__boundary">' + esc(boundary) + '</p>'
    section_html = []
    for number, section in enumerate(sections, 1):
        section_html.append('<section class="blog-section"><h2><span class="blog-section__number">0' + str(number) + '</span>' + esc(section.get("heading") or "") + '</h2><p>' + esc(section.get("paragraph") or "") + '</p></section>')
    checklist_title = "Buyer checklist" if lang == "en" else "Lista de comprobación del comprador"
    checklist_html = '<section class="blog-checklist"><h2>' + checklist_title + '</h2><ol>' + ''.join('<li>' + esc(value) + '</li>' for value in checklist) + '</ol></section>'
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
    matrix_html = '<section class="blog-buyer-matrix"><h2>' + matrix_title + '</h2><div class="blog-buyer-matrix__scroll"><table><thead><tr>' + ''.join('<th>' + esc(value) + '</th>' for value in headers) + '</tr></thead><tbody>'
    for row in rows:
        cells = (row or {}).get(lang, []) if isinstance(row, dict) else (row if isinstance(row, list) else [])
        matrix_html += '<tr>' + ''.join('<td>' + esc(value) + '</td>' for value in cells) + '</tr>'
    matrix_html += '</tbody></table></div></section>'
    faq_title = "Frequently asked questions" if lang == "en" else "Preguntas frecuentes"
    faq_html = '<section class="blog-faq"><h2>' + faq_title + '</h2>' + ''.join('<details><summary>' + esc(faq.get("question") or "") + '</summary><p>' + esc(faq.get("answer") or "") + '</p></details>' for faq in faqs) + '</section>'
    product_title = "Relevant mould categories" if lang == "en" else "Categorías de moldes relacionadas"
    product_links = []
    for product in products[:3]:
        label = (product.get("label") or {}).get(lang) or ("" if lang == "es" else (product.get("label") or {}).get("en") or "")
        reason = (product.get("reason") or {}).get(lang) or ("" if lang == "es" else (product.get("reason") or {}).get("en") or "")
        if label and reason:
            product_links.append('<a class="blog-editorial__product-link" href="' + localized_href(locale, product.get("route") or "/products/") + '"><strong>' + esc(label) + '</strong><span>' + esc(reason) + '</span></a>')
    product_html = '<section class="blog-products"><h2>' + product_title + '</h2><div class="blog-product-links">' + ''.join(product_links) + '</div></section>'
    related_title = "Related reading" if lang == "en" else "Lecturas relacionadas"
    related_cards = []
    for slug in related_slugs[:3]:
        related = published_editorial_for_slug(str(slug))
        if not related:
            continue
        if lang == "es":
            related = spanish_editorial_copy(related)
        rtitle = (related.get("title") or {}).get(lang) or ("" if lang == "es" else (related.get("title") or {}).get("en"))
        rsummary = (related.get("description") or {}).get(lang) or ("" if lang == "es" else (related.get("description") or {}).get("en"))
        if not rtitle or not rsummary:
            continue
        related_visual = article_visual_status({"slug": str(slug)})
        if related_visual["approved"]:
            related_media = '<img src="' + esc(str(related.get("cover") or "/assets/mould-news-placeholder.svg")) + '" alt="' + esc(rtitle) + '" loading="lazy" decoding="async">'
        else:
            related_pending = "Verified photo pending" if lang == "en" else "Fotografía verificada pendiente"
            related_media = '<span class="blog-related__media-pending" role="img" aria-label="' + esc(related_pending) + '">' + esc(related_pending) + '</span>'
        related_cards.append('<a class="blog-related__item" href="' + localized_href(locale, _editorial_route(str(slug)) + str(slug) + ".html") + '">' + related_media + '<span><strong>' + esc(rtitle) + '</strong><small>' + esc(rsummary) + '</small></span></a>')
    related_html = '<section class="blog-related"><h2>' + related_title + '</h2><div class="blog-related__grid">' + ''.join(related_cards) + '</div></section>'
    sources_title = "Sources and disclosure" if lang == "en" else "Fuentes y transparencia"
    sources = editorial.get("evidenceSources") or []
    disclosure = (editorial.get("imageDisclosure") or {}).get(lang) or ""
    external_sources = article_source_links(item)
    source_items = ''.join('<li>' + esc(value) + '</li>' for value in sources)
    source_items += ''.join('<li><a href="' + esc(value["url"]) + '" rel="nofollow noopener" target="_blank">' + esc(value["label"]) + '</a></li>' for value in external_sources)
    sources_html = '<section id="primary-sources" class="blog-sources"><h2>' + sources_title + '</h2><ul>' + source_items + '</ul><p>' + esc(disclosure) + '</p><p class="blog-sources__note">' + esc("External links are reference material for buyer verification; they do not certify LEYA MOULD or replace the approved project record." if lang == "en" else "Los enlaces externos son material de referencia para la verificación del comprador; no certifican a LEYA MOULD ni sustituyen el registro aprobado del proyecto.") + '</p></section>'
    byline_title = "Author" if lang == "en" else "Autora"
    byline_value = "Amy Hu · LEYA MOULD engineering review" if lang == "en" else "Amy Hu · revisión de ingeniería de LEYA MOULD"
    byline_html = '<p class="blog-editorial__byline"><strong>' + esc(byline_title) + ':</strong> ' + esc(byline_value) + '</p>'
    boundary = "The final outcome is subject to the approved drawing, mould trial and project confirmation records." if lang == "en" else "El resultado final queda sujeto al plano aprobado, la prueba del molde y los registros de confirmación del proyecto."
    boundary_html = '<p class="blog-editorial__boundary">' + esc(boundary) + '</p>'
    cta = (editorial.get("cta") or {}).get(lang) or ("Send your project brief" if lang == "en" else "Envíe su brief de proyecto")
    article_schema = {"@type": "Article", "headline": title, "description": summary, "datePublished": item.get("date", "").replace("/", "-"), "dateModified": editorial.get("lastReviewed"), "inLanguage": lang, "mainEntityOfPage": ORIGIN + localized_href(locale, ("/news/" if editorial.get("category") == "news" else "/Bottle-Cap-Machine/") + str(item.get("slug")) + ".html"), "author": {"@type": "Person", "name": "Amy Hu", "worksFor": {"@type": "Organization", "name": "LEYA MOULD Co.,Ltd", "url": ORIGIN + "/about/"}}, "citation": [value["url"] for value in external_sources]}
    if article_visual_status(item)["approved"]:
        article_schema["image"] = [ORIGIN + str(item.get("image") or "")]
    schema = {"@context": "https://schema.org", "@graph": [article_schema, {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": faq.get("question"), "acceptedAnswer": {"@type": "Answer", "text": faq.get("answer")}} for faq in faqs]}]}
    schema_html = '<script type="application/ld+json">' + json.dumps(schema, ensure_ascii=False).replace("</", "<\\/") + '</script>'
    return ('<article class="blog-editorial__body" data-editorial-source="mould-registry">' + byline_html + '<p class="blog-editorial__intro">' + esc(editorial.get("intro", {}).get(lang) or summary) + '</p>' + ''.join(section_html) + checklist_html + matrix_html + faq_html + product_html + related_html + sources_html + boundary_html + '<p class="blog-editorial__cta"><a class="button" href="' + localized_href(locale, "/contact/#inquiry") + '">' + esc(cta) + ' →</a></p>' + schema_html + '</article>')


def news_detail_page(locale: str, route: str, item: dict, category_route: str, category_label: str) -> str:
    back = "Back to News" if locale == "en" else "Volver a noticias"
    title = localized_item_text(item, locale, "title")
    summary = localized_item_text(item, locale, "summary")
    editorial_body = rich_news_body(locale, item, category_label)
    visual = article_visual_status(item)
    if visual["approved"]:
        detail_media = '<img class="news-detail-image" src="' + esc(item["image"]) + '" alt="' + esc(item.get("altEs" if locale == "es" else "alt") or title) + '" loading="eager" decoding="async">'
    else:
        pending = "Verified natural project photo pending" if locale == "en" else "Fotografía natural verificada pendiente"
        detail_media = '<div class="news-detail-image news-detail-image--pending" role="img" aria-label="' + esc(pending) + '">' + esc(pending) + '</div>'
    body = ('<section class="section news-detail-page"><div class="shell"><article class="article">'
        + detail_media
        + '<div class="news-detail-meta"><span class="eyebrow">' + esc(category_label) + '</span><time datetime="' + esc(item["date"]) + '">' + esc(item["date"]) + '</time></div>'
        + '<h1>' + esc(title) + '</h1><p class="news-detail-summary">' + esc(summary) + '</p>' + editorial_body
        + '<p><a class="text-link" href="' + localized_href(locale, category_route) + '">← ' + esc(back) + '</a></p>'
        + '</article></div></section>')
    # The article body owns the single semantic H1; the shared banner remains
    # visual/breadcrumb-only so article pages do not publish duplicate H1s.
    return intro(locale, title, summary, route, include_heading=False) + body


def simple_page(locale: str, route: str, title: str, description: str, body: str) -> str:
    return intro(locale, title, description, route) + '<section class="section"><div class="shell"><div class="article">' + body + '</div></div></section>'



def set_context(context) -> None:
    """Bind explicit dependencies for this archived compatibility module."""
    global CONTENT_POLICY, EDITORIAL_BY_SLUG, MACHINE_NEWS_ITEMS, NEWS_ITEMS, ORIGIN, STATE, article_source_links, article_visual_status, editorial_news_items, esc, intro, localized_href, spanish_editorial_copy, spanish_ui_text
    values = getattr(context, "namespace", context)
    CONTENT_POLICY = values.get("CONTENT_POLICY")
    EDITORIAL_BY_SLUG = values.get("EDITORIAL_BY_SLUG")
    MACHINE_NEWS_ITEMS = values.get("MACHINE_NEWS_ITEMS")
    NEWS_ITEMS = values.get("NEWS_ITEMS")
    ORIGIN = values.get("ORIGIN")
    STATE = values.get("STATE")
    article_source_links = values.get("article_source_links")
    article_visual_status = values.get("article_visual_status")
    editorial_news_items = values.get("editorial_news_items")
    esc = values.get("esc")
    intro = values.get("intro")
    localized_href = values.get("localized_href")
    spanish_editorial_copy = values.get("spanish_editorial_copy")
    spanish_ui_text = values.get("spanish_ui_text")
