#!/usr/bin/env python3
"""Keep the editable route manifest aligned with catalogue and Pages adapters."""
from __future__ import annotations

import json
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/release"))
from generate_route_adapters import render_js, render_python

manifest = json.loads((ROOT / "data/mould-route-manifest.json").read_text(encoding="utf-8"))
manifest_sha = hashlib.sha256((ROOT / "data/mould-route-manifest.json").read_bytes()).hexdigest()
catalog = json.loads((ROOT / "data/mould-catalog.json").read_text(encoding="utf-8"))
families = {str(row.get("slug")): str(row.get("route")) for row in manifest["productFamilies"]}
catalog_families = {str(row.get("slug")): str(row.get("route")) for row in catalog.get("categories", []) if isinstance(row, dict)}
missing = sorted(set(families) - set(catalog_families))
wrong = sorted(slug for slug, route in families.items() if catalog_families.get(slug) and catalog_families[slug] != route)
if missing or wrong:
    raise SystemExit(f"route manifest/catalog mismatch missing={missing} wrong={wrong}")
runtime = (ROOT / "functions/_shared/route-manifest.js").read_text(encoding="utf-8")
py = (ROOT / "route_manifest.py").read_text(encoding="utf-8")
def normalized_adapter(value: str) -> str:
    # GitHub contents writes may normalize CRLF or add one terminal newline;
    # neither changes the generated projection.
    return value.replace("\r\n", "\n").rstrip() + "\n"

if normalized_adapter(py) != normalized_adapter(render_python(manifest, manifest_sha)):
    raise SystemExit("python route adapter differs from the generated projection")
if normalized_adapter(runtime) != normalized_adapter(render_js(manifest, manifest_sha)):
    raise SystemExit("Pages route adapter differs from the generated projection")
if f'MANIFEST_SHA256 = "{manifest_sha}"' not in py:
    raise SystemExit("python route adapter is stale; regenerate from data/mould-route-manifest.json")
if f"Manifest SHA256: {manifest_sha}" not in runtime:
    raise SystemExit("runtime route adapter is stale; regenerate from data/mould-route-manifest.json")
for slug, route in families.items():
    if f'slug:"{slug}"' not in runtime or f'route:"{route}"' not in runtime:
        raise SystemExit(f"runtime route adapter missing {slug} -> {route}")
for row in manifest["legacyAliases"]:
    if f'from:"{row["from"]}"' not in runtime or f'to:"{row["to"]}"' not in runtime:
        raise SystemExit(f"runtime legacy alias missing {row}")
if "PRODUCT_ROUTE_BY_SLUG" not in py or "LEGACY_ALIASES" not in py:
    raise SystemExit("python route adapter is incomplete")
print(f"LEYA_ROUTE_MANIFEST_OK families={len(families)} legacy_aliases={len(manifest['legacyAliases'])}")



