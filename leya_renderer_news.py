"""Canonical News and article renderer boundary."""
from __future__ import annotations
from renderer_domains.news_listing import localized_item_text, effective_news_items, published_editorial_by_slug, published_editorial_for_slug, news_card, news_listing_page, _editorial_route, configure as configure_listing
from renderer_domains.article_page import rich_news_body, news_detail_page, configure as configure_article
from renderer_domains.generic_page import simple_page, configure as configure_generic
def configure(context):
    configure_listing(context); configure_article(context); configure_generic(context)
__all__ = ["localized_item_text","effective_news_items","published_editorial_by_slug","published_editorial_for_slug","news_card","news_listing_page","_editorial_route","rich_news_body","news_detail_page","simple_page","configure"]
