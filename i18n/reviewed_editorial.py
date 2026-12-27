"""Exact native Spanish approval evidence; never copy text from releases into D1 output."""
from functools import lru_cache
from pathlib import Path
from datetime import date
import json

_BASE=Path(__file__).resolve().parents[1]/"content_batches"/"reviewed-legacy24"
CLASSES={"blog-editorial__intro":"intro","blog-section":"sections","blog-checklist":"checklist",
         "blog-buyer-matrix":"matrix","blog-faq":"faqs","blog-editorial__cta":"cta"}

def _leaves(node):
    if isinstance(node,str): yield node
    elif isinstance(node,list):
        for item in node: yield from _leaves(item)
    elif isinstance(node,dict):
        for item in node.values(): yield from _leaves(item)

_FIELDS = ("intro", "sections", "checklist", "matrix", "faqs", "cta")


@lru_cache(maxsize=1)
def _approved_bodies():
    records = {}
    for group in ("01-08", "09-16", "17-24"):
        records.update(json.loads((_BASE / f"articles-{group}.json").read_text(encoding="utf-8-sig")))
    return records


@lru_cache(maxsize=1)
def _approved():
    records = {}
    for slug, row in _approved_bodies().items():
        values = {k: frozenset(_leaves(row[k]["es"])) for k in ("intro", "sections", "checklist", "faqs", "cta")}
        matrix = row["matrix"]
        values["matrix"] = frozenset(_leaves([matrix["headers"]["es"], *[r["es"] for r in matrix["rows"]]]))
        records[slug] = values
    return records


@lru_cache(maxsize=1)
def _revision_date():
    """Immutable, verified historical publication data, not today's review."""
    try:
        revision = json.loads((_BASE / "revision.json").read_text(encoding="utf-8"))
        stored = revision["dateModified"]
        if revision["schemaVersion"] != 1:
            return ""
        return stored if date.fromisoformat(stored).isoformat() == stored else ""
    except (OSError, ValueError, KeyError, TypeError):
        return ""


def verified_revision_date(slug, editorial):
    """Require the entire current bilingual reviewed body and literal list order."""
    if not isinstance(editorial, dict):
        return ""
    approved = _approved_bodies().get(slug)
    if not isinstance(approved, dict) or set(approved) != set(_FIELDS):
        return ""
    if any(key not in editorial or editorial[key] != approved[key] for key in _FIELDS):
        return ""
    return _revision_date()


def native_words(slug):
    return _approved().get(slug,{})
