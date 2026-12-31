"""Pre-publish quality gate for the current reviewed B2B article batch.

The gate is intentionally source-level: it catches mixed-language metadata,
word-truncated descriptions and mechanical paragraph duplication before the
payload can reach D1.  Older already-published batches are reported but not
rewritten; only batches dated on/after the current editorial standard are
enforced.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT = ROOT / "content_batches" / "20261231-b2b-procurement-v4" / "payload.json"
payload_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
if not payload_path.is_absolute():
    payload_path = ROOT / payload_path
payload = json.loads(payload_path.read_text(encoding="utf-8"))
if payload.get("mode") != "leya-mould":
    print("LEYA_B2B_BATCH_QUALITY_REVIEW_MODE_SKIP", payload_path.as_posix())
    raise SystemExit(0)
posts = payload.get("posts") or []
assert posts, f"No reviewed posts in {payload_path}"
batch_dates = []
for entry in posts:
    raw_date = str((entry.get("post") or {}).get("date") or "").replace("/", "-")
    try:
        batch_dates.append(date.fromisoformat(raw_date))
    except ValueError:
        pass
if batch_dates and max(batch_dates) < date(2026, 12, 31):
    print("LEYA_B2B_BATCH_QUALITY_LEGACY_SKIP", payload_path.as_posix())
    raise SystemExit(0)

def sentence_list(paragraphs: list[dict]) -> list[str]:
    return [
        part.strip()
        for row in paragraphs
        for part in re.split(r"(?<=[.!?])\s+", str(row.get("paragraph", "")))
        if len(part.strip()) > 40
    ]

def language_words(text: str) -> set[str]:
    return {word.lower() for word in re.findall(r"[A-Za-zÀ-ÿ]{5,}", text)}

for entry in posts:
    post = entry.get("post") or {}
    sections = post.get("sections") or {}
    editorial = post.get("editorial") or {}
    descriptions = editorial.get("description") or {}
    en = str(descriptions.get("en") or post.get("description") or "")
    es = str(descriptions.get("es") or "")
    # Description metadata must be a complete, concise sentence in each locale.
    assert 40 <= len(en) <= 160 and not re.search(r"[A-Za-z]-$", en), (post.get("slug"), "en description")
    assert 40 <= len(es) <= 160 and not re.search(r"[A-Za-z]-$", es), (post.get("slug"), "es description")
    overlap = language_words(en) & language_words(es)
    assert len(overlap) <= 3, (post.get("slug"), "mixed description", sorted(overlap))
    for locale in ("en", "es"):
        rows = sections.get(locale) or []
        assert len(rows) == 7, (post.get("slug"), locale, "seven sections required")
        assert all(len(str(row.get("paragraph", "")).strip()) >= 650 for row in rows), (post.get("slug"), locale, "short section")
        duplicates = [sentence for sentence, count in Counter(sentence_list(rows)).items() if count > 1]
        assert not duplicates, (post.get("slug"), locale, "repeated paragraph sentence", duplicates[:2])

translations = {str(row.get("route", "")).rstrip("/").split("/")[-1]: row for row in payload.get("translations") or []}
for entry in posts:
    slug = str((entry.get("post") or {}).get("slug", ""))
    translation = translations.get(slug)
    if translation:
        assert translation.get("description") == (entry.get("post") or {}).get("editorial", {}).get("description", {}).get("es"), (slug, "translation description mismatch")
        assert len(str(translation.get("description") or "")) <= 160, (slug, "translation description too long")

print("LEYA_B2B_BATCH_QUALITY_OK", payload_path.as_posix(), len(posts), "posts")

