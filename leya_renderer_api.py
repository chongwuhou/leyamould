"""Explicit renderer API boundary.

The historical ``leya_renderer`` module remains the build entry point.  This
module owns the public dispatch contract so callers do not need to know about
the renderer's implementation modules or their runtime binding details.
"""
from __future__ import annotations

from typing import Any

from renderer_operations import RendererOperation

class RendererAPI:
    """Dispatch public page operations through a bound runtime context."""

    def __init__(self, context: Any, domains: dict[str, Any]):
        self.context = context
        self.domains = domains

    def call(self, operation: RendererOperation, *args, **kwargs):
        if not isinstance(operation, RendererOperation):
            raise TypeError("renderer calls must use a RendererOperation")
        return operation.function(*args, **kwargs)


__all__ = ["RendererAPI", "RendererOperation"]

