"""Single policy object for renderer content ownership.

Production pages must be sourced from the validated D1 snapshot.  A clean
checkout may use repository fixtures for preview/build diagnostics, but that
fallback is never allowed when ``LEYA_REQUIRE_D1_SNAPSHOT`` is enabled.
Keeping this decision in one object prevents individual renderers from
silently inventing their own fallback rules.
"""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class ContentSourcePolicy:
    """Immutable content-source decision shared by every renderer domain."""

    strict_d1: bool = False

    @classmethod
    def from_environment(cls) -> "ContentSourcePolicy":
        value = os.environ.get("LEYA_REQUIRE_D1_SNAPSHOT", "")
        return cls(value.strip().lower() in {"1", "true", "yes"})

    @property
    def allow_repository_fallback(self) -> bool:
        return not self.strict_d1

    @property
    def require_published_snapshot(self) -> bool:
        return self.strict_d1

    def choose(self, published, fallback):
        """Return the published value when present, otherwise policy fallback."""
        if published not in (None, "", [], {}):
            return published
        return fallback if self.allow_repository_fallback else type(fallback)()


__all__ = ["ContentSourcePolicy"]
