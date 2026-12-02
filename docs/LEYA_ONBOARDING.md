# LEYA MOULD onboarding map

This is the shortest safe path for a new maintainer. Read this file together
with `ARCHITECTURE.md`, `OWNERSHIP.md`, `AGENTS.md` and
`项目圣经/LEYA统一执行手册.md`.

## Production path

```text
LEYA D1/CMS + R2
    -> scripts/fetch_build_snapshot.py (read-only snapshot)
    -> scripts/build_release.py
    -> leya_build.py
    -> leya_renderer.py
    -> templates/site + assets
    -> Pages Functions bundle
    -> Cloudflare Pages
```

`scripts/build_release.py` is the only release entry point. `leya_build.py`
is the only named LEYA source-build entry point. A production build must set
`LEYA_REQUIRE_D1_SNAPSHOT=1`; missing business fields must fail the release,
not be filled from checked-in content.

The workflow performs two clean builds deliberately. The second build is a
reproducibility check required by the project Bible; it is not a second
deployment and must not be removed as an optimisation.

## Field ownership

| Field | Authority | Renderer boundary |
| --- | --- | --- |
| Brand, navigation, pages, products, Blog, translations, SEO, publish state | LEYA D1/CMS snapshot | `leya_renderer.py` and runtime repositories |
| Images and PDFs | LEYA R2 + D1 references | media helpers and `r2_usage_index.py` |
| Layout and shared chrome | `templates/site/` + renderer helpers | no D1-provided HTML/CSS |
| Routes | `data/mould-route-manifest.json` | `route_manifest.py` and `functions/_shared/route-manifest.js` |
| JSON-LD | source models | `seo_schema.py` and Blog SEO boundary |

## Compatibility boundary

The following files are retained only for historical tests or migration
consumers. New production code must not import them:

- `build.py`
- `mould_build.py`
- `site_renderer.py`
- `seo_structured_components.py`
- `functions/_shared/mould-routes.js`
- `functions/_shared/xuyi-routes.js`
- `functions/_shared/blog-cms.js`
- `functions/_shared/publish-scheduler.js`

Do not delete these files until the legacy-reference gate is clean and the
database compatibility contract has a reviewed migration plan.

## Domain modules

- Blog persistence: `functions/_shared/blog-repository.js`
- Blog HTML/evidence: `functions/_shared/blog-renderer.js`
- Blog structured data: `functions/_shared/blog-seo.js`
- Translation workflow: `functions/_shared/translation.js`
- Admin domain modules: `admin/ADMIN_MODULES.md`
- Release script classes: `scripts/SCRIPT_MANIFEST.md`

The `xuyi_*` D1 table names are compatibility names, not a second LEYA site.
Do not rename them in an application-only change; a rename requires a D1
migration, dual-read period, rollback plan and production verification.

## Safe change checklist

1. Identify the field owner before editing code.
2. Change the shared source, renderer or formal D1/CMS field, never generated
   HTML.
3. Run the architecture, canonical-boundary, route, multilingual, SEO and
   media gates.
4. Run two clean builds from the same reviewed snapshot.
5. Verify the deployed revision and representative routes before reporting
   completion.
