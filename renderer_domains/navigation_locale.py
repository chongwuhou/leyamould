"""Locale, label and small navigation-copy helpers."""
from __future__ import annotations
from contextvars import ContextVar
import html
import re
from .navigation_routes import normalize_public_alias, product_slug_for_route, public_route
from i18n.ui import spanish_ui_text


from .context_binding import bind_context
def navigation_label(url: str, fallback: str, locale: str = "en") -> str:
    """Use D1's reviewed source-language label without changing menu structure.

    The navigation table is intentionally source-language/global. Localized
    labels continue to come from the D1 common-copy map and the reviewed
    catalogue fields, so an English admin edit cannot leak into Spanish.
    """
    if locale == "es":
        route_labels = {
            "/about/": text("es", "about"), "/faq/": text("es", "faq_title"),
            "/capabilities/": text("es", "machine"), "/samples/": text("es", "samples"),
            "/news/": text("es", "news"), "/video/": text("es", "video"),
            "/contact/": text("es", "contact_us"),
            "/news/Bottle-cap-molds.html": "Noticias sobre moldes de tapas",
            "/Bottle-Cap-Machine/Bottle-Cap-Machine.html": "Máquinas para tapas de botella",
        }
        if url in route_labels:
            return route_labels[url]
        for item in _domain_state().CATALOG.get("categories", []):
            if isinstance(item, dict) and str(item.get("route") or "") == url:
                return _domain_state().spanish_ui_text(str(item.get("navTitleEs") or item.get("titleEs") or fallback))
    rows = [row for row in _domain_state().NAVIGATION if str(row.get("url") or "") == url]
    rows.sort(key=lambda row: (int(row.get("sort_order", row.get("sortOrder", 999)) or 999), str(row.get("id", ""))))
    if not rows:
        return fallback
    row = rows[0]
    translations = row.get("translations") if isinstance(row.get("translations"), dict) else {}
    localized = translations.get(locale) if isinstance(translations, dict) else None
    if locale == "es" and not localized:
        # Older D1 navigation rows have no translations_json column value yet.
        # Use the reviewed catalogue fields and shared labels until the seed
        # migration fills the missing D1 translations.
        route_labels = {
            "/about/": text("es", "about"), "/faq/": text("es", "faq_title"),
            "/capabilities/": text("es", "machine"), "/samples/": text("es", "samples"),
            "/news/": text("es", "news"), "/video/": text("es", "video"),
            "/contact/": text("es", "contact_us"),
            "/news/Bottle-cap-molds.html": "Noticias sobre moldes de tapas",
            "/Bottle-Cap-Machine/Bottle-Cap-Machine.html": "Máquinas para tapas de botella",
        }
        localized = route_labels.get(url)
        if not localized:
            for item in _domain_state().CATALOG.get("categories", []):
                if isinstance(item, dict) and str(item.get("route") or "") == url:
                    localized = item.get("navTitleEs") or item.get("titleEs")
                    break
    value = str(localized or row.get("label") or fallback)
    return _domain_state().spanish_ui_text(value) if locale == "es" else value

def product_navigation_items() -> list[dict]:
    """Merge D1 product children with the checked-in visual catalogue.

    D1 controls additions, order and labels; the catalogue keeps existing
    families visible when an older database has not yet been seeded with every
    child row.
    """
    by_route = {str(item.get("route") or ""): item for item in _domain_state().CAP_MOULD_SERIES if isinstance(item, dict)}
    children = [row for row in _domain_state().NAVIGATION if str(row.get("parent_id") or row.get("parentId") or "") == "products" and str(row.get("url") or "").startswith("/")]
    children.sort(key=lambda row: (int(row.get("sort_order", row.get("sortOrder", 999)) or 999), str(row.get("id", ""))))
    result = []
    seen = set()
    for row in children:
        route = str(row.get("url") or "")
        item = by_route.get(route)
        if item is None:
            match = re.fullmatch(r"/product/([a-z0-9][a-z0-9-]{1,63})\.html", route)
            if match:
                item = {"slug": match.group(1), "route": route, "title": str(row.get("label") or match.group(1).replace("-", " ").title()), "navTitle": str(row.get("label") or "")}
        if item and route not in seen:
            item = dict(item)
            item["_navLabel"] = row.get("label") or ""
            result.append(item)
            seen.add(route)
    for item in _domain_state().CAP_MOULD_SERIES:
        route = str(item.get("route") or "")
        if route not in seen:
            result.append(item)
    return result

