"""Typed JSON-LD models for the LEYA source renderer.

The renderer supplies already-normalized page/product/editorial values. This
module only builds the graph; it never parses or rewrites generated HTML.
"""
from __future__ import annotations

import json
import re
from datetime import date
from typing import Any, Mapping


def _article_day(value: object) -> str:
    """Only emit a valid, explicitly stored editorial date."""
    text = str(value or "").strip()
    if not re.fullmatch(r"\d{4}[-/]\d{2}[-/]\d{2}(?:[T ].*)?", text):
        return ""
    try:
        return date.fromisoformat(text[:10].replace("/", "-")).isoformat()
    except ValueError:
        return ""


def article_dates(item: Mapping[str, Any], *, verified_content_revision: str = "") -> dict[str, str]:
    """The visible publication date is not a review or database-write time.

    An explicitly recorded modification takes precedence. A previously
    approved, actually changed body may carry its verified revision date.
    A review or an arbitrary status/metadata write alone proves neither.
    """
    editorial = item.get("editorial")
    editorial = editorial if isinstance(editorial, dict) else {}
    published = _article_day(item.get("date"))
    result = {"datePublished": published} if published else {}
    explicit = item.get("dateModified") or editorial.get("dateModified")
    modified = _article_day(explicit)
    confirmed_revision = _article_day(verified_content_revision)
    if published and modified and modified >= published:
        result["dateModified"] = modified
    elif not explicit and published and confirmed_revision > published:
        result["dateModified"] = confirmed_revision
    return result


def article_review_date(item: Mapping[str, Any]) -> str:
    editorial = item.get("editorial")
    editorial = editorial if isinstance(editorial, dict) else {}
    return max(_article_day(item.get("lastReviewed")), _article_day(editorial.get("lastReviewed")))


def build_json_ld(ctx: Mapping[str, Any]) -> str:
    locale = str(ctx["locale"])
    title = str(ctx["title"])
    description = str(ctx["description"])
    route = str(ctx["route"])
    canonical = str(ctx["canonical"])
    image_url = str(ctx.get("image_url") or "")
    origin = str(ctx["origin"])
    organization_id = origin + "/#organization"
    brand_legal = str(ctx["brand_legal"])
    brand_display = str(ctx["brand_display"])
    graph: list[dict[str, Any]] = [
        {
            "@type": "Organization", "@id": organization_id,
            "name": brand_legal, "alternateName": brand_display,
            "url": origin + "/", "email": str(ctx["email"]),
            "telephone": str(ctx["whatsapp"]),
            "logo": {"@type": "ImageObject", "url": origin + str(ctx["logo_src"]).split("?", 1)[0]},
            "address": {
                "@type": "PostalAddress", "streetAddress": str(ctx["address"]),
                "addressLocality": "Taizhou", "addressRegion": "Zhejiang", "addressCountry": "CN",
            },
        },
        {
            "@type": "WebSite", "@id": origin + "/#website", "url": origin + "/",
            "name": brand_display, "publisher": {"@id": organization_id}, "inLanguage": locale,
        },
    ]
    editorial_by_slug = ctx.get("editorial_by_slug", {})
    detail = re.fullmatch(r"/(?:news|Bottle-Cap-Machine)/([a-z0-9-]+)\.html", route)
    # The visible body owns the single Article and its actual citations/FAQ.
    # The shared head describes its WebPage and points at that Article ID.
    page_type = "CollectionPage" if route in {"/products/", "/Plastic-cap-mold.html", "/news/", "/video/"} else "WebPage"
    page: dict[str, Any] = {
        "@type": page_type, "@id": canonical + "#webpage", "url": canonical,
        "name": title, "description": description, "inLanguage": locale,
        "isPartOf": {"@id": origin + "/#website"}, "about": {"@id": organization_id},
    }
    if image_url:
        page["primaryImageOfPage"] = {"@type": "ImageObject", "url": image_url}
    product_item_for_route = ctx["product_item_for_route"]
    product_image_url = ctx["product_image_url"]
    product_faq_pairs = ctx["product_faq_pairs"]
    if route.startswith("/product/"):
        item = product_item_for_route(route)
        product_id = canonical + "#product"
        product_image = product_image_url(item)
        product: dict[str, Any] = {
            "@type": "Product", "@id": product_id, "name": title,
            "description": description, "url": canonical, "inLanguage": locale,
            "brand": {"@type": "Brand", "name": brand_display},
            "manufacturer": {"@id": organization_id},
            "category": str((item or {}).get("titleEs" if locale == "es" else "title") or (item or {}).get("title") or "Plastic mould tooling"),
        }
        if product_image:
            product["image"] = [product_image]
        page["mainEntity"] = {"@id": product_id}
        if product_image:
            page["primaryImageOfPage"] = {"@type": "ImageObject", "url": product_image}
        faq_pairs = product_faq_pairs(item, locale)
        graph.append(product)
        if faq_pairs:
            graph.append({
                "@type": "FAQPage", "@id": canonical + "#faq", "url": canonical,
                "inLanguage": locale,
                "mainEntity": [{"@type": "Question", "name": question,
                                "acceptedAnswer": {"@type": "Answer", "text": answer}}
                               for question, answer in faq_pairs],
            })
    elif route in {"/products/", "/Plastic-cap-mold.html"}:
        product_entities = []
        item_list = []
        catalog_text = ctx["catalog_text"]
        localized_href = ctx["localized_href"]
        for position, item in enumerate(ctx["cap_mould_series"], 1):
            family_title = catalog_text(locale, item, "title")
            family_description = catalog_text(locale, item, "description")
            family_url = origin + localized_href(locale, str(item.get("route") or "/products/"))
            product_id = family_url + "#product"
            entity = {
                "@type": "Product", "@id": product_id, "name": family_title,
                "description": family_description, "url": family_url, "inLanguage": locale,
                "brand": {"@type": "Brand", "name": brand_display},
                "manufacturer": {"@id": organization_id},
            }
            family_image = product_image_url(item)
            if family_image:
                entity["image"] = [family_image]
            product_entities.append(entity)
            item_list.append({"@type": "ListItem", "position": position, "url": family_url, "item": {"@id": product_id}})
        graph.extend(product_entities)
        graph.append({"@type": "ItemList", "@id": canonical + "#product-list", "itemListElement": item_list})
    elif detail and detail.group(1) in editorial_by_slug:
        editorial = editorial_by_slug[detail.group(1)]
        page["mainEntity"] = {"@id": canonical + "#article"}
        reviewed = article_review_date(editorial)
        if reviewed:
            page["lastReviewed"] = reviewed
    graph.append(page)
    text = ctx["text"]
    route_for = ctx["route_for"]
    crumbs = [{"@type": "ListItem", "position": 1, "name": text(locale, "home"), "item": origin + route_for(locale, "/")}]
    if route != "/":
        if route.startswith("/product/"):
            crumbs.extend([
                {"@type": "ListItem", "position": 2, "name": text(locale, "products"), "item": origin + route_for(locale, "/products/")},
                {"@type": "ListItem", "position": 3, "name": title, "item": canonical},
            ])
        else:
            crumbs.append({"@type": "ListItem", "position": 2, "name": title, "item": canonical})
        graph.append({"@type": "BreadcrumbList", "@id": canonical + "#breadcrumb", "itemListElement": crumbs})
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

