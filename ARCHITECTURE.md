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
scripts/release/fetch_build_snapshot.py
        ▼
scripts/release/build_release.py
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
`leya_renderer.py` is the stable build entry and narrow facade. The
`RendererOperation` value type is canonical in `renderer_operations.py`; the
historical operation-name registry is isolated in
`renderer_domains/compat/operation_registry.py`, while the facade only composes
that registry and one data-only `RenderContext` from
`leya_runtime_context.py` per build. `leya_renderer_api.py` re-exports the operation type and retains only the
historical `RendererAPI` compatibility class. The context exposes immutable `content`,
`catalog`, `locale`, `brand`, `seo` and `chrome` groups from the reviewed
snapshot. Canonical domain binding is centralized in
`renderer_domains/context_binding.py::bind_domains`; domains no longer own the
binding loop. Semantic boundaries are state, locale, chrome, SEO, site pages, product
pages, News and generic pages; their canonical implementations live under
`renderer_domains/`. The `legacy/renderer_compat/` modules are import-only
historical shims and are not in the production renderer graph. The facade
never performs per-card namespace copying.

State assembly is canonical in `renderer_state_assembly.py`: it loads the
reviewed snapshot and returns the grouped renderer state used by the semantic
domains. Locale and common-copy normalization is pure and isolated in
`renderer_state_normalization.py`; assembly does not patch imported catalogues
in place. `leya_renderer_state.py` is now a thin, explicit compatibility export
for content tools and tests; it contains no state assembly or dynamic binding.
`renderer_bootstrap.py` composes one runtime context from that explicit state
surface and the canonical domain operations. The compatibility state export is lazy:
importing the formal renderer does not load the reviewed snapshot; the first explicit
composition call does. Do not add a second hand-maintained
state-name list to `leya_renderer.py`. The old `renderer_domains/site_chrome.py`,
`site_pages.py` and `news.py` paths are thin compatibility facades; their
historical implementations live under `renderer_domains/compat/` and are not
part of the production renderer graph. Page logic belongs in the split semantic
modules beside them.

Product-family page rendering is canonical in `renderer_domains/product_category.py`.
Its responsibilities are deliberately split: `product_category_data.py` owns
the reviewed family constants/media references, while
`product_category_content.py` owns D1 field normalization, FAQ extraction and
buyer-brief shaping. The root `mould_category_pages.py` module is a thin
compatibility facade retained only for content export tools.

## Responsibilities

| Layer | Canonical location | Responsibility | Must not do |
| --- | --- | --- | --- |
| Content input | D1 snapshot / R2 metadata | Published copy, SEO, locales, media references | Mutate D1 during a build |
| Route contract | `data/mould-route-manifest.json` → `route_manifest.py` / `functions/_shared/route-manifest.js` | One product/site/legacy route manifest; runtime adapter is compatibility-only | Define page copy |
| D1 table contract | `data/d1-table-manifest.json` → `d1_tables.py` / `functions/_shared/table-names.js` | One generated `TABLES` view of the physical compatibility table names; the historical `legacy/renderer_compat/d1_tables.py` alias is a compatibility alias | Embed `xuyi_*` identifiers in business code |
| Static renderer | `leya_renderer.py` facade + `leya_renderer_*.py` boundaries + `renderer_domains/` implementations | Build LEYA HTML, sitemap and locale manifest | Read deployed HTML |
| Shared structure | `templates/site/*.html` | Header, footer, shell, cards and form markup | Own business records |
| Runtime APIs | `functions/api/` and `functions/_shared/` | Admin, snapshot and request-time features | Become a second static renderer |
| Blog persistence | `functions/_shared/blog-repository.js` | D1 blog schema, queries and input normalization | Render HTML, cards or editorial evidence |
| Blog presentation | `functions/_shared/blog-content.js`, `blog-cards.js`, `blog-page.js` + `blog-seo.js` | Article body/evidence, listing cards/order, document metadata and JSON-LD; `blog-renderer.js` remains a compatibility facade | Own D1 schema/query code |
| Translation workflow | `functions/_shared/translation.js` + `translation-*.js` | Queue/approval state versus provider payloads | Run during a release build |
| Site settings | `functions/_shared/settings-repository.js`, `language-settings.js`, `contact-settings.js`, `translation-settings.js` + `settings-primitives.js` | D1 persistence and typed language/contact/translation configuration | Mix domain validation with SMTP or publishing |
| Inquiry delivery | `functions/_shared/form-schema.js`, `form-crypto.js`, `form-mailer.js` + `forms.js` facade | Form schema/readiness, encrypted SMTP settings, and transport | Own page rendering or silently accept unverified enquiries |
| Schema models | `seo_schema.py` | Typed Product/Article/FAQ/Breadcrumb graph from renderer models | Parse or regex-rewrite generated HTML |
| Manual publishing | `functions/_shared/publish-queue-schema.js`, `publish-queue-repository.js`, `publish-queue-runner.js`, `blog-publisher.js` via `publish-queue-runtime.js` | Authenticated queue records, quota checks and explicit actions | Run an automatic timer |
| Release | `scripts/release/build_release.py` → `renderer_domains/release_routes.py` + `release_helpers.py` + `release_manifest.py` | Clean output, route rendering, metadata and packaging | Seed/bootstrap D1 |
| Verification | `scripts/test_*.py` | Contracts and regression checks | Silently rewrite production data |

