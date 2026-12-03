"""Guard the admin shell's domain-module boundary."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
index = (ROOT / "admin/index.html").read_text(encoding="utf-8")
manifest = (ROOT / "admin/ADMIN_MODULES.md").read_text(encoding="utf-8")
required = (
    "admin-forms.js", "admin-blog.js", "admin-media.js",
    "admin-media-replace.js", "admin-youtube-videos.js", "admin-security.js",
    "admin-site-settings.js", "admin-structured-content.js", "admin-reviews.js",
    "admin-scheduler.js", "admin-product-seo.js", "admin-model-references.js",
    "admin-publish.js",
)
for name in required:
    assert f'/assets/{name}' in index, f"admin shell missing {name}"
    assert name in manifest, f"admin module not documented: {name}"
assert "manual publish queue" in manifest.lower()
assert "no timer/automatic publication" in manifest
print("LEYA_ADMIN_MODULE_MANIFEST_OK", len(required))


