"""Locale selection boundary for the LEYA renderer."""
from __future__ import annotations

from typing import Any

_CONTEXT: Any = None


def set_context(context: Any) -> None:
    global _CONTEXT
    _CONTEXT = context.state


def locale_text(locale: str, key: str, fallback: str = "") -> str:
    """Resolve UI text through the canonical renderer locale function."""
    resolver = _CONTEXT.text if _CONTEXT is not None else None
    return str(resolver(locale, key) if callable(resolver) else fallback)


__all__ = ["set_context", "locale_text"]

