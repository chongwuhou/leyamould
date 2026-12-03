"""Explicit renderer API boundary.

The historical ``leya_renderer`` module remains the build entry point.  This
module owns the public dispatch contract so callers do not need to know about
the renderer's implementation modules or their runtime binding details.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable


@dataclass(frozen=True, slots=True)
class RendererOperation:
    """A named renderer operation with its callable resolved at import time.

    Keeping the callable here makes the public facade an explicit export table;
    callers no longer need to understand a second string-to-string dispatch
    protocol just to find the implementation function.
    """

    domain: str
    function: Callable[..., Any]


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