`renderer_domains/release_renderer.py` is a thin compatibility facade; route/page generation is canonical in `release_routes.py`, file/link helpers in `release_helpers.py`, and sitemap/manifest output in `release_manifest.py`.

Article source boundary:
`renderer_domains/news_listing.py::effective_news_items()` is the single
build projection for published News and machine articles. The compatibility
facade `renderer_domains/news.py` only re-exports the split domains:
`news_listing.py` owns cards/indexing, `article_page.py` owns article body and
schema, and `generic_page.py` owns generic pages. This keeps strict-D1
classification, images, routes and last-modified metadata on one projection.
The source-boundary regression is `scripts/tests/test_editorial_source_boundary.py`.

## Compatibility boundary

The following historical surfaces are archived outside the production path:

- `legacy/build.py`, `legacy/mould_build.py`, `legacy/site_renderer.py` and
  `legacy/seo_structured_components.py` — water-cup audit helpers only;
- `scripts/legacy/seo_structured_components.py` — old regex schema fixture;
- `xuyi_*` D1 table names — database compatibility names, not permission to
  create new XUYI concepts;
- scripts under `scripts/` that are not part of the release workflow.

Production code cannot import these surfaces. The machine-readable inventory
and its contract are
`scripts/legacy/legacy_boundary_manifest.py` and the architecture contract test.

## Safe change recipe

1. Identify the field owner in `OWNERSHIP.md`.
2. Change D1/CMS, R2 metadata, a shared template, or the canonical renderer.
3. Run the focused contract test.
4. Fetch one D1 snapshot and run two clean builds.
5. Compare route, locale, schema and link checks.
6. Deploy only the tested artifact through the normal workflow.

## Migration status

The historical imports are now explicitly namespaced under `legacy/`, old root
and JS entry points are absent, and the generated route adapters plus typed SEO
renderer are release-gated. The remaining archived helpers (including the
non-workflow historical tests under `scripts/legacy/tests/`) are read-only
fixtures and are not part of the LEYA build or Pages Functions runtime.

There are two JSON files with the historical word "manifest" in their names.
`data/mould-route-manifest.json` is the only LEYA public-route source and is
the one used by the release adapters. `legacy/xuyi-admin-route-manifest.json`
is consumed only by the archived XUYI admin-route sanitizer; it is not a LEYA
page or product route source and must not be edited for a mould-site route
change.

Every production architecture change is accepted only after the canonical
workflow rebuilds from the reviewed D1 snapshot and reports the resulting
revision in `build-meta.json`.


