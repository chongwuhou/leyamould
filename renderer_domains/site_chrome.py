"""Compatibility import surface for split renderer domains.

Canonical production code imports navigation/media/chrome/cta/seo directly.
"""
from __future__ import annotations
from .compat.site_chrome import *  # noqa: F401,F403
from .compat.site_chrome import __all__
