"""Canonical renderer chrome domain.

This module receives all runtime data through configure; it never reads
D1/R2 directly.
"""
from __future__ import annotations
from contextvars import ContextVar

import html
import json
import os
import re
from pathlib import Path

from .context_binding import bind_context

from .navigation import catalog_text, effective_robots, esc, localized_href, page_override_for, product_slug_for_route, route_for, public_route, text
from .chrome import render_template
def seo_page_title(value: str) -> str:
    """Return one clean brand-suffixed title for every canonical page.

    Older D1 SEO rows may already contain the shared brand suffix.  Removing
    only repeated trailing suffixes keeps the editor's actual title intact
    while preventing ``LEYA MOULD | LEYA MOULD`` from reaching SERPs and
    structured data.
    """
    title = str(value or "").strip()
    suffix = re.escape(_domain_state().BRAND_DISPLAY)
    title = re.sub(r"(?:\s*\|\s*" + suffix + r")+\s*$", "", title, flags=re.I)
    return (title + " | " + _domain_state().BRAND_DISPLAY).strip(" |")

def _product_item_for_route(route: str) -> dict | None:
    """Return the D1-backed product-family row for a canonical route.

    Product-family pages are not SKU detail pages.  The row is still the
    authoritative source for the family slug and approved hero image, so the
    structured data must not fall back to the generic About image.
    """
    slug = product_slug_for_route(str(route or ""))
    if not slug:
        return None
    return next((item for item in _domain_state().CATALOG.get("categories", [])
                 if isinstance(item, dict) and str(item.get("slug") or "").strip().lower() == slug), None)

def _product_image_url(item: dict | None) -> str:
    """Resolve a product-family image without inventing or borrowing a SKU."""
    if not isinstance(item, dict):
        return ""
    path = str(item.get("image") or "").strip()
    if not path:
        structured = item.get("categoryCopy") if isinstance(item.get("categoryCopy"), dict) else {}
        hero = structured.get("hero") if isinstance(structured.get("hero"), dict) else {}
        path = str(hero.get("image") or "").strip()
    if not path:
        return ""
    if path.startswith(("https://", "http://")):
        return path if path.startswith(_domain_state().ORIGIN + "/") else ""
    if path.startswith(("/media/", "/assets/")):
        return _domain_state().ORIGIN + path
    # Legacy reference paths are resolved only through the reviewed media map;
    # an unmapped path is deliberately rejected so Product schema never labels
    # a source-site image as a LEYA-owned upload.
    # The checked-in media manifest is keyed by the reference origin, not the
    # LEYA public origin.  Resolve that reviewed source path before allowing
    # it into Product/OG schema; never fall back to the generic About image.
    mapped = _domain_state().LEGACY_MEDIA_MAP.get(path) or _domain_state().LEGACY_MEDIA_MAP.get("https://www.cap-molds.com" + (path if path.startswith("/") else "/" + path))
    if mapped and str(mapped).startswith(("/media/", "/assets/")):
        return _domain_state().ORIGIN + str(mapped)
    return ""

def _absolute_social_image(route: str) -> str:
    product_item = _product_item_for_route(route)
    product_image = _product_image_url(product_item)
    if product_image:
        return product_image
    detail = re.fullmatch(r"/(?:news|Bottle-Cap-Machine)/([a-z0-9-]+)\.html", str(route or ""))
    editorial = _domain_state().published_editorial_for_slug(detail.group(1)) if detail else {}
    if detail and editorial:
        cover = str(editorial.get("cover") or editorial.get("image") or "")
        if cover.startswith("/"):
            return _domain_state().ORIGIN + cover
    row = page_override_for("en", route)
    candidate = str(row.get("ogImage") or row.get("og_image") or "").strip()
    if candidate.startswith("https://"):
        return candidate
    if candidate.startswith("/"):
        return _domain_state().ORIGIN + candidate
    # A stable, compressed LEYA-specific image is preferable to a remote
    # reference-site asset and is available on every generated locale route.
    return _domain_state().ORIGIN + "/assets/about/about-hero-generated.webp"

def _product_faq_pairs(item: dict | None, locale: str) -> list[tuple[str, str]]:
    if not isinstance(item, dict):
        return []
    field = "faqsEs" if locale == "es" else "faqs"
    rows = item.get(field)
    if not isinstance(rows, list):
        return []
    result = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        question = str(row.get("question") or "").strip()
        answer = str(row.get("answer") or "").strip()
        if locale == "es":
            question, answer = _domain_state().spanish_ui_text(question), _domain_state().spanish_ui_text(answer)
        if len(question) >= 8 and len(answer) >= 15:
            result.append((question, answer))
    return result[:8]

