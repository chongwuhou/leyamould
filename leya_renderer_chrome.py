"""Shared site-chrome boundary: header, footer, rail and CTA composition."""
from __future__ import annotations

from typing import Any

_CONTEXT: Any = None


def set_context(context: Any) -> None:
    global _CONTEXT
    _CONTEXT = context.state


def render_chrome(locale: str, body: str) -> str:
    """Compose a page through the canonical shared shell functions."""
    resolver = _CONTEXT.shell if _CONTEXT is not None else None
    if not callable(resolver):
        raise RuntimeError("renderer context is not bound")
    return resolver(locale, body)


__all__ = ["set_context", "render_chrome"]

