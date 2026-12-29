#!/usr/bin/env python3
"""Fast, dependency-free guard for the canonical human/AI operating contract."""

from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
RUNBOOK = ROOT / "项目圣经" / "LEYA统一执行手册.md"
POINTERS = [
    ROOT / "AGENTS.md",
    ROOT / "PROJECT_CHANGE_POLICY.md",
    ROOT / "README.md",
    ROOT / "docs" / "AI_COLLABORATION_QUICKSTART_ZH.md",
    ROOT / "docs" / "XUYI_OPERATIONAL_RUNBOOK_ZH.md",
]
REQUIRED_SECTIONS = (
    "## 1. 四个真源",
    "## 2. 先判定任务边界",
    "## 3. 标准写入顺序",
    "### 3.1 唯一生产发布链（后续严格执行）",
    "### 3.1.3 日常唯一门禁（防止重复踩坑）",
    "## 历史设计归因与可安全清理边界（2026-12-29）",
    "## 3.2 工程接手地图（唯一人工指南）",
    "## 4. LEYA 内容模块门禁",
    "## 5. 多语、SEO 与 GEO 审计",
    "## 6. 媒体标准",
    "## 7. 构建、发布和回滚",
    "## 9. 永久禁止",
)
FORBIDDEN_IN_CANONICAL = (
    "默认 en/es/pt/ru/tr",
    "五语页面",
    "五语言核验",
)

def fail(message: str) -> None:
    print(f"::error::{message}")
    sys.exit(1)

if not RUNBOOK.is_file():
    fail("missing canonical operating runbook")

runbook = RUNBOOK.read_text(encoding="utf-8")
missing = [section for section in REQUIRED_SECTIONS if section not in runbook]
if missing:
    fail("runbook missing sections: " + ", ".join(missing))
if "用户明确授权" not in runbook or "浏览器" not in runbook:
    fail("runbook is missing the authorization/browser boundary")
for token in FORBIDDEN_IN_CANONICAL:
    if token in runbook:
        fail(f"hardcoded live value remains in runbook: {token}")

for path in POINTERS:
    if not path.is_file():
        fail(f"missing handoff/policy file: {path.relative_to(ROOT)}")
    text = path.read_text(encoding="utf-8")
    if "LEYA统一执行手册.md" not in text:
        fail(f"file does not point to the canonical project Bible: {path.relative_to(ROOT)}")

quickstart = (ROOT / "docs" / "AI_COLLABORATION_QUICKSTART_ZH.md").read_text(encoding="utf-8")
if re.search(r"默认\s*(en/es/pt/ru/tr)|五语页面|五语言核验", quickstart):
    fail("quickstart still contains a fixed locale-count instruction")

workflow = (ROOT / ".github" / "workflows" / "publish-leyamould.yml").read_text(encoding="utf-8")
if "schedule_blog_20261103" in workflow:
    fail("historical date-specific workflow input remains")
if re.search(r"^\s*- name: (?:Prepare|Publish|Upload|Repair|Schedule|Rebuild|Double).*20\d{2}", workflow, re.MULTILINE):
    fail("historical date-specific release step remains in the live publisher")

workflow = (ROOT / ".github" / "workflows" / "publish-leyamould.yml").read_text(encoding="utf-8")
if "schedule_blog_20261103" in workflow:
    fail("historical date-specific workflow input remains")
if re.search(r"^\s*- name: (?:Prepare|Publish|Upload|Repair|Schedule|Rebuild|Double).*20\d{2}", workflow, re.MULTILINE):
    fail("historical date-specific release step remains in the live publisher")
if re.search(r"scripts/[^\s]*20\d{2}", workflow):
    fail("historical date-specific script remains in the live publisher")
if re.search(r"(?i)(?:five|four|fifteen|twenty)[ -]language", workflow):
    fail("fixed locale batch wording remains in the live publisher")


if "Bootstrap reviewed Blog cleanup endpoint" in workflow:
    fail("one-time Blog cleanup publisher remains in the live workflow")
if "Apply reviewed localized Blog index and copy cleanup" in workflow:
    fail("one-time Blog index cleanup remains in the live workflow")
if "Bootstrap reviewed Blog SEO phase-two correction endpoint" in workflow:
    fail("one-time Blog SEO publisher remains in the live workflow")
if "Apply reviewed Blog SEO phase-two D1 corrections" in workflow:
    fail("one-time Blog SEO correction remains in the live workflow")
if "cancel-in-progress: true" not in workflow:
    fail("superseded production runs are not cancelled")
if "scripts/tests/test_pages_functions_syntax.py" not in workflow:
    fail("Pages Function syntax gate is missing")
if "scripts/tests/test_mould_release.py" not in workflow:
    fail("mould release compatibility gate is missing")

if "scripts/tests/test_repository_hygiene.py" not in workflow:
    fail("repository hygiene gate is missing")
if "scripts/release/preflight.py" not in workflow:
    fail("daily preflight is missing from the live publisher")
if workflow.find("python scripts/release/preflight.py") > workflow.find("python scripts/release/fetch_build_snapshot.py"):
    fail("daily preflight must run before the D1 snapshot fetch")

print("Operating runbook guard passed: one source of truth, human/API modes, authorization boundary, D1-driven locales, one generic publisher, and generic regression tests are documented.")



