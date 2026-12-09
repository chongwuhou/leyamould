"""Final HTML contract: source provenance, Spanish headings and literal owner content."""
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import renderer_state_snapshot_loader as loader
from content_source_policy import ContentSourcePolicy


class Fields(HTMLParser):
    def __init__(self):
        super().__init__()
        self.depth = 0
        self.link = self.heading = None
        self.links, self.headings = [], []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "section" and (self.depth or attrs.get("id") == "primary-sources"):
            self.depth += 1
        if self.depth and tag == "a":
            self.link = (attrs["href"], [])
        if tag == "h2":
            self.heading = []

    def handle_data(self, data):
        if self.link is not None:
            self.link[1].append(data)
        if self.heading is not None:
            self.heading.append(data)

    def handle_endtag(self, tag):
        if tag == "section" and self.depth:
            self.depth -= 1
        if tag == "a" and self.link is not None:
            self.links.append((self.link[0], "".join(self.link[1])))
            self.link = None
        if tag == "h2" and self.heading is not None:
            self.headings.append("".join(self.heading))
            self.heading = None


ES_LABELS = {
    "bottle-cap-mould-resin-colour-masterbatch-rfq": [
        "MOCOM Alcolor & Alperform Masterbatch Guideline", "Hyneu, Plastic Color Masterbatch",
        "ISO 9001 — Sistemas de gestión de la calidad",
        "Reglamento (UE) n.º 10/2011 sobre materiales plásticos destinados a entrar en contacto con alimentos",
        "U.S. eCFR 21 CFR 177.1520 — olefin polymers"],
    "bottle-cap-mould-remote-trial-video-evidence": [
        "U.S. FDA, Process Validation: General Principles and Practices",
        "Othala Tech, Injection Mold Trial and Acceptance Checklist",
        "ACAT Mould, Remote Mold Acceptance Trial Protocol",
        "Catálogo de normas ISO — plásticos, moldeo por inyección y tolerancias de piezas moldeadas",
        "Principios de gestión de la calidad ISO 9001"],
    "bottle-cap-mould-cavity-balance-acceptance": [
        "Mack, Molding Technologies for Medical Molding (referencia sobre el equilibrio entre cavidades)",
        "Priamus, Hotrunner Balancing Enters Production", "Universal Molding, Verifying Fill Balance",
        "Principios de gestión de la calidad ISO 9001",
        "Catálogo de normas ISO — referencias de muestreo y aceptación"],
}
TAILS = ("Record the decision in the project file", "Registre la decisión en el expediente del proyecto")


def main():
    # The seven real historical release packets + the original 24-article registry.
    packet_paths = sorted(p for p in (ROOT / "content_batches").glob("*/payload.json")
                          if "2026-11-30" <= p.parent.name[:10] <= "2026-12-08")
    rows = [dict(row["post"], slug=row["slug"], status="published")
            for path in packet_paths for row in json.loads(path.read_text(encoding="utf-8"))["posts"]]
    registry = json.loads((ROOT / "data/mould-news-editorial.json").read_text(encoding="utf-8"))["items"]
    by_slug = {row["slug"]: row for row in rows}
    all_items = {row["slug"]: row for row in registry}
    all_items.update({row["slug"]: row["editorial"] for row in rows})
    assert len(rows) == 21 and len(all_items) == 45

    literal = "Universal Molding, Verifying llenado equilibrio"
    custom = literal + " (nota aprobada por la autora)"
    url = "https://www.iso.org/standards.html?term=specification&amp;lang=es#field"
    owner = (
        '<section id="owner-contract"><p class="editor-copy" data-note="a > b: ' + literal + '">'
        + literal + '</p><script type="application/json" id="owner-json">'
        + json.dumps({"value": literal, "context": "<sample>"}) + '</script>'
        + '<!--' + literal + '--><style>/* ' + literal + ' */</style>'
        + '<section id="primary-sources"><ul><li><a href="' + url + '">' + custom + '</a></li>'
        + '<li><a href="https://www.iso.org/standards.html">' + custom + '</a></li></ul></section>'
        + '<section class="blog-section"><h2>Use notas del propietario, sin cambios</h2></section></section>'
    )
    snapshot = {"site": "leyamould", "publishRevision": 55, "blogPosts": rows,
                "translations": [{"resourceId": "page:/about/", "locale": "es", "content": {"mainHtml": owner}}]}
    with TemporaryDirectory() as out, patch.object(loader, "OUTPUT", Path(out)), \
            patch.object(loader, "STATE", snapshot), patch.object(loader, "CONTENT_POLICY", ContentSourcePolicy(False)):
        from leya_build import generate
        generate()
        assert owner in (Path(out) / "es/about/index.html").read_text(encoding="utf-8"), "owner HTML changed"
        for slug, item in all_items.items():
            category = "Bottle-Cap-Machine" if item["category"] == "machine" else "news"
            for locale in ("en", "es"):
                path = Path(out) / ("" if locale == "en" else locale) / category / (slug + ".html")
                output = path.read_text(encoding="utf-8")
                assert all(output.count(tail) <= 1 for tail in TAILS), (slug, locale, "repeated audit tail")
                if slug not in ES_LABELS:
                    continue
                doc = Fields()
                doc.feed(output)
                assert len(doc.links) == 5, (slug, locale, doc.links)
                source_urls = [s.rsplit(": ", 1)[1] for s in by_slug[slug]["editorial"]["evidenceSources"]]
                source_urls += [row["url"] for row in loader.article_source_links({"slug": slug})]
                assert [u for u, _ in doc.links] == source_urls, (slug, locale, "source href changed")
                if locale == "es":
                    assert [label for _, label in doc.links] == ES_LABELS[slug], (slug, doc.links)
                expected = [entry["heading"] for entry in item["sections"][locale]]
                actual = [re.sub(r"^0[1-7]", "", value) for value in doc.headings[:7]]
                assert actual == expected, (slug, locale, actual, expected)
    print("LEYA_ARTICLE_FIELD_AUTHORITY_OK 45 articles / 90 language pages; "
          "3 audited EN/ES pairs, 30 source placements, 42 headings, owner HTML unchanged")


if __name__ == "__main__":
    main()