def _json_ld(locale: str, title: str, description: str, route: str, canonical: str, image_url: str) -> str:
    return _domain_state().build_json_ld({
        "locale": locale, "title": title, "description": description, "route": route,
        "canonical": canonical, "image_url": image_url, "origin": _domain_state().ORIGIN,
        "brand_legal": _domain_state().BRAND_LEGAL, "brand_display": _domain_state().BRAND_DISPLAY, "email": _domain_state().EMAIL,
        "whatsapp": _domain_state().WHATSAPP, "address": _domain_state().ADDRESS, "logo_src": _domain_state().LOGO_SRC,
        # Strict builds derive article identity from the same published D1
        # projection used by the listing/detail renderer; the checked-in
        # editorial registry is only a local preview source.
        "editorial_by_slug": {str(item.get("slug")): item for category in ("news", "machine") for item in _domain_state().effective_news_items(category) if item.get("slug")},
        "product_item_for_route": _product_item_for_route,
        "product_image_url": _product_image_url,
        "product_faq_pairs": _product_faq_pairs,
        "cap_mould_series": _domain_state().CAP_MOULD_SERIES,
        "catalog_text": catalog_text, "localized_href": localized_href,
        "text": text, "route_for": route_for,
    })
    # The former inline graph is retained below only as a migration reference;
    # all production calls return the typed graph above.
    organization_id = _domain_state().ORIGIN + "/#organization"
    graph = [
        {
            "@type": "Organization",
            "@id": organization_id,
            "name": _domain_state().BRAND_LEGAL,
            "alternateName": _domain_state().BRAND_DISPLAY,
            "url": _domain_state().ORIGIN + "/",
            "email": _domain_state().EMAIL,
            "telephone": _domain_state().WHATSAPP,
            "logo": {"@type": "ImageObject", "url": _domain_state().ORIGIN + _domain_state().LOGO_SRC.split("?", 1)[0]},
            "address": {
                "@type": "PostalAddress",
                "streetAddress": _domain_state().ADDRESS,
                "addressLocality": "Taizhou",
                "addressRegion": "Zhejiang",
                "addressCountry": "CN",
            },
        },
        {
            "@type": "WebSite",
            "@id": _domain_state().ORIGIN + "/#website",
            "url": _domain_state().ORIGIN + "/",
            "name": _domain_state().BRAND_DISPLAY,
            "publisher": {"@id": organization_id},
            "inLanguage": locale,
        },
    ]
    detail = re.fullmatch(r"/(?:news|Bottle-Cap-Machine)/([a-z0-9-]+)\.html", str(route or ""))
    page_type = "Article" if detail and detail.group(1) in _domain_state().EDITORIAL_BY_SLUG else ("CollectionPage" if route in {"/products/", "/Plastic-cap-mold.html", "/news/", "/video/"} else "WebPage")
    page = {
        "@type": page_type,
        "@id": canonical + "#webpage",
        "url": canonical,
        "name": title,
        "description": description,
        "inLanguage": locale,
        "isPartOf": {"@id": _domain_state().ORIGIN + "/#website"},
        "about": {"@id": organization_id},
    }
    if image_url:
        page["primaryImageOfPage"] = {"@type": "ImageObject", "url": image_url}
    if route.startswith("/product/"):
        item = _product_item_for_route(route)
        product_id = canonical + "#product"
        # Product structured data may only claim the reviewed family image;
        # never borrow the generic About/OG image for a product SKU.
        product_image = _product_image_url(item)
        product = {
            "@type": "Product",
            "@id": product_id,
            "name": title,
            "description": description,
            "url": canonical,
            "image": [product_image],
            "inLanguage": locale,
            "brand": {"@type": "Brand", "name": _domain_state().BRAND_DISPLAY},
            "manufacturer": {"@id": organization_id},
            "category": str((item or {}).get("titleEs" if locale == "es" else "title") or (item or {}).get("title") or "Plastic mould tooling"),
        }
        if not product_image:
            product.pop("image", None)
        page["mainEntity"] = {"@id": product_id}
        if product_image:
            page["primaryImageOfPage"] = {"@type": "ImageObject", "url": product_image}
        faq_pairs = _product_faq_pairs(item, locale)
        if faq_pairs:
            graph.append(product)
            graph.append({
                "@type": "FAQPage",
                "@id": canonical + "#faq",
                "url": canonical,
                "inLanguage": locale,
                "mainEntity": [
                    {"@type": "Question", "name": question,
                     "acceptedAnswer": {"@type": "Answer", "text": answer}}
                    for question, answer in faq_pairs
                ],
            })
        else:
            graph.append(product)
    elif route in {"/products/", "/Plastic-cap-mold.html"}:
        # Aggregate catalogues expose a valid Product entity for every
        # approved family instead of leaving category pages as an untyped
        # collection. Images are included only when the family has a reviewed
        # LEYA asset.
        product_entities = []
        item_list = []
        for position, item in enumerate(_domain_state().CAP_MOULD_SERIES, 1):
            family_title = catalog_text(locale, item, "title")
            family_description = catalog_text(locale, item, "description")
            family_url = _domain_state().ORIGIN + localized_href(locale, str(item.get("route") or "/products/"))
            product_id = family_url + "#product"
            entity = {
                "@type": "Product",
                "@id": product_id,
                "name": family_title,
                "description": family_description,
                "url": family_url,
                "inLanguage": locale,
                "brand": {"@type": "Brand", "name": _domain_state().BRAND_DISPLAY},
                "manufacturer": {"@id": organization_id},
            }
            family_image = _product_image_url(item)
            if family_image:
                entity["image"] = [family_image]
            product_entities.append(entity)
            item_list.append({"@type": "ListItem", "position": position, "url": family_url, "item": {"@id": product_id}})
        graph.extend(product_entities)
        graph.append({"@type": "ItemList", "@id": canonical + "#product-list", "itemListElement": item_list})
    elif detail and detail.group(1) in _domain_state().EDITORIAL_BY_SLUG:
        editorial = _domain_state().EDITORIAL_BY_SLUG[detail.group(1)]
        page["author"] = {
            "@type": "Person",
            "name": "Amy Hu",
            "worksFor": {
                "@type": "Organization",
                "name": _domain_state().BRAND_LEGAL,
                "url": _domain_state().ORIGIN + "/about/",
            },
        }
        page["datePublished"] = str(editorial.get("date") or "").replace("/", "-")
        page["dateModified"] = editorial.get("lastReviewed")
        page["headline"] = title
        if image_url:
            page["image"] = [image_url]
    graph.append(page)
    crumbs = [{"@type": "ListItem", "position": 1, "name": text(locale, "home"), "item": _domain_state().ORIGIN + localized_href(locale, "/")}]
    if route != "/":
        if route.startswith("/product/"):
            crumbs.append({"@type": "ListItem", "position": 2, "name": text(locale, "products"), "item": _domain_state().ORIGIN + localized_href(locale, "/products/")})
            crumbs.append({"@type": "ListItem", "position": 3, "name": title, "item": canonical})
        else:
            crumbs.append({"@type": "ListItem", "position": 2, "name": title, "item": canonical})
        graph.append({"@type": "BreadcrumbList", "@id": canonical + "#breadcrumb", "itemListElement": crumbs})
    payload = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, separators=(",", ":"))
    return payload.replace("</", "<\\/")

