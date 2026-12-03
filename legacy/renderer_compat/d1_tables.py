"""Historical D1 table alias.

The public adapter is semantic TABLES. This module is retained only for
old migration scripts and is not part of the production import graph.
"""
from d1_tables import TABLES
LEGACY_D1_TABLES = TABLES
__all__ = ["LEGACY_D1_TABLES", "TABLES"]
