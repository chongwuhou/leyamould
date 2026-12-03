#!/usr/bin/env python3
"""Keep renderer composition explicit and discoverable."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

renderer = (ROOT / "leya_renderer.py").read_text(encoding="utf-8")
bootstrap = (ROOT / "renderer_bootstrap.py").read_text(encoding="utf-8")
tables = (ROOT / "legacy_d1_tables.py").read_text(encoding="utf-8")
release = (ROOT / "scripts/release/build_release.py").read_text(encoding="utf-8")

assert "_STATE_CONTEXT_NAMES" not in renderer
assert "_STATE_FUNCTION_NAMES" not in renderer
assert "runtime_values(_state" in renderer
assert "def runtime_values" in bootstrap
assert "TABLES =" in tables and "LEGACY_D1_TABLES = TABLES" in tables
assert "from legacy_d1_tables import TABLES" in release
assert "LEGACY_D1_TABLES[" not in release
print("LEYA_RENDERER_BOOTSTRAP_CONTRACT_OK")
