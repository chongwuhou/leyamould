"""Reviewed banner policy for the navigation/chrome domain."""
from __future__ import annotations
from i18n.ui import spanish_ui_text


from .context_binding import bind_context
def effective_banners(locale: str) -> list[dict]:
    slides = _DOMAIN_STATE.BANNER_CONFIG.get("slides", []) if isinstance(_DOMAIN_STATE.BANNER_CONFIG, dict) else []
    if not isinstance(slides, list) or len(slides) != 3:
        return []
    result = []
    for slide in slides:
        if not isinstance(slide, dict):
            return []
        value = dict(slide)
        translated = slide.get("translations", {}).get(locale, {}) if isinstance(slide.get("translations"), dict) else {}
        if isinstance(translated, dict):
            value.update({key: translated[key] for key in ("title", "highlight", "description", "alt", "cta") if isinstance(translated.get(key), str) and translated[key].strip()})
        if locale == "es":
            # Keep the D1 banner row authoritative while cleaning legacy
            # English shells when an older row has no reviewed Spanish branch.
            for key in ("title", "highlight", "description", "alt", "cta"):
                if isinstance(value.get(key), str):
                    value[key] = _DOMAIN_STATE.spanish_ui_text(value[key])
        elif locale == "en" and isinstance(value.get("title"), str) and "China" not in value["title"]:
            # Keep the home H1 specific to the actual operating base without
            # changing owner-authored banner wording more broadly.
            value["title"] = value["title"].replace("Your Trusted", "Your Trusted China", 1)
        if not all(isinstance(value.get(key), str) and value[key].strip() for key in ("img", "link", "title", "highlight", "description", "alt", "cta")):
            return []
        result.append({key: value[key] for key in ("img", "link", "title", "highlight", "description", "alt", "cta")})
    return result


_DOMAIN_STATE = None

def bind(context) -> None:
    """Bind one immutable renderer state view for this build."""
    global _DOMAIN_STATE
    _DOMAIN_STATE = bind_context(context)

__all__ = ["effective_banners","bind"]

