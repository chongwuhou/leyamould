"""News listing and editorial index domain."""
from __future__ import annotations
from contextvars import ContextVar
import json
import re


from .context_binding import bind_context
from seo_schema import article_review_date

def localized_item_text(item: dict, locale: str, field: str) -> str:
    """Read an article's translated field without replacing CMS-owned values."""
    if locale == "es":
        value = item.get(field + "Es") or ("" if _domain_state().CONTENT_POLICY.strict_d1 else item.get(field, ""))
        # D1 summaries/titles can contain the same legacy mixed-language
        # fragments as the rich editorial branch.  Apply the reviewed Spanish
        # glossary at the final render boundary so listing cards and the
        # Article schema cannot expose an English fallback.
        return _domain_state().spanish_ui_text(value)
    return item.get(field, "")

def effective_news_items(category: str = "news") -> list[dict]:
    """Project reviewed mould editorial (or a matching D1 row) into cards.

    The registry is the auditable source fallback for this site. A D1 row only
    replaces it when it carries the same reviewed rich article payload; an
    unrelated water-cup Blog snapshot must never erase mould news.
    """
    # The checked-in editorial registry is a local fixture only.  In a strict
    # production build the published D1 rows are the complete list; no deleted
    # or unpublished article may be resurrected from the repository.
    reviewed = [] if _domain_state().CONTENT_POLICY.strict_d1 else _domain_state().editorial_news_items(category)
    rows = _domain_state().STATE.get("blogPosts") if isinstance(_domain_state().STATE.get("blogPosts"), list) else []
    mapped = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        # The build-snapshot endpoint normally flattens the published
        # `content_json` object. During a Pages/Functions rollout, however,
        # one build can briefly receive the older row-shaped response (or a
        # batch wrapper with a nested `post`). Normalize both shapes here so
        # the public News hub never silently falls back to the old 12-card
        # repository fixture while the detail routes are already live.
        d1_editorial = row.get("editorial") if isinstance(row.get("editorial"), dict) else None
        source = dict(row)
        for nested_key in ("post", "content"):
            nested = row.get(nested_key)
            if isinstance(nested, dict):
                source = {**source, **nested}
        raw_content = row.get("content_json")
        if isinstance(raw_content, dict):
            nested = raw_content
        elif isinstance(raw_content, str) and raw_content.strip():
            try:
                nested = json.loads(raw_content)
            except (TypeError, ValueError):
                nested = None
        else:
            nested = None
        if isinstance(nested, dict):
            source = {**source, **nested}
            # Some early batch exports wrapped the article one level deeper.
            if isinstance(nested.get("post"), dict):
                source = {**source, **nested["post"]}
        slug = str(source.get("slug") or row.get("slug") or "")
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            continue
        editorial_candidate = source.get("editorial") if isinstance(source.get("editorial"), dict) else {}
        def article_text(value, default=""):
            if isinstance(value, dict):
                return str(value.get("en") or value.get("es") or default).strip()
            return str(value or default).strip()
        title = article_text(source.get("title"), article_text(editorial_candidate.get("title")))
        summary = article_text(source.get("summary") or source.get("description"), article_text(editorial_candidate.get("description") or editorial_candidate.get("intro")))
        if not title or not summary:
            continue
        date = str(source.get("date") or source.get("publishedAt") or source.get("published_at") or source.get("updated_at") or "")[:10].replace("-", "/")
        image_src = str(source.get("image") or source.get("cover") or "/assets/mould-news-placeholder.svg")
        d1_editorial = source.get("editorial") if isinstance(source.get("editorial"), dict) else None
        editorial = d1_editorial or ({} if _domain_state().CONTENT_POLICY.strict_d1 else _domain_state().EDITORIAL_BY_SLUG.get(slug))
        d1_category = str((editorial or {}).get("category") or source.get("category") or "news").strip().lower()
        machine_categories = {"machine", "machines", "cap-machine", "bottle-cap-machine", "capabilities"}
        if category == "news":
            # Treat unknown/legacy labels as News unless they explicitly
            # identify the machine section. This keeps a newly published D1
            # article visible on /news/ during schema migrations.
            if d1_category in machine_categories:
                continue
        elif d1_category not in machine_categories:
            continue
        if not editorial:
            # New D1 articles do not need a Python registry entry.  The shared
            # detail template can still render a safe structured brief until
            # the editor adds richer sections.
            editorial = {"slug": slug, "category": category, "intro": {"en": summary, "es": str(source.get("summaryEs") or summary)}, "sections": {"en": [], "es": []}, "checklist": {"en": [], "es": []}, "faqs": {"en": [], "es": []}, "products": [], "related": [], "evidenceSources": []}
        raw_alt = source.get("alt")
        raw_alt_es = source.get("altEs") or source.get("alt_es")
        if isinstance(raw_alt, dict):
            raw_alt_es = raw_alt_es or raw_alt.get("es")
            raw_alt = raw_alt.get("en") or raw_alt.get("es")
        if isinstance(raw_alt_es, dict):
            raw_alt_es = raw_alt_es.get("es") or raw_alt_es.get("en")
        raw_intro = source.get("intro") or row.get("intro") or editorial_candidate.get("intro")
        intro = article_text(raw_intro, "")
        raw_intro_es = (source.get("introEs") or source.get("intro_es")
                        or row.get("introEs") or row.get("intro_es"))
        if not raw_intro_es and isinstance(raw_intro, dict):
            raw_intro_es = raw_intro.get("es")
        intro_es = article_text(raw_intro_es, "")
        mapped.append({
            "slug": slug, "title": title,
            # The snapshot can flatten the reviewed bilingual fields inside
            # content_json/post. Read the normalized source first; using only
            # the outer row silently erased titleEs/summaryEs/introEs for new articles.
            "titleEs": str(source.get("titleEs") or source.get("title_es")
                           or row.get("titleEs") or row.get("title_es") or ""),
            "date": date, "image": image_src, "summary": summary,
            "summaryEs": str(source.get("summaryEs") or source.get("summary_es")
                             or row.get("summaryEs") or row.get("summary_es") or ""),
            "intro": intro, "introEs": intro_es,
            "alt": str(raw_alt or title).strip(), "altEs": str(raw_alt_es or title).strip(),
            "editorial": editorial,
            "lastReviewed": source.get("lastReviewed") or "",
            "dateModified": source.get("dateModified") or "",
        })
    if reviewed:
        # Keep the full 24-article registry in the archive. A partial D1
        # snapshot may contain owner-edited rows for only some slugs; those
        # rows override their own fields, while the remaining reviewed items
        # must not silently disappear from the list or routes.
        overrides = {row["slug"]: row for row in mapped}
        merged = []
        for base in reviewed:
            value = dict(base)
            if base["slug"] in overrides:
                value.update({key: overrides[base["slug"]][key] for key in ("title", "titleEs", "date", "image", "summary", "summaryEs", "alt", "altEs") if overrides[base["slug"]].get(key)})
                value["editorial"] = overrides[base["slug"]].get("editorial") or base.get("editorial")
                for key in ("lastReviewed", "dateModified"):
                    if overrides[base["slug"]].get(key):
                        value[key] = overrides[base["slug"]][key]
            merged.append(value)
        known = {row["slug"] for row in merged}
        merged.extend(row for row in mapped if row["slug"] not in known)
        merged.sort(key=lambda row: (str(row.get("date") or ""), str(row.get("slug") or "")), reverse=True)
        return merged
    if mapped:
        return mapped
    # A strict D1 build must fail its completeness gate rather than resurrect
    # deleted/unpublished repository articles from a static fixture.
    return [] if _domain_state().CONTENT_POLICY.strict_d1 else (_domain_state().NEWS_ITEMS if category == "news" else _domain_state().MACHINE_NEWS_ITEMS)

