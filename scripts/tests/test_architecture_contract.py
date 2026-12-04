"""Guard the small set of architecture boundaries that must stay unambiguous.

This is intentionally a source contract, not a style checker. It prevents a
future release from silently reverting to the legacy ``build.py`` entry point
or documenting ``site_renderer.py`` as the current renderer.
"""
from __future__ import annotations

from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[2]


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def main() -> None:
    leya_build = read("leya_build.py")
    legacy_build = read("legacy/build.py")
    release = read("scripts/release/build_release.py")
    workflow = read(".github/workflows/publish-leyamould.yml")
    readme = read("README.md")
    templates = read("templates/site/README.md")
    blog_repository = read("functions/_shared/blog-repository.js")
    blog_validation = read("functions/_shared/blog-validation.js")
    blog_seo = read("functions/_shared/blog-seo.js")
    blog_renderer = read("functions/_shared/blog-renderer.js")
    blog_content = read("functions/_shared/blog-content.js")
    blog_cards = read("functions/_shared/blog-cards.js")
    blog_page = read("functions/_shared/blog-page.js")
    table_names = read("functions/_shared/table-names.js")
    translation = read("functions/_shared/translation.js")
    translation_core = read("functions/_shared/translation-core.js")
    translation_jobs = read("functions/_shared/translation-jobs.js")
    translation_approval = read("functions/_shared/translation-approval.js")
    translation_providers = read("functions/_shared/translation-providers.js")
    route_manifest = read("functions/_shared/route-manifest.js")
    seo_schema = read("seo_schema.py")
    queue = read("functions/_shared/publish-queue.js")
    queue_runtime = read("functions/_shared/publish-queue-runtime.js")
    renderer = read("leya_renderer.py")
    renderer_bootstrap = read("renderer_bootstrap.py")
    renderer_state = read("renderer_state_assembly.py")
    renderer_content = read("renderer_state_content_snapshot.py")
    renderer_snapshot = read("renderer_state_snapshot_loader.py")
    renderer_brand = read("renderer_state_brand_state.py")
    renderer_catalog_state = read("renderer_state_catalog_state.py")
    renderer_shared = read("renderer_domains/compat/site_chrome.py")
    renderer_navigation = read("renderer_domains/navigation.py")
    renderer_seo = read("renderer_domains/seo.py")
    renderer_blog = read("renderer_domains/compat/news.py")
    renderer_news_listing = read("renderer_domains/news_listing.py")
    renderer_article_page = read("renderer_domains/article_page.py")
    renderer_generic_page = read("renderer_domains/generic_page.py")
    renderer_release = read("renderer_domains/release_renderer.py")
    locale_catalog = read("i18n/catalog.py")
    policy = read("content_source_policy.py")
    admin_manifest = read("admin/ADMIN_MODULES.md")
    sys.path.insert(0, str(ROOT / "scripts/legacy"))
    from legacy_boundary_manifest import ARCHIVED_LEGACY_SURFACES, REMOVED_LEGACY_SURFACES, validate
    validate()
    legacy_manifest = read("scripts/legacy/legacy_boundary_manifest.py")

    assert "from leya_renderer import" in leya_build, "leya_build must delegate to leya_renderer"
    assert 'subprocess.run([sys.executable, "leya_build.py"]' in release, (
        "release must call the canonical LEYA entry point"
    )
    assert 'subprocess.run([sys.executable, "build.py"]' not in release, (
        "release must not call the legacy build.py entry point"
    )
    assert "leya_build.py" in workflow, "workflow must track the canonical entry point"
    assert '"renderer_state_*.py"' in workflow, "workflow must track all semantic state domains"
    assert 'build.py is a legacy import surface' in legacy_build
    assert "test_architecture_contract.py" in workflow, "workflow must run this guard"
    assert "ARCHITECTURE.md" in readme and "OWNERSHIP.md" in readme
    assert "production renderer is `leya_renderer.py`" in templates
    assert "export async function ensureBlogSchema" in blog_repository
    assert "HTML rendering, cards" in blog_repository
    assert "blog-validation.js" in blog_repository
    assert "vettedBlogPerson" in blog_validation
    assert "export function blogStructuredScripts" in blog_seo
    assert 'from "./blog-content.js"' in blog_renderer
    assert "vettedBlogPerson" in blog_content
    assert "sortLocalizedBlogIndexByD1Order" in blog_cards
    assert "blogStructuredScripts" in blog_page
    assert "export const TABLES" in table_names
    for path in (
        "functions/_shared/translation-schema.js",
        "functions/_shared/translation-jobs.js",
        "functions/_shared/translation-approval.js",
        "functions/_shared/blog-repository.js",
        "functions/_shared/product-seo.js",
        "functions/_shared/media-alt.js",
        "functions/_shared/product-reviews.js",
    ):
        source = read(path)
        assert 'from "./table-names.js"' in source, f"{path} must use TABLES"
        assert "xuyi_translation_sources" not in source
        assert "xuyi_translation_overrides" not in source
        assert "xuyi_blog_posts" not in source
        assert "xuyi_product_seo" not in source
        assert "xuyi_media_alt" not in source
        assert "xuyi_product_reviews" not in source
    assert 'from "./blog-content.js"' in blog_renderer
    assert 'from "./translation-providers.js"' in translation
    assert "export async function machineTranslatePayload" in translation_providers
    assert "async function googleTranslate" not in translation
    assert "async function deeplTranslate" not in translation
    assert "blog-repository.js" in translation_approval
    assert "translation-schema.js" in translation_approval
    assert "settings-repository.js" in translation_core
    assert "translation-providers.js" in translation_jobs
    assert "translation-approval.js" in translation_jobs
    assert "export const PRODUCT_FAMILIES" in route_manifest
    assert "LEGACY_ALIASES" in renderer_state
    assert "assemble_context(" in renderer
    assert "_RENDERER_OPERATIONS = build_operation_registry()" in renderer
    assert "from renderer_domains.compat.operation_registry import build_operation_registry" in renderer
    operation_registry = read("renderer_domains/compat/operation_registry.py")
    assert "def build_operation_registry" in operation_registry
    assert "_RENDERER_OPERATIONS: dict[str, RendererOperation] = {" not in renderer
    assert "_RENDERER_OPERATIONS = build_operation_registry()" in renderer
    assert "from renderer_domains.compat.operation_registry import build_operation_registry" in renderer
    operation_registry = read("renderer_domains/compat/operation_registry.py")
    assert "def build_operation_registry" in operation_registry
    assert "_RENDERER_OPERATIONS: dict[str, RendererOperation] = {" not in renderer
    assert "def runtime_values" in renderer_bootstrap
    assert "def assemble_context" in renderer_bootstrap
    assert "_STATE_CONTEXT_NAMES" not in renderer
    assert "_STATE_FUNCTION_NAMES" not in renderer
    assert "def __getattr__" not in renderer
    for compatibility in (
        "import leya_renderer_site_pages",
        "import leya_renderer_product_pages",
        "import leya_renderer_news",
        "import leya_renderer_release",
    ):
        assert compatibility not in renderer, compatibility
    assert "def build_json_ld" in seo_schema
    assert "CONTENT_POLICY" in renderer and "ContentSourcePolicy" in policy
    assert "renderer_state_content" in renderer_state
    assert "def bind_state" not in renderer_content
    assert "def configure(" not in renderer_content
    assert "page_copy: dict" in renderer_content
    assert "def load_snapshot" in renderer_snapshot
    assert "def legacy_media_url" in renderer_snapshot
    assert "def resolve_brand_state" in renderer_brand
    assert "def build_catalog" in renderer_catalog_state
    assert "legacy.renderer_compat" not in renderer
    for wrapper in ("leya_renderer_chrome.py", "leya_renderer_locale.py", "leya_renderer_seo.py", "leya_renderer_news.py", "leya_renderer_site_pages.py", "leya_renderer_generic_page.py", "leya_renderer_product_pages.py"):
        assert "def set_context" not in read(wrapper), wrapper
    assert '"editorial_by_slug": {str(item.get("slug"))' in renderer_seo
    assert "from ..navigation import" in renderer_shared
    assert "def bind(context)" in renderer_navigation
    assert "def configure(" not in renderer_navigation
    assert "def set_context(context)" not in renderer_navigation
    assert "from ..news_listing import" in renderer_blog
    assert "def published_editorial_by_slug" in renderer_news_listing
    assert "def rich_news_body" in renderer_article_page
    assert "def simple_page" in renderer_generic_page
    assert "published_editorial_for_slug" in renderer_blog
    assert "i18n.locale_catalog" in locale_catalog
    assert not (ROOT / "mould_localization.py").exists()
    assert not (ROOT / "mould_locale_catalog.py").exists()
    assert not (ROOT / "legacy/i18n_compat/mould_localization.py").exists()
    assert not (ROOT / "legacy/i18n_compat/mould_locale_catalog.py").exists()
    assert "Canonical manual publish-queue boundary" in queue
    assert "publish-queue-repository.js" in queue_runtime
    assert "publish-queue-runner.js" in queue_runtime
    assert "blog-publisher.js" in queue_runtime
    assert "publish-queue.js" in read("functions/api/admin/scheduler.js")
    assert "admin-structured-content.js" in admin_manifest
    assert "no timer/automatic publication" in admin_manifest
    assert "REMOVED_LEGACY_SURFACES" in legacy_manifest
    assert "ARCHIVED_LEGACY_SURFACES" in legacy_manifest
    assert not any((ROOT / item).exists() for item in REMOVED_LEGACY_SURFACES)
    for path in (
        "leya_build.py",
        "leya_renderer.py",
        "renderer_state_assembly.py",
        "leya_renderer_site_pages.py",
        "leya_renderer_product_pages.py",
        "leya_renderer_news.py",
        "leya_renderer_release.py",
        "scripts/release/build_release.py",
        "functions/_shared/route-manifest.js",
        "functions/_shared/blog-repository.js",
        "functions/_shared/blog-renderer.js",
        "functions/_shared/blog-content.js",
        "functions/_shared/blog-cards.js",
        "functions/_shared/blog-page.js",
        "functions/_shared/table-names.js",
        "functions/_shared/blog-seo.js",
    ):
        source = read(path)
        for legacy in ARCHIVED_LEGACY_SURFACES:
            if legacy.startswith("legacy/renderer_compat/"):
                continue
            module = Path(legacy).stem
            assert f"from {module} import" not in source, (path, legacy)
            assert f"import {module}\n" not in source, (path, legacy)
    for path in (
        "functions/blog/[[path]].js",
        "functions/api/admin/blog.js",
        "functions/api/admin/blog-batch.js",
        "functions/api/admin/page-translations.js",
        "functions/api/admin/scheduler.js",
        "functions/_shared/publish-queue-engine.js",
        "functions/_shared/translation-approval.js",
    ):
        assert "blog-repository.js" in read(path), f"{path} must use the repository boundary"
    assert "publish-queue-repository.js" in read("functions/_shared/publish-queue-runtime.js")
    for path in ("functions/blog/[[path]].js", "functions/api/admin/page-translations.js", "functions/api/admin/blog-batch.js", "functions/_shared/translation-jobs.js"):
        assert "blog-renderer.js" in read(path), f"{path} must use the canonical renderer"
    print("LEYA_ARCHITECTURE_CONTRACT_OK")


if __name__ == "__main__":
    main()



