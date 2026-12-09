#!/usr/bin/env python3
"""Spanish rendering must not alter a CMS-authored technical link or script data."""
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from content_source_policy import ContentSourcePolicy
import renderer_state_snapshot_loader as loader

owner_url = "https://example.org/specification/cap.pdf"
payload = '{"label":"specification","resource":"https://example.org/specification/cap.pdf"}'
body = f'<section><p><a href="{owner_url}">Specification</a></p><script type="application/json">{payload}</script></section>'
snapshot = {
    "site": "leyamould",
    "publishRevision": 55,
    "translations": [{"resourceId": "page:/about/", "locale": "es",
                      "content": {"title": "Actualización técnica", "description": "Material de prueba", "mainHtml": body}}],
}
with tempfile.TemporaryDirectory() as work, patch.object(loader, "OUTPUT", Path(work)), \
        patch.object(loader, "STATE", snapshot), patch.object(loader, "CONTENT_POLICY", ContentSourcePolicy(False)):
    from leya_build import generate
    generate()
    spanish = (Path(work) / "es/about/index.html").read_text(encoding="utf-8")
assert f'href="{owner_url}"' in spanish, "CMS external link was rewritten"
assert payload in spanish, "CMS script data changed"
assert ">Especificación</a>" in spanish, "Visible label was not localized"
print("LEYA_RELEASE_OWNER_LINK_AND_SCRIPT_PRESERVED")
