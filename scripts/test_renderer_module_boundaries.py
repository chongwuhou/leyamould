"""Keep renderer responsibilities split while preserving the public facade."""
from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

EXPECTED = {
    "leya_renderer_shared.py": {
        "navigation_label", "header", "footer", "_json_ld", "shared_cta",
    },
    "leya_renderer_product.py": {
        "home", "products_page", "cap_product_page", "contact_page", "video_page",
    },
    "leya_renderer_blog.py": {
        "effective_news_items", "published_editorial_by_slug", "news_detail_page",
    },
    "leya_renderer_release.py": {"write", "add_alias_page", "generate"},
}
for filename in (
    "leya_renderer_state.py", "leya_renderer_locale.py", "leya_renderer_chrome.py",
    "leya_renderer_seo.py", "leya_renderer_site_pages.py", "leya_renderer_product_pages.py",
    "leya_renderer_news.py", "leya_renderer_generic_page.py",
):
    assert (ROOT / filename).is_file(), f"missing semantic renderer module: {filename}"

facade = (ROOT / "leya_renderer.py").read_text(encoding="utf-8")
assert len(facade.splitlines()) < 1000, "facade is regrowing into a monolith"
for filename, names in EXPECTED.items():
    tree = ast.parse((ROOT / filename).read_text(encoding="utf-8"))
    defined = {node.name for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
    missing = sorted(names - defined)
    assert not missing, f"{filename} missing domain functions: {missing}"
assert "def _dispatch" in facade
assert "import leya_renderer_shared as _renderer_shared" in facade
assert "import leya_renderer_product as _renderer_product" in facade
assert "import leya_renderer_blog as _renderer_blog" in facade
assert "import leya_renderer_release as _renderer_release" in facade
print("LEYA_RENDERER_MODULE_BOUNDARIES_OK")
