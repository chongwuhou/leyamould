"""Ensure strict builds use the published article projection everywhere.

This is a source-boundary regression test, not a content-count gate.  A D1
snapshot can contain a newly published slug that is absent from the checked-in
editorial fixture; article metadata must still resolve from that same snapshot
for schema, canonical media, route selection and last-modified dates.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import leya_renderer as renderer  # noqa: E402
import leya_renderer_state as renderer_state  # noqa: E402


original_state = renderer_state.STATE
original_strict = renderer_state.CONTENT_POLICY.strict_d1
try:
    renderer_state.CONTENT_POLICY = type(renderer_state.CONTENT_POLICY)(True)
    renderer_state.STATE = {
        "blogPosts": [
            {
                "slug": "d1-only-article",
                "title": "D1-only article",
                "summary": "A published article present only in the snapshot.",
                "date": "2026/12/02",
                "image": "/assets/news/d1-only.webp",
                "category": "news",
                "editorial": {
                    "category": "news",
                    "lastReviewed": "2026-12-02",
                    "title": {"en": "D1-only article", "es": "Artículo solo D1"},
                    "description": {"en": "A published article present only in the snapshot."},
                },
            }
        ]
    }
    renderer._RUNTIME_CONTEXT = None
    renderer._RENDERER_API = None
    rows = renderer.effective_news_items("news")
    assert [row["slug"] for row in rows] == ["d1-only-article"]
    index = renderer.published_editorial_by_slug()
    assert index["d1-only-article"]["lastReviewed"] == "2026-12-02"
    assert renderer.published_editorial_for_slug("d1-only-article")["category"] == "news"
    # A deleted/unknown slug must not be resurrected from the repository
    # fixture during a strict build.
    assert renderer.published_editorial_for_slug("legacy-static-slug") == {}
finally:
    renderer_state.STATE = original_state
    renderer._RUNTIME_CONTEXT = None
    renderer._RENDERER_API = None
    renderer_state.CONTENT_POLICY = type(renderer_state.CONTENT_POLICY)(original_strict)

print("LEYA_EDITORIAL_SOURCE_BOUNDARY_OK")


