"""Compatibility import for the canonical snapshot-loader domain.

New renderer code imports :mod:`renderer_state_snapshot_loader`.  This small
facade keeps historical local tooling imports working without retaining a
second snapshot implementation.
"""
from renderer_state_snapshot_loader import *  # noqa: F401,F403
from renderer_state_snapshot_loader import __all__


