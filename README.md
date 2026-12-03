# LEYA MOULD — B2B Static Mould Website

LEYA MOULD Co.,Ltd is the mould-project site at https://leyamould.com.

This repository reuses the verified static-site framework and Pages Functions from the water-bottle project. The water-bottle repository is a read-only reference and is never modified by this project.

## Current source of truth

- Business content, products, page SEO, translations and publish state: this project's Cloudflare D1/CMS.
- Media objects: this project's Cloudflare R2.
- Shared page structure, rendering, tests and release rules: this repository.
- Production target: Cloudflare Pages project `leyamould`, branch `main`.

## Canonical architecture

- **Build entry:** `scripts/release/build_release.py` calls `leya_build.py` exactly once.
- **Renderer:** `leya_renderer.py` is the build facade; semantic page, News,
  chrome, locale, state and SEO boundaries live in the `leya_renderer_*.py`
  modules, with canonical implementations in `renderer_domains/`, and share
  one `RuntimeContext`. `legacy/renderer_compat/` is not a production import.
- **Archived compatibility:** historical water-cup helpers live under `legacy/`;
  old root and JS compatibility entry points have been removed. New code must
  use the LEYA modules directly.
- **Runtime content:** the authenticated D1 build snapshot is the content input;
  R2 stores media objects. Static HTML is an output, never an input.
- **Route ownership:** `data/mould-route-manifest.json` is the editable source;
  `route_manifest.py` and `functions/_shared/route-manifest.js` are generated
  adapters and are checked byte-for-byte before release.
- **Historical route file:** `legacy/xuyi-admin-route-manifest.json` belongs only to the
  archived XUYI admin-route sanitizer. It is not a LEYA route source.
- **Product-category ownership:** `renderer_domains/product_category.py` is the
  canonical product-family renderer; `mould_category_pages.py` is a compatibility
  facade for content export tooling only.
- **Renderer composition:** `renderer_state_assembly.py` is the canonical state assembler. `leya_renderer_state.py` is a thin explicit compatibility export only; it does not bind globals or assemble state. `renderer_bootstrap.py` composes one runtime context from the explicit state surface and canonical domain operations. The old `renderer_domains/site_chrome.py`, `site_pages.py` and `news.py` files are thin compatibility facades; implementation lives in `renderer_domains/compat/` only for historical imports. Do not add dynamic state registries or namespace injection to `leya_renderer.py`.
- Production acceptance also requires the workflow's `build-meta.json` revision
  to match the reviewed `main` commit.

The project Bible [`项目圣经/LEYA统一执行手册.md`](项目圣经/LEYA统一执行手册.md)
is the single human operating guide. `ARCHITECTURE.md`, `OWNERSHIP.md` and
`scripts/SCRIPT_MANIFEST.md` are compact machine/contract indexes only.

## Isolation

- D1: `leyamould-d1`, binding `LEYA_DB`.
- R2: `leyamould-r2`, binding `LEYA_ASSETS`.
- Overflow R2: `leyamould-model-pages`, binding `LEYA_MODEL_PAGES`.
- KV: `LEYA_KV`.
- No water-bottle D1 rows, R2 objects, customer inquiries, credentials or historical business content are migrated.

## Company

- Brand: LEYA MOULD
- Legal name: LEYA MOULD Co.,Ltd
- Address: 4-55,Xicheng New Village,Huangyan Taizhou,Zhejiang Province, China
- Mobile / WhatsApp: +86 136 0672 7715
- Email: amyhu@leyamould.com
- Public languages: English and Spanish

## Reference direction

The mould website front-end will follow the information architecture and visual direction of cap-molds.com, with mould categories and technical content cross-checked against hmould.com. Reference-site images are treated as replaceable source material and are not the project's business-data source.

## Checks

**READ BEFORE EVERY TASK:** `AGENTS.md`, `PROJECT_CHANGE_POLICY.md` and [`项目圣经/LEYA统一执行手册.md`](项目圣经/LEYA统一执行手册.md). The repository-level compatibility constraints in `docs/XUYI_OPERATIONAL_RUNBOOK_ZH.md` remain read-only mandatory rules for this mould project; LEYA-specific content, media and release decisions follow the project Bible.

```powershell
python scripts/release/preflight.py
python scripts/release/build_release.py
python scripts/tests/test_mould_release.py
```

Do not deploy until DNS, independent bindings, CI credentials and a successful clean build are verified.

