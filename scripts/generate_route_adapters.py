#!/usr/bin/env python3
"""Generate the Python and Pages route adapters from one JSON manifest.

``data/mould-route-manifest.json`` is the only editable route source.  The
generated files are deliberately boring projections: they contain no route
lists that a maintainer should edit by hand.  ``test_route_manifest.py`` uses
the same render functions in check mode so drift fails before a release.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "data" / "mould-route-manifest.json"
PYTHON_TARGET = ROOT / "route_manifest.py"
JS_TARGET = ROOT / "functions" / "_shared" / "route-manifest.js"


def manifest_sha256() -> str:
    return hashlib.sha256(MANIFEST_PATH.read_bytes()).hexdigest()


def load_manifest() -> dict:
    value = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("route manifest must be an object")
    return value


def js_string(value: str) -> str:
    return json.dumps(str(value), ensure_ascii=False, separators=(",", ":"))


def render_python(manifest: dict, digest: str) -> str:
    # The Python adapter reads the manifest at runtime so local builds never
    # duplicate the catalog.  Only its source fingerprint is generated here.
    return f'''"""Canonical LEYA route manifest shared by the source renderer and checks.

The JSON file is the editable source. Runtime adapters (including the Pages
Functions adapter) are generated/kept in parity with this manifest; they must
not introduce a second product-family list.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MANIFEST = json.loads((ROOT / "data/mould-route-manifest.json").read_text(encoding="utf-8"))
# Regenerated whenever data/mould-route-manifest.json changes.  The runtime
# adapter test rejects stale Python/JS route projections before a release.
MANIFEST_SHA256 = "{digest}"
PRODUCT_FAMILIES = tuple(row for row in MANIFEST.get("productFamilies", []) if isinstance(row, dict))
PRODUCT_ROUTE_BY_SLUG = {{str(row.get("slug")): str(row.get("route")) for row in PRODUCT_FAMILIES}}
PRODUCT_SLUG_BY_ROUTE = {{route: slug for slug, route in PRODUCT_ROUTE_BY_SLUG.items() if route}}
SITE_ROUTES = tuple(str(route) for route in MANIFEST.get("siteRoutes", []) if str(route))
LEGACY_ALIASES = tuple(row for row in MANIFEST.get("legacyAliases", []) if isinstance(row, dict))


def route_for_model(slug: str) -> str:
    value = str(slug or "").strip().lower()
    return PRODUCT_ROUTE_BY_SLUG.get(value, f"/product/{{value}}.html")


def model_for_route(route: str) -> str:
    value = str(route or "").strip()
    if value in PRODUCT_SLUG_BY_ROUTE:
        return PRODUCT_SLUG_BY_ROUTE[value]
    prefix = "/product/"
    if value.startswith(prefix) and value.endswith(".html"):
        return value[len(prefix):-5].lower()
    return ""


def all_canonical_routes() -> tuple[str, ...]:
    return SITE_ROUTES + tuple(PRODUCT_ROUTE_BY_SLUG.values())