def esc(value: object) -> str:
    return html.escape(str(value or ""), quote=True)

def text(locale: str, key: str) -> str:
    localized = _domain_state().COMMON_COPY.get(locale) if isinstance(_domain_state().COMMON_COPY.get(locale), dict) else {}
    source = _domain_state().COMMON_COPY.get("en") if isinstance(_domain_state().COMMON_COPY.get("en"), dict) else {}
    value = localized.get(key) if key in localized else None
    if isinstance(value, str) and value.strip():
        if locale == "en" and key == "hero_title" and "China" not in value and "Your Trusted" in value:
            value = value.replace("Your Trusted", "Your Trusted China", 1)
        return _domain_state().spanish_ui_text(value) if locale == "es" else value
    if locale != "en" and _domain_state().CONTENT_POLICY.strict_d1:
        raise RuntimeError("Strict D1 common copy missing for " + locale + ":" + key)
    if locale != "en":
        fallback_value = _domain_state().TEXT.get(locale, {}).get(key)
        if isinstance(fallback_value, str) and fallback_value.strip():
            return fallback_value
    value = source.get(key)
    if isinstance(value, str) and value.strip():
        if locale == "en" and key == "hero_title" and "China" not in value and "Your Trusted" in value:
            value = value.replace("Your Trusted", "Your Trusted China", 1)
        return value
    if _domain_state().CONTENT_POLICY.strict_d1:
        raise RuntimeError("Strict D1 common copy missing for " + locale + ":" + key)
    return str(_domain_state().TEXT.get(locale, _domain_state().TEXT["en"]).get(key, _domain_state().TEXT["en"].get(key, key)))

def data(locale: str, key: str):
    return _domain_state().TEXT.get(locale, _domain_state().TEXT["en"]).get(key, _domain_state().TEXT["en"].get(key, []))

def route_for(locale: str, route: str) -> str:
    # Keep owner-authored historical links usable while exposing only the
    # published catalogue owner in the final HTML.
    route = normalize_public_alias(route)
    prefix = next((row["pathPrefix"] for row in _domain_state().LOCALES if row["code"] == locale), "")
    return route if not prefix else "/" + prefix + route

def local_link(locale: str, route: str) -> str:
    return public_route(route_for(locale, route))

def localized_href(locale: str, route: str) -> str:
    return local_link(locale, route)

def catalog_text(locale: str, item: dict, key: str) -> str:
    """Return the reviewed Spanish catalogue field when one exists."""
    if locale == "es":
        translated = item.get(key + "Es")
        if isinstance(translated, str) and translated.strip():
            return _domain_state().spanish_ui_text(translated.strip())
    value = str(item.get(key) or "")
    return _domain_state().spanish_ui_text(value) if locale == "es" else value

def image(path: str, alt: str, loading: str = "lazy") -> str:
    return '<img src="' + esc(path) + '" alt="' + esc(alt) + '" loading="' + loading + '" decoding="async">'


_DOMAIN_STATE: ContextVar = ContextVar("renderer_domain_state")

def _domain_state():
    try:
        return _DOMAIN_STATE.get()
    except LookupError as exc:
        raise RuntimeError("renderer domain is not bound") from exc

def bind(context) -> None:
    """Bind one immutable renderer state view for this build."""
    _DOMAIN_STATE.set(bind_context(context))

__all__ = ["navigation_label","product_navigation_items","esc","text","data","route_for","local_link","localized_href","catalog_text","image","bind"]


