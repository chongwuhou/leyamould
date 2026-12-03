"""Explicit runtime context for the LEYA renderer domains.

The production facade creates one immutable context per build. Every renderer domain receives that object through the central
``renderer_domains.context_binding.bind_domains`` boundary.
"""
from __future__ import annotations

from dataclasses import dataclass, field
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
    snapshot: Any = None
    catalog: Mapping[str, Any] = field(default_factory=dict)
    locale: Mapping[str, Any] = field(default_factory=dict)
    brand: Mapping[str, Any] = field(default_factory=dict)
    seo: Mapping[str, Any] = field(default_factory=dict)
    content: Mapping[str, Any] = field(default_factory=dict)
    chrome: Mapping[str, Any] = field(default_factory=dict)
    root: Any = None
    origin: str = ""
    output: Any = None
    policy: ContentSourcePolicy | None = None

    @classmethod
    def from_state(cls, values: Mapping[str, Any], *, snapshot: Any = None) -> "RenderContext":
        values = dict(values)
        configured = values.get("CONTENT_POLICY")
        policy = configured if isinstance(configured, ContentSourcePolicy) else ContentSourcePolicy.from_environment()
        values["CONTENT_POLICY"] = policy
        groups = getattr(snapshot, "groups", {}) if snapshot is not None else {}
        return cls(
            state=RendererStateView(values),
            snapshot=snapshot,
            catalog=groups.get("catalog", {}),
            locale=groups.get("locale", {}),
            brand=groups.get("brand", {}),
            seo=groups.get("seo", {}),
            content=groups.get("content", {}),
            chrome=groups.get("chrome", {}),
            root=values.get("ROOT"),
            origin=str(values.get("ORIGIN") or ""),
            output=values.get("OUTPUT"),
            policy=policy,
        )

    def group(self, name: str) -> Mapping[str, Any]:
        """Return one named immutable snapshot group for new domain code."""
        return getattr(self, name, {}) if name in {"catalog", "locale", "brand", "seo", "content", "chrome"} else {}


# Historical name remains stable for the release builder and compatibility
# tests; new code should use the semantic RenderContext name. Domain binding is
# intentionally kept outside this value object.
RuntimeContext = RenderContext

__all__ = ["RenderContext", "RuntimeContext", "RendererStateView"]

