#!/usr/bin/env python3
"""Publish a reviewed LEYA mould batch through the formal media then D1 APIs."""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
from urllib.parse import urlsplit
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


def report_build(required: bool) -> None:
    target = os.environ.get("GITHUB_OUTPUT")
    if target:
        with open(target, "a", encoding="utf-8") as stream:
            stream.write("build_required=" + ("true" if required else "false") + "\n")



def apply_reviewed_editorial_approval(payload: dict, raw_approval: str) -> dict:
    """Turn a reviewed editorial plan into apply only from the exact plan receipt."""
    if not raw_approval:
        return payload
    if len(raw_approval) > 50000 or payload.get("mode") != "reviewed-editorial-fields-v1" or payload.get("action") != "plan":
        raise SystemExit("Editorial approval must target the exact reviewed plan file")
    if "approval" in payload or "approvalDigest" in payload:
        raise SystemExit("Editorial plan must not contain an approval receipt")
    try:
        receipt = json.loads(raw_approval)
    except json.JSONDecodeError as exc:
        raise SystemExit("Editorial approval is not valid JSON") from exc
    if not isinstance(receipt, dict) or set(receipt) != {"approval", "approvalDigest"}:
        raise SystemExit("Editorial approval must contain only approval and approvalDigest")
    approval = receipt["approval"]
    digest = receipt["approvalDigest"]
    if not isinstance(approval, dict) or not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise SystemExit("Editorial approval receipt has an invalid shape")
    return {**payload, "action": "apply", "approval": approval, "approvalDigest": digest}


def reviewed_editorial_fields_mode(payload: dict, token: str) -> None:
    if payload.get("mode") != "reviewed-editorial-fields-v1":
        raise SystemExit("Unexpected reviewed editorial mode")
    if payload.get("action") not in ("plan", "apply"):
        raise SystemExit("A reviewed editorial plan or approved apply is required")
    if payload.get("action") == "plan" and ("approval" in payload or "approvalDigest" in payload):
        raise SystemExit("Editorial plan must not contain an approval receipt")
    result = request_json("/api/admin/blog-batch", token, payload)
    if result.get("success") is not True or result.get("action") != payload.get("action"):
        raise SystemExit("Reviewed editorial operation not confirmed: " + json.dumps(result, ensure_ascii=False))
    print("LEYA_REVIEWED_EDITORIAL_" + str(payload["action"]).upper(),
          json.dumps(result, ensure_ascii=False, sort_keys=True))
    if payload.get("action") == "apply":
        if result.get("changed") != 1 or not isinstance(result.get("publishRevision"), int):
            raise SystemExit("Reviewed editorial patch was not committed exactly once")
        report_build(True)
    else:
        report_build(False)


def apply_reviewed_editorial_content_approval(payload: dict, raw_approval: str) -> dict:
    """Attach the exact owner-reviewed multi-paragraph plan receipt."""
    if len(raw_approval) > 50000 or payload.get("mode") != "reviewed-editorial-content-v1" or payload.get("action") != "plan":
        raise SystemExit("Editorial content approval must target the exact reviewed plan file")
    if "approval" in payload or "approvalDigest" in payload:
        raise SystemExit("Editorial content plan must not contain an approval receipt")
    try:
        receipt = json.loads(raw_approval)
    except json.JSONDecodeError as exc:
        raise SystemExit("Editorial content approval is not valid JSON") from exc
    if not isinstance(receipt, dict) or set(receipt) != {"approval", "approvalDigest"}:
        raise SystemExit("Editorial content approval must contain only approval and approvalDigest")
    approval, digest = receipt["approval"], receipt["approvalDigest"]
    if not isinstance(approval, dict) or not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise SystemExit("Editorial content approval receipt has an invalid shape")
    return {**payload, "action": "apply", "approval": approval, "approvalDigest": digest}


def reviewed_editorial_content_mode(payload: dict, token: str) -> None:
    if payload.get("mode") != "reviewed-editorial-content-v1" or payload.get("action") not in ("plan", "apply"):
        raise SystemExit("A reviewed editorial content plan or approved apply is required")
    result = request_json("/api/admin/blog-batch", token, payload)
    if result.get("success") is not True or result.get("action") != payload.get("action"):
        raise SystemExit("Reviewed editorial content operation not confirmed: " + json.dumps(result, ensure_ascii=False))
    print("LEYA_REVIEWED_EDITORIAL_CONTENT_" + str(payload["action"]).upper(),
          json.dumps(result, ensure_ascii=False, sort_keys=True))
    if payload.get("action") == "apply":
        if result.get("changed") != len(payload.get("items") or []) or not isinstance(result.get("publishRevision"), int):
            raise SystemExit("Reviewed editorial content patch was not committed exactly once")
        report_build(True)
    else:
        report_build(False)

