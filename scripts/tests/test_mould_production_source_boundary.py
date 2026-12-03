"""Regression guards for strict D1 production source ownership."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


renderer = read("leya_renderer.py")
renderer_blog = read("renderer_domains/compat/news.py")
renderer_news_listing = read("renderer_domains/news_listing.py")
renderer_shared = read("renderer_domains/compat/site_chrome.py")
renderer_navigation = "\n".join(read(path) for path in (
    "renderer_domains/navigation.py",
    "renderer_domains/navigation_locale.py",
    "renderer_domains/navigation_routes.py",
    "renderer_domains/navigation_banners.py",
))
renderer_seo = read("renderer_domains/seo.py")
renderer_content = read("renderer_state_content_snapshot.py")
renderer_catalog_state = read("renderer_state_catalog_state.py")
renderer_product = read("renderer_domains/catalog_page.py")
renderer_catalog = read("renderer_domains/catalog_page.py")
category = read("renderer_domains/product_category.py")
snapshot = read("functions/api/build-snapshot.js")
completeness = read("scripts/tests/test_mould_d1_completeness.py")
product_admin = read("functions/api/admin/product-content.js")

assert "rows = [] if CONTENT_POLICY.strict_d1" in renderer or "CONTENT_POLICY.strict_d1" in read("renderer_state_assembly.py")
assert "from ..news_listing import" in renderer_blog
assert "reviewed = [] if _domain_state().CONTENT_POLICY.strict_d1" in renderer_news_listing
assert "strict = bool(getattr(content_policy, \"strict_d1\", False))" in renderer_content
assert "CONTENT_POLICY" in renderer_navigation
assert "Strict D1 product SEO missing" in renderer_navigation
assert "def products_page" in renderer_product and "def cap_product_page" in renderer_product
assert '"verified_reviews"' in renderer_catalog
assert "categoryCopyEs" in (read("renderer_state_assembly.py") + renderer_catalog_state)
assert "strict_d1 = bool(helpers.get(\"strict_d1\"))" in category
assert "testimonial_rows = list(helpers.get(\"verified_reviews\") or [])" in category
assert "MOULD_CATALOG" not in snapshot
assert "mould-catalog" not in snapshot
assert "structured_modules" in completeness
assert "product structured fields are incomplete" in completeness
assert "function validatePublishedProductContent" in product_admin
assert "Published product requires Spanish title and description" in product_admin

# Inventory growth must not be blocked by the old historical totals.
for path in (
    "scripts/tests/test_mould_d1_source_authority.py",
    "scripts/tests/test_mould_product_d1_contract.py",
    "scripts/tests/test_mould_news_editorial.py",
    "scripts/tests/test_mould_release.py",
):
    source = read(path)
    assert "== 24" not in source and "== 13" not in source and "== 21" not in source, path

print("LEYA_MOULD_PRODUCTION_SOURCE_BOUNDARY_PASSED")


