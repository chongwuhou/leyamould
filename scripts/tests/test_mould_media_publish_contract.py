"""Guard the LEYA media, revision and release-index contract.

These checks are intentionally source-level: they prevent a future cleanup
from making the public media index optional or allowing R2 changes to bypass
the D1 publish revision used by the release pipeline.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def source(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")

usage = source("functions/_shared/r2-usage.js")
assert "d1Revision!==liveRevision" in usage
assert "D1 publish revision does not match the live Pages media index" in usage
assert "publishRevision:d1Revision" in usage

replace = source("functions/api/admin/media-replace.js")
assert "bumpPublishRevision" in replace
assert replace.count("bumpPublishRevision(c.env.LEYA_DB)") >= 2
assert "LEYA_DB missing; media revision cannot be recorded" in replace

snapshot = source("functions/api/build-snapshot.js")
assert "site_state WHERE key IN ('brand_config','contact_config','language_config','admin_security_config','publish_revision','home_banner_config','common_copy','page_copy')" in snapshot
assert "FROM submissions" not in snapshot
assert "MOULD_ROUTES.has" in snapshot and "MOULD_MODELS.has" in snapshot

index_script = source("scripts/release/r2_usage_index.py")
assert '"site":"leyamould"' in index_script
assert '"publishRevision":meta["publishRevision"]' in index_script

build_script = source("scripts/release/build_release.py")
assert "def source_revision()" in build_script
assert "CF_PAGES_COMMIT_SHA" in build_script
assert "generate_r2_usage_index(DIST" in build_script

workflow = source(".github/workflows/publish-leyamould.yml")
assert "python scripts/release/r2_usage_index.py" in workflow
assert "python scripts/tests/test_r2_usage_index.py" in workflow
assert "python scripts/content/upload_legacy_mould_media.py" not in workflow
# D1 is never seeded or mutated by the normal release workflow.
assert "python scripts/migrate_mould_content.py" not in workflow
assert "Deploy bootstrap source release before D1 seed" not in workflow
assert workflow.index("Fetch reviewed LEYA D1 build snapshot") < workflow.index("Build mould source release")
assert "LEYA_RELEASE_SHA: ${{ github.sha }}" in workflow
assert "python scripts/release/verify_production_release.py" in workflow
assert "configured locales" in workflow

print("LEYA_MOULD_MEDIA_PUBLISH_CONTRACT_PASSED")



# The existing reviewed actor must default to a read-only preview. Only the
# precise prior approval receipt can turn this same packet into an apply.
import base64
import copy
import importlib.util
import json
import sys
from unittest.mock import patch

actor_file = ROOT / "scripts/content/publish_mould_api_batch.py"
spec = importlib.util.spec_from_file_location("reviewed_media_actor", actor_file)
actor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(actor)
plan_file = ROOT / "content_batches/reviewed-media-20261227/plan.json"
plan = json.loads(plan_file.read_text(encoding="utf-8"))
posts, media = [], []
for item in plan["items"]:
    payload_path = next(p for p in (ROOT / "content_batches").glob("*/payload.json")
                        if (p.parent / (item["slug"] + ".webp.b64")).is_file())
    payload = json.loads(payload_path.read_text(encoding="utf-8"))
    post = next(p for p in payload["posts"] if p["slug"] == item["slug"])
    raw = base64.b64decode((payload_path.parent / (item["slug"] + ".webp.b64")).read_text(encoding="utf-8"))
    assert actor._review_webp(raw)
    if item["credit"]["fit"] == "approved":
        assert actor._review_credit(item["credit"])
        posts.append({**post, "mediaReview": item})
        media.append({"path": item["current"]["path"], "contentType": "image/webp", "contentBase64": base64.b64encode(raw).decode("ascii")})
assert len(posts) == 5 and actor.validate_new_news_media({"posts": posts}, media)
assert actor.validate_new_news_media({"posts": [{k:v for k,v in p.items() if k!="mediaReview"} for p in posts]}, media) is False
for mutate in (
    lambda p: p[0]["mediaReview"]["credit"].update(fit="pending"),
    lambda p: p[0]["mediaReview"]["credit"].update(sourceUrl="https://user@localhost/source"),
    lambda p: p[0]["mediaReview"]["credit"].update(licenseUrl="https://example.org/fake"),
    lambda p: p[0]["mediaReview"]["current"].update(sha256="0"*64),
):
    altered = copy.deepcopy(posts);mutate(altered)
    try: actor.validate_new_news_media({"posts": altered}, media)
    except SystemExit: pass
    else: raise AssertionError("unreviewed media reached the existing R2 uploader")
preview = {"plan":{"revision":"72","rows":[]},"planDigest":"test-receipt"}
for operation in ("plan","apply"):
    env = {"CLOUDFLARE_API_TOKEN":"offline-test"}
    if operation=="apply": env["LEYA_REVIEWED_MEDIA_APPROVAL"]=json.dumps(preview)
    with patch.dict(actor.os.environ, env, clear=True), patch.object(sys,"argv",[str(actor_file),str(plan_file)]), \
         patch.object(actor,"request_json",return_value={"success":True,"action":operation,"verified":True,"changed":6 if operation=="apply" else 0}) as request, \
         patch.object(actor,"report_build") as report:
        actor.main()
        path, _, sent = request.call_args.args
        assert request.call_count==1 and path=="/api/admin/blog-batch" and sent["action"]==operation
        assert sent.get("approval")== (preview if operation=="apply" else None)
        report.assert_called_once_with(operation=="apply")
print("LEYA_REVIEWED_MEDIA_ACTOR_OK 5 reviewed actual uploads; previous unreviewed rerun read/compare only; preview and explicit apply use one existing endpoint; no test network")
