"""Canonical renderer chrome domain.

This module receives all runtime data through set_context; it never reads
D1/R2 directly.
"""
from __future__ import annotations

import html
import json
import os
import re
from pathlib import Path

from .context_binding import bind_context

def navigation_label(url: str, fallback: str, locale: str = "en") -> str:
    """Use D1's reviewed source-language label without changing menu structure.

    The navigation table is intentionally source-language/global. Localized
    labels continue to come from the D1 common-copy map and the reviewed
    catalogue fields, so an English admin edit cannot leak into Spanish.
    """
    if locale == "es":
        route_labels = {
            "/about/": text("es", "about"), "/faq/": text("es", "faq_title"),
            "/capabilities/": text("es", "machine"), "/samples/": text("es", "samples"),
            "/news/": text("es", "news"), "/video/": text("es", "video"),
            "/contact/": text("es", "contact_us"),
            "/news/Bottle-cap-molds.html": "Noticias sobre moldes de tapas",
            "/Bottle-Cap-Machine/Bottle-Cap-Machine.html": "Máquinas para tapas de botella",
        }
        if url in route_labels:
            return route_labels[url]
        for item in CATALOG.get("categories", []):
            if isinstance(item, dict) and str(item.get("route") or "") == url:
                return spanish_ui_text(str(item.get("navTitleEs") or item.get("titleEs") or fallback))
    rows = [row for row in NAVIGATION if str(row.get("url") or "") == url]
    rows.sort(key=lambda row: (int(row.get("sort_order", row.get("sortOrder", 999)) or 999), str(row.get("id", ""))))
    if not rows:
        return fallback
    row = rows[0]
    translations = row.get("translations") if isinstance(row.get("translations"), dict) else {}
    localized = translations.get(locale) if isinstance(translations, dict) else None
    if locale == "es" and not localized:
        # Older D1 navigation rows have no translations_json column value yet.
        # Use the reviewed catalogue fields and shared labels until the seed
        # migration fills the missing D1 translations.
        route_labels = {
            "/about/": text("es", "about"), "/faq/": text("es", "faq_title"),
            "/capabilities/": text("es", "machine"), "/samples/": text("es", "samples"),
            "/news/": text("es", "news"), "/video/": text("es", "video"),
            "/contact/": text("es", "contact_us"),
            "/news/Bottle-cap-molds.html": "Noticias sobre moldes de tapas",
            "/Bottle-Cap-Machine/Bottle-Cap-Machine.html": "Máquinas para tapas de botella",
        }
        localized = route_labels.get(url)
        if not localized:
            for item in CATALOG.get("categories", []):
                if isinstance(item, dict) and str(item.get("route") or "") == url:
                    localized = item.get("navTitleEs") or item.get("titleEs")
                    break
    value = str(localized or row.get("label") or fallback)
    return spanish_ui_text(value) if locale == "es" else value

def product_navigation_items() -> list[dict]:
    """Merge D1 product children with the checked-in visual catalogue.

    D1 controls additions, order and labels; the catalogue keeps existing
    families visible when an older database has not yet been seeded with every
    child row.
    """
    by_route = {str(item.get("route") or ""): item for item in CAP_MOULD_SERIES if isinstance(item, dict)}
    children = [row for row in NAVIGATION if str(row.get("parent_id") or row.get("parentId") or "") == "products" and str(row.get("url") or "").startswith("/")]
    children.sort(key=lambda row: (int(row.get("sort_order", row.get("sortOrder", 999)) or 999), str(row.get("id", ""))))
    result = []
    seen = set()
    for row in children:
        route = str(row.get("url") or "")
        item = by_route.get(route)
        if item is None:
            match = re.fullmatch(r"/product/([a-z0-9][a-z0-9-]{1,63})\.html", route)
            if match:
                item = {"slug": match.group(1), "route": route, "title": str(row.get("label") or match.group(1).replace("-", " ").title()), "navTitle": str(row.get("label") or "")}
        if item and route not in seen:
            item = dict(item)
            item["_navLabel"] = row.get("label") or ""
            result.append(item)
            seen.add(route)
    for item in CAP_MOULD_SERIES:
        route = str(item.get("route") or "")
        if route not in seen:
            result.append(item)
    return result

def localized_override(locale: str, route: str) -> dict:
    value = TRANSLATION_OVERRIDES.get(("page:" + route, locale))
    return value if isinstance(value, dict) else {}

