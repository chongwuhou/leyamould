#!/usr/bin/env python3
"""One-time, guarded repair of the three 2026-12-18 LEYA article routes."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path

ORIGIN = os.environ.get("LEYA_SITE_ORIGIN", "https://leyamould.com").rstrip("/")
TOKEN = os.environ.get("LEYA_ADMIN_TOKEN", "").strip()
BATCH = Path("content_batches/2026-12-18-b2b-procurement-articles/payload.json")

if not TOKEN:
    raise SystemExit("Refusing to write: LEYA_ADMIN_TOKEN is not configured")


def request_json(path: str, method: str = "GET", payload: dict | None = None, explicit: bool = False) -> dict:
    headers = {
        "Accept": "application/json",
        "Authorization": "Bearer " + TOKEN,
        "User-Agent": "LEYA-Mould-Reviewed-Article-Repair/1.0",
    }
    body = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if explicit:
        headers["x-xuyi-publish-intent"] = "explicit-owner-approval"
    request = urllib.request.Request(ORIGIN + path, method=method, headers=headers, data=body)
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:1000]
        raise SystemExit(f"{method} {path} HTTP {exc.code}: {detail}") from exc


def canonical(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def old_route_variant(value: object) -> object:
    raw = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return json.loads(raw.replace("/product/Flip-top-caps-mould", "/product/Flip-top-cap-mould"))


def content_fields(post: dict) -> dict:
    return {key: value for key, value in post.items() if key not in {
        "status", "updated_at", "published_at", "has_draft", "isDraftVersion"
    }}


payload = json.loads(BATCH.read_text(encoding="utf-8"))
posts = payload.get("posts") or []
translations = payload.get("translations") or []
if len(posts) != 3 or len(translations) != 3:
    raise SystemExit("Unexpected repair payload size")

for entry in posts:
    slug = str(entry["slug"])
    reviewed = entry["post"]
    current = request_json("/api/admin/blog?slug=" + urllib.request.quote(slug)).get("post")
    if not isinstance(current, dict):
        raise SystemExit("Missing live article: " + slug)
    expected_old = old_route_variant(reviewed)
    if canonical(content_fields(current)) != canonical(content_fields(expected_old)):
        raise SystemExit("Live article differs outside the known route repair: " + slug)

for entry in posts:
    slug = str(entry["slug"])
    reviewed = entry["post"]
    saved = request_json("/api/admin/blog", "POST", {"action": "save", "post": reviewed})
    if saved.get("liveUnchanged") is not True:
        raise SystemExit("Draft guard was not confirmed: " + slug)
    published = request_json(
        "/api/admin/blog",
        "POST",
        {"action": "publish", "post": reviewed, "editorialApproved": True},
        explicit=True,
    )
    if published.get("status") != "published":
        raise SystemExit("English publish was not confirmed: " + slug)

all_translations = request_json("/api/admin/page-translations").get("items") or []
for entry in translations:
    slug = str(entry["route"]).split("/")[2]
    desired = {
        "title": entry["title"],
        "description": entry["description"],
        "mainHtml": entry["mainHtml"],
    }
    route = "/news/" + slug + ".html"
    matches = [row for row in all_translations if row.get("route") == route and row.get("locale") == "es"]
    if len(matches) != 1:
        raise SystemExit("Expected one Spanish translation override: " + slug)
    current_obj = matches[0].get("content")
    expected_old = old_route_variant(desired)
    if canonical(current_obj) != canonical(expected_old):
        raise SystemExit("Spanish translation differs outside the known route repair: " + slug)
    old_raw = json.dumps(expected_old, ensure_ascii=False, separators=(",", ":"))
    result = request_json(
        "/api/admin/page-translations",
        "POST",
        {
            "action": "bulk-update",
            "items": [{
                "route": entry["route"],
                "locale": "es",
                "title": desired["title"],
                "description": desired["description"],
                "mainHtml": desired["mainHtml"],
                "expectedTranslatedJson": old_raw,
            }],
        },
    )
    if result.get("saved") is not True or result.get("count") != 1:
        raise SystemExit("Spanish translation publish was not confirmed: " + slug)

print("LEYA_ARTICLE_ROUTE_REPAIR_CONFIRMED", json.dumps({
    "slugs": [str(item["slug"]) for item in posts],
    "languages": ["en", "es"],
}, ensure_ascii=False, sort_keys=True))
