"""Final HTML contract: source provenance, Spanish headings and literal owner content."""
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import re
import sys
import html
import hashlib
import copy
import subprocess
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import renderer_state_snapshot_loader as loader
from content_source_policy import ContentSourcePolicy
from i18n.ui import spanish_ui_text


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
    # The Spanish imperative "Use" must not be converted to the noun "uso".
    # This protects reviewed article copy and FAQ answers at the shared
    # renderer boundary, while legitimate Spanish nouns remain unchanged.
    assert spanish_ui_text("Use la RFQ para exigir una tabla.") == "Use la RFQ para exigir una tabla."
    assert spanish_ui_text("No. Use el consumo, plazo y seguridad.") == "No. Use el consumo, plazo y seguridad."
    assert spanish_ui_text("El uso de la resina depende del proyecto.") == "El uso de la resina depende del proyecto."
    assert spanish_ui_text("El uso previsto de la tapa.") == "El uso previsto de la tapa."
    # Spanish already uses the same singular adjective; never pluralize it via an English cleanup rule.
    assert spanish_ui_text("La diferencia visible queda registrada.") == "La diferencia visible queda registrada."
    assert spanish_ui_text("Una etiqueta clara reduce el riesgo.") == "Una etiqueta clara reduce el riesgo."
    assert spanish_ui_text("Las etiquetas claras reducen el riesgo.") == "Las etiquetas claras reducen el riesgo."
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

    # Two actual reviewed procurement releases reproducing the date/duplicate
    # Article and image-disclosure regressions. Add them to the already
    # existing isolated build; the 45 historical fixtures stay unchanged.
    new_paths = sorted(p for p in (ROOT / "content_batches").glob("*/payload.json")
                       if p.parent.name.startswith(("2026-12-23-", "2026-12-26-")))
    new_rows = [dict(row["post"], slug=row["slug"], status="published")
                for path in new_paths for row in json.loads(path.read_text(encoding="utf-8"))["posts"]]
    assert len(new_paths) == 2 and len(new_rows) == 6
    assert len({row["slug"] for row in new_rows}) == 6
    assert not ({row["slug"] for row in new_rows} & set(all_items))
    # Use the same actual reviewed media-merger output as the native endpoint.
    native_media=json.loads(subprocess.check_output(["node",str(ROOT / "scripts/tests/test_reviewed_media_fields.mjs"),"--render-fixture"],text=True,cwd=ROOT))
    merged_rows=native_media["rows"]
    assert len(merged_rows)==len(new_rows) and {row["slug"] for row in merged_rows}=={row["slug"] for row in new_rows}
    new_rows=merged_rows

    # Immutable historical source proof: the fixed actual revision belongs
    # exclusively to the exact reviewed bilingual six-field body, not a
    # mutable later review timestamp or a reordered decision matrix.
    from i18n.reviewed_editorial import verified_revision_date
    legacy_dir = ROOT / "content_batches/reviewed-legacy24"
    revision = json.loads((legacy_dir / "revision.json").read_text(encoding="utf-8"))
    bodies = {}
    files = {p.name: p for p in legacy_dir.glob("articles-*.json")}
    assert set(files) == set(revision["approvedBodyBlobs"])
    for name, path in files.items():
        raw = path.read_bytes()
        git_blob = hashlib.sha1(("blob " + str(len(raw))).encode() + b"\x00" + raw).hexdigest()
        assert git_blob == revision["approvedBodyBlobs"][name], "immutable reviewed source changed"
        bodies.update(json.loads(raw.decode("utf-8-sig")))
    slug, approved_body = next((slug, body) for slug, body in bodies.items()
                               if len(body["matrix"]["rows"]) >= 2 and body["matrix"]["rows"][0] != body["matrix"]["rows"][1])
    sample = copy.deepcopy(approved_body)
    sample["lastReviewed"] = "2099-01-01"  # intentionally synthetic review only
    assert verified_revision_date(slug, sample) == revision["dateModified"]
    swapped = copy.deepcopy(sample)
    swapped["matrix"]["rows"][0], swapped["matrix"]["rows"][1] = swapped["matrix"]["rows"][1], swapped["matrix"]["rows"][0]
    assert verified_revision_date(slug, swapped) == ""
    changed = copy.deepcopy(sample)
    changed["sections"]["en"][0]["paragraph"] += " owner edit"
    assert verified_revision_date(slug, changed) == ""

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
    snapshot = {"site": "leyamould", "publishRevision": 73, "reviewedMediaBaseline":72, "reviewedMediaAudit":native_media["reviewedMediaAudit"], "blogPosts": rows + new_rows,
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
        sitemap = {node.findtext("{*}loc"): node.findtext("{*}lastmod")
                   for node in ET.parse(Path(out) / "sitemap.xml").getroot()}
        for row in new_rows:
            slug = row["slug"]
            expected_date = row["date"].replace("/", "-")
            for locale in ("en", "es"):
                prefix = "" if locale == "en" else "/" + locale
                route = "/news/" + slug
                canonical = "https://leyamould.com" + prefix + route
                doc = (Path(out) / prefix.lstrip("/") / "news" / (slug + ".html")).read_text(encoding="utf-8")
                graphs = [json.loads(v) for v in re.findall(r'<script type="application/ld\+json">(.*?)</script>', doc, re.S)]
                nodes = [n for graph in graphs for n in graph.get("@graph", [graph])]
                articles = [n for n in nodes if n.get("@type") == "Article"]
                assert len(articles) == 1, (slug, locale, "duplicate Article")
                article = articles[0]
                assert article["@id"] == canonical + "#article" and article["mainEntityOfPage"] == canonical
                page = next(n for n in nodes if n.get("@id") == canonical + "#webpage")
                assert page["@type"] == "WebPage" and page["mainEntity"] == {"@id": article["@id"]}
                assert article["datePublished"] == expected_date and "dateModified" not in article
                assert page["lastReviewed"] == row["lastReviewed"] and sitemap[canonical] == expected_date
                assert re.search(r'<link[^>]*rel="canonical"[^>]*href="([^"]+)"', doc)[1] == canonical
                assert len(re.findall(r"<h1\b", doc, re.I)) == 1
                faq = [n for n in nodes if n.get("@type") == "FAQPage"]
                assert len(faq) == 1 and len(faq[0]["mainEntity"]) == 4
                disclosure = re.search(r'<p class="blog-image-disclosure">([^<]*)</p>', doc)
                assert disclosure and html.unescape(disclosure[1]) == row["editorial"]["imageDisclosure"][locale], (slug, locale, "opaque owner disclosure changed")
                fields = Fields()
                fields.feed(doc)
                source_links = [url for url, _ in fields.links]
                for source in row["editorial"]["evidenceSources"]:
                    assert source["url"] in source_links and source["url"] in article["citation"]
                if slug == "pet-preform-mould-weight-neck-finish-rfq":
                    assert not any("section-177.1520" in url for url in source_links), (locale, "unjustified olefin citation")
        sys.path.insert(0,str(ROOT / "scripts/release"))
        from reviewed_media_gate import check_build, check_page, check_latest_public, reviewed_records, checked_audit_scope, check_predeploy_revision
        origin="https://leyamould.com"
        assert check_build(snapshot,Path(out),origin)==6
        marked=reviewed_records(snapshot)
        row, media=marked[0]
        page=(Path(out)/"news"/(row["slug"]+".html")).read_text(encoding="utf-8")
        for changed in (page.replace(media["credit"]["author"],"Wrong author"), page.replace(media["credit"]["sourceUrl"],"https://wrong.example.org/source"), page.replace(media["path"],"/media/blog/wrong-example-cover.webp"),page.replace("datePublished","wrongDate")):
            try:check_page(changed,row,media,"en",origin)
            except (AssertionError,KeyError):pass
            else:raise AssertionError("Reviewed public media gate accepted a corrupted field")
        # Independent public-verifier path exactly reads two language pages and
        # actual media bytes for the latest review group, without any test network.
        import base64
        from urllib.parse import urlsplit
        calls=[]
        class Reply:
            status=200
            def __init__(self,data,mime): self.data=data; self.mime=mime; self.headers=self
            def get_content_type(self):return self.mime
            def read(self,n):return self.data[:n]
            def __enter__(self):return self
            def __exit__(self,*args):return False
        def public(request,timeout):
            path=urlsplit(request.full_url).path;calls.append(path)
            if path.startswith("/media/blog/"):
                filename=path.rsplit("/",1)[1]+".b64"
                source=next((ROOT/"content_batches").glob("*/"+filename))
                return Reply(base64.b64decode(source.read_text(encoding="utf-8")),"image/webp")
            return Reply((Path(out)/(path.lstrip("/")+".html")).read_bytes(),"text/html")
        with patch("reviewed_media_gate.urllib.request.build_opener",return_value=type("Offline",(),{"open":staticmethod(public)})()):
            assert check_latest_public(snapshot,origin)==6
        assert len(calls)==18 and len(set(calls))==18
        unchanged=copy.deepcopy(snapshot);unchanged["reviewedMediaBaseline"]=73
        unchanged["reviewedMediaAudit"]={"since":73,"publishRevision":73,"rows":[]}
        with patch("reviewed_media_gate.urllib.request.build_opener",side_effect=AssertionError("Unchanged historical review must not use network")):
            assert check_latest_public(unchanged,origin)==0
        for bad in ("missing-baseline","wrong-raw-sha","wrong-scope","missing-proof","bad-audit-revision"):
            broken=copy.deepcopy(snapshot)
            if bad=="missing-baseline":broken["reviewedMediaBaseline"]=None
            if bad=="wrong-raw-sha":broken["reviewedMediaAudit"]["rows"][0]["sha256"]="0"*64
            if bad=="wrong-scope":broken["reviewedMediaAudit"]["rows"][0]["slug"]="wrong"
            if bad=="missing-proof":broken["reviewedMediaAudit"]["rows"].pop()
            if bad=="bad-audit-revision":broken["reviewedMediaAudit"]["publishRevision"]-=1
            try:checked_audit_scope(broken)
            except AssertionError:pass
            else:raise AssertionError("Pre-deploy authenticated media audit accepted "+bad)
        assert check_predeploy_revision(snapshot,lambda:73)==6
        try:check_predeploy_revision(snapshot,lambda:74)
        except AssertionError:pass
        else:raise AssertionError("Stale approved D1 revision would have been deployed")
        def prohibited():
            raise AssertionError("Old unchanged review must not make a new revision request")
        assert check_predeploy_revision(unchanged,prohibited)==0
        print("LEYA_REVIEWED_MEDIA_V2_PREDEPLOY_SCOPE_PASS 6 actual scoped proof records, 5 negative cases, unchanged 0 HTTP; final current revision / stale denial")
    print("LEYA_ARTICLE_FIELD_AUTHORITY_OK 45 articles / 90 language pages + 6 actual procurement releases / 12 pages; "
          "3 audited historical EN/ES pairs, 30 source placements, 42 headings, owner HTML unchanged; "
          "12 unique Article/date/disclosure/citation/FAQ contracts")


if __name__ == "__main__":
    main()
