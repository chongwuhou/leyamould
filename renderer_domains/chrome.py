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

from .navigation import catalog_text, esc, image, local_link, localized_href, navigation_label, product_navigation_items, route_for, text
def render_template(name: str, **values: str) -> str:
    content = (_domain_state().ROOT / "templates/site" / (name + ".html")).read_text(encoding="utf-8").rstrip("\n")
    for key, value in values.items():
        content = content.replace("{{" + key + "}}", str(value))
    if "{{" in content:
        raise ValueError("Unfilled mould template placeholder: " + name)
    return content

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
    product_menu = '<div class="nav__drop nav__drop--products"><a class="nav__link nav__link--direct" href="' + localized_href(locale, "/products/") + '">' + esc(cap_nav_label) + '</a><button class="nav__toggle nav__toggle--caret" data-mega-toggle type="button" aria-label="' + esc(cap_menu_aria) + '" aria-controls="menu-products" aria-expanded="false"><svg class="chevron" viewBox="0 0 24 24" aria-hidden="true"><path d="m5 9 7 7 7-7"/></svg></button><div class="mini-menu" id="menu-products">' + product_links + '</div></div>'
    nav.append(about_menu)
    nav.append(product_menu)
    nav.append('<a class="nav__link" href="' + localized_href(locale, "/capabilities/") + '">' + esc(navigation_label("/capabilities/", text(locale, "machine"), locale)) + '</a>')
    sample_label = navigation_label("/samples/", "Sample" if locale == "en" else text(locale, "samples"), locale)
    nav.append('<a class="nav__link" href="' + localized_href(locale, "/samples/") + '">' + esc(sample_label) + '</a>')
    news_archive_label = "News archive" if locale == "en" else "Archivo de noticias"
    resources_menu = '<div class="nav__drop nav__drop--resources"><a class="nav__link nav__link--direct" href="' + localized_href(locale, "/news/") + '">' + esc(navigation_label("/news/", text(locale, "news"), locale)) + '</a><button class="nav__toggle nav__toggle--caret" data-mega-toggle type="button" aria-label="' + esc(news_menu_aria) + '" aria-controls="menu-resources" aria-expanded="false"><svg class="chevron" viewBox="0 0 24 24" aria-hidden="true"><path d="m5 9 7 7 7-7"/></svg></button><div class="mini-menu" id="menu-resources"><a href="' + localized_href(locale, "/news/") + '">' + esc(news_archive_label) + '</a><a href="' + localized_href(locale, "/Bottle-Cap-Machine/Bottle-Cap-Machine.html") + '">' + esc(navigation_label("/Bottle-Cap-Machine/Bottle-Cap-Machine.html", "Bottle Cap Machine", locale)) + '</a></div></div>'
    nav.append(resources_menu)
    nav.append('<a class="nav__link" href="' + localized_href(locale, "/video/") + '">' + esc(text(locale, "video")) + '</a>')
    nav.append('<a class="nav__link" href="' + localized_href(locale, "/contact/") + '">' + esc(text(locale, "contact_us")) + '</a>')
    mobile = '<a href="' + local_link(locale, "/") + '">' + esc(text(locale, "home")) + '</a><a href="' + localized_href(locale, "/about/") + '">' + esc(text(locale, "about")) + '</a><a href="' + localized_href(locale, "/capabilities/") + '">' + esc(text(locale, "machine")) + '</a><a href="' + localized_href(locale, "/samples/") + '">' + esc(sample_label) + '</a><a href="' + localized_href(locale, "/video/") + '">' + esc(text(locale, "video")) + '</a><a href="' + localized_href(locale, "/contact/") + '">' + esc(text(locale, "contact_us")) + '</a>'
    news_category_label = "categorías de noticias" if locale == "es" else "categories"
    bottle_news_label = "Noticias sobre moldes de tapas" if locale == "es" else "Bottle cap molds"
    bottle_machine_label = "Máquinas para tapas de botella" if locale == "es" else "Bottle Cap Machine"
    mobile += '<details><summary>' + esc(text(locale, "cap_mould")) + '</summary>' + product_links + '</details><a href="' + localized_href(locale, "/news/") + '">' + esc(text(locale, "news")) + '</a><details><summary>' + esc(text(locale, "news")) + ' ' + news_category_label + '</summary><a href="' + localized_href(locale, "/news/") + '">' + news_archive_label + '</a><a href="' + localized_href(locale, "/Bottle-Cap-Machine/Bottle-Cap-Machine.html") + '">' + bottle_machine_label + '</a></details>'
    options = ''.join('<option value="' + esc(route_for(lang["code"], route)) + '"' + (' selected' if lang["code"] == locale else '') + '>' + esc(lang["nativeName"]) + '</option>' for lang in _domain_state().LOCALES)
    phone_digits = re.sub(r"[^0-9+]", "", _domain_state().WHATSAPP)
    logo = '<a href="' + local_link(locale, "/") + '" class="logo" aria-label="' + esc(_domain_state().BRAND_DISPLAY) + ' home"><img class="logo__image" src="' + esc(_domain_state().LOGO_SRC) + '" alt="' + esc(_domain_state().LOGO_ALT) + '" width="260" height="51" decoding="async"></a>'
    choose_language = "Elegir idioma" if locale == "es" else "Choose language"
    search_label = "Buscar productos" if locale == "es" else "Search products"
    open_menu = "Abrir menú" if locale == "es" else "Open menu"
    menu_label = "Menú" if locale == "es" else "Menu"
    search_placeholder = "Buscar categoría de molde o aplicación…" if locale == "es" else "Search mould category or application…"
    search_submit = "Buscar →" if locale == "es" else "Search →"
    actions = '<div class="header__actions"><a class="nav-phone-desktop" href="tel:' + esc(phone_digits) + '"><span class="phone-text">' + esc(_domain_state().WHATSAPP) + '</span><span class="phone-icon-wrap"><svg class="phone-icon-svg" viewBox="0 0 24 24" aria-hidden="true"><path d="M6.62 10.79a15.05 15.05 0 006.59 6.59l2.2-2.2a1 1 0 011.01-.24 11.36 11.36 0 003.58.57 1 1 0 011 1V20a1 1 0 01-1 1A17 17 0 013 4a1 1 0 011-1h3.5a1 1 0 011 1 11.36 11.36 0 00.57 3.58 1 1 0 01-.25 1.01l-2.2-2.2z" fill="currentColor"></path></svg></span></a><select class="language-switch" data-language-switch aria-label="' + esc(choose_language) + '">' + options + '</select><button class="icon-button" id="search-toggle" aria-label="' + esc(search_label) + '" aria-expanded="false" type="button"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m16 16 5 5"/></svg></button><a class="button header__quote" href="' + localized_href(locale, "/contact/#inquiry") + '">' + esc(text(locale, "quote")) + '</a><button class="icon-button menu-button" id="mobile-menu" aria-label="' + esc(open_menu) + '" aria-expanded="false" aria-controls="mobile-navigation"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6h18M3 12h18M3 18h18"/></svg><span class="menu-label">' + esc(menu_label) + '</span></button></div>'
    search = '<div id="search-panel" class="search-panel"><form class="shell search-panel__form" action="' + localized_href(locale, "/products/") + '" method="get"><input type="search" name="q" placeholder="' + esc(search_placeholder) + '" aria-label="' + esc(search_placeholder.rstrip("…")) + '"><button class="button" type="submit">' + esc(search_submit) + '</button></form></div>'
    top_left = '<div class="top-bar-left"><a href="mailto:' + esc(_domain_state().EMAIL) + '" class="info-item" title="Email us"><span class="info-icon">' + _domain_state().topbar_icon("email") + '</span><span>' + esc(_domain_state().EMAIL) + '</span></a><span class="info-separator"></span><a href="tel:' + esc(phone_digits) + '" class="info-item" title="Call us"><span class="info-icon">' + _domain_state().topbar_icon("phone") + '</span><span>' + esc(_domain_state().WHATSAPP) + '</span></a><span class="info-separator"></span><span class="info-item" title="Our address"><span class="info-icon">' + _domain_state().topbar_icon("pin") + '</span><span>' + esc(_domain_state().ADDRESS) + '</span></span></div>'
    # Social profiles are not verified site properties; keep only first-party
    # contact details in the public top bar.
    top = '<div class="topbar top-bar" id="topBar"><div class="shell topbar__inner top-bar-inner">' + top_left + '</div></div>'
    return render_template("header", TOPBAR=top, LOGO=logo, NAV_DESKTOP=''.join(nav), ACTIONS=actions, SEARCH=search, NAV_MOBILE=mobile)

