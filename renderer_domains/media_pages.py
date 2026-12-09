"""Canonical site-page rendering domain."""
from __future__ import annotations
from contextvars import ContextVar
import html
import json
import os
import re
from pathlib import Path


from .context_binding import bind_context
def samples_page(locale: str) -> str:
    cap = "https://www.cap-molds.com"
    title = "Plastic Cap Samples" if locale == "en" else ("Muestras de tapas de plástico" if locale == "es" else _domain_state().text(locale, "samples"))
    subtitle = ("Explore una amplia variedad de tapas de plástico fabricadas con nuestros moldes de inyección de alta precisión. Cada tapa muestra lo que pueden producir nuestros moldes, desde cierres estándar de agua hasta diseños complejos con precinto." if locale == "es" else "Explore a wide variety of plastic bottle caps that we manufacture using our high-precision injection molds. Each cap is a sample of what our molds can produce — from standard water closures to complex tamper-evident designs.")
    cards = []
    sample_rows = _domain_state().spanish_sample_items() if locale == "es" else _domain_state().SAMPLE_ITEMS
    for item in sample_rows:
        applications = ''.join('<li>' + _domain_state().esc(app) + '</li>' for app in item["applications"])
        cards.append(
            '<article class="sample-card">'
            '<img class="sample-image" src="' + _domain_state().legacy_media_url('/images/samples/' + str(item["image"])) + '" alt="' + _domain_state().esc(item["alt"]) + '" loading="lazy" decoding="async">'
            '<div class="sample-body"><h2 class="sample-name">' + _domain_state().esc(item["name"]) + '</h2>'
            '<p class="sample-desc">' + _domain_state().esc(item["description"]) + '</p>'
            '<div class="sample-mold">🛠️ ' + _domain_state().esc(item["mold"]) + '</div>'
            '<div class="sample-applications"><h4>' + ("Aplicaciones" if locale == "es" else "Applications") + '</h4><ul>' + applications + '</ul></div></div></article>'
        )
    contact = _domain_state().shared_cta(locale, "samples")
    return _domain_state().intro(locale, title, subtitle, "/samples/") + '<section class="samples-page"><div class="sample-list">' + ''.join(cards) + '</div>' + contact + '</section>'

def video_card(item: dict, locale: str) -> str:
    raw_title = item.get("titleEs") if locale == "es" else (item.get("titleEn") or item.get("title") or "")
    if not str(raw_title or "").strip():
        return ""
    raw_description = item.get("descriptionEs" if locale == "es" else "description") or item.get("description", "")
    if locale == "es":
        raw_title = _domain_state().spanish_ui_text(raw_title)
        raw_description = _domain_state().spanish_ui_text(raw_description)
    title = _domain_state().esc(raw_title)
    description = _domain_state().esc(raw_description)
    video_id = _domain_state().esc(item.get("videoId", ""))
    published = _domain_state().esc(item.get("publishedAt", ""))
    date_text = "" if not item.get("publishedAt") else item["publishedAt"][:10]
    if locale == "es" and date_text:
        try:
            year, month, day = date_text.split("-")
            date_text = f"{day}/{month}/{year}"
        except ValueError:
            pass
    play_label = "Reproducir vídeo" if locale == "es" else "Play video"
    return ('<article class="video-card" data-video-id="' + video_id + '">'
        '<div class="video-thumb" data-video-id="' + video_id + '" role="button" tabindex="0" aria-label="' + _domain_state().esc(play_label + ': ' + raw_title) + '">'
        '<img src="https://i.ytimg.com/vi/' + video_id + '/mqdefault.jpg" alt="' + title + '" loading="lazy" decoding="async">'
        '<span class="play-icon" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z"></path></svg></span></div>'
        '<div class="video-body"><time class="video-date" datetime="' + published + '"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10 10-4.5 10-10S17.5 2 12 2zm0 18c-4.41 0-8-3.59-8-8s3.59-8 8-8 8 3.59 8 8-3.59 8-8 8zm.5-13H11v6l5.25 3.15.75-1.23-.75-1.23-4.5-2.67V7z"></path></svg>' + _domain_state().esc(date_text) + '</time>'
        '<h2 class="video-title"><button type="button" class="video-title-link" data-video-id="' + video_id + '">' + title + '</button></h2>'
        '<p class="video-desc">' + description + '</p></div></article>')

