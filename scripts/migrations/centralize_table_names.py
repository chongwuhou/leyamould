#!/usr/bin/env python3
"""Move D1 table identifiers out of Pages Functions SQL strings.

The database keeps its historical ``xuyi_*`` identifiers for compatibility.
Application code must obtain them from ``functions/_shared/table-names.js`` so
renames, audits and schema checks have one ownership point.  This migration is
lexical on purpose: it changes only JavaScript string/template literals and
does not touch comments, regular expressions, HTML or business values.
"""
from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
TABLE_NAMES = ROOT / "functions" / "_shared" / "table-names.js"
TABLES = {
    "xuyi_translation_sources": "translationSources",
    "xuyi_translation_overrides": "translationOverrides",
    "translation_jobs": "translationJobs",
    "xuyi_blog_posts": "blogPosts",
    "xuyi_blog_drafts": "blogDrafts",
    "xuyi_blog_schedule": "blogSchedule",
    "xuyi_blog_locale_schedule": "blogLocaleSchedule",
    "xuyi_page_content": "pageContent",
    "xuyi_product_content": "productContent",
    "xuyi_product_seo": "productSeo",
    "xuyi_product_reviews": "productReviews",
    "xuyi_media_alt": "mediaAlt",
    "xuyi_review_publication_ledger": "reviewLedger",
    "xuyi_review_publication_ledger_v2": "reviewLedgerV2",
    "xuyi_publish_tasks": "publishTasks",
    "xuyi_publish_runs": "publishRuns",
}


def _replace(content: str) -> tuple[str, int]:
    out: list[str] = []
    i = 0
    replacements = 0
    length = len(content)
    while i < length:
        if content.startswith("//", i):
            end = content.find("\n", i)
            end = length if end < 0 else end
            out.append(content[i:end])
            i = end
            continue
        if content.startswith("/*", i):
            end = content.find("*/", i + 2)
            end = length if end < 0 else end + 2
            out.append(content[i:end])
            i = end
            continue
        if content[i] not in "'\"`":
            out.append(content[i])
            i += 1
            continue
        quote = content[i]
        j = i + 1
        escaped = False
        while j < length:
            char = content[j]
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                break
            j += 1
        if j >= length:
            out.append(content[i:])
            break
        raw = content[i + 1 : j]
        updated = raw
        found = 0
        for table_name, property_name in sorted(TABLES.items(), key=lambda item: -len(item[0])):
            token = "${TABLES." + property_name + "}"
            count = updated.count(table_name)
            if count:
                updated = updated.replace(table_name, token)
                found += count
        if found:
            replacements += found
            if quote != "`":
                updated = updated.replace("`", "\\`")
                out.append("`" + updated + "`")
            else:
                out.append("`" + updated + "`")
        else:
            out.append(content[i : j + 1])
        i = j + 1
    return "".join(out), replacements


def _import_path(path: Path) -> str:
    relative = path.relative_to(ROOT / "functions")
    if relative.parts[0] == "_shared":
        return "./table-names.js"
    if relative.parts[0] == "api" and len(relative.parts) > 1 and relative.parts[1] == "admin":
        return "../../_shared/table-names.js"
    return "../_shared/table-names.js"


def main() -> None:
    changed: list[tuple[str, int]] = []
    for path in sorted((ROOT / "functions").rglob("*.js")):
        if path == TABLE_NAMES:
            continue
        source = path.read_text(encoding="utf-8")
        updated, count = _replace(source)
        # A few compact legacy files contain a string literal immediately
        # after an embedded template expression.  If the one-pass scanner
        # cannot infer that boundary, retry those individual lines; this is
        # still limited to quoted SQL text and remains idempotent.
        if any(name in source for name in TABLES) and not count:
            rows = []
            for line in source.splitlines(keepends=True):
                changed_line, line_count = _replace(line)
                rows.append(changed_line)
                count += line_count
            updated = "".join(rows)
        if not count:
            continue
        import_path = _import_path(path)
        import_line = f'import {{ TABLES }} from "{import_path}";\n'
        if "table-names.js" not in updated:
            updated = import_line + updated
        path.write_text(updated, encoding="utf-8")
        changed.append((str(path.relative_to(ROOT)), count))
    print(f"CENTRALIZED_TABLE_IDENTIFIERS files={len(changed)} replacements={sum(c for _, c in changed)}")
    for path, count in changed:
        print(f"{path}\t{count}")


if __name__ == "__main__":
    main()
