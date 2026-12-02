#!/usr/bin/env python3
"""Prevent the legacy adapters from becoming active production entry points."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


renderer = read("leya_renderer.py")
entry = read("leya_build.py")
assert "from leya_renderer import" in entry
assert "from mould_build import" not in entry
assert "site_renderer" not in renderer
assert "seo_structured_components" not in renderer

for path in (
    "functions/blog/[[path]].js",
    "functions/_shared/translation-jobs.js",
    "functions/api/admin/page-translations.js",
    "functions/api/admin/blog-batch.js",
):
    source = read(path)
    assert "blog-renderer.js" in source, f"{path} must use blog-renderer.js"
    assert "blog-cms.js" not in source, f"{path} still uses legacy blog-cms.js"

for path in (
    "functions/_shared/new-product.js",
    "functions/api/build-snapshot.js",
    "functions/api/admin/blog.js",
    "functions/api/admin/daily-product-reviews.js",
    "functions/api/admin/model-references.js",
    "functions/api/admin/page-translations.js",
    "functions/api/admin/page-content.js",
    "functions/api/admin/product-content.js",
    "functions/api/admin/pages.js",
    "functions/api/admin/product-seo.js",
    "functions/api/admin/product-reviews.js",
    "functions/api/admin/site-config.js",
    "functions/api/admin/structured-copy.js",
):
    source = read(path)
    assert "route-manifest.js" in source, f"{path} must use route-manifest.js"
    assert "mould-routes.js" not in source, f"{path} still uses compatibility route adapter"

queue = read("functions/_shared/publish-queue.js")
assert "publish-queue-runtime.js" in queue
assert 'from "./publish-scheduler.js"' not in queue

shell = read("admin/index.html")
assert "/assets/admin-structured-content.js" in shell
assert "/assets/admin-content.js" not in shell

for path in ("mould_build.py", "functions/_shared/blog-cms.js", "functions/_shared/publish-scheduler.js"):
    source = read(path)
    assert "compatibility" in source.lower() or "legacy" in source.lower(), path

print("LEYA_CANONICAL_RUNTIME_BOUNDARIES_OK")
