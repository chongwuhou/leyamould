"""Shared site-chrome boundary for direct canonical imports."""
from __future__ import annotations
from renderer_domains.chrome import render_template, header, footer, rail, shell, intro, section_heading, cap_series_card, _review_rows
from renderer_domains.chrome import configure
render_chrome = shell
__all__ = ["render_chrome", "render_template", "header", "footer", "rail", "shell", "intro", "section_heading", "cap_series_card", "_review_rows", "configure"]
