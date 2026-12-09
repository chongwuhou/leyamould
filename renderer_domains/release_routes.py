"""Canonical static release route generation.

This module owns route enumeration and page composition. File I/O helpers and
sitemap/manifest output remain in their dedicated modules; the thin
``release_renderer`` facade keeps historical imports stable.
"""
from __future__ import annotations
from contextvars import ContextVar

import html
import json
import os
import re
from pathlib import Path

from .release_helpers import add_alias_page, normalize_article_links, write
from .release_manifest import ReleaseManifestContext, write_release_artifacts
from . import release_helpers as _release_helpers


from .context_binding import bind_context

def _public_route(route: str) -> str:
    value = str(route or "")
    return value[:-5] if value.endswith(".html") else value

def generate() -> dict:
    routes: dict[str, str] = {}
    route_lastmod: dict[str, str] = {}
    redirects: list[str] = []
    legacy_aliases = tuple((str(row.get("from")), str(row.get("to"))) for row in _domain_state().LEGACY_ALIASES if row.get("from") and row.get("to"))
    for locale in _domain_state().LOCALES:
        code = locale["code"]
        for source_route, target_route in legacy_aliases:
            redirects.append(_domain_state().route_for(code, source_route) + " " + _domain_state().route_for(code, target_route) + " 301")
    news_items = _domain_state().effective_news_items("news")
    machine_news_items = _domain_state().effective_news_items("machine")
    def normalized_lastmod(value: object, default: str = "2026-11-30") -> str:
        match = re.search(r"(20\d{2})[-/](\d{2})[-/](\d{2})", str(value or ""))
        return "-".join(match.groups()) if match else default

    # Use the same approved cards that are rendered, never a global build timestamp.
    archive_dates = {
        route: max((normalized_lastmod(row.get("date"), "") for row in rows), default="")
        for route, rows in (("/news/", news_items),
                            ("/Bottle-Cap-Machine/Bottle-Cap-Machine.html", machine_news_items))
    }

    def lastmod_for(route: str, page_override: dict) -> str:
        detail = re.fullmatch(r"/(?:news|Bottle-Cap-Machine)/([a-z0-9-]+)\.html", route)
        if detail:
            editorial = _domain_state().published_editorial_for_slug(detail.group(1))
            if editorial:
                return normalized_lastmod(editorial.get("lastReviewed") or editorial.get("date"))
        item = _domain_state()._product_item_for_route(route)
        if item:
            return normalized_lastmod(item.get("updatedAt") or item.get("lastReviewed") or item.get("date"))
        page_date = normalized_lastmod(page_override.get("updatedAt") or page_override.get("updated_at"), "")
        known_date = max(page_date, archive_dates.get(route, ""))
        if known_date:
            return known_date
        revision = _domain_state().STATE.get("publishRevision")
        return normalized_lastmod(revision.get("updatedAt") if isinstance(revision, dict) else None)

    def add(locale: str, route: str, title: str, description: str, body: str) -> None:
        localized = _domain_state().route_for(locale, route)
        if localized == "/":
            file_path = "index.html"
        elif localized.endswith(".html"):
            file_path = localized.strip("/")
        else:
            file_path = localized.strip("/") + "/index.html"
        page_override = _domain_state().page_override_for(locale, route)
        translated = _domain_state().localized_override(locale, route)
        if _domain_state().CONTENT_POLICY.strict_d1 and locale != "en":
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
            final_title = _domain_state().spanish_ui_text(final_title)
            final_description = _domain_state().spanish_ui_text(final_description)
        # xuyi_page_content stores the reviewed source-language body. A
        # localized D1 override wins for that locale; otherwise Spanish keeps
        # the renderer's translated baseline instead of silently showing an
        # English body from the source-language CMS row.
        source_body = _domain_state().BODY_OVERRIDES.get(route) if locale == "en" else ""
        localized_body = _domain_state().migrate_legacy_route_urls(str(translated.get("mainHtml") or ""))
        if localized_body:
            localized_body = normalize_article_links(locale, localized_body)
        if locale == "es" and localized_body:
            # D1 page overrides are owner-authored HTML fragments.  Normalize
            # only their visible text nodes so stale English fragments cannot
            # bypass the structured renderer, while URLs, media attributes and
            # embedded scripts remain byte-for-byte intact.
            localized_body = _domain_state().spanish_html_text(localized_body)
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
        # Recent mould articles have a reviewed rich D1 payload for Spanish.
        # Older translationOverride rows contain a legacy seven-heading body;
        # letting that fragment win makes Spanish structurally unlike English
        # and drops the D1 FAQ/product/related modules. Keep the URL and CMS
        # row intact, but render the canonical rich article body whenever the
        # published row has seven Spanish sections.
        detail_match = re.fullmatch(r"/(news|Bottle-Cap-Machine)/([a-z0-9-]+)\.html", route)
        if locale == "es" and _domain_state().CONTENT_POLICY.strict_d1 and detail_match:
            detail_category = "news" if detail_match.group(1) == "news" else "machine"
            detail_candidate = next((row for row in _domain_state().effective_news_items(detail_category)
                                     if str(row.get("slug") or "") == detail_match.group(2)), None)
            detail_editorial = detail_candidate.get("editorial") if isinstance(detail_candidate, dict) else None
            detail_sections = detail_editorial.get("sections") if isinstance(detail_editorial, dict) else None
            if isinstance(detail_sections, dict) and isinstance(detail_sections.get("es"), list) and len(detail_sections["es"]) >= 7:
                localized_body = ""
        # Older D1 article HTML can override the structured reviewed body with
        # repeated audit boilerplate or mixed-language source labels. For detail
        # routes only, discard that stale override so the structured article
        # renderer remains the single content owner without changing the D1 row.
        detail_match = re.fullmatch(r"/(news|Bottle-Cap-Machine)/([a-z0-9-]+)\.html", route)
        if detail_match:
            override_text = re.sub(r"<[^>]+>", " ", str(localized_body or source_body or ""))
            stale_tail_en = "Record the decision in the project file"
            stale_tail_es = "Registre la decisión en el expediente del proyecto"
            stale_source_es = "ISO 9001 calidad-management principles"
            if (override_text.count(stale_tail_en) > 1
                    or override_text.count(stale_tail_es) > 1
                    or stale_source_es in override_text):
                localized_body = ""
                source_body = ""
        final_body = normalize_article_links(locale, str(localized_body or source_body or body))
        # Final cleanup for the known legacy D1 article fragment. This is
        # intentionally narrow: it only normalizes the mixed Spanish source
        # label and removes repeated decision-record boilerplate that was
        # copied into every section by the first translation seed.
        if locale == "es":
            final_body = re.sub(re.escape("ISO 9001 calidad-management principles"), "Principios de gestión de la calidad ISO 9001", final_body, flags=re.I)
        for legacy_tail in (
                "Record the decision in the project file, link it to the drawing revision and name the person responsible for confirmation. If the evidence is not available yet, keep the item open and schedule it for the trial review instead of turning an assumption into a specification. This small discipline keeps a later quotation or change request auditable.",
                "Registre la decisión en el expediente del proyecto, relaciónela con la revisión del plano e indique quién debe confirmarla. Si la evidencia aún no está disponible, mantenga el punto abierto y prográmelo para la revisión de la prueba en lugar de convertir un supuesto en una especificación. Esta disciplina sencilla mantiene auditable cualquier cotización o solicitud de cambio posterior.",
        ):
            if final_body.count(legacy_tail) > 1:
                final_body = final_body.replace(legacy_tail, "")
        def _section_fragment(markup: str, class_token: str) -> str:
            marker = re.compile(r'<section\b[^>]*class=["\'][^"\']*' + re.escape(class_token) + r'[^"\']*["\'][^>]*>', re.I)
            match = marker.search(markup or "")
            if not match:
                return ""
            tokens = re.compile(r'<section\b[^>]*>|</section\s*>', re.I)
            depth = 1
            for token in tokens.finditer(markup, match.end()):
                if token.group(0).lower().startswith("<section"):
                    depth += 1
                else:
                    depth -= 1
                    if depth == 0:
                        return markup[match.start():token.end()]
            return ""

        def _replace_section(markup: str, replacement: str, class_token: str) -> str:
            if not replacement:
                return markup
            marker = re.compile(r'<section\b[^>]*class=["\'][^"\']*' + re.escape(class_token) + r'[^"\']*["\'][^>]*>', re.I)
            match = marker.search(markup or "")
            if not match:
                return markup
            tokens = re.compile(r'<section\b[^>]*>|</section\s*>', re.I)
            depth = 1
            for token in tokens.finditer(markup, match.end()):
                if token.group(0).lower().startswith("<section"):
                    depth += 1
                else:
                    depth -= 1
                    if depth == 0:
                        return markup[:match.start()] + replacement + markup[token.end():]
            return markup

        # The video gallery and catalogue trial-video section are managed
        # components. Older D1 mainHtml rows may carry an obsolete inline
        # script; replace only that section with the reviewed renderer output,
        # preserving every other owner-authored fragment in the row.
        if route == "/video/":
            canonical_video = _section_fragment(str(body), "video-gallery-page")
            final_body = _replace_section(final_body, canonical_video, "video-gallery-page")
        elif route == "/products/":
            canonical_catalog_video = _section_fragment(str(body), "catalog-video-section")
            final_body = _replace_section(final_body, canonical_catalog_video, "catalog-video-section")

        # Three reviewed Spanish articles had mechanically mixed source labels
        # and section headings in legacy D1 HTML. Normalize only these exact
        # phrases on their existing routes; do not rewrite other owner text.
        if locale == "es" and detail_match:
            spanish_detail_fixes = {
                "bottle-cap-mould-cavity-balance-acceptance": (
                    ("Mack, Molding Technologies para médicos Molding (cavidad-a-equilibrio de cavidades study)", "Mack, Molding Technologies for Medical Molding (referencia sobre el equilibrio entre cavidades)"),
                    ("Universal Molding, Verifying llenado equilibrio", "Universal Molding, Verifying Fill Balance"),
                    ("uso muestras de llenado parcial", "Use muestras de llenado parcial"),
                ),
                "bottle-cap-mould-remote-trial-video-evidence": (
                    ("U.S. FDA, proceso validación: General Principles y Practices", "U.S. FDA, Process Validation: General Principles and Practices"),
                    ("Othala Tech, Inyección molde prueba y Acceptance lista de comprobación", "Othala Tech, Injection Mold Trial Acceptance Checklist"),
                    ("uso vídeo en directo para mostrar lo que un vídeo editado puede ocultar", "Use vídeo en directo para mostrar lo que un vídeo editado puede ocultar"),
                    ("uso la llamada para recoger evidencia", "Use la llamada para recoger evidencia"),
                    ("ISO standards catalogue — plastics Inyección MOLDEADO y moulded-pieza tolerancias", "Catálogo de normas ISO — plásticos, moldeo por inyección y tolerancias de piezas moldeadas"),
                ),
                "bottle-cap-mould-resin-colour-masterbatch-rfq": (
                    ("Hyneu, plástico Color Masterbatch", "Hyneu, Plastic Color Masterbatch"),
                    ("ISO 9001 calidad management estándar", "ISO 9001 — Sistemas de gestión de la calidad"),
                    ("EU Regulation (EU) No 10/2011 — plástico materiales previsto a contacto Alimentario", "Reglamento (UE) n.º 10/2011 sobre materiales plásticos destinados a entrar en contacto con alimentos"),
                ),
            }.get(detail_match.group(2), ())
            for needle, replacement in spanish_detail_fixes:
                final_body = re.sub(re.escape(needle), replacement, final_body, flags=re.I)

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
            detail_item = next((row for row in _domain_state().effective_news_items(category) if str(row.get("slug") or "") == detail_match.group(2)), None)
            if detail_item:
                # D1 article-body overrides intentionally contain the body
                # fragment only; the old snapshot omitted the shared detail
                # cover. Reattach the published row's reviewed image at the
                # render boundary so localized detail pages cannot lose their
                # natural cover when an owner edits the body.
                if 'class="news-detail-image"' not in final_body and 'news-detail-image--pending' not in final_body:
                    cover_src = str(detail_item.get("image") or "").strip()
                    cover_alt = str(detail_item.get("altEs" if locale == "es" else "alt") or _domain_state().localized_item_text(detail_item, locale, "title")).strip()
                    if cover_src:
                        final_body = '<img class="news-detail-image" src="' + _domain_state().esc(cover_src) + '" alt="' + _domain_state().esc(cover_alt) + '" loading="eager" decoding="async">' + final_body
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
                article_title = _domain_state().localized_item_text(detail_item, locale, "title")
                article_summary = _domain_state().localized_item_text(detail_item, locale, "summary")
                detail_editorial = detail_item.get("editorial") if isinstance(detail_item.get("editorial"), dict) else {}
                article_schema = {
                    "@context": "https://schema.org",
                    "@type": "Article",
                    "headline": article_title,
                    "description": article_summary,
                    "datePublished": str(detail_item.get("date") or "").replace("/", "-"),
                    "dateModified": detail_editorial.get("lastReviewed"),
                    "inLanguage": "es" if locale == "es" else "en",
                    "mainEntityOfPage": _domain_state().ORIGIN + _domain_state().localized_href(locale, route),
                    "author": {"@type": "Person", "name": "Amy Hu", "worksFor": {"@type": "Organization", "name": "LEYA MOULD Co.,Ltd", "url": _domain_state().ORIGIN + "/about/"}},
                    "citation": [value["url"] for value in _domain_state().article_source_links(detail_item)],
                }
                if _domain_state().article_visual_status(detail_item)["approved"]:
                    article_schema["image"] = [_domain_state().ORIGIN + str(detail_item.get("image") or "")]
                final_body += '<script type="application/ld+json">' + json.dumps(article_schema, ensure_ascii=False).replace("</", "<\\/") + "</script>"
                if visible_faq_pairs:
                    faq_schema = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": visible_faq_pairs}
                    final_body += '<script type="application/ld+json">' + json.dumps(faq_schema, ensure_ascii=False).replace("</", "<\\/") + "</script>"
                boundary_text = ("El resultado final queda sujeto al plano aprobado, la prueba del molde y los registros de confirmación del proyecto."
                                 if locale == "es" else
                                 "The final outcome is subject to the approved drawing, mould trial and project confirmation records.")
                if "blog-editorial__boundary" not in final_body:
                    final_body += '<p class="blog-editorial__boundary">' + _domain_state().esc(boundary_text) + "</p>"
                if "Amy Hu" not in final_body:
                    byline_label = "Autora" if locale == "es" else "Author"
                    byline_value = "Amy Hu · revisión de ingeniería de LEYA MOULD" if locale == "es" else "Amy Hu · LEYA MOULD engineering review"
                    final_body = '<p class="blog-editorial__byline"><strong>' + _domain_state().esc(byline_label) + ":</strong> " + _domain_state().esc(byline_value) + "</p>" + final_body
        if locale == "es":
            # Apply one last visible-text pass to the selected body as well.
            # This covers legacy D1 fragments and source-rendered sections that
            # were assembled after the earlier override check, without
            # translating URLs, attributes or embedded script payloads.
            final_body = _domain_state().spanish_html_text(final_body)
            # Apply the reviewed source-label and heading corrections after
            # the legacy Spanish conversion pass. This is limited to the three
            # audited article slugs and does not rewrite owner-authored content.
            if detail_match:
                final_es_output_fixes = {
                    "bottle-cap-mould-cavity-balance-acceptance": (
                        ("Mack, Molding Technologies para médicos Molding", "Mack, Molding Technologies for Medical Molding"),
                        ("Universal Molding, Verifying llenado equilibrio", "Universal Molding, Verifying Fill Balance"),
                    ),
                    "bottle-cap-mould-remote-trial-video-evidence": (
                        ("U.S. FDA, proceso validación: General Principles y Practices", "U.S. FDA, Process Validation: General Principles and Practices"),
                        ("Othala Tech, Inyección molde prueba Acceptance lista de comprobación", "Othala Tech, Injection Mold Trial Acceptance Checklist"),
                        ("uso vídeo en directo para mostrar lo que un vídeo editado puede ocultar", "Utilice un vídeo en directo para mostrar lo que un vídeo editado puede ocultar"),
                        ("uso la llamada para recoger evidencia", "Utilice la llamada para recoger evidencia"),
                        ("ISO standards catalogue — sampling y acceptance references", "Catálogo de normas ISO — referencias de muestreo y aceptación"),
                    ),
                    "bottle-cap-mould-resin-colour-masterbatch-rfq": (
                        ("Hyneu, plástico Color Masterbatch", "Hyneu, Plastic Color Masterbatch"),
                        ("EU Regulation (EU) No 10/2011 — plástico materiales previsto a contacto Alimentario", "Reglamento (UE) n.º 10/2011 sobre materiales plásticos destinados a entrar en contacto con alimentos"),
                    ),
                }.get(detail_match.group(2), ())
                for needle, replacement in final_es_output_fixes:
                    final_body = re.sub(re.escape(needle), replacement, final_body, flags=re.I)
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
        rendered = _domain_state().shell(locale, _domain_state().seo_page_title(final_title), final_description, route, final_body)
        # Final route-based guard for the three audited Spanish articles.
        # The renderer may receive a route without its .html suffix, so do not
        # rely solely on the earlier detail_match object here.
        if locale == "es":
            output_slug = str(route or "").strip("/").rsplit("/", 1)[-1]
            if output_slug.endswith(".html"):
                output_slug = output_slug[:-5]
            final_route_fixes = {
                "bottle-cap-mould-cavity-balance-acceptance": (
                    ("Mack, Molding Technologies para médicos Molding", "Mack, Molding Technologies for Medical Molding"),
                    ("Universal Molding, Verifying llenado equilibrio", "Universal Molding, Verifying Fill Balance"),
                ),
                "bottle-cap-mould-remote-trial-video-evidence": (
                    ("U.S. FDA, proceso validación: General Principles y Practices", "U.S. FDA, Process Validation: General Principles and Practices"),
                    ("Othala Tech, Inyección molde prueba Acceptance lista de comprobación", "Othala Tech, Injection Mold Trial Acceptance Checklist"),
                    ("uso vídeo en directo para mostrar lo que un vídeo editado puede ocultar", "Utilice un vídeo en directo para mostrar lo que un vídeo editado puede ocultar"),
                    ("uso la llamada para recoger evidencia", "Utilice la llamada para recoger evidencia"),
                    ("ISO standards catalogue — sampling y acceptance references", "Catálogo de normas ISO — referencias de muestreo y aceptación"),
                ),
                "bottle-cap-mould-resin-colour-masterbatch-rfq": (
                    ("Hyneu, plástico Color Masterbatch", "Hyneu, Plastic Color Masterbatch"),
                    ("EU Regulation (EU) No 10/2011 — plástico materiales previsto a contacto Alimentario", "Reglamento (UE) n.º 10/2011 sobre materiales plásticos destinados a entrar en contacto con alimentos"),
                ),
            }.get(output_slug, ())
            for needle, replacement in final_route_fixes:
                final_body = re.sub(re.escape(needle), replacement, final_body, flags=re.I)
            rendered = _domain_state().shell(locale, _domain_state().seo_page_title(final_title), final_description, route, final_body)
        # Final-output guard for the one known legacy translation fragment.
        # Keep this after shell composition so no shared wrapper can reintroduce
        # the stale label or repeated audit tail before the file is written.
        rendered = re.sub(re.escape("ISO 9001 calidad-management principles"), "Principios de gestión de la calidad ISO 9001", rendered, flags=re.I)
        if locale == "es":
            # These are reviewed mixed-language fragments from three legacy
            # article source lists. Apply the final visible-output guard after
            # shell composition so no D1/body wrapper can reintroduce them.
            for needle, replacement in (
                ("Mack, Molding Technologies para médicos Molding", "Mack, Molding Technologies for Medical Molding"),
                ("Universal Molding, Verifying llenado equilibrio", "Universal Molding, Verifying Fill Balance"),
                ("U.S. FDA, proceso validación: General Principles y Practices", "U.S. FDA, Process Validation: General Principles and Practices"),
                ("Othala Tech, Inyección molde prueba Acceptance lista de comprobación", "Othala Tech, Injection Mold Trial Acceptance Checklist"),
                ("uso vídeo en directo para mostrar lo que un vídeo editado puede ocultar", "Utilice un vídeo en directo para mostrar lo que un vídeo editado puede ocultar"),
                ("uso la llamada para recoger evidencia", "Utilice la llamada para recoger evidencia"),
                ("ISO standards catalogue — sampling y acceptance references", "Catálogo de normas ISO — referencias de muestreo y aceptación"),
                ("Hyneu, plástico Color Masterbatch", "Hyneu, Plastic Color Masterbatch"),
                ("EU Regulation (EU) No 10/2011 — plástico materiales previsto a contacto Alimentario", "Reglamento (UE) n.º 10/2011 sobre materiales plásticos destinados a entrar en contacto con alimentos"),
            ):
                rendered = re.sub(re.escape(needle), replacement, rendered, flags=re.I)
        for legacy_tail in (
                "Record the decision in the project file, link it to the drawing revision and name the person responsible for confirmation. If the evidence is not available yet, keep the item open and schedule it for the trial review instead of turning an assumption into a specification. This small discipline keeps a later quotation or change request auditable.",
                "Registre la decisión en el expediente del proyecto, relaciónela con la revisión del plano e indique quién debe confirmarla. Si la evidencia aún no está disponible, mantenga el punto abierto y prográmelo para la revisión de la prueba en lugar de convertir un supuesto en una especificación. Esta disciplina sencilla mantiene auditable cualquier cotización o solicitud de cambio posterior.",
        ):
            if rendered.count(legacy_tail) > 1:
                rendered = rendered.replace(legacy_tail, "")
        if locale == "es":
            # Final shell boundary: shared header/footer, title text and any
            # owner-authored fragment must use the same Spanish visible-text
            # rules. Attributes and embedded scripts remain untouched.
            rendered = _domain_state().spanish_html_text(rendered)
            # Keep the three audited source lists natural after the final
            # shared Spanish visible-text normalization pass.
            for needle, replacement in (
                ("Mack, Molding Technologies para médicos Molding", "Mack, Molding Technologies for Medical Molding"),
                ("Universal Molding, Verifying llenado equilibrio", "Universal Molding, Verifying Fill Balance"),
                ("U.S. FDA, proceso validación: General Principles y Practices", "U.S. FDA, Process Validation: General Principles and Practices"),
                ("Othala Tech, Inyección molde prueba Acceptance lista de comprobación", "Othala Tech, Injection Mold Trial Acceptance Checklist"),
                ("uso vídeo en directo para mostrar lo que un vídeo editado puede ocultar", "Utilice un vídeo en directo para mostrar lo que un vídeo editado puede ocultar"),
                ("uso la llamada para recoger evidencia", "Utilice la llamada para recoger evidencia"),
                ("ISO standards catalogue — sampling y acceptance references", "Catálogo de normas ISO — referencias de muestreo y aceptación"),
                ("Hyneu, plástico Color Masterbatch", "Hyneu, Plastic Color Masterbatch"),
                ("EU Regulation (EU) No 10/2011 — plástico materiales previsto a contacto Alimentario", "Reglamento (UE) n.º 10/2011 sobre materiales plásticos destinados a entrar en contacto con alimentos"),
            ):
                rendered = re.sub(re.escape(needle), replacement, rendered, flags=re.I)
        write(file_path, rendered)
        routes[localized] = title
        route_lastmod[localized] = lastmod_for(route, page_override)
    for locale in _domain_state().LOCALES:
        code = locale["code"]
        add(code, "/", _domain_state().text(code, "hero_title"), _domain_state().text(code, "hero_text"), _domain_state().home(code))
        add(code, "/products/", _domain_state().text(code, "products"), _domain_state().text(code, "categories_text"), _domain_state().products_page(code))
        # /products/ is the single catalogue owner. Keep the reference-site
        # route as a one-hop compatibility redirect so two identical pages do
        # not compete for canonical signals.
        catalogue_target = _domain_state().route_for(code, "/products/")
        catalogue_alias = _domain_state().route_for(code, "/Plastic-cap-mold.html")
        redirects.extend([catalogue_alias + " " + catalogue_target + " 301", _public_route(catalogue_alias) + " " + catalogue_target + " 301"])
        for cap_item in _domain_state().CAP_MOULD_SERIES:
            add(code, cap_item["route"], _domain_state().catalog_text(code, cap_item, "title"), _domain_state().catalog_text(code, cap_item, "description"), _domain_state().cap_product_page(code, cap_item))
        about_body = _domain_state().about_page(code)
        add(code, "/about/", _domain_state().text(code, "about_title"), _domain_state().text(code, "about_text"), about_body)
        add(code, "/capabilities/", _domain_state().text(code, "capabilities"), _domain_state().text(code, "technical_text"), _domain_state().capabilities_page(code))
        capabilities_body = _domain_state().capabilities_page(code)
        for service in _domain_state().CATALOG["services"]:
            add(code, "/capabilities/" + service["slug"] + "/", service["title"], service["text"], _domain_state().service_page(code, service))
        add(code, "/manufacturing/", _domain_state().text(code, "process"), _domain_state().text(code, "process_title"), _domain_state().simple_page(code, "/manufacturing/", _domain_state().text(code, "process"), _domain_state().text(code, "process_title"), '<p>' + _domain_state().esc(_domain_state().text(code, "process_title")) + '</p><p>' + _domain_state().esc(_domain_state().text(code, "technical_text")) + '</p>'))
        add(code, "/quality-control/", _domain_state().text(code, "footer_quality"), _domain_state().text(code, "technical_text"), _domain_state().simple_page(code, "/quality-control/", _domain_state().text(code, "footer_quality"), _domain_state().text(code, "technical_text"), '<p>' + _domain_state().esc(_domain_state().text(code, "technical_text")) + '</p>'))
        add(code, "/request-sample/", _domain_state().text(code, "quote"), _domain_state().text(code, "resources_text"), _domain_state().contact_page(code))
        contact_body = _domain_state().contact_page(code)
        add(code, "/contact/", _domain_state().text(code, "contact"), _domain_state().text(code, "contact_intro"), contact_body)
        samples_title = "Plastic Cap Samples" if code == "en" else ("Muestras de tapas de plástico" if code == "es" else _domain_state().text(code, "samples"))
        samples_body = _domain_state().samples_page(code)
        add(code, "/samples/", samples_title, "Explore plastic bottle cap samples manufactured with precision moulds.", samples_body)
        news_title = "News & Updates" if code == "en" else "Noticias y novedades"
        news_description = "Stay informed with LEYA MOULD mould technology, project notes and engineering insights." if code == "en" else "Conozca las novedades técnicas y los proyectos de LEYA MOULD."
        news_category_label = "NOTICIAS Y NOVEDADES" if code == "es" else "NEWS & INSIGHTS"
        machine_category_label = "MÁQUINAS PARA TAPAS" if code == "es" else "BOTTLE CAP MACHINE"
        bottle_news_category_label = "NOTICIAS SOBRE MOLDES DE TAPAS" if code == "es" else "BOTTLE CAP MOULDS"
        news_body = _domain_state().news_listing_page(code, "/news/", news_title, news_description, news_items, "/news/", news_category_label)
        add(code, "/news/", news_title, news_description, news_body)
        # The former bottle-cap archive duplicated the full News collection.
        # Keep the historical route but make News the single aggregate owner.
        news_target = _domain_state().route_for(code, "/news/")
        news_alias = _domain_state().route_for(code, "/news/Bottle-cap-molds.html")
        redirects.extend([news_alias + " " + news_target + " 301", _public_route(news_alias) + " " + news_target + " 301"])
        add(code, "/Bottle-Cap-Machine/Bottle-Cap-Machine.html", "Bottle Cap Machine" if code == "en" else "Máquinas para tapas de botella", "Machine, process and quality notes for complete bottle-cap production lines." if code == "en" else "Notas de máquinas, procesos y calidad para líneas de tapas.", _domain_state().news_listing_page(code, "/Bottle-Cap-Machine/Bottle-Cap-Machine.html", "Bottle Cap Machine" if code == "en" else "Máquinas para tapas de botella", "Machine, process and quality notes for complete bottle-cap production lines." if code == "en" else "Notas de máquinas, procesos y calidad para líneas de tapas.", machine_news_items, "/Bottle-Cap-Machine/", machine_category_label))
        for item in news_items:
            detail_route = "/news/" + item["slug"] + ".html"
            add(code, detail_route, _domain_state().localized_item_text(item, code, "title"), _domain_state().localized_item_text(item, code, "summary"), _domain_state().news_detail_page(code, detail_route, item, "/news/", news_category_label))
        for item in machine_news_items:
            detail_route = "/Bottle-Cap-Machine/" + item["slug"] + ".html"
            add(code, detail_route, _domain_state().localized_item_text(item, code, "title"), _domain_state().localized_item_text(item, code, "summary"), _domain_state().news_detail_page(code, detail_route, item, "/Bottle-Cap-Machine/Bottle-Cap-Machine.html", machine_category_label))
        video_title = "Video Gallery" if code == "en" else "Galería de vídeos"
        video_description = "Watch our latest mould demonstrations, factory tours, and technical insights." if code == "en" else "Vea nuestras demostraciones de moldes y conocimientos técnicos."
        video_body = _domain_state().video_page(code)
        add(code, "/video/", video_title, video_description, video_body)
        add(code, "/faq/", _domain_state().text(code, "faq_title"), _domain_state().text(code, "faq_intro"), _domain_state().faq_page(code))
        add(code, "/privacy-policy/", _domain_state().text(code, "privacy_title"), _domain_state().text(code, "privacy_text"), _domain_state().simple_page(code, "/privacy-policy/", _domain_state().text(code, "privacy_title"), _domain_state().text(code, "privacy_text"), '<p>' + _domain_state().esc(_domain_state().text(code, "privacy_text")) + '</p>'))
    not_found = _domain_state().shell("en", "Page Not Found | LEYA MOULD", "The requested page could not be found.", "/404.html", _domain_state().intro("en", "Page Not Found", "The requested page could not be found.", "/404.html") + '<section class="section"><div class="shell"><a class="button" href="/">Back to Home →</a></div></section>')
    write("404.html", not_found)
    write_release_artifacts(
        ReleaseManifestContext(
            output=_domain_state().OUTPUT,
            origin=_domain_state().ORIGIN,
            indexing_approved=bool(_domain_state().INDEXING_APPROVED),
            locales=tuple(_domain_state().LOCALES),
            canonical_route_from_localized=_domain_state().canonical_route_from_localized,
            sitemap_enabled=_domain_state().sitemap_enabled,
            esc=_domain_state().esc,
        ),
        routes,
        route_lastmod,
        redirects,
    )
    return {"routes": routes, "locales": _domain_state().LOCALES}




_DOMAIN_STATE: ContextVar = ContextVar("renderer_domain_state")

def _domain_state():
    try:
        return _DOMAIN_STATE.get()
    except LookupError as exc:
        raise RuntimeError("renderer domain is not bound") from exc

def bind(context) -> None:
    """Bind one immutable renderer state view for this build."""
    _DOMAIN_STATE.set(bind_context(context))
    _release_helpers.bind(context)


