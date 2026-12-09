"""Release metadata and indexing artifacts.

Route generation stays in :mod:`release`; this module owns the files that
describe the generated release to crawlers and deployment tooling.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Mapping
import re


@dataclass(frozen=True, slots=True)
class ReleaseManifestContext:
    output: Path
    origin: str
    indexing_approved: bool
    locales: tuple[dict, ...]
    canonical_route_from_localized: Callable[[str], str]
    sitemap_enabled: Callable[[str], bool]
    esc: Callable[[str], str]


def _write(output: Path, path: str, content: str) -> None:
    target = output / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


def _public_route(route: str) -> str:
    value = str(route or "")
    if value == "/404.html":
        return value
    return value[:-5] if value.endswith(".html") else value


def write_release_artifacts(manifest_context: ReleaseManifestContext, routes: Mapping[str, str], route_lastmod: Mapping[str, str], redirects: list[str]) -> None:
    """Write robots, sitemap, locale manifest and redirects for one release."""
    output = manifest_context.output
    origin = manifest_context.origin
    indexing_approved = manifest_context.indexing_approved
    canonical_route_from_localized = manifest_context.canonical_route_from_localized
    sitemap_enabled = manifest_context.sitemap_enabled
    esc = manifest_context.esc
    locales = manifest_context.locales

    robots = "User-agent: *\n"
    robots += "Allow: /\nSitemap: " + origin + "/sitemap.xml\n" if indexing_approved else "Disallow: /\n"
    _write(output, "robots.txt", robots)

    sitemap = ['<?xml version="1.0" encoding="utf-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for route in sorted(routes):
        # A pre-launch build intentionally emits an empty sitemap. Once
        # indexing is approved, only routes enabled in the page registry (or
        # generated routes without an explicit registry row) are listed.
        if indexing_approved and sitemap_enabled(canonical_route_from_localized(route)):
            sitemap.append(
                "  <url><loc>" + esc(origin + _public_route(route)) + "</loc><lastmod>"
                + route_lastmod.get(route, "2026-11-30") + "</lastmod></url>"
            )
    sitemap.append("</urlset>")
    _write(output, "sitemap.xml", "\n".join(sitemap) + "\n")

    manifest = {
        "schemaVersion": 1,
        "locales": [{**row, "enabled": True, "publishReady": True} for row in locales],
        "routes": sorted(_public_route(route) for route in routes),
    }
    _write(output, "locale-manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    _write(output, "_redirects", "\n".join(redirects) + "\n")


__all__ = ["ReleaseManifestContext", "write_release_artifacts"]

