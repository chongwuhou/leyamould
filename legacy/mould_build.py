"""Legacy compatibility facade for the LEYA renderer.

The production implementation lives in :mod:`leya_renderer`.  This module is
kept only because historical audits and third-party helpers still import the
old filename.  New production code must import ``leya_renderer`` directly.
"""
from __future__ import annotations

from leya_renderer import *  # noqa: F401,F403
from leya_renderer import __dict__ as _IMPLEMENTATION


def __getattr__(name: str):
    """Forward legacy reads, including private test helpers, to the renderer."""
    try:
        return _IMPLEMENTATION[name]
    except KeyError as exc:
        raise AttributeError(name) from exc


if __name__ == "__main__":
    raise SystemExit("mould_build.py is a legacy import surface; run scripts/release/build_release.py instead")




