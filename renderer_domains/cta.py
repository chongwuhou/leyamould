"""Canonical renderer chrome domain.

This module receives all runtime data through set_context; it never reads
D1/R2 directly.
"""
from __future__ import annotations

import html
import json
import os
import re
from pathlib import Path

from .context_binding import bind_context

from .navigation import esc, localized_href, text
def shared_cta(locale: str, variant: str = "catalog", element_id: str = "", title_override: str = "", text_override: str = "") -> str:
    """Render the canonical contact CTA used at the bottom of public pages."""
    lang = "es" if locale == "es" else "en"
    fallback = SHARED_CTA_COPY.get(variant, SHARED_CTA_COPY["catalog"]).get(lang, SHARED_CTA_COPY["catalog"][lang])
    d1_locale = COMMON_COPY.get(lang, {}) if isinstance(COMMON_COPY.get(lang, {}), dict) else {}
    d1_ctas = d1_locale.get("shared_cta", {}) if isinstance(d1_locale.get("shared_cta", {}), dict) else {}
    d1_copy = d1_ctas.get(variant) if isinstance(d1_ctas.get(variant), dict) else {}
    if CONTENT_POLICY.strict_d1 and any(not str(d1_copy.get(key) or "").strip() for key in ("title", "description", "note")):
        raise RuntimeError("Strict D1 shared CTA missing for " + lang + ":" + variant)
    copy = (
        str(d1_copy.get("title") or fallback[0]),
        str(d1_copy.get("description") or fallback[1]),
        str(d1_copy.get("note") or fallback[2]),
    )
    if lang == "es":
        copy = tuple(spanish_ui_text(value) for value in copy)
    title = title_override or copy[0]
    description = text_override or copy[1]
    id_attr = ' id="' + esc(element_id) + '"' if element_id else ""
    quote_label = str(d1_copy.get("quoteLabel") or ("Solicitar cotización" if lang == "es" else "Request a Quote"))
    phone_label = str(d1_copy.get("phoneLabel") or ("Teléfono / WhatsApp" if lang == "es" else "Phone / WhatsApp"))
    email_label = str(d1_copy.get("emailLabel") or ("Correo electrónico" if lang == "es" else "Email"))
    whatsapp_label = str(d1_copy.get("whatsappLabel") or "WhatsApp")
    eyebrow = str(d1_copy.get("eyebrow") or ("LEYA MOULD · INGENIERÍA · SOPORTE" if lang == "es" else "LEYA MOULD · ENGINEERING · SUPPORT"))
    if lang == "es":
        quote_label, phone_label, email_label, whatsapp_label, eyebrow = tuple(spanish_ui_text(value) for value in (quote_label, phone_label, email_label, whatsapp_label, eyebrow))
    return (
        '<section' + id_attr + ' class="mould-shared-cta mould-shared-cta--' + esc(variant) + '">'
        '<div class="mould-shared-cta__inner">'
        '<div class="mould-shared-cta__copy"><span class="mould-shared-cta__eyebrow">' + esc(eyebrow) + '</span>'
        '<h2><span aria-hidden="true">✦</span> ' + esc(title) + '</h2><p>' + esc(description) + '</p></div>'
        '<div class="mould-shared-cta__actions">'
        '<a class="mould-shared-cta__item mould-shared-cta__item--phone" href="tel:+8613606727715"><span class="mould-shared-cta__icon" aria-hidden="true">☎</span><span><strong>' + phone_label + '</strong><small>+86 136 0672 7715</small></span></a>'
        '<a class="mould-shared-cta__item" href="mailto:' + esc(EMAIL) + '"><span class="mould-shared-cta__icon" aria-hidden="true">✉</span><span><strong>' + email_label + '</strong><small>' + esc(EMAIL) + '</small></span></a>'
        '<a class="mould-shared-cta__item mould-shared-cta__item--whatsapp" href="' + esc(WA_URL) + '" target="_blank" rel="noopener"><span class="mould-shared-cta__icon" aria-hidden="true">↗</span><span><strong>' + whatsapp_label + '</strong><small>' + esc(copy[2]) + '</small></span></a>'
        '<a class="mould-shared-cta__button" href="' + localized_href(locale, "/contact/#inquiry") + '">' + esc(quote_label) + ' <span aria-hidden="true">→</span></a>'
        '</div></div></section>'
    )


def set_context(context) -> None:
    global COMMON_COPY, CONTENT_POLICY, EMAIL, SHARED_CTA_COPY, WA_URL, spanish_ui_text
    bindings = bind_context(context)
    COMMON_COPY = bindings.COMMON_COPY
    CONTENT_POLICY = bindings.CONTENT_POLICY
    EMAIL = bindings.EMAIL
    SHARED_CTA_COPY = bindings.SHARED_CTA_COPY
    WA_URL = bindings.WA_URL
    spanish_ui_text = bindings.spanish_ui_text



