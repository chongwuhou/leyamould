"""Composition helpers for the public LEYA renderer.

The renderer state module owns the source data. This module owns only the
composition boundary: collecting explicitly exported state values and adding
the already-resolved public operations to one runtime context.
"""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType, ModuleType
from typing import Any, Callable, Iterable, Mapping


@dataclass(frozen=True, slots=True)
class RendererSnapshot:
    """Immutable grouped view of one reviewed renderer snapshot."""

    values: Mapping[str, Any]
    groups: Mapping[str, Mapping[str, Any]]

    def value(self, name: str, default: Any = None) -> Any:
        return self.values.get(name, default)

    def __getattr__(self, name: str) -> Any:
        """Provide read-only attribute access for compatibility callers."""
        try:
            return self.values[name]
        except KeyError as exc:
            raise AttributeError(name) from exc

    def group(self, name: str) -> Mapping[str, Any]:
        return self.groups.get(name, {})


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


_GROUP_FIELDS = {
    "content": {"STATE", "SNAPSHOT", "PAGE_COPY", "BODY_OVERRIDES", "EDITORIAL_DATA", "EDITORIAL_BY_SLUG", "TRANSLATION_OVERRIDES"},
    "brand": {"BRAND_CONFIG", "BRAND_DISPLAY", "BRAND_LEGAL", "CONTACT_CONFIG", "ADDRESS", "EMAIL", "ORIGIN", "WA_URL", "WHATSAPP", "LOGO_SRC", "LOGO_ALT"},
    "catalog": {"CATALOG", "CAP_MOULD_SERIES", "CAP_MOULD_ORDER", "PRODUCT_FAMILIES", "PRODUCT_ROUTE_BY_SLUG", "PRODUCT_SLUG_BY_ROUTE", "MODEL_DATA", "HMOULD_MODELS", "STATIC_HMOULD_MODELS"},
    "locale": {"LOCALES", "TEXT", "COMMON_COPY", "ES_COMMON_COPY", "ES_SHARED_CTA", "SHARED_CTA_COPY", "ES_SEO"},
    "seo": {"PRODUCT_FALLBACK_SEO", "PRODUCT_SEO_OVERRIDES", "PAGE_OVERRIDES", "CANONICAL_ALIASES", "LEGACY_ALIASES", "INDEXING_APPROVED"},
    "chrome": {"NAVIGATION", "BANNER_CONFIG", "TOPBAR_ICONS", "SAMPLE_ITEMS", "SAMPLE_ITEMS_ES", "VIDEO_SEED", "MACHINE_NEWS_ITEMS"},
}


def snapshot_from_state(module: ModuleType, names: Iterable[str] | None = None) -> RendererSnapshot:
    """Create the canonical grouped view without copying a module namespace."""
    values = state_values(module, names)
    groups = {
        group: {name: values[name] for name in fields if name in values}
        for group, fields in _GROUP_FIELDS.items()
    }
    return RendererSnapshot(
        values=MappingProxyType(values),
        groups=MappingProxyType({key: MappingProxyType(value) for key, value in groups.items()}),
    )


def runtime_values(
    state_module: ModuleType,
    operations: Iterable[str],
    resolve_operation: Callable[[str], Any],
) -> dict[str, Any]:
    """Build the explicit values passed to :class:`RenderContext`."""
    values = state_values(state_module)
    values.update({name: resolve_operation(name) for name in operations})
    return values


def assemble_context(
    state_module: ModuleType,
    operations: Iterable[str],
    resolve_operation: Callable[[str], Any],
    *,
    snapshot: RendererSnapshot | None = None,
):
    """Build one immutable RenderContext at the explicit composition boundary.

    State modules remain import-compatible for content tools, while the
    production facade performs runtime composition here instead of recreating
    the values and context protocol itself.
    """
    from leya_runtime_context import RenderContext

    values = runtime_values(state_module, operations, resolve_operation)
    return RenderContext.from_state(values, snapshot=snapshot)


__all__ = ["RendererSnapshot", "exported_names", "runtime_values", "snapshot_from_state", "state_values", "assemble_context"]
