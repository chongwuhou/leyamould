#!/usr/bin/env python3
"""Guard the script directory's release/non-release boundary."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
workflow = (ROOT / ".github/workflows/publish-leyamould.yml").read_text(encoding="utf-8")
canonical = {"preflight.py", "fetch_build_snapshot.py", "build_release.py", "verify_production_release.py"}
for name in canonical:
    assert f"scripts/{name}" in workflow, f"canonical script missing from workflow: {name}"
assert "scripts/build.py" not in workflow
assert "scripts/publish_mould_content_seed.py" not in workflow
assert "scripts/mould-content-seed" not in workflow
assert (ROOT / "scripts/SCRIPT_MANIFEST.md").is_file()
for path in (ROOT / "scripts").glob("*.py"):
    name = path.name
    if name.startswith("20") and name not in {"2026"}:
        raise SystemExit(f"date-named script must be archived or renamed: {name}")
print("LEYA_SCRIPT_INVENTORY_BOUNDARY_OK")