def footer(locale: str) -> str:
    links = ''.join('<p><a href="' + localized_href(locale, item["route"]) + '">' + esc(navigation_label(item["route"], catalog_text(locale, item, "title"), locale)) + '</a></p>' for item in product_navigation_items())
    quick = ''.join('<p><a href="' + localized_href(locale, route) + '">' + esc(label) + '</a></p>' for label, route in ((text(locale, "about"), "/about/"), (text(locale, "samples"), "/samples/"), (text(locale, "video"), "/video/"), (text(locale, "news"), "/news/"), (text(locale, "faq_title"), "/faq/"), (text(locale, "contact_us"), "/contact/")))
    footer_config = _domain_state().BRAND_CONFIG.get("footer", {}) if isinstance(_domain_state().BRAND_CONFIG, dict) else {}
    footer_logo = (_domain_state().BRAND_CONFIG.get("logos", {}).get("footer", {}) if isinstance(_domain_state().BRAND_CONFIG, dict) else {})
    footer_logo_src = str(footer_logo.get("src") or _domain_state().LOGO_SRC)
    footer_logo_alt = str(footer_logo.get("alt") or _domain_state().LOGO_ALT)
    footer_logo = '<a class="footer__logo" href="' + esc(localized_href(locale, "/")) + '" aria-label="' + esc(_domain_state().BRAND_DISPLAY + " home") + '"><img class="footer__logo-image" src="' + esc(footer_logo_src) + '" alt="' + esc(footer_logo_alt) + '" width="260" height="51" loading="lazy" decoding="async"></a>'
    footer_email = str(_domain_state()._brand_contact.get("email") or _domain_state().EMAIL)
    footer_wa_url = _domain_state().WA_URL
    footer_copy = str(footer_config.get("copyright") or ("© 2026 " + _domain_state().BRAND_DISPLAY))
    footer_about = str(footer_config.get("about") or text(locale, "footer_tagline"))
    footer_contact_heading = str(footer_config.get("contactHeading") or text(locale, "footer_contact"))
    if locale == "es":
        footer_about = _domain_state().spanish_ui_text(footer_about)
        footer_contact_heading = _domain_state().spanish_ui_text(footer_contact_heading)
    vals = {"PRODUCT_LINKS": links, "QUICK_LINKS": quick, "WHATSAPP_NUMBER": esc(_domain_state().WHATSAPP), "FOOTER_EYEBROW": esc(text(locale, "footer_eyebrow")), "FOOTER_CTA_TITLE": esc(text(locale, "footer_cta_title")), "FOOTER_CTA_TEXT": esc(text(locale, "footer_cta_text")), "FOOTER_CTA_BUTTON": esc(text(locale, "quote")), "FOOTER_TAGLINE": esc(footer_about), "FOOTER_ADDRESS": esc(_domain_state().ADDRESS), "FOOTER_PRODUCTS_TITLE": esc(text(locale, "footer_products")), "FOOTER_CONTACT_TITLE": esc(footer_contact_heading), "FOOTER_QUOTE": esc(text(locale, "footer_quote")), "FOOTER_PRIVACY": esc(text(locale, "footer_privacy")), "FOOTER_STICKY": esc(text(locale, "footer_sticky")), "FOOTER_EMAIL_LABEL": esc("CORREO" if locale == "es" else "EMAIL"), "FOOTER_WHATSAPP_LABEL": esc("WHATSAPP"), "FOOTER_INQUIRY_LABEL": esc("CONSULTA" if locale == "es" else "INQUIRY")}
    vals.update({"FOOTER_LOGO": footer_logo, "FOOTER_EMAIL": esc(footer_email), "FOOTER_WA_URL": esc(footer_wa_url), "FOOTER_CONTACT_HREF": esc(localized_href(locale, "/contact/#inquiry")), "FOOTER_HOME_HREF": esc(localized_href(locale, "/")), "FOOTER_PRIVACY_HREF": esc(localized_href(locale, "/privacy-policy/")), "FOOTER_SITE_URL": esc(_domain_state().ORIGIN + localized_href(locale, "/")), "FOOTER_COPYRIGHT": esc(footer_copy), "FOOTER_QUICK_LINKS": esc(text(locale, "footer_quick_links")), "FOOTER_SITEMAP": esc(text(locale, "footer_sitemap"))})
    return render_template("footer", **vals)

