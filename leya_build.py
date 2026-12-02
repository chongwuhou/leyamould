"""Canonical LEYA MOULD source-build entry point.

The rendering implementation remains in :mod:`mould_build`; this small module
gives the release pipeline one unambiguous LEYA entry point. ``build.py`` is
kept only for legacy test/helper imports.
"""
from __future__ import annotations

from mould_build import CATALOG, generate, render_template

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
