"""Route, SEO and indexing policy for the navigation domain."""
from __future__ import annotations
from contextvars import ContextVar
import re
from i18n.ui import spanish_ui_text


from .context_binding import bind_context

# A small set of owner-reviewed historical links can remain in D1 without
# creating a second public product page.  These are normalized at render time
# to the already-published catalogue owner.
PUBLIC_ROUTE_ALIASES = {
    "/product/Plastic-Cap-Mould": "/products/",
    "/product/Plastic-Cap-Mould.html": "/products/",
}

def normalize_public_alias(route: str) -> str:
    value = str(route or "")
    return PUBLIC_ROUTE_ALIASES.get(value, value)
def localized_override(locale: str, route: str) -> dict:
    value = _domain_state().TRANSLATION_OVERRIDES.get(("page:" + route, locale))
    return value if isinstance(value, dict) else {}

def product_slug_for_route(route: str) -> str:
    """Resolve a public product route to the catalogue's canonical slug."""
    manifest_slug = _domain_state().PRODUCT_SLUG_BY_ROUTE.get(str(route or ""))
    if manifest_slug:
        return manifest_slug
    for item in _domain_state().CATALOG.get("categories", []):
        if not isinstance(item, dict):
            continue
        if str(item.get("route") or "") == route:
            return str(item.get("slug") or "").strip().lower()
    match = re.fullmatch(r"/product/([^/]+)\.html", route)
    return match.group(1).strip().lower() if match else ""

def page_override_for(locale: str, route: str) -> dict:
    """Return route metadata, preferring the product SEO row for this locale."""
    value = dict(_domain_state().PAGE_OVERRIDES.get(route, {}))
    if locale == "es" and route in _domain_state().ES_SEO and not _domain_state().CONTENT_POLICY.strict_d1:
        # site_pages stores the source-language SEO row.  Until a localized
        # page override exists, the reviewed Spanish SEO registry is the
        # correct locale-specific value; it must not inherit English metadata.
        title, description = _domain_state().ES_SEO[route]
        value["seoTitle"] = title
        value["metaDescription"] = description
    slug = product_slug_for_route(route)
    if slug:
        product = _domain_state().PRODUCT_SEO_OVERRIDES.get((slug, locale)) or _domain_state().PRODUCT_SEO_OVERRIDES.get((slug, "en"))
        if not product:
            # Older published product rows were seeded with reviewed localized
            # title/description fields before xuyi_product_seo was introduced.
            # They are still D1-owned values, so use them as the effective SEO
            # record rather than falling back to a source-only string.
            for row in _domain_state().STATE.get("products", []):
                if not isinstance(row, dict) or str(row.get("model") or "").strip().lower() != slug:
                    continue
                content = row.get("content") if isinstance(row.get("content"), dict) else {}
                suffix = "Es" if locale == "es" else ""
                title = str(content.get("seoTitle" + suffix) or content.get("titleEs" if locale == "es" else "title") or content.get("nameEs" if locale == "es" else "name") or "").strip()
                description = str(content.get("seoDescription" + suffix) or content.get("descriptionEs" if locale == "es" else "description") or content.get("shortEs" if locale == "es" else "short") or "").strip()
                if title and description:
                    product = {"seoTitle": title, "metaDescription": description}
                break
        if not product:
            if not _domain_state().CONTENT_POLICY.strict_d1:
                fallback = _domain_state().PRODUCT_FALLBACK_SEO.get(slug) if locale == "es" else None
                if fallback:
                    product = fallback
                else:
                    for item in _domain_state().CATALOG.get("categories", []):
                        if not isinstance(item, dict) or str(item.get("slug") or "").strip().lower() != slug:
                            continue
                        title = str(item.get("title") or "").strip()
                        description = str(item.get("description") or "").strip()
                        if title and description:
                            product = {"seoTitle": title, "metaDescription": description}
                        break
            elif not product:
                raise RuntimeError("Strict D1 product SEO missing for " + slug + ":" + locale)
        if product:
            value.update(product)
    # The two aggregate catalogues previously inherited the short launch
    # labels ("Products | LEYA MOULD") from the first D1 seed.  Keep D1 as the
    # source of truth, but enforce the reviewed search-intent vocabulary when
    # a stored row is still that generic.  This is a normalization guard, not
    # a business-content fallback: an owner-authored, specific title or
    # description is left untouched.
    if route == "/" and locale == "en":
        # Keep the homepage aligned with the reviewed English search-intent
        # vocabulary. D1 remains authoritative; this only normalizes a legacy
        # row that lacks the three agreed buyer terms.
        current_title = str(value.get("seoTitle") or "").strip()
        current_description = str(value.get("metaDescription") or "").strip()
        title_lower = current_title.lower()
        description_lower = current_description.lower()
        if not all(term in title_lower for term in ("mold maker", "mold")):
            value["seoTitle"] = "Plastic Cap Mould Manufacturer & Mold Maker in China | LEYA MOULD"
        if not all(term in description_lower for term in ("mold maker", "plastic mold", "injection mold")):
            value["metaDescription"] = (
                "LEYA MOULD is a China plastic cap mould manufacturer and plastic mold maker "
                "for injection mold projects, supporting packaging from design through trial and handover."
            )
    if route in {"/products/", "/Plastic-cap-mold.html"}:
        current_title = str(value.get("seoTitle") or "").strip()
        current_description = str(value.get("metaDescription") or "").strip()
        title_lower = current_title.lower()
        description_lower = current_description.lower()
        if locale == "es":
            if not any(term in title_lower for term in ("molde", "moldes", "fabricante")):
                value["seoTitle"] = "Familias de moldes | Fabricante de moldes de plástico | LEYA MOULD"
            if not all(term in description_lower for term in ("molde", "plástico", "inyección")):
                value["metaDescription"] = (
                    "Explore familias de moldes de plástico e inyección para envases de tapas; "
                    "compare aplicaciones, cavidades y datos para cotizar con LEYA MOULD."
                )
        else:
            if not any(term in title_lower for term in ("mold", "mould", "manufacturer", "maker")):
                value["seoTitle"] = "Mould Product Families | Plastic Mold Manufacturer | LEYA MOULD"
            if not all(term in description_lower for term in ("plastic mold", "injection mold")):
                value["metaDescription"] = (
                    "Explore plastic mold and injection mold families for bottle-cap packaging projects; "
                    "compare applications, cavity plans and quotation inputs with LEYA MOULD."
                )
    return value