def rail(locale: str) -> str:
    phone_digits = re.sub(r"[^0-9+]", "", _domain_state().WHATSAPP)
    # Match cap-molds' filled Font Awesome silhouettes and order: WhatsApp,
    # WeChat, then the orange phone action. Inline SVG keeps this independent
    # from a CDN while preserving the same icon geometry.
    phone = '<a href="tel:' + esc(phone_digits) + '" class="rail-float rail-float--phone" title="Call us" aria-label="Call us"><svg viewBox="0 0 512 512" aria-hidden="true"><path d="M164.9 24.6c-7.7-18.6-28-28.5-47.4-23.2l-88 24C12.1 30 0 46 0 64 0 311.4 200.6 512 448 512c18 0 33.8-12.1 38.6-29.5l24-88c5.3-19.4-4.6-39.7-23.2-47.4l-96-40c-16.3-6.8-35.2-2.1-46.3 11.6L304.7 368C234.3 334.7 177.3 277.7 144 207.3L193.3 167c13.7-11.2 18.4-30 11.6-46.3l-40-96z"/></svg><span class="floating-tooltip">Call</span></a>'
    whatsapp = '<a href="' + _domain_state().WA_URL + '" target="_blank" rel="noopener noreferrer" class="rail-float rail-float--whatsapp" title="Chat on WhatsApp" aria-label="Chat on WhatsApp"><svg viewBox="0 0 448 512" aria-hidden="true"><path d="M380.9 97.1C339 55.1 283.2 32 223.9 32c-122.4 0-222 99.6-222 222 0 39.1 10.2 77.3 29.6 111L0 480l117.7-30.9c32.4 17.7 68.9 27 106.1 27h.1c122.3 0 224.1-99.6 224.1-222 0-59.3-25.2-115-67.1-157zm-157 341.6c-33.2 0-65.7-8.9-94-25.7l-6.7-4-69.8 18.3L72 359.2l-4.4-7c-18.5-29.4-28.2-63.3-28.2-98.2 0-101.7 82.8-184.5 184.6-184.5 49.3 0 95.6 19.2 130.4 54.1 34.8 34.9 56.2 81.2 56.1 130.5 0 101.8-84.9 184.6-186.6 184.6zm101.2-138.2c-5.5-2.8-32.8-16.2-37.9-18-5.1-1.9-8.8-2.8-12.5 2.8-3.7 5.6-14.3 18-17.6 21.8-3.2 3.7-6.5 4.2-12 1.4-32.6-16.3-54-29.1-75.5-66-5.7-9.8 5.7-9.1 16.3-30.3 1.8-3.7.9-6.9-.5-9.7-1.4-2.8-12.5-30.1-17.1-41.2-4.5-10.8-9.1-9.3-12.5-9.5-3.2-.2-6.9-.2-10.6-.2-3.7 0-9.7 1.4-14.8 6.9-5.1 5.6-19.4 19-19.4 46.3 0 27.3 19.9 53.7 22.6 57.4 2.8 3.7 39.1 59.7 94.8 83.8 35.2 15.2 49 16.5 66.6 13.9 10.7-1.6 32.8-13.4 37.4-26.4 4.6-13 4.6-24.1 3.2-26.4-1.3-2.5-5-3.9-10.5-6.6z"/></svg><span class="floating-tooltip">WhatsApp</span></a>'
    wechat = '<a href="' + localized_href(locale, "/contact/") + '" class="rail-float rail-float--wechat" title="WeChat contact" aria-label="WeChat contact"><svg viewBox="0 0 576 512" aria-hidden="true"><path d="M385.2 167.6c6.4 0 12.6.3 18.8 1.1C387.4 90.3 303.3 32 207.7 32 100.5 32 13 104.8 13 197.4c0 53.4 29.3 97.5 77.9 131.6l-19.3 58.6 68-34.1c24.4 4.8 43.8 9.7 68.2 9.7 6.2 0 12.1-.3 18.3-.8-4-12.9-6.2-26.6-6.2-40.8-.1-84.9 72.9-154 165.3-154zm-104.5-52.9c14.5 0 24.2 9.7 24.2 24.4 0 14.5-9.7 24.2-24.2 24.2-14.8 0-29.3-9.7-29.3-24.2.1-14.7 14.6-24.4 29.3-24.4zm-136.4 48.6c-14.5 0-29.3-9.7-29.3-24.2 0-14.8 14.8-24.4 29.3-24.4 14.8 0 24.4 9.7 24.4 24.4 0 14.6-9.6 24.2-24.4 24.2zM563 319.4c0-77.9-77.9-141.3-165.4-141.3-92.7 0-165.4 63.4-165.4 141.3S305 460.7 397.6 460.7c19.3 0 38.9-5.1 58.6-9.9l53.4 29.3-14.8-48.6C534 402.1 563 363.2 563 319.4zm-219.1-24.5c-9.7 0-19.3-9.7-19.3-19.6 0-9.7 9.7-19.3 19.3-19.3 14.8 0 24.4 9.7 24.4 19.3 0 10-9.7 19.6-24.4 19.6zm107.1 0c-9.7 0-19.3-9.7-19.3-19.6 0-9.7 9.7-19.3 19.3-19.3 14.5 0 24.4 9.7 24.4 19.3.1 10-9.9 19.6-24.4 19.6z"/></svg><span class="floating-tooltip">WeChat</span></a>'
    if locale == "es":
        phone = phone.replace('title="Call us"', 'title="Llamar"').replace('aria-label="Call us"', 'aria-label="Llamar"').replace('>Call</span>', '>Llamar</span>')
        whatsapp = whatsapp.replace('title="Chat on WhatsApp"', 'title="Chat por WhatsApp"').replace('aria-label="Chat on WhatsApp"', 'aria-label="Chat por WhatsApp"')
        wechat = wechat.replace('title="WeChat contact"', 'title="Contacto por WeChat"').replace('aria-label="WeChat contact"', 'aria-label="Contacto por WeChat"')
    rail_label = "Contacto rápido" if locale == "es" else "Quick contact"
    return '<aside class="rail" role="complementary" aria-label="' + esc(rail_label) + '">' + whatsapp + wechat + phone + '</aside>'

