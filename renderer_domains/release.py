"""LEYA renderer release domain.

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

def write(path: str, content: str) -> None:
    target = OUTPUT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


def add_alias_page(locale: str, alias_route: str, canonical_route: str, title: str, description: str, body: str, routes: dict[str, str]) -> None:
    """Emit a reference-site URL alias while keeping the clean route canonical."""
    localized_alias = route_for(locale, alias_route)
    if localized_alias.endswith(".html"):
        file_path = localized_alias.strip("/")
    else:
        file_path = localized_alias.strip("/") + "/index.html"
    write(file_path, shell(locale, title + " | " + BRAND_DISPLAY, description, canonical_route, body))
    routes[localized_alias] = title


def normalize_article_links(locale: str, html: str) -> str:
    """Align D1-authored related-article links with emitted detail routes.

    Older published ``mainHtml`` fragments may contain a category prefix from
    before an article was moved between the News and Bottle Cap Machine
    archives.  The final release already knows the effective article
    collections, so normalize only local article links and leave all text and
    external URLs untouched.
    """
    pattern = re.compile(r'(?P<quote>["\'])/(?:es/)?(?:news|Bottle-Cap-Machine)/(?P<slug>[a-z0-9-]+)\.html(?P=quote)')
    known_slugs = {
        str(item.get("slug") or "").strip()
        for category in ("news", "machine")
        for item in effective_news_items(category)
        if isinstance(item, dict) and str(item.get("slug") or "").strip()
    }

    def replace(match: re.Match[str]) -> str:
        slug = match.group("slug")
        if slug not in known_slugs:
            return match.group(0)
        prefix = _editorial_route(slug)
        return match.group("quote") + localized_href(locale, prefix + slug + ".html") + match.group("quote")

    return pattern.sub(replace, html)


def generate() -> dict:
    routes: dict[str, str] = {}
    route_lastmod: dict[str, str] = {}
    redirects: list[str] = []
    legacy_aliases = tuple((str(row.get("from")), str(row.get("to"))) for row in LEGACY_ALIASES if row.get("from") and row.get("to"))
    for locale in LOCALES:
        code = locale["code"]
        for source_route, target_route in legacy_aliases:
            redirects.append(route_for(code, source_route) + " " + route_for(code, target_route) + " 301")
    news_items = effective_news_items("news")
    machine_news_items = effective_news_items("machine")
    def normalized_lastmod(value: object) -> str:
        match = re.search(r"(20\d{2})[-/](\d{2})[-/](\d{2})", str(value or ""))
        return "-".join(match.groups()) if match else "2026-11-30"

    def lastmod_for(route: str, page_override: dict) -> str:
        detail = re.fullmatch(r"/(?:news|Bottle-Cap-Machine)/([a-z0-9-]+)\.html", route)
        if detail:
            editorial = published_editorial_for_slug(detail.group(1))
            if editorial:
                return normalized_lastmod(editorial.get("lastReviewed") or editorial.get("date"))
        item = _product_item_for_route(route)
        if item:
            return normalized_lastmod(item.get("updatedAt") or item.get("lastReviewed") or item.get("date"))
        return normalized_lastmod(page_override.get("updatedAt") or page_override.get("updated_at") or STATE.get("publishRevision", {}).get("updatedAt") if isinstance(STATE.get("publishRevision"), dict) else "2026-11-30")

    def add(locale: str, route: str, title: str, description: str, body: str) -> None:
        localized = route_for(locale, route)
        if localized == "/":
            file_path = "index.html"
        elif localized.endswith(".html"):
            file_path = localized.strip("/")
        else:
            file_path = localized.strip("/") + "/index.html"
        page_override = page_override_for(locale, route)
        translated = localized_override(locale, route)
        if CONTENT_POLICY.strict_d1 and locale != "en":
            required = ("title", "description", "mainHtml")
            missing = [key for key in required if not str(translated.get(key) or "").strip()]
            if missing:
                raise RuntimeError("Strict D1 translation missing for " + route + ":" + locale + ":" + ",".join(missing))
        final_title = str(translated.get("title") or page_override.get("seoTitle") or title)
        final_description = str(translated.get("description") or page_override.get("metaDescription") or description)
        # D1 translation rows are authoritative, but older rows may have been
        # seeded from the English SEO baseline.  Keep the D1 value while
        # applying the same reviewed Spanish boundary glossary used by the
        # visible renderer; otherwise an English title/description can leak
        # into <title>, Open Graph and JSON-LD even when the page body is
        # localized.
        if locale == "es":
            final_title = spanish_ui_text(final_title)
            final_description = spanish_ui_text(final_description)
        # xuyi_page_content stores the reviewed source-language body. A
        # localized D1 override wins for that locale; otherwise Spanish keeps
        # the renderer's translated baseline instead of silently showing an
        # English body from the source-language CMS row.
        source_body = BODY_OVERRIDES.get(route) if locale == "en" else ""
        localized_body = migrate_legacy_route_urls(str(translated.get("mainHtml") or ""))
        if localized_body:
            localized_body = normalize_article_links(locale, localized_body)
        if locale == "es" and localized_body:
            # D1 page overrides are owner-authored HTML fragments.  Normalize
            # only their visible text nodes so stale English fragments cannot
            # bypass the structured renderer, while URLs, media attributes and
            # embedded scripts remain byte-for-byte intact.
            localized_body = spanish_html_text(localized_body)
        if locale == "es" and localized_body:
            # The first D1 translation seed stored the English reference HTML
            # in several Spanish overrides. Keep a genuinely Spanish owner
            # edit, but reject that known baseline so the structured renderer
            # can supply the reviewed locale page instead.
            plain = re.sub(r"<[^>]+>", " ", localized_body)
            # These are headings and sentence fragments from the first seed
            # that accidentally copied the English body into the Spanish D1
            # override.  Any one of them is enough to discard that stale
            # snapshot; the structured renderer below is the reviewed locale
            # fallback and keeps genuine Spanish owner edits intact.
            english_markers = (
                "OUR STORY", "PRECISION TOOLING", "OUR PRODUCTS", "Mould Product Families",
                "Factory Address", "Trial samples", "BOTTLE CAP MOULDS", "EXPLORE OUR WORK",
                "Quality Assurance", "What Buyers Say", "Common Questions", "Mould Trials",
                "Quality Control & Inspection", "Trial and validation", "Our Journey",
                "Why Choose LEYA MOULD", "Our Facility & Equipment", "Certifications & Quality",
                "Our Production Facilities", "Let's Work Together", "Plastic Cap Samples",
                "Engineering Excellence Behind Every Mould", "Start Your Cap Mould Project",
                "Want to See More Samples or Request a Quote", "Need Auxiliary Equipment for Your Cap Line?",
                "Mould Design & Engineering", "Mould Design and Engineering", "PROJECT FILES TO BE REVIEWED",
                "Drawing · sample · PDF · revision notes", "review drawings, parting lines, cooling",
            )
            if any(marker.lower() in plain.lower() for marker in english_markers):
                localized_body = ""
        final_body = str(localized_body or source_body or body)
        # News and machine archive pages are generated from the published D1
        # article rows on every release. An older xuyi_page_content snapshot
        # may contain a frozen 12-card HTML fragment; letting it win here makes
        # newly published articles disappear from the aggregate page even while
        # their detail routes are live.
        if route in {"/news/", "/news/Bottle-cap-molds.html", "/Bottle-Cap-Machine/Bottle-Cap-Machine.html"}:
            final_body = body
        if route == "/":
            # A previous homepage snapshot contained an empty testimonial
            # promise. Remove that whole module at the shared render boundary
            # until D1 contains explicitly published, source-backed reviews.
            final_body = re.sub(r'<section class="section testimonial-section testimonial-section--empty">.*?</section>', "", final_body, flags=re.S)
            if locale == "en":
                # Keep the production D1 homepage body aligned with the
                # reviewed SEO H1 even when an older page-body snapshot wins.
                final_body = re.sub(r"Your Trusted(?:\s+China)?\s*<span>Plastic Cap Mould</span> Manufacturer", "Your Trusted China <span>Plastic Cap Mould</span> Manufacturer", final_body, count=1)
        # Older D1 page-body snapshots could retain a heading-only
        # ``catalog-testimonials`` wrapper even after the verified review
        # ledger was emptied. Remove that stale wrapper at the shared render
        # boundary; a populated block is kept only when it contains an actual
        # review card emitted from the verified D1 rows.
        def remove_empty_catalog_testimonials(markup: str) -> str:
            marker = re.compile(r'<div\b[^>]*\bid=["\']catalog-testimonials["\'][^>]*>', re.I)
            cursor = 0
            chunks = []
            while True:
                match = marker.search(markup, cursor)
                if not match:
                    chunks.append(markup[cursor:])
                    break
                chunks.append(markup[cursor:match.start()])
                start = match.start()
                token_re = re.compile(r'<div\b[^>]*>|</div\s*>', re.I)
                depth = 0
                end = None
                for token in token_re.finditer(markup, match.end()):
                    if token.group(0).lower().startswith('<div'):
                        depth += 1
                    else:
                        if depth == 0:
                            end = token.end()
                            break
                        depth -= 1
                if end is None:
                    chunks.append(markup[start:])
                    break
                block = markup[start:end]
                if re.search(r'class=["\'][^"\']*(?:testimonial-card|mould-testimonial)[^"\']*["\']', block, re.I):
                    chunks.append(block)
                # Otherwise omit the empty/heading-only block.
                cursor = end
            return ''.join(chunks)

        final_body = remove_empty_catalog_testimonials(final_body)
        # Some older localized D1 article bodies contain a JSON-LD script with
        # an Article node but no localized headline (or the old editorial-team
        # author). Keep the owner-authored body, but add a canonical localized
        # Article node from the same published D1 article row so the page has
        # one usable headline, Amy Hu attribution, image and citations.
        detail_match = re.fullmatch(r"/(news|Bottle-Cap-Machine)/([a-z0-9-]+)\.html", route)
        if detail_match:
            category = "news" if detail_match.group(1) == "news" else "machine"
            detail_item = next((row for row in effective_news_items(category) if str(row.get("slug") or "") == detail_match.group(2)), None)
            if detail_item:
                # D1 article-body overrides intentionally contain the body
                # fragment only; the old snapshot omitted the shared detail
                # cover. Reattach the published row's reviewed image at the
                # render boundary so localized detail pages cannot lose their
                # natural cover when an owner edits the body.
                if 'class="news-detail-image"' not in final_body and 'news-detail-image--pending' not in final_body:
                    cover_src = str(detail_item.get("image") or "").strip()
                    cover_alt = str(detail_item.get("altEs" if locale == "es" else "alt") or localized_item_text(detail_item, locale, "title")).strip()
                    if cover_src:
                        final_body = '<img class="news-detail-image" src="' + esc(cover_src) + '" alt="' + esc(cover_alt) + '" loading="eager" decoding="async">' + final_body
                # Capture visible FAQ pairs before replacing any stale D1
                # JSON-LD block. The published body remains the source for
                # the questions and answers; only the machine-readable wrapper
                # is normalized here.
                visible_faq_pairs = []
                for faq_match in re.finditer(r"<details[^>]*>\s*<summary[^>]*>(.*?)</summary>\s*<p[^>]*>(.*?)</p>\s*</details>", final_body, flags=re.S | re.I):
                    question = html.unescape(re.sub(r"<[^>]+>", " ", faq_match.group(1))).strip()
                    answer = html.unescape(re.sub(r"<[^>]+>", " ", faq_match.group(2))).strip()
                    if question and answer:
                        visible_faq_pairs.append({"@type": "Question", "name": question, "acceptedAnswer": {"@type": "Answer", "text": answer}})
                # Remove legacy Article/FAQPage scripts from this owner body
                # so an English/organization-only schema cannot compete with
                # the localized canonical node below. Breadcrumb and page
                # schemas in the shared shell are left untouched.
                script_re = re.compile(r'<script\b[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', flags=re.S | re.I)
                def keep_non_editorial_schema(match: re.Match) -> str:
                    payload = html.unescape(match.group(1))
                    if re.search(r'"@type"\s*:\s*"(?:Article|BlogPosting|FAQPage)"', payload):
                        return ""
                    return match.group(0)
                final_body = script_re.sub(keep_non_editorial_schema, final_body)
                article_title = localized_item_text(detail_item, locale, "title")
                article_summary = localized_item_text(detail_item, locale, "summary")
                detail_editorial = detail_item.get("editorial") if isinstance(detail_item.get("editorial"), dict) else {}
                article_schema = {
                    "@context": "https://schema.org",
                    "@type": "Article",
                    "headline": article_title,
                    "description": article_summary,
                    "datePublished": str(detail_item.get("date") or "").replace("/", "-"),
                    "dateModified": detail_editorial.get("lastReviewed"),
                    "inLanguage": "es" if locale == "es" else "en",
                    "mainEntityOfPage": ORIGIN + localized_href(locale, route),
                    "author": {"@type": "Person", "name": "Amy Hu", "worksFor": {"@type": "Organization", "name": "LEYA MOULD Co.,Ltd", "url": ORIGIN + "/about/"}},
                    "citation": [value["url"] for value in article_source_links(detail_item)],
                }
                if article_visual_status(detail_item)["approved"]:
                    article_schema["image"] = [ORIGIN + str(detail_item.get("image") or "")]
                final_body += '<script type="application/ld+json">' + json.dumps(article_schema, ensure_ascii=False).replace("</", "<\\/") + "</script>"
                if visible_faq_pairs:
                    faq_schema = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": visible_faq_pairs}
                    final_body += '<script type="application/ld+json">' + json.dumps(faq_schema, ensure_ascii=False).replace("</", "<\\/") + "</script>"
                boundary_text = ("El resultado final queda sujeto al plano aprobado, la prueba del molde y los registros de confirmación del proyecto."
                                 if locale == "es" else
                                 "The final outcome is subject to the approved drawing, mould trial and project confirmation records.")
                if "blog-editorial__boundary" not in final_body:
                    final_body += '<p class="blog-editorial__boundary">' + esc(boundary_text) + "</p>"
                if "Amy Hu" not in final_body:
                    byline_label = "Autora" if locale == "es" else "Author"
                    byline_value = "Amy Hu · revisión de ingeniería de LEYA MOULD" if locale == "es" else "Amy Hu · LEYA MOULD engineering review"
                    final_body = '<p class="blog-editorial__byline"><strong>' + esc(byline_label) + ":</strong> " + esc(byline_value) + "</p>" + final_body
        if locale == "es":
            # Apply one last visible-text pass to the selected body as well.
            # This covers legacy D1 fragments and source-rendered sections that
            # were assembled after the earlier override check, without
            # translating URLs, attributes or embedded script payloads.
            final_body = spanish_html_text(final_body)
        if route == "/faq/" and '"@type": "FAQPage"' not in final_body and '"@type":"FAQPage"' not in final_body:
            # D1 editors may supply the FAQ markup without the historical
            # renderer's JSON-LD block. Derive the schema from the visible
            # question/answer pairs so the page remains eligible without
            # inventing any content.
            faq_pairs = []
            for match in re.finditer(r"<details[^>]*>\s*<summary[^>]*>(.*?)</summary>(.*?)</details>", final_body, flags=re.S | re.I):
                question = html.unescape(re.sub(r"<[^>]+>", " ", match.group(1))).strip()
                answer = html.unescape(re.sub(r"<[^>]+>", " ", match.group(2))).strip()
                if question and answer:
                    faq_pairs.append({"@type": "Question", "name": question, "acceptedAnswer": {"@type": "Answer", "text": answer}})
            # The published D1 FAQ snapshot predates the native <details>
            # renderer and uses a button/answer pair inside .faq-item. Keep
            # that owner-authored markup intact and derive the same schema
            # from it instead of silently replacing the page with a static
            # fallback.
            if not faq_pairs:
                for match in re.finditer(r'<(?:div|article)[^>]*class=["\'][^"\']*faq-item[^"\']*["\'][^>]*>(.*?)</(?:div|article)>', final_body, flags=re.S | re.I):
                    item_html = match.group(1)
                    question_match = re.search(r'<(?:button|p|summary)[^>]*class=["\'][^"\']*(?:faq-question|faq-q)[^"\']*["\'][^>]*>(.*?)</(?:button|p|summary)>', item_html, flags=re.S | re.I)
                    answer_match = re.search(r'<(?:div|p)[^>]*class=["\'][^"\']*(?:faq-answer|faq-a)[^"\']*["\'][^>]*>(.*?)</(?:div|p)>', item_html, flags=re.S | re.I)
                    if not question_match or not answer_match:
                        continue
                    question = html.unescape(re.sub(r"<[^>]+>", " ", question_match.group(1))).strip()
                    answer = html.unescape(re.sub(r"<[^>]+>", " ", answer_match.group(1))).strip()
                    if question and answer:
                        faq_pairs.append({"@type": "Question", "name": question, "acceptedAnswer": {"@type": "Answer", "text": answer}})
            if faq_pairs:
                faq_schema = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": faq_pairs}
                final_body += '<script type="application/ld+json">' + json.dumps(faq_schema, ensure_ascii=False).replace("</", "<\\/") + "</script>"
        rendered = shell(locale, seo_page_title(final_title), final_description, route, final_body)
        if locale == "es":
            # Final shell boundary: shared header/footer, title text and any
            # owner-authored fragment must use the same Spanish visible-text
            # rules. Attributes and embedded scripts remain untouched.
            rendered = spanish_html_text(rendered)
            # A legacy D1 row may place one isolated technical label in an
            # attribute or malformed fragment where the text-node splitter
            # cannot see it. Keep this single known label localized without
            # touching URLs or executable payloads.
            rendered = re.sub(r"(?i)(?<![A-Za-z])specification(?![A-Za-z])", "especificación", rendered)
        write(file_path, rendered)
        routes[localized] = title
        route_lastmod[localized] = lastmod_for(route, page_override)
    for locale in LOCALES:
        code = locale["code"]
        add(code, "/", text(code, "hero_title"), text(code, "hero_text"), home(code))
        add(code, "/products/", text(code, "products"), text(code, "categories_text"), products_page(code))
        # Reference-compatible aggregate route; keep /products/ as a stable alias.
        add(code, "/Plastic-cap-mold.html", text(code, "products"), text(code, "categories_text"), products_page(code))
        for cap_item in CAP_MOULD_SERIES:
            add(code, cap_item["route"], catalog_text(code, cap_item, "title"), catalog_text(code, cap_item, "description"), cap_product_page(code, cap_item))
        about_body = about_page(code)
        add(code, "/about/", text(code, "about_title"), text(code, "about_text"), about_body)
        add(code, "/capabilities/", text(code, "capabilities"), text(code, "technical_text"), capabilities_page(code))
        capabilities_body = capabilities_page(code)
        for service in CATALOG["services"]:
            add(code, "/capabilities/" + service["slug"] + "/", service["title"], service["text"], service_page(code, service))
        add(code, "/manufacturing/", text(code, "process"), text(code, "process_title"), simple_page(code, "/manufacturing/", text(code, "process"), text(code, "process_title"), '<p>' + esc(text(code, "process_title")) + '</p><p>' + esc(text(code, "technical_text")) + '</p>'))
        add(code, "/quality-control/", text(code, "footer_quality"), text(code, "technical_text"), simple_page(code, "/quality-control/", text(code, "footer_quality"), text(code, "technical_text"), '<p>' + esc(text(code, "technical_text")) + '</p>'))
        add(code, "/request-sample/", text(code, "quote"), text(code, "resources_text"), contact_page(code))
        contact_body = contact_page(code)
        add(code, "/contact/", text(code, "contact"), text(code, "contact_intro"), contact_body)
        samples_title = "Plastic Cap Samples" if code == "en" else ("Muestras de tapas de plástico" if code == "es" else text(code, "samples"))
        samples_body = samples_page(code)
        add(code, "/samples/", samples_title, "Explore plastic bottle cap samples manufactured with precision moulds.", samples_body)
        news_title = "News & Updates" if code == "en" else "Noticias y novedades"
        news_description = "Stay informed with LEYA MOULD mould technology, project notes and engineering insights." if code == "en" else "Conozca las novedades técnicas y los proyectos de LEYA MOULD."
        news_category_label = "NOTICIAS Y NOVEDADES" if code == "es" else "NEWS & INSIGHTS"
        machine_category_label = "MÁQUINAS PARA TAPAS" if code == "es" else "BOTTLE CAP MACHINE"
        bottle_news_category_label = "NOTICIAS SOBRE MOLDES DE TAPAS" if code == "es" else "BOTTLE CAP MOULDS"
        news_body = news_listing_page(code, "/news/", news_title, news_description, news_items, "/news/", news_category_label)
        add(code, "/news/", news_title, news_description, news_body)
        add(code, "/news/Bottle-cap-molds.html", "Bottle Cap Mould News" if code == "en" else "Noticias sobre moldes de tapas", "Bottle cap mould project notes, market observations and practical production guidance." if code == "en" else "Notas de proyectos y orientación práctica sobre moldes de tapas.", news_listing_page(code, "/news/Bottle-cap-molds.html", "Bottle Cap Mould News" if code == "en" else "Noticias sobre moldes de tapas", "Bottle cap mould project notes, market observations and practical production guidance." if code == "en" else "Notas de proyectos y orientación práctica sobre moldes de tapas.", news_items, "/news/", bottle_news_category_label))
        add(code, "/Bottle-Cap-Machine/Bottle-Cap-Machine.html", "Bottle Cap Machine" if code == "en" else "Máquinas para tapas de botella", "Machine, process and quality notes for complete bottle-cap production lines." if code == "en" else "Notas de máquinas, procesos y calidad para líneas de tapas.", news_listing_page(code, "/Bottle-Cap-Machine/Bottle-Cap-Machine.html", "Bottle Cap Machine" if code == "en" else "Máquinas para tapas de botella", "Machine, process and quality notes for complete bottle-cap production lines." if code == "en" else "Notas de máquinas, procesos y calidad para líneas de tapas.", machine_news_items, "/Bottle-Cap-Machine/", machine_category_label))
        for item in news_items:
            detail_route = "/news/" + item["slug"] + ".html"
            add(code, detail_route, localized_item_text(item, code, "title"), localized_item_text(item, code, "summary"), news_detail_page(code, detail_route, item, "/news/Bottle-cap-molds.html", bottle_news_category_label))
        for item in machine_news_items:
            detail_route = "/Bottle-Cap-Machine/" + item["slug"] + ".html"
            add(code, detail_route, localized_item_text(item, code, "title"), localized_item_text(item, code, "summary"), news_detail_page(code, detail_route, item, "/Bottle-Cap-Machine/Bottle-Cap-Machine.html", machine_category_label))
        video_title = "Video Gallery" if code == "en" else "Galería de vídeos"
        video_description = "Watch our latest mould demonstrations, factory tours, and technical insights." if code == "en" else "Vea nuestras demostraciones de moldes y conocimientos técnicos."
        video_body = video_page(code)
        add(code, "/video/", video_title, video_description, video_body)
        add(code, "/faq/", text(code, "faq_title"), text(code, "faq_intro"), faq_page(code))
        add(code, "/privacy-policy/", text(code, "privacy_title"), text(code, "privacy_text"), simple_page(code, "/privacy-policy/", text(code, "privacy_title"), text(code, "privacy_text"), '<p>' + esc(text(code, "privacy_text")) + '</p>'))
    not_found = shell("en", "Page Not Found | LEYA MOULD", "The requested page could not be found.", "/404.html", intro("en", "Page Not Found", "The requested page could not be found.", "/404.html") + '<section class="section"><div class="shell"><a class="button" href="/">Back to Home →</a></div></section>')
    write("404.html", not_found)
    write("robots.txt", "User-agent: *\n" + ("Allow: /\nSitemap: " + ORIGIN + "/sitemap.xml\n" if INDEXING_APPROVED else "Disallow: /\n"))
    sitemap = ['<?xml version="1.0" encoding="utf-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for route in sorted(routes):
        # A pre-launch build intentionally emits an empty sitemap. Once
        # indexing is approved, only routes enabled in the page registry (or
        # generated routes without an explicit registry row) are listed.
        if INDEXING_APPROVED and sitemap_enabled(canonical_route_from_localized(route)):
            sitemap.append("  <url><loc>" + esc(ORIGIN + route) + "</loc><lastmod>" + route_lastmod.get(route, "2026-11-30") + "</lastmod></url>")
    sitemap.append("</urlset>")
    write("sitemap.xml", "\n".join(sitemap) + "\n")
    manifest = {"schemaVersion": 1, "locales": [{**row, "enabled": True, "publishReady": True} for row in LOCALES], "routes": sorted(routes)}
    write("locale-manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    write("_redirects", "\n".join(redirects) + "\n")
    return {"routes": routes, "locales": LOCALES}



def set_context(context) -> None:
    """Bind explicit dependencies for this archived compatibility module."""
    global BODY_OVERRIDES, BRAND_DISPLAY, CAP_MOULD_SERIES, CATALOG, CONTENT_POLICY, INDEXING_APPROVED, LEGACY_ALIASES, LOCALES, ORIGIN, OUTPUT, STATE, _editorial_route, _product_item_for_route, about_page, article_source_links, article_visual_status, canonical_route_from_localized, cap_product_page, capabilities_page, catalog_text, contact_page, effective_news_items, esc, faq_page, home, intro, localized_href, localized_item_text, localized_override, migrate_legacy_route_urls, news_detail_page, news_listing_page, page_override_for, products_page, published_editorial_for_slug, route_for, samples_page, seo_page_title, service_page, shell, sitemap_enabled, simple_page, spanish_html_text, spanish_ui_text, text, video_page
    state = context.state
    BODY_OVERRIDES = state.BODY_OVERRIDES
    BRAND_DISPLAY = state.BRAND_DISPLAY
    CAP_MOULD_SERIES = state.CAP_MOULD_SERIES
    CATALOG = state.CATALOG
    CONTENT_POLICY = state.CONTENT_POLICY
    INDEXING_APPROVED = state.INDEXING_APPROVED
    LEGACY_ALIASES = state.LEGACY_ALIASES
    LOCALES = state.LOCALES
    ORIGIN = state.ORIGIN
    OUTPUT = state.OUTPUT
    STATE = state.STATE
    _editorial_route = state._editorial_route
    _product_item_for_route = state._product_item_for_route
    about_page = state.about_page
    article_source_links = state.article_source_links
    article_visual_status = state.article_visual_status
    canonical_route_from_localized = state.canonical_route_from_localized
    cap_product_page = state.cap_product_page
    capabilities_page = state.capabilities_page
    catalog_text = state.catalog_text
    contact_page = state.contact_page
    effective_news_items = state.effective_news_items
    esc = state.esc
    faq_page = state.faq_page
    home = state.home
    intro = state.intro
    localized_href = state.localized_href
    localized_item_text = state.localized_item_text
    localized_override = state.localized_override
    migrate_legacy_route_urls = state.migrate_legacy_route_urls
    news_detail_page = state.news_detail_page
    news_listing_page = state.news_listing_page
    page_override_for = state.page_override_for
    products_page = state.products_page
    published_editorial_for_slug = state.published_editorial_for_slug
    route_for = state.route_for
    samples_page = state.samples_page
    seo_page_title = state.seo_page_title
    service_page = state.service_page
    shell = state.shell
    sitemap_enabled = state.sitemap_enabled
    simple_page = state.simple_page
    spanish_html_text = state.spanish_html_text
    spanish_ui_text = state.spanish_ui_text
    text = state.text
    video_page = state.video_page


