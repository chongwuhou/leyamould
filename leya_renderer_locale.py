"""Locale selection boundary for the LEYA renderer."""
from __future__ import annotations

from typing import Any


def bind_runtime(namespace: dict[str, Any]) -> None:
    globals().update({key: value for key, value in namespace.items() if key not in _LOCAL_NAMES})


def locale_text(locale: str, key: str, fallback: str = "") -> str:
    """Resolve UI text through the canonical renderer locale function."""
    resolver = globals().get("text")
    return str(resolver(locale, key) if callable(resolver) else fallback)


__all__ = ["bind_runtime", "locale_text"]
_LOCAL_NAMES = frozenset(globals())
