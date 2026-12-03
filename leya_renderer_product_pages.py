"""Canonical product-family page boundary."""
from __future__ import annotations

from typing import Any

_CONTEXT: Any = None


def set_context(context: Any) -> None:
    global _CONTEXT
    _CONTEXT = context


def products_page(*args, **kwargs):
    from renderer_domains.site_pages import products_page as render
    return render(*args, **kwargs)


def cap_product_page(*args, **kwargs):
    from renderer_domains.site_pages import cap_product_page as render
    return render(*args, **kwargs)


__all__ = ["set_context", "products_page", "cap_product_page"]
