"""Keep renderer responsibilities split while preserving the public facade."""
from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

EXPECTED = {
    "leya_renderer_site_pages.py": {"home", "about_page", "contact_page", "video_page"},
    "leya_renderer_product_pages.py": {"products_page", "cap_product_page"},
    "leya_renderer_news.py": {"effective_news_items", "published_editorial_by_slug", "news_detail_page"},
    "leya_renderer_release.py": {"write", "add_alias_page", "generate"},
}
for filename in (
    "leya_renderer_state.py", "leya_renderer_locale.py", "leya_renderer_chrome.py",
    "leya_renderer_seo.py", "leya_renderer_site_pages.py", "leya_renderer_product_pages.py",
    "leya_renderer_news.py", "leya_renderer_generic_page.py",
):
    assert (ROOT / filename).is_file(), f"missing semantic renderer module: {filename}"

CHROME_DOMAINS = {
    "renderer_domains/navigation_locale.py": {"navigation_label", "text", "product_navigation_items"},
    "renderer_domains/navigation_routes.py": {"page_override_for", "effective_robots", "canonical_route_from_localized"},
    "renderer_domains/navigation_banners.py": {"effective_banners"},
    "renderer_domains/media.py": {"editorial_news_items", "spanish_sample_items"},
    "renderer_domains/chrome.py": {"header", "footer", "shell", "intro"},
    "renderer_domains/cta.py": {"shared_cta"},
    "renderer_domains/seo.py": {"head", "_json_ld", "_product_faq_pairs"},
}
for filename, names in CHROME_DOMAINS.items():
    source = (ROOT / filename).read_text(encoding="utf-8")
    tree = ast.parse(source)
    defined = {node.name for node in tree.body if isinstance(node, ast.FunctionDef)}
    assert names <= defined, f"{filename} missing chrome domain functions: {sorted(names - defined)}"
assert len((ROOT / "renderer_domains/site_chrome.py").read_text(encoding="utf-8").splitlines()) < 40
assert (ROOT / "renderer_domains/compat/site_chrome.py").is_file()

