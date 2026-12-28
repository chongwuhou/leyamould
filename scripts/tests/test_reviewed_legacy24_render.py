"""48 source-shaped production-renderer paths, including visible/JSON-LD evidence and FAQ parity."""
import copy, html, json, re, sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
import renderer_state_snapshot_loader as loader
from content_source_policy import ContentSourcePolicy
from renderer_domains.article_page import _source_href

def plain(text):
    return " ".join(html.unescape(re.sub("<[^>]*>"," ",text)).split())

def assert_reviewed_body(doc, body, slug, lang):
    # Decode markup entities, never normalize the approved wording or spaces.
    def values(pattern, scope=doc):
        return [html.unescape(v) for v in re.findall(pattern, scope, re.S)]
    def equal(field, got, expected):
        assert got == expected, (slug, lang, field)
    equal("intro", values(r'<p class="blog-editorial__intro">([^<]*)</p>'), [body["intro"][lang]])
    sections=re.findall(r'<section class="blog-section"><h2><span[^>]*>[^<]*</span>([^<]*)</h2><p>([^<]*)</p></section>',doc,re.S)
    equal("sections",[(html.unescape(h),html.unescape(p)) for h,p in sections],
          [(v["heading"],v["paragraph"]) for v in body["sections"][lang]])
    for field, cls, tag in [("checklist","blog-checklist","li"),("faqs","blog-faq","summary")]:
        section=re.search(r'<section class="'+cls+r'">(.*?)</section>',doc,re.S)[1]
        equal(field,values("<"+tag+">([^<]*)</"+tag+">",section),
              body[field][lang] if field=="checklist" else [f["question"] for f in body[field][lang]])
        if field=="faqs":equal("faq answers",values(r"<p>([^<]*)</p>",section),[f["answer"] for f in body[field][lang]])
    matrix=re.search(r'<section class="blog-buyer-matrix">(.*?)</section>',doc,re.S)[1]
    equal("matrix headers",values(r"<th>([^<]*)</th>",matrix),body["matrix"]["headers"][lang])
    equal("matrix rows",[values(r"<td>([^<]*)</td>",row) for row in re.findall(r"<tbody>(.*?)</tbody>",matrix,re.S)[0].split("</tr>") if "<td>" in row],[r[lang] for r in body["matrix"]["rows"]])
    equal("cta",values(r'<p class="blog-editorial__cta"><a[^>]+>([^<]*)</a></p>'),[body["cta"][lang]+" \u2192"])