def video_page(locale: str) -> str:
    title = "Video Gallery" if locale == "en" else "Galería de vídeos"
    subtitle = ("Watch our latest mould demonstrations, factory tours, and technical insights. See LEYA MOULD in action."
                if locale == "en" else "Vea nuestras demostraciones de moldes, recorridos de fábrica y conocimientos técnicos. Descubra LEYA MOULD en acción.")
    videos = _domain_state().STATE.get("youtubeVideos") if isinstance(_domain_state().STATE.get("youtubeVideos"), list) else []
    videos = [item for item in videos if isinstance(item, dict) and re.fullmatch(r"[A-Za-z0-9_-]{11}", str(item.get("videoId") or ""))]
    if not videos:
        videos = _domain_state().VIDEO_SEED
    if locale == "es":
        videos = [
            dict(item, titleEs=_domain_state().spanish_ui_text(item.get("titleEs") or ""), descriptionEs=_domain_state().spanish_ui_text(item.get("descriptionEs") or item.get("description") or ""))
            for item in videos
            if str(item.get("titleEs") or "").strip().casefold() not in {"", "回退英文", "english fallback", "fallback to english"}
        ]
    cards = ''.join(video_card(item, locale) for item in videos)
    empty = "No videos found yet." if locale == "en" else "Todavía no hay vídeos."
    labels = {"close": "Close video" if locale == "en" else "Cerrar vídeo", "play": "Play video" if locale == "en" else "Reproducir vídeo"}
    payload = json.dumps(videos, ensure_ascii=False).replace("</", "<\\/")
    body = ('<section class="video-gallery-page" data-video-gallery data-public-api="/api/youtube-videos">'
        '<div class="video-grid" id="videoGrid">' + cards + '</div>'
        '<p class="video-empty" id="videoEmpty" hidden>' + empty + '</p>'
        '<div class="video-modal" id="videoModal" aria-hidden="true"><div class="video-modal-inner" role="dialog" aria-modal="true" aria-label="' + _domain_state().esc(title) + '">'
        '<button type="button" class="close-modal" id="closeVideoModal" aria-label="' + _domain_state().esc(labels["close"]) + '">×</button><iframe id="videoIframe" title="' + _domain_state().esc(labels["play"]) + '" allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe></div></div>'
        '<script type="application/json" id="videoSeed">' + payload + '</script>'
        '<script>(()=>{const root=document.querySelector("[data-video-gallery]");if(!root)return;const grid=document.getElementById("videoGrid"),empty=document.getElementById("videoEmpty"),modal=document.getElementById("videoModal"),frame=document.getElementById("videoIframe"),close=document.getElementById("closeVideoModal");const lang=document.documentElement.lang||"en";const esc=v=>String(v??"").replace(/[&<>"\']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",\"":"&quot;","\'":"&#39;"}[c]));const date=v=>{try{return new Intl.DateTimeFormat(lang,{year:"numeric",month:"long",day:"numeric"}).format(new Date(v))}catch{return v||""}};const card=v=>{const id=esc(v.videoId||"");if(!/^[A-Za-z0-9_-]{11}$/.test(id))return "";const title=v.title||((lang==="es"?v.titleEs:v.titleEn)||"");if(!title)return "";return `<article class="video-card" data-video-id="${id}"><div class="video-thumb" data-video-id="${id}" role="button" tabindex="0" aria-label="${esc((lang==="es"?"Reproducir vídeo: ":"Play video: ")+title)}"><img src="https://i.ytimg.com/vi/${id}/mqdefault.jpg" alt="${esc(title)}" loading="lazy" decoding="async"><span class="play-icon" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z"></path></svg></span></div><div class="video-body"><time class="video-date" datetime="${esc(v.publishedAt||"")}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10 10-4.5 10-10S17.5 2 12 2zm0 18c-4.41 0-8-3.59-8-8s3.59-8 8-8 8 3.59 8 8-3.59 8-8 8zm.5-13H11v6l5.25 3.15.75-1.23-.75-1.23-4.5-2.67V7z"></path></svg>${date(v.publishedAt)}</time><h2 class="video-title"><button type="button" class="video-title-link" data-video-id="${id}">${esc(title)}</button></h2><p class="video-desc">${esc(v.description||"")}</p></div></article>`};const render=items=>{grid.innerHTML=(items||[]).map(card).join("");empty.hidden=Boolean(items&&items.length);};const play=id=>{if(!/^[A-Za-z0-9_-]{11}$/.test(id))return;frame.src="https://www.youtube.com/embed/"+id+"?autoplay=1&rel=0";modal.classList.add("active");modal.setAttribute("aria-hidden","false");};const stop=()=>{modal.classList.remove("active");modal.setAttribute("aria-hidden","true");frame.src="";};grid.addEventListener("click",e=>{const t=e.target.closest("[data-video-id]");if(t)play(t.dataset.videoId)});grid.addEventListener("keydown",e=>{if((e.key==="Enter"||e.key===" ")&&e.target.closest("[data-video-id]")){e.preventDefault();play(e.target.closest("[data-video-id]").dataset.videoId)}});close.addEventListener("click",stop);modal.addEventListener("click",e=>{if(e.target===modal)stop()});document.addEventListener("keydown",e=>{if(e.key==="Escape")stop()});fetch(root.dataset.publicApi+"?locale="+encodeURIComponent(lang),{cache:"no-store"}).then(r=>r.ok?r.json():Promise.reject()).then(d=>render(d.items||[])).catch(()=>{});})();</script></section>')
    return _domain_state().intro(locale, title, subtitle, "/video/") + body

