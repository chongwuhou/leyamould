"""Explicit runtime context for the LEYA renderer domains.

The production facade creates one immutable context per build. Every renderer
module receives that object through the explicit ``set_context`` boundary.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping
from content_source_policy import ContentSourcePolicy


@dataclass(frozen=True, slots=True)
class RendererStateView:
    """Read-only attribute view used at the renderer binding boundary."""

    _values: Mapping[str, Any]

    def __getattr__(self, name: str) -> Any:
        try:
            return self._values[name]
        except KeyError as exc:
            raise AttributeError(name) from exc


@dataclass(frozen=True, slots=True)
class RenderContext:
    """Explicit immutable context passed to every renderer domain."""

    state: RendererStateView
    root: Any = None
    origin: str = ""
    output: Any = None
    policy: ContentSourcePolicy | None = None

    @classmethod
    def from_state(cls, values: Mapping[str, Any]) -> "RenderContext":
        values = dict(values)
        configured = values.get("CONTENT_POLICY")
        policy = configured if isinstance(configured, ContentSourcePolicy) else ContentSourcePolicy.from_environment()
        values["CONTENT_POLICY"] = policy
        return cls(
            state=RendererStateView(values),
            root=values.get("ROOT"),
            origin=str(values.get("ORIGIN") or ""),
            output=values.get("OUTPUT"),
            policy=policy,
        )

    def bind(self, *modules: Any) -> None:
        """Bind the snapshot to each compatibility domain exactly once."""
        for module in modules:
            binder = getattr(module, "set_context", None)
            if not callable(binder):
                raise TypeError(f"renderer module {module.__name__} has no set_context boundary")
            binder(self)


# Historical name remains stable for the release builder and compatibility
# tests; new code should use the semantic RenderContext name.
RuntimeContext = RenderContext

__all__ = ["RenderContext", "RuntimeContext", "RendererStateView"]

