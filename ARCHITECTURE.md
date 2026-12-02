# LEYA MOULD architecture map

> 人工执行规则唯一以 `项目圣经/LEYA统一执行手册.md` 为准。本文件只保留
> 机器契约和代码边界索引，不新增第二套流程说明。

This file is the ten-minute orientation guide for a new maintainer. It
describes the current production path, not the historical water-cup/XUYI
framework that remains in the repository for compatibility.

## One production path

```text
Cloudflare D1/CMS + R2
        │  authenticated build snapshot (read only)
        ▼
scripts/fetch_build_snapshot.py
        ▼
scripts/build_release.py
        ▼
leya_build.py
        ▼
leya_renderer.py  →  templates/site + assets  →  dist/
        ▼
Pages Functions bundle + Cloudflare Pages deployment
```

`dist/` and deployed HTML are build outputs. They must never be edited as a
source of truth. A release must use the same snapshot for both clean builds.

The single human handoff and maintenance reference is
[`项目圣经/LEYA统一执行手册.md`](项目圣经/LEYA统一执行手册.md). This map remains a
compact contract index for code and CI; it is not a second operating guide.
`leya_renderer.py` is now a compatibility-preserving facade. Its domain
implementations live in `leya_renderer_shared.py`,
`leya_renderer_product.py`, `leya_renderer_blog.py` and
`leya_renderer_release.py`; the facade binds the current snapshot before each
call so existing CMS/test imports remain safe.

## Responsibilities

| Layer | Canonical location | Responsibility | Must not do |
| --- | --- | --- | --- |
| Content input | D1 snapshot / R2 metadata | Published copy, SEO, locales, media references | Mutate D1 during a build |
| Route contract | `data/mould-route-manifest.json` → `route_manifest.py` / `functions/_shared/route-manifest.js` | One product/site/legacy route manifest; runtime adapter is compatibility-only | Define page copy |
| Static renderer | `leya_renderer.py` facade + `leya_renderer_*.py` domains | Build LEYA HTML, sitemap and locale manifest | Read deployed HTML |
| Shared structure | `templates/site/*.html` | Header, footer, shell, cards and form markup | Own business records |
| Runtime APIs | `functions/api/` and `functions/_shared/` | Admin, snapshot and request-time features | Become a second static renderer |
| Blog persistence | `functions/_shared/blog-repository.js` | D1 blog schema, queries and input normalization | Render HTML, cards or editorial evidence |
| Blog presentation | `functions/_shared/blog-content.js`, `blog-cards.js`, `blog-page.js` + `blog-seo.js` | Article body/evidence, listing cards/order, document metadata and JSON-LD; `blog-renderer.js` remains a compatibility facade | Own D1 schema/query code |
| Translation workflow | `functions/_shared/translation.js` + `translation-*.js` | Queue/approval state versus provider payloads | Run during a release build |
| Schema models | `seo_schema.py` | Typed Product/Article/FAQ/Breadcrumb graph from renderer models | Parse or regex-rewrite generated HTML |
| Manual publishing | `functions/_shared/publish-queue.js` | Authenticated queue records and explicit actions | Run an automatic timer |
| Release | `scripts/build_release.py` | Clean output, metadata and packaging | Seed/bootstrap D1 |
| Verification | `scripts/test_*.py` | Contracts and regression checks | Silently rewrite production data |

Article source boundary:
`leya_renderer.py::effective_news_items()` is the single build projection for
published News and machine articles. `published_editorial_by_slug()` derives
article metadata from that projection, so strict D1 builds cannot classify a
new article, image, route or last-modified date from the stale checked-in
editorial fixture. The source-boundary regression is
`scripts/test_editorial_source_boundary.py`.

## Compatibility boundary

The following are legacy compatibility surfaces:

- `build.py` — old helper import surface for tests;
- `mould_build.py` — legacy import facade for the renderer;
- `site_renderer.py` — retained water-cup renderer dependencies, explicitly
  legacy-only;
- `seo_structured_components.py` — root shim only; the regex implementation is
  archived under `scripts/legacy/` and is never a LEYA production dependency;
- `functions/_shared/xuyi-routes.js` — re-export for historical consumers;
- `xuyi_*` D1 table names — database compatibility names, not permission to
  create new XUYI concepts;
- scripts under `scripts/` that are not part of the release workflow.

Do not add new imports to these surfaces. Migrate existing consumers to the
LEYA modules first, then remove the compatibility file in a separate change.
The machine-readable inventory and its contract are
`scripts/legacy_boundary_manifest.py` and the architecture contract test.

## Safe change recipe

1. Identify the field owner in `OWNERSHIP.md`.
2. Change D1/CMS, R2 metadata, a shared template, or the canonical renderer.
3. Run the focused contract test.
4. Fetch one D1 snapshot and run two clean builds.
5. Compare route, locale, schema and link checks.
6. Deploy only the tested artifact through the normal workflow.

## Known follow-up migrations

These are deliberately not hidden behind a compatibility alias:

1. migrate old test imports from `build` to `leya_build`;
2. migrate old `site_renderer` consumers to typed LEYA render helpers;
3. keep the generated Python and JavaScript route helpers in parity with one
   editable manifest;
4. keep `leya_renderer.py` as a narrow compatibility facade; new rendering
   code belongs in the four domain modules and their focused tests;
5. migrate remaining legacy HTML cleanup to typed source models; the primary
   page JSON-LD graph now comes from `seo_schema.py`.