def effective_robots(route: str) -> str:
    """Apply the launch gate while preventing stale pre-launch D1 defaults.

    Before launch, every public route is blocked. Once indexing is approved,
    the public canonical catalogue is indexable even if an older D1 page row
    still carries the pre-launch ``noindex,nofollow`` default. Compatibility
    aliases and the 404 document remain out of the index.
    """
    if not _domain_state().INDEXING_APPROVED:
        return "noindex,nofollow"
    if route in _domain_state().CANONICAL_ALIASES or route == "/404.html":
        return "noindex,follow"
    value = str(_domain_state().PAGE_OVERRIDES.get(route, {}).get("robots") or "index,follow")
    if value == "noindex,nofollow":
        return "index,follow"
    return value if value in {"index,follow", "noindex,follow", "noindex,nofollow"} else "index,follow"

def sitemap_enabled(route: str) -> bool:
    """Include every public canonical route once indexing is approved.

    The D1 page registry was seeded while the site was pre-launch and many
    rows still carry ``sitemap_enabled=0`` from that safety state. The launch
    flag is the explicit owner decision to expose the full reviewed catalogue;
    legacy aliases and the 404 document remain excluded.
    """
    if not _domain_state().INDEXING_APPROVED:
        return False
    if route in _domain_state().CANONICAL_ALIASES or route == "/404.html":
        return False
    return True

def canonical_route_from_localized(route: str) -> str:
    """Strip a configured locale prefix from a generated public URL."""
    value = str(route or "")
    for lang in _domain_state().LOCALES:
        prefix = str(lang.get("pathPrefix") or "").strip("/")
        if prefix and value.startswith("/" + prefix + "/"):
            return value[len(prefix) + 1 :]
    return value


def public_route(route: str) -> str:
    """Return the single public 200 URL for a supported route.

    Static release files retain their historical ``.html`` names for D1 keys
    and compatibility, while Cloudflare Clean URLs serve the no-suffix path.
    SEO, internal links and sitemap entries must identify that final URL.
    """
    value = normalize_public_alias(route)
    if value == "/404.html":
        return value
    return value[:-5] if value.endswith(".html") else value


_DOMAIN_STATE: ContextVar = ContextVar("renderer_domain_state")

def _domain_state():
    try:
        return _DOMAIN_STATE.get()
    except LookupError as exc:
        raise RuntimeError("renderer domain is not bound") from exc

def bind(context) -> None:
    """Bind one immutable renderer state view for this build."""
    _DOMAIN_STATE.set(bind_context(context))

__all__ = ["localized_override","product_slug_for_route","page_override_for","effective_robots","sitemap_enabled","canonical_route_from_localized","normalize_public_alias","public_route","bind"]


