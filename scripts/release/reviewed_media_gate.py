"""Review current D1 media provenance through the existing release gates.

Old published articles without the new evidence are not silently recertified.
Only the current approved source row determines the expected attribution;
no article IDs, old filenames, or historical data fallback is used.
"""
from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
import hashlib
import json
import os
import re
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from seo_schema import article_dates
from i18n.reviewed_editorial import verified_revision_date

MEDIA = re.compile(r"/media/blog/[a-z0-9_-]{20,70}\.webp")
SHA256 = re.compile(r"[a-f0-9]{64}")
JSONLD = re.compile(r'<script\b[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', re.I | re.S)


def reviewed_records(snapshot):
    result = []
    for row in snapshot["blogPosts"]:
        editorial = row.get("editorial") or {}
        sources = editorial.get("evidenceSources") or []
        reviewed = [source for source in sources if isinstance(source, dict) and "reviewedMedia" in source]
        if not reviewed:
            continue
        assert len(reviewed) == 1, (row["slug"], "ambiguous media provenance")
        entry, = reviewed
        media = entry["reviewedMedia"]
        credit = media["credit"]
        path = media["path"]
        assert row["status"] == "published" and editorial["category"] == row["category"] == "news"
        assert MEDIA.fullmatch(path) and SHA256.fullmatch(media["sha256"])
        assert type(media["revision"]) is int and 0 < media["revision"] <= snapshot["publishRevision"]
        assert row["image"] == row["cover"] == editorial["image"] == editorial["cover"] == path
        assert row["alt"] == editorial["alt"] and row["altEs"] == row["alt"]["es"]
        assert row["evidenceSources"] == sources and row["imageDisclosure"] == editorial["imageDisclosure"]
        assert credit["fit"] in ("approved", "pending") and entry["url"] == credit["sourceUrl"]
        urls = [s.get("url") for s in sources if isinstance(s, dict)]
        assert urls.count(credit["sourceUrl"]) == 1
        if credit["licenseUrl"]:
            assert urls.count(credit["licenseUrl"]) == 1
        for lang in ("en", "es"):
            expected = credit["title"] + " — " + credit["author"] + " — " + credit["license"] + ". " + credit["changes"][lang] + " " + credit["boundary"][lang]
            assert editorial["imageDisclosure"][lang] == expected
            assert credit["visualReview"][lang].strip()
        result.append((row, media))
    return result


