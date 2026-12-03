"""Generic page rendering domain."""
from __future__ import annotations
from contextvars import ContextVar


from .context_binding import bind_context
def simple_page(locale: str, route: str, title: str, description: str, body: str) -> str:
    return _domain_state().intro(locale, title, description, route) + '<section class="section"><div class="shell"><div class="article">' + body + '</div></div></section>'



_DOMAIN_STATE: ContextVar = ContextVar("renderer_domain_state")

def _domain_state():
    try:
        return _domain_state().get()
    except LookupError as exc:
        raise RuntimeError("renderer domain is not bound") from exc

def bind(context) -> None:
    """Bind one immutable renderer state view for this build."""
    _domain_state().set(bind_context(context))
