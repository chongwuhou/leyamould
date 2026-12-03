"""Product-family catalogue normalization for the LEYA renderer.

D1 owns published family rows in production. This module applies the reviewed
route and field normalization while the state facade supplies the snapshot.
"""
from __future__ import annotations

import json
import re
from typing import Any, Mapping

CATALOG: dict = {}
STATE: dict = {}
CONTENT_POLICY: Any = None
PRODUCT_CONTENT_DRAFT: dict = {}
PRODUCT_ROUTE_BY_SLUG: dict = {}

def bind_state(values: Mapping[str, Any]) -> None:
    global CATALOG, STATE, CONTENT_POLICY, PRODUCT_CONTENT_DRAFT, PRODUCT_ROUTE_BY_SLUG
    CATALOG = values.get("CATALOG") if isinstance(values.get("CATALOG"), dict) else {}
    STATE = values.get("STATE") if isinstance(values.get("STATE"), dict) else {}
    CONTENT_POLICY = values.get("CONTENT_POLICY")
    PRODUCT_CONTENT_DRAFT = values.get("PRODUCT_CONTENT_DRAFT") if isinstance(values.get("PRODUCT_CONTENT_DRAFT"), dict) else {}
    PRODUCT_ROUTE_BY_SLUG = values.get("PRODUCT_ROUTE_BY_SLUG") if isinstance(values.get("PRODUCT_ROUTE_BY_SLUG"), dict) else {}

def published_content(row: object) -> dict:
    if not isinstance(row, dict):
        return {}
    content = row.get("content")
    return content if isinstance(content, dict) else {}

def build_catalog() -> list[dict]:
    """Build the public category registry from D1, with a clean source fallback.

    The checked-in catalogue supplies only the visual fallback for a clean
    checkout. Published D1 rows own the structured family content and may also
    introduce a new safe
    family; it receives the same category template instead of disappearing
    from menus and generated routes.
    """
    # Static catalogue data is useful for a clean local checkout only.  A
    # production build must not keep a deleted/unpublished family alive by
    # starting from the repository catalogue and overlaying D1 rows.
    rows = [] if CONTENT_POLICY.strict_d1 else json.loads(json.dumps(CATALOG.get("categories", [])))
    by_slug = {str(item.get("slug")): item for item in rows}
    for row in STATE.get("products", []):
        if not isinstance(row, dict):
            continue
        model = str(row.get("model") or "")
        content = published_content(row)
        item = by_slug.get(model)
        if item is None:
            item = by_slug.get(str(content.get("slug") or ""))
        if item is None and content:
            route = str(content.get("route") or f"/product/{model}.html").strip()
            # D1 stores the canonical product route with title-case family
            # slugs (for example /product/PET-Preform-Mould.html).  Route
            # ownership is still the D1 row; matching must therefore be
            # case-insensitive instead of silently dropping every family in
            # strict production builds.
            if re.fullmatch(r"/product/[a-z0-9][a-z0-9-]{1,63}\.html", route, re.IGNORECASE) and re.fullmatch(r"[a-z0-9][a-z0-9-]{1,63}", model, re.IGNORECASE):
                title = str(content.get("title") or content.get("name") or model.replace("-", " ").title()).strip()
                description = str(content.get("description") or content.get("short") or "Custom mould family for plastic packaging projects.").strip()
                item = {"slug": model, "title": title, "navTitle": str(content.get("navTitle") or title), "description": description,
                        "short": str(content.get("short") or description), "detail": str(content.get("detail") or description),
                        "meta": str(content.get("meta") or description), "route": route, "image": str(content.get("image") or ""),
                        "checks": content.get("checks") if isinstance(content.get("checks"), list) else []}
                rows.append(item)
                by_slug[model] = item
        if item is None or not content:
            continue
        for field in ("title", "titleEs", "navTitle", "navTitleEs", "description", "descriptionEs", "short", "shortEs", "detail", "detailEs", "meta", "metaEs", "body", "bodyEs", "sections", "sectionsEs", "faqs", "faqsEs", "projectBrief", "projectBriefEs", "image", "route"):
            if isinstance(content.get(field), str) and content[field].strip():
                item[field] = content[field].strip()
        for field in ("sections", "sectionsEs", "faqs", "faqsEs"):
            if isinstance(content.get(field), list):
                item[field] = content[field]
        for field in ("projectBrief", "projectBriefEs"):
            if isinstance(content.get(field), dict):
                item[field] = content[field]
        if isinstance(content.get("checks"), list):
            item["checks"] = [str(value).strip() for value in content["checks"] if str(value).strip()][:12]
        structured = content.get("structured") if isinstance(content.get("structured"), dict) else content.get("category")
        if isinstance(structured, dict):
            item["categoryCopy"] = structured
        structured_es = content.get("structuredEs") if isinstance(content.get("structuredEs"), dict) else content.get("categoryEs")
        if isinstance(structured_es, dict):
            item["categoryCopyEs"] = structured_es
    if not CONTENT_POLICY.strict_d1:
        # Make the clean checkout preview show the same reviewed FAQ contract
        # that the migration pack will write through the D1 admin endpoint.
        # Existing owner fields still win; this branch is never reachable in a
        # production snapshot build.
        for item in rows:
            draft = PRODUCT_CONTENT_DRAFT.get(str(item.get("slug") or ""))
            if not isinstance(draft, dict):
                continue
            for field in ("faqs", "faqsEs", "sections", "sectionsEs", "projectBrief", "projectBriefEs", "category", "categoryEs", "structured", "structuredEs"):
                if field not in item and field in draft:
                    item[field] = json.loads(json.dumps(draft[field]))
    # Route ownership is a code contract, not a mutable copy field.  Existing
    # families always use the manifest route; genuinely new D1 families may
    # introduce only a safe lowercase /product/<slug>.html route.
    for item in rows:
        slug = str(item.get("slug") or "").strip().lower()
        if slug in PRODUCT_ROUTE_BY_SLUG:
            item["slug"] = slug
            item["route"] = PRODUCT_ROUTE_BY_SLUG[slug]
    return rows


__all__ = ["bind_state", "published_content", "build_catalog"]


