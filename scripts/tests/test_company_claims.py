"""Real renderer regressions for conflict-free company statistics in English and Spanish."""
from pathlib import Path
import json
import re
import subprocess
import sys
import tempfile
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
ROUTES=("/products/","/about/","/contact/","/request-sample/")


def legacy_widget(route, lang):
    # Use historical HTML, not only fresh fixtures with a made-up card shape.
    path = ROOT / ("es" if lang=="es" else "") / route.strip("/") / "index.html"
    markup = path.read_text(encoding="utf8")
    if route=="/products/":
        return re.search(r'<div class="catalog-stats">.*?</div></div></div></section>',markup,re.S)[0].split("</section>")[0].removesuffix("</div>")
    if route=="/about/":
        return re.search(r'<div class="mould-about-stats">.*?</div></div></section>',markup,re.S)[0].removesuffix("</section>")
    return re.search(r'<div class="trust-row"[^>]*>.*?</div></div></div>',markup,re.S)[0].removesuffix("</div>")


def run_case(mode):
    import renderer_state_snapshot_loader as loader
    from content_source_policy import ContentSourcePolicy
    state={"site":"leyamould","publishRevision":55,"pageBodies":[],"translations":[]}
    if mode=="snapshot":
        for route in ROUTES:
            for lang in ["en","es"]:
                widget=legacy_widget(route,lang)
                # Owner-authored HTML next to the known widget must survive without reserialization.
                owner = '<p id="owner-note" data-ref="keep > 500+">Registro 2025: 51 destinos.</p>'
                content=widget+owner
                if lang=="en":
                    state["pageBodies"].append({"route":route,"mainHtml":content})
                else:
                    state["translations"].append({"resourceId":"page:"+route,"locale":"es",
                        "content":{"title":"Prueba editorial","description":"Registro de prueba.","mainHtml":content}})
    with tempfile.TemporaryDirectory() as work, patch.object(loader,"OUTPUT",Path(work)), patch.object(loader,"STATE",state), patch.object(loader,"CONTENT_POLICY",ContentSourcePolicy(False)):
        from leya_build import generate
        generate()
        for route in ROUTES:
            for lang in ["en","es"]:
                src=(Path(work)/("es" if lang=="es" else "")/route.strip("/")/"index.html").read_text(encoding="utf8")
                main=re.search(r'<main\b[^>]*>(.*?)</main>',src,re.S)[1]
                for number in ("40+","60+","500+","2000+"):
                    assert f">{number}</" not in main,(mode,lang,route,number)
                assert ">15+</" in main,(mode,lang,route)
                if route=="/products/":
                    if mode=="template":
                        count=len(re.findall(r'class="cap-series-card"',main))
                        assert count>0 and f"<strong>{count}</strong>" in main,(lang,count)
                    else: assert "<strong>13</strong>" in main
                if mode=="snapshot": assert 'id="owner-note" data-ref="keep > 500+"' in main,(lang,route)
                elif route in ("/contact/","/request-sample/"):
                    assert "amyhu@leyamould.com" in main and "+8613606727715" in main
    print("COMPANY_CLAIMS_RENDER_OK",mode,8)


def main():
    # Independent fresh imports ensure each build consumes the intended state.
    for mode in ("template","snapshot"):
        subprocess.run([sys.executable,"-B",str(Path(__file__).resolve()),mode],check=True)
    # Execute the actual fallback definitions; do not infer the Spanish URL
    # from the English link or test locale branching with hand-built data.
    script=(ROOT/"assets/site.js").read_text(encoding="utf8")
    definitions=script[script.index(" const esHero="):script.index(" if(Array.isArray(runtimeUI.slides)")]
    for lang in ("es","es-MX","en"):
        probe="const document={documentElement:{lang:"+json.dumps(lang)+"}};"+definitions+"console.log(JSON.stringify(slides[1]));"
        slide=json.loads(subprocess.run(["node","-"],input=probe,encoding="utf8",capture_output=True,check=True).stdout)
        if lang.startswith("es"):
            assert (slide["title"],slide["link"],slide["alt"],slide["cta"])==("Consultas sobre <span>proyectos de moldes</span>","/es/contact/#inquiry","Taller de fabricación de moldes","Contactar →")
        else:
            assert (slide["title"],slide["link"],slide["alt"],slide["cta"])==("<span>Mould Project</span> Enquiries","/contact/#inquiry","Mould workshop reference","Get in Touch →")
    from renderer_domains.company_claims import company_stats, retire_legacy_company_cards, shipping_answer
    custom=[{"label":"500+","title":"Moulds Delivered","source":"Reviewed 2025 dispatch register"},
            {"label":"61","title":"Countries Served"},{"label":"500+","title":"Records in the 2025 archive"}]
    assert company_stats([{"label":"500+","title":"Moulds Delivered"},*custom])==custom
    old='<div><strong>40+</strong><span>COUNTRIES SERVED</span></div>'
    wrapper='<div class="catalog-stats">'+old+'</div>'
    custom_page=('<script>const demo='+json.dumps(wrapper)+'</script><!--'+wrapper+'--><template>'+wrapper+'</template>'
                 '<div class="catalog-stats" data-owner="1">'+old+'</div><div hidden>'+wrapper+'</div>'
                 '<div class="catalog-stats"><div data-evidence="dated">'+old+'</div></div>')
    assert retire_legacy_company_cards("/products/",custom_page)==custom_page
    assert retire_legacy_company_cards("/about/",wrapper)==wrapper
    for lang,question,answer in [("en","🌍 Do you ship internationally?","Yes, we serve 60+ countries worldwide."),
                               ("es","🌍 ¿Realizan envíos internacionales?","Sí, atendemos a más de 60 países.")]:
        question_html='<div class="faq-list"><div class="faq-item"><p class="faq-q">'+question+'</p><p class="faq-a">'
        old_html=question_html+answer+'</p></div></div>'
        new=shipping_answer(question,answer)
        assert new!=answer and new in retire_legacy_company_cards("/contact/",old_html)
        note=old_html.replace(answer,answer+" (2025).")
        assert retire_legacy_company_cards("/contact/",note)==note
    print("LEYA_COMPANY_CLAIMS_OK 16 real rendered pages; exact CMS/FAQ and owner preservation")


if __name__=="__main__":
    run_case(sys.argv[1]) if len(sys.argv)>1 else main()

