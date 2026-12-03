"""Generic page rendering domain."""
from __future__ import annotations


from .context_binding import bind_context
def simple_page(locale: str, route: str, title: str, description: str, body: str) -> str:
    return _DOMAIN_STATE.intro(locale, title, description, route) + '<section class="section"><div class="shell"><div class="article">' + body + '</div></div></section>'



_DOMAIN_STATE = None

def bind(context) -> None:
    """Bind one immutable renderer state view for this build."""
    global _DOMAIN_STATE
    _DOMAIN_STATE = bind_context(context)
