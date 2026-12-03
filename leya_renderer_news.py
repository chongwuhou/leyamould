"""Canonical News and article renderer boundary."""
from __future__ import annotations

from typing import Any

_CONTEXT: Any = None


def set_context(context: Any) -> None:
    global _CONTEXT
    _CONTEXT = context


def _call(name: str, *args, **kwargs):
    from renderer_domains.news import __dict__ as implementation
    return implementation[name](*args, **kwargs)


def localized_item_text(*args, **kwargs): return _call("localized_item_text", *args, **kwargs)
def effective_news_items(*args, **kwargs): return _call("effective_news_items", *args, **kwargs)
def published_editorial_by_slug(*args, **kwargs): return _call("published_editorial_by_slug", *args, **kwargs)
def published_editorial_for_slug(*args, **kwargs): return _call("published_editorial_for_slug", *args, **kwargs)
def news_card(*args, **kwargs): return _call("news_card", *args, **kwargs)
def news_listing_page(*args, **kwargs): return _call("news_listing_page", *args, **kwargs)
def _editorial_route(*args, **kwargs): return _call("_editorial_route", *args, **kwargs)
def rich_news_body(*args, **kwargs): return _call("rich_news_body", *args, **kwargs)
def news_detail_page(*args, **kwargs): return _call("news_detail_page", *args, **kwargs)


__all__ = [
    "set_context", "localized_item_text", "effective_news_items",
    "published_editorial_by_slug", "published_editorial_for_slug", "news_card",
    "news_listing_page", "rich_news_body", "news_detail_page",
]

