"""Typed dependency hand-off for renderer domains.

The old implementation accepted a module namespace mapping and copied
state values into it.  That made the true dependency surface invisible and
allowed unrelated names to leak between domains.  Domains now ask for a
read-only state view and assign only their declared dependencies explicitly.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from leya_runtime_context import RenderContext, RendererStateView

@dataclass(frozen=True, slots=True)
class DomainBindings:
    """Read-only state view used by one renderer domain."""

    state: RendererStateView

    def __getattr__(self, name: str) -> Any:
        return getattr(self.state, name)


def bind_context(context: RenderContext) -> DomainBindings:
    """Validate and return explicit bindings; never mutate a module namespace."""
    if not isinstance(context, RenderContext):
        raise TypeError("renderer domains require a RenderContext")
    return DomainBindings(context.state)


def bind_domains(context: RenderContext, *modules: Any) -> None:
    """Configure the canonical domains at one explicit compatibility boundary.

    Domain modules still expose ``configure`` for legacy call sites, but the
    production renderer calls this function once per build. Keeping the
    dispatch here makes the compatibility boundary discoverable and prevents
    the context object from reaching into arbitrary module namespaces.
    """
    if not isinstance(context, RenderContext):
        raise TypeError("renderer domains require a RenderContext")
    if not modules:
        raise ValueError("at least one renderer domain is required")
    for module in modules:
        binder = getattr(module, "configure", None)
        if not callable(binder):
            raise TypeError(f"renderer module {module.__name__} has no configure boundary")
        binder(context)


__all__ = ["DomainBindings", "bind_context", "bind_domains"]



