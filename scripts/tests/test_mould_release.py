#!/usr/bin/env python3
"""Release gate for the new LEYA MOULD public source build."""
from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / "dist"
ORIGIN = "https://leyamould.com"
CONFIG = json.loads((ROOT / "deployment/site.config.json").read_text(encoding="utf-8"))
VISUAL_GATE = json.loads((ROOT / "data" / "mould-news-visual-gate.json").read_text(encoding="utf-8"))
INDEXABLE = CONFIG["site"].get("indexingApproved") is True
CANONICAL_ALIASES = {
    "/about/about_us.html", "/about/ABOUT_US.html", "/machine/Cap-Auxiliary-Machines.html",
    "/contact/contact_us.html", "/cap-samples/Sample.html", "/news/news.html",
    "/videolist/Cap-Mold-Video.html", "/about/FAQs.html",
}


class Refs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.images = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a" and attrs.get("href"):
            self.links.append(attrs["href"])
        if tag in {"img", "script", "link"}:
            value = attrs.get("src") or attrs.get("href")
            if value and value.startswith("/"):
                self.images.append(value)


def head_value(document: str, pattern: str) -> str:
    match = re.search(pattern, document, re.I)
    assert match, pattern
    return match.group(1)


manifest = json.loads((DIST / "locale-manifest.json").read_text(encoding="utf-8"))
locale_rows = [row for row in manifest.get("locales", []) if row.get("enabled") and row.get("publishReady")]
assert locale_rows, "No publish-ready locale in manifest"
LOCALES = [str(row["code"]).lower() for row in locale_rows]
SOURCE_LOCALE = next((str(row["code"]).lower() for row in locale_rows if row.get("sortOrder") == 10), LOCALES[0])
assert SOURCE_LOCALE in LOCALES
assert len(LOCALES) == len(set(LOCALES)), LOCALES


def locale_prefix(locale: str) -> str:
    row = next(item for item in locale_rows if str(item["code"]).lower() == locale)
    return str(row.get("pathPrefix") or ("" if locale == SOURCE_LOCALE else row.get("code"))).strip("/")


def static_route_path(root: Path, route: str) -> Path:
    value = "/" + str(route or "").lstrip("/")
    if value == "/":
        return root / "index.html"
    direct = root / value.strip("/")
    if direct.is_file():
        return direct
    if direct.is_dir() and (direct / "index.html").is_file():
        return direct / "index.html"
    if not value.endswith(".html"):
        return root / (value.strip("/") + ".html")
    return direct
assert (DIST / "build-meta.json").is_file()
meta = json.loads((DIST / "build-meta.json").read_text(encoding="utf-8"))
assert meta["siteOrigin"] == ORIGIN
assert meta["noindex"] is (not INDEXABLE)
assert meta["templateSet"] == "templates/site"

all_manifest_routes = [str(route) for route in manifest.get("routes", []) if isinstance(route, str)]
assert all_manifest_routes, "Empty route manifest"
locale_prefixes = {str(row.get("pathPrefix") or row.get("code") or "").strip("/") for row in locale_rows}
locale_prefixes.discard("")
routes = []
for route in all_manifest_routes:
    clean = "/" + route.lstrip("/")
    if any(clean == "/" + prefix or clean.startswith("/" + prefix + "/") for prefix in locale_prefixes):
        continue
    if clean not in routes:
        routes.append(clean)
