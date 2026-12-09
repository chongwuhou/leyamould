#!/usr/bin/env python3
"""Verify the public origin exposes the same News sets as the D1 release.

The source-build gate checks ``dist``.  This post-deploy gate checks the
custom domain as a separate boundary so a stale Pages/custom-domain binding,
edge cache, or wrong production branch cannot be reported as a successful
publication merely because ``build-meta.json`` has the new SHA.
"""
from __future__ import annotations

import html
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SNAPSHOT = ROOT / "_local_ops" / "build-snapshot.json"
MANIFEST = ROOT / "dist" / "locale-manifest.json"
CONFIG = json.loads((ROOT / "deployment/site.config.json").read_text(encoding="utf-8"))
ORIGIN = str(CONFIG["site"]["origin"]).rstrip("/")
RELEASE_SHA = str(os.environ.get("LEYA_RELEASE_SHA") or "").strip()
CARD_RE = re.compile(r'<article\b[^>]*class=["\'][^"\']*\bnews-card\b[^"\']*["\'][^>]*>.*?</article>', re.I | re.S)
HREF_RE = re.compile(r'href=["\']([^"\']+)["\']', re.I)
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MACHINE_CATEGORIES = {"machine", "machines", "cap-machine", "bottle-cap-machine", "capabilities"}


def _merge_row(row: dict) -> dict:
    value = dict(row)
    for key in ("post", "content"):
        nested = row.get(key)
        if isinstance(nested, dict):
            value.update(nested)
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
        value.update(nested)
        if isinstance(nested.get("post"), dict):
            value.update(nested["post"])
    return value


def expected_slugs() -> dict[str, set[str]]:
    snapshot = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    result = {"news": set(), "machine": set()}
    rows = snapshot.get("blogPosts")
    assert isinstance(rows, list) and rows, "D1 published Blog snapshot is empty"
    for row in rows:
        if not isinstance(row, dict):
            continue
        source = _merge_row(row)
        if str(source.get("status") or row.get("status") or "").strip().lower() != "published":
            continue
        slug = str(source.get("slug") or row.get("slug") or "").strip().lower()
        if not SLUG_RE.fullmatch(slug):
            continue
        editorial = source.get("editorial") if isinstance(source.get("editorial"), dict) else {}
        category = str(editorial.get("category") or source.get("category") or "news").strip().lower()
        result["machine" if category in MACHINE_CATEGORIES else "news"].add(slug)
    assert result["news"] or result["machine"], "D1 has no valid published article slug"
    return result


def fetch(path: str) -> str:
    separator = "&" if "?" in path else "?"
    url = ORIGIN + path + separator + "release_check=" + (RELEASE_SHA or "local")
    request = urllib.request.Request(url, headers={"Cache-Control": "no-cache", "Pragma": "no-cache", "User-Agent": "LEYA-Production-Parity/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            assert response.status == 200, (url, response.status)
            return response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        raise AssertionError((url, error.code)) from error


def card_slugs(document: str, prefix: str, category: str) -> set[str]:
    section = "/news/" if category == "news" else "/Bottle-Cap-Machine/"
    expected_prefix = "/" + prefix.strip("/") + section if prefix else section
    values = []
    for card in CARD_RE.findall(document):
        targets = []
        for href in HREF_RE.findall(card):
            href = html.unescape(href)
            if href.startswith(expected_prefix):
                suffix = href[len(expected_prefix):]
                slug = suffix[:-5] if suffix.endswith(".html") else suffix
                if SLUG_RE.fullmatch(slug):
                    targets.append(slug)
        unique = sorted(set(targets))
        assert len(unique) == 1, (prefix, category, "card has zero or multiple article targets", unique)
        values.append(unique[0])
    assert len(values) == len(set(values)), (prefix, category, "duplicate live card", values)
    return set(values)


def main() -> None:
    if not SNAPSHOT.is_file():
        print("LEYA_NEWS_PRODUCTION_PARITY_SKIPPED no snapshot")
        return
    expected = expected_slugs()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    locales = [row for row in manifest.get("locales", []) if row.get("enabled") and row.get("publishReady")]
    assert locales, "No publish-ready locale"
    meta = json.loads(fetch("/build-meta.json"))
    if RELEASE_SHA:
        assert str(meta.get("sourceRevision") or "") == RELEASE_SHA, ("origin source revision", meta.get("sourceRevision"), RELEASE_SHA)
    for locale in locales:
        code = str(locale.get("code") or "").strip().lower()
        prefix = str(locale.get("pathPrefix") or ("" if code == "en" else code)).strip("/")
        for category, slugs in expected.items():
            aggregate = "/news/" if category == "news" else "/Bottle-Cap-Machine/Bottle-Cap-Machine"
            actual = card_slugs(fetch(("/" + prefix if prefix else "") + aggregate), prefix, category)
            assert actual == slugs, (code, category, "live D1/card slug mismatch", sorted(slugs - actual), sorted(actual - slugs))
    print("LEYA_NEWS_PRODUCTION_PARITY_PASSED", {key: len(value) for key, value in expected.items()}, "locales", [row.get("code") for row in locales], "source", meta.get("sourceRevision"))


if __name__ == "__main__":
    main()



