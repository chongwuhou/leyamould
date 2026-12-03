"""Compatibility import for the generated semantic D1 table adapter.

New Python code must import :mod:`d1_tables`. The physical database names stay
unchanged; this file only preserves historical imports.
"""
from __future__ import annotations

from d1_tables import LEGACY_D1_TABLES, TABLES

__all__ = ["TABLES", "LEGACY_D1_TABLES"]
