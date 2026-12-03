"""Canonical News and article renderer boundary."""
from __future__ import annotations
from renderer_domains.news_listing import localized_item_text as _localized_item_text, effective_news_items as _effective_news_items, published_editorial_by_slug as _published_editorial_by_slug, published_editorial_for_slug as _published_editorial_for_slug, news_card as _news_card, news_listing_page as _news_listing_page, _editorial_route as __editorial_route, configure as configure_listing
from renderer_domains.article_page import rich_news_body as _rich_news_body, news_detail_page as _news_detail_page, configure as configure_article
from renderer_domains.generic_page import simple_page as _simple_page, configure as configure_generic

def configure(context):
    configure_listing(context); configure_article(context); configure_generic(context)

def localized_item_text(*args, **kwargs): return _localized_item_text(*args, **kwargs)
def effective_news_items(*args, **kwargs): return _effective_news_items(*args, **kwargs)
def published_editorial_by_slug(*args, **kwargs): return _published_editorial_by_slug(*args, **kwargs)
def published_editorial_for_slug(*args, **kwargs): return _published_editorial_for_slug(*args, **kwargs)
def news_card(*args, **kwargs): return _news_card(*args, **kwargs)
def news_listing_page(*args, **kwargs): return _news_listing_page(*args, **kwargs)
def _editorial_route(*args, **kwargs): return __editorial_route(*args, **kwargs)
def rich_news_body(*args, **kwargs): return _rich_news_body(*args, **kwargs)
def news_detail_page(*args, **kwargs): return _news_detail_page(*args, **kwargs)
def simple_page(*args, **kwargs): return _simple_page(*args, **kwargs)

__all__ = ["localized_item_text","effective_news_items","published_editorial_by_slug","published_editorial_for_slug","news_card","news_listing_page","_editorial_route","rich_news_body","news_detail_page","simple_page","configure"]
