#!/usr/bin/env python3
"""Prevent production builds from silently using renderer translation fallback."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

renderer = (ROOT / "renderer_state_assembly.py").read_text(encoding="utf-8")
release_renderer = (ROOT / "renderer_domains/release_renderer.py").read_text(encoding="utf-8")
release_routes = (ROOT / "renderer_domains/release_routes.py").read_text(encoding="utf-8")
gate = (ROOT / "scripts/tests/test_mould_d1_completeness.py").read_text(encoding="utf-8")
workflow = (ROOT / ".github/workflows/publish-leyamould.yml").read_text(encoding="utf-8")

assert "CONTENT_POLICY.strict_d1" in renderer
assert "from .release_routes import" in release_renderer
assert "Strict D1 translation missing" in release_routes
assert 'required = ("title", "description", "mainHtml")' in gate or 'required = ("slug", "family", "title", "alt", "image")' in gate
assert "has_reviewed_source_fallback" not in gate
assert "source_model = next" not in gate
assert "mainHtml" in gate and "title-description" in gate
assert "python scripts/tests/test_mould_translation_authority.py" in workflow

print("LEYA_MOULD_TRANSLATION_AUTHORITY_GATE_PASSED")

