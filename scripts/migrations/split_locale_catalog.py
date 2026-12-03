#!/usr/bin/env python3
"""Split the reviewed Spanish data catalog without changing its import API."""
from __future__ import annotations

import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "i18n/catalog.py"
TARGET = ROOT / "i18n" / "locale_catalog"
GROUPS = {
    "es_common.py": {"ES_COMMON_COPY", "ES_SHARED_CTA"},
    "es_seo.py": {"ES_SEO"},
    "es_replacements.py": {
        "_MODEL_REPLACEMENTS", "_EDITORIAL_REPLACEMENTS", "_GENERAL_REPLACEMENTS",
        "_UI_REPLACEMENTS", "_MIXED_CLEANUP_REPLACEMENTS",
    },
}


def main() -> None:
    source = SOURCE.read_text(encoding="utf-8")
    tree = ast.parse(source)
    lines = source.splitlines(keepends=True)
    nodes = {
        node.targets[0].id: node
        for node in tree.body
        if isinstance(node, ast.Assign)
        and len(node.targets) == 1
        and isinstance(node.targets[0], ast.Name)
    }
    all_names = set().union(*GROUPS.values())
    missing = all_names - set(nodes)
    if missing:
        raise SystemExit(f"Missing catalog fields: {sorted(missing)}")
    TARGET.mkdir(parents=True, exist_ok=True)
    (TARGET / "__init__.py").write_text(
        '"""Locale data packages; transformation logic stays in the i18n package."""\n',
        encoding="utf-8",
    )
    for filename, names in GROUPS.items():
        chunks = [
            '"""Reviewed Spanish locale data; no rendering or transformation logic."""\n',
            "from __future__ import annotations\n\n",
        ]
        for name in sorted(names, key=lambda item: nodes[item].lineno):
            node = nodes[name]
            chunks.append("".join(lines[node.lineno - 1 : node.end_lineno]))
            chunks.append("\n\n")
        (TARGET / filename).write_text("".join(chunks), encoding="utf-8")
    facade = '''"""Compatibility exports for the reviewed Spanish locale catalog.

Data is grouped under ``i18n/locale_catalog`` by responsibility.  This module
keeps existing imports stable; translation and HTML protection remain in
the canonical ``i18n`` package.
"""
from i18n.locale_catalog.es_common import ES_COMMON_COPY, ES_SHARED_CTA
from i18n.locale_catalog.es_seo import ES_SEO
from i18n.locale_catalog.es_replacements import (
    _MODEL_REPLACEMENTS,
    _EDITORIAL_REPLACEMENTS,
    _GENERAL_REPLACEMENTS,
    _UI_REPLACEMENTS,
    _MIXED_CLEANUP_REPLACEMENTS,
)

__all__ = [
    "ES_COMMON_COPY", "ES_SHARED_CTA", "ES_SEO",
    "_MODEL_REPLACEMENTS", "_EDITORIAL_REPLACEMENTS", "_GENERAL_REPLACEMENTS",
    "_UI_REPLACEMENTS", "_MIXED_CLEANUP_REPLACEMENTS",
]
'''
    SOURCE.write_text(facade, encoding="utf-8")
    print(f"LOCALE_CATALOG_SPLIT_OK modules={len(GROUPS)}")


if __name__ == "__main__":
    main()


