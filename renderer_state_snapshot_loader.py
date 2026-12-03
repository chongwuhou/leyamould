"""Canonical read-only snapshot loader for the LEYA renderer.

This is the only state domain that reads the checked-in deployment data and
the optional local D1 build snapshot.  It owns source/media registries only;
catalogue assembly, page copy and brand normalization live in their own
semantic modules.  No remote API is called from this boundary.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from content_source_policy import ContentSourcePolicy

ROOT = Path(__file__).resolve().parent
CONFIG = json.loads((ROOT / "deployment/site.config.json").read_text(encoding="utf-8"))
ORIGIN = CONFIG["site"]["origin"]
INDEXING_APPROVED = CONFIG["site"].get("indexingApproved") is True
CONTENT_POLICY = ContentSourcePolicy.from_environment()
OUTPUT = ROOT / (os.environ.get("LEYA_OUTPUT_DIR") or ".")
CATALOG = json.loads((ROOT / "data/mould-catalog.json").read_text(encoding="utf-8"))
MODEL_DATA = json.loads((ROOT / "data/mould-models.json").read_text(encoding="utf-8")) if (ROOT / "data/mould-models.json").is_file() else {"models": []}
STATIC_HMOULD_MODELS = [row for row in MODEL_DATA.get("models", []) if isinstance(row, dict)]
EDITORIAL_DATA = json.loads((ROOT / "data/mould-news-editorial.json").read_text(encoding="utf-8")) if (ROOT / "data/mould-news-editorial.json").is_file() else {"items": []}
EDITORIAL_BY_SLUG = {str(row.get("slug")): row for row in EDITORIAL_DATA.get("items", []) if isinstance(row, dict) and row.get("slug")}
PRODUCT_CONTENT_DRAFT = json.loads((ROOT / "data/mould-product-content-draft.json").read_text(encoding="utf-8")) if (ROOT / "data/mould-product-content-draft.json").is_file() else {}
NEWS_VISUAL_GATE = json.loads((ROOT / "data/mould-news-visual-gate.json").read_text(encoding="utf-8")) if (ROOT / "data/mould-news-visual-gate.json").is_file() else {"blocked": {}}
NEWS_SOURCE_REGISTRY = json.loads((ROOT / "data/mould-news-source-registry.json").read_text(encoding="utf-8")) if (ROOT / "data/mould-news-source-registry.json").is_file() else {}
LEGACY_MEDIA_MANIFEST = json.loads((ROOT / "data/mould-legacy-media-manifest.json").read_text(encoding="utf-8")) if (ROOT / "data/mould-legacy-media-manifest.json").is_file() else {"items": []}
LEGACY_MEDIA_MAP = {
    str(row.get("source")): str(row.get("target"))
    for row in LEGACY_MEDIA_MANIFEST.get("items", [])
    if isinstance(row, dict) and row.get("source") and row.get("target")
}
SNAPSHOT = ROOT / "_local_ops/build-snapshot.json"


def load_snapshot(root: Path = ROOT) -> dict:
    """Read the authenticated LEYA snapshot without touching a remote API."""
    path = root / "_local_ops/build-snapshot.json"
    if not path.is_file():
        return {}
    try:
        candidate = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return candidate if isinstance(candidate, dict) and candidate.get("site") == "leyamould" else {}


STATE = load_snapshot()
ABOUT_MEDIA = {
    "team": "/assets/about/about-team-generated.webp",
    "assembly": "/assets/about/about-assembly-generated.webp",
}


def legacy_media_url(path: str) -> str:
    value = str(path or "")
    full = value if value.startswith(("http://", "https://")) else "https://www.cap-molds.com" + (value if value.startswith("/") else "/" + value)
    return LEGACY_MEDIA_MAP.get(full, full)


def article_visual_status(item: dict) -> dict:
    """Return the reviewed visual status for an article cover."""
    slug = str(item.get("slug") or "")
    blocked = NEWS_VISUAL_GATE.get("blocked") if isinstance(NEWS_VISUAL_GATE, dict) else {}
    reason = blocked.get(slug) if isinstance(blocked, dict) else None
    if isinstance(reason, dict):
        return {"approved": False, "reason": str(reason.get("reason") or "Verified natural project photo pending.")}
    if isinstance(reason, str) and reason.strip():
        return {"approved": False, "reason": reason.strip()}
    return {"approved": True, "reason": ""}


def article_source_links(item: dict) -> list[dict]:
    """Return topic-specific external references from the reviewed registry."""
    slug = str(item.get("slug") or "")
    row = NEWS_SOURCE_REGISTRY.get(slug) if isinstance(NEWS_SOURCE_REGISTRY, dict) else None
    if not isinstance(row, list):
        if any(token in slug for token in ("pcr", "resin", "liner", "weight", "shrinkage", "material")):
            row = NEWS_SOURCE_REGISTRY.get("materials") if isinstance(NEWS_SOURCE_REGISTRY, dict) else []
        elif any(token in slug for token in ("quality", "inspection", "defect", "service-life", "wear-part", "acceptance")):
            row = NEWS_SOURCE_REGISTRY.get("quality") if isinstance(NEWS_SOURCE_REGISTRY, dict) else []
        else:
            row = NEWS_SOURCE_REGISTRY.get("process") if isinstance(NEWS_SOURCE_REGISTRY, dict) else []
    if not isinstance(row, list):
        row = NEWS_SOURCE_REGISTRY.get("default") if isinstance(NEWS_SOURCE_REGISTRY, dict) else []
    return [value for value in row if isinstance(value, dict) and value.get("label") and value.get("url")]


__all__ = [
    "ABOUT_MEDIA", "CATALOG", "CONFIG", "CONTENT_POLICY", "EDITORIAL_BY_SLUG",
    "EDITORIAL_DATA", "INDEXING_APPROVED", "LEGACY_MEDIA_MANIFEST",
    "LEGACY_MEDIA_MAP", "MODEL_DATA", "NEWS_SOURCE_REGISTRY", "NEWS_VISUAL_GATE",
    "ORIGIN", "OUTPUT", "PRODUCT_CONTENT_DRAFT", "ROOT", "SNAPSHOT", "STATE",
    "STATIC_HMOULD_MODELS", "article_source_links", "article_visual_status",
    "legacy_media_url", "load_snapshot",
]


