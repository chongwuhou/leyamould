#!/usr/bin/env python3
"""Guard the script directory's release/non-release boundary."""
from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/release"))
from script_inventory import inventory
workflow = (ROOT / ".github/workflows/publish-leyamould.yml").read_text(encoding="utf-8")
canonical = {"scripts/release/preflight.py", "scripts/release/fetch_build_snapshot.py", "scripts/release/build_release.py", "scripts/release/verify_production_release.py"}
for name in canonical:
    assert name in workflow, f"canonical script missing from workflow: {name}"
assert "scripts/build.py" not in workflow
assert "scripts/publish_mould_content_seed.py" not in workflow
assert "scripts/mould-content-seed" not in workflow
assert (ROOT / "scripts/SCRIPT_MANIFEST.md").is_file()
classes = inventory(ROOT / "scripts")
assert "scripts/content/review_legacy24.mjs" in classes["release"]
assert "uncategorized" not in classes, classes.get("uncategorized")
assert "migrations" in classes, "migration helpers must have an explicit boundary"
assert "tests" in classes, "regression gates must have an explicit boundary"
assert not any(path.is_file() and path.suffix in {".py", ".mjs", ".ps1"} for path in (ROOT / "scripts").iterdir()), "executable scripts must be physically archived"
workflow_tests = set(__import__("re").findall(r"scripts/(?:tests/)?(test_[A-Za-z0-9_.-]+)", workflow))
root_tests = {path.name for path in (ROOT / "scripts/tests").glob("test_*")}
assert root_tests <= workflow_tests, (
    "root test scripts must be active workflow gates or move to scripts/legacy/tests: "
    + ", ".join(sorted(root_tests - workflow_tests))
)
for path in (ROOT / "scripts").glob("*.py"):
    name = path.name
    if name.startswith("20") and name not in {"2026"}:
        raise SystemExit(f"date-named script must be archived or renamed: {name}")
print("LEYA_SCRIPT_INVENTORY_BOUNDARY_OK")


