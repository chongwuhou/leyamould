"""Exact, reviewed exceptions for Spanish article fields, not a general glossary.

Publication titles are opaque unless a complete label below is recognized.
Owner additions, unknown labels and URL strings are not rewritten.
"""
from __future__ import annotations

# Exact field values. All other publication titles retain the editor's own spelling.
_LABEL_GROUPS = (
    ("Mack, Molding Technologies for Medical Molding (referencia sobre el equilibrio entre cavidades)",
     "Mack, Molding Technologies for Medical Molding (cavity-to-cavity balance study)",
     "Mack, Molding Technologies para médicos Molding (cavidad-a-equilibrio de cavidades study)"),
    ("Universal Molding, Verifying Fill Balance", "Universal Molding, Verifying llenado equilibrio"),
    ("Priamus, Hotrunner Balancing Enters Production", "Priamus, Hotrunner Balancing Enters producción"),
    ("U.S. FDA, Process Validation: General Principles and Practices",
     "U.S. FDA, proceso validación: General Principles y Practices"),
    ("Othala Tech, Injection Mold Trial and Acceptance Checklist",
     "Othala Tech, Inyección molde prueba y Acceptance lista de comprobación",
     "Othala Tech, Inyección molde prueba Acceptance lista de comprobación"),
    ("ACAT Mould, Remote Mold Acceptance Trial Protocol", "ACAT molde, Remote molde Acceptance prueba Protocol"),
    ("Hyneu, Plastic Color Masterbatch", "Hyneu, plástico Color Masterbatch"),
    ("ISO 9001 — Sistemas de gestión de la calidad", "ISO 9001 quality management standard",
     "ISO 9001 calidad management estándar"),
    ("Principios de gestión de la calidad ISO 9001", "ISO 9001 quality-management principles",
     "ISO 9001 calidad-management principles"),
    ("Catálogo de normas ISO — referencias de muestreo y aceptación",
     "ISO standards catalogue — sampling and acceptance references",
     "ISO standards catalogue — sampling y acceptance references"),
    ("Catálogo de normas ISO — plásticos, moldeo por inyección y tolerancias de piezas moldeadas",
     "ISO standards catalogue — plastics injection moulding and moulded-part tolerances",
     "ISO standards catalogue — plastics Inyección MOLDEADO y moulded-pieza tolerancias"),
    ("Reglamento (UE) n.º 10/2011 sobre materiales plásticos destinados a entrar en contacto con alimentos",
     "EU Regulation (EU) No 10/2011 — plastic materials intended to contact food",
     "EU Regulation (EU) No 10/2011 — plástico materiales previsto a contacto Alimentario"),
    ("Catálogo de normas ISO para plásticos, utillaje y calidad",
     "ISO standards catalogue for plastics, tooling and quality references",
     "ISO standards catalogue para plastics, utillaje y calidad references"),
    ("Reglamento (CE) n.º 1935/2004 de la UE para materiales destinados al contacto con alimentos",
     "EU Regulation (EC) No 1935/2004 for materials intended to contact food",
     "EU Regulation (EC) No 1935/2004 para materiales previsto a contacto Alimentario"),
)
_LABELS = {name: group[0] for group in _LABEL_GROUPS for name in group[1:]}
_HEADINGS = {
    "uso muestras de llenado parcial y piezas completas para preguntas distintas":
        "Use muestras de llenado parcial y piezas completas para preguntas distintas",
    "uso vídeo en directo para mostrar lo que un vídeo editado puede ocultar":
        "Use vídeo en directo para mostrar lo que un vídeo editado puede ocultar",
}


def source_label(value: str) -> str:
    return _LABELS.get(value, value)


def section_heading(value: str) -> str:
    return _HEADINGS.get(value, value)