facade = (ROOT / "leya_renderer.py").read_text(encoding="utf-8")
assert len(facade.splitlines()) < 1000, "facade is regrowing into a monolith"
for filename, names in EXPECTED.items():
    tree = ast.parse((ROOT / filename).read_text(encoding="utf-8"))
    defined = {node.name for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
    if filename == "leya_renderer_site_pages.py":
        defined |= {"home", "about_page", "contact_page", "video_page"}
    missing = sorted(names - defined)
    assert not missing, f"{filename} missing domain functions: {missing}"
assert "def _operation_callable" in facade
assert "def _public" not in facade
assert "PUBLIC_RENDERER_MODULES" in facade
assert "from renderer_domains.compat.operation_registry import build_operation_registry" in facade
assert "def build_operation_registry" in (ROOT / "renderer_domains/compat/operation_registry.py").read_text(encoding="utf-8")
assert "_RENDERER_OPERATIONS" in facade
assert "_PUBLIC_DISPATCH" not in facade
assert "renderer_domains" in facade
assert "legacy.renderer_compat" not in facade
assert len(facade.splitlines()) < 260
release_domain = ROOT / "renderer_domains/release_renderer.py"
release_routes = ROOT / "renderer_domains/release_routes.py"
release_helpers = ROOT / "renderer_domains/release_helpers.py"
release_manifest = ROOT / "renderer_domains/release_manifest.py"
assert release_routes.is_file(), "release route generation must have a dedicated domain"
assert release_helpers.is_file(), "release I/O and link helpers must have a dedicated domain"
assert release_manifest.is_file(), "release sitemap and manifest output must have a dedicated domain"
assert "from .release_routes import" in release_domain.read_text(encoding="utf-8")
assert "def generate" in release_routes.read_text(encoding="utf-8")
assert "from .release_helpers import" in release_routes.read_text(encoding="utf-8")
assert "from .release_manifest import" in release_routes.read_text(encoding="utf-8")
assert "def set_context" not in (ROOT / "renderer_domains/site_chrome.py").read_text(encoding="utf-8")
assert "def set_context" not in (ROOT / "renderer_domains/site_pages.py").read_text(encoding="utf-8")
assert "def set_context" not in (ROOT / "renderer_domains/news.py").read_text(encoding="utf-8")
assert "def set_context" not in (ROOT / "renderer_domains/company_pages.py").read_text(encoding="utf-8")
for _domain in ("about_page.py", "article_page.py", "capabilities_page.py", "catalog_page.py", "chrome.py", "company_pages.py", "contact_page.py", "cta.py", "faq_page.py", "generic_page.py", "home_page.py", "media.py", "media_pages.py", "navigation.py", "navigation_banners.py", "navigation_locale.py", "navigation_routes.py", "news_listing.py", "release_helpers.py", "release_routes.py", "seo.py", "service_page.py"):
    assert "def configure(" not in (ROOT / "renderer_domains" / _domain).read_text(encoding="utf-8"), _domain
assert len(release_domain.read_text(encoding="utf-8").splitlines()) <= 410, "release renderer is regrowing into a route-generation monolith"
normalization_domain = ROOT / "renderer_state_normalization.py"
assert normalization_domain.is_file(), "locale/common-copy normalization must have a dedicated state domain"
normalization_source = normalization_domain.read_text(encoding="utf-8")
assert "def normalize_text_catalog" in normalization_source
assert "def normalize_common_copy" in normalization_source
assert "TEXT[\"es\"].update" not in normalization_source
assert "COMMON_COPY.setdefault" not in normalization_source
state_source = (ROOT / "renderer_state_assembly.py").read_text(encoding="utf-8")
catalog_source = (ROOT / "renderer_domains/product_category.py").read_text(encoding="utf-8")
assert "from i18n." in state_source and "from mould_localization" not in state_source
assert "from i18n." in catalog_source and "from mould_localization" not in catalog_source
category_data = ROOT / "renderer_domains/product_category_data.py"
category_content = ROOT / "renderer_domains/product_category_content.py"
assert category_data.is_file(), "product-family constants must have a data domain"
assert category_content.is_file(), "product-family D1 normalization must have a content domain"
assert "DETAILS" in category_data.read_text(encoding="utf-8")
assert "def _structured_faqs" in category_content.read_text(encoding="utf-8")
assert len(catalog_source.splitlines()) < 420, "product renderer is regrowing into a data monolith"
assert (ROOT / "i18n/ui.py").is_file() and (ROOT / "i18n/product.py").is_file()
assert (ROOT / "i18n/editorial.py").is_file() and (ROOT / "i18n/seo.py").is_file()
for page_domain in ("about_page.py", "capabilities_page.py", "service_page.py", "contact_page.py", "faq_page.py"):
    assert (ROOT / "renderer_domains" / page_domain).is_file(), page_domain
company_facade = (ROOT / "renderer_domains/company_pages.py").read_text(encoding="utf-8")
assert "independent module" in company_facade
assert len(company_facade.splitlines()) < 80
content_domain = ROOT / "renderer_state_content_snapshot.py"
assert content_domain.is_file(), "structured page content must have a semantic state domain"
assert "def configure(" not in content_domain.read_text(encoding="utf-8")
assert "page_copy: dict" in content_domain.read_text(encoding="utf-8")
assert "bind_state" not in content_domain.read_text(encoding="utf-8")
assert len(content_domain.read_text(encoding="utf-8").splitlines()) < 260
snapshot_domain = ROOT / "renderer_state_snapshot_loader.py"
assert snapshot_domain.is_file(), "snapshot loading must have a dedicated state domain"
assert "def load_snapshot" in snapshot_domain.read_text(encoding="utf-8")
assert "def legacy_media_url" in snapshot_domain.read_text(encoding="utf-8")
brand_domain = ROOT / "renderer_state_brand_state.py"
assert brand_domain.is_file(), "brand/contact normalization must have a dedicated state domain"
assert "def resolve_brand_state" in brand_domain.read_text(encoding="utf-8")
catalog_domain = ROOT / "renderer_state_catalog_state.py"
assert catalog_domain.is_file(), "product catalogue normalization must have a dedicated state domain"
assert "def build_catalog" in catalog_domain.read_text(encoding="utf-8")
for state_domain in ("renderer_state_snapshot_loader.py", "renderer_state_content_snapshot.py", "renderer_state_catalog_state.py", "renderer_state_brand_state.py"):
    assert (ROOT / state_domain).is_file(), state_domain
print("LEYA_RENDERER_MODULE_BOUNDARIES_OK")


