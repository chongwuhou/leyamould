"""Canonical public static-page renderer boundary.

This module is intentionally small: the legacy product facade remains a
compatibility implementation while callers migrate to semantic page names.
"""
from __future__ import annotations

from typing import Any

_NAMES = (
    "home", "catalog_support_sections", "about_page", "capabilities_page",
    "service_page", "contact_page", "faq_page", "samples_page", "video_card",
    "video_page", "catalog_video_section",
)


def bind_runtime(namespace: dict[str, Any]) -> None:
    globals().update({key: value for key, value in namespace.items() if key not in _LOCAL_NAMES})


def _call(name: str, *args, **kwargs):
    from leya_renderer_product import __dict__ as implementation
    return implementation[name](*args, **kwargs)


def __getattr__(name: str):
    if name in _NAMES:
        return lambda *args, **kwargs: _call(name, *args, **kwargs)
    raise AttributeError(name)


__all__ = ["bind_runtime", *_NAMES]
_LOCAL_NAMES = frozenset(set(globals()) | set(_NAMES))
