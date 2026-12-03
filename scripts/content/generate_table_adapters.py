#!/usr/bin/env python3
"""Generate the Python and JavaScript views of the single D1 table manifest."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "data/d1-table-manifest.json"
PYTHON_TARGET = ROOT / "legacy_d1_tables.py"
JS_TARGET = ROOT / "functions/_shared/table-names.js"


def load_manifest() -> dict:
    value = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if not isinstance(value.get("tables"), dict) or not value["tables"]:
        raise SystemExit("d1-table-manifest.json must contain non-empty tables")
    if not isinstance(value.get("indexes"), dict):
        raise SystemExit("d1-table-manifest.json indexes must be an object")
    return value


def render_python(manifest: dict) -> str:
    rows = ",\n".join(f'    {key!r}: {value!r}' for key, value in manifest["tables"].items())
    return f'''"""Generated Python view of the LEYA D1 compatibility table manifest.\n\nDO NOT EDIT: update data/d1-table-manifest.json and regenerate.\n"""\nfrom __future__ import annotations\n\nTABLES = {{\n{rows}\n}}\nLEGACY_D1_TABLES = TABLES\n\n__all__ = ["TABLES", "LEGACY_D1_TABLES"]\n'''


def render_js(manifest: dict) -> str:
    table_rows = ",\n".join(f' {key}:{json.dumps(value, ensure_ascii=False)}' for key, value in manifest["tables"].items())
    index_rows = ",\n".join(f' {key}:{json.dumps(value, ensure_ascii=False)}' for key, value in manifest["indexes"].items())
    return f'''// Generated from data/d1-table-manifest.json.\n// Do not edit this adapter directly; regenerate both language views together.\nexport const TABLES=Object.freeze({{\n{table_rows}\n}});\nexport const LEGACY_D1_TABLES=TABLES;\nexport const INDEXES=Object.freeze({{\n{index_rows}\n}});\n'''


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    manifest = load_manifest()
    python_text = render_python(manifest)
    javascript_text = render_js(manifest)
    if args.write:
        PYTHON_TARGET.write_text(python_text, encoding="utf-8")
        JS_TARGET.write_text(javascript_text, encoding="utf-8")
        print("LEYA_TABLE_ADAPTERS_GENERATED")
        return
    print(python_text, end="")
    print(javascript_text, end="")


if __name__ == "__main__":
    main()

