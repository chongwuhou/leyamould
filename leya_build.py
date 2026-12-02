"""Canonical LEYA MOULD source-build entry point.

The renderer boundary is :mod:`leya_renderer`; the old ``mould_build`` name is
kept only as a compatibility facade for historical helpers.
"""
from __future__ import annotations

from leya_renderer import CATALOG, generate, render_template

__all__ = ["CATALOG", "generate", "render_template"]


if __name__ == "__main__":
    result = generate()
    print(
        "LEYA_MOULD_SOURCE_BUILD_OK",
        "HTML_FILES",
        len(result["routes"]),
        "LOCALES",
        ",".join(row["code"] for row in result["locales"]),
    )
