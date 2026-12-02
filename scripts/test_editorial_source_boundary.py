"""Ensure strict builds use the published article projection everywhere.

This is a source-boundary regression test, not a content-count gate.  A D1
snapshot can contain a newly published slug that is absent from the checked-in
editorial fixture; article metadata must still resolve from that same snapshot
for schema, canonical media, route selection and last-modified dates.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import leya_renderer as renderer  # noqa: E402


original_state = renderer.STATE
original_strict = renderer.STRICT_D1
try:
    renderer.STRICT_D1 = True
    renderer.STATE = {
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
    rows = renderer.effective_news_items("news")
    assert [row["slug"] for row in rows] == ["d1-only-article"]
    index = renderer.published_editorial_by_slug()
    assert index["d1-only-article"]["lastReviewed"] == "2026-12-02"
    assert renderer.published_editorial_for_slug("d1-only-article")["category"] == "news"
    # A deleted/unknown slug must not be resurrected from the repository
    # fixture during a strict build.
    assert renderer.published_editorial_for_slug("legacy-static-slug") == {}
finally:
    renderer.STATE = original_state
    renderer.STRICT_D1 = original_strict

print("LEYA_EDITORIAL_SOURCE_BOUNDARY_OK")

