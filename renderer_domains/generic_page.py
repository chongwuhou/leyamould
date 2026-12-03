"""Generic page rendering domain."""
from __future__ import annotations

def simple_page(locale: str, route: str, title: str, description: str, body: str) -> str:
    return intro(locale, title, description, route) + '<section class="section"><div class="shell"><div class="article">' + body + '</div></div></section>'


def set_context(context) -> None:
    global intro
    intro = context.state.intro




