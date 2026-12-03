"""Canonical product-family page boundary."""
from __future__ import annotations
from renderer_domains.catalog_page import products_page as _products_page, cap_product_page as _cap_product_page, configure

def products_page(*args, **kwargs):
    return _products_page(*args, **kwargs)

def cap_product_page(*args, **kwargs):
    return _cap_product_page(*args, **kwargs)

__all__ = ["products_page", "cap_product_page", "configure"]
