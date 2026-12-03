"""Source-level guard for the LEYA MOULD D1 content migration boundary."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


snapshot = read("functions/api/build-snapshot.js")
assert "'common_copy'" in snapshot
assert "commonCopy:parseJson(config.common_copy,null)" in snapshot
assert "'page_copy'" in snapshot
assert "pageCopy:parseJson(config.page_copy,null)" in snapshot
assert "TABLES.blogPosts" in snapshot and "status='published'" in snapshot

renderer = read("leya_renderer.py")
renderer_blog = read("renderer_domains/compat/news.py")
renderer_news_listing = read("renderer_domains/news_listing.py")
renderer_shared = read("renderer_domains/compat/site_chrome.py")
renderer_navigation = read("renderer_domains/navigation_locale.py")
renderer_chrome = read("renderer_domains/chrome.py")
assembly = read("renderer_state_assembly.py")
assert "from renderer_state_normalization import" in assembly
assert "COMMON_COPY = normalize_common_copy(" in assembly
assert "PAGE_COPY = STATE.get(\"pageCopy\")" in assembly

assert "COMMON_COPY.get(locale)" in renderer_navigation
assert "from ..news_listing import" in renderer_blog
assert "d1_editorial = row.get(\"editorial\")" in renderer_news_listing
assert 'value["editorial"] = overrides[base["slug"]].get("editorial") or base.get("editorial")' in renderer_news_listing
assert "FOOTER_LOGO" in renderer_chrome and "FOOTER_COPYRIGHT" in renderer_chrome

footer = read("templates/site/footer.html")
for marker in ("{{FOOTER_LOGO}}", "{{FOOTER_EMAIL}}", "{{FOOTER_WA_URL}}", "{{FOOTER_COPYRIGHT}}", "{{FOOTER_QUICK_LINKS}}"):
    assert marker in footer, marker

assert not (ROOT / "functions/api/admin/content-seed.js").exists()
assert not (ROOT / "functions/api/admin/mould-content-seed-20261124.js").exists()

editorial = json.loads((ROOT / "data/mould-news-editorial.json").read_text(encoding="utf-8"))
items = editorial.get("items") or []
assert items, "editorial registry is empty"
assert len({item["slug"] for item in items}) == len(items)
assert {item["category"] for item in items} <= {"news", "machine"}
assert all(item.get("sections", {}).get("en") and item.get("sections", {}).get("es") for item in items)

workflow = read(".github/workflows/publish-leyamould.yml")
assert "scripts/migrate_mould_content.py" not in workflow
assert "Seed reviewed LEYA D1 content and translations" not in workflow
assert "Build bootstrap source release before D1 seed" not in workflow
assert "LEYA_REQUIRE_D1_SNAPSHOT:" in workflow
assert 'LEYA_REQUIRE_D1_SNAPSHOT: "1"' in workflow
assert "bootstrap_admin" not in workflow
assert "LEYA_BOOTSTRAP_ADMIN" not in workflow
assert "scripts/tests/test_mould_release_authority.py" in workflow

print("LEYA_MOULD_D1_SOURCE_AUTHORITY_PASSED")


