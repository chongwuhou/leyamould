#!/usr/bin/env python3
"""Guard the renderer's explicit, once-per-build runtime boundary."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
renderer = (ROOT / "leya_renderer.py").read_text(encoding="utf-8")
context = (ROOT / "leya_runtime_context.py").read_text(encoding="utf-8")

assert "from leya_runtime_context import RuntimeContext" in renderer
assert "def _ensure_runtime_context()" in renderer
assert "def _public" in renderer
assert "bind_runtime" not in renderer, "production facade must not bind dynamic namespaces"
assert "from leya_renderer_state import *" not in renderer
assert "_RUNTIME_CONTEXT.bind(" in renderer
assert "class RenderContext" in context and "def bind(" in context and "def get(" not in context
assert "namespace" not in context and "from_state" in context

for path in (
    "functions/_shared/form-schema.js",
    "functions/_shared/form-crypto.js",
    "functions/_shared/form-mailer.js",
    "functions/_shared/settings-primitives.js",
    "functions/_shared/settings-repository.js",
    "functions/_shared/language-settings.js",
    "functions/_shared/contact-settings.js",
    "functions/_shared/translation-settings.js",
):
    assert (ROOT / path).is_file(), f"missing semantic module: {path}"

assert '"./form-schema.js"' in (ROOT / "functions/_shared/forms.js").read_text(encoding="utf-8")
assert '"./settings-repository.js"' in (ROOT / "functions/_shared/site-settings.js").read_text(encoding="utf-8")
print("LEYA_RUNTIME_CONTEXT_AND_SEMANTIC_MODULES_OK")

