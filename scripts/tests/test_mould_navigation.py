#!/usr/bin/env python3
"""Regression gate for the shared English/Spanish mould navigation contract."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CSS = (ROOT / "assets" / "site.css").read_text(encoding="utf-8")
DIST = ROOT / "dist"

marker = "Shared mould navigation contract"
assert marker in CSS
final_css = CSS[CSS.index(marker) :]
assert "flex-wrap:nowrap!important" in final_css
assert "white-space:nowrap" in final_css
assert ".mould-site .header__actions #search-toggle" in final_css
assert ".mould-site .header__actions .header__quote" in final_css
responsive_css = CSS[CSS.rfind("/* Compact desktop header:") :]
assert ".mould-site .main-nav{height:82px" in responsive_css
assert ".mould-site .nav-phone-desktop{display:flex!important;align-items:center;width:auto" in responsive_css
assert ".mould-site .nav-phone-desktop .phone-text{display:inline!important" in responsive_css
assert "@media(min-width:1180px) and (max-width:1350px)" in responsive_css
assert "@media(min-width:1051px) and (max-width:1179px)" in responsive_css
assert ".mould-site .nav-phone-desktop .phone-icon-wrap{display:inline-flex!important" in responsive_css

# Legacy water-cup language rules must not leak into the mould header.
assert not re.search(r'html\[lang="(?:en|es|pt)"\] \.nav__(?:link|toggle)', CSS)

pages = sorted(DIST.rglob("*.html"))
assert pages, "dist is empty; run scripts/release/build_release.py first"
checked = 0
for path in pages:
    html = path.read_text(encoding="utf-8")
    if 'class="mould-site"' not in html:
        continue
    header = re.search(r'<header class="main-nav-wrapper".*?</header>', html, re.S)
    assert header, path
    nav = header.group(0)
    assert 'class="nav nav-menu-list"' in nav, path
    assert 'data-language-switch' in nav, path
    assert 'class="mobile-nav"' in nav, path
    checked += 1

assert checked, "No mould pages found in dist"
print("MOULD_NAVIGATION_PASSED", checked, "pages")



