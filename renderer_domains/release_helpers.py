"""I/O and link helpers for the release renderer domain."""
from __future__ import annotations

import re

def write(path: str, content: str) -> None:
    target = OUTPUT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


def add_alias_page(locale: str, alias_route: str, canonical_route: str, title: str, description: str, body: str, routes: dict[str, str]) -> None:
    """Emit a reference-site URL alias while keeping the clean route canonical."""
    localized_alias = route_for(locale, alias_route)
    if localized_alias.endswith(".html"):
        file_path = localized_alias.strip("/")
    else:
        file_path = localized_alias.strip("/") + "/index.html"
    write(file_path, shell(locale, title + " | " + BRAND_DISPLAY, description, canonical_route, body))
    routes[localized_alias] = title


def normalize_article_links(locale: str, html: str) -> str:
    """Align D1-authored related-article links with emitted detail routes.

    Older published ``mainHtml`` fragments may contain a category prefix from
    before an article was moved between the News and Bottle Cap Machine
    archives.  The final release already knows the effective article
    collections, so normalize only local article links and leave all text and
    external URLs untouched.
    """
    pattern = re.compile(r'(?P<quote>["\'])/(?:es/)?(?:news|Bottle-Cap-Machine)/(?P<slug>[a-z0-9-]+)\.html(?P=quote)')
    known_slugs = {
        str(item.get("slug") or "").strip()
        for category in ("news", "machine")
        for item in effective_news_items(category)
        if isinstance(item, dict) and str(item.get("slug") or "").strip()
    }

    def replace(match: re.Match[str]) -> str:
        slug = match.group("slug")
        if slug not in known_slugs:
            return match.group(0)
        prefix = _editorial_route(slug)
        return match.group("quote") + localized_href(locale, prefix + slug + ".html") + match.group("quote")

    return pattern.sub(replace, html)
def configure(context) -> None:
    global BRAND_DISPLAY, OUTPUT, _editorial_route, effective_news_items
    global localized_href, route_for, shell
    state = context.state
    BRAND_DISPLAY = state.BRAND_DISPLAY
    OUTPUT = state.OUTPUT
    _editorial_route = state._editorial_route
    effective_news_items = state.effective_news_items
    localized_href = state.localized_href
    route_for = state.route_for
    shell = state.shell


__all__ = ["write", "add_alias_page", "normalize_article_links", "configure"]


