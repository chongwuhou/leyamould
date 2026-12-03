"""SEO/schema boundary for renderer callers."""
from __future__ import annotations

from typing import Any

_CONTEXT: Any = None


def set_context(context: Any) -> None:
    global _CONTEXT
    _CONTEXT = context.state


def page_schema(*args, **kwargs):
    """Build JSON-LD through the canonical shared schema function."""
    resolver = _CONTEXT._json_ld if _CONTEXT is not None else None
    if not callable(resolver):
        raise RuntimeError("renderer context is not bound")
    return resolver(*args, **kwargs)


__all__ = ["set_context", "page_schema"]

