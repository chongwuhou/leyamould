"""Canonical product-family page boundary."""
from __future__ import annotations

from typing import Any


def bind_runtime(namespace: dict[str, Any]) -> None:
    globals().update({key: value for key, value in namespace.items() if key not in _LOCAL_NAMES})


def products_page(*args, **kwargs):
    from leya_renderer_product import products_page as render
    return render(*args, **kwargs)


def cap_product_page(*args, **kwargs):
    from leya_renderer_product import cap_product_page as render
    return render(*args, **kwargs)


__all__ = ["bind_runtime", "products_page", "cap_product_page"]
_LOCAL_NAMES = frozenset(globals())
