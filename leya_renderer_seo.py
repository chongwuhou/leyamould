"""SEO/schema boundary for renderer callers."""
from __future__ import annotations

from typing import Any


def bind_runtime(namespace: dict[str, Any]) -> None:
    globals().update({key: value for key, value in namespace.items() if key not in _LOCAL_NAMES})


def page_schema(*args, **kwargs):
    """Build JSON-LD through the canonical shared schema function."""
    return _json_ld(*args, **kwargs)


__all__ = ["bind_runtime", "page_schema"]
_LOCAL_NAMES = frozenset(globals())
