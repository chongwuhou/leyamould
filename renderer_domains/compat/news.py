"""Compatibility domain surface kept outside the canonical renderer graph.
"""
from __future__ import annotations
from .. import news_listing as _listing
from .. import article_page as _article
from .. import generic_page as _generic
from ..news_listing import localized_item_text, effective_news_items, published_editorial_by_slug, published_editorial_for_slug, news_card, news_listing_page, _editorial_route
from ..article_page import rich_news_body, news_detail_page
from ..generic_page import simple_page


def bind(context) -> None:
    _listing.bind(context)
    _article.bind(context)
    _generic.bind(context)

__all__ = ["localized_item_text", "effective_news_items", "published_editorial_by_slug", "published_editorial_for_slug", "news_card", "news_listing_page", "_editorial_route", "rich_news_body", "news_detail_page", "simple_page", "bind"]



