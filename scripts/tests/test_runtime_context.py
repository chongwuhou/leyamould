#!/usr/bin/env python3
"""Guard the renderer's explicit, once-per-build runtime boundary."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
renderer = (ROOT / "leya_renderer.py").read_text(encoding="utf-8")
context = (ROOT / "leya_runtime_context.py").read_text(encoding="utf-8")

assert "from leya_runtime_context import RuntimeContext" in renderer
assert "def _ensure_runtime_context()" in renderer
assert "def _operation_callable" in renderer
assert "def _public" not in renderer
assert "bind_runtime" not in renderer, "production facade must not bind dynamic namespaces"
assert "from leya_renderer_state import *" not in renderer
assert "bind_domains(_RUNTIME_CONTEXT" in renderer
assert "DomainBinding(" in renderer
assert "class RenderContext" in context and "def bind(" not in context and "def get(" not in context
assert "snapshot: Any" in context and "def group(" in context
assert "namespace" not in context and "from_state" in context
binding = (ROOT / "renderer_domains/context_binding.py").read_text(encoding="utf-8")
assert "def bind_context(context" in binding and "def bind_domains(context" in binding
assert "namespace[" not in binding and "globals()" not in binding
for module in ("navigation.py", "chrome.py", "media.py", "seo.py", "cta.py"):
    source = (ROOT / "renderer_domains" / module).read_text(encoding="utf-8")
    assert "bind_context(globals()" not in source
assert "class DomainBinding" in binding
assert "getattr(module, \"configure\")" not in binding

for module in (
    "about_page.py", "article_page.py", "capabilities_page.py", "catalog_page.py",
    "chrome.py", "contact_page.py", "cta.py", "faq_page.py", "generic_page.py",
    "home_page.py", "media.py", "media_pages.py", "navigation_banners.py",
    "navigation_locale.py", "navigation_routes.py", "news_listing.py",
    "release_helpers.py", "release_routes.py", "seo.py", "service_page.py",
):
    source = (ROOT / "renderer_domains" / module).read_text(encoding="utf-8")
    assert "from contextvars import ContextVar" in source
    assert "global _DOMAIN_STATE" not in source
    assert "_DOMAIN_STATE = bind_context" not in source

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