assert "/" in routes and "/product/" not in routes, routes
product_routes = sorted({route for route in routes if route.startswith("/product/")})
assert product_routes, "No product routes in locale manifest"
for locale in LOCALES:
    prefix = locale_prefix(locale)
    for route in routes:
        path = static_route_path(DIST / prefix if prefix else DIST, route)
        assert path.is_file(), (locale, route, path)
        html = path.read_text(encoding="utf-8")
        assert "<main id=\"main-content\">" in html and "</html>" in html
        assert "LEYA MOULD" in html and "amyhu@leyamould.com" in html and "8613606727715" in html
        assert "XUYI" not in html and "drinkware" not in html.lower()
        expected_robots = (
            "noindex,follow" if route in CANONICAL_ALIASES and INDEXABLE
            else "index,follow" if INDEXABLE
            else "noindex,nofollow"
        )
        assert '<meta name="robots" content="' + expected_robots + '">' in html
        assert '<link rel="canonical" href="' in html
        for lang in LOCALES:
            assert f'hreflang="{lang}"' in html
        assert 'hreflang="x-default"' in html
        assert '<meta property="og:type" content="website">' in html
        assert '<meta property="og:url" content="' in html
        article_match = re.fullmatch(r"/(?:news|Bottle-Cap-Machine)/([a-z0-9-]+)(?:\.html)?", route)
        blocked_visual = bool(article_match and article_match.group(1) in (VISUAL_GATE.get("blocked") or {}))
        if blocked_visual:
            assert '<meta property="og:image"' not in html
            assert '<meta name="twitter:image"' not in html
        else:
            assert '<meta property="og:image" content="https://leyamould.com/' in html
        assert '<meta name="twitter:card" content="summary_large_image">' in html
        assert '<script type="application/ld+json">' in html
        assert head_value(html, r'<title>([^<]+)</title>').strip()
        assert head_value(html, r'<meta name="description" content="([^"]*)"').strip()
        parser = Refs()
        parser.feed(html)
        for ref in parser.links + parser.images:
            if ref.startswith(("/api/", "/media/", "mailto:", "https://", "tel:")):
                continue
            target = urlsplit(ref).path.lstrip("/")
            localized = target
            if prefix and localized.startswith(prefix + "/"):
                localized = localized[len(prefix) + 1 :]
            if not target or target.startswith("#"):
                continue
            if not (DIST / target).is_file() and not (DIST / target / "index.html").is_file():
                if not target.endswith(".html") and (DIST / (target + ".html")).is_file():
                    continue
                # The static site references only generated local routes/assets.
                raise AssertionError((locale, route, "broken local ref", ref))

home = (DIST / "index.html").read_text(encoding="utf-8")
assert home.count("/product/") >= len(product_routes)
assert home.count('class="cap-series-card"') == min(12, len(product_routes))
assert home.count('class="process-step"') == 5
# Aggregate catalogue metadata must preserve reviewed Spanish accents.
es_products = (DIST / "es" / "products" / "index.html").read_text(encoding="utf-8")
assert '<title>Categor\u00edas de moldes de pl\u00e1stico | LEYA MOULD</title>' in es_products
home_title = head_value(home, r"<title>([^<]+)</title>").lower()
home_description = head_value(home, r'<meta name="description" content="([^"]*)"').lower()
assert "mold maker" in home_title and "mold" in home_title
assert all(term in home_description for term in ("mold maker", "plastic mold", "injection mold"))
for route in product_routes:
    assert route in home
assert "/collections/" not in home
# Navigation labels are D1-owned and may be edited in the admin.  The release
# gate therefore verifies the canonical route order rather than freezing copy
# into the build test.
ordered_nav_routes = sorted(product_routes, key=lambda route: home.index('href="' + route + '"'))
assert len(ordered_nav_routes) == len(product_routes)
positions = [home.index('href="' + route + '"') for route in ordered_nav_routes]
assert positions == sorted(positions)
assert ">Cap Mould Series</a>" not in home
assert "4-55,Xicheng New Village,Huangyan Taizhou,Zhejiang Province, China" in home
assert 'class="info-item"' in home
assert 'class="social-link tiktok"' not in home
assert 'class="social-link youtube"' not in home
assert 'class="social-link facebook"' not in home
assert 'sameAs' not in home
assert 'testimonial-section--empty' not in home
sitemap_root = ET.parse(DIST / "sitemap.xml").getroot()
sitemap_ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
sitemap_urls = {node.text for node in sitemap_root.findall(sitemap_ns + "url/" + sitemap_ns + "loc")}
for node in sitemap_root.findall(sitemap_ns + "url"):
    lastmod = node.find(sitemap_ns + "lastmod")
    assert lastmod is not None and re.fullmatch(r"20\d{2}-\d{2}-\d{2}", lastmod.text or "")
expected_sitemap = set()
if INDEXABLE:
    for locale in LOCALES:
        prefix = locale_prefix(locale)
        for route in routes:
            if route in CANONICAL_ALIASES:
                continue
            localized = route if not prefix else "/" + prefix + route
            expected_sitemap.add(ORIGIN + localized)
assert sitemap_urls == expected_sitemap, (len(sitemap_urls), len(expected_sitemap), sorted(expected_sitemap - sitemap_urls)[:5])
for route in product_routes:
    path = static_route_path(DIST, route)
    html = path.read_text(encoding="utf-8")
    assert "mould-detail-page" in html
    assert html.count("mould-product-card") >= 3
    # Advantages are structured D1 content and may grow or shrink per family.
    # Verify that the module is rendered without freezing a historical card
    # count in the release gate.
    assert html.count("mould-advantage-card") >= 1
    assert "mould-samples-grid" in html and "mould-quality-list" in html
    assert "HIGH-RESOLUTION IMAGES / PDF" not in html
    assert html.count('class="mould-shared-cta mould-shared-cta--category"') == 1
    assert "Start Your Cap Mould Project" in html

