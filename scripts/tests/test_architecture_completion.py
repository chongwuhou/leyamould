#!/usr/bin/env python3
"""Final, single-gate proof that the architecture migration is closed.

This check is deliberately small and deterministic.  It does not publish or
mutate D1; it prevents the completed split from silently regressing into a
renderer/translation/blog monolith or a second route/SEO source of truth.
"""
from __future__ import annotations

import ast
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [
    str(ROOT / "scripts/release"),
    str(ROOT / "scripts/content"),
    str(ROOT / "scripts/legacy"),
]


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def normalized(value: str) -> str:
    """Ignore repository line-ending policy, not generated content."""
    return value.replace("\r\n", "\n").rstrip() + "\n"


def assert_facade(path: str, max_lines: int, required: tuple[str, ...]) -> None:
    source = read(path)
    assert len(source.splitlines()) <= max_lines, f"{path} regressed into a monolith"
    tree = ast.parse(source) if path.endswith(".py") else None
    if tree is not None:
        names = {node.name for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
        assert set(required) <= names, f"{path} missing domain exports"
    else:
        for name in required:
            assert name in source, f"{path} missing export {name}"


assert_facade("leya_renderer.py", 260, ("_operation_callable", "_ensure_runtime_context"))
assert_facade("functions/_shared/translation.js", 40, ("translation-schema.js", "translation-jobs.js", "translation-providers.js"))
assert_facade("functions/_shared/blog-renderer.js", 50, ("blog-content.js", "blog-cards.js", "blog-page.js", "blog-repository.js"))
assert_facade("functions/_shared/forms.js", 20, ("form-schema.js", "form-crypto.js", "form-mailer.js"))
assert_facade("functions/_shared/site-settings.js", 25, ("settings-repository.js", "language-settings.js", "contact-settings.js", "translation-settings.js"))
assert_facade("functions/_shared/publish-queue-runtime.js", 40, ("publish-queue-repository.js", "publish-queue-runner.js", "blog-publisher.js"))
assert_facade("functions/_shared/publish-queue-engine.js", 30, ("publish-queue-schema.js", "publish-queue-repository.js", "publish-queue-runner.js", "blog-publisher.js"))
for module in ("publish-queue-schema.js", "publish-queue-repository.js", "publish-queue-runner.js", "blog-publisher.js"):
    assert (ROOT / "functions" / "_shared" / module).is_file(), f"missing queue domain module: {module}"
for module in (
    "leya_renderer_api.py", "renderer_bootstrap.py", "leya_renderer_state.py", "leya_renderer_locale.py",
    "leya_renderer_chrome.py", "leya_renderer_seo.py", "leya_renderer_site_pages.py",
    "leya_renderer_product_pages.py", "leya_renderer_news.py", "leya_renderer_generic_page.py",
    "content_source_policy.py", "i18n/catalog.py",
):
    assert (ROOT / module).is_file(), f"missing semantic boundary: {module}"

# The route adapters must be byte-for-byte projections of the editable JSON.
from generate_route_adapters import render_js, render_python  # noqa: E402
from generate_table_adapters import render_js as render_table_js, render_python as render_table_python, load_manifest as load_table_manifest  # noqa: E402

manifest_path = ROOT / "data" / "mould-route-manifest.json"
manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
digest = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
assert normalized(read("route_manifest.py")) == normalized(render_python(manifest, digest))
assert normalized(read("functions/_shared/route-manifest.js")) == normalized(render_js(manifest, digest))
table_manifest = load_table_manifest()
assert normalized(read("d1_tables.py")) == normalized(render_table_python(table_manifest))
assert normalized(read("functions/_shared/table-names.js")) == normalized(render_table_js(table_manifest))

# The production renderer uses typed SEO models.  The regex-era module is a
# compatibility surface only and must not be referenced by the production path.
for path in ("leya_renderer.py", "renderer_state_assembly.py", "leya_renderer_site_pages.py", "leya_renderer_product_pages.py", "leya_renderer_news.py", "leya_renderer_release.py", "scripts/release/build_release.py"):
    source = read(path)
    assert "seo_structured_components" not in source, path
assert "from seo_schema import build_json_ld" in read("renderer_state_assembly.py")
assert not (ROOT / "seo_structured_components.py").exists()
assert (ROOT / "legacy/seo_structured_components.py").is_file()
assert (ROOT / "scripts/legacy/seo_structured_components.py").is_file()

from legacy_boundary_manifest import ARCHIVED_LEGACY_SURFACES, REMOVED_LEGACY_SURFACES, validate  # noqa: E402
validate()
assert not any((ROOT / path).exists() for path in REMOVED_LEGACY_SURFACES)
for path in ("leya_build.py", "leya_renderer.py", "scripts/release/build_release.py"):
    source = read(path)
    for legacy in ARCHIVED_LEGACY_SURFACES:
        if legacy.startswith("legacy/renderer_compat/"):
            continue
        module = Path(legacy).stem
        assert f"from {module} import" not in source, f"{path} imports legacy surface {legacy}"
        assert f"import {module}\n" not in source, f"{path} imports legacy surface {legacy}"

from script_inventory import inventory  # noqa: E402
classes = inventory(ROOT / "scripts")
assert not classes.get("uncategorized"), classes.get("uncategorized")
assert {"release", "tests", "migrations", "audits", "content", "legacy"} <= set(classes)

print("LEYA_ARCHITECTURE_COMPLETION_OK")

