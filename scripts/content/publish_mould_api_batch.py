#!/usr/bin/env python3
"""Publish a reviewed LEYA mould batch through the formal media then D1 APIs."""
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
            "User-Agent": "LEYA-Mould-Reviewed-Batch/1.0",
            "Authorization": "Bearer " + token,
            "x-xuyi-publish-intent": INTENT,
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:2000]
        raise SystemExit(f"{path} HTTP {exc.code}: {detail}")


def resolve_media(batch: dict, batch_path: Path) -> list[dict]:
    result = []
    for item in batch.get("media") or []:
        row = dict(item)
        source = row.pop("sourcePath", None)
        if not row.get("contentBase64") and source:
            candidate = Path(str(source))
            if not candidate.is_absolute():
                candidate = batch_path.parent / candidate
            row["contentBase64"] = base64.b64encode(candidate.read_bytes()).decode("ascii")
        result.append(row)
    return result


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: publish_mould_api_batch.py <reviewed-payload.json>")
    token = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
    if not token:
        raise SystemExit("CLOUDFLARE_API_TOKEN unavailable")
    batch_path = Path(sys.argv[1]).resolve()
    payload = json.loads(batch_path.read_text(encoding="utf-8"))
    media = resolve_media(payload, batch_path)
    if not media:
        raise SystemExit("reviewed batch has no media")
    media_result = request_json("/api/admin/blog-media-batch", token, {"media": media})
    if media_result.get("success") is not True:
        raise SystemExit("R2 media upload was not confirmed: " + json.dumps(media_result, ensure_ascii=False))
    print("LEYA_MOULD_MEDIA_PUBLISHED", json.dumps(media_result, ensure_ascii=False, sort_keys=True))
    d1_payload = {
        "mode": "leya-mould",
        "posts": payload.get("posts") or [],
        "translations": payload.get("translations") or [],
        "indexCards": payload.get("indexCards") or [],
        "promoteDrafts": payload.get("promoteDrafts") is True,
    }
    result = request_json("/api/admin/blog-batch", token, d1_payload)
    if result.get("success") is not True:
        raise SystemExit("D1 article batch was not confirmed: " + json.dumps(result, ensure_ascii=False))
    print("LEYA_MOULD_BATCH_PUBLISHED", json.dumps(result, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()


