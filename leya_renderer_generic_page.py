"""Generic content-page rendering boundary."""
from __future__ import annotations

from typing import Any


def bind_runtime(namespace: dict[str, Any]) -> None:
    globals().update({key: value for key, value in namespace.items() if key not in _LOCAL_NAMES})


def simple_page(*args, **kwargs):
    from leya_renderer_blog import simple_page as render
    return render(*args, **kwargs)


__all__ = ["bind_runtime", "simple_page"]
_LOCAL_NAMES = frozenset(globals())
