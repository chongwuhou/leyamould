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


__all__ = ["DomainBindings", "bind_context"]



