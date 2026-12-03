#!/usr/bin/env python3
"""Regression checks for owner-preserving product content migration."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("migrate", ROOT / "scripts" / "content" / "publish_mould_product_content.py")
module = importlib.util.module_from_spec(spec)
assert spec.loader
spec.loader.exec_module(module)

draft = json.loads((ROOT / "data" / "mould-product-content-draft.json").read_text(encoding="utf-8"))
sample = draft["mineral-water-closure-cap-molds"]
existing = {"title": "Owner edited title", "faqs": [{"question": "Owner FAQ", "answer": "Owner answer"}], "structured": {"hero": {"title": "Owner hero"}}}
merged = module.merge_product(existing, sample)
assert merged["title"] == "Owner edited title"
assert merged["faqs"] == existing["faqs"]
assert merged["structured"]["hero"]["title"] == "Owner hero"
assert merged["structured"]["projectBrief"]["scenarios"]
empty = module.merge_product({}, sample)
assert len(empty["faqs"]) == 4 and len(empty["faqsEs"]) == 4
print("PASS: product migration is conditional, bilingual and owner-preserving")


