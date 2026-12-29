#!/usr/bin/env python3
"""Hard, read-only checks before touching LEYA's production deployment.

This is the single daily release preflight.  It deliberately checks the
recurring failure modes that used to be rediscovered by hand: an accidental
scheduled/one-off publisher, a missing D1 snapshot gate, a reintroduced legacy
writer, or a workflow that bypasses the canonical release chain.
"""
from pathlib import Path
import json
import sys
import re
import importlib.util

ROOT=Path(__file__).resolve().parents[2]
cfg=json.loads((ROOT/"deployment/site.config.json").read_text(encoding="utf-8"))

def read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else ""

source_workflow = ROOT / ".github/workflows/publish-leyamould.yml"
reviewed_workflow = ROOT / ".github/workflows/publish-reviewed-mould-blog.yml"
source_text = read(source_workflow)
reviewed_text = read(reviewed_workflow)
workflow_files = list((ROOT / ".github/workflows").glob("*.y*ml"))

def before(text: str, first: str, second: str) -> bool:
    a, b = text.find(first), text.find(second)
    return a >= 0 and b >= 0 and a < b

def no_schedule(text: str) -> bool:
    return not re.search(r"(?m)^\s*schedule\s*:", text)

def legacy_boundary_ok() -> bool:
    try:
        manifest_path = ROOT / "scripts/legacy/legacy_boundary_manifest.py"
        spec = importlib.util.spec_from_file_location("_leya_legacy_boundary", manifest_path)
        if spec is None or spec.loader is None:
            return False
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.validate()
        return True
    except Exception:
        return False

forbidden_paths = (
    ".github/publish-markers",
    "functions/api/admin/content-seed.js",
    "functions/api/admin/mould-content-seed-20261124.js",
    "functions/api/admin/scheduler-runner.js",
    "scripts/build.py",
    "scripts/mould_build.py",
)
marker_names = {".dispatch-marker", ".publish-trigger", "_one_time_trigger"}
marker_files = [
    p for p in (ROOT / ".github").rglob("*")
    if p.is_file() and p.name in marker_names
]
checks={
 "site origin":cfg["site"]["origin"]=="https://leyamould.com",
 "Cloudflare Pages identity":cfg["cloudflare"]["pagesProjectName"]=="leyamould",
 "D1 isolated":cfg["cloudflare"]["d1Database"]=="leyamould-d1" and cfg["cloudflare"]["d1Binding"]=="LEYA_DB",
 "R2 isolated":cfg["cloudflare"]["r2Bucket"]=="leyamould-r2" and cfg["cloudflare"]["r2Binding"]=="LEYA_ASSETS",
 "Explicit indexing flag is boolean":type(cfg["site"]["indexingApproved"]) is bool,
 "Independent template files":all((ROOT/"templates/site"/(name+".html")).is_file() for name in ("shell","header","footer","sidebar")),
 "Independent Pages Functions":all((ROOT/p).is_file() for p in ("functions/blog/[[path]].js","functions/api/admin/blog.js","functions/api/admin/publish.js","functions/api/publish-state.js")),
 "GitHub Actions configured":source_workflow.is_file() and reviewed_workflow.is_file(),
 "Build artifact isolated":(ROOT/"scripts/release/build_release.py").is_file(),
 "Scheduler locale count is D1-driven":"prepared.length!==locales.length" in (ROOT/"functions/_shared/blog-publisher.js").read_text(encoding="utf-8"),
 "Strict D1 snapshot gate":'LEYA_REQUIRE_D1_SNAPSHOT: "1"' in source_text and "scripts/release/fetch_build_snapshot.py" in source_text,
 "Canonical preflight runs before snapshot fetch":before(source_text, "run: python scripts/release/preflight.py", "run: python scripts/release/fetch_build_snapshot.py"),
 "Source workflow has no scheduler":all(no_schedule(read(path)) for path in workflow_files),
 "Reviewed publisher is manual-only":(
     "workflow_dispatch:" in reviewed_text
     and not re.search(r"(?m)^\s*(?:push|schedule):", reviewed_text)
 ),
 "No local fallback in production workflow":"LEYA_ALLOW_LOCAL_FALLBACK" not in source_text,
 "Legacy boundary manifest passes":legacy_boundary_ok(),
 "No one-off marker files":not marker_files and not any((ROOT / path).exists() for path in forbidden_paths),
 "No dated workflow names":not any(re.search(r"20\d{2}", path.name) for path in workflow_files),
}
for name,ok in checks.items():print(("PASS" if ok else "FAIL"),name)
if not all(checks.values()):sys.exit("LEYA_PREFLIGHT_FAILED")
print("LEYA_PREFLIGHT_PASSED",len(checks),"checks")


