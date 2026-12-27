"""Spanish editorial-copy transformation."""
from __future__ import annotations

import copy
from typing import Any

from i18n.ui import spanish_ui_text
from i18n.article_fields import section_heading


def spanish_editorial_copy(value: Any, native=None) -> Any:
    native = native or {}
    def clean(node: Any, active: bool = False, path: tuple = ()) -> Any:
        if isinstance(node, str):
            return spanish_ui_text(node) if active and node not in native.get(path[0], ()) else node
        if isinstance(node, list):
            return [clean(item, active, path) for item in node]
        if isinstance(node, dict):
            result = {}
            for key, item in node.items():
                if key in {"evidenceSources", "imageDisclosure"}:
                    result[key] = copy.deepcopy(item)  # reviewed bilingual citations and legal image provenance are opaque
                elif key == "heading" and path == ("sections", "es") and isinstance(item, str):
                    result[key] = item if item in native.get("sections", ()) else section_heading(item)
                else:
                    result[key] = clean(item, active or key == "es", path + (key,))
            return result
        return copy.deepcopy(node)
    return clean(value)


__all__ = ["spanish_editorial_copy"]