def product_slug_for_route(route: str) -> str:
    """Resolve a public product route to the catalogue's canonical slug."""
    manifest_slug = PRODUCT_SLUG_BY_ROUTE.get(str(route or ""))
    if manifest_slug:
        return manifest_slug
    for item in CATALOG.get("categories", []):
        if not isinstance(item, dict):
            continue
        if str(item.get("route") or "") == route:
            return str(item.get("slug") or "").strip().lower()
    match = re.fullmatch(r"/product/([^/]+)\.html", route)
    return match.group(1).strip().lower() if match else ""

def page_override_for(locale: str, route: str) -> dict:
    """Return route metadata, preferring the product SEO row for this locale."""
    value = dict(PAGE_OVERRIDES.get(route, {}))
    if locale == "es" and route in ES_SEO and not CONTENT_POLICY.strict_d1:
        # site_pages stores the source-language SEO row.  Until a localized
        # page override exists, the reviewed Spanish SEO registry is the
        # correct locale-specific value; it must not inherit English metadata.
        title, description = ES_SEO[route]
        value["seoTitle"] = title
        value["metaDescription"] = description
    slug = product_slug_for_route(route)
    if slug:
        product = PRODUCT_SEO_OVERRIDES.get((slug, locale)) or PRODUCT_SEO_OVERRIDES.get((slug, "en"))
        if not product:
            # Older published product rows were seeded with reviewed localized
            # title/description fields before xuyi_product_seo was introduced.
            # They are still D1-owned values, so use them as the effective SEO
            # record rather than falling back to a source-only string.
            for row in STATE.get("products", []):
                if not isinstance(row, dict) or str(row.get("model") or "").strip().lower() != slug:
                    continue
                content = row.get("content") if isinstance(row.get("content"), dict) else {}
                suffix = "Es" if locale == "es" else ""
                title = str(content.get("seoTitle" + suffix) or content.get("titleEs" if locale == "es" else "title") or content.get("nameEs" if locale == "es" else "name") or "").strip()
                description = str(content.get("seoDescription" + suffix) or content.get("descriptionEs" if locale == "es" else "description") or content.get("shortEs" if locale == "es" else "short") or "").strip()
                if title and description:
                    product = {"seoTitle": title, "metaDescription": description}
                break
        if not product:
            if not CONTENT_POLICY.strict_d1:
                fallback = PRODUCT_FALLBACK_SEO.get(slug) if locale == "es" else None
                if fallback:
                    product = fallback
                else:
                    for item in CATALOG.get("categories", []):
                        if not isinstance(item, dict) or str(item.get("slug") or "").strip().lower() != slug:
                            continue
                        title = str(item.get("title") or "").strip()
                        description = str(item.get("description") or "").strip()
                        if title and description:
                            product = {"seoTitle": title, "metaDescription": description}
                        break
            elif not product:
                raise RuntimeError("Strict D1 product SEO missing for " + slug + ":" + locale)
        if product:
            value.update(product)
    # The two aggregate catalogues previously inherited the short launch
    # labels ("Products | LEYA MOULD") from the first D1 seed.  Keep D1 as the
    # source of truth, but enforce the reviewed search-intent vocabulary when
    # a stored row is still that generic.  This is a normalization guard, not
    # a business-content fallback: an owner-authored, specific title or
    # description is left untouched.
    if route == "/" and locale == "en":
        # Keep the homepage aligned with the reviewed English search-intent
        # vocabulary. D1 remains authoritative; this only normalizes a legacy
        # row that lacks the three agreed buyer terms.
        current_title = str(value.get("seoTitle") or "").strip()
        current_description = str(value.get("metaDescription") or "").strip()
        title_lower = current_title.lower()
        description_lower = current_description.lower()
        if not all(term in title_lower for term in ("mold maker", "mold")):
            value["seoTitle"] = "Plastic Cap Mould Manufacturer & Mold Maker in China | LEYA MOULD"
        if not all(term in description_lower for term in ("mold maker", "plastic mold", "injection mold")):
            value["metaDescription"] = (
                "LEYA MOULD is a China plastic cap mould manufacturer and plastic mold maker "
                "for injection mold projects, supporting packaging from design through trial and handover."
            )
    if route in {"/products/", "/Plastic-cap-mold.html"}:
        current_title = str(value.get("seoTitle") or "").strip()
        current_description = str(value.get("metaDescription") or "").strip()
        title_lower = current_title.lower()
        description_lower = current_description.lower()
        if locale == "es":
            if not any(term in title_lower for term in ("molde", "moldes", "fabricante")):
                value["seoTitle"] = "Familias de moldes | Fabricante de moldes de plástico | LEYA MOULD"
            if not all(term in description_lower for term in ("molde", "plástico", "inyección")):
                value["metaDescription"] = (
                    "Explore familias de moldes de plástico e inyección para envases de tapas; "
                    "compare aplicaciones, cavidades y datos para cotizar con LEYA MOULD."
                )
        else:
            if not any(term in title_lower for term in ("mold", "mould", "manufacturer", "maker")):
                value["seoTitle"] = "Mould Product Families | Plastic Mold Manufacturer | LEYA MOULD"
            if not all(term in description_lower for term in ("plastic mold", "injection mold")):
                value["metaDescription"] = (
                    "Explore plastic mold and injection mold families for bottle-cap packaging projects; "
                    "compare applications, cavity plans and quotation inputs with LEYA MOULD."
                )
    return value

