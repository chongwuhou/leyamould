"""Compatibility facade for the canonical release renderer."""
from __future__ import annotations
from .release_renderer import generate, configure
from .release_helpers import write, add_alias_page, normalize_article_links
__all__ = ["generate", "configure", "write", "add_alias_page", "normalize_article_links"]
