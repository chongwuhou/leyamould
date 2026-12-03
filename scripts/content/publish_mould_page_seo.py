#!/usr/bin/env python3
"""Conditionally fill missing LEYA page SEO keyword coverage through CMS."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

TARGETS = {
    "/": {
        "title_suffix": "Plastic Mold Maker",
        "description_suffix": "Plastic mold maker and injection mold review for global packaging projects.",
    },
    "/products/": {
        "title_suffix": "Plastic Mold Manufacturer",
        "description_suffix": "Plastic mold and injection mold families for bottle-cap packaging projects.",
    },
    "/Plastic-cap-mold.html": {
        "title_suffix": "Plastic Mold Manufacturer",
        "description_suffix": "Plastic mold maker for injection moulding, closure tooling and buyer-led trial review.",
    },
}


def request_json(url: str, token: str, method: str = "GET", payload: dict | None = None) -> dict:
    headers = {"Authorization": "Bearer " + token, "Accept": "application/json"}
    body = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        headers["X-XUYI-PUBLISH-INTENT"] = "explicit-owner-approval"
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    try:
        with urlopen(Request(url, data=body, headers=headers, method=method), timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError) as exc:
        detail = exc.read().decode("utf-8", "replace")[:500] if isinstance(exc, HTTPError) else str(exc)
        raise RuntimeError(f"{method} {url} failed: {detail}") from exc


def improved(row: dict, target: dict) -> dict:
    out = dict(row)
    title = str(out.get("seoTitle") or "").strip()
    description = str(out.get("metaDescription") or "").strip()
    if "mold" not in title.lower() and "mould" not in title.lower():
        title = (title + " | " if title else "LEYA MOULD | ") + target["title_suffix"]
    if not all(term in description.lower() for term in ("plastic mold", "injection mold")):
        description = (description + " " if description else "LEYA MOULD: ") + target["description_suffix"]
    out["seoTitle"] = title[:90]
    out["metaDescription"] = description[:240]
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--origin", default=os.environ.get("LEYA_ADMIN_ORIGIN", "https://leyamould.com"))
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--confirm", action="store_true")
    args = parser.parse_args()
    if args.write and not args.confirm:
        parser.error("--write requires --confirm")
    token = os.environ.get("LEYA_ADMIN_TOKEN", "").strip()
    if args.write and not token:
        raise SystemExit("Refusing to write: LEYA_ADMIN_TOKEN is not set")
    if not token:
        print("DRY_RUN_ONLY: set LEYA_ADMIN_TOKEN for the owner-approved formal write")
        return 0
    endpoint = args.origin.rstrip("/") + "/api/admin/pages"
    current = request_json(endpoint, token)
    pages = current.get("pages") if isinstance(current.get("pages"), list) else []
    changed = []
    payload_pages = []
    for row in pages:
        route = str(row.get("route") or "")
        value = improved(row, TARGETS[route]) if route in TARGETS else dict(row)
        payload_pages.append(value)
        if value != row:
            changed.append(route)
    print("PLAN" if not args.write else "WRITE", "routes=" + ",".join(changed), "count=" + str(len(changed)))
    if args.write and changed:
        result = request_json(endpoint, token, "POST", {"action": "save_pages", "pages": payload_pages})
        if not result.get("saved"):
            raise RuntimeError("CMS did not confirm page SEO save: " + repr(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())


