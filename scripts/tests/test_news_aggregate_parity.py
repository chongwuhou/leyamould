#!/usr/bin/env python3
"""Fail the release when D1-published News rows disappear from archive pages.

The detail-page SEO gate is intentionally separate from this check.  This
contract compares the same published D1 snapshot with the generated aggregate
cards, detail files and sitemap so a stale ``xuyi_page_content`` archive body
cannot hide a newly published article.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / "dist"
SNAPSHOT = ROOT / "_local_ops" / "build-snapshot.json"
CARD_RE = re.compile(r'<article\b[^>]*class=["\'][^"\']*\bnews-card\b[^"\']*["\'][^>]*>.*?</article>', re.I | re.S)
HREF_RE = re.compile(r'href=["\']([^"\']+)["\']', re.I)
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MACHINE_CATEGORIES = {"machine", "machines", "cap-machine", "bottle-cap-machine", "capabilities"}


def _merge_row(row: dict) -> dict:
    """Accept flattened, nested-batch and raw content_json snapshot rows."""
    source = dict(row)
    for key in ("post", "content"):
        nested = row.get(key)
        if isinstance(nested, dict):
            source.update(nested)
    raw = row.get("content_json", row.get("contentJson"))
    if isinstance(raw, dict):
        nested = raw
    elif isinstance(raw, str) and raw.strip():
        try:
            nested = json.loads(raw)
        except (TypeError, ValueError):
            nested = None
    else:
        nested = None
    if isinstance(nested, dict):
        source.update(nested)
        if isinstance(nested.get("post"), dict):
            source.update(nested["post"])
    return source


def _published_rows(snapshot: dict) -> dict[str, set[str]]:
    result = {"news": set(), "machine": set()}
    rows = snapshot.get("blogPosts")
    assert isinstance(rows, list) and rows, "D1 published Blog snapshot is empty"
    for row in rows:
        if not isinstance(row, dict):
            continue
        source = _merge_row(row)
        status = str(source.get("status") or row.get("status") or "").strip().lower()
        if status != "published":
            continue
        slug = str(source.get("slug") or row.get("slug") or "").strip().lower()
        if not SLUG_RE.fullmatch(slug):
            continue
        editorial = source.get("editorial") if isinstance(source.get("editorial"), dict) else {}
        category = str(editorial.get("category") or source.get("category") or "news").strip().lower()
        result["machine" if category in MACHINE_CATEGORIES else "news"].add(slug)
    assert result["news"] or result["machine"], "D1 has no valid published article slug"
    return result


def _localized_path(prefix: str, route: str) -> Path:
    root = DIST / prefix if prefix else DIST
    if route.endswith(".html"):
        return root / route.lstrip("/")
    return root / route.strip("/") / "index.html"


def _public_route(route: str) -> str:
    value = "/" + str(route or "").lstrip("/")
    return value[:-5] if value.endswith(".html") else value


def _card_slugs(document: str, prefix: str, category: str) -> list[str]:
    route_prefix = "/" + prefix.strip("/") if prefix else ""
    section = "/news/" if category == "news" else "/Bottle-Cap-Machine/"
    expected_prefix = route_prefix + section
    values = []
    for card in CARD_RE.findall(document):
        found = []
        for href in HREF_RE.findall(card):
            href = html.unescape(href)
            if href.startswith(expected_prefix):
                suffix = href[len(expected_prefix):]
                slug = suffix[:-5] if suffix.endswith(".html") else suffix
                if SLUG_RE.fullmatch(slug):
                    found.append(slug)
        unique = sorted(set(found))
        assert len(unique) == 1, (prefix, category, "card has zero or multiple article targets", unique)
        values.append(unique[0])
    assert len(values) == len(set(values)), (prefix, category, "duplicate aggregate card", values)
    return values


def main() -> None:
    if not SNAPSHOT.is_file():
        print("LEYA_NEWS_AGGREGATE_PARITY_SKIPPED no snapshot")
        return
    snapshot = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    expected = _published_rows(snapshot)
    manifest = json.loads((DIST / "locale-manifest.json").read_text(encoding="utf-8"))
    locales = [row for row in manifest.get("locales", []) if row.get("enabled") and row.get("publishReady")]
    assert locales, "No publish-ready locale"
    for locale in locales:
        code = str(locale.get("code") or "").strip().lower()
        prefix = str(locale.get("pathPrefix") or ("" if code == "en" else code)).strip("/")
        for category, slugs in expected.items():
            if category == "news":
                aggregate = "/news/"
                detail_base = "/news/"
            else:
                aggregate = "/Bottle-Cap-Machine/Bottle-Cap-Machine.html"
                detail_base = "/Bottle-Cap-Machine/"
            aggregate_file = _localized_path(prefix, aggregate)
            assert aggregate_file.is_file(), (code, category, "missing aggregate page", aggregate_file)
            actual = set(_card_slugs(aggregate_file.read_text(encoding="utf-8"), prefix, category))
            assert actual == slugs, (code, category, "D1/card slug mismatch", sorted(slugs - actual), sorted(actual - slugs))
            for slug in slugs:
                detail = _localized_path(prefix, detail_base + slug + ".html")
                assert detail.is_file(), (code, category, "missing detail page", detail)
                if bool(json.loads((ROOT / "deployment/site.config.json").read_text(encoding="utf-8")).get("site", {}).get("indexingApproved")):
                    sitemap = (DIST / "sitemap.xml").read_text(encoding="utf-8")
                    loc = "https://leyamould.com/" + (prefix + "/" if prefix else "") + _public_route(detail_base + slug + ".html").lstrip("/")
                    assert loc in sitemap, (code, category, "published detail missing from sitemap", loc)
    print("LEYA_NEWS_AGGREGATE_PARITY_PASSED", {key: len(value) for key, value in expected.items()}, "locales", [row.get("code") for row in locales])


if __name__ == "__main__":
    main()



