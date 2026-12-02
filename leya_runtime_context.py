"""Explicit runtime context for the LEYA renderer domains.

The renderer keeps a compatibility import surface in ``leya_renderer.py``.
Historically each facade call copied the complete module namespace into every
domain module. This object is the single lazy boundary: it snapshots the
renderer namespace once and binds each domain once for the build.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping


@dataclass(frozen=True)
class RuntimeContext:
    """Immutable view of values shared by renderer domain modules."""

    namespace: Mapping[str, Any]
    root: Any = None
    origin: str = ""
    strict_d1: bool = False
    output: Any = None

    @classmethod
    def from_namespace(cls, namespace: Mapping[str, Any]) -> "RuntimeContext":
        values = dict(namespace)
        return cls(
            namespace=values,
            root=values.get("ROOT"),
            origin=str(values.get("ORIGIN") or ""),
            strict_d1=bool(values.get("STRICT_D1")),
            output=values.get("OUTPUT"),
        )

    def bind(self, *modules: Any) -> None:
        """Bind the snapshot to each compatibility domain exactly once."""
        for module in modules:
            binder = getattr(module, "bind_runtime", None)
            if callable(binder):
                binder(self.namespace)


__all__ = ["RuntimeContext"]