for locale in LOCALES:
    prefix = locale_prefix(locale)
    path = DIST / prefix / "capabilities" / "index.html" if prefix else DIST / "capabilities" / "index.html"
    assert path.read_text(encoding="utf-8").count("<h1") == 1

# FAQ answers are native HTML and the route publishes FAQPage JSON-LD.
faq_html = (DIST / "faq" / "index.html").read_text(encoding="utf-8")
# D1-owned FAQ markup may use a different class name while retaining native
# disclosure semantics.  Gate the semantic element and the published schema,
# not one historical CSS class.
assert "<details" in faq_html
assert '"@type": "FAQPage"' in faq_html or '"@type":"FAQPage"' in faq_html

# Editorial details contain one semantic H1: the shared visual banner does not
# emit a second heading on article pages.
article_path = next((DIST / "news").glob("*.html"))
article_html = article_path.read_text(encoding="utf-8")
assert article_html.count("<h1") == 1

# Every page-level contact panel is rendered through the same shared CTA
# module.  Only the localized copy/variant changes by route.
shared_cta_routes = {
    "/products/": "catalog",
    "/about/": "about",
    "/capabilities/": "auxiliary",
    "/faq/": "faq",
    "/samples/": "samples",
}
for locale in LOCALES:
    prefix = locale_prefix(locale)
    for route, variant in shared_cta_routes.items():
        path = DIST / prefix / (Path(route.strip("/")) / "index.html" if route.endswith("/") else Path(route.strip("/")))
        html = path.read_text(encoding="utf-8")
        assert html.count('class="mould-shared-cta mould-shared-cta--' + variant + '"') == 1, (locale, route, variant)
        assert 'class="mould-shared-cta__actions"' in html
        assert 'href="mailto:amyhu@leyamould.com"' in html
        assert 'href="https://wa.me/8613606727715"' in html

# The CAP MOULD menu is generated from the same D1/manifest product set as the
# aggregate/product pages, in every publish-ready locale.
for locale in LOCALES:
    prefix = locale_prefix(locale)
    path = DIST / prefix / "index.html"
    html = path.read_text(encoding="utf-8")
    assert html.count('id="menu-products"') == 1
    assert html.count('class="nav__drop nav__drop--products"') == 1
    assert html.count('class="mini-menu"') >= 3
    for route in product_routes:
        assert html.count(route) >= 2, (locale, route)
catalog_page = static_route_path(DIST, "/products/").read_text(encoding="utf-8")
catalog_pages = [(SOURCE_LOCALE, catalog_page)]
for locale in LOCALES:
    if locale == SOURCE_LOCALE:
        continue
    catalog_pages.append((locale, static_route_path(DIST / locale_prefix(locale), "/products/").read_text(encoding="utf-8")))
for locale, page in catalog_pages:
    assert 'data-catalog-videos' in page
    assert 'Cap Mould Trial Videos' in page or 'Vídeos de pruebas de moldes' in page
    assert '/api/youtube-videos' in page
    assert page.count('class="video-card"') >= 5
    assert 'catalogVideoModal' in page and 'catalogVideoIframe' in page
    # Aggregate catalogue parity: the reference page continues well beyond
    # products and trials. Keep every major module present and in order so a
    # future template change cannot silently truncate the page again.
    required_sections = [
        'catalog-advantages', 'catalog-samples', 'catalog-video-section',
        'catalog-technology', 'catalog-quality', 'catalog-workflow',
        'catalog-faq', 'catalog-contact',
    ]
    offsets = [page.index(section) for section in required_sections]
    assert offsets == sorted(offsets), offsets
    if locale == SOURCE_LOCALE:
        labels = ('Core Advantages of LEYA MOULD', 'Bottle Cap Sample Gallery', 'Technical Strength &amp; Process', 'Quality Control &amp; Inspection', 'Cooperation Process', 'Common Questions', 'Start Your Cap Mould Project')
    elif locale == "es":
        labels = ('Ventajas clave de LEYA MOULD', 'Galería de muestras de tapas', 'Fortaleza técnica y proceso', 'Control de calidad e inspección', 'Proceso de cooperación', 'Preguntas frecuentes')
    else:
        labels = ('Core Advantages', 'Bottle Cap', 'Technical', 'Quality', 'Cooperation', 'Questions', 'Client', 'Cap Mould')
    for label in labels:
        assert label in page, (locale, label)
    if locale == "es":
        assert "Inicie su proyecto de moldes" in page or "Empiece su proyecto de moldes" in page
    if locale == SOURCE_LOCALE:
        # Empty D1 review ledgers must not publish a fake/blank testimonial
        # module. The section is emitted only after a verified review exists.
        assert page.count('id="catalog-testimonials"') == 0
    else:
        assert page.count('id="catalog-testimonials"') == 0
    # Inventory sizes are D1-owned and may grow or shrink. Verify that the
    # modules are wired without freezing an historical sample/video count.
    assert 'class="catalog-sample-item"' in page
    assert 'class="video-card"' in page
