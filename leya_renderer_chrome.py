"""Shared site-chrome boundary: header, footer, rail and CTA composition."""
from __future__ import annotations

from typing import Any


def bind_runtime(namespace: dict[str, Any]) -> None:
    globals().update({key: value for key, value in namespace.items() if key not in _LOCAL_NAMES})


def render_chrome(locale: str, body: str) -> str:
    """Compose a page through the canonical shared shell functions."""
    return shell(locale, body)


__all__ = ["bind_runtime", "render_chrome"]
_LOCAL_NAMES = frozenset(globals())
