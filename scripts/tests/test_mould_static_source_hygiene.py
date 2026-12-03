#!/usr/bin/env python3
"""Reject retired water-cup HTML and stale public metadata in the mould checkout."""
from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
files = subprocess.check_output(["git", "ls-files", "*.html"], cwd=ROOT, text=True).splitlines()
# `/products/` is the live LEYA mould-family catalogue route.  The retired
# water-cup routes are still blocked below, but the catalogue itself must stay
# tracked because it is a production entry point.
retired = ("applications/", "collections/", "features/", "blog/", "shipping-logistics/", "why-us/")
issues = []
for name in files:
    path = Path(name)
    if name.startswith("templates/") or name in {"admin/index.html", "404.html"}:
        continue
    if name.startswith(retired) or name.startswith("es/blog/"):
        issues.append(f"retired tracked route: {name}")
        continue
    text = (ROOT / path).read_text(encoding="utf-8", errors="ignore")
    if 'name="robots" content="noindex' in text:
        issues.append(f"public page remains noindex: {name}")
    if "sameAs" in text or "class=\"social-link" in text or "facebook.com/" in text or "instagram.com/" in text:
        issues.append(f"stale social/schema residue: {name}")
    if "/blog/" in text or "custom water bottle" in text.lower() or "xuyi sports bottle" in text.lower():
        issues.append(f"stale water-cup content/link: {name}")
if issues:
    raise SystemExit("\n".join(issues))
print(f"PASS: {len(files)} tracked public HTML files contain no retired routes, noindex or stale social/water-cup residue")


