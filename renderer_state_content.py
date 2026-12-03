"""Compatibility facade for the canonical structured-page content domain.

The implementation lives in :mod:`renderer_state_content_snapshot`; this
module remains only so older local tooling can import the historical name.
"""
from renderer_state_content_snapshot import *  # noqa: F401,F403
from renderer_state_content_snapshot import __all__


