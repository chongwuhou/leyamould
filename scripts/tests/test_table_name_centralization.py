"""Ensure D1 compatibility identifiers have one application owner."""
from __future__ import annotations

import re
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TABLES = ROOT / "functions" / "_shared" / "table-names.js"
MANIFEST = ROOT / "data" / "d1-table-manifest.json"
KNOWN = {
    "xuyi_translation_sources", "xuyi_translation_overrides", "translation_jobs",
    "xuyi_blog_posts", "xuyi_blog_drafts", "xuyi_blog_schedule",
    "xuyi_blog_locale_schedule", "xuyi_page_content", "xuyi_product_content",
    "xuyi_product_seo", "xuyi_product_reviews", "xuyi_media_alt",
    "xuyi_review_publication_ledger", "xuyi_review_publication_ledger_v2",
    "xuyi_publish_tasks", "xuyi_publish_runs",
}

source = TABLES.read_text(encoding="utf-8")
for name in KNOWN:
    assert f'"{name}"' in source, name
for path in (ROOT / "functions").rglob("*.js"):
    if path == TABLES:
        continue
    text = path.read_text(encoding="utf-8")
    # Identifiers may appear in comments only when documenting the migration;
    # executable SQL must interpolate TABLES instead.
    executable = re.sub(r"//[^\n]*|/\*[\s\S]*?\*/", "", text)
    leaked = sorted(set(re.findall(r"xuyi_[a-z0-9_]+", executable)))
    assert not leaked, f"{path.relative_to(ROOT)} leaks D1 identifiers: {leaked}"
import sys
sys.path.insert(0, str(ROOT / "scripts/content"))
from generate_table_adapters import render_js, render_python, load_manifest

manifest = load_manifest()
assert (ROOT / "legacy_d1_tables.py").read_text(encoding="utf-8") == render_python(manifest)
assert TABLES.read_text(encoding="utf-8") == render_js(manifest)
print(f"LEYA_TABLE_NAMES_CENTRALIZED_OK tables={len(KNOWN)}")


