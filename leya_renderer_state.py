"""State and source-boundary ownership for renderer subdomains.

The implementation remains reachable through the compatibility shared facade,
but all new code should use this semantic boundary for policy/state concerns.
"""
from __future__ import annotations

from typing import Any


def bind_runtime(namespace: dict[str, Any]) -> None:
    """Bind an immutable renderer snapshot for compatibility callers."""
    globals().update({key: value for key, value in namespace.items() if key not in _LOCAL_NAMES})


def content_policy():
    """Return the active ContentSourcePolicy supplied by the build context."""
    return CONTENT_POLICY


__all__ = ["bind_runtime", "content_policy"]
_LOCAL_NAMES = frozenset(globals())
