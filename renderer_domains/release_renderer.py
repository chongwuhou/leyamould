"""Stable compatibility facade for release route generation.

Canonical route/page generation lives in :mod:`release_routes`. I/O helpers
and sitemap/manifest output remain independently named modules.
"""
from __future__ import annotations

from .release_routes import configure, generate
from .release_helpers import add_alias_page, normalize_article_links, write
from .release_manifest import ReleaseManifestContext, write_release_artifacts

__all__ = [
    "generate",
    "configure",
    "write",
    "add_alias_page",
    "normalize_article_links",
    "ReleaseManifestContext",
    "write_release_artifacts",
]
