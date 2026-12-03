"""Pure normalization for renderer locale and common-copy state.

The state assembly module should compose values, not mutate imported catalogues or
D1 dictionaries inline. These functions return copied values so import order and
test replacement cannot change the source objects.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any, Mapping


def normalize_text_catalog(
    text: Mapping[str, Any],
    *,
    es_common_copy: Mapping[str, Any],
    english_overrides: Mapping[str, Any] | None = None,
) -> dict[str, dict[str, Any]]:
    """Return the reviewed UI catalogue with stable public labels."""
    result = deepcopy(dict(text)) if isinstance(text, Mapping) else {}
    for locale, labels in {
        "es": {"samples": "Muestras", "video": "Vídeo", "cap_mould": "Moldes de tapones", "machine": "Máquina", "contact_us": "Contacto", "news": "Noticias", "contact": "Contacto"},
        "pt": {"samples": "Amostras", "video": "Vídeo"},
        "ru": {"samples": "Образцы", "video": "Видео"},
        "tr": {"samples": "Numuneler", "video": "Video"},
    }.items():
        row = result.setdefault(locale, {})
        if isinstance(row, dict):
            row.update(labels)
    en = result.setdefault("en", {})
    if not isinstance(en, dict):
        en = {}
        result["en"] = en
    if isinstance(english_overrides, Mapping):
        for key, value in english_overrides.items():
            if isinstance(value, str) and value.strip():
                en[str(key)] = value.strip()
    es = result.setdefault("es", {})
    if isinstance(es, dict):
        for key, value in es_common_copy.items():
            if not es.get(key) or es.get(key) == en.get(key):
                es[key] = value
        es.update({"samples": "Muestras", "video": "Vídeo", "news": "Noticias", "contact": "Contacto", "cap_mould": "Moldes de tapones", "machine": "Máquina", "contact_us": "Contacto"})
    return result


def normalize_common_copy(
    common_copy: Mapping[str, Any],
    *,
    es_common_copy: Mapping[str, Any],
    es_shared_cta: Mapping[str, Any],
    english_text: Mapping[str, Any],
) -> dict[str, Any]:
    """Return D1 common copy with only reviewed Spanish repairs applied."""
    result = deepcopy(dict(common_copy)) if isinstance(common_copy, Mapping) else {}
    current = result.setdefault("es", {})
    if not isinstance(current, dict):
        current = {}
        result["es"] = current
    english = result.get("en", {}) if isinstance(result.get("en"), dict) else {}
    for key, value in es_common_copy.items():
        if not current.get(key) or current.get(key) == english_text.get(key):
            current[key] = value
    ctas = current.setdefault("shared_cta", {})
    if not isinstance(ctas, dict):
        ctas = {}
        current["shared_cta"] = ctas
    english_ctas = english.get("shared_cta", {}) if isinstance(english.get("shared_cta"), dict) else {}
    for variant, value in es_shared_cta.items():
        row = ctas.setdefault(variant, {})
        if not isinstance(row, dict):
            row = {}
            ctas[variant] = row
        baseline = english_ctas.get(variant, {}) if isinstance(english_ctas.get(variant), dict) else {}
        for key, localized in value.items():
            if not row.get(key) or row.get(key) == baseline.get(key):
                row[key] = localized
    return result


__all__ = ["normalize_text_catalog", "normalize_common_copy"]
