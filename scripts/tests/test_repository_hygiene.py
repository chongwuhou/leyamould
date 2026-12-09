"""Keep the repository focused on current generic entrypoints and sources.

Historical Blog batch publishers, dated source registries and dated live
verification scripts must not return. D1/CMS and the canonical JSON sources
are the only supported content boundaries.
"""
from pathlib import Path
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
FORBIDDEN=(
    re.compile(r"^scripts/(?:prepare_blog_(?:release|covers|images)|publish_blog_(?:batch|covers|images|translation_repair)|schedule_blog_batch)_20\d+"),
    re.compile(r"^scripts/(?:test_20\d+|test_blog_20\d+|verify_live_blog_20\d+)"),
    re.compile(r"^scripts/test_blog_(?:covers|index_order|localized_schedule|schedule|translation_repair)_20\d+"),
    re.compile(r"^functions/api/admin/blog-(?:batch|covers|images|index-(?:copy|heading)-cleanup|refresh|schedule|translation-repair)-20\d+"),
    re.compile(r"^functions/api/admin/(?:blog-seo-phase2-corrections|collection-seo-refresh|product-seo-(?:promotion|refresh))"),
    re.compile(r"^scripts/(?:publish|verify)_owner_.*20\d{6}.*\.py$"),
    re.compile(r"^data/blog-guides-20\d{6}(?:-\d+)?\.json$"),
    re.compile(r"^data/blog-photo-(?:context-)?corrections-20\d{6}\.json$"),
)
REQUIRED=(
    "functions/api/admin/blog-batch.js",
    "functions/api/admin/blog-media.js",
    "scripts/release/build_release.py",
    "scripts/release/fetch_build_snapshot.py",
    "scripts/tests/test_pages_functions_syntax.py",
    "docs/XUYI_OPERATIONAL_RUNBOOK_ZH.md",
    "data/blog-guides.json",
    "data/blog-photo-corrections.json",
)
def invalid_windows_path(path: str) -> bool:
    """Validate raw Git paths, not a display-quoted listing or checked-out files."""
    reserved = re.compile(r"^(?:CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])(?:\.|$)", re.I)
    forbidden = set(chr(code) for code in (34, 42, 58, 60, 62, 63, 92, 124))
    return any(
        not name or name.endswith((" ", ".")) or reserved.match(name)
        or any(char in forbidden or ord(char) < 32 for char in name)
        for name in path.split("/")
    )


def verify_tracked_paths() -> None:
    listing = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    entries = sorted(set(path for path in listing.decode("utf-8", errors="surrogateescape").split("\0") if path))
    collision = {}
    invalid = []
    for entry in entries:
        if invalid_windows_path(entry):
            invalid.append(entry)
        previous = collision.setdefault(entry.casefold(), entry)
        if entry != previous:
            invalid.extend((previous, entry))
    if invalid:
        raise SystemExit("Windows-incompatible tracked path(s): " + ", ".join(map(ascii, sorted(set(invalid)))))


verify_tracked_paths()

paths=[p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts]
bad=[path for path in paths if any(pattern.search(path) for pattern in FORBIDDEN)]
missing=[path for path in REQUIRED if not (ROOT/path).is_file()]
if bad:
    print("::error::forbidden historical entrypoints remain:")
    print("\n".join(bad))
    sys.exit(1)
if missing:
    raise SystemExit("missing generic entrypoint: "+", ".join(missing))
print("LEYA_REPOSITORY_HYGIENE_PASSED",len(paths),"files")

