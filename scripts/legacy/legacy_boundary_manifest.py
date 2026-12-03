"""Final inventory of removed and archived compatibility surfaces.

The manifest is a machine check, not a second operating guide.  Removed root
and JS entry points must stay absent; archived implementations remain outside
the LEYA production path only for historical water-cup audits.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

REMOVED_LEGACY_SURFACES = {
    "leya_renderer_shared.py",
    "leya_renderer_product.py",
    "leya_renderer_blog.py",
    "build.py",
    "mould_build.py",
    "site_renderer.py",
    "seo_structured_components.py",
    "functions/_shared/blog-cms.js",
    "functions/_shared/mould-routes.js",
    "functions/_shared/xuyi-routes.js",
    "functions/_shared/publish-scheduler.js",
    "legacy/i18n_compat/mould_localization.py",
    "legacy/i18n_compat/mould_locale_catalog.py",
    "legacy_d1_tables.py",
}

ARCHIVED_LEGACY_SURFACES = {
    "legacy/renderer_compat/leya_renderer.py",
    "legacy/renderer_compat/leya_renderer_shared.py",
    "legacy/renderer_compat/leya_renderer_product.py",
    "legacy/renderer_compat/leya_renderer_blog.py",
    "legacy/renderer_compat/leya_renderer_release.py",
    "legacy/build.py",
    "legacy/mould_build.py",
    "legacy/site_renderer.py",
    "legacy/seo_structured_components.py",
    "scripts/legacy/seo_structured_components.py",
    "legacy/renderer_compat/d1_tables.py",
}


def validate() -> None:
    present = [name for name in REMOVED_LEGACY_SURFACES if (ROOT / name).exists()]
    missing = [name for name in ARCHIVED_LEGACY_SURFACES if not (ROOT / name).is_file()]
    if present:
        raise SystemExit("legacy surface still present: " + ", ".join(sorted(present)))
    if missing:
        raise SystemExit("archived legacy surface missing: " + ", ".join(sorted(missing)))


if __name__ == "__main__":
    validate()
    print("LEYA_LEGACY_BOUNDARY_MANIFEST_OK", len(REMOVED_LEGACY_SURFACES), len(ARCHIVED_LEGACY_SURFACES))


