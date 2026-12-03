#!/usr/bin/env python3
"""Conditionally publish the reviewed product-family content pack to D1.

Dry-run is the default. A real write requires ``--write --confirm`` and an
owner-supplied ``LEYA_ADMIN_TOKEN``. The script uses only the formal admin API;
it never talks to D1 directly and never writes generated HTML.
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
DRAFT_PATH = ROOT / "data" / "mould-product-content-draft.json"


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def merge_product(existing: dict, draft: dict) -> dict:
    """Fill missing reviewed fields while preserving every owner value."""
    result = copy.deepcopy(existing if isinstance(existing, dict) else {})
    for field in ("title", "titleEs", "description", "descriptionEs", "body", "bodyEs", "sections", "sectionsEs", "faqs", "faqsEs"):
        value = draft.get(field)
        current = result.get(field)
        if (current is None or current == "" or current == [] or current == {}) and value not in (None, "", [], {}):
            result[field] = copy.deepcopy(value)
    for source_field, draft_field in (("structured", "projectBrief"), ("structuredEs", "projectBriefEs")):
        structured = result.get(source_field)
        if not isinstance(structured, dict):
            alias = "category" if source_field == "structured" else "categoryEs"
            structured = copy.deepcopy(result.get(alias)) if isinstance(result.get(alias), dict) else {}
        if not structured.get("projectBrief") and isinstance(draft.get(draft_field), dict):
            structured["projectBrief"] = copy.deepcopy(draft[draft_field])
        if structured:
            result[source_field] = structured
            result["category" if source_field == "structured" else "categoryEs"] = copy.deepcopy(structured)
    return result


def request_json(url: str, token: str, method: str = "GET", payload: dict | None = None) -> dict:
    headers = {"Authorization": "Bearer " + token, "Accept": "application/json"}
    body = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        headers["X-XUYI-PUBLISH-INTENT"] = "explicit-owner-approval"
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = Request(url, data=body, headers=headers, method=method)
    try:
        with urlopen(req, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        raise RuntimeError(f"{method} {url} returned HTTP {exc.code}: {detail[:500]}") from exc
    except URLError as exc:
        raise RuntimeError(f"{method} {url} failed: {exc.reason}") from exc


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--origin", default=os.environ.get("LEYA_ADMIN_ORIGIN", "https://leyamould.com"))
    parser.add_argument("--write", action="store_true", help="send conditional updates to the formal admin endpoint")
    parser.add_argument("--confirm", action="store_true", help="required together with --write")
    args = parser.parse_args()
    if args.write and not args.confirm:
        parser.error("--write requires --confirm")
    token = os.environ.get("LEYA_ADMIN_TOKEN", "").strip()
    if args.write and not token:
        raise SystemExit("Refusing to write: LEYA_ADMIN_TOKEN is not set")
    draft = read_json(DRAFT_PATH)
    endpoint = args.origin.rstrip("/") + "/api/admin/product-content"
    if not token:
        print("DRY_RUN_ONLY: set LEYA_ADMIN_TOKEN for the owner-approved formal write")
        return 0
    current = request_json(endpoint, token)
    rows = {str(row.get("model")): row for row in current.get("items", []) if isinstance(row, dict)}
    changed = 0
    skipped = []
    for model, source in draft.items():
        row = rows.get(model)
        if not row:
            skipped.append((model, "missing D1 row; create is a separate human-reviewed action"))
            continue
        existing = row.get("content") if isinstance(row.get("content"), dict) else {}
        merged = merge_product(existing, source)
        if merged == existing:
            continue
        changed += 1
        print(("WRITE" if args.write else "PLAN"), model, "status=" + str(row.get("status") or "draft"))
        if args.write:
            result = request_json(endpoint, token, "POST", {"action": "save_product", "model": model, "status": row.get("status") or "draft", "content": merged})
            if not result.get("saved"):
                raise RuntimeError(f"D1 did not confirm save for {model}: {result}")
    print(f"PRODUCT_CONTENT_MIGRATION {'WRITE' if args.write else 'PLAN'} changed={changed} skipped={len(skipped)}")
    for model, reason in skipped:
        print("SKIP", model, reason)
    return 0


if __name__ == "__main__":
    sys.exit(main())


