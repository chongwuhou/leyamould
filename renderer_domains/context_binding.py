"""Typed dependency hand-off for renderer domains.

The production composition root passes a named, immutable binding to each
canonical domain. The binding layer never scans module namespaces or copies
arbitrary globals.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from leya_runtime_context import RenderContext, RendererStateView


@dataclass(frozen=True, slots=True)
class DomainBindings:
    """Read-only state view shared by one renderer build."""

    state: RendererStateView

    def __getattr__(self, name: str) -> Any:
        return getattr(self.state, name)


@dataclass(frozen=True, slots=True)
class DomainBinding:
    """One named canonical-domain bind entry registered by the composition root."""

    name: str
    bind: Callable[[RenderContext], None]

    def apply(self, context: RenderContext) -> None:
        if not callable(self.bind):
            raise TypeError(f"renderer domain {self.name!r} has no bind callable")
        self.bind(context)


def bind_context(context: RenderContext | DomainBindings) -> DomainBindings:
    """Validate or reuse explicit bindings; never mutate a module namespace."""
    if isinstance(context, DomainBindings):
        return context
    if not isinstance(context, RenderContext):
        raise TypeError("renderer domains require a RenderContext")
    return DomainBindings(context.state)


def bind_domains(context: RenderContext, *bindings: DomainBinding) -> None:
    """Apply the explicit canonical-domain binding list once per build."""
    if not isinstance(context, RenderContext):
        raise TypeError("renderer domains require a RenderContext")
    if not bindings:
        raise ValueError("at least one renderer domain binding is required")
    names: set[str] = set()
    for binding in bindings:
        if not isinstance(binding, DomainBinding):
            raise TypeError("renderer domains must be passed as DomainBinding values")
        if not binding.name or binding.name in names:
            raise ValueError(f"duplicate or empty renderer domain binding: {binding.name!r}")
        names.add(binding.name)
        binding.apply(context)


__all__ = ["DomainBinding", "DomainBindings", "bind_context", "bind_domains"]
