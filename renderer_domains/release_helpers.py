"""I/O and link helpers for the release renderer domain."""
from __future__ import annotations
from contextvars import ContextVar

import re


from .context_binding import bind_context
def write(path: str, content: str) -> None:
    target = _domain_state().OUTPUT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


def add_alias_page(locale: str, alias_route: str, canonical_route: str, title: str, description: str, body: str, routes: dict[str, str]) -> None:
    """Emit a reference-site URL alias while keeping the clean route canonical."""
    localized_alias = _domain_state().route_for(locale, alias_route)
    if localized_alias.endswith(".html"):
        file_path = localized_alias.strip("/")
    else:
        file_path = localized_alias.strip("/") + "/index.html"
    write(file_path, _domain_state().shell(locale, title + " | " + _domain_state().BRAND_DISPLAY, description, canonical_route, body))
    routes[localized_alias] = title


def normalize_article_links(locale: str, html: str) -> str:
    """Align D1-authored related-article links with emitted detail routes.

    Older published ``mainHtml`` fragments may contain a category prefix from
    before an article was moved between the News and Bottle Cap Machine
    archives.  The final release already knows the effective article
    collections, so normalize only local article links and leave all text and
    external URLs untouched.
    """
    # Product aliases are compatibility routes only.  A reviewed article may
    # still carry an older product slug from before the canonical route was
    # registered.  Normalize the href at render time so the D1-owned body is
    # not rewritten, while the published page never exposes a dead product
    # link.  Keep this list deliberately explicit; it is not a fuzzy slug
    # rewrite.
    product_aliases = {
        "/product/Flip-top-cap-mould.html": "/product/Flip-top-caps-mould.html",
        "/product/Flip-top-cap-mould": "/product/Flip-top-caps-mould.html",
        "/product/Plastic-Cap-Mould.html": "/products/",
        "/product/Plastic-Cap-Mould": "/products/",
    }
    product_pattern = re.compile(
        r'(?P<quote>["\'])/(?:(?:en|es)/)?product/(?P<slug>[A-Za-z0-9_-]+)'
        r'(?P<suffix>\.html)?(?P=quote)',
        re.I,
    )

    def replace_product(match: re.Match[str]) -> str:
        raw = "/product/" + match.group("slug") + (match.group("suffix") or "")
        canonical = product_aliases.get(raw)
        if not canonical:
            return match.group(0)
        return match.group("quote") + _domain_state().localized_href(locale, canonical) + match.group("quote")

    html = product_pattern.sub(replace_product, html)

    # Aggregate aliases are compatibility routes only.  Owner-authored body
    # fragments can still contain their historical links, so normalize them
    # to the single public owners before the page is written.
    for alias, owner in (("Plastic-cap-mold.html", "/products/"), ("news/Bottle-cap-molds.html", "/news/")):
        alias_pattern = re.compile(r'(?P<quote>["\'])/(?:[a-z]{2}/)?' + re.escape(alias) + r'(?P=quote)', re.I)
        html = alias_pattern.sub(lambda match: match.group("quote") + _domain_state().localized_href(locale, owner) + match.group("quote"), html)

    pattern = re.compile(r'(?P<quote>["\'])/(?:es/)?(?:news|Bottle-Cap-Machine)/(?P<slug>[a-z0-9-]+)(?P<suffix>\.html)?(?P=quote)')
    known_slugs = {
        str(item.get("slug") or "").strip()
        for category in ("news", "machine")
        for item in _domain_state().effective_news_items(category)
        if isinstance(item, dict) and str(item.get("slug") or "").strip()
    }

    def replace(match: re.Match[str]) -> str:
        slug = match.group("slug")
        slug = {
            "cap-mould-change-order-approval-checklist": "bottle-cap-mould-change-order-approval-checklist",
            "cap-mould-gate-location-weld-line-review": "bottle-cap-mould-gate-location-weld-line-review",
        }.get(slug, slug)
        if slug not in known_slugs:
            return match.group(0)
        prefix = _domain_state()._editorial_route(slug)
        return match.group("quote") + _domain_state().localized_href(locale, prefix + slug + ".html") + match.group("quote")

    return pattern.sub(replace, html)

_DOMAIN_STATE: ContextVar = ContextVar("renderer_domain_state")

def _domain_state():
    try:
        return _DOMAIN_STATE.get()
    except LookupError as exc:
        raise RuntimeError("renderer domain is not bound") from exc

def bind(context) -> None:
    """Bind one immutable renderer state view for this build."""
    _DOMAIN_STATE.set(bind_context(context))

__all__ = ["write", "add_alias_page", "normalize_article_links", "bind"]