def main():
    original=json.loads((ROOT/"data/mould-news-editorial.json").read_text(encoding="utf8"))["items"]
    release=ROOT/"content_batches/reviewed-legacy24"
    paths=[release/("articles-"+r+".json") for r in ("01-08","09-16","17-24")]
    reviewed={}
    if all(path.exists() for path in paths):
        for path in paths: reviewed.update(json.loads(path.read_text(encoding="utf-8-sig")))
        evidence=json.loads((release/"evidence-additions.json").read_text(encoding="utf-8-sig"))
    else:
        # Local engineering fixture before approved copy is assembled. CI also
        # runs 'review_legacy24.mjs check', which never permits synthetic shards.
        evidence={}
        for item in original:
            s=item["slug"];body=copy.deepcopy({k:item[k] for k in ("intro","sections","checklist","matrix","faqs","cta")})
            for l in ("en","es"):
                for i,v in enumerate(body["sections"][l]):
                    v["heading"]=f"{s} {l} reviewed decision {i}";v["paragraph"]=f"{s} reviewed {l} step {i}."
                for i,f in enumerate(body["faqs"][l]):
                    f["question"]=f"{s} {l} question {i}?";f["answer"]=f"{s} {l} answer {i}."
            reviewed[s]=body;evidence[s]=[{"url":"https://www.iso.org/standard/fixture.html","label":{"en":"Reviewed reference","es":"Referencia revisada"},"boundary":{"en":"Limited to scope","es":"Limitado al alcance"}}]
    from i18n.ui import spanish_html_text
    from i18n.reviewed_editorial import native_words
    from i18n.editorial import spanish_editorial_copy
    slug="global-bottle-cap-mould-market-outlook"
    paragraph=reviewed[slug]["sections"]["es"][4]["paragraph"]
    if all(path.exists() for path in paths):
        assert paragraph.startswith("Use una")
        native=native_words(slug)
        wrong=native_words("case-study-cap-line-expansion-southeast-asia")
        probe=lambda s: '<article class="blog-editorial__body"><section class="blog-section"><p>'+html.escape(s)+'</p></section></article>'
        assert spanish_html_text(probe(paragraph),native)==probe(paragraph)
        # The reviewed Spanish imperative remains valid even without a per-slug native list;\n        # protection is now enforced by the shared glossary boundary.\n        assert spanish_html_text(probe(paragraph),wrong)==probe(paragraph)
        # Appending an English fragment still exercises the renderer boundary.\n        probe_with_english=probe(paragraph+" Record the decision in the project file")\n        assert spanish_html_text(probe_with_english,native)!=probe_with_english
        shell="<header>"+html.escape(paragraph)+"</header>"
        # Valid Spanish prose in the page shell is also left intact.\n        assert spanish_html_text(shell,native)==shell
        related={"products":[{"reason":{"es":paragraph}}]}
        # The same rule applies to structured related-copy fields.\n        assert spanish_editorial_copy(related,native)==related
    rows=[]
    for old in original:
        slug=old["slug"];ed={**old,**reviewed[slug],"lastReviewed":"2026-12-09","evidenceSources":[*old["evidenceSources"],*evidence[slug]]}
        rows.append({"slug":slug,"category":old["category"],"title":old["title"]["en"],"titleEs":old["title"]["es"],"summary":old["description"]["en"],"summaryEs":old["description"]["es"],"editorial":ed,"cover":old["cover"],"date":old["date"],"status":"published"})
    assert all(not _source_href(x) for x in ["javascript:alert(1)","https://user@www.iso.org/x","http://www.iso.org/x"])
    with TemporaryDirectory() as out,patch.object(loader,"OUTPUT",Path(out)),patch.object(loader,"STATE",{"site":"leyamould","publishRevision":55,"blogPosts":rows}),patch.object(loader,"CONTENT_POLICY",ContentSourcePolicy(False)):
        from leya_build import generate
        generate()
        for r in rows:
            slug=r["slug"];route=("news" if r["category"]=="news" else "Bottle-Cap-Machine")+"/"+slug
            for l in ("en","es"):
                doc=(Path(out)/("" if l=="en" else l)/(route+".html")).read_text(encoding="utf8")
                assert_reviewed_body(doc,reviewed[slug],slug,l)
                public="/"+("" if l=="en" else "es/")+route
                canonical=re.search(r'<link[^>]*rel="canonical"[^>]*href="([^"]+)"',doc)
                assert canonical and canonical[1].rstrip("/").removesuffix(".html")=="https://leyamould.com"+public,(slug,l,"canonical")
                ed=r["editorial"];graphs=[json.loads(v) for v in re.findall(r'<script type="application/ld\+json">(.*?)</script>',doc,re.S)]
                nodes=[n for g in graphs for n in g.get("@graph",[g])]
                article=next(n for n in reversed(nodes) if n.get("@type")=="Article" and n.get("inLanguage")==l);faq=next(n for n in reversed(nodes) if n.get("@type")=="FAQPage")["mainEntity"]
                faq_block=re.search(r'<section class="blog-faq">(.*?)</section>',doc,re.S)[1]
                assert article["datePublished"]==r["date"].replace("/","-") and article["dateModified"]=="2026-12-09",(slug,l,"dates")
                visible=re.findall(r"<details><summary>(.*?)</summary><p>(.*?)</p></details>",faq_block,re.S)
                assert [(n["name"],n["acceptedAnswer"]["text"]) for n in faq]==[(v["question"],v["answer"]) for v in reviewed[slug]["faqs"][l]],(slug,l,"exact FAQ schema")
                assert len(faq)==4 and [(plain(q),plain(a)) for q,a in visible[:4]]==[(n["name"],n["acceptedAnswer"]["text"]) for n in faq],(slug,l,"FAQ",len(faq),len(visible),str(visible[:1])[:130],str(faq[:1])[:130])
                assert len(re.findall(r'<section class="blog-section">',doc))==7 and 'class="blog-editorial__intro"' in doc
                assert doc.count('class="blog-editorial__product-link"')==3 and doc.count('class="blog-related__item"')==3,(slug,l,"links")
                primary=re.search(r'id="primary-sources"(.*?)</section>',doc,re.S)[1]
                hrefs=[html.unescape(v) for v in re.findall(r'href="([^"]+)"',primary)]
                assert article["citation"]==list(dict.fromkeys(hrefs)),(slug,l,"citation")
                for v in evidence[slug]:
                    assert v["url"] in hrefs and plain(v["label"][l]) in plain(primary) and plain(v["boundary"][l]) in plain(primary),(slug,l,"source")
    print("LEYA_REVIEWED_LEGACY24_RENDER_OK 48 pages; exact six bilingual body fields and FAQ schema; canonical, links and citations")
if __name__=="__main__":main()