def reviewed_media_mode(payload: dict, token: str) -> None:
    # An owner-reviewed apply carries the exact prior preview receipt. Plan
    # never triggers a build; this mode never uploads or replaces R2 bytes.
    if payload.get("action") not in ("plan", "apply"):
        raise SystemExit("A reviewed media plan or approved apply is required")
    if payload["action"] == "apply" and not isinstance(payload.get("approval"), dict):
        raise SystemExit("An actual reviewed plan receipt is required for apply")
    result = request_json("/api/admin/blog-batch", token, payload)
    if result.get("success") is not True or result.get("action") != payload["action"]:
        raise SystemExit("Reviewed media operation not confirmed")
    print("LEYA_REVIEWED_MEDIA_" + payload["action"].upper(), json.dumps(result, ensure_ascii=False, sort_keys=True))
    if payload["action"] == "apply":
        if result.get("verified") is not True or not isinstance(result.get("changed"), int):
            raise SystemExit("Media publication not independently read back")
        report_build(result["changed"] > 0)
    else:
        report_build(False)


def _safe_https(url: object) -> bool:
    if not isinstance(url, str) or not url.startswith("https://") or re.search(r"[\\\s\x00-\x1f]", url):
        return False
    try:
        parsed = urlsplit(url)
        return bool(parsed.hostname and re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", parsed.hostname, re.I)
                    and not re.search(r"(?:^|\.)(localhost|local|internal|invalid|test)$", parsed.hostname, re.I)
                    and not (parsed.username or parsed.password or parsed.port or parsed.query or parsed.fragment))
    except ValueError:
        return False


def _review_credit(credit: object) -> bool:
    if not isinstance(credit, dict) or set(credit) != {"title", "author", "sourceUrl", "license", "licenseUrl", "changes", "boundary", "visualReview", "fit"}:
        return False
    def text(value, limit):
        return isinstance(value, str) and 2 <= len(value) <= limit and value == value.strip() and not re.search(r"[<>\x00-\x1f\x7f]", value)
    licenses = {"CC0 1.0": "https://creativecommons.org/publicdomain/zero/1.0/"}
    for code, path in (("CC BY ", "by"), ("CC BY-SA ", "by-sa")):
        for number in ("2.0", "2.5", "3.0", "4.0"):
            licenses[code + number] = f"https://creativecommons.org/licenses/{path}/{number}/"
    license = credit.get("license")
    return (text(credit["title"], 300) and text(credit["author"], 300) and _safe_https(credit["sourceUrl"])
            and ((license in ("Owner-authorized", "Public domain") and credit["licenseUrl"] is None)
                 or (license in licenses and credit["licenseUrl"] == licenses[license]))
            and credit["fit"] == "approved"
            and all(isinstance(credit[k], dict) and set(credit[k]) == {"en", "es"}
                    and all(text(v, 800) for v in credit[k].values()) for k in ("changes", "boundary", "visualReview")))


def _review_webp(data: bytes) -> bool:
    if not (30000 <= len(data) <= 350 * 1024 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"
            and int.from_bytes(data[4:8], "little") + 8 == len(data)):
        return False
    dims, index, picture = [], 12, False
    while index + 8 <= len(data):
        kind, size = data[index:index+4], int.from_bytes(data[index+4:index+8], "little")
        start = index+8
        if start+size > len(data):
            return False
        v = data[start:start+size]
        if kind == b"VP8X" and size == 10:
            dims.append((1+int.from_bytes(v[4:7],"little"), 1+int.from_bytes(v[7:10],"little")))
        if kind == b"VP8 " and size >= 10 and v[3:6] == b"\x9d\x01\x2a":
            picture=True
            dims.append((int.from_bytes(v[6:8],"little") & 16383, int.from_bytes(v[8:10],"little") & 16383))
        if kind == b"VP8L" and size >= 5 and v[0] == 47:
            picture=True
            packed = int.from_bytes(v[1:5],"little")
            dims.append((1+(packed & 16383), 1+((packed >> 14) & 16383)))
        index = start + size + size % 2
    return picture and bool(dims) and all(size == (1200, 800) for size in dims)