def effective_robots(route: str) -> str:
    """Apply the launch gate while preventing stale pre-launch D1 defaults.

    Before launch, every public route is blocked. Once indexing is approved,
    the public canonical catalogue is indexable even if an older D1 page row
    still carries the pre-launch ``noindex,nofollow`` default. Compatibility
    aliases and the 404 document remain out of the index.
    """
    if not INDEXING_APPROVED:
        return "noindex,nofollow"
    if route in CANONICAL_ALIASES or route == "/404.html":
        return "noindex,follow"
    value = str(PAGE_OVERRIDES.get(route, {}).get("robots") or "index,follow")
    if value == "noindex,nofollow":
        return "index,follow"
    return value if value in {"index,follow", "noindex,follow", "noindex,nofollow"} else "index,follow"

def sitemap_enabled(route: str) -> bool:
    """Include every public canonical route once indexing is approved.

    The D1 page registry was seeded while the site was pre-launch and many
    rows still carry ``sitemap_enabled=0`` from that safety state. The launch
    flag is the explicit owner decision to expose the full reviewed catalogue;
    legacy aliases and the 404 document remain excluded.
    """
    if not INDEXING_APPROVED:
        return False
    if route in CANONICAL_ALIASES or route == "/404.html":
        return False
    return True

def canonical_route_from_localized(route: str) -> str:
    """Strip a configured locale prefix from a generated public URL."""
    value = str(route or "")
    for lang in LOCALES:
        prefix = str(lang.get("pathPrefix") or "").strip("/")
        if prefix and value.startswith("/" + prefix + "/"):
            return value[len(prefix) + 1 :]
    return value

def effective_banners(locale: str) -> list[dict]:
    slides = BANNER_CONFIG.get("slides", []) if isinstance(BANNER_CONFIG, dict) else []
    if not isinstance(slides, list) or len(slides) != 3:
        return []
    result = []
    for slide in slides:
        if not isinstance(slide, dict):
            return []
        value = dict(slide)
        translated = slide.get("translations", {}).get(locale, {}) if isinstance(slide.get("translations"), dict) else {}
        if isinstance(translated, dict):
            value.update({key: translated[key] for key in ("title", "highlight", "description", "alt", "cta") if isinstance(translated.get(key), str) and translated[key].strip()})
        if locale == "es":
            # Keep the D1 banner row authoritative while cleaning legacy
            # English shells when an older row has no reviewed Spanish branch.
            for key in ("title", "highlight", "description", "alt", "cta"):
                if isinstance(value.get(key), str):
                    value[key] = spanish_ui_text(value[key])
        elif locale == "en" and isinstance(value.get("title"), str) and "China" not in value["title"]:
            # Keep the home H1 specific to the actual operating base without
            # changing owner-authored banner wording more broadly.
            value["title"] = value["title"].replace("Your Trusted", "Your Trusted China", 1)
        if not all(isinstance(value.get(key), str) and value[key].strip() for key in ("img", "link", "title", "highlight", "description", "alt", "cta")):
            return []
        result.append({key: value[key] for key in ("img", "link", "title", "highlight", "description", "alt", "cta")})
    return result