def catalog_video_section(locale: str) -> str:
    """Show the five current trial videos on the catalogue page.

    The cards are seeded from the same build snapshot as /video/ and then
    refreshed from the public YouTube-video endpoint, so an admin edit appears
    here without maintaining a second catalogue-specific video list.
    """
    videos = _domain_state().STATE.get("youtubeVideos") if isinstance(_domain_state().STATE.get("youtubeVideos"), list) else []
    videos = [item for item in videos if isinstance(item, dict) and re.fullmatch(r"[A-Za-z0-9_-]{11}", str(item.get("videoId") or ""))]
    if not videos:
        videos = _domain_state().VIDEO_SEED
    if locale == "es":
        videos = [
            dict(item, titleEs=_domain_state().spanish_ui_text(item.get("titleEs") or ""), descriptionEs=_domain_state().spanish_ui_text(item.get("descriptionEs") or item.get("description") or ""))
            for item in videos
            if str(item.get("titleEs") or "").strip().casefold() not in {"", "回退英文", "english fallback", "fallback to english"}
        ]
    videos = videos[:5]
    cards = ''.join(video_card(item, locale) for item in videos)
    payload = json.dumps(videos, ensure_ascii=False).replace("</", "<\\/")
    video_copy = _domain_state().structured_section(locale, "/Plastic-cap-mold.html", "videos", "Cap Mould Trial Videos", "Watch the latest mould trial videos managed from the YouTube video module.", "MOULD TRIALS")
    title = video_copy["title"] or ("Cap Mould Trial Videos" if locale == "en" else "Vídeos de pruebas de moldes")
    description = video_copy["body"] or ("Watch the latest mould trial videos managed from the YouTube video module."
                   if locale == "en" else "Vea los últimos vídeos de pruebas gestionados desde el módulo de vídeos de YouTube.")
    close_label = "Close video" if locale == "en" else "Cerrar vídeo"
    play_label = "Play video" if locale == "en" else "Reproducir vídeo"
    empty_label = "No videos found yet." if locale == "en" else "Todavía no hay vídeos."
    script = '''<script>(()=>{const root=document.querySelector("[data-catalog-videos]");if(!root)return;const grid=document.getElementById("catalogVideoGrid"),empty=document.getElementById("catalogVideoEmpty"),modal=document.getElementById("catalogVideoModal"),frame=document.getElementById("catalogVideoIframe"),close=document.getElementById("catalogVideoClose"),lang=document.documentElement.lang||"en";const esc=v=>String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;","\\\"":"&quot;","'":"&#39;"}[c]));const date=v=>{try{return new Intl.DateTimeFormat(lang,{year:"numeric",month:"long",day:"numeric"}).format(new Date(v))}catch{return v||""}};const card=v=>{const id=String(v.videoId||"");if(!/^[A-Za-z0-9_-]{11}$/.test(id))return "";const title=(lang==="es"?v.titleEs:v.titleEn)||"";if(!title)return "";return `<article class="video-card" data-video-id="${esc(id)}"><div class="video-thumb" data-video-id="${esc(id)}" role="button" tabindex="0" aria-label="${esc((lang==="es"?"Reproducir vídeo: ":"Play video: ")+title)}"><img src="https://i.ytimg.com/vi/${esc(id)}/mqdefault.jpg" alt="${esc(title)}" loading="lazy" decoding="async"><span class="play-icon" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z"></path></svg></span></div><div class="video-body"><time class="video-date" datetime="${esc(v.publishedAt||"")}">${date(v.publishedAt)}</time><h3 class="video-title"><button type="button" class="video-title-link" data-video-id="${esc(id)}">${esc(title)}</button></h3><p class="video-desc">${esc(v.description||"")}</p></div></article>`};const render=items=>{const visible=(items||[]).slice(0,5);grid.innerHTML=visible.map(card).join("");empty.hidden=visible.length>0};const play=id=>{if(!/^[A-Za-z0-9_-]{11}$/.test(id))return;frame.src="https://www.youtube.com/embed/"+id+"?autoplay=1&rel=0";modal.classList.add("active");modal.setAttribute("aria-hidden","false")};const stop=()=>{modal.classList.remove("active");modal.setAttribute("aria-hidden","true");frame.src=""};grid.addEventListener("click",e=>{const target=e.target.closest("[data-video-id]");if(target)play(target.dataset.videoId)});grid.addEventListener("keydown",e=>{if((e.key==="Enter"||e.key===" ")&&e.target.closest("[data-video-id]")){e.preventDefault();play(e.target.closest("[data-video-id]").dataset.videoId)}});close.addEventListener("click",stop);modal.addEventListener("click",e=>{if(e.target===modal)stop()});document.addEventListener("keydown",e=>{if(e.key==="Escape")stop()});fetch(root.dataset.publicApi+"?locale="+encodeURIComponent(lang),{cache:"no-store"}).then(r=>r.ok?r.json():Promise.reject()).then(d=>render(d.items||[])).catch(()=>{});})();</script>'''
    return ('<section class="section catalog-video-section" data-catalog-videos data-public-api="/api/youtube-videos"><div class="shell">'
        + _domain_state().section_heading(locale, video_copy.get("eyebrow") or "MOULD TRIALS", title, description)
        + '<div class="video-gallery-page catalog-video-gallery"><div class="video-grid" id="catalogVideoGrid">' + cards + '</div><p class="video-empty" id="catalogVideoEmpty" hidden>' + _domain_state().esc(empty_label) + '</p></div>'
        + '<div class="video-modal" id="catalogVideoModal" aria-hidden="true"><div class="video-modal-inner" role="dialog" aria-modal="true" aria-label="' + _domain_state().esc(title) + '"><button type="button" class="close-modal" id="catalogVideoClose" aria-label="' + _domain_state().esc(close_label) + '">×</button><iframe id="catalogVideoIframe" title="' + _domain_state().esc(play_label) + '" allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe></div></div>'
        + '<script type="application/json" id="catalogVideoSeed">' + payload + '</script>' + script + '</div></section>')


_DOMAIN_STATE: ContextVar = ContextVar("renderer_domain_state")

def _domain_state():
    try:
        return _DOMAIN_STATE.get()
    except LookupError as exc:
        raise RuntimeError("renderer domain is not bound") from exc

def bind(context) -> None:
    """Bind one immutable renderer state view for this build."""
    _DOMAIN_STATE.set(bind_context(context))
