#!/usr/bin/env python3
"""Read only the reviewed, public LEYA MOULD build inputs from its own D1.

Never serialize Cloudflare credentials. Require a functioning authorized API,
never silently build stale content when the authenticated fetch fails.
"""
import json
import os
from pathlib import Path
import urllib.request
import urllib.error
import time
from urllib.parse import urlencode
from reviewed_media_gate import checked_audit_scope

ROOT=Path(__file__).resolve().parents[2]
OUTPUT=ROOT/"_local_ops"/"build-snapshot.json"

def live_media_baseline():
    # The prior actual production build, not the newest historical review.
    # This small read is separate from the authenticated D1 snapshot; if it
    # is unavailable a reviewed-media release fails closed.
    try:
        request=urllib.request.Request("https://leyamould.com/build-meta.json?release_audit="+str(time.time_ns()),
            headers={"Cache-Control":"no-store","User-Agent":"LEYA-CI-Build/1.0"})
        with urllib.request.urlopen(request,timeout=30) as response:
            if response.status!=200: return None
            meta=json.load(response)
        if not isinstance(meta,dict):return None
        revision=meta.get("publishRevision")
        if meta.get("siteOrigin")=="https://leyamould.com" and meta.get("pagesProject")=="leyamould" and type(revision) is int and 0<=revision<=9007199254740991:
            return revision
    except (OSError,ValueError,TypeError):
        pass
    return None


def main():
    token=os.environ.get("CLOUDFLARE_API_TOKEN","")
    if not token:raise SystemExit("LEYA build token unavailable")
    baseline=live_media_baseline()
    audit_query=("?"+urlencode({"reviewedMediaSince":baseline})) if baseline is not None else ""
    request=urllib.request.Request(
        "https://leyamould.com/api/build-snapshot"+audit_query,
        headers={"Authorization":"Bearer "+token,"Cache-Control":"no-store",
                 "User-Agent":"LEYA-CI-Build/1.0"})
    # Transient Cloudflare D1/Pages 429/5xx can occur while publishing.
    # Retry the same authenticated read, with bounded backoff. Never use a
    # prior local snapshot as a fallback or retry authorization failures.
    for attempt in range(5):
        try:
            with urllib.request.urlopen(request,timeout=35) as response:
                payload=json.load(response)
            break
        except urllib.error.HTTPError as err:
            if err.code not in (429,500,502,503,504) or attempt==4:
                raise
            pause=(5,10,15,20)[attempt]
            print("LEYA_SNAPSHOT_TRANSIENT_RETRY",attempt+1,"HTTP",err.code,flush=True)
            time.sleep(pause)
        except (TimeoutError,urllib.error.URLError):
            if attempt==4:raise
            pause=(5,10,15,20)[attempt]
            print("LEYA_SNAPSHOT_NETWORK_RETRY",attempt+1,flush=True)
            time.sleep(pause)
    # First rollout may read the old live Function revision before the new
    # build-snapshot endpoint is deployed. The follow-up build consumes D1 blogPosts.
    payload.setdefault("blogPosts",[])
    payload.setdefault("modelReferences",[])
    # The authenticated build snapshot endpoint is the only D1 read boundary.
    # Do not query D1 directly from the runner and do not substitute a
    # repository/renderer translation fallback.
    if not isinstance(payload.get("translations"), list):
        raise RuntimeError("Build snapshot schema missing translations")
    if payload.get("site")!="leyamould" or payload.get("schemaVersion")!=1:
        raise RuntimeError("Build snapshot did not identify LEYA MOULD")
    if (not isinstance(payload.get("pages"),list)
            or not isinstance(payload.get("products"),list)
            or not isinstance(payload.get("blogPosts"),list)
            or not isinstance(payload.get("modelReferences"),list)):
        raise RuntimeError("Build snapshot schema missing required pages/products/blogPosts/modelReferences")
    audit = payload.get("modelReferenceAudit")
    if not isinstance(audit, dict) or not isinstance(audit.get("publishedIssues"), list):
        # The currently deployed Function may predate the audit field.  Do
        # not weaken the gate or use a fallback: derive the same fail-closed
        # audit from the published rows so the first backend rollout reports
        # the real data problem instead of a schema mismatch.
        issues=[]
        for row in payload["modelReferences"]:
            if not isinstance(row,dict):
                issues.append({"slug":"unknown","issues":["row"]})
                continue
            source_url=str(row.get("sourceUrl") or row.get("source_url") or "")
            source_image=str(row.get("sourceImage") or row.get("source_image") or "")
            image=str(row.get("image") or row.get("imagePath") or row.get("image_path") or "")
            row_issues=[]
            if not source_url.lower().startswith("https://"): row_issues.append("source_url")
            if not source_image.lower().startswith("https://"): row_issues.append("source_image")
            if not image.startswith("/media/"): row_issues.append("r2_image")
            if row_issues: issues.append({"slug":str(row.get("slug") or "unknown"),"issues":row_issues})
        audit={"total":len(payload["modelReferences"]),"published":len(payload["modelReferences"]),"draft":0,"publishedIssues":issues}
        payload["modelReferenceAudit"]=audit
    model_rows = payload["modelReferences"]
    model_slugs = [str(row.get("slug") or "").strip().lower() for row in model_rows if isinstance(row, dict)]
    if not model_rows:
        raise RuntimeError("D1 model reference gate requires at least one published model reference")
    if len(model_slugs) != len(model_rows) or len(set(model_slugs)) != len(model_slugs):
        raise RuntimeError("D1 model reference gate found missing or duplicate slugs")
    reported_total = int(audit.get("total", 0) or 0)
    reported_published = int(audit.get("published", 0) or 0)
    if reported_published != len(model_rows) or reported_total < reported_published:
        raise RuntimeError("D1 model reference audit does not match the published snapshot")
    if audit["publishedIssues"]:
        categories=sorted({issue for row in audit["publishedIssues"] for issue in (row.get("issues") or [])})
        print("LEYA_MODEL_REFERENCE_GATE_BLOCKED", "total", audit.get("total",0), "published", audit.get("published",0), "issues", len(audit["publishedIssues"]), "categories", ",".join(categories), flush=True)
        raise RuntimeError("Published D1 model references failed the review gate")
    # The response owns the raw R2 digest and its D1 revision. Never inject a
    # fake proof or assume an old backend checked bytes when it did not.
    payload["reviewedMediaBaseline"]=baseline
    scope=checked_audit_scope(payload)
    print("LEYA_REVIEWED_MEDIA_PREDEPLOY_AUDIT",len(scope),"actual new R2 objects",flush=True)
    OUTPUT.parent.mkdir(parents=True,exist_ok=True)
    OUTPUT.write_text(json.dumps(payload,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    print("LEYA_BUILD_INPUT_READY",
          "revision",payload.get("publishRevision"),
          "pages",len(payload["pages"]),
          "products",len(payload["products"]),
          "blogPosts",len(payload["blogPosts"]),
          "modelReferences",len(payload["modelReferences"]),
          "modelDrafts",int(audit.get("draft",0) or 0),
          "translations",len(payload.get("translations",[])))
if __name__=="__main__":main()