'''


def render_js(manifest: dict, digest: str) -> str:
    families = manifest.get("productFamilies", [])
    site_routes = manifest.get("siteRoutes", [])
    aliases = manifest.get("legacyAliases", [])
    lines = [
        "// Generated runtime adapter for data/mould-route-manifest.json.",
        "// The JSON file is the editable source; keep this adapter in parity with it.",
        f"// Manifest SHA256: {digest}",
        "export const PRODUCT_FAMILIES = Object.freeze([",
    ]
    for row in families:
        lines.append(
            f'  Object.freeze({{slug:{js_string(row["slug"])},route:{js_string(row["route"])}}}),'
        )
    lines.extend([
        "]);",
        "export const SITE_ROUTES = Object.freeze([",
        "  " + ", ".join(js_string(route) for route in site_routes),
        "]);",
        "export const LEGACY_ALIASES = Object.freeze([",
    ])
    for row in aliases:
        lines.append(
            f'  Object.freeze({{from:{js_string(row["from"])},to:{js_string(row["to"])}}}),'
        )
    lines.extend([
        "]);",
        "export const PRODUCT_ROUTE_BY_SLUG = new Map(PRODUCT_FAMILIES.map(row=>[row.slug,row.route]));",
        "export const PRODUCT_SLUG_BY_ROUTE = new Map(PRODUCT_FAMILIES.map(row=>[row.route,row.slug]));",
        "",
        "// Canonical runtime route API.  Keep every public route decision in this",
        "// generated manifest; mould-routes.js is only a compatibility adapter for",
        "// historical callers and must not become a second source of truth.",
        "export const MOULD_MODELS = new Set(PRODUCT_FAMILIES.map(row=>row.slug));",
        "export const MOULD_PUBLIC_ROUTES = PRODUCT_ROUTE_BY_SLUG;",
        'export function mouldRoute(model) { const key=String(model || "").toLowerCase(); return PRODUCT_ROUTE_BY_SLUG.get(key) || "/product/" + key + ".html"; }',
        'export function mouldModelFromRoute(route) { const value=String(route || ""); const direct=PRODUCT_SLUG_BY_ROUTE.get(value); if (direct) return direct; const match=value.match(/^\\/product\\/([a-z0-9][a-z0-9-]{1,63})\\.html$/i); return match ? match[1].toLowerCase() : ""; }',
        "export const MOULD_ROUTES = new Set([ ...SITE_ROUTES, ...[...MOULD_PUBLIC_ROUTES.values()], ...[...MOULD_MODELS].map(slug => \"/product/\" + slug + \".html\") ]);",
        "export const MANAGED_MODELS = MOULD_MODELS;",
        "export const MANAGED_ROUTES = MOULD_ROUTES;",
        "export const DYNAMIC_MODEL_RE = /^[a-z0-9][a-z0-9-]{1,63}$/;",
        "export const DYNAMIC_PRODUCT_ROUTE_RE = /^\\/product\\/[a-z0-9][a-z0-9-]{1,63}\\.html$/;",
        'export function isMouldModel(value) { return DYNAMIC_MODEL_RE.test(String(value || "")); }',
        'export function isMouldProductRoute(value) { return DYNAMIC_PRODUCT_ROUTE_RE.test(String(value || "")); }',
        'export function isMouldRoute(value) { const route=String(value || ""); return MOULD_ROUTES.has(route) || isMouldProductRoute(route); }',
        "",
    ])
    return "\n".join(lines)


def generated_outputs() -> tuple[str, str]:
    manifest = load_manifest()
    digest = manifest_sha256()
    return render_python(manifest, digest), render_js(manifest, digest)


def check() -> None:
    expected_python, expected_js = generated_outputs()
    actual_python = PYTHON_TARGET.read_text(encoding="utf-8")
    actual_js = JS_TARGET.read_text(encoding="utf-8")
    errors = []
    if actual_python != expected_python:
        errors.append(str(PYTHON_TARGET.relative_to(ROOT)))
    if actual_js != expected_js:
        errors.append(str(JS_TARGET.relative_to(ROOT)))
    if errors:
        raise SystemExit("LEYA_ROUTE_ADAPTERS_STALE " + ", ".join(errors))
    print("LEYA_ROUTE_ADAPTERS_GENERATED_OK")


def write() -> None:
    python_text, js_text = generated_outputs()
    PYTHON_TARGET.write_text(python_text, encoding="utf-8")
    JS_TARGET.write_text(js_text, encoding="utf-8")
    print("LEYA_ROUTE_ADAPTERS_WRITTEN", PYTHON_TARGET, JS_TARGET)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="fail if adapters differ from the JSON source")
    args = parser.parse_args()
    check() if args.check else write()


if __name__ == "__main__":
    main()

