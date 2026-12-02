"""Canonical News and article renderer boundary."""
from __future__ import annotations

from typing import Any


def bind_runtime(namespace: dict[str, Any]) -> None:
    globals().update({key: value for key, value in namespace.items() if key not in _LOCAL_NAMES})


def _call(name: str, *args, **kwargs):
    from leya_renderer_blog import __dict__ as implementation
    return implementation[name](*args, **kwargs)


def localized_item_text(*args, **kwargs): return _call("localized_item_text", *args, **kwargs)
def effective_news_items(*args, **kwargs): return _call("effective_news_items", *args, **kwargs)
def published_editorial_by_slug(*args, **kwargs): return _call("published_editorial_by_slug", *args, **kwargs)
def published_editorial_for_slug(*args, **kwargs): return _call("published_editorial_for_slug", *args, **kwargs)
def news_card(*args, **kwargs): return _call("news_card", *args, **kwargs)
def news_listing_page(*args, **kwargs): return _call("news_listing_page", *args, **kwargs)
def rich_news_body(*args, **kwargs): return _call("rich_news_body", *args, **kwargs)
def news_detail_page(*args, **kwargs): return _call("news_detail_page", *args, **kwargs)


__all__ = [
    "bind_runtime", "localized_item_text", "effective_news_items",
    "published_editorial_by_slug", "published_editorial_for_slug", "news_card",
    "news_listing_page", "rich_news_body", "news_detail_page",
]
_LOCAL_NAMES = frozenset(globals())
