"""Shared, deterministic Spanish glossary primitives."""
from __future__ import annotations

import re
from functools import lru_cache

from i18n.catalog import (
    _EDITORIAL_REPLACEMENTS,
    _GENERAL_REPLACEMENTS,
    _MIXED_CLEANUP_REPLACEMENTS,
    _MODEL_REPLACEMENTS,
    _UI_REPLACEMENTS,
)


@lru_cache(maxsize=16)
def replacement_rule(replacements: tuple[tuple[str, str], ...]):
    ordered = tuple(sorted(replacements, key=lambda row: len(row[0]), reverse=True))
    mapping = {source.casefold(): target for source, target in ordered}
    pattern = re.compile(r"(?<![^\W\d_])(?:" + "|".join(re.escape(source) for source, _ in ordered) + r")(?![^\W\d_])", flags=re.I)
    return pattern, mapping


def replace(text: str, replacements: tuple[tuple[str, str], ...]) -> str:
    value = str(text or "")
    protected: dict[str, str] = {}
    for index, token in enumerate(("LEYA MOULD", "HMould", "WhatsApp", "PET", "OEM", "ODM", "DFM")):
        marker = f"\uE000{index}\uE001"
        value = re.sub(r"(?<![A-Za-z])" + re.escape(token) + r"(?![A-Za-z])", marker, value, flags=re.I)
        protected[marker] = token
    pattern, mapping = replacement_rule(tuple(replacements))
    value = pattern.sub(lambda match: mapping.get(match.group(0).casefold(), match.group(0)), value)
    for marker, token in protected.items():
        value = value.replace(marker, token)
    return re.sub(r"\s{2,}", " ", value).strip()


__all__ = [
    "replace", "_EDITORIAL_REPLACEMENTS", "_GENERAL_REPLACEMENTS",
    "_MIXED_CLEANUP_REPLACEMENTS", "_MODEL_REPLACEMENTS", "_UI_REPLACEMENTS",
]

