"""Spanish product/model transformations."""
from __future__ import annotations

import re
from typing import Any

from i18n._glossary import _EDITORIAL_REPLACEMENTS, _GENERAL_REPLACEMENTS, _MIXED_CLEANUP_REPLACEMENTS, _MODEL_REPLACEMENTS, replace


def spanish_model_text(value: Any) -> str:
    text = re.sub(r"[-_]+", " ", str(value or "").strip())
    return re.sub(r"\s+", " ", replace(text, _MODEL_REPLACEMENTS)).strip()


def spanish_model_description(value: Any) -> str:
    text = str(value or "").strip()
    if not text:
        return "Referencia de catálogo HMould. La configuración final de cavidades, el acero, la interfaz de máquina y la evidencia de producción se confirman durante la revisión del proyecto de LEYA MOULD."
    value = replace(text, _MIXED_CLEANUP_REPLACEMENTS)
    value = replace(value, (("HMould catalogue model reference", "Referencia de catálogo de HMould"), ("Final cavity plan", "La configuración final de cavidades"), ("steel", "el acero"), ("machine interface", "la interfaz de máquina"), ("production evidence", "la evidencia de producción"), ("are confirmed during LEYA MOULD project review", "se confirman durante la revisión del proyecto de LEYA MOULD")) + _EDITORIAL_REPLACEMENTS + _GENERAL_REPLACEMENTS)
    return replace(value, _MIXED_CLEANUP_REPLACEMENTS)


__all__ = ["spanish_model_text", "spanish_model_description"]

