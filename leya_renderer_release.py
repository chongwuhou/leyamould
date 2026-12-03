"""Release/output boundary for the LEYA renderer.

The implementation lives in the canonical ``renderer_domains.release``
domain; this module exposes only the three stable release operations used by
the build.
"""
from __future__ import annotations

from renderer_domains import release as _implementation


def write(*args, **kwargs):
    return _implementation.write(*args, **kwargs)


def add_alias_page(*args, **kwargs):
    return _implementation.add_alias_page(*args, **kwargs)


def generate(*args, **kwargs):
    return _implementation.generate(*args, **kwargs)


__all__ = ["write", "add_alias_page", "generate"]
