"""Reviewed banner policy for the navigation/chrome domain."""
from __future__ import annotations
from i18n.ui import spanish_ui_text

def effective_banners(locale: str) -> list[dict]:
    slides = BANNER_CONFIG.get("slides", []) if isinstance(BANNER_CONFIG, dict) else []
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
                    value[key] = spanish_ui_text(value[key])
        elif locale == "en" and isinstance(value.get("title"), str) and "China" not in value["title"]:
            # Keep the home H1 specific to the actual operating base without
            # changing owner-authored banner wording more broadly.
            value["title"] = value["title"].replace("Your Trusted", "Your Trusted China", 1)
        if not all(isinstance(value.get(key), str) and value[key].strip() for key in ("img", "link", "title", "highlight", "description", "alt", "cta")):
            return []
        result.append({key: value[key] for key in ("img", "link", "title", "highlight", "description", "alt", "cta")})
    return result

def configure(bindings) -> None:
    global BANNER_CONFIG, spanish_ui_text
    BANNER_CONFIG = bindings.BANNER_CONFIG
    spanish_ui_text = bindings.spanish_ui_text

__all__ = ["effective_banners","configure"]

