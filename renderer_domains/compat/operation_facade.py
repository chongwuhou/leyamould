"""Compatibility operation-call adapters for the public renderer facade.

The canonical domains own page logic. This module owns the historical operation
table and turns each compatibility operation into a callable that initializes
one explicit renderer context before dispatch.
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

from renderer_operations import RendererOperation
from renderer_domains.compat.operation_registry import build_operation_registry


def build_operation_callers(
    ensure_context: Callable[[], Any],
) -> tuple[dict[str, RendererOperation], Callable[[str], Callable[..., Any]]]:
    """Build the legacy registry and its lazy context-bound call adapters.

    Keeping this table outside leya_renderer.py makes the production
    facade’s stable API obvious while preserving every historical operation
    name used by the release builder and compatibility imports.
    """
    registry = build_operation_registry()

    def operation_callable(name: str) -> Callable[..., Any]:
        operation = registry[name]

        def call(*args: Any, **kwargs: Any) -> Any:
            ensure_context()
            return operation.function(*args, **kwargs)

        call.__name__ = name
        call.__qualname__ = name
        return call

    return registry, operation_callable


__all__ = ["build_operation_callers"]
