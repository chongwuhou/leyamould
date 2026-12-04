"""Canonical renderer operation model.

The production facade keeps the operation registry explicit, but the value
object itself lives here so ``leya_renderer.py`` remains a composition root.
``leya_renderer_api.py`` re-exports this type for historical imports.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable


@dataclass(frozen=True, slots=True)
class RendererOperation:
    """One named renderer operation resolved to a canonical callable."""

    domain: str
    function: Callable[..., Any]


__all__ = ["RendererOperation"]
