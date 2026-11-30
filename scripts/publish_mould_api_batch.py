#!/usr/bin/env python3
"""Publish a pre-reviewed LEYA mould Blog API payload through CI.

This is the same two-step path used by the water-cup project: upload the
reviewed covers to R2 first, then conditionally write the complete multilingual
payload through the generic D1 Blog batch endpoint. It never edits dist/ or
calls a date-specific endpoint.
"""
from __future__ import annotations

import base64
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path


ORIGIN = os.environ.get("LEYA_SITE_ORIGIN", "https://leyamould.com").rstrip("/")
INTENT = "explicit-owner-approval"


def request_json(path: str, token: str, payload: dict) -> dict:
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    request = urllib.request.Request(
        ORIGIN + path,
        data=body,
        method="POST",
        headers={
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": "LEYA-Mould-Reviewed-Blog-Batch/1.0",
            "X-XUYI-PUBLISH-INTENT": INTENT,
            "Authorization": "Bearer " + token,
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", "replace")[:1200]
        raise SystemExit(f"LEYA request {path} HTTP {error.code}: {detail}")


def validate_payload(payload: dict) -> None:
    if payload.get("mode") != "leya-mould":
        raise SystemExit("This batch is reserved for the LEYA mould D1 renderer")
    posts = payload.get("posts")
    translations = payload.get("translations")
    cards = payload.get("indexCards")
    if not isinstance(posts, list) or len(posts) != 3:
        raise SystemExit("Expected exactly three reviewed posts")
    if not isinstance(translations, list) or not isinstance(cards, list):
        raise SystemExit("Mould article batches must carry list-shaped optional translation fields")
    slugs = set()
    for item in posts:
        slug = str(item.get("slug") or "")
        post = item.get("post") or {}
        if not slug or slug in slugs or post.get("slug") != slug:
            raise SystemExit("Duplicate or invalid slug: " + slug)
        slugs.add(slug)
        if len(post.get("sections") or []) != 7 or len(post.get("checklist") or []) != 10 or len(post.get("faqs") or []) != 4:
            raise SystemExit("Article structure is incomplete: " + slug)
        if len((post.get("editorial") or {}).get("sections", {}).get("es", [])) != 7:
            raise SystemExit("Spanish editorial is incomplete: " + slug)
        if len((post.get("editorial") or {}).get("faqs", {}).get("es", [])) != 4:
            raise SystemExit("Spanish FAQ is incomplete: " + slug)
        if len((post.get("editorial") or {}).get("products", [])) != 3:
            raise SystemExit("Product links are incomplete: " + slug)


def media_payload(payload_path: Path, payload: dict) -> list[dict]:
    result = []
    for item in payload["posts"]:
        path = str((item.get("post") or {}).get("cover") or "")
        if not path.startswith("/media/blog/") or not path.endswith(".webp"):
            raise SystemExit("Invalid R2 cover path: " + path)
        filename = path.rsplit("/", 1)[-1]
        local = payload_path.parent / filename
        if not local.is_file():
            raise SystemExit("Missing reviewed cover: " + str(local))
        raw = local.read_bytes()
        if not 30_000 <= len(raw) <= 350 * 1024:
            raise SystemExit(f"Cover size outside 30-350 KB: {local} ({len(raw)} bytes)")
        result.append({"path": path, "contentType": "image/webp", "contentBase64": base64.b64encode(raw).decode("ascii")})
    return result


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: publish_mould_api_batch.py <payload.json>")
    token = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
    if not token:
        raise SystemExit("CLOUDFLARE_API_TOKEN is unavailable")
    path = Path(sys.argv[1]).resolve()
    payload = json.loads(path.read_text(encoding="utf-8"))
    validate_payload(payload)
    # The mould batch may contain an older D1 draft created by a reviewed
    # import. Promote the exact owner-approved post through the normal Blog
    # editor endpoint first; the batch endpoint then writes the Spanish
    # translations and index cards idempotently.
    promoted = []
    for item in payload["posts"]:
        result = request_json("/api/admin/blog", token, {"action": "publish", "post": item["post"]})
        if result.get("saved") is not True or result.get("status") != "published":
            raise SystemExit("D1 mould article promotion was not confirmed: " + str(item.get("slug")))
        promoted.append(str(item.get("slug")))
    print("LEYA_MOULD_DRAFTS_PROMOTED", json.dumps(promoted, ensure_ascii=False))
    media_result = request_json("/api/admin/blog-media-batch", token, {"media": media_payload(path, payload)})
    if media_result.get("success") is not True:
        raise SystemExit("R2 upload was not confirmed")
    print("LEYA_BLOG_MEDIA_UPLOADED", json.dumps(media_result, ensure_ascii=False, sort_keys=True))
    result = request_json("/api/admin/blog-batch", token, payload)
    if result.get("success") is not True:
        raise SystemExit("D1 batch publication was not confirmed")
    print("LEYA_BLOG_BATCH_PUBLISHED", json.dumps(result, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()