class Visible(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.source_depth = 0
        self.h1 = []
        self.disclosure = []
        self.capture = None
        self.lang = ""
        self.links = []
        self.canonical = []
        self.alternates = {}
        self.og_image = []
        self.covers = []
        self.sections = 0
        self.source_product_links = 0
        self.related_links = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        css = set((a.get("class") or "").split())
        if tag == "html": self.lang = a.get("lang", "")
        if tag == "section" and (self.source_depth or a.get("id") == "primary-sources"):
            self.source_depth += 1
        if self.source_depth and tag == "a":
            self.links.append(a.get("href", ""))
        if tag == "h1":
            self.capture = []
            self.h1.append(self.capture)
        if tag == "p" and "blog-image-disclosure" in css:
            self.capture = []
            self.disclosure.append(self.capture)
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical.append(a.get("href"))
        if tag == "link" and a.get("rel") == "alternate" and a.get("hreflang"):
            self.alternates.setdefault(a["hreflang"], []).append(a.get("href"))
        if tag == "meta" and a.get("property") == "og:image":
            self.og_image.append(a.get("content"))
        if tag == "img" and "news-detail-image" in css:
            self.covers.append(a)
        if tag == "section" and "blog-section" in css:
            self.sections += 1
        if tag == "a" and "blog-editorial__product-link" in css:
            self.source_product_links += 1
        if tag == "a" and "blog-related__item" in css:
            self.related_links += 1

    def handle_data(self, data):
        if self.capture is not None:
            self.capture.append(data)

    def handle_endtag(self, tag):
        if tag == "section" and self.source_depth:
            self.source_depth -= 1
        if tag in ("p", "h1"):
            self.capture = None


def check_page(document, row, media, lang, origin):
    slug, credit = row["slug"], media["credit"]
    canonical = origin + ("/es" if lang == "es" else "") + "/news/" + slug
    cover = origin + media["path"]
    visible = Visible()
    visible.feed(document)
    assert visible.lang.split("-")[0] == lang, (slug, lang, "document language")
    assert visible.canonical == [canonical], (slug, lang, "canonical")
    assert visible.alternates.get("en") == [origin + "/news/" + slug]
    assert visible.alternates.get("es") == [origin + "/es/news/" + slug]
    assert visible.alternates.get("x-default") == [origin + "/news/" + slug]
    assert len(visible.h1) == 1 and "".join(visible.h1[0]).strip()
    assert visible.disclosure == [[row["editorial"]["imageDisclosure"][lang]]] or (
        len(visible.disclosure) == 1 and "".join(visible.disclosure[0]) == row["editorial"]["imageDisclosure"][lang]), (slug, lang, "visible attribution")
    assert visible.links.count(credit["sourceUrl"]) == 1, (slug, lang, "original source link")
    if credit["licenseUrl"]:
        assert visible.links.count(credit["licenseUrl"]) == 1, (slug, lang, "license link")
    assert len(visible.covers) == 1 and visible.covers[0].get("src") == media["path"], (slug, lang, "article cover")
    assert visible.covers[0].get("alt") == row["alt"][lang], (slug, lang, "bilingual cover alt")
    assert visible.og_image == [cover], (slug, lang, "OG image")
    assert visible.sections == 7 and visible.source_product_links == 3 and visible.related_links == 3, (slug, lang, "visible body/links")
    nodes = []
    for match in JSONLD.finditer(document):
        data = json.loads(match.group(1))
        nodes.extend(data.get("@graph", [data]) if isinstance(data, dict) else data)
    articles = [node for node in nodes if node.get("@type") in ("Article", "BlogPosting")]
    assert len(articles) == 1, (slug, lang, "unique Article")
    article, = articles
    assert article["@id"] == canonical + "#article" and article["mainEntityOfPage"] == canonical
    assert article["image"] == [cover] and credit["sourceUrl"] in article["citation"]
    if credit["licenseUrl"]:
        assert credit["licenseUrl"] in article["citation"]
    expected_dates = article_dates(row, verified_content_revision=verified_revision_date(slug, row["editorial"]))
    assert {k: article[k] for k in ("datePublished", "dateModified") if k in article} == expected_dates, (slug, lang, "actual editorial dates")
    faq = [n for n in nodes if n.get("@type") == "FAQPage"]
    assert len(faq) == 1 and len(faq[0]["mainEntity"]) == 4, (slug, lang, "FAQ")
    assert article["inLanguage"] == lang
    assert "".join(visible.h1[0]).strip() == article["headline"], (slug, lang, "visible title")
    return canonical


def check_build(snapshot, dist, origin):
    records = reviewed_records(snapshot)
    for row, media in records:
        for lang in ("en", "es"):
            file = dist / ("" if lang == "en" else "es") / "news" / (row["slug"] + ".html")
            check_page(file.read_text(encoding="utf-8"), row, media, lang, origin)
    print("LEYA_REVIEWED_MEDIA_BUILD_VERIFIED", len(records), "articles", len(records) * 2, "locale pages", sum(m["credit"]["fit"] == "pending" for _, m in records), "visual review pending")
    return len(records)


def checked_audit_scope(snapshot):
    records = reviewed_records(snapshot)
    baseline = snapshot.get("reviewedMediaBaseline")
    audit = snapshot.get("reviewedMediaAudit")
    # During the first source-only rollout the old live Function has no
    # audit field. Only a snapshot with no reviewed media can use that path.
    if baseline is None:
        assert not records and not audit, "Previous production revision unavailable; reviewed media publication held"
        return []
    assert type(baseline) is int and 0 <= baseline <= snapshot["publishRevision"], "Invalid live revision boundary"
    current = [(row, media) for row, media in records if media["revision"] > baseline]
    assert len(current) <= 12, "New reviewed media release must use a bounded batch"
    if not records and audit is None:
        return []
    assert isinstance(audit, dict) and audit.get("since") == baseline and audit.get("publishRevision") == snapshot["publishRevision"], "Missing/stale authenticated media audit"
    proofs = audit.get("rows")
    assert isinstance(proofs, list) and len(proofs) == len(current), "Incomplete authenticated media identity proofs"
    expected = {row["slug"]: (media["path"], media["sha256"], media["revision"]) for row, media in current}
    assert len(expected) == len(current)
    seen = set()
    for proof in proofs:
        slug = proof["slug"]
        assert slug not in seen and slug in expected, "Invalid authenticated media audit scope"
        seen.add(slug)
        assert (proof.get("path"), proof.get("sha256"), proof.get("revision")) == expected[slug], "Authenticated R2 identity differs from reviewed D1 source"
        assert (isinstance(proof.get("etag"), str) and proof["etag"] and isinstance(proof.get("version"), str) and proof["version"]
                and type(proof.get("size")) is int and 30000 <= proof["size"] <= 350 * 1024), "Incomplete R2 byte proof"
    return current


def check_predeploy_revision(snapshot, revision_reader):
    # Raw bytes were obtained through the authenticated D1 snapshot itself.
    # The native media writers refuse differing bytes for those same paths.
    # Do not deploy a stale owner snapshot if a later D1 release intervened.
    scope = checked_audit_scope(snapshot)
    if scope:
        revision = revision_reader()
        assert type(revision) is int and revision == snapshot["publishRevision"], "D1 revision changed after reviewed media snapshot; deployment held"
    return len(scope)


def current_publish_revision():
    token = os.environ.get("CLOUDFLARE_API_TOKEN", "")
    if not token:
        raise RuntimeError("Existing LEYA build authorization unavailable")
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None
    request = urllib.request.Request("https://leyamould.com/api/publish-state",
        headers={"Authorization":"Bearer "+token,"Cache-Control":"no-store","User-Agent":"LEYA-CI-Build/1.0"})
    with urllib.request.build_opener(NoRedirect).open(request, timeout=30) as response:
        if response.status != 200:
            raise RuntimeError("Current publish revision is unavailable")
        return json.load(response).get("publishRevision")


def check_latest_public(snapshot, origin):
    current = checked_audit_scope(snapshot)
    if not current:
        return 0
    # Read back only new reviewed articles proven in the pre-deploy D1/R2
    # snapshot, not the most recent historical review on unrelated releases.
    revision = snapshot["publishRevision"]
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None
    opener = urllib.request.build_opener(NoRedirect)
    def public(path, mime, limit):
        assert path.startswith("/") and not path.startswith("//") and not urlsplit(path).query
        request = urllib.request.Request(origin + path, headers={"User-Agent": "LEYA-Release-Audit/1.0", "Accept": mime})
        with opener.open(request, timeout=30) as response:
            assert response.status == 200 and response.headers.get_content_type() == mime
            data = response.read(limit + 1)
            assert len(data) <= limit
            return data
    for row, media in current:
        for lang in ("en", "es"):
            path = ("/es" if lang == "es" else "") + "/news/" + row["slug"]
            check_page(public(path, "text/html", 2 * 1024 * 1024).decode("utf-8"), row, media, lang, origin)
        assert hashlib.sha256(public(media["path"], "image/webp", 350 * 1024)).hexdigest() == media["sha256"], (row["slug"], "public media identity")
    print("LEYA_REVIEWED_MEDIA_PUBLIC_VERIFIED", revision, len(current), "articles", len(current)*2, "locale pages", sum(m["credit"]["fit"] == "pending" for _, m in current), "visual review pending")
    return len(current)


if __name__ == "__main__":
    if sys.argv[1:] != ["--predeploy"]:
        raise SystemExit("usage: reviewed_media_gate.py --predeploy")
    snapshot=json.loads((ROOT/"_local_ops/build-snapshot.json").read_text(encoding="utf-8"))
    count=check_predeploy_revision(snapshot,current_publish_revision)
    print("LEYA_REVIEWED_MEDIA_PREDEPLOY_REVISION_VERIFIED",count,"current new review records")
