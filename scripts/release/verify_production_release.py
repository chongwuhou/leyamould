#!/usr/bin/env python3
"""Read-only production release verification for LEYA MOULD.

The deployment is not considered complete until the public build metadata and
the R2 reference index are both reachable and describe the same revision.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG = json.loads((ROOT / "deployment/site.config.json").read_text(encoding="utf-8"))
INDEXING_APPROVED = CONFIG["site"].get("indexingApproved") is True
EXPECTED_META_PATH = ROOT / "dist" / "build-meta.json"

ORIGIN = os.environ.get("LEYA_SITE_ORIGIN", "https://leyamould.com").rstrip("/")
EXPECTED_SHA = os.environ.get("LEYA_RELEASE_SHA") or os.environ.get("GITHUB_SHA", "")
RETRY_DELAYS = (0, 2, 4, 8, 12)


def read_json(path: str) -> dict:
    last_error: Exception | None = None
    for attempt, delay in enumerate(RETRY_DELAYS, start=1):
        if delay:
            time.sleep(delay)
        request = urllib.request.Request(
            ORIGIN + path + ("&" if "?" in path else "?") + "release_audit=" + str(time.time_ns()),
            headers={"Cache-Control": "no-store", "User-Agent": "LEYA-Release-Audit/1.0"},
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                if response.status != 200:
                    raise RuntimeError(f"{path} returned HTTP {response.status}")
                value = json.load(response)
            if not isinstance(value, dict):
                raise RuntimeError(f"{path} did not return a JSON object")
            return value
        except urllib.error.HTTPError as error:
            last_error = error
            # Pages custom domains can briefly serve the previous deployment (or
            # a 404) while the new deployment propagates. Retry only transient
            # responses; a 4xx/5xx that persists will still fail the job.
            if error.code not in {404, 408, 429} and not 500 <= error.code < 600:
                break
        except (urllib.error.URLError, TimeoutError, RuntimeError, ValueError) as error:
            last_error = error
    raise RuntimeError(f"{path} is not readable after {len(RETRY_DELAYS)} attempts: {last_error}") from last_error


def read_text(path: str) -> str:
    request = urllib.request.Request(
        ORIGIN + path + ("&" if "?" in path else "?") + "release_audit=" + str(time.time_ns()),
        headers={"Cache-Control": "no-store", "User-Agent": "LEYA-Release-Audit/1.0"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        if response.status != 200:
            raise RuntimeError(f"{path} returned HTTP {response.status}")
        return response.read().decode("utf-8", "replace")


meta = None
index = None
revision_error = None
for attempt, delay in enumerate(RETRY_DELAYS, start=1):
    if delay:
        time.sleep(delay)
    meta = read_json("/build-meta.json")
    index = read_json("/r2-usage-index.json")
    if EXPECTED_SHA and meta.get("sourceRevision") != EXPECTED_SHA:
        revision_error = RuntimeError(
            "production source revision mismatch: expected " + EXPECTED_SHA +
            ", got " + str(meta.get("sourceRevision"))
        )
        continue
    if meta.get("publishRevision") != index.get("publishRevision"):
        revision_error = RuntimeError(
            "R2 reference index and build-meta revisions differ: build-meta="
            + str(meta.get("publishRevision")) + ", index=" + str(index.get("publishRevision"))
        )
        continue
    break
else:
    raise revision_error
if meta.get("siteOrigin") != ORIGIN:
    raise RuntimeError("build-meta site origin mismatch")
if meta.get("pagesProject") != "leyamould":
    raise RuntimeError("build-meta Pages project mismatch")
if meta.get("noindex") is not (not INDEXING_APPROVED):
    raise RuntimeError("production build indexing flag does not match site configuration")
robots = read_text("/robots.txt")
if INDEXING_APPROVED:
    if "Disallow: /" in robots or "Sitemap: " + ORIGIN + "/sitemap.xml" not in robots:
        raise RuntimeError("production robots.txt still blocks crawlers or lacks the sitemap")
else:
    if "Disallow: /" not in robots:
        raise RuntimeError("production robots.txt is open before indexing approval")
if index.get("site") != "leyamould" or index.get("schemaVersion") != 1:
    raise RuntimeError("R2 reference index identity/schema mismatch")
# The source workflow already builds from one reviewed D1 snapshot. Compare
# the deployed metadata with that exact artifact so an unrelated Pages build
# (for example a source-only fallback with zero business rows) cannot pass by
# sharing only the commit SHA. This is dynamic and contains no fixed inventory
# count; it follows the snapshot produced in this release.
if not EXPECTED_META_PATH.is_file():
    raise RuntimeError("local release metadata is missing")
expected = json.loads(EXPECTED_META_PATH.read_text(encoding="utf-8"))
for field in ("sourceRevision", "publishRevision", "fileCount", "modelReferenceCount", "publishedLocales", "contentCounts"):
    if meta.get(field) != expected.get(field):
        raise RuntimeError(
            "production build metadata mismatch for " + field + ": expected "
            + repr(expected.get(field)) + ", got " + repr(meta.get(field))
        )
references = index.get("references")
if not isinstance(references, dict):
    raise RuntimeError("R2 reference index is missing references")
from reviewed_media_gate import check_latest_public
check_latest_public(json.loads((ROOT / "_local_ops" / "build-snapshot.json").read_text(encoding="utf-8")), ORIGIN)
print(
    "LEYA_PRODUCTION_RELEASE_VERIFIED",
    "sourceRevision=" + str(meta.get("sourceRevision")),
    "publishRevision=" + str(meta.get("publishRevision")),
    "mediaReferences=" + str(len(references)),
)


