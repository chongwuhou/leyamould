"""Exercise the real static renderer with isolated, dated aggregate records."""
from pathlib import Path
import json
import sys
import tempfile
import xml.etree.ElementTree as ET
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from content_source_policy import ContentSourcePolicy
import renderer_state_snapshot_loader as loader


def main():
    registry = json.loads((ROOT / "data/mould-news-editorial.json").read_text(encoding="utf-8"))["items"]
    rows = []
    for category, date in (("news", "2026/12/04"), ("machine", "2026/12/05")):
        source = next(item for item in registry if item["category"] == category)
        rows.append({"slug": source["slug"], "title": source["title"], "summary": source["description"],
                     "date": date, "editorial": dict(source, date=date, lastReviewed=date)})
    snapshot = {"site": "leyamould", "publishRevision": 55, "blogPosts": rows,
                "pages": [{"route": "/about/", "updated_at": "2026-12-08T12:00:00Z", "sitemap_enabled": 1}]}
    with tempfile.TemporaryDirectory() as work, patch.object(loader, "OUTPUT", Path(work)), \
            patch.object(loader, "STATE", snapshot), patch.object(loader, "CONTENT_POLICY", ContentSourcePolicy(False)):
        from leya_build import generate
        generate()
        urls = {node.findtext("{*}loc"): node.findtext("{*}lastmod")
                for node in ET.parse(Path(work) / "sitemap.xml").getroot()}
    for locale in ("", "/es"):
        for route, expected in (("/news/", "2026-12-04"),
                                ("/Bottle-Cap-Machine/Bottle-Cap-Machine", "2026-12-05"),
                                ("/about/", "2026-12-08")):
            url = "https://leyamould.com" + locale + route
            assert urls.get(url) == expected, (url, urls.get(url), expected)
    print("LEYA_RELEASE_AGGREGATE_LASTMOD_OK 2 archives + independent owner date, en/es")


if __name__ == "__main__":
    main()
