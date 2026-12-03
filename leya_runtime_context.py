"""Explicit runtime context for the LEYA renderer domains.

The production facade creates one immutable context per build. Every renderer
module receives that object through the explicit ``set_context`` boundary.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping
from content_source_policy import ContentSourcePolicy


@dataclass(frozen=True)
class RuntimeContext:
    """Immutable view of values shared by renderer domain modules."""

    namespace: Mapping[str, Any]
    root: Any = None
    origin: str = ""
    output: Any = None
    policy: ContentSourcePolicy | None = None

    @property
    def strict_d1(self) -> bool:
        """Compatibility view; policy is the single source of truth."""
        return bool(self.policy and self.policy.strict_d1)

    def get(self, name: str, default: Any = None) -> Any:
        return self.namespace.get(name, default)

    @classmethod
    def from_namespace(cls, namespace: Mapping[str, Any]) -> "RuntimeContext":
        values = dict(namespace)
        configured = values.get("CONTENT_POLICY")
        policy = configured if isinstance(configured, ContentSourcePolicy) else ContentSourcePolicy.from_environment()
        values["CONTENT_POLICY"] = policy
        return cls(
            namespace=values,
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


# New code may use the semantic name; the historical name remains stable for
# the release builder and compatibility tests.
RenderContext = RuntimeContext

__all__ = ["RenderContext", "RuntimeContext"]
