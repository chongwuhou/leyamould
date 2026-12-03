"""Canonical public static-page renderer boundary.

This module is intentionally small: implementation lives in the canonical
``renderer_domains.site_pages`` domain. The ``legacy`` tree is compatibility
only and is never part of the production renderer graph.
"""
from __future__ import annotations

from typing import Any

_CONTEXT: Any = None

_NAMES = (
    "home", "catalog_support_sections", "about_page", "capabilities_page",
    "service_page", "contact_page", "faq_page", "samples_page", "video_card",
    "video_page", "catalog_video_section",
)


def set_context(context: Any) -> None:
    global _CONTEXT
    _CONTEXT = context


def _call(name: str, *args, **kwargs):
    from renderer_domains.site_pages import __dict__ as implementation
    return implementation[name](*args, **kwargs)


def __getattr__(name: str):
    if name in _NAMES:
        return lambda *args, **kwargs: _call(name, *args, **kwargs)
    raise AttributeError(name)


__all__ = ["set_context", *_NAMES]
