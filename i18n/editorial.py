"""Spanish editorial-copy transformation."""
from __future__ import annotations

import copy
from typing import Any

from i18n.ui import spanish_ui_text


def spanish_editorial_copy(value: Any) -> Any:
    def clean(node: Any, active: bool = False) -> Any:
        if isinstance(node, str):
            return spanish_ui_text(node) if active else node
        if isinstance(node, list):
            return [clean(item, active) for item in node]
        if isinstance(node, dict):
            result = {}
            for key, item in node.items():
                result[key] = clean(item, active or key == "es" or key == "evidenceSources")
            return result
        return copy.deepcopy(node)
    return clean(value)


__all__ = ["spanish_editorial_copy"]