def published_editorial_by_slug() -> dict[str, dict]:
    """Return the editorial index for the *current* build projection.

    The old renderer looked up article metadata from the checked-in editorial
    registry even after a strict D1 snapshot had supplied a different set of
    published rows. That made article detection, canonical images, route
    selection and last-modified dates disagree with the News cards. Keep the
    registry as a local-preview fallback only; production derives this index
    from the same effective D1 projection used by the page renderer.
    """
    index: dict[str, dict] = {}
    for category in ("news", "machine"):
        for item in effective_news_items(category):
            slug = str(item.get("slug") or "").strip()
            if not slug:
                continue
            editorial = item.get("editorial") if isinstance(item.get("editorial"), dict) else {}
            row = dict(editorial)
            row.setdefault("slug", slug)
            row.setdefault("category", category)
            for key in ("title", "titleEs", "summary", "summaryEs", "image", "alt", "altEs"):
                if item.get(key) and key not in row:
                    row[key] = item[key]
            # Dates describe the same published row and visible article;
            # retain its nested review/explicit modification as separate facts.
            row["date"] = item.get("date") or row.get("date", "")
            row["lastReviewed"] = article_review_date(item)
            if item.get("dateModified"):
                row["dateModified"] = item["dateModified"]
            index[slug] = row
    if index or _domain_state().CONTENT_POLICY.strict_d1:
        return index
    # Local clean-checkout previews retain the reviewed source registry so
    # historical tools that render without a snapshot remain deterministic.
    return dict(_domain_state().EDITORIAL_BY_SLUG)

