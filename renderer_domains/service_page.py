"""Canonical Service page domain.

This module owns only the service route; shared rendering helpers are
injected through the explicit runtime context by ``configure``.
"""
from __future__ import annotations
from contextvars import ContextVar
import html
import json
import os
import re
from pathlib import Path


from .context_binding import bind_context
def service_page(locale: str, service: dict) -> str:
    # Keep the three capability pages fully authored in Spanish.  These are
    # high-intent landing pages, so a word glossary alone is not sufficient:
    # it can leave English sentence order in the public copy.  The English
    # source remains the canonical reference; this map is the reviewed locale
    # owner copy used by the static build and the D1 snapshot gate.
    service_es = {
        "mould-design": (
            "Diseño e ingeniería de moldes",
            "Revisamos planos, líneas de partición, refrigeración, expulsión e interfaz de la máquina de producción antes de aprobar el utillaje."
        ),
        "precision-manufacturing": (
            "Fabricación de precisión",
            "El mecanizado, EDM, ajuste e inspección siguen el documento técnico de utillaje aprobado y los puntos de control acordados."
        ),
        "trial-sampling": (
            "Pruebas, muestras y optimización",
            "Las pruebas de molde, las muestras, las comprobaciones dimensionales y las revisiones acordadas guían la entrega final."
        ),
    }
    if locale == "es" and service.get("slug") in service_es:
        service_title, service_text = service_es[service["slug"]]
    else:
        service_title = service["title"]
        service_text = service["text"]
    body = _domain_state().intro(locale, service_title, service_text, "/capabilities/" + service["slug"] + "/")
    body += '<section class="section"><div class="shell"><div class="split"><div><h2 class="section__title">' + _domain_state().esc(service_title) + '</h2><p class="copy-muted">' + _domain_state().esc(service_text) + '</p><p class="copy-muted">' + _domain_state().esc(_domain_state().text(locale, "technical_text")) + '</p></div><div class="split__placeholder"><strong>' + _domain_state().esc("ARCHIVOS DEL PROYECTO POR REVISAR" if locale == "es" else "PROJECT FILES TO BE REVIEWED") + '</strong><p>' + _domain_state().esc("Plano · muestra · PDF · notas de revisión" if locale == "es" else "Drawing · sample · PDF · revision notes") + '</p></div></div><p style="margin-top:28px"><a class="button" href="' + _domain_state().localized_href(locale, "/contact/#inquiry") + '">' + _domain_state().esc(_domain_state().text(locale, "quote")) + ' →</a></p></div></section>'
    return body


_DOMAIN_STATE: ContextVar = ContextVar("renderer_domain_state")

def _domain_state():
    try:
        return _domain_state().get()
    except LookupError as exc:
        raise RuntimeError("renderer domain is not bound") from exc

def bind(context) -> None:
    """Bind one immutable renderer state view for this build."""
    _domain_state().set(bind_context(context))
