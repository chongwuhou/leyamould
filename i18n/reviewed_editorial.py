"""Exact native Spanish approval evidence; never copy text from releases into D1 output."""
from functools import lru_cache
from pathlib import Path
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

@lru_cache(maxsize=1)
def _approved():
    records={}
    for group in ("01-08","09-16","17-24"):
        rows=json.loads((_BASE/f"articles-{group}.json").read_text(encoding="utf-8-sig"))
        for slug,row in rows.items():
            values={k:frozenset(_leaves(row[k]["es"])) for k in ("intro","sections","checklist","faqs","cta")}
            matrix=row["matrix"]
            values["matrix"]=frozenset(_leaves([matrix["headers"]["es"],*[r["es"] for r in matrix["rows"]]]))
            records[slug]=values
    return records

def native_words(slug):
    return _approved().get(slug,{})
