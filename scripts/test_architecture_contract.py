"""Guard the small set of architecture boundaries that must stay unambiguous.

This is intentionally a source contract, not a style checker. It prevents a
future release from silently reverting to the legacy ``build.py`` entry point
or documenting ``site_renderer.py`` as the current renderer.
"""
from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def main() -> None:
    leya_build = read("leya_build.py")
    release = read("scripts/build_release.py")
    workflow = read(".github/workflows/publish-leyamould.yml")
    readme = read("README.md")
    templates = read("templates/site/README.md")
    legacy_routes = read("functions/_shared/xuyi-routes.js")
    blog_repository = read("functions/_shared/blog-repository.js")
    blog_cms = read("functions/_shared/blog-cms.js")

    assert "from mould_build import" in leya_build, "leya_build must delegate to mould_build"
    assert 'subprocess.run([sys.executable, "leya_build.py"]' in release, (
        "release must call the canonical LEYA entry point"
    )
    assert 'subprocess.run([sys.executable, "build.py"]' not in release, (
        "release must not call the legacy build.py entry point"
    )
    assert "leya_build.py" in workflow, "workflow must track the canonical entry point"
    assert "test_architecture_contract.py" in workflow, "workflow must run this guard"
    assert "ARCHITECTURE.md" in readme and "OWNERSHIP.md" in readme
    assert "production renderer is `mould_build.py`" in templates
    assert "LEGACY COMPATIBILITY ONLY" in legacy_routes
    assert "export async function ensureBlogSchema" in blog_repository
    assert "HTML rendering, cards" in blog_repository
    assert "import {vettedBlogPerson}" in blog_cms
    for path in (
        "functions/blog/[[path]].js",
        "functions/api/admin/blog.js",
        "functions/api/admin/blog-batch.js",
        "functions/api/admin/page-translations.js",
        "functions/api/admin/scheduler.js",
        "functions/_shared/publish-scheduler.js",
        "functions/_shared/translation.js",
    ):
        assert "blog-repository.js" in read(path), f"{path} must use the repository boundary"
    print("LEYA_ARCHITECTURE_CONTRACT_OK")


if __name__ == "__main__":
    main()
