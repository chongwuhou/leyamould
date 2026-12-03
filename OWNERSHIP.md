# LEYA MOULD field and module ownership

Use this table before editing. If a field is not listed, stop and identify its
owner before changing it.

| Concern | Authoritative owner | Read path | Write path | Main verifier |
| --- | --- | --- | --- | --- |
| Brand/contact/settings | D1 site settings | `functions/_shared/site-settings.js` → snapshot | Admin settings API | `test_leya_state_contract.py` |
| Product-family content | D1 product content | `functions/api/build-snapshot.js` → `leya_renderer.py` | Product content admin API | `test_mould_product_d1_contract.py` |
| Product routes | `data/mould-route-manifest.json` | generated Python/Pages adapters; `route-manifest.js` is the canonical runtime projection | Code review / route migration | `test_architecture_contract.py` |
| Blog/news | D1 blog records | `blog-repository.js` for D1 reads; `leya_renderer.py::effective_news_items()` for the static projection; `blog-content.js` for article body/evidence, `blog-cards.js` for listing/order, `blog-page.js` for document metadata, and `blog-seo.js` for JSON-LD; `blog-renderer.js` is a narrow public facade | Blog admin API | `test_blog_card_contract.py`, `test_editorial_source_boundary.py` |
| Media | R2 object + D1 media metadata | media helpers and snapshot | Media admin API | `test_mould_media_publish_contract.py` |
| Languages | D1 language settings and locale rows | `site-settings.js`, snapshot | Language/translation admin APIs | `test_mould_translation_authority.py` |
| SEO fields | D1 page/product SEO | snapshot → renderer | Page/product SEO admin APIs | `test_mould_d1_completeness.py` |
| Shared layout | `templates/site/*.html` + renderer facade/domains | `leya_renderer.py` + `leya_renderer_*.py` | Source change + clean build | `test_shared_templates.py`, `test_renderer_module_boundaries.py` |
| JSON-LD | Renderer model | `seo_schema.py` → `leya_renderer.py` | Renderer only | product JSON-LD tests |
| Release artifact | `dist/` generated from snapshot | Pages deployment | `scripts/release/build_release.py` | release and production checks |

## Rules

- D1/CMS owner edits outrank historical constants and compatibility data.
- R2 URLs are references, not content records.
- A static HTML diff is evidence, not a source change.
- A compatibility module may forward or adapt; it may not become a new source
  of truth.
- Any new module must state its authority, read/write mode, renderer and test
  in its module header or adjacent documentation.




