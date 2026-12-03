"""Composition helpers for the public LEYA renderer.

The renderer state module owns the source data. This module owns only the
composition boundary: collecting explicitly exported state values and adding
the already-resolved public operations to one runtime context.
"""
from __future__ import annotations

from types import ModuleType
from typing import Any, Callable, Iterable


def exported_names(module: ModuleType) -> tuple[str, ...]:
    """Return the module's declared public names in declaration order."""
    names = getattr(module, "__all__", ())
    if not isinstance(names, (tuple, list)):
        raise TypeError(f"{module.__name__}.__all__ must be a tuple or list")
    result = tuple(dict.fromkeys(str(name) for name in names if str(name).strip()))
    if not result:
        raise ValueError(f"{module.__name__} must declare a non-empty __all__")
    return result


def state_values(module: ModuleType, names: Iterable[str] | None = None) -> dict[str, Any]:
    """Collect declared state values without copying a module namespace."""
    allowed = tuple(names) if names is not None else exported_names(module)
    return {name: getattr(module, name) for name in allowed if hasattr(module, name)}


def runtime_values(
    state_module: ModuleType,
    operations: Iterable[str],
    resolve_operation: Callable[[str], Any],
) -> dict[str, Any]:
    """Build the explicit values passed to :class:`RenderContext`."""
    values = state_values(state_module)
    values.update({name: resolve_operation(name) for name in operations})
    return values


__all__ = ["exported_names", "runtime_values", "state_values"]
