"""Machine-readable ownership map for the flat historical script surface.

The old paths stay stable for CI and one-off maintainers; this index gives a
new engineer one deterministic way to find the owning class without moving
files behind import paths.  New reusable code must be placed in a canonical
module, while migration/audit helpers remain outside the production workflow.
"""
from __future__ import annotations

from pathlib import Path


RELEASE = {
    "preflight.py", "fetch_build_snapshot.py", "build_release.py",
    "verify_production_release.py", "r2_usage_index.py", "generate_route_adapters.py",
    "deploy-production.ps1", "script_inventory.py",
}
LEGACY = {"legacy_boundary_manifest.py"}
AUDIT_PREFIXES = ("audit_", "verify_", "preindex_", "regrade_", "ci_", "verified_")
CONTENT_PREFIXES = (
    "apply_", "build_", "buyer_", "cms_", "contextual_", "curated_", "export_", "fill_", "fix_",
    "generate_", "import_", "model_", "polish_", "prepare_", "product_",
    "publish_", "repair_", "reviewed_", "search_", "site_", "source_", "sync_",
    "upload_", "admin_", "migrate_", "plan_", "render_",
)


def category(path: str | Path) -> str:
    value = Path(path)
    name = value.name
    if "legacy" in value.parts:
        return "legacy"
    if "migrations" in value.parts:
        return "migrations"
    if name.startswith("test_"):
        return "tests"
    if name in RELEASE:
        return "release"
    if name in LEGACY:
        return "legacy"
    if name.startswith(AUDIT_PREFIXES):
        return "audits"
    if name.startswith(CONTENT_PREFIXES):
        return "content"
    return "uncategorized"


def inventory(root: Path) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix not in {".py", ".mjs", ".ps1"}:
            continue
        relative = path.relative_to(root.parent).as_posix()
        result.setdefault(category(path), []).append(relative)
    return result