def published_editorial_for_slug(slug: str) -> dict:
    return published_editorial_by_slug().get(str(slug or "").strip(), {})

def news_card(locale: str, item: dict, detail_prefix: str, category_label: str) -> str:
    detail_route = detail_prefix + item["slug"] + ".html"
    read_more = "Read More" if locale == "en" else "Leer más"
    title = localized_item_text(item, locale, "title")
    summary = localized_item_text(item, locale, "summary")
    alt = item.get("altEs" if locale == "es" else "alt") or title
    if isinstance(alt, dict):
        alt = alt.get(locale) or alt.get("en") or alt.get("es") or title
    alt = str(alt).strip() or title
    visual = _domain_state().article_visual_status(item)
    if visual["approved"]:
        media = '<img src="' + _domain_state().esc(item["image"]) + '" alt="' + _domain_state().esc(alt) + '" loading="lazy" decoding="async">'
    else:
        pending = "Verified natural project photo pending" if locale == "en" else "Fotografía natural verificada pendiente"
        media = '<span class="news-card__media-pending" role="img" aria-label="' + _domain_state().esc(pending) + '">' + _domain_state().esc(pending) + '</span>'
    return ('<article class="news-card">'
        '<a class="news-card__media" href="' + _domain_state().localized_href(locale, detail_route) + '">' + media + '</a>'
        '<div class="news-card__content"><span class="eyebrow">' + _domain_state().esc(category_label) + '</span><time datetime="' + _domain_state().esc(item["date"]) + '">' + _domain_state().esc(item["date"]) + '</time>'
        '<h2><a href="' + _domain_state().localized_href(locale, detail_route) + '">' + _domain_state().esc(title) + '</a></h2><p>' + _domain_state().esc(summary) + '</p>'
        '<a class="news-card__link" href="' + _domain_state().localized_href(locale, detail_route) + '">' + _domain_state().esc(read_more) + ' →</a></div></article>')

def news_listing_page(locale: str, route: str, title: str, subtitle: str, items: list[dict], detail_prefix: str, category_label: str) -> str:
    cards = ''.join(news_card(locale, item, detail_prefix, category_label) for item in items)
    return _domain_state().intro(locale, title, subtitle, route) + '<section class="section news-listing-page"><div class="shell"><div class="blog-listing__grid">' + cards + '</div></div></section>'

def _editorial_route(slug: str) -> str:
    # Resolve the link from the same effective collections that the release
    # renderer uses to emit detail pages.  A legacy D1 row can carry an
    # outdated category label while its canonical route is already present in
    # the machine collection; consulting the rendered collections first keeps
    # related links aligned with the routes that actually exist in this build.
    wanted = str(slug or "").strip()
    # Resolve against the same strict-D1 collections that release_routes.py
    # emits.  Static compatibility lists can contain legacy category labels
    # that have no corresponding public route in this build.
    # Prefer the News aggregate when a legacy row appears in both
    # compatibility collections; the public News route is the canonical owner.
    for item in effective_news_items("news"):
        if str(item.get("slug") or "").strip() == wanted:
            return "/news/"
    for item in effective_news_items("machine"):
        if str(item.get("slug") or "").strip() == wanted:
            return "/Bottle-Cap-Machine/"
    row = published_editorial_for_slug(slug)
    if not row:
        for candidate in _domain_state().STATE.get("blogPosts", []) if isinstance(_domain_state().STATE.get("blogPosts"), list) else []:
            if str(candidate.get("slug") or "") != str(slug):
                continue
            row = candidate.get("editorial") if isinstance(candidate.get("editorial"), dict) else candidate
            break
    return "/news/" if row.get("category") == "news" else "/Bottle-Cap-Machine/"



_DOMAIN_STATE: ContextVar = ContextVar("renderer_domain_state")

def _domain_state():
    try:
        return _DOMAIN_STATE.get()
    except LookupError as exc:
        raise RuntimeError("renderer domain is not bound") from exc

def bind(context) -> None:
    """Bind one immutable renderer state view for this build."""
    _DOMAIN_STATE.set(bind_context(context))

