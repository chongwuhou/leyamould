"""Single inventory for historical compatibility surfaces.

The manifest is intentionally small and source-only. It does not make legacy
modules part of the release path; it gives maintainers one place to see why a
surface still exists and what must be migrated before removal.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

LEGACY_SURFACES = {
    "build.py": "old helper imports used by historical template tests",
    "mould_build.py": "old renderer import facade",
    "site_renderer.py": "water-cup/XUYI renderer retained for historical consumers",
    "seo_structured_components.py": "root compatibility shim; implementation archived under scripts/legacy",
    "scripts/legacy/seo_structured_components.py": "old HTML-regex schema fixtures; historical tests only",
    "functions/_shared/mould-routes.js": "route compatibility adapter",
    "functions/_shared/xuyi-routes.js": "historical route-name adapter",
    "functions/_shared/blog-cms.js": "Blog compatibility facade",
    "functions/_shared/publish-scheduler.js": "old scheduler import surface",
}


def validate() -> None:
    missing = [name for name in LEGACY_SURFACES if not (ROOT / name).is_file()]
    if missing:
        raise SystemExit("legacy surface missing: " + ", ".join(missing))


if __name__ == "__main__":
    validate()
    print("LEYA_LEGACY_BOUNDARY_MANIFEST_OK", len(LEGACY_SURFACES))