def head(locale: str, title: str, description: str, route: str) -> str:
    robots = effective_robots(route)
    canonical = _domain_state().ORIGIN + public_route(route_for(locale, route))
    alternates = ''.join('<link rel="alternate" hreflang="' + esc(lang["code"]) + '" href="' + esc(_domain_state().ORIGIN + public_route(route_for(lang["code"], route))) + '">' for lang in _domain_state().LOCALES)
    default_locale = next((lang for lang in _domain_state().LOCALES if lang["code"] == _domain_state().CONFIG["site"].get("defaultLocale", "en")), _domain_state().LOCALES[0])
    alternates += '<link rel="alternate" hreflang="x-default" href="' + esc(_domain_state().ORIGIN + public_route(route_for(default_locale["code"], route))) + '">'
    image_url = _absolute_social_image(route)
    detail = re.fullmatch(r"/(?:news|Bottle-Cap-Machine)/([a-z0-9-]+)\.html", str(route or ""))
    if detail and _domain_state().published_editorial_for_slug(detail.group(1)) and not _domain_state().article_visual_status({"slug": detail.group(1)})["approved"]:
        # Do not expose a graphic/illustration as a social preview while a
        # verified natural project photograph is still pending.
        image_url = ""
    structured_data = _json_ld(locale, title, description, route, canonical, image_url)
    # Bump the asset version whenever shared header/topbar CSS changes so live
    # browsers do not keep an older cached stylesheet during visual acceptance.
    # Bump the shared stylesheet cache key whenever the global mould shell
    # changes.  Cloudflare may retain the previous immutable asset URL, so
    # deploying CSS under the same query string can leave live headers stale.
    base = render_template("head", TITLE=esc(title), DESCRIPTION=esc(description)[:240], ASSET_VERSION="mould-v59")
    if route.startswith("/product/"):
        base = base.replace('</head>', '<link rel="stylesheet" href="/assets/mould-category.css?v=mould-detail-8"></head>', 1)
    social_image = ('<meta property="og:image" content="' + esc(image_url) + '"><meta property="og:image:alt" content="' + esc(_domain_state().BRAND_DISPLAY) + '">' +
                    '<meta name="twitter:image" content="' + esc(image_url) + '">') if image_url else ''
    seo = ('<link rel="canonical" href="' + esc(canonical) + '">' + alternates +
           '<meta property="og:type" content="website"><meta property="og:url" content="' + esc(canonical) + '">' +
           '<meta property="og:title" content="' + esc(title) + '"><meta property="og:description" content="' + esc(description) + '">' +
           social_image +
           '<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="' + esc(title) + '">' +
           '<meta name="twitter:description" content="' + esc(description) + '">' +
           '<script type="application/ld+json">' + structured_data + '</script>')
    base = base.replace('<html lang="en">', '<html lang="' + esc(locale) + '">', 1).replace('noindex,nofollow', robots, 1)
    return base.replace('</head>', seo + '</head>', 1)



_DOMAIN_STATE: ContextVar = ContextVar("renderer_domain_state")

def _domain_state():
    try:
        return _DOMAIN_STATE.get()
    except LookupError as exc:
        raise RuntimeError("renderer domain is not bound") from exc

def bind(context) -> None:
    """Bind one immutable renderer state view for this build."""
    _DOMAIN_STATE.set(bind_context(context))