if "es" in LOCALES:
    video_es = static_route_path(DIST / "es", "/video").read_text(encoding="utf-8")
    assert "LEYA MOULD video" not in video_es
    assert 'aria-label="Play video"' not in video_es
    assert "Reproducir vídeo" in video_es
    assert video_es.count('class="video-card"') >= 1
    es_prefix = next(str(row.get("pathPrefix") or "es").strip("/") for row in locale_rows if str(row["code"]).lower() == "es")
    sample_product = product_routes[0]
    es_product = static_route_path(DIST / es_prefix, sample_product).read_text(encoding="utf-8")
    en_product = static_route_path(DIST, sample_product).read_text(encoding="utf-8")
    assert head_value(es_product, r'<meta name="description" content="([^"]*)"') != head_value(en_product, r'<meta name="description" content="([^"]*)"')
    assert head_value(es_product, r"<title>([^<]+)</title>").strip()
machine_en = (DIST / "Bottle-Cap-Machine" / "Bottle-Cap-Machine.html").read_text(encoding="utf-8")
machine_es = (DIST / "es" / "Bottle-Cap-Machine" / "Bottle-Cap-Machine.html").read_text(encoding="utf-8")
assert "nopic.gif" not in machine_en and "/assets/news/cooling-water-quality-cap-mold-performance.webp" in machine_en
assert "How does cooling-water quality affect cap mould stability?" in machine_en
assert "¿Cómo afecta la calidad del agua de refrigeración" in machine_es and "How does cooling-water quality" not in machine_es
detail_es = static_route_path(DIST / "es", "/Bottle-Cap-Machine/cap-ejection-pin-placement").read_text(encoding="utf-8")
detail_en = static_route_path(DIST, "/Bottle-Cap-Machine/cap-ejection-pin-placement").read_text(encoding="utf-8")
assert "¿Dónde deben colocarse los pasadores de expulsión" in detail_es
assert detail_es.count('class="blog-section"') == 7
assert detail_es.count('class="blog-editorial__product-link"') == 3
assert "ISO 9001 calidad-management principles" not in detail_es
assert "Mack, Molding Technologies para médicos Molding" not in detail_es
assert "Verifying llenado equilibrio" not in detail_es
assert "proceso validación: General Principles y Practices" not in detail_es
assert "uso vídeo en directo" not in detail_es
assert "plástico materiales previsto a contacto Alimentario" not in detail_es
assert detail_es.count("Registre la decisión en el expediente del proyecto") <= 1
assert detail_en.count("Record the decision in the project file") <= 1
if "es" in LOCALES:
    audited_es_articles = {
        "bottle-cap-mould-cavity-balance-acceptance": (
            "Mack, Molding Technologies para médicos Molding",
            "Verifying llenado equilibrio",
        ),
        "bottle-cap-mould-remote-trial-video-evidence": (
            "proceso validación: General Principles y Practices",
            "Othala Tech, Inyección molde prueba Acceptance lista de comprobación",
            "uso vídeo en directo",
            "ISO standards catalogue — sampling y acceptance references",
        ),
        "bottle-cap-mould-resin-colour-masterbatch-rfq": (
            "plástico materiales previsto a contacto Alimentario",
            "Hyneu, plástico Color Masterbatch",
        ),
    }
    for audited_slug, banned_phrases in audited_es_articles.items():
        audited_path = static_route_path(DIST / "es", "/news/" + audited_slug)
        # The isolated PR build has no reviewed D1 snapshot and may not emit every
        # production-only article route; the D1-backed release run exercises them.
        if not audited_path.is_file():
            continue
        audited_page = audited_path.read_text(encoding="utf-8")
        assert 'class="blog-sources"' in audited_page
        for banned_phrase in banned_phrases:
            assert banned_phrase not in audited_page, (audited_slug, banned_phrase)
assert (DIST / "admin" / "index.html").is_file()
assert "LEYA MOULD" in (DIST / "admin" / "index.html").read_text(encoding="utf-8")
print("LEYA_MOULD_RELEASE_PASSED", len(routes), "routes x", len(LOCALES), "locales", "products", len(product_routes))