def shell(locale: str, title: str, description: str, route: str, body: str) -> str:
    # Import lazily to keep the chrome/SEO domains acyclic at module load.
    from .seo import head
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
    banner_src = banner if banner.startswith("/assets/") else _domain_state().legacy_media_url(banner)
    page_header_mod = " reference-page-header--samples" if route == "/samples/" else ""
    structured_eyebrow = _domain_state().structured_page_value(locale, route, "eyebrow", "")
    structured_title = _domain_state().structured_page_value(locale, route, "title", "")
    structured_subtitle = _domain_state().structured_page_value(locale, route, "subtitle", "")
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

def _review_rows(locale: str, model: str | None = None) -> list[dict]:
    """Return only explicitly published D1 reviews with real text."""
    rows = []
    for raw in _domain_state().STATE.get("productReviews", []):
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
            quote, author = _domain_state().spanish_ui_text(quote), _domain_state().spanish_ui_text(author)
        rows.append({"quote": quote, "author": author, "company": str(content.get("company") or "").strip()})
    return rows[:12]



_DOMAIN_STATE: ContextVar = ContextVar("renderer_domain_state")

def _domain_state():
    try:
        return _DOMAIN_STATE.get()
    except LookupError as exc:
        raise RuntimeError("renderer domain is not bound") from exc

def bind(context) -> None:
    """Bind one immutable renderer state view for this build."""
    _DOMAIN_STATE.set(bind_context(context))