def esc(value: object) -> str:
    return html.escape(str(value or ""), quote=True)

def text(locale: str, key: str) -> str:
    localized = COMMON_COPY.get(locale) if isinstance(COMMON_COPY.get(locale), dict) else {}
    source = COMMON_COPY.get("en") if isinstance(COMMON_COPY.get("en"), dict) else {}
    value = localized.get(key) if key in localized else None
    if isinstance(value, str) and value.strip():
        if locale == "en" and key == "hero_title" and "China" not in value and "Your Trusted" in value:
            value = value.replace("Your Trusted", "Your Trusted China", 1)
        return spanish_ui_text(value) if locale == "es" else value
    if locale != "en" and CONTENT_POLICY.strict_d1:
        raise RuntimeError("Strict D1 common copy missing for " + locale + ":" + key)
    if locale != "en":
        fallback_value = TEXT.get(locale, {}).get(key)
        if isinstance(fallback_value, str) and fallback_value.strip():
            return fallback_value
    value = source.get(key)
    if isinstance(value, str) and value.strip():
        if locale == "en" and key == "hero_title" and "China" not in value and "Your Trusted" in value:
            value = value.replace("Your Trusted", "Your Trusted China", 1)
        return value
    if CONTENT_POLICY.strict_d1:
        raise RuntimeError("Strict D1 common copy missing for " + locale + ":" + key)
    return str(TEXT.get(locale, TEXT["en"]).get(key, TEXT["en"].get(key, key)))

def data(locale: str, key: str):
    return TEXT.get(locale, TEXT["en"]).get(key, TEXT["en"].get(key, []))

def route_for(locale: str, route: str) -> str:
    prefix = next((row["pathPrefix"] for row in LOCALES if row["code"] == locale), "")
    return route if not prefix else "/" + prefix + route

def local_link(locale: str, route: str) -> str:
    return route_for(locale, route)

def localized_href(locale: str, route: str) -> str:
    return local_link(locale, route)

def catalog_text(locale: str, item: dict, key: str) -> str:
    """Return the reviewed Spanish catalogue field when one exists."""
    if locale == "es":
        translated = item.get(key + "Es")
        if isinstance(translated, str) and translated.strip():
            return spanish_ui_text(translated.strip())
    value = str(item.get(key) or "")
    return spanish_ui_text(value) if locale == "es" else value

def image(path: str, alt: str, loading: str = "lazy") -> str:
    return '<img src="' + esc(path) + '" alt="' + esc(alt) + '" loading="' + loading + '" decoding="async">'


def set_context(context) -> None:
    global BANNER_CONFIG, CANONICAL_ALIASES, CAP_MOULD_SERIES, CATALOG, COMMON_COPY
    global CONTENT_POLICY, ES_SEO, INDEXING_APPROVED, LOCALES, NAVIGATION
    global PAGE_OVERRIDES, PRODUCT_FALLBACK_SEO, PRODUCT_SEO_OVERRIDES
    global PRODUCT_SLUG_BY_ROUTE, STATE, TEXT, TRANSLATION_OVERRIDES, spanish_ui_text
    bindings = bind_context(context)
    BANNER_CONFIG = bindings.BANNER_CONFIG
    CANONICAL_ALIASES = bindings.CANONICAL_ALIASES
    CAP_MOULD_SERIES = bindings.CAP_MOULD_SERIES
    CATALOG = bindings.CATALOG
    COMMON_COPY = bindings.COMMON_COPY
    CONTENT_POLICY = bindings.CONTENT_POLICY
    ES_SEO = bindings.ES_SEO
    INDEXING_APPROVED = bindings.INDEXING_APPROVED
    LOCALES = bindings.LOCALES
    NAVIGATION = bindings.NAVIGATION
    PAGE_OVERRIDES = bindings.PAGE_OVERRIDES
    PRODUCT_FALLBACK_SEO = bindings.PRODUCT_FALLBACK_SEO
    PRODUCT_SEO_OVERRIDES = bindings.PRODUCT_SEO_OVERRIDES
    PRODUCT_SLUG_BY_ROUTE = bindings.PRODUCT_SLUG_BY_ROUTE
    STATE = bindings.STATE
    TEXT = bindings.TEXT
    TRANSLATION_OVERRIDES = bindings.TRANSLATION_OVERRIDES
    spanish_ui_text = bindings.spanish_ui_text



