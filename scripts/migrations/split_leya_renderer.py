#!/usr/bin/env python3
"""One-time mechanical split of the LEYA renderer into domain modules.

The renderer keeps its public import surface in ``leya_renderer.py``.  The
domain functions are moved verbatim and receive one immutable runtime context
per build; this preserves the long-standing test/CMS override contract while
removing the 2,600-line implementation from a single file.  Run once from
the repository root, then use the normal architecture and clean-build gates.
"""
from __future__ import annotations

import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "leya_renderer.py"
MODULES = {
    "shared": ROOT / "leya_renderer_shared.py",
    "product": ROOT / "leya_renderer_product.py",
    "blog": ROOT / "leya_renderer_blog.py",
    "release": ROOT / "leya_renderer_release.py",
}

GROUPS = {
    "shared": {
        "navigation_label", "product_navigation_items", "localized_override",
        "product_slug_for_route", "page_override_for", "effective_robots",
        "sitemap_enabled", "canonical_route_from_localized", "effective_banners",
        "esc", "text", "data", "route_for", "local_link", "localized_href",
        "catalog_text", "image", "seo_page_title", "render_template",
        "spanish_sample_items", "editorial_news_items", "header", "footer",
        "_product_item_for_route", "_product_image_url", "_absolute_social_image",
        "_product_faq_pairs", "_json_ld", "head", "rail", "shell", "intro",
        "section_heading", "cap_series_card", "shared_cta", "_review_rows",
    },
    "product": {
        "home", "catalog_support_sections", "products_page", "cap_product_page",
        "about_page", "capabilities_page", "service_page", "contact_page",
        "faq_page", "samples_page", "video_card", "video_page",
        "catalog_video_section",
    },
    "blog": {
        "localized_item_text", "effective_news_items", "published_editorial_by_slug",
        "published_editorial_for_slug", "news_card", "news_listing_page",
        "_editorial_route", "rich_news_body", "news_detail_page", "simple_page",
    },
    "release": {"write", "add_alias_page", "generate"},
}


def _function_nodes(source: str) -> dict[str, ast.FunctionDef | ast.AsyncFunctionDef]:
    tree = ast.parse(source)
    return {
        node.name: node
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


def _module_header(name: str) -> str:
    return f'''"""LEYA renderer {name} domain.

This module owns render-time functions only.  It never reads D1/R2 directly;
the canonical facade binds the current D1 snapshot and owner overrides before
each call.  The binding keeps the historical import surface compatible while
allowing the domain to be tested and maintained independently.
"""
from __future__ import annotations

import html
import json
import os
import re
from pathlib import Path

'''


def _render_module(name: str, functions: list[str], nodes: dict, lines: list[str]) -> str:
    chunks = [_module_header(name)]
    for function_name in functions:
        node = nodes[function_name]
        chunks.append("".join(lines[node.lineno - 1 : node.end_lineno]))
        chunks.append("\n\n")
    chunks.append('''\n_LOCAL_NAMES = frozenset(globals())\n\ndef bind_runtime(namespace: dict) -> None:\n    """Bind facade state without replacing this module's own functions."""\n    for key, value in namespace.items():\n        if key.startswith("__") or key in _LOCAL_NAMES:\n            continue\n        globals()[key] = value\n''')
    return "".join(chunks)


def _wrapper_block(assignments: dict[str, str]) -> str:
    lines = [
        "\n# Domain facades: public imports remain stable; implementations live in modules.",
        "def _dispatch(module, name: str, *args, **kwargs):",
        "    _ensure_runtime_context()",
        "    return getattr(module, name)(*args, **kwargs)",
        "",
    ]
    for function_name, module_name in assignments.items():
        lines.extend([
            f"def {function_name}(*args, **kwargs):",
            f"    return _dispatch(_renderer_{module_name}, {function_name!r}, *args, **kwargs)",
            "",
        ])
    return "\n".join(lines) + "\n"


def main() -> None:
    source = SOURCE.read_text(encoding="utf-8")
    if "# Domain facades: public imports remain stable" in source:
        raise SystemExit("leya_renderer.py is already split; refusing a second rewrite")
    lines = source.splitlines(keepends=True)
    nodes = _function_nodes(source)
    owners: dict[str, str] = {}
    for module_name, names in GROUPS.items():
        for name in names:
            if name not in nodes:
                raise SystemExit(f"missing expected function: {name}")
            if name in owners:
                raise SystemExit(f"function assigned twice: {name}")
            owners[name] = module_name

    for module_name, target in MODULES.items():
        functions = sorted(GROUPS[module_name], key=lambda name: nodes[name].lineno)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(_render_module(module_name, functions, nodes, lines), encoding="utf-8")

    first_line = min(nodes[name].lineno for name in owners) - 1
    spans = {(nodes[name].lineno - 1, nodes[name].end_lineno) for name in owners}
    imports = (
        "import leya_renderer_shared as _renderer_shared\n"
        "import leya_renderer_product as _renderer_product\n"
        "import leya_renderer_blog as _renderer_blog\n"
        "import leya_renderer_release as _renderer_release\n"
    )
    facade_lines: list[str] = []
    import_inserted = False
    wrappers = _wrapper_block({name: owners[name] for name in sorted(owners, key=lambda n: nodes[n].lineno)})
    for index, line in enumerate(lines):
        if index == first_line:
            facade_lines.append(wrappers)
        if any(start <= index < end for start, end in spans):
            continue
        if not import_inserted and line.startswith("from mould_static_catalog import"):
            facade_lines.append(imports)
            import_inserted = True
        facade_lines.append(line)
    SOURCE.write_text("".join(facade_lines), encoding="utf-8")


if __name__ == "__main__":
    main()
