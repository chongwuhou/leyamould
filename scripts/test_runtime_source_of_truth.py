#!/usr/bin/env python3
"""Fail the release when runtime source-of-truth rules regress.

This is intentionally a small source audit, not a blanket ban on constants.
Business labels, security limits and reviewed editorial maps may be constants;
locale registries, site origins, catalog counts and Blog ordering may not be
silently frozen in runtime code.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CHECKS = {
    "functions/_shared/publish-queue-runtime.js": [
        ("const locales=[\"es\",\"pt\",\"ru\",\"tr\"]", "scheduler locale array"),
        ("locale IN ('es','pt','ru','tr')", "scheduler locale CHECK"),
    ],
    "functions/_shared/blog-cards.js": [
        ("(?:en|es|pt|ru|tr)", "Blog card locale regex"),
    ],
    "functions/_shared/blog-page.js": [
        ("https://leyamould.com", "Blog canonical origin"),
    ],
    "functions/api/admin/page-translations.js": [
        ("[a-z]{2}", "translation route locale regex"),
        ("entry?.newProduct!==true", "legacy new-product-only translation gate"),
    ],
    "functions/_shared/translation.js": [
        ("[a-z]{2}", "translation approval locale regex"),
    ],
    "functions/_shared/product-seo.js": [
        ('new Set(["en","es","pt","ru","tr"])', "product SEO locale set"),
        ("SEO_LOCALES", "legacy product SEO locale constant"),
    ],
    "functions/_shared/blog-photo-cover-guard.js": [
        ('PHOTO_LANGS=Object.freeze(["es","pt","ru","tr"])', "photo locale constant"),
    ],
    "functions/api/admin/blog-batch.js": [
        ('const LOCALES = [', "legacy Blog batch locale array"),
        ("LOCALES.includes", "legacy Blog batch locale check"),
        ("LOCALES.length", "legacy Blog batch locale count"),
    ],
    "blog_media_source.py": [
        ("locale not in ('en','es','pt','ru','tr')", "Blog media locale tuple"),
        ("https://leyamould.com", "Blog media origin"),
    ],
    "blog_editorial_inline.py": [
        ('LANGS=("en","es","pt","ru","tr")', "Blog editorial locale tuple"),
        ('locale=="en"', "Blog editorial source locale"),
    ],
    "assets/admin-structured-content.js": [
        ('["en","es","pt","ru","tr"]', "CMS product ALT locale list"),
    ],
    "functions/api/admin/product-content.js": [
        ("locale='en'", "product SEO source locale"),
        ('locale:"en"', "product SEO source locale"),
        ("English only until each translation is reviewed", "fixed product locale copy"),
    ],
    "scripts/admin_route.py": [
        ('"es","pt","ru","tr"', "admin route locale list"),
    ],
    "scripts/render_locales.py": [
        ("BLOG_DATE_LABELS={", "Blog date labels in code"),
        ("https://leyamould.com", "renderer origin"),
        ('{"es":"Botella deportiva"', "gallery locale titles in code"),
    ],
    "site_renderer.py": [
        ("if i<76", "catalog image row cutoff"),
        ("len(SERIES)>=85", "frozen catalog count"),
        ('SITE_ORIGIN="https://leyamould.com"', "renderer origin"),
    ],
    "locale_registry.py": [
        ('baseline.get("es"', "fixed locale baseline"),
    ],
    "admin/index.html": [
        ("101 个现有产品", "fixed admin product count"),
        ("产品 SEO · 五语言 D1", "fixed admin language count"),
        ('<option value="es">', "fixed admin SEO locale option"),
    ],
    "assets/admin-product-seo.js": [
        ('models.includes("2292")', "fixed admin product default"),
    ],
    "assets/admin-structured-content.js": [
        ('bannerLocale="en"', "fixed CMS source locale"),
        ('bannerLocale==="en"', "fixed CMS source locale check"),
        ("五语", "fixed CMS language count"),
        ("四语译文", "fixed CMS language count"),
    ],
}

errors = []
for relative, patterns in CHECKS.items():
    path = ROOT / relative
    if not path.is_file():
        errors.append(f"missing audited source: {relative}")
        continue
    source = path.read_text(encoding="utf-8")
    for needle, label in patterns:
        if needle in source:
            errors.append(f"{relative}: {label} ({needle})")

if errors:
    raise SystemExit("XUYI_RUNTIME_SOURCE_OF_TRUTH_FAILED\n" + "\n".join(errors))

print("XUYI_RUNTIME_SOURCE_OF_TRUTH_PASSED", len(CHECKS), "runtime sources audited")