def validate_new_news_media(payload: dict, media: list[dict]) -> bool:
    # Existing unchanged legacy reruns remain D1-only and never resurrect a
    # missing or previously owner-replaced R2 image without fresh review.
    news = [item for item in payload.get("posts", []) if (item.get("post", {}).get("editorial", {}).get("category") or item.get("post", {}).get("category")) == "news"]
    if not news:
        return True
    if not any(item.get("mediaReview") for item in news):
        return False
    seen, hashes = set(), set()
    for item in news:
        review = item.get("mediaReview")
        if not isinstance(review, dict) or set(review)!={"slug","current","credit","expectedDisclosure"} or review.get("slug") != item["slug"] or not _review_credit(review.get("credit")) or review["expectedDisclosure"]!=item["post"].get("imageDisclosure"):
            raise SystemExit("New News requires explicit, approved cover attribution and visual review")
        post=item["post"];editorial=post.get("editorial") or {}
        if (post.get("cover") != editorial.get("cover") or post.get("image") != editorial.get("image")
            or post.get("alt") != editorial.get("alt") or post.get("imageDisclosure") != editorial.get("imageDisclosure")
            or post.get("evidenceSources") != editorial.get("evidenceSources")):
            raise SystemExit("New News media fields must mirror the bilingual owner source")
        identity = review.get("current", {})
        if set(identity)!={"path","sha256"} or not re.fullmatch(r"/media/blog/[a-z0-9_-]{20,70}\.webp",str(identity.get("path"))) or not re.fullmatch(r"[a-f0-9]{64}",str(identity.get("sha256"))) or identity["path"] in seen or identity["sha256"] in hashes or identity["path"] != item["post"].get("cover") or identity["path"] != item["post"].get("image"):
            raise SystemExit("Different News articles require distinct, matching reviewed covers")
        seen.add(identity["path"]); hashes.add(identity["sha256"])
        candidate = [row for row in media if row.get("path") == identity["path"]]
        if len(candidate) != 1 or candidate[0].get("contentType") != "image/webp":
            raise SystemExit("Reviewed local News cover row does not match")
        data=base64.b64decode(candidate[0]["contentBase64"], validate=True)
        if hashlib.sha256(data).hexdigest() != identity["sha256"] or not _review_webp(data):
            raise SystemExit("Reviewed local News cover bytes or dimensions do not match")
    if {row.get("path") for row in media} != seen:
        raise SystemExit("Media outside the reviewed News inventory")
    return True


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: publish_mould_api_batch.py <reviewed-payload.json>")
    token = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
    if not token:
        raise SystemExit("CLOUDFLARE_API_TOKEN unavailable")
    batch_path = Path(sys.argv[1]).resolve()
    payload = json.loads(batch_path.read_text(encoding="utf-8"))
    approval = os.environ.get("LEYA_REVIEWED_MEDIA_APPROVAL", "").strip()
    editorial_approval = os.environ.get("LEYA_REVIEWED_EDITORIAL_APPROVAL", "").strip()
    if payload.get("mode") == "reviewed-editorial-fields-v1":
        payload = apply_reviewed_editorial_approval(payload, editorial_approval)
        reviewed_editorial_fields_mode(payload, token)
        return
    if payload.get("mode") == "reviewed-editorial-content-v1":
        if approval:
            raise SystemExit("Reviewed media approval must target a media payload")
        if editorial_approval:
            payload = apply_reviewed_editorial_content_approval(payload, editorial_approval)
        reviewed_editorial_content_mode(payload, token)
        return
    if payload.get("mode") == "reviewed-media-fields-v1":
        if editorial_approval:
            raise SystemExit("Reviewed editorial approval must target an editorial payload")
        if approval:
            if len(approval) > 50000 or payload.get("action") != "plan" or "approval" in payload:
                raise SystemExit("Approved apply must target the exact reviewed plan file")
            payload = {**payload, "action": "apply", "approval": json.loads(approval)}
        reviewed_media_mode(payload, token)
        return
    if approval or editorial_approval:
        raise SystemExit("Reviewed approval must target its reviewed payload")
    media = resolve_media(payload, batch_path)
    if validate_new_news_media(payload, media):
        if not media:
            raise SystemExit("reviewed batch has no media")
        media_result = request_json("/api/admin/blog-media-batch", token, {"media": media})
        if media_result.get("success") is not True:
            raise SystemExit("R2 media upload was not confirmed: " + json.dumps(media_result, ensure_ascii=False))
        print("LEYA_MOULD_MEDIA_PUBLISHED", json.dumps(media_result, ensure_ascii=False, sort_keys=True))
    else:
        print("LEYA_MOULD_LEGACY_RERUN_D1_ONLY")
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
    report_build(True)


if __name__ == "__main__":
    main()



