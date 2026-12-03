# Script ownership map

> 发布和维护规则以 `项目圣经/LEYA统一执行手册.md` 为唯一人工真源；本文件
> 只列出脚本分类与发布门禁所需的机器索引。

代码职责索引：渲染调用从 `leya_renderer.py` 进入，经显式
`RendererOperation` 表和 `leya_runtime_context.py` 的 `RenderContext` 到语义页面边界；发布
队列经 `functions/_shared/publish-queue-{repository,runner}.js` 与
`blog-publisher.js`，不得从脚本或定时器直接写入 D1。

The release path has only these canonical entry points:

- `preflight.py` — read-only repository and environment checks;
- `fetch_build_snapshot.py` — authenticated, read-only D1/CMS snapshot fetch;
- `build_release.py` — clean package build using `leya_build.py`;
- `verify_production_release.py` — post-build artifact and source checks;
- `test_canonical_runtime_boundaries.py` — prevents legacy adapters from being
  reintroduced as active production imports;
- `test_*.py` / `test_*.mjs` — regression gates only.

The release workflow includes `test_editorial_source_boundary.py`, which
ensures strict D1 article metadata is derived from the same published rows as
the News listing instead of the local editorial fixture.

Everything else is one of the following explicitly non-release classes:

1. `migrations/` and import helpers: manual, idempotent data work only;
2. `audits/` and `diagnostics/`: read-only investigation;
3. `legacy/` compatibility: historical water-cup/XUYI behavior, never a new
   production dependency;
4. content/editorial preparation: produces review material, never publishes
   by itself.

Historical compatibility files are listed in `legacy_boundary_manifest.py`.
The release workflow must not import them; the manifest and
`test_architecture_contract.py` keep their removal conditions visible without
pretending that a database rename or a historical test migration is complete.

The old SEO regex implementation is physically archived in
`scripts/legacy/seo_structured_components.py`; the former root module has been
removed. Historical imports use the explicit `legacy/` namespace only.

`scripts/release/script_inventory.py` is the machine-readable index for the
physical ownership folders. It classifies every Python/Node/PowerShell helper
as `release`, `tests`, `migrations`, `audits`, `content`, or `legacy`. New
root-level executable files are not allowed; files that do not fit a class
fail `scripts/tests/test_script_inventory.py` before release.

The active release/test surface is intentionally small and remains at the
paths referenced by `.github/workflows/publish-leyamould.yml`. Historical
regression experiments that are not in that workflow live physically under
`scripts/legacy/tests/`; they are not silently treated as production gates.
The same rule applies to retired helpers under `scripts/legacy/`.

Date-named or one-off scripts must not be added to the production workflow.
When a script becomes reusable, migrate its logic into a canonical module and
add a focused regression test before deleting or archiving the old helper.


