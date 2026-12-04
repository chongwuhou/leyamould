#!/usr/bin/env python3
"""Keep renderer composition explicit and discoverable."""
from pathlib import Path
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

renderer = (ROOT / "leya_renderer.py").read_text(encoding="utf-8")
bootstrap = (ROOT / "renderer_bootstrap.py").read_text(encoding="utf-8")
tables = (ROOT / "d1_tables.py").read_text(encoding="utf-8")
release = (ROOT / "renderer_domains/release_renderer.py").read_text(encoding="utf-8")
state_compat = (ROOT / "leya_renderer_state.py").read_text(encoding="utf-8")

assert "_STATE_CONTEXT_NAMES" not in renderer
assert "_STATE_FUNCTION_NAMES" not in renderer
assert "def __getattr__(name: str)" in renderer
assert "def _load_renderer_snapshot" in renderer
assert "def _assembly()" in state_compat
assert "from renderer_state_assembly import" not in state_compat
assert "_RENDERER_OPERATIONS, _COMPAT_OPERATION_CALLER = build_operation_callers" in renderer
assert "from renderer_domains.compat.operation_facade import build_operation_callers" in renderer
registry = (ROOT / "renderer_domains/compat/operation_registry.py").read_text(encoding="utf-8")
assert "def build_operation_registry" in registry
assert "_RENDERER_OPERATIONS: dict[str, RendererOperation] = {" not in renderer
assert "def generate(" in renderer and "def render_template(" in renderer
assert "def assemble_context(" in bootstrap
assert "def runtime_values" in bootstrap
assert "from renderer_operations import RendererOperation" in (ROOT / "leya_renderer_api.py").read_text(encoding="utf-8")
assert "class RendererSnapshot" in bootstrap
assert "def snapshot_from_state" in bootstrap
assert "RENDERER_SNAPSHOT" in renderer
assert "TABLES =" in tables and "LEGACY_D1_TABLES" not in tables
assert "LEGACY_D1_TABLES = TABLES" in (ROOT / "legacy/renderer_compat/d1_tables.py").read_text(encoding="utf-8")
assert "from .release_manifest import" in release
assert "LEGACY_D1_TABLES[" not in release

# A fresh production-style import must not load D1/page-body state. The first
# actual renderer operation is the explicit composition boundary.
probe = "import leya_renderer, leya_renderer_state; assert leya_renderer_state._ASSEMBLY_MODULE is None"
probe_env = os.environ.copy()
probe_env["LEYA_REQUIRE_D1_SNAPSHOT"] = "1"
probe_result = subprocess.run(
    [sys.executable, "-c", probe],
    cwd=ROOT,
    env=probe_env,
    capture_output=True,
    text=True,
)
assert probe_result.returncode == 0, probe_result.stderr
print("LEYA_RENDERER_BOOTSTRAP_CONTRACT_OK")
