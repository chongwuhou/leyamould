"""Typed dependency hand-off for renderer domains.

The old implementation accepted a module namespace mapping and copied
state values into it. That made the true dependency surface invisible and
allowed unrelated names to leak between domains. Domains now receive one
explicit, named binding from the renderer composition root.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from leya_runtime_context import RenderContext, RendererStateView


@dataclass(frozen=True, slots=True)
class DomainBindings:
    """Read-only state view used by one renderer domain."""

    state: RendererStateView

    def __getattr__(self, name: str) -> Any:
        return getattr(self.state, name)


@dataclass(frozen=True, slots=True)
class DomainBinding:
    """One named canonical-domain configure boundary.

    Keeping the callable in this value makes the production dependency graph
    explicit at the composition root. The binding layer never scans a module
    namespace or guesses which attribute is a runtime entry point.
    """

    name: str
    configure: Callable[[RenderContext], None]

    def apply(self, context: RenderContext) -> None:
        if not callable(self.configure):
            raise TypeError(f"renderer domain {self.name!r} has no configure callable")
        self.configure(context)


def bind_context(context: RenderContext) -> DomainBindings:
    """Validate and return explicit bindings; never mutate a module namespace."""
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
