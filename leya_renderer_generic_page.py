"""Generic content-page rendering boundary."""
from __future__ import annotations

from typing import Any

_CONTEXT: Any = None


def set_context(context: Any) -> None:
    global _CONTEXT
    _CONTEXT = context


def simple_page(*args, **kwargs):
    from renderer_domains.news import simple_page as render
    return render(*args, **kwargs)


__all__ = ["set_context", "simple_page"]
