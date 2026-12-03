"""Explicit renderer API boundary.

The historical ``leya_renderer`` module remains the build entry point.  This
module owns the public dispatch contract so callers do not need to know about
the renderer's implementation modules or their runtime binding details.
"""
from __future__ import annotations

from typing import Any


class RendererAPI:
    """Dispatch public page operations through a bound runtime context."""

    def __init__(self, context: Any, domains: dict[str, Any]):
        self.context = context
        self.domains = domains

    def call(self, domain: str, name: str, *args, **kwargs):
        module = self.domains[domain]
        return getattr(module, name)(*args, **kwargs)


__all__ = ["RendererAPI"]
