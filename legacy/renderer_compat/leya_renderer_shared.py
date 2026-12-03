"""LEYA renderer shared domain.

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


def seo_page_title(value: str) -> str:
    """Return one clean brand-suffixed title for every canonical page.

    Older D1 SEO rows may already contain the shared brand suffix.  Removing
    only repeated trailing suffixes keeps the editor's actual title intact
    while preventing ``LEYA MOULD | LEYA MOULD`` from reaching SERPs and
    structured data.
    """
    title = str(value or "").strip()
    suffix = re.escape(BRAND_DISPLAY)
    title = re.sub(r"(?:\s*\|\s*" + suffix + r")+\s*$", "", title, flags=re.I)
    return (title + " | " + BRAND_DISPLAY).strip(" |")


def render_template(name: str, **values: str) -> str:
    content = (ROOT / "templates/site" / (name + ".html")).read_text(encoding="utf-8").rstrip("\n")
    for key, value in values.items():
        content = content.replace("{{" + key + "}}", str(value))
    if "{{" in content:
        raise ValueError("Unfilled mould template placeholder: " + name)
    return content


def spanish_sample_items() -> list[dict]:
    rows = []
    for item in SAMPLE_ITEMS:
        row = dict(item)
        translated = SAMPLE_ITEMS_ES.get(str(item.get("image") or ""))
        if translated:
            row.update(translated)
        rows.append(row)
    return rows


def editorial_news_items(category: str) -> list[dict]:
    """Flatten the reviewed bilingual registry for the existing card component."""
    result = []
    for row in EDITORIAL_DATA.get("items", []):
        if not isinstance(row, dict) or row.get("category") != category:
            continue
        title = row.get("title") if isinstance(row.get("title"), dict) else {}
        description = row.get("description") if isinstance(row.get("description"), dict) else {}
        alt = row.get("alt") if isinstance(row.get("alt"), dict) else {}
        result.append({
            "slug": str(row.get("slug")), "title": str(title.get("en") or ""), "titleEs": str(title.get("es") or ""),
            "date": str(row.get("date") or "").replace("-", "/"), "image": str(row.get("cover") or "/assets/mould-news-placeholder.svg"),
            "summary": str(description.get("en") or ""), "summaryEs": str(description.get("es") or ""),
            "alt": str(alt.get("en") or title.get("en") or "LEYA MOULD technical reference"),
            "altEs": str(alt.get("es") or title.get("es") or "Referencia técnica de LEYA MOULD"),
            "editorial": row,
        })
    return result


def header(locale: str, route: str) -> str:
    # Keep the desktop navigation aligned with the reference: the Cap Mould
    # label opens the aggregate page, while the caret exposes every item in
    # the canonical 13-family catalogue (the same source used by the footer
    # and the product grid).
    product_items = product_navigation_items()
    product_links = ''.join('<a href="' + localized_href(locale, item["route"]) + '">' + esc(navigation_label(item["route"], catalog_text(locale, item, "navTitle") or catalog_text(locale, item, "title"), locale)) + '</a>' for item in product_items)
    nav = ['<a class="nav__link" href="' + local_link(locale, "/") + '">' + esc(text(locale, "home")) + '</a>']
    about_menu = '<div class="nav__drop"><button class="nav__toggle" data-mega-toggle type="button" aria-controls="menu-about" aria-expanded="false">' + esc(text(locale, "about")) + '<svg class="chevron" viewBox="0 0 24 24" aria-hidden="true"><path d="m5 9 7 7 7-7"/></svg></button><div class="mini-menu" id="menu-about"><a href="' + localized_href(locale, "/about/") + '">' + esc(navigation_label("/about/", text(locale, "about"), locale)) + '</a><a href="' + localized_href(locale, "/faq/") + '">' + esc(navigation_label("/faq/", text(locale, "faq_title"), locale)) + '</a></div></div>'
    cap_nav_label = "Cap mold" if locale == "en" else text(locale, "cap_mould")
    cap_menu_aria = "Abrir menú de moldes de tapas" if locale == "es" else "Open Cap Mould menu"
    news_menu_aria = "Abrir menú de noticias" if locale == "es" else "Open News menu"
    product_menu = '<div class="nav__drop nav__drop--products"><a class="nav__link nav__link--direct" href="' + localized_href(locale, "/Plastic-cap-mold.html") + '">' + esc(cap_nav_label) + '</a><button class="nav__toggle nav__toggle--caret" data-mega-toggle type="button" aria-label="' + esc(cap_menu_aria) + '" aria-controls="menu-products" aria-expanded="false"><svg class="chevron" viewBox="0 0 24 24" aria-hidden="true"><path d="m5 9 7 7 7-7"/></svg></button><div class="mini-menu" id="menu-products">' + product_links + '</div></div>'
    nav.append(about_menu)
    nav.append(product_menu)
    nav.append('<a class="nav__link" href="' + localized_href(locale, "/capabilities/") + '">' + esc(navigation_label("/capabilities/", text(locale, "machine"), locale)) + '</a>')
    sample_label = navigation_label("/samples/", "Sample" if locale == "en" else text(locale, "samples"), locale)
    nav.append('<a class="nav__link" href="' + localized_href(locale, "/samples/") + '">' + esc(sample_label) + '</a>')
    resources_menu = '<div class="nav__drop nav__drop--resources"><a class="nav__link nav__link--direct" href="' + localized_href(locale, "/news/") + '">' + esc(navigation_label("/news/", text(locale, "news"), locale)) + '</a><button class="nav__toggle nav__toggle--caret" data-mega-toggle type="button" aria-label="' + esc(news_menu_aria) + '" aria-controls="menu-resources" aria-expanded="false"><svg class="chevron" viewBox="0 0 24 24" aria-hidden="true"><path d="m5 9 7 7 7-7"/></svg></button><div class="mini-menu" id="menu-resources"><a href="' + localized_href(locale, "/news/Bottle-cap-molds.html") + '">' + esc(navigation_label("/news/Bottle-cap-molds.html", "Bottle cap molds", locale)) + '</a><a href="' + localized_href(locale, "/Bottle-Cap-Machine/Bottle-Cap-Machine.html") + '">' + esc(navigation_label("/Bottle-Cap-Machine/Bottle-Cap-Machine.html", "Bottle Cap Machine", locale)) + '</a></div></div>'
    nav.append(resources_menu)
    nav.append('<a class="nav__link" href="' + localized_href(locale, "/video/") + '">' + esc(text(locale, "video")) + '</a>')
    nav.append('<a class="nav__link" href="' + localized_href(locale, "/contact/") + '">' + esc(text(locale, "contact_us")) + '</a>')
    mobile = '<a href="' + local_link(locale, "/") + '">' + esc(text(locale, "home")) + '</a><a href="' + localized_href(locale, "/about/") + '">' + esc(text(locale, "about")) + '</a><a href="' + localized_href(locale, "/capabilities/") + '">' + esc(text(locale, "machine")) + '</a><a href="' + localized_href(locale, "/samples/") + '">' + esc(sample_label) + '</a><a href="' + localized_href(locale, "/video/") + '">' + esc(text(locale, "video")) + '</a><a href="' + localized_href(locale, "/contact/") + '">' + esc(text(locale, "contact_us")) + '</a>'
    news_category_label = "categorías de noticias" if locale == "es" else "categories"
    bottle_news_label = "Noticias sobre moldes de tapas" if locale == "es" else "Bottle cap molds"
    bottle_machine_label = "Máquinas para tapas de botella" if locale == "es" else "Bottle Cap Machine"
    mobile += '<details><summary>' + esc(text(locale, "cap_mould")) + '</summary>' + product_links + '</details><a href="' + localized_href(locale, "/news/") + '">' + esc(text(locale, "news")) + '</a><details><summary>' + esc(text(locale, "news")) + ' ' + news_category_label + '</summary><a href="' + localized_href(locale, "/news/Bottle-cap-molds.html") + '">' + bottle_news_label + '</a><a href="' + localized_href(locale, "/Bottle-Cap-Machine/Bottle-Cap-Machine.html") + '">' + bottle_machine_label + '</a></details>'
    options = ''.join('<option value="' + esc(route_for(lang["code"], route)) + '"' + (' selected' if lang["code"] == locale else '') + '>' + esc(lang["nativeName"]) + '</option>' for lang in LOCALES)
    phone_digits = re.sub(r"[^0-9+]", "", WHATSAPP)
    logo = '<a href="' + local_link(locale, "/") + '" class="logo" aria-label="' + esc(BRAND_DISPLAY) + ' home"><img class="logo__image" src="' + esc(LOGO_SRC) + '" alt="' + esc(LOGO_ALT) + '" width="260" height="51" decoding="async"></a>'
    choose_language = "Elegir idioma" if locale == "es" else "Choose language"
    search_label = "Buscar productos" if locale == "es" else "Search products"
    open_menu = "Abrir menú" if locale == "es" else "Open menu"
    menu_label = "Menú" if locale == "es" else "Menu"
    search_placeholder = "Buscar categoría de molde o aplicación…" if locale == "es" else "Search mould category or application…"
    search_submit = "Buscar →" if locale == "es" else "Search →"
    actions = '<div class="header__actions"><a class="nav-phone-desktop" href="tel:' + esc(phone_digits) + '"><span class="phone-text">' + esc(WHATSAPP) + '</span><span class="phone-icon-wrap"><svg class="phone-icon-svg" viewBox="0 0 24 24" aria-hidden="true"><path d="M6.62 10.79a15.05 15.05 0 006.59 6.59l2.2-2.2a1 1 0 011.01-.24 11.36 11.36 0 003.58.57 1 1 0 011 1V20a1 1 0 01-1 1A17 17 0 013 4a1 1 0 011-1h3.5a1 1 0 011 1 11.36 11.36 0 00.57 3.58 1 1 0 01-.25 1.01l-2.2-2.2z" fill="currentColor"></path></svg></span></a><select class="language-switch" data-language-switch aria-label="' + esc(choose_language) + '">' + options + '</select><button class="icon-button" id="search-toggle" aria-label="' + esc(search_label) + '" aria-expanded="false" type="button"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m16 16 5 5"/></svg></button><a class="button header__quote" href="' + localized_href(locale, "/contact/#inquiry") + '">' + esc(text(locale, "quote")) + '</a><button class="icon-button menu-button" id="mobile-menu" aria-label="' + esc(open_menu) + '" aria-expanded="false" aria-controls="mobile-navigation"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6h18M3 12h18M3 18h18"/></svg><span class="menu-label">' + esc(menu_label) + '</span></button></div>'
    search = '<div id="search-panel" class="search-panel"><form class="shell search-panel__form" action="' + localized_href(locale, "/products/") + '" method="get"><input type="search" name="q" placeholder="' + esc(search_placeholder) + '" aria-label="' + esc(search_placeholder.rstrip("…")) + '"><button class="button" type="submit">' + esc(search_submit) + '</button></form></div>'
    top_left = '<div class="top-bar-left"><a href="mailto:' + esc(EMAIL) + '" class="info-item" title="Email us"><span class="info-icon">' + topbar_icon("email") + '</span><span>' + esc(EMAIL) + '</span></a><span class="info-separator"></span><a href="tel:' + esc(phone_digits) + '" class="info-item" title="Call us"><span class="info-icon">' + topbar_icon("phone") + '</span><span>' + esc(WHATSAPP) + '</span></a><span class="info-separator"></span><span class="info-item" title="Our address"><span class="info-icon">' + topbar_icon("pin") + '</span><span>' + esc(ADDRESS) + '</span></span></div>'
    # Social profiles are not verified site properties; keep only first-party
    # contact details in the public top bar.
    top = '<div class="topbar top-bar" id="topBar"><div class="shell topbar__inner top-bar-inner">' + top_left + '</div></div>'
    return render_template("header", TOPBAR=top, LOGO=logo, NAV_DESKTOP=''.join(nav), ACTIONS=actions, SEARCH=search, NAV_MOBILE=mobile)


def footer(locale: str) -> str:
    links = ''.join('<p><a href="' + localized_href(locale, item["route"]) + '">' + esc(navigation_label(item["route"], catalog_text(locale, item, "title"), locale)) + '</a></p>' for item in product_navigation_items())
    quick = ''.join('<p><a href="' + localized_href(locale, route) + '">' + esc(label) + '</a></p>' for label, route in ((text(locale, "about"), "/about/"), (text(locale, "samples"), "/samples/"), (text(locale, "video"), "/video/"), (text(locale, "news"), "/news/"), (text(locale, "faq_title"), "/faq/"), (text(locale, "contact_us"), "/contact/")))
    footer_config = BRAND_CONFIG.get("footer", {}) if isinstance(BRAND_CONFIG, dict) else {}
    footer_logo = (BRAND_CONFIG.get("logos", {}).get("footer", {}) if isinstance(BRAND_CONFIG, dict) else {})
    footer_logo_src = str(footer_logo.get("src") or LOGO_SRC)
    footer_logo_alt = str(footer_logo.get("alt") or LOGO_ALT)
    footer_logo = '<a class="footer__logo" href="' + esc(localized_href(locale, "/")) + '" aria-label="' + esc(BRAND_DISPLAY + " home") + '"><img class="footer__logo-image" src="' + esc(footer_logo_src) + '" alt="' + esc(footer_logo_alt) + '" width="260" height="51" loading="lazy" decoding="async"></a>'
    footer_email = str(_brand_contact.get("email") or EMAIL)
    footer_wa_url = WA_URL
    footer_copy = str(footer_config.get("copyright") or ("© 2026 " + BRAND_DISPLAY))
    footer_about = str(footer_config.get("about") or text(locale, "footer_tagline"))
    footer_contact_heading = str(footer_config.get("contactHeading") or text(locale, "footer_contact"))
    if locale == "es":
        footer_about = spanish_ui_text(footer_about)
        footer_contact_heading = spanish_ui_text(footer_contact_heading)
    vals = {"PRODUCT_LINKS": links, "QUICK_LINKS": quick, "WHATSAPP_NUMBER": esc(WHATSAPP), "FOOTER_EYEBROW": esc(text(locale, "footer_eyebrow")), "FOOTER_CTA_TITLE": esc(text(locale, "footer_cta_title")), "FOOTER_CTA_TEXT": esc(text(locale, "footer_cta_text")), "FOOTER_CTA_BUTTON": esc(text(locale, "quote")), "FOOTER_TAGLINE": esc(footer_about), "FOOTER_ADDRESS": esc(ADDRESS), "FOOTER_PRODUCTS_TITLE": esc(text(locale, "footer_products")), "FOOTER_CONTACT_TITLE": esc(footer_contact_heading), "FOOTER_QUOTE": esc(text(locale, "footer_quote")), "FOOTER_PRIVACY": esc(text(locale, "footer_privacy")), "FOOTER_STICKY": esc(text(locale, "footer_sticky")), "FOOTER_EMAIL_LABEL": esc("CORREO" if locale == "es" else "EMAIL"), "FOOTER_WHATSAPP_LABEL": esc("WHATSAPP"), "FOOTER_INQUIRY_LABEL": esc("CONSULTA" if locale == "es" else "INQUIRY")}
    vals.update({"FOOTER_LOGO": footer_logo, "FOOTER_EMAIL": esc(footer_email), "FOOTER_WA_URL": esc(footer_wa_url), "FOOTER_CONTACT_HREF": esc(localized_href(locale, "/contact/#inquiry")), "FOOTER_HOME_HREF": esc(localized_href(locale, "/")), "FOOTER_PRIVACY_HREF": esc(localized_href(locale, "/privacy-policy/")), "FOOTER_SITE_URL": esc(ORIGIN + localized_href(locale, "/")), "FOOTER_COPYRIGHT": esc(footer_copy), "FOOTER_QUICK_LINKS": esc(text(locale, "footer_quick_links")), "FOOTER_SITEMAP": esc(text(locale, "footer_sitemap"))})
    return render_template("footer", **vals)


def _product_item_for_route(route: str) -> dict | None:
    """Return the D1-backed product-family row for a canonical route.

    Product-family pages are not SKU detail pages.  The row is still the
    authoritative source for the family slug and approved hero image, so the
    structured data must not fall back to the generic About image.
    """
    slug = product_slug_for_route(str(route or ""))
    if not slug:
        return None
    return next((item for item in CATALOG.get("categories", [])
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
        return path if path.startswith(ORIGIN + "/") else ""
    if path.startswith(("/media/", "/assets/")):
        return ORIGIN + path
    # Legacy reference paths are resolved only through the reviewed media map;
    # an unmapped path is deliberately rejected so Product schema never labels
    # a source-site image as a LEYA-owned upload.
    # The checked-in media manifest is keyed by the reference origin, not the
    # LEYA public origin.  Resolve that reviewed source path before allowing
    # it into Product/OG schema; never fall back to the generic About image.
    mapped = LEGACY_MEDIA_MAP.get(path) or LEGACY_MEDIA_MAP.get("https://www.cap-molds.com" + (path if path.startswith("/") else "/" + path))
    if mapped and str(mapped).startswith(("/media/", "/assets/")):
        return ORIGIN + str(mapped)
    return ""


def _absolute_social_image(route: str) -> str:
    product_item = _product_item_for_route(route)
    product_image = _product_image_url(product_item)
    if product_image:
        return product_image
    detail = re.fullmatch(r"/(?:news|Bottle-Cap-Machine)/([a-z0-9-]+)\.html", str(route or ""))
    editorial = published_editorial_for_slug(detail.group(1)) if detail else {}
    if detail and editorial:
        cover = str(editorial.get("cover") or editorial.get("image") or "")
        if cover.startswith("/"):
            return ORIGIN + cover
    row = page_override_for("en", route)
    candidate = str(row.get("ogImage") or row.get("og_image") or "").strip()
    if candidate.startswith("https://"):
        return candidate
    if candidate.startswith("/"):
        return ORIGIN + candidate
    # A stable, compressed LEYA-specific image is preferable to a remote
    # reference-site asset and is available on every generated locale route.
    return ORIGIN + "/assets/about/about-hero-generated.webp"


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
            question, answer = spanish_ui_text(question), spanish_ui_text(answer)
        if len(question) >= 8 and len(answer) >= 15:
            result.append((question, answer))
    return result[:8]


def _json_ld(locale: str, title: str, description: str, route: str, canonical: str, image_url: str) -> str:
    return build_json_ld({
        "locale": locale, "title": title, "description": description, "route": route,
        "canonical": canonical, "image_url": image_url, "origin": ORIGIN,
        "brand_legal": BRAND_LEGAL, "brand_display": BRAND_DISPLAY, "email": EMAIL,
        "whatsapp": WHATSAPP, "address": ADDRESS, "logo_src": LOGO_SRC,
        # Strict builds derive article identity from the same published D1
        # projection used by the listing/detail renderer; the checked-in
        # editorial registry is only a local preview source.
        "editorial_by_slug": {str(item.get("slug")): item for category in ("news", "machine") for item in effective_news_items(category) if item.get("slug")},
        "product_item_for_route": _product_item_for_route,
        "product_image_url": _product_image_url,
        "product_faq_pairs": _product_faq_pairs,
        "cap_mould_series": CAP_MOULD_SERIES,
        "catalog_text": catalog_text, "localized_href": localized_href,
        "text": text, "route_for": route_for,
    })
    # The former inline graph is retained below only as a migration reference;
    # all production calls return the typed graph above.
    organization_id = ORIGIN + "/#organization"
    graph = [
        {
            "@type": "Organization",
            "@id": organization_id,
            "name": BRAND_LEGAL,
            "alternateName": BRAND_DISPLAY,
            "url": ORIGIN + "/",
            "email": EMAIL,
            "telephone": WHATSAPP,
            "logo": {"@type": "ImageObject", "url": ORIGIN + LOGO_SRC.split("?", 1)[0]},
            "address": {
                "@type": "PostalAddress",
                "streetAddress": ADDRESS,
                "addressLocality": "Taizhou",
                "addressRegion": "Zhejiang",
                "addressCountry": "CN",
            },
        },
        {
            "@type": "WebSite",
            "@id": ORIGIN + "/#website",
            "url": ORIGIN + "/",
            "name": BRAND_DISPLAY,
            "publisher": {"@id": organization_id},
            "inLanguage": locale,
        },
    ]
    detail = re.fullmatch(r"/(?:news|Bottle-Cap-Machine)/([a-z0-9-]+)\.html", str(route or ""))
    page_type = "Article" if detail and detail.group(1) in EDITORIAL_BY_SLUG else ("CollectionPage" if route in {"/products/", "/Plastic-cap-mold.html", "/news/", "/video/"} else "WebPage")
    page = {
        "@type": page_type,
        "@id": canonical + "#webpage",
        "url": canonical,
        "name": title,
        "description": description,
        "inLanguage": locale,
        "isPartOf": {"@id": ORIGIN + "/#website"},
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
            "brand": {"@type": "Brand", "name": BRAND_DISPLAY},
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
        for position, item in enumerate(CAP_MOULD_SERIES, 1):
            family_title = catalog_text(locale, item, "title")
            family_description = catalog_text(locale, item, "description")
            family_url = ORIGIN + localized_href(locale, str(item.get("route") or "/products/"))
            product_id = family_url + "#product"
            entity = {
                "@type": "Product",
                "@id": product_id,
                "name": family_title,
                "description": family_description,
                "url": family_url,
                "inLanguage": locale,
                "brand": {"@type": "Brand", "name": BRAND_DISPLAY},
                "manufacturer": {"@id": organization_id},
            }
            family_image = _product_image_url(item)
            if family_image:
                entity["image"] = [family_image]
            product_entities.append(entity)
            item_list.append({"@type": "ListItem", "position": position, "url": family_url, "item": {"@id": product_id}})
        graph.extend(product_entities)
        graph.append({"@type": "ItemList", "@id": canonical + "#product-list", "itemListElement": item_list})
    elif detail and detail.group(1) in EDITORIAL_BY_SLUG:
        editorial = EDITORIAL_BY_SLUG[detail.group(1)]
        page["author"] = {
            "@type": "Person",
            "name": "Amy Hu",
            "worksFor": {
                "@type": "Organization",
                "name": BRAND_LEGAL,
                "url": ORIGIN + "/about/",
            },
        }
        page["datePublished"] = str(editorial.get("date") or "").replace("/", "-")
        page["dateModified"] = editorial.get("lastReviewed")
        page["headline"] = title
        if image_url:
            page["image"] = [image_url]
    graph.append(page)
    crumbs = [{"@type": "ListItem", "position": 1, "name": text(locale, "home"), "item": ORIGIN + route_for(locale, "/")}]
    if route != "/":
        if route.startswith("/product/"):
            crumbs.append({"@type": "ListItem", "position": 2, "name": text(locale, "products"), "item": ORIGIN + route_for(locale, "/products/")})
            crumbs.append({"@type": "ListItem", "position": 3, "name": title, "item": canonical})
        else:
            crumbs.append({"@type": "ListItem", "position": 2, "name": title, "item": canonical})
        graph.append({"@type": "BreadcrumbList", "@id": canonical + "#breadcrumb", "itemListElement": crumbs})
    payload = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, separators=(",", ":"))
    return payload.replace("</", "<\\/")


def head(locale: str, title: str, description: str, route: str) -> str:
    robots = effective_robots(route)
    canonical = ORIGIN + route_for(locale, route)
    alternates = ''.join('<link rel="alternate" hreflang="' + esc(lang["code"]) + '" href="' + esc(ORIGIN + route_for(lang["code"], route)) + '">' for lang in LOCALES)
    default_locale = next((lang for lang in LOCALES if lang["code"] == CONFIG["site"].get("defaultLocale", "en")), LOCALES[0])
    alternates += '<link rel="alternate" hreflang="x-default" href="' + esc(ORIGIN + route_for(default_locale["code"], route)) + '">'
    image_url = _absolute_social_image(route)
    detail = re.fullmatch(r"/(?:news|Bottle-Cap-Machine)/([a-z0-9-]+)\.html", str(route or ""))
    if detail and published_editorial_for_slug(detail.group(1)) and not article_visual_status({"slug": detail.group(1)})["approved"]:
        # Do not expose a graphic/illustration as a social preview while a
        # verified natural project photograph is still pending.
        image_url = ""
    structured_data = _json_ld(locale, title, description, route, canonical, image_url)
    # Bump the asset version whenever shared header/topbar CSS changes so live
    # browsers do not keep an older cached stylesheet during visual acceptance.
    base = render_template("head", TITLE=esc(title), DESCRIPTION=esc(description)[:240], ASSET_VERSION="mould-v57")
    if route.startswith("/product/"):
        base = base.replace('</head>', '<link rel="stylesheet" href="/assets/mould-category.css?v=mould-detail-8"></head>', 1)
    social_image = ('<meta property="og:image" content="' + esc(image_url) + '"><meta property="og:image:alt" content="' + esc(BRAND_DISPLAY) + '">' +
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


def rail(locale: str) -> str:
    phone_digits = re.sub(r"[^0-9+]", "", WHATSAPP)
    # Match cap-molds' filled Font Awesome silhouettes and order: WhatsApp,
    # WeChat, then the orange phone action. Inline SVG keeps this independent
    # from a CDN while preserving the same icon geometry.
    phone = '<a href="tel:' + esc(phone_digits) + '" class="rail-float rail-float--phone" title="Call us" aria-label="Call us"><svg viewBox="0 0 512 512" aria-hidden="true"><path d="M164.9 24.6c-7.7-18.6-28-28.5-47.4-23.2l-88 24C12.1 30 0 46 0 64 0 311.4 200.6 512 448 512c18 0 33.8-12.1 38.6-29.5l24-88c5.3-19.4-4.6-39.7-23.2-47.4l-96-40c-16.3-6.8-35.2-2.1-46.3 11.6L304.7 368C234.3 334.7 177.3 277.7 144 207.3L193.3 167c13.7-11.2 18.4-30 11.6-46.3l-40-96z"/></svg><span class="floating-tooltip">Call</span></a>'
    whatsapp = '<a href="' + WA_URL + '" target="_blank" rel="noopener noreferrer" class="rail-float rail-float--whatsapp" title="Chat on WhatsApp" aria-label="Chat on WhatsApp"><svg viewBox="0 0 448 512" aria-hidden="true"><path d="M380.9 97.1C339 55.1 283.2 32 223.9 32c-122.4 0-222 99.6-222 222 0 39.1 10.2 77.3 29.6 111L0 480l117.7-30.9c32.4 17.7 68.9 27 106.1 27h.1c122.3 0 224.1-99.6 224.1-222 0-59.3-25.2-115-67.1-157zm-157 341.6c-33.2 0-65.7-8.9-94-25.7l-6.7-4-69.8 18.3L72 359.2l-4.4-7c-18.5-29.4-28.2-63.3-28.2-98.2 0-101.7 82.8-184.5 184.6-184.5 49.3 0 95.6 19.2 130.4 54.1 34.8 34.9 56.2 81.2 56.1 130.5 0 101.8-84.9 184.6-186.6 184.6zm101.2-138.2c-5.5-2.8-32.8-16.2-37.9-18-5.1-1.9-8.8-2.8-12.5 2.8-3.7 5.6-14.3 18-17.6 21.8-3.2 3.7-6.5 4.2-12 1.4-32.6-16.3-54-29.1-75.5-66-5.7-9.8 5.7-9.1 16.3-30.3 1.8-3.7.9-6.9-.5-9.7-1.4-2.8-12.5-30.1-17.1-41.2-4.5-10.8-9.1-9.3-12.5-9.5-3.2-.2-6.9-.2-10.6-.2-3.7 0-9.7 1.4-14.8 6.9-5.1 5.6-19.4 19-19.4 46.3 0 27.3 19.9 53.7 22.6 57.4 2.8 3.7 39.1 59.7 94.8 83.8 35.2 15.2 49 16.5 66.6 13.9 10.7-1.6 32.8-13.4 37.4-26.4 4.6-13 4.6-24.1 3.2-26.4-1.3-2.5-5-3.9-10.5-6.6z"/></svg><span class="floating-tooltip">WhatsApp</span></a>'
    wechat = '<a href="' + localized_href(locale, "/contact/") + '" class="rail-float rail-float--wechat" title="WeChat contact" aria-label="WeChat contact"><svg viewBox="0 0 576 512" aria-hidden="true"><path d="M385.2 167.6c6.4 0 12.6.3 18.8 1.1C387.4 90.3 303.3 32 207.7 32 100.5 32 13 104.8 13 197.4c0 53.4 29.3 97.5 77.9 131.6l-19.3 58.6 68-34.1c24.4 4.8 43.8 9.7 68.2 9.7 6.2 0 12.1-.3 18.3-.8-4-12.9-6.2-26.6-6.2-40.8-.1-84.9 72.9-154 165.3-154zm-104.5-52.9c14.5 0 24.2 9.7 24.2 24.4 0 14.5-9.7 24.2-24.2 24.2-14.8 0-29.3-9.7-29.3-24.2.1-14.7 14.6-24.4 29.3-24.4zm-136.4 48.6c-14.5 0-29.3-9.7-29.3-24.2 0-14.8 14.8-24.4 29.3-24.4 14.8 0 24.4 9.7 24.4 24.4 0 14.6-9.6 24.2-24.4 24.2zM563 319.4c0-77.9-77.9-141.3-165.4-141.3-92.7 0-165.4 63.4-165.4 141.3S305 460.7 397.6 460.7c19.3 0 38.9-5.1 58.6-9.9l53.4 29.3-14.8-48.6C534 402.1 563 363.2 563 319.4zm-219.1-24.5c-9.7 0-19.3-9.7-19.3-19.6 0-9.7 9.7-19.3 19.3-19.3 14.8 0 24.4 9.7 24.4 19.3 0 10-9.7 19.6-24.4 19.6zm107.1 0c-9.7 0-19.3-9.7-19.3-19.6 0-9.7 9.7-19.3 19.3-19.3 14.5 0 24.4 9.7 24.4 19.3.1 10-9.9 19.6-24.4 19.6z"/></svg><span class="floating-tooltip">WeChat</span></a>'
    if locale == "es":
        phone = phone.replace('title="Call us"', 'title="Llamar"').replace('aria-label="Call us"', 'aria-label="Llamar"').replace('>Call</span>', '>Llamar</span>')
        whatsapp = whatsapp.replace('title="Chat on WhatsApp"', 'title="Chat por WhatsApp"').replace('aria-label="Chat on WhatsApp"', 'aria-label="Chat por WhatsApp"')
        wechat = wechat.replace('title="WeChat contact"', 'title="Contacto por WeChat"').replace('aria-label="WeChat contact"', 'aria-label="Contacto por WeChat"')
    rail_label = "Contacto rápido" if locale == "es" else "Quick contact"
    return '<aside class="rail" role="complementary" aria-label="' + esc(rail_label) + '">' + whatsapp + wechat + phone + '</aside>'


def shell(locale: str, title: str, description: str, route: str, body: str) -> str:
    return render_template("shell", HEAD=head(locale, title, description, route), HEADER=header(locale, route), SIDEBAR=rail(locale), BODY=body, FOOTER=footer(locale))


def intro(locale: str, title: str, subtitle: str, route: str, include_heading: bool = True) -> str:
    banner_map = {
        "/about/": "/upload/Banner/pheader-About.jpg",
        "/products/": "/upload/Banner/Plastic-flip-top-mold.jpg",
        "/capabilities/": "/upload/Banner/machine.jpg",
        "/samples/": "/upload/Banner/Cap-Samples.jpg",
        "/news/": "/upload/Banner/pheader-news.jpg",
        "/video/": "/upload/Banner/pheader-news.jpg",
        "/contact/": "/upload/Banner/pheader-contact.jpg",
        "/faq/": "/upload/Banner/pheader-faq.jpg",
    }
    banner = banner_map.get(route, "/upload/Banner/Plastic-flip-top-mold.jpg")
    if route.startswith("/news/") or route.startswith("/Bottle-Cap-Machine/"):
        banner = "/upload/Banner/pheader-news.jpg"
    banner_mod = " reference-banner--contact" if route == "/contact/" else (" reference-banner--compact" if route in {"/capabilities/", "/news/", "/video/", "/faq/"} or route.startswith("/news/") or route.startswith("/Bottle-Cap-Machine/") else "")
    banner_src = banner if banner.startswith("/assets/") else legacy_media_url(banner)
    page_header_mod = " reference-page-header--samples" if route == "/samples/" else ""
    structured_eyebrow = structured_page_value(locale, route, "eyebrow", "")
    structured_title = structured_page_value(locale, route, "title", "")
    structured_subtitle = structured_page_value(locale, route, "subtitle", "")
    if route == "/capabilities/":
        page_eyebrow = "EQUIPOS AUXILIARES" if locale == "es" else "AUXILIARY EQUIPMENT"
        page_title = ("Máquinas auxiliares para <span class=\"reference-title-accent\">tapas</span>" if locale == "es" else "Cap <span class=\"reference-title-accent\">Auxiliary Machines</span>")
    elif route == "/video/":
        page_eyebrow = "EXPLORE NUESTRO TRABAJO" if locale == "es" else "EXPLORE OUR WORK"
        page_title = "Video <span class=\"reference-title-accent\">Gallery</span>" if locale == "en" else "Galería de <span class=\"reference-title-accent\">vídeos</span>"
    elif route == "/about/":
        page_eyebrow = "OUR STORY" if locale == "en" else "NUESTRA HISTORIA"
        page_title = ("About <span class=\"reference-title-accent\">LEYA MOULD</span>" if locale == "en" else "Sobre <span class=\"reference-title-accent\">LEYA MOULD</span>")
    else:
        page_eyebrow = "LEYA MOULD · UTILLAJE DE PRECISIÓN" if locale == "es" else "LEYA MOULD · PRECISION TOOLING"
        page_title = esc(title)
    if structured_eyebrow:
        page_eyebrow = structured_eyebrow
    if structured_title:
        page_title = esc(structured_title)
    if structured_subtitle:
        subtitle = structured_subtitle
    if route == "/contact/":
        crumb = '<nav class="reference-breadcrumb reference-breadcrumb--overlay" aria-label="Breadcrumb"><div class="shell"><a href="' + local_link(locale, "/") + '">' + esc(text(locale, "home")) + '</a><span>›</span><span>' + esc(title) + '</span></div></nav>'
        if not include_heading:
            return '<section class="reference-banner' + banner_mod + '"><img src="' + esc(banner_src) + '" alt="LEYA MOULD reference banner" loading="eager" decoding="async">' + crumb + '</section>'
        return '<section class="reference-banner' + banner_mod + '"><img src="' + esc(banner_src) + '" alt="LEYA MOULD reference banner" loading="eager" decoding="async">' + crumb + '</section><header class="reference-page-header"><span class="eyebrow">' + page_eyebrow + '</span><h1>' + page_title + '</h1><p>' + esc(subtitle) + '</p></header>'
    if not include_heading:
        return '<section class="reference-banner' + banner_mod + '"><img src="' + esc(banner_src) + '" alt="LEYA MOULD reference banner" loading="eager" decoding="async"></section><nav class="reference-breadcrumb" aria-label="Breadcrumb"><div class="shell"><a href="' + local_link(locale, "/") + '">' + esc(text(locale, "home")) + '</a><span>›</span><span>' + esc(title) + '</span></div></nav>'
    return '<section class="reference-banner' + banner_mod + '"><img src="' + esc(banner_src) + '" alt="LEYA MOULD reference banner" loading="eager" decoding="async"></section><nav class="reference-breadcrumb" aria-label="Breadcrumb"><div class="shell"><a href="' + local_link(locale, "/") + '">' + esc(text(locale, "home")) + '</a><span>›</span><span>' + esc(title) + '</span></div></nav><header class="reference-page-header' + page_header_mod + '"><span class="eyebrow">' + page_eyebrow + '</span><h1>' + page_title + '</h1><p>' + esc(subtitle) + '</p></header>'


def section_heading(locale: str, eyebrow: str, title: str, description: str = "") -> str:
    return '<div class="section__head"><div><span class="eyebrow">' + esc(eyebrow) + '</span><h2 class="section__title">' + esc(title) + '</h2>' + (('<p class="copy-muted">' + esc(description) + '</p>') if description else '') + '</div></div>'


def cap_series_card(locale: str, item: dict) -> str:
    href = localized_href(locale, item["route"])
    title = catalog_text(locale, item, "title")
    description = catalog_text(locale, item, "description")
    meta = catalog_text(locale, item, "meta")
    return '<a class="cap-series-card" href="' + href + '"><div class="cap-series-card__image">' + image(item["image"], title + " reference image") + '</div><div class="cap-series-card__body"><h3>' + esc(title) + '</h3><p>' + esc(description) + '</p><div class="cap-series-card__meta"><span>' + esc(meta) + '</span><strong>' + esc(text(locale, "view")) + '</strong></div></div></a>'


def shared_cta(locale: str, variant: str = "catalog", element_id: str = "", title_override: str = "", text_override: str = "") -> str:
    """Render the canonical contact CTA used at the bottom of public pages."""
    lang = "es" if locale == "es" else "en"
    fallback = SHARED_CTA_COPY.get(variant, SHARED_CTA_COPY["catalog"]).get(lang, SHARED_CTA_COPY["catalog"][lang])
    d1_locale = COMMON_COPY.get(lang, {}) if isinstance(COMMON_COPY.get(lang, {}), dict) else {}
    d1_ctas = d1_locale.get("shared_cta", {}) if isinstance(d1_locale.get("shared_cta", {}), dict) else {}
    d1_copy = d1_ctas.get(variant) if isinstance(d1_ctas.get(variant), dict) else {}
    if CONTENT_POLICY.strict_d1 and any(not str(d1_copy.get(key) or "").strip() for key in ("title", "description", "note")):
        raise RuntimeError("Strict D1 shared CTA missing for " + lang + ":" + variant)
    copy = (
        str(d1_copy.get("title") or fallback[0]),
        str(d1_copy.get("description") or fallback[1]),
        str(d1_copy.get("note") or fallback[2]),
    )
    if lang == "es":
        copy = tuple(spanish_ui_text(value) for value in copy)
    title = title_override or copy[0]
    description = text_override or copy[1]
    id_attr = ' id="' + esc(element_id) + '"' if element_id else ""
    quote_label = str(d1_copy.get("quoteLabel") or ("Solicitar cotización" if lang == "es" else "Request a Quote"))
    phone_label = str(d1_copy.get("phoneLabel") or ("Teléfono / WhatsApp" if lang == "es" else "Phone / WhatsApp"))
    email_label = str(d1_copy.get("emailLabel") or ("Correo electrónico" if lang == "es" else "Email"))
    whatsapp_label = str(d1_copy.get("whatsappLabel") or "WhatsApp")
    eyebrow = str(d1_copy.get("eyebrow") or ("LEYA MOULD · INGENIERÍA · SOPORTE" if lang == "es" else "LEYA MOULD · ENGINEERING · SUPPORT"))
    if lang == "es":
        quote_label, phone_label, email_label, whatsapp_label, eyebrow = tuple(spanish_ui_text(value) for value in (quote_label, phone_label, email_label, whatsapp_label, eyebrow))
    return (
        '<section' + id_attr + ' class="mould-shared-cta mould-shared-cta--' + esc(variant) + '">'
        '<div class="mould-shared-cta__inner">'
        '<div class="mould-shared-cta__copy"><span class="mould-shared-cta__eyebrow">' + esc(eyebrow) + '</span>'
        '<h2><span aria-hidden="true">✦</span> ' + esc(title) + '</h2><p>' + esc(description) + '</p></div>'
        '<div class="mould-shared-cta__actions">'
        '<a class="mould-shared-cta__item mould-shared-cta__item--phone" href="tel:+8613606727715"><span class="mould-shared-cta__icon" aria-hidden="true">☎</span><span><strong>' + phone_label + '</strong><small>+86 136 0672 7715</small></span></a>'
        '<a class="mould-shared-cta__item" href="mailto:' + esc(EMAIL) + '"><span class="mould-shared-cta__icon" aria-hidden="true">✉</span><span><strong>' + email_label + '</strong><small>' + esc(EMAIL) + '</small></span></a>'
        '<a class="mould-shared-cta__item mould-shared-cta__item--whatsapp" href="' + esc(WA_URL) + '" target="_blank" rel="noopener"><span class="mould-shared-cta__icon" aria-hidden="true">↗</span><span><strong>' + whatsapp_label + '</strong><small>' + esc(copy[2]) + '</small></span></a>'
        '<a class="mould-shared-cta__button" href="' + localized_href(locale, "/contact/#inquiry") + '">' + esc(quote_label) + ' <span aria-hidden="true">→</span></a>'
        '</div></div></section>'
    )


def _review_rows(locale: str, model: str | None = None) -> list[dict]:
    """Return only explicitly published D1 reviews with real text."""
    rows = []
    for raw in STATE.get("productReviews", []):
        if not isinstance(raw, dict) or str(raw.get("status") or "").lower() != "published":
            continue
        # A published flag alone is not evidence that a testimonial is real.
        # Keep the module hidden until the D1 row carries a first-party,
        # HTTPS-verifiable source URL; this prevents seeded placeholder copy
        # from appearing in homepage or product-page trust sections.
        if not str(raw.get("sourceUrl") or "").strip().lower().startswith("https://"):
            continue
        if model and str(raw.get("model") or "").strip().lower() != str(model).strip().lower():
            continue
        content = raw.get("content") if isinstance(raw.get("content"), dict) else raw
        quote = str(content.get("quote") or content.get("content") or "").strip()
        author = str(content.get("author") or "").strip()
        if not quote or not author:
            continue
        if locale == "es":
            # Never present an English review as a completed Spanish
            # translation.  Only the explicitly reviewed Spanish fields are
            # eligible for the Spanish page; otherwise the review stays out of
            # the public locale until its translation is approved.
            quote = str(content.get("quoteEs") or content.get("contentEs") or "").strip()
            author = str(content.get("authorEs") or "").strip()
            if not quote or not author:
                continue
            quote, author = spanish_ui_text(quote), spanish_ui_text(author)
        rows.append({"quote": quote, "author": author, "company": str(content.get("company") or "").strip()})
    return rows[:12]



def set_context(context) -> None:
    """Bind explicit dependencies for this archived compatibility module."""
    global ADDRESS, BANNER_CONFIG, BRAND_CONFIG, BRAND_DISPLAY, BRAND_LEGAL, CANONICAL_ALIASES, CAP_MOULD_SERIES, CATALOG, COMMON_COPY, CONFIG, CONTENT_POLICY, EDITORIAL_BY_SLUG, EDITORIAL_DATA, EMAIL, ES_SEO, INDEXING_APPROVED, LEGACY_MEDIA_MAP, LOCALES, LOGO_ALT, LOGO_SRC, NAVIGATION, ORIGIN, PAGE_OVERRIDES, PRODUCT_FALLBACK_SEO, PRODUCT_SEO_OVERRIDES, PRODUCT_SLUG_BY_ROUTE, ROOT, SAMPLE_ITEMS, SAMPLE_ITEMS_ES, SHARED_CTA_COPY, STATE, TEXT, TRANSLATION_OVERRIDES, WA_URL, WHATSAPP, _brand_contact, article_visual_status, build_json_ld, effective_news_items, legacy_media_url, published_editorial_for_slug, spanish_ui_text, structured_page_value, topbar_icon
    values = getattr(context, "namespace", context)
    ADDRESS = values.get("ADDRESS")
    BANNER_CONFIG = values.get("BANNER_CONFIG")
    BRAND_CONFIG = values.get("BRAND_CONFIG")
    BRAND_DISPLAY = values.get("BRAND_DISPLAY")
    BRAND_LEGAL = values.get("BRAND_LEGAL")
    CANONICAL_ALIASES = values.get("CANONICAL_ALIASES")
    CAP_MOULD_SERIES = values.get("CAP_MOULD_SERIES")
    CATALOG = values.get("CATALOG")
    COMMON_COPY = values.get("COMMON_COPY")
    CONFIG = values.get("CONFIG")
    CONTENT_POLICY = values.get("CONTENT_POLICY")
    EDITORIAL_BY_SLUG = values.get("EDITORIAL_BY_SLUG")
    EDITORIAL_DATA = values.get("EDITORIAL_DATA")
    EMAIL = values.get("EMAIL")
    ES_SEO = values.get("ES_SEO")
    INDEXING_APPROVED = values.get("INDEXING_APPROVED")
    LEGACY_MEDIA_MAP = values.get("LEGACY_MEDIA_MAP")
    LOCALES = values.get("LOCALES")
    LOGO_ALT = values.get("LOGO_ALT")
    LOGO_SRC = values.get("LOGO_SRC")
    NAVIGATION = values.get("NAVIGATION")
    ORIGIN = values.get("ORIGIN")
    PAGE_OVERRIDES = values.get("PAGE_OVERRIDES")
    PRODUCT_FALLBACK_SEO = values.get("PRODUCT_FALLBACK_SEO")
    PRODUCT_SEO_OVERRIDES = values.get("PRODUCT_SEO_OVERRIDES")
    PRODUCT_SLUG_BY_ROUTE = values.get("PRODUCT_SLUG_BY_ROUTE")
    ROOT = values.get("ROOT")
    SAMPLE_ITEMS = values.get("SAMPLE_ITEMS")
    SAMPLE_ITEMS_ES = values.get("SAMPLE_ITEMS_ES")
    SHARED_CTA_COPY = values.get("SHARED_CTA_COPY")
    STATE = values.get("STATE")
    TEXT = values.get("TEXT")
    TRANSLATION_OVERRIDES = values.get("TRANSLATION_OVERRIDES")
    WA_URL = values.get("WA_URL")
    WHATSAPP = values.get("WHATSAPP")
    _brand_contact = values.get("_brand_contact")
    article_visual_status = values.get("article_visual_status")
    build_json_ld = values.get("build_json_ld")
    effective_news_items = values.get("effective_news_items")
    legacy_media_url = values.get("legacy_media_url")
    published_editorial_for_slug = values.get("published_editorial_for_slug")
    spanish_ui_text = values.get("spanish_ui_text")
    structured_page_value = values.get("structured_page_value")
    topbar_icon = values.get("topbar_icon")
