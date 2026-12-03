"""Canonical LEYA route manifest shared by the source renderer and checks.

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
MANIFEST_SHA256 = "70099b07f10146dd7b72a3b16b15785591c05240d0bdbe47de0d24caa203b4ef"
PRODUCT_FAMILIES = tuple(row for row in MANIFEST.get("productFamilies", []) if isinstance(row, dict))
PRODUCT_ROUTE_BY_SLUG = {str(row.get("slug")): str(row.get("route")) for row in PRODUCT_FAMILIES}
PRODUCT_SLUG_BY_ROUTE = {route: slug for slug, route in PRODUCT_ROUTE_BY_SLUG.items() if route}
SITE_ROUTES = tuple(str(route) for route in MANIFEST.get("siteRoutes", []) if str(route))
LEGACY_ALIASES = tuple(row for row in MANIFEST.get("legacyAliases", []) if isinstance(row, dict))


def route_for_model(slug: str) -> str:
    value = str(slug or "").strip().lower()
    return PRODUCT_ROUTE_BY_SLUG.get(value, f"/product/{value}.html")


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

