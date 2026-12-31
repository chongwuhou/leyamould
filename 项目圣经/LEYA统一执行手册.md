# LEYA MOULD 统一执行手册（人工 + 任意 AI）

版本：2026-12-08（发布链定稿）
适用仓库：`chongwuhou/leyamould`
生产站点：`https://leyamould.com`
统一时区：Asia/Shanghai

本手册把水杯项目已经验证的工程原则转换为 LEYA MOULD 的执行规则。它只约束本仓库，水杯项目全程只读。前台视觉模板已经冻结；后续工作优先放在 D1/CMS、R2、共享渲染器、测试和发布链路，不通过生成后的 HTML 打补丁。

## 0. 新接手工程师先读什么

先读仓库根目录的 [`ARCHITECTURE.md`](../ARCHITECTURE.md) 和
[`OWNERSHIP.md`](../OWNERSHIP.md)。它们定义当前唯一生产构建入口、D1/R2
真源、模板/Functions/发布边界和字段负责人。历史水杯辅助代码已归档到
`legacy/`，旧根目录与旧 JS 入口已清除；新代码不得继续扩展这些历史面。若本手册与旧 XUYI/水杯脚本说明冲突，以本节和当前 release workflow
为准。

## 1. 四个真源

| 内容 | 唯一真源 | 验收方式 |
| --- | --- | --- |
| 品牌、导航、页面正文、产品/型号、Blog/News、视频、翻译、SEO、发布状态 | LEYA Cloudflare D1/CMS | 读取 snapshot、字段所有者和 publish revision |
| 图片、PDF 和媒体对象 | LEYA Cloudflare R2 | HEAD、MIME、大小、SHA、ALT 和引用关系 |
| 模板、Functions、构建器、测试和工作流 | 本 GitHub 仓库 | 两次干净构建、CI、源码审查 |
| 静态页面、sitemap、build-meta | 标准构建产物 | 线上 revision、路由、canonical/hreflang、媒体回读 |

`dist/`、线上 HTML、浏览器缓存、聊天记录和临时 JSON 只能用于诊断，不能作为发布源。数量、语种、排序和公开状态不能写死为历史数字。

### 1.1 代码职责边界（接手时按此导航）

- `leya_renderer.py` 只保留稳定导入面和组合入口；历史 `RendererOperation` 名称表集中在 `renderer_domains/compat/operation_registry.py`，`leya_renderer_api.py` 仅作为历史导入兼容层。`leya_runtime_context.py`（语义名 `RenderContext`，兼容名 `RuntimeContext`）在一次构建中只绑定一次共享运行时，内容来源策略只从 `ContentSourcePolicy` 读取。绑定由 `leya_renderer.py` 组合根中的命名 `DomainBinding` 清单显式登记；`renderer_domains/context_binding.py` 只接受这些绑定值，不扫描模块命名空间，也不猜测运行时入口。
- 新页面逻辑按语义边界进入 `renderer_domains/` 的 canonical 模块：`navigation.py`、`chrome.py`、`media.py`、`seo.py`、`cta.py`、`home_page.py`、`product_category.py`、`about_page.py`、`capabilities_page.py`、`service_page.py`、`contact_page.py`、`faq_page.py`、`samples_page.py`、`video_page.py`、`news_listing.py`、`article_page.py` 和 `generic_page.py`。`leya_renderer.py` 只做显式入口映射；`leya_renderer_state.py` 只做兼容导出，真正的状态组装位于 `renderer_state_assembly.py`。`renderer_domains/site_chrome.py`、`site_pages.py` 和 `news.py` 只保留薄兼容 facade，历史实现隔离在 `renderer_domains/compat/`，不得作为生产业务实现。`legacy/renderer_compat/` 仅保留历史导入兼容，不进入生产渲染图。
- 发布域按职责读取：`renderer_domains/release_renderer.py` 负责页面生成，`release_helpers.py` 负责资源与构建辅助，`release_manifest.py` 负责 sitemap/manifest；`renderer_domains/release.py` 只做兼容转发。
- 站点设置按职责读取：`settings-repository.js` 负责 D1 持久化，`language-settings.js` 负责语种注册，`contact-settings.js` 负责联系人选择，`translation-settings.js` 负责翻译配置。`site-settings.js` 只是兼容 facade。
- 表单按职责读取：`form-schema.js` 负责表结构和 fail-closed readiness，`form-crypto.js` 负责 SMTP 密文与校验，`form-mailer.js` 负责 Cloudflare SMTP 传输；`forms.js` 只是兼容 facade。
- 兼容 facade 可以保留给现有 API/测试，但新生产代码不得把它当作业务实现文件；任何新导入必须指向语义模块。
- D1 物理表名只维护在 `data/d1-table-manifest.json`；修改表映射必须运行 `scripts/content/generate_table_adapters.py --write`，同时生成 Python/JS 适配器并通过表名一致性门禁，业务代码不得新增 `xuyi_*` 字符串。

News/Blog 的 Title、关键词、GEO 正文、真实图片、ALT、结构化数据和线上验收统一以本手册“附录 D：文章 SEO/GEO/图片固定标准”为硬门禁；不得临时另定一套标准。

## 2. 先判定任务边界

1. **只读审核**：读取仓库、D1/CMS、R2、构建或线上页面，不写任何外部状态。
2. **内容任务**：先建立审核草稿，再通过正式后台/API 条件写入 D1；图片先进入 R2，再把路径、ALT、语言和引用关系写入 D1。
3. **模板/代码任务**：修改共享模板、Functions、构建器或回归测试；禁止逐页编辑生成 HTML。
4. **发布任务**：仅在用户明确授权后触发 GitHub/Pages/Cloudflare 发布，完成 CI、build-meta、revision、路由和媒体回读。

任何不清楚的事实（钢材、穴数、机台接口、认证、MOQ、交期、客户、订单、人物或实拍关系）保持空白或标记“需确认”，不能用推测填充。

## 3. 标准写入顺序

1. 读取当前 D1/CMS 快照、启用且 `publishReady` 的语言、字段更新时间、发布状态和 revision。
2. 对本批内容做事实来源、重复主题、关键词蚕食、内链和语言完整性审计。
3. 生成待审核内容：产品族/型号、页面、News/Blog、YouTube 视频或评价分别使用各自模块字段。
4. 对每张图片或 PDF 记录来源、可见内容、授权边界、尺寸、MIME、压缩结果、SHA 和 ALT；R2 成功后再写 D1 引用。
5. 使用正式后台或已鉴权 HTTPS API 条件写入。相同内容重跑必须幂等；冲突返回 409 时停止，不覆盖人工修改。
6. 重新读取 D1/R2，核对写入数量、语言集合、引用对象和 publish revision。
7. 从最新 snapshot 做两次干净构建，运行语法、路由、模板、多语、SEO、媒体、数据真源和隔离测试。
8. CI/Pages 完成后回读 `build-meta.json`、`r2-usage-index.json`、代表列表/详情页、canonical、hreflang、OG、sitemap 和媒体 HTTP 状态。

没有 D1/R2、CI、revision 和线上 URL 的完整证据，只能报告“草稿/待构建/待验证”，不能报告“已发布”。

### 3.1 唯一生产发布链（后续严格执行）

LEYA MOULD 后续所有内容发布统一使用这一条链路，不能临时换成浏览器上传、直接改静态文件、一次性 seed/bootstrap 或另写一套发布脚本：

1. **读取现状**：读取最新 D1 snapshot、R2 引用、`language_config`、当前发布状态和 `publish_revision`；先确认 slug、路由和人工编辑没有冲突。
2. **准备批次**：按内容模块建立可审计 payload。News/Blog 文章必须分别维护英文和每个 `publishReady` 语言；每篇文章至少包含 7 个实质章节、10 项买家清单、4 个可回答 FAQ、3 个相关产品/型号链接、3 个相关已发布阅读、来源/披露和“最终以图纸、试模及项目确认记录为准”的边界说明。
3. **媒体先行**：图片或 PDF 先压缩、上传 LEYA R2，并用 HEAD 核对 HTTP、MIME、尺寸、大小和 SHA；R2 未确认成功，不写入 D1 引用。
4. **正式写入**：通过已鉴权的正式后台/API 条件写入 D1。重复相同内容必须幂等；发现人工修改或字段冲突立即停止，不覆盖、不重复 POST。一次性入口、临时授权、直接 SQL 和构建脚本写业务数据一律禁止。
5. **D1 回读**：确认文章/页面/翻译/SEO/路由数量、语言字段、媒体引用和 `publish_revision` 已更新；只有已发布记录才能进入构建快照。
6. **正常构建**：GitHub Actions 从最新只读 snapshot 构建，执行完整门禁，再做第二次干净构建；生产缺少翻译、结构化数据、路由、媒体或真实来源时必须失败，不能用英文或静态源文件回退掩盖缺口。
7. **部署与验收**：仅在 CI 全部通过后部署 Cloudflare Pages。逐语言核对列表和详情页的 slug 集合、顺序、标题/H1/Meta、canonical、hreflang、OG、Article/FAQPage/BreadcrumbList、封面 HTTP/MIME、来源模块和站内链接，并回读 `build-meta.json` 与 `r2-usage-index.json`。
8. **交付记录**：记录正式真源、来源、媒体 SHA、D1/R2 回读、两次构建、CI/Pages revision、代表 URL、异常和回滚点；缺任何一层证据只能报告“待验证”。

AI、脚本和自动化只能调用这条正式发布链，不能用浏览器操作代替 API，也不能把局部页面打开当作上线验收。

## 3.2 工程接手地图（唯一人工指南）

后续所有工程师、AI 和自动化只以本项目圣经为人工执行入口；不要再新增
单独的“指南”“接手手册”或重复流程文档。`ARCHITECTURE.md`、`OWNERSHIP.md`
和 `scripts/SCRIPT_MANIFEST.md` 只保留机器契约、字段索引和测试所需的短说明，
详细规则以本节及本手册其他章节为准。

### 生产链路

```text
LEYA D1/CMS + R2
    -> scripts/release/fetch_build_snapshot.py（只读快照）
    -> scripts/release/build_release.py（唯一发布入口）
    -> leya_build.py（唯一 LEYA 源码构建入口）
    -> leya_renderer.py
    -> templates/site + assets
    -> Pages Functions bundle
    -> Cloudflare Pages
```

生产构建必须设置 `LEYA_REQUIRE_D1_SNAPSHOT=1`。缺少 D1 业务字段时必须失败，
不得用仓库 JSON、旧 HTML 或默认英文悄悄补齐。发布链路中的第二次干净构建是
可复现性门禁，不是第二次部署，不得为了缩短日志而删除。

### 字段归属

| 内容 | 唯一真源 | 代码边界 |
| --- | --- | --- |
| 品牌、导航、页面、产品、Blog、翻译、SEO、发布状态 | LEYA D1/CMS 快照 | `leya_renderer.py` 与 Functions repository |
| 图片、PDF、ALT、引用关系 | LEYA R2 + D1 媒体记录 | 媒体模块、`r2_usage_index.py` |
| 布局、页眉、页脚、卡片和表单 | `templates/site/` 与共享渲染器 | 不由 D1 提供 HTML/CSS |
| 产品和站点路由 | `data/mould-route-manifest.json` | 只能编辑 JSON；用 `python scripts/release/generate_route_adapters.py` 生成 `route_manifest.py` 与 `functions/_shared/route-manifest.js`，发布门禁按同一生成器逐字校验 |
| Product/Article/FAQ/Breadcrumb JSON-LD | 渲染器结构化模型 | `seo_schema.py`、`blog-seo.js` |

### 模块职责

- Blog 持久化：`functions/_shared/blog-repository.js`；只负责 D1 查询、校验和归一化；
- 发布队列策略/表结构：`functions/_shared/publish-queue-schema.js`；持久化：`publish-queue-repository.js`；队列领取/配额：`publish-queue-runner.js`；Blog 发布校验：`blog-publisher.js`；`publish-queue-runtime.js`、`publish-queue.js` 与 `publish-queue-engine.js` 只做兼容导出，自动发布恒为关闭。
- Blog 内容职责分开：`functions/_shared/blog-content.js` 负责文章正文/证据/可编辑字段，`blog-cards.js` 负责列表卡片与 D1 顺序，`blog-page.js` 负责文档元数据，`blog-seo.js` 负责 JSON-LD；`blog-renderer.js` 只做窄公共导出，不负责 D1 schema；
- Blog Schema：`functions/_shared/blog-seo.js`；只接收已归一化文章；
- 翻译公共入口：`functions/_shared/translation.js`；基础工具与设置：`functions/_shared/translation-core.js`；队列编排：`functions/_shared/translation-jobs.js`；批准校验与条件写入：`functions/_shared/translation-approval.js`；D1 表结构和幂等建表：`functions/_shared/translation-schema.js`；供应商请求边界：`functions/_shared/translation-providers.js`；
- D1 表名：`data/d1-table-manifest.json` 是唯一编辑源，生成的 Python/JS 适配器只暴露语义 `TABLES`；生产业务代码不得暴露 `LEGACY_D1_TABLES`。历史别名仅保留在 `legacy/renderer_compat/d1_tables.py`，供归档迁移脚本读取；现有 `xuyi_*` 物理表名不改、不迁移数据。
- 翻译供应商 payload：`functions/_shared/translation-providers.js`；不写 D1、不参与发布构建；
- 后台领域模块：`admin/ADMIN_MODULES.md`；每个模块只调用对应 `/api/admin/*`；
- 脚本正式入口：`scripts/SCRIPT_MANIFEST.md`；一次性脚本不得进入发布链。

### 兼容边界

以下历史实现只在归档区保留，生产入口不得引用：

- `legacy/build.py`、`legacy/mould_build.py`、`legacy/site_renderer.py`；
- `legacy/seo_structured_components.py`、`scripts/legacy/seo_structured_components.py`；
- 已删除的旧根目录与旧 JS 入口由 `scripts/legacy/legacy_boundary_manifest.py` 负责编号和防回归。

机器清单和门禁在 `scripts/legacy/legacy_boundary_manifest.py`、
`scripts/tests/test_architecture_contract.py` 与
`scripts/tests/test_canonical_runtime_boundaries.py`。归档区不参与生产构建。

`xuyi_*` D1 表名是数据库兼容名称，不代表存在第二套 LEYA 业务真源。重命名
必须单独设计 D1 双读、回滚和线上验证，不能只改 JavaScript 字符串。

### 接手顺序

1. 先读本项目圣经，再读 `ARCHITECTURE.md`、`OWNERSHIP.md` 的契约索引；
2. 修改前先确定字段所有者，不改生成 HTML；
3. 运行架构、路由、多语、SEO、媒体和数据真源门禁；
4. 从同一审核快照执行两次干净构建；
5. 只有 CI、Pages revision、代表 URL 和媒体回读齐全，才可报告完成。

当前架构拆分按显式语义边界收敛：`leya_renderer.py` 是窄兼容外壳，稳定入口通过 `renderer_domains/compat/operation_facade.py` 调用，历史 `RendererOperation` 表由 `renderer_domains/compat/operation_registry.py` 持有，并在一次性 `RenderContext` 组合边界前完成适配；`leya_renderer_api.py` 仅保留历史导入兼容；翻译、Blog、表单、设置和发布队列均按职责拆分；路由适配器由
`data/mould-route-manifest.json` 生成；`scripts/` 由机器索引分类。历史
实现已移入 `legacy/` 归档区，旧 JS 入口已清除，不能被生产入口重新引入。
`scripts/tests/test_architecture_completion.py` 是这组边界的
单一收口门禁；任何新拆分都必须保持入口兼容并通过双构建，禁止另造发布链。
渲染器公开操作表使用已解析的 `RendererOperation` 可调用对象，不再在每次调用时做
字符串到模块函数的二次分发；兼容导入仍保留，但只能转发到当前语义域。
正式 `scripts/release/build_release.py` 默认要求已认证的 `_local_ops/build-snapshot.json`，
缺少快照会立即失败，不会把空内容站部署到 Pages。只有本地视觉检查可显式设置
`LEYA_ALLOW_LOCAL_FALLBACK=1`，该开关不得进入生产工作流。
部署后的 `scripts/release/verify_production_release.py` 还会将线上 `build-meta.json` 与本次
`dist/build-meta.json` 逐字段对账（包含动态内容计数、文件数、语言和发布版本）；
不匹配即失败，不接受“同一提交但空内容”的部署。


### 3.1.1 AI/API 无浏览器发布标准（长期固定）

以后无需再次询问发布方式，统一按水杯项目已经验证的 API 链执行：

1. **不打开浏览器**：AI/API 不操作后台网页、不要求用户点击 GitHub Actions 的 “Run workflow”、不索取登录密码或明文 Cloudflare token。
2. **固定写入脚本**：News/Blog 批次只调用仓库现有的 `scripts/content/publish_mould_api_batch.py`，顺序固定为 `/api/admin/blog-media-batch`（R2）→ `/api/admin/blog-batch`（D1）；请求必须带 `Authorization: Bearer <Actions Secret>` 和 `X-XUYI-PUBLISH-INTENT: explicit-owner-approval`。
3. **凭据边界**：`CLOUDFLARE_API_TOKEN` 只由受控 GitHub Actions Secret 注入运行环境，绝不复制到本地、聊天、仓库、D1 或日志；本地没有 token 时不得改用浏览器或向用户索取密码。
4. **构建触发**：R2/D1 返回成功并回读 `publish_revision` 后，由 reviewed-batch workflow 自动调用唯一的 `publish-leyamould.yml` 源构建；必须完成两次干净构建、全量门禁、Pages 部署和线上 `build-meta.json` 回读。
5. **连接器没有 dispatch 能力时**：可以使用一次性、可审计的 marker commit 触发现有 reviewed-batch workflow，但不得新增业务写入口、不得改成永久 push 自动发布。运行结束后必须恢复原 workflow、删除 marker，并确认没有残留的第二次批次运行。该 marker 只是传输触发方式，不能替代正式 API。
6. **完成口径**：只有 D1/R2 回读、CI/Pages 成功、`sourceRevision`、`publishRevision`、代表 URL、sitemap、canonical/hreflang 和媒体 HTTP/MIME 全部有证据，才报告“已发布”；否则只能报告“待验证”。

这条规则是 LEYA 的长期默认流程，后续内容发布直接执行，不再重复询问浏览器或手动触发方式。

### 3.1.2 日常批次故障复盘（2026-12-28）

本次三篇 B2B News 批次确认了日常发布的两个固定检查点，今后不得跳过：

- 连接器没有 workflow dispatch 时，按 3.1.1 使用一次性 marker；提交前先做 YAML 结构检查，并核对 job 日志。一次错误的字面换行导致首轮 workflow 在任务前失败；修正后不得把失败 run 当作 D1 失败。
- 新 News 的 posts[].post.category 与 posts[].post.editorial.category 必须都为精确值 news；缺一项会被 /api/admin/blog-batch 以 409 拒绝。D1 已写入后不得直接改库或用旧 payload 覆盖，先保留现状，修复渲染/门禁并走正式受控流程。
- 文章编辑字段需在发布前对照上一批成功 payload 的形状：editorial.intro/title/description 使用双语对象，matrix 使用本语结构，来源记录必须有独立的英西标题和边界。扁平编辑字段只允许由只读渲染投影兼容，不能静默回退英文。
- 每批必须完成：R2/D1 回读 → 两次干净构建 → Pages 版本回读 → 六页（英西逐页）正文、FAQ、内链、来源、图片、canonical/hreflang 实读。Pages 刚部署时 build-meta 可能短暂 404，按只读重试确认传播，不绕过门禁。
- 批次成功后立即恢复 reviewed workflow 为 workflow_dispatch，删除 marker，并确认仓库无 marker 残留；marker 不是长期自动发布开关。

### 3.1.3 日常唯一门禁（防止重复踩坑）

每天开始内容、媒体或模板工作前，先在项目根目录执行：

```powershell
python scripts/release/preflight.py
```

这不是另一套发布流程，而是唯一发布链的只读总门禁。它固定拦截已经反复出现的错误：生产工作流重新出现
`schedule` 或一次性发布入口、reviewed workflow 被改成 `push` 自动发布、缺少
`LEYA_REQUIRE_D1_SNAPSHOT=1` 或快照读取、旧 seed/bootstrap/scheduler 文件被重新引入、marker 残留、
生产本地回退开关、错误的 Pages/D1/R2 目标和失效的兼容边界。门禁通过后仍须按 3.1 的
D1/R2 回读、双次干净构建和线上逐语验收执行；它不能把草稿或 CI 绿灯冒充为已发布。

高频错误的固定处理顺序只有这一条：先核对当前 D1/R2 真源和人工修改，再媒体先行，随后走受控
CAS 写入、独立回读、双构建和线上复核；禁止直接改 `dist/`/HTML、用旧 payload 覆盖当前行、
增加逐文章字符串补丁或临时新建 workflow。若出现语义翻译、图片归因、路由或来源证据不足，
保留当前线上数据并报告阻塞，不降低门禁。现存经过审核的西语兼容映射只能作为待完成的历史过渡，
不得继续扩展；只有权威 D1 源已修正、revision 递进并完成线上复核后才可删除。

## 4. LEYA 内容模块门禁

### 型号参考库和产品族

- `leya_model_references` 是独立模块；HMould 或其他站点的条目只能作为“资料参考”，不能自动变成 LEYA 已交付 SKU、能力承诺或客户案例。
- 每条记录需要稳定 slug、产品族、英文标题/ALT、来源、说明、排序、审核状态和语言字段；公开记录必须有 LEYA R2 `/media/` 对象。
- 资料缺少钢材、穴数、尺寸、机台、认证或交付证据时，卡片只展示已核实信息并引导询盘。
- 删除已发布记录前先撤回并保留可回滚快照；新增记录不得因为旧页面数量门禁失败。

### News/Blog

- 一个页面只服务一个明确的采购问题或工程主题；正文、FAQ、CTA、产品内链和相关阅读必须有真实来源。
- 文章正文自然放入 2–5 个相关已发布产品/型号详情链接，结尾由人工挑选 2–3 篇直接相关的已发布文章；不使用导航、页脚或自动推荐冒充编辑内链。
- 标题、H1、Meta、OG、首段、章节、FAQ 和翻译都以 D1 最终字段为准。文章列表统一按 D1 `COALESCE(published_at, updated_at) DESC, slug ASC` 排序。
- 当前没有真实资料时保持草稿，不用通用图片、虚构客户、虚构认证或 AI 生成的“实拍”替代证据。

### YouTube 视频

- 后台只保存经确认的 YouTube URL、标题、多语标题/描述、发布时间、分类、缩略图和公开状态。
- 列表发布时间使用后台字段；URL 无效、视频下架或语言字段不完整时不发布，先停在草稿。
- 删除/编辑通过视频模块 API 完成，不能直接改生成页面；公开列表和详情页必须从同一 D1 snapshot 构建。

### 评价和案例

- 只发布有来源、授权和可核验身份/项目关系的评价或案例；未核实文本只能标记为示意，不能冒充客户原话。
- 不为填充版面生成星级、公司、国家、交付结果、订单或项目参数。图片不得冒充真实客户/工厂/型号证据。

## 5. 多语、SEO 与 GEO 审计

- 语种集合始终读取 D1 `language_config` 的 `enabled + publishReady`；当前公开语言以线上配置为准，不能在代码里写死语言数量。
- 每个公开语言都必须有独立 Title、H1、Meta、OG、正文、章节、FAQ、面包屑、按钮、ALT、canonical、hreflang 和结构化数据；缺翻译就停止该语言发布，不用英文冒充完成。
- 语言列表使用同一份 D1 已发布 slug 集合和排序；发现缺卡、重复卡、额外卡或跨语串文，停止发布并回写正式字段。
- GEO 内容先直接回答买家问题，再给参数、判断条件、适用边界、证据来源和询盘下一步；没有来源的数字、认证和交付承诺明确标为待确认。

## 6. 媒体标准

- 上传前实际查看最终图，确认主体、场景、清晰度、无水印/错位/白底误用，并记录来源和授权边界。
- 图片优先 WebP，按用途压缩；Blog 封面默认 1200×800、3:2、30–350KB，产品图按展示清晰度和 R2 体积共同审核。不得只改文件名或扩展名冒充压缩。
- 每个媒体对象保存 SHA、MIME、尺寸、大小、ALT、语言和引用记录。后台替换的图片优先于旧静态回退。
- R2/D1 响应不明确时先 HEAD/查询确认是否已写入，再决定是否重试；禁止盲目重复上传。

## 7. 构建、发布和回滚

- 代码改动：先本地测试，再提交主分支；构建器从干净目录读取 D1 snapshot，不能依赖旧 `dist`。
- 内容改动：先 D1/R2 回读，再双构建；不要通过提交信息、日期文件或一次性脚本隐式写业务数据。
- 发布后检查 source revision、publish revision、公开语言、代表页面、sitemap、canonical/hreflang、OG、R2 HTTP 200 和 MIME。
- 模板问题回滚 GitHub 提交；业务数据回滚 D1/R2 的已审核记录；两者不能互相替代。DNS、密钥和其他项目资源不在普通回滚内。
- 发布失败时保留已经确认写入的数据，只修模板/测试/构建；若线上异常，记录 HTTP、revision 和根因后从正式历史重建。

## 8. 完成记录

每次任务至少记录：变更类型、正式真源和字段、审核/来源、D1/R2 回读、测试、两次构建、CI/Pages revision、代表 URL、未完成项和回滚点。任何“看起来成功”的局部页面都不能替代全链路证据。

## 9. 永久禁止

- 修改水杯项目或连接其生产 D1/R2、域名、凭据和业务数据。
- 直接编辑 `dist/`、线上 HTML、Pages 成品或 R2 缓存来冒充修复。
- 编造产品规格、认证、客户、评价、图片事实或 SEO 证据。
- 使用费用、额度、试用赠金或条款不明确的外部 API；不得用 Google API 代替已有正式数据源。
- 在 D1/R2/CI/线上回读未完成前宣称“已上线”或“已收录”。


---

## 10. 已合并的项目规则附录

本节收口原先分散在 `项目圣经/` 下的规则文件。以后只维护本手册；附录内容与主章节冲突时，以主章节中更严格且更新的规则为准。


## 附录 A：系统架构与数据真源

## 技术层

- Cloudflare Pages：部署预渲染 HTML/CSS/JS/图标，不运行常驻应用服务器。
- Pages Functions：使用现有 `functions/` 提供询盘、D1 Blog、站点设置和 Admin API。
- D1：LEYA MOULD Blog、询盘、后台安全、网站联系人及语言设置、发布修订记录的生产数据真源。
- R2：现有真实产品、图库、集团已授权图片和 Blog 上传封面；静态图片走本域 `/media/`。
- 版本化 `templates/site/`：四个共享结构模板；导航链接仍由LEYA MOULD的业务数据生成。
- `scripts/release/build_release.py`：调用 `leya_build.py` 生成网页和允许公开的资源并组装到 `dist/`。
- `scripts/release/preflight.py` 与 `scripts/legacy/tests/test_release.py`：品牌/绑定/SEO/链接/文件数/模板一致性门禁。
- `.github/workflows/publish-leyamould.yml`：对标德玛隆的定时 D1 revision 检查和 CI 构建/部署控制器，依赖本仓库专用 GitHub Actions 凭据。

## 当前真实情况（不能把目标当完成状态）

当前已核实的 LEYA 基线：112 条 `leya_model_references` 记录为 `published`，112 个 `/media/product/` R2 WebP 对象已建立引用和 ALT，生产 `build-meta.json` 的内容源为 LEYA D1，公开语言由 D1 配置驱动。此基线不代表技术参数、PDF、案例和所有翻译已经完成。

| 内容 | 当前真源 | 后续方向 |
| --- | --- | --- |
| Blog 新文章/已导入文章 | LEYA D1/CMS，构建时读取同一份 snapshot | 当前没有可把历史水杯文章当作 LEYA 内容；默认静态生成，动态函数仅显式开启 |
| 联系人、语言设置、翻译队列 | LEYA D1 + 公共只读设置 API | 完成多语静态页面及 hreflang |
| 产品目录/商详 | D1/CMS；`data/products.json` 仅作兼容回退和测试输入 | 继续保持 D1 字段优先，不直接混用其他项目的型号机制 |
| HMould 型号参考库 | D1 `leya_model_references`；`data/mould-models.json` 为审计过的静态回退 | 先保存草稿，图片压缩并进入 LEYA R2、语种审核完成后才发布到构建快照 |
| 主页、Capabilities、Why Us | LEYA 源码 + JSON 结构内容 | 逐步支持后台受控内容编辑 |
| Header、Footer、Sidebar | `templates/site/` | 永远只修改模板，不改每个生成页面 |
| 图片 | LEYA R2 及当前随仓资产 | 核对全部素材归属与来源 |

## Blog 多语言列表顺序

- 英文 /blog/ 实时页由 functions/blog/[[path]].js 调用 listBlogPosts(db,'published')，当前统一 SQL 为 `ORDER BY COALESCE(published_at, updated_at) DESC, slug ASC`：先按实际发布日期倒序，历史缺失发布日期才回退更新时间；人工编辑不会改变文章在列表中的发布时间顺序。
- 非源语言的 `page:/blog/` 翻译记录保存各自的本地化卡片文案和 HTML，但语种集合必须从 D1 `language_config` 的 enabled/publishReady 记录读取；完整卡片顺序必须与同一次英文实时 D1 查询返回的全部 slug 顺序一致。
- 批量发布可先写入新文章和本地化卡片，但追加到列表末尾不是最终排序。写入后必须重新读取完整 D1 已发布列表，按返回结果重排所有当前配置语言的卡片块，只调整卡片位置，每张卡片内部 HTML 必须保持原样。
- 禁止按当天批次 hardcode slug 置顶，禁止直接改写静态 HTML 或 dist/。若卡片缺失、重复、额外或与 D1 集合不一致，必须停止发布；上线前后都要核对 D1 当前所有 publishReady 语种的完整 slug 顺序。

## 批量发布与调度边界

- 正式批量 Blog 入口只有 `/api/admin/blog-batch`。不保留日期接口、日期来源注册或历史 HTML 拼接逻辑。
- 新增、重跑、排序修复都先读 D1 当前记录和语言配置，再进行条件写入；同内容重跑幂等，人工修改冲突时停止并保留人工值。
- 定时队列不以固定语言数组判断完成；新增后台语种只要通过资源审核并置为 publishReady，就由同一套队列和构建流程纳入。

## 无回归保证

迁移基线生成时 136 个预渲染页面 SHA256 全部未变，产物与历史根目录 HTML 一致；上线后按照 D1/R2、SEO、FAQ、联系人和不同语言分层回归。

## 隔离要求

生产构建只允许 `leyamould`、`leyamould-d1`、`leyamould-r2`。
禁止把德玛隆 `CATALOG_DB`、`MEDIA_BUCKET`、`MODEL_PAGES_BUCKET`、品牌、产品数据、密钥引入LEYA MOULD。


## 新产品数据边界

LEYA MOULD 不迁移水杯项目的 D1/R2 业务数据。LEYA 已审核的型号参考记录和媒体必须写入本项目自己的正式真源；新的产品、图片、Blog、评价和询盘仍需先完成模具内容审核，再按模块写入 D1/R2。没有真实资料的字段保持草稿或待确认。

## 型号参考库边界

- `leya_model_references` 是独立的 D1/CMS 模块，不能把 HMould 型号直接当成 LEYA 已交付产品或技术承诺。
- 每条记录必须有稳定 `slug`、产品族、英文标题/ALT、来源页面、说明、图片路径、排序、审核状态和按语种保存的 `translations_json`。
- 草稿可以暂时引用仓库内的 `/assets/` 回退图；`published` 必须引用已存在的 LEYA R2 `/media/` 对象，并通过后台的 R2 HEAD 检查。
- `/api/build-snapshot` 只导出 `publication_status='published'` 的记录；静态构建在没有已发布快照时才回退 `data/mould-models.json`，不得以旧快照覆盖新 D1 数据。
- 参考型号的前台卡片只进入现有询盘路径，不显示未经核实的钢材、穴数、机台接口或交付承诺。新增语言只允许从 D1 `language_config` 的 enabled + publishReady 集合进入翻译校验。


## 附录 B：部署与回滚

更新时间：2026-11-08

## 标准构建

在仓库根目录执行：

```powershell
python scripts/release/preflight.py
python scripts/release/fetch_build_snapshot.py
python scripts/release/build_release.py
python scripts/legacy/tests/test_release.py
```

`build_release.py` 会重新生成干净 `dist/`。只发布 `dist/`，不发布仓库根目录，不手工改生成 HTML。

## 正式发布

- 后台修改业务数据后，确认 D1/CMS 写入成功并 bump publish revision。
- GitHub Actions 读取 D1/CMS 快照，完成双重构建、回归、Pages 部署和线上核验。
- 生产工作流设置 `LEYA_REQUIRE_D1_SNAPSHOT=1`；未取得经过鉴权的 LEYA D1 快照时直接失败，禁止用空快照或本地旧数据发布。
- 部署后必须由 `scripts/release/verify_production_release.py` 只读回读 `/build-meta.json` 与 `/r2-usage-index.json`；它会绕过缓存并允许短暂的自定义域名边缘传播，但最终必须确认源提交 SHA、publish revision、站点标识、noindex 和媒体引用索引全部一致。
- 生产结果以工作流成功、`build-meta.json`、D1 publish revision 和线上关键路由回读为准。
- 仅有本地构建成功，不等于线上发布成功；仅有 D1 写入成功，也不等于静态页面已经上线。
- 若线上校验在传播窗口内暂时返回 404/旧版本，工作流只允许等待并重试，不能放宽版本或索引一致性检查；重试耗尽必须失败并停止后续发布。

## API 与动态边界

Pages Functions 保留 Admin/API、询盘、媒体、发布状态和明确的动态回退能力。公开普通内容默认来自静态构建；不通过浏览器、临时 HTML 或构建后正则替换发布内容。

## 安全检查

- 未鉴权 Admin API 必须返回 401；敏感源码、快照、Functions、模板和凭据不得进入公开 `dist/`。
- Cloudflare Pages 只允许 LEYA 自己的 Pages、D1、R2 绑定；不使用无关项目资源。
- 旧源码 URL 如果仍返回 200，先判断是否为边缘缓存，再按精确 URL 清理；不要用全站清缓存掩盖来源问题。
- 索引、robots 和 sitemap 以 `deployment/site.config.json`、build-meta 和线上响应为准，不能凭历史说明开启或关闭。

## 回滚

优先回滚到已验证的上一版 Cloudflare Pages 部署；随后检查 D1 revision、R2 引用、Functions 和线上关键路由。代码回滚不等于 D1/R2 数据回滚，禁止用代码回滚覆盖业务数据。

## 维护入口

- 变更规则：`AGENTS.md`、`PROJECT_CHANGE_POLICY.md`
- 仓库整理：`docs/REPOSITORY_MAINTENANCE.md`
- 脚本规则：`scripts/README.md`
- 数据目录：`data/README.md`
- 当前架构：本手册“附录 A：系统架构与数据真源”


## 迁移、新仓库与换产品执行卡（2026-11-09）

### 迁移前

- 先判断是“同一站点换部署环境”还是“复用系统做新产品”；两者禁止混用数据。
- 冻结写入并记录 Git SHA、D1 publish revision、线上 build-meta、D1/R2 清单和回滚版本。
- 导出/备份只允许进入受控位置；检查导出文件不包含 ADMIN_TOKEN、Cloudflare Token、GitHub Token、邮箱密码或其他凭据。

### 新环境初始化顺序

1. GitHub：新仓库、默认分支、Actions 权限和 Secrets。
2. Cloudflare：Pages、D1、R2、Functions、Bindings、Variables。
3. 配置：域名、品牌、语言、联系人、导航、分类、字段、索引策略。
4. 数据：同站迁移 D1/R2；新产品使用全新 D1/R2，只导入确认过的数据。
5. 构建：预览环境两次干净构建和完整回归。
6. 域名：最后才切换 DNS/自定义域名。

### 禁止事项

- 不把旧 Cloudflare 账号 ID、Pages 项目名、D1/R2 名称、域名或 Secret 当作通用值。
- 不让新产品连接旧站 D1/R2，不把 LEYA 的 Blog、评价、图片或客户资料带入新产品。
- 不通过复制 dist/、线上 HTML、R2 缓存或浏览器页面迁移业务内容。
- 不在迁移过程中同时修改模板、数据结构、语言规则和品牌配置；需要拆成可回滚的小步骤。
- 未完成线上回读前，不删除旧仓库、旧 Pages、旧 D1/R2 或旧 DNS。

### 回滚顺序

1. 先恢复 DNS/域名到上一个已验证的 Pages。
2. 业务数据保持原 D1/R2 不变；不要用代码回滚覆盖 D1。
3. 检查 publish revision、静态 build-meta、Functions、关键页面和 Admin API 权限。
4. 记录失败阶段和差异，修复后重新从预览环境开始；不得在生产直接反复试错。

## D1 首次结构化迁移记录（2026-11-24）

- 通过一次性迁移完成结构化补缺；该迁移入口已删除，后续发布只读取已审核 D1 快照。
- 新增 17 条结构化页面正文；已有 24 篇新闻、13 个产品和共享 CTA 记录保留不变。
- 生产 `publishRevision` 已从 6 提升到 7；迁移工作流完成后立即删除一次性工作流文件。
- 后续更新必须按“D1 编辑 → 审核 → 快照 → 构建 → 发布 → 线上回读”执行。


## 附录 C：统一内容、翻译与媒体发布标准

这是 LEYA MOULD 的人工后台、AI 草稿、正式 API、GitHub Actions、CMS 和后续自动化共用标准。执行顺序以《LEYA统一执行手册》为准；本文件定义字段所有者、质量门禁和可回滚证据。

## 1. 真源和字段所有者

| 内容 | 唯一真源 | 禁止作为发布源 |
| --- | --- | --- |
| 品牌、导航、产品/型号、News/Blog、视频、评价、翻译、页面 SEO、发布状态 | LEYA Cloudflare D1/CMS | `dist/`、线上 HTML、聊天记录、临时 JSON |
| 图片、封面、PDF 和媒体对象 | LEYA R2；ALT/语言/引用关系在 D1 | 本地临时文件、手工替换 URL、未核验对象 |
| 模板、Functions、渲染器、测试和发布规则 | GitHub 源码 | 直接修改生成页面 |
| sitemap、静态路由和 build-meta | 标准构建产物 | 手工上传的旧 HTML |

产品数量、语言、分类、排序、字段和公开状态必须实时读取 D1/config，历史数量不构成上限或验收标准。

## 2. 人工、AI 与正式写入边界

- 人工通过正式后台编辑；AI/脚本只通过已鉴权的正式 HTTPS API 写入同一套 D1/CMS 字段和 R2 引用。
- AI 只能做草稿、翻译初稿、结构整理、查重和审计，不可猜测钢材、穴数、尺寸、认证、MOQ、交期、客户、评价或图片事实。
- 没有明确发布授权只能只读或保存草稿；不能用浏览器、构建后替换或静态回退绕过正式写入。
- 禁止脚本、插件、自动化或 AI 直接写 `dist/`、线上 HTML、Pages 成品或 R2 缓存来冒充发布。
- 所有写入必须幂等、条件化、保留人工值、可回滚。冲突返回 409 时停止，不覆盖后台编辑；超时先只读确认，不盲目重试。
- 任何费用、额度、试用赠金或条款不明确的 API 禁止调用；密钥不得进入仓库、D1、日志或聊天。

## 3. 通用发布顺序

1. 读取最新 D1 snapshot、字段所有者、语言配置、发布状态和 revision。
2. 核对来源、重复主题、关键词蚕食、内链关系和媒体授权；形成可审计待发布批次。
3. 逐语言准备 Title、H1、Meta、正文、FAQ、按钮、ALT、OG、canonical 和 hreflang；型号参考、产品族、News、视频和评价遵守各模块字段。
4. 先审核并压缩媒体，核对 R2 URL、MIME、大小、SHA；成功后才把对象和 ALT 写入 D1。
5. 通过后台/API 条件写入 D1，读取插入/更新数量、语言集合、对象关系和 publish revision。
6. 从最新 snapshot 做两次干净构建，运行语法、真源、路由、模板、多语、SEO、链接和媒体回归。
7. CI/Pages 成功后回读 build-meta、r2-usage-index、列表/详情页、sitemap 和代表媒体 URL。

## 4. 模具内容和产品 SEO

- `leya_model_references` 的记录必须有稳定 slug、产品族、英文标题/ALT、来源页面、说明、排序、审核状态、翻译字段和 R2 引用。
- HMould、cap-molds 或其他公开资料只能标为参考来源。没有 LEYA 自有证据时，不写成“已交付型号”“现有认证”或“本厂实拍”。
- 每个型号 × 公开语言独立维护 Title、H1、Meta、OG、正文和 ALT；真实容量、材质、颜色、尺寸、认证、MOQ 和交期没有来源就留空或引导询盘。
- 页面须自然说明服务范围、适用场景和已核实优势，不把定制方向写成现有 SKU 的认证或库存事实。

## 5. News/Blog、视频与评价

### News/Blog

- 每篇只服务一个明确的 B2B 工程或采购意图，具备来源、独立信息、相关产品内链和询盘 CTA。
- 正文自然放入 2–5 个真实相关详情链接，文末人工选择 2–3 篇直接相关的已发布文章；不计导航、页脚和自动推荐。
- 列表统一按 D1 `ORDER BY COALESCE(published_at, updated_at) DESC, slug ASC`；所有 `publishReady` 语言使用相同 slug 集合和顺序。

### YouTube 视频

- D1 保存 URL、标题、多语标题/描述、分类、发布时间、缩略图和公开状态；列表发布时间只读后台字段。
- URL、状态或语言缺失时保持草稿；编辑/删除走视频模块 API，不改生成页面。

### 评价/案例

- 只接受有来源、授权且能核验身份/项目关系的评价；示意文案必须明确标示，不能冒充客户原话。
- 禁止为了版面生成星级、公司、国家、订单、交付结果或型号参数；图片不得冒充真实客户/工厂证据。

## 6. 翻译审计门禁

- 语言集合从 D1 `language_config` 的 `enabled + publishReady` 读取，不能写死语言数量。
- 每个公开语言必须拥有独立且完整的页面文案、SEO、结构化数据、按钮、面包屑、ALT、canonical 和 hreflang。英文 fallback 只能是明确的草稿/未发布状态，不能伪装成完成。
- 列表卡片、分页、详情路由和 sitemap 必须覆盖同一组已发布 slug。发现缺失、重复、额外卡片、串语、英文锚文本或错语言内链时停止发布。
- 翻译只由 D1/CMS 最终字段驱动；后台再次编辑后，以后台值为准，旧回退 JSON 不得覆盖。

## 7. GEO 和证据

- 先直接回答买家问题，再给参数、判断条件、适用/不适用边界、证据来源和下一步询盘。
- 优先使用清单、比较表、决策树、FAQ 和可核验数据；外部资料、案例和第三方链接必须注明来源或示意性质。
- 不发布空泛批量生成内容，不把 AI 图片、客户、认证、订单或测试当作真实证据。

## 8. 媒体与发布失败处理

- 图片实际查看后再记录场景、来源、授权、尺寸、格式、压缩结果、SHA 和 ALT。Blog 封面默认 1200×800、3:2、30–350KB；其他产品图按清晰度和体积审核。
- R2 上传超时先 HEAD/SHA 查询；D1 写入超时先读取记录和账本；确认未写入才重试。
- D1/R2 已写入但构建失败：保留正式数据，只修共享模板、测试或构建输入；不得重复写同一批内容。
- 线上异常：记录 URL、HTTP、source/publish revision，从 GitHub 或 D1/R2 正式历史回滚并重新构建。缺少全链路证据只能标记“待验证”。

本标准与《LEYA统一执行手册》不依赖固定文章数、产品数或语言数；任何新增模块都必须先补字段所有者、幂等条件、回归测试和回滚方式。


## 附录 D：文章 SEO/GEO/图片固定标准

版本：2026-11-30  
适用范围：LEYA MOULD 的 News/Blog、产品族文章、型号参考页及其英文/西班牙语发布。  
生产站点：`https://leyamould.com`

本文件是文章发布前的固定执行标准。以后发布文章不得临时重新设计规则；除非用户明确批准并更新本文件，否则以下门禁保持不变。

## 1. 主题、关键词与事实边界

- 每篇文章只回答一个明确的买家采购问题或工程决策问题，先确定目标买家、使用场景和采购阶段。
- 每篇文章建立关键词表：1 个主关键词、2–4 个相关长尾词、对应产品族/型号和搜索意图。关键词必须与正文真实内容一致，不做关键词堆砌。
- 主关键词自然出现在 slug、Title、H1、Meta description、首段和至少一个相关小标题中；变体词分散在正文、FAQ、图片 ALT 和内部链接中。不得为了密度牺牲可读性。
- Title、H1、Meta、OG 和正文必须二次创新，不能复制源站、HMould、参考站或旧文章的标题、段落和描述；同站文章之间也不得互相蚕食同一主关键词。
- 文章只能使用已核验的产品、型号、工程流程、标准和外部资料。钢材、穴数、周期、机台、认证、MOQ、交期、客户、订单、人物和生产结果没有证据时写“需确认”，不作承诺。

## 2. SEO 固定字段

每个公开语言都必须在 D1/CMS 独立维护以下字段，禁止英文 fallback：

- `slug`：稳定、唯一、短、使用小写英文和连字符；不使用日期堆叠或旧别名作为主路由。
- `title` / `h1`：语义一致但避免重复模板；英文建议 45–65 个字符，西班牙语按自然表达控制长度，不截断核心词。
- `metaDescription`：英文/西班牙语分别撰写，建议 120–160 个字符；说明对象、应用/采购价值和下一步，不写空泛宣传。
- `ogTitle`、`ogDescription`、`ogImage`：逐语言维护；`ogImage` 必须是当前文章对应的 R2 图片，不能使用占位图。
- `canonical`、`hreflang`、面包屑和列表卡片：指向同一批已发布 slug，语言路径互相正确指向，不指向旧 `/blog/` 别名。
- 结构化数据必须与页面真实内容一致：`Article`/`BlogPosting`、`FAQPage`、`BreadcrumbList`；`image`、`inLanguage`、`mainEntityOfPage` 和 URL 必须对应当前文章和语言。
- 首段应在不依赖图片的情况下直接回答问题；页面可用性不能依赖浏览器脚本或静态回退。

## 3. GEO 固定正文结构

文章不是堆关键词，而是给买家可执行的判断依据。英文和西班牙语分别维护完整正文：

1. 首段给出直接结论、适用对象和决策边界；
2. 7 个有实质信息的章节，按“场景 → 参数 → 工程判断 → 试模/验收证据 → 下一步”展开；
3. 明确列出适用场景、买家需要确认的参数、LEYA 可核验的工程流程、报价前应提供的资料；
4. 10 项买家清单、4 个真实且可回答的 FAQ、3 个相关已发布产品/型号链接、3 个人工选择的相关阅读；
5. 引用标准或第一方/权威外部资料，说明资料适用范围，不把参考资料写成 LEYA 的认证或保证；
6. 文章末尾必须出现边界说明：**“最终以图纸、试模及项目确认记录为准。”** 其他语言使用对应自然译文；
7. CTA 只引导真实下一步（提交图纸、样品、树脂、机器参数、目标市场等），不虚构报价、交期或产能。

## 4. 图片、关键词与媒体真源

- 图片默认必须是真实、自然、与文章主题直接相关的实拍照片或已核验的第一方资料图。若负责人明确要求自行生成视觉素材，可以使用无文字、无水印、无图表的拟真摄影风格图片，但媒体清单必须标注 `photorealistic_generated`，并在文章中只作为主题插图，不能声称是 LEYA 工厂、客户现场或项目证据；概念插画、流程图、宣传图、空白占位图和带水印图仍然禁止。
- 同一批文章的封面必须一文一图、互不重复；历史文章也不得因为复制模板而重复使用同一封面。站点 Logo、社交图标和通用 UI 图标不计入文章封面重复规则。
- 图片文件名使用唯一的英文语义 slug，例如 `cap-mould-trial-acceptance-records-real.webp`；不得使用 `image1`、随机哈希或与正文无关的关键词。
- Blog 封面默认输出为 1200×800、3:2、WebP、30–350KB；必要时按主体焦点裁切或留安全区域，但**不得拉伸、变形、镜像或用 AI 补画**。源图比例特殊时记录裁切原因。
- 如果最终查看发现是流程图、工程插画、宣传图或未获负责人明确允许的拟真生成素材，媒体状态必须保持 `pending_natural_photo`；公开页面、列表卡片、OG 和 Article/BlogPosting 的 `image` 一律不输出该素材，直到负责人补充并审核真实照片，不能用占位图掩盖缺口。获明确允许的 `photorealistic_generated` 素材则必须保持来源披露和“非项目证据”边界。
- 上传前必须实际查看最终文件，并记录：来源 URL/授权边界、可见主体、场景契合理由、尺寸、MIME、压缩后大小和 SHA-256。图片来源不明时只能草稿。
- `alt` 是逐语言的自然描述：写清实际可见主体 + 工程/采购场景 + 产品族，不能堆关键词、不能写图片不存在的规格。英文和西班牙语 ALT 独立维护，禁止 fallback。
- R2 是媒体真源：先上传并 HEAD 验证 HTTP 200、`image/webp`、大小、尺寸和 SHA，再把路径、ALT、语言和引用关系写入 D1。旧文件替换必须显式覆盖；遇到 CDN 缓存风险使用新的唯一文件名并重新回读。
- 页面中的封面、OG、Article/BlogPosting `image`、列表卡片和西班牙语页面必须引用同一篇文章的对应 R2 图片，不能混用旧图或占位图。

## 5. 发布前固定门禁

发布前逐项记录通过/失败，不允许只看首页：

- [ ] 英文和西班牙语 Title、H1、Meta、OG、正文、FAQ、CTA、ALT、canonical、hreflang 均独立存在，无英文混入；
- [ ] 主关键词、长尾词、slug、产品族和搜索意图互相一致，无同站蚕食或源站复制；
- [ ] 7 章节、10 项清单、4 个 FAQ、3 个产品/型号链接、3 个相关阅读、来源和边界说明齐全；
- [ ] 每张图片已实际查看：真实照片或已明确批准的 `photorealistic_generated` 视觉素材，无示意图/水印/变形，批次内 SHA 不重复；生成素材已披露且不被当作项目证据；
- [ ] R2 HEAD、MIME、尺寸、大小、SHA 和 D1 引用关系一致；
- [ ] Article/FAQPage/BreadcrumbList 的 URL、语言、标题、图片和正文一致；
- [ ] 列表页、详情页、语言页、sitemap、canonical/hreflang、OG 均线上回读通过；
- [ ] 两次干净构建、CI、Pages revision、publish revision 和代表 URL 已记录。

任何一项失败，批次停在草稿或修复正式 D1/R2/CMS 字段；禁止直接改 `dist/`、线上 HTML 或用静态文件掩盖缺口。

## 6. 固定发布链

严格使用《LEYA统一执行手册》3.1：读取 D1/R2 → 准备双语 payload → R2 媒体先行 → 正式鉴权 API 条件写入 D1 → 回读 revision → 两次干净构建 → CI/Pages → 逐语言线上验收。没有完整证据只能报告“待验证”，不能报告“已发布”。


## 附录 E：文章与评价发布标准

> 本文件与《LEYA统一执行手册》中的“唯一生产发布链”共同构成 News/Blog 的强制标准。后续文章发布只按这两份文件执行。

版本：2026-11-30
适用项目：LEYA MOULD 模具站
生产站点：`https://leyamould.com`
统一时区：Asia/Shanghai

本手册把“日常发布”定义为可重复的内容批次，而不是固定每天生成几篇文章或几条评价。没有真实来源、审核授权和完整回读时，任务停在草稿，不以数量达标为目标。

文章的 SEO、GEO、关键词、真实图片、ALT、结构化数据和线上门禁统一执行本手册“附录 D：文章 SEO/GEO/图片固定标准”；本节与该标准冲突时，以较严格的一项为准。

## 1. 模块边界

- Blog/News、型号参考、产品资料、YouTube 视频、评价和案例分别走对应 D1/CMS 模块；不得用一个批次脚本互相冒充。
- 每批先读取 D1 当前已发布记录、`language_config`、字段更新时间、媒体引用和 publish revision；新增内容不受历史数量限制。
- 内容必须说明真实来源、目标买家、采购意图和待核实边界。AI 只能起草、翻译、整理和审计，不能编造事实。
- 评价和客户案例只在获得真实来源与授权后发布；没有证据时不发布“模拟评价”。

## 2. 文章内容门禁

- 一个页面只服务一个明确的采购问题，不用关键词堆砌制造多篇近似文章。
- 英文源稿以及当前 D1 `publishReady` 语言的完整译文；标题、H1、Meta、OG、首段和 FAQ 不得依赖英文回退。
- 正文包含 7 个有实质信息的章节、10 项买家清单、4 个可回答 FAQ、2–5 个真实相关的 LEYA 产品/型号详情链接，文末 2–3 篇人工选择的已发布相关阅读；不得以导航、页脚或自动推荐冒充编辑内链。
- 正文要覆盖买家决策、适用边界、核验方法和询盘下一步；凡没有来源的数字、认证、交期、MOQ、客户或订单事实必须明确标记待确认。
- 文章不能用通用话术、旧水杯内容、虚构客户、认证、订单、交期、MOQ 或工厂实拍填充。标题、H1、Meta 和正文由 D1/CMS 最终字段驱动；不直接编辑 `dist/` 或线上 HTML。

## 3. 多语与 SEO/GEO

- 语种集合读取 D1 `language_config` 的 `enabled + publishReady`，不在脚本里写死语言数量。
- 每个公开语言必须有独立标题、摘要、正文、章节、FAQ、CTA、ALT、canonical、hreflang、OG 和 Article/FAQPage/BreadcrumbList；缺字段时停止发布。
- GEO 结构要先直接回答采购问题，再给参数、判断条件、来源、适用边界和下一步询盘；不能把内部模板话术当作事实。

## 4. 媒体、视频、评价和案例

- 封面和正文图片先实际查看、确认来源/授权和可见内容，再压缩后上传 R2。Blog 封面默认 1200×800、3:2、30–350KB WebP。
- 先上传 R2 并 HEAD 验证，再写 D1 的 URL、ALT、语言和引用关系。后台主动换图始终优先。
- 后台记录 YouTube URL、视频标题/多语标题、描述、分类、发布时间、缩略图、来源和公开状态。
- 发布时间只取后台字段；下架、无效、重复或未完成翻译的视频先保持草稿。
- 增删改必须通过视频模块的正式管理入口；列表、详情和语言页从同一 D1 snapshot 生成。
- 评价/案例只发布可核验来源、授权和身份关系；没有来源时不发布模拟评价。

## 5. 发布前 dry-run

1. 获取最新 D1 snapshot 和 R2 使用索引。
2. 检查 slug、目标买家、关键词、来源和已发布文章，避免重复与关键词蚕食。
3. 检查每个 `publishReady` 语言是否有独立标题、正文、SEO、ALT、canonical、hreflang 和列表卡片。
4. 检查 R2 对象 HTTP/MIME/SHA，D1 写入是否为条件更新；冲突、超时或不明响应立即停止并只读核验。
5. 通过后台或正式 HTTPS API 写入 D1，读取写入数量和 publish revision；没有明确授权只能保存草稿。

### 5.1 文章批次的最低完整结构

- 英文和每个 `publishReady` 语言分别维护标题、摘要、正文、FAQ、CTA、ALT、SEO 和结构化数据；禁止用英文正文冒充译文。
- 每篇文章固定检查 7 个有实质信息的章节、10 项买家清单、4 个可回答 FAQ、3 个相关产品/型号链接、3 个相关阅读链接、来源/披露和最终确认边界。
- 内容必须围绕一个明确的采购问题，回答适用场景、需要确认的参数、LEYA 可核验的工程流程、报价前需要提供的资料和试模/验收边界。
- 封面图片先进入 R2 并完成压缩和 HEAD 校验，再写 D1；默认 Blog 封面为 1200×800、3:2、30–350KB WebP。
- 批次只能通过正式鉴权 API 写 D1；同内容重跑幂等，人工编辑冲突停止。不得直接写 `dist/`、生成 HTML、旧 `/blog/` 别名或临时种子表。

## 6. 构建和线上验收

- 从最新 snapshot 连续执行两次干净构建；运行模板、路由、链接、SEO、结构化数据、多语和媒体测试。
- 对每个发布语言核对详情页和列表卡片的 slug 集合、顺序、标题、图片和内链；不可用“首页能打开”代替内容验收。
- 没有 D1/R2、CI、revision 和 URL 证据只能写“待构建/待验证”。

## 7. 异常和回滚

- 不重复发布同一来源；后台删除不等于可以再次使用。
- 图片上传失败先确认 R2 是否已存在，再决定是否重试；D1 超时先读状态和 revision。
- 翻译或列表缺失时修复 D1/CMS 字段和共享渲染器，不直接改生成 HTML。
- 构建失败时保留已确认数据，只修模板、门禁或构建链后重跑。
- 每次批次记录：日期、内容 slug、语言、来源、媒体 SHA、D1/R2 回读、两次构建、CI/Pages revision、线上 URL、异常和回滚点。流程标准不随文章数、型号数或语言数改变。


## 附录 F：事故复盘与防复发规则

更新时间：2026-12-01

> **强制适用范围**：本文件不是过程记录，而是项目圣经的一部分。后续所有内容维护、翻译、媒体、SEO/GEO、构建、发布、回滚和线上验收任务都必须执行本文件；任何“页面能打开”“详情页 200”或“CI 通过”都不能替代集合门禁和自定义域名回读。

## 1. 复盘范围与证据

本次复盘覆盖 2026-11-30 至 2026-12-01 的 GitHub 发布提交、GitHub Actions 构建日志、D1 snapshot、Pages `build-meta.json`、News 汇总页、英文/西班牙语文章详情页和 sitemap。期间最明显的重复成本是：文章详情已上线但汇总页仍显示旧内容；随后连续增加多次 renderer 兼容补丁、临时触发提交和重复线上核验。

## 2. 事件不是孤立 Bug

- **汇总页与详情页不一致**：D1 已有 30 篇 published 文章，详情路由存在，但旧的 `xuyi_page_content` `/news/` 正文覆盖了构建器生成的卡片，因此公开 News 只显示旧的 12 张卡片。
- **发布批次需要临时改触发器**：文章 D1 写入、源构建和 Pages 发布没有一个可审计的单次发布命令，过程中出现临时允许 push 触发、恢复工作流、再制造无害提交触发构建的往返。
- **数据形状不稳定**：批次 payload 使用嵌套 `post`，D1 使用 `content_json`，snapshot 可能是扁平记录或旧的原始记录；渲染器此前只覆盖一种形状。
- **测试覆盖偏向详情页**：FAQ、Article、Breadcrumb、图片和翻译门禁都通过了，但没有把 D1 published slug 集合与每个语言的汇总卡片、详情文件、sitemap 做集合相等校验，所以“详情存在、列表缺卡”能够通过 CI。
- **部分测试依赖源码字符串**：一次兼容修复因改变局部变量写法触发了源码字符串断言，说明测试在验证实现文字，而不是验证行为。

## 3. 共同根因

1. **字段所有权没有落实到路由级别**：普通页面正文可以由 D1 覆盖，但 News/Machine 汇总页的卡片本质上是 D1 Blog 集合的派生视图；旧正文不应拥有卡片列表。两者没有在代码中明确区分。
2. **发布契约只验证单页面，不验证集合关系**：没有一条硬门禁要求 `D1 published → aggregate cards → detail files → sitemap` 在每个 publish-ready 语言中完全相等。
3. **输入 schema 只有“能解析”而没有统一 canonical model**：批次、D1、snapshot 三种结构各自存在，renderer 和测试分别做了局部兼容，导致每次遇到旧形状都靠补丁。
4. **操作链路缺少原子发布入口**：内容写入、revision、构建、部署和线上回读是多个手动动作，容易通过改 workflow 或新提交“推动”下一步，而不是由同一发布上下文关联。
5. **验收证据没有固定为矩阵**：之前容易把“详情页 200”误认为“文章已发布”，没有同时记录列表、详情、语言、sitemap、source revision 和 publish revision。

## 4. 永久规则

- `/news/`、`/news/Bottle-cap-molds.html` 和 Bottle Cap Machine 汇总页的卡片只由当前 D1 published Blog snapshot 生成；D1 `pageBodies` 可以维护标题、SEO 或说明，但不得覆盖派生卡片集合。
- 所有批次输入在进入渲染器前统一为 canonical Blog row；必须兼容并测试扁平 row、`post`、`content`、`content_json` 和一层 wrapper，但写回 D1 只允许正式批次 API 的 canonical payload。
- 每个 publish-ready 语言必须通过集合相等门禁：D1 published slug 集合 = 汇总卡片 slug 集合 = 详情文件集合 = sitemap 集合。缺卡、重复卡、额外卡或分类错位立即停止发布。
- 发布完成的最低证据固定为：D1 回读数量与 revision、两次干净构建、CI run、Pages source revision、线上 build-meta、每个语言的汇总卡片集合和代表详情页。只验证详情页不得宣称文章列表发布完成。
- 禁止为推动发布临时修改 workflow trigger、写无意义提交或重复写 D1。应使用同一 release context 的显式 dispatch/发布入口；失败时保留 D1 数据，只修源代码或重新构建。
- 行为门禁优先于源码字符串断言。源码检查只验证不可绕过的边界（例如不存在 seed 入口）；数据发布必须使用 fixture/snapshot 运行真实 renderer 并检查产物集合。
- 新增文章、语言、分类或产品不允许依赖历史固定数量；门禁读取当前 snapshot 集合。

## 5. 自动化落点

- `scripts/tests/test_news_aggregate_parity.py`：在 CI 中逐语言比较 D1 published Blog、News/Machine 汇总卡片、详情文件和 sitemap。
- `scripts/tests/test_news_production_parity.py`：部署后从自定义域名回读 `build-meta.json` 和各语言汇总卡片，验证线上实际集合与同一 D1 snapshot 完全一致。
- `leya_build.py`：汇总路由跳过旧的 D1 aggregate `mainHtml`，从当前 snapshot 重新生成卡片；普通页面仍遵循 D1 编辑优先。
- `.github/workflows/publish-leyamould.yml`：在详情 SEO 门禁后、部署前运行本地产物集合门禁；部署后再运行自定义域名集合门禁，任一失败都不得被视为发布完成。
- 每次事故或回滚都追加到本文件，而不是在 renderer 中增加一次性 slug 特判。

## 6. 回滚边界

代码问题回滚 Git commit；业务内容问题恢复 D1/R2 已审核记录；两者不得相互覆盖。回滚前冻结内容写入，记录 source revision、publish revision、线上 build-meta、D1 published slug 集合和 R2 引用索引。


## 附录 G：后台模块化与更新流程

## 目标

前台 `templates/site`、`assets/site.css`、`assets/site.js` 和 `leya_build.py` 的版式是冻结的视觉源。后台只负责审核后的业务数据，不直接改写前台 CSS，也不把后台 HTML 当成新的模板。

## 数据真源

- Cloudflare D1：品牌与联系方式、语言配置、导航、页面 SEO、页面正文、模具分类内容、型号参考库 `leya_model_references`、新闻/Blog、YouTube 视频、发布版本号。
- Cloudflare R2：经审核的图片、PDF、视频相关媒体和 ALT 文案。
- GitHub：模板、渲染器、Functions、管理端和测试；不存放生产数据库内容。
- `data/mould-catalog.json`：仅供本地非生产预览使用；生产构建不以它替代 D1。

## 发布链路

1. 管理后台写入 D1/R2，所有写入经过管理员认证、字段校验和发布版本号递增。
2. GitHub Actions 在构建前调用只读 `/api/build-snapshot`，将当前已发布内容保存为 `_local_ops/build-snapshot.json`。
3. `leya_build.py` 读取快照，覆盖品牌、导航标签、SEO、页面正文、分类内容、型号参考、Banner、新闻和 YouTube 视频；生产模式缺少已审核 D1 数据时直接失败，不回退到源模板。
4. 运行语法、隔离、路由、模板和双构建测试；通过后才部署 Pages。
5. 第二次重新读取快照并清洁构建，确认构建结果不依赖旧的 `dist` 或旧快照。

## 后台模块边界

品牌/联系方式、语言、导航、页面 SEO、页面正文、模具分类、型号参考库、Blog/News、YouTube 视频、Banner、媒体 ALT、询盘、评价和发布状态均为独立模块。模块之间通过 D1 的明确字段连接，不能借用水杯项目的商品、分类或业务数据。

### 型号参考库的编辑与发布

1. 后台「型号参考库」只保存 D1 草稿或正式记录；批量导入使用离线 `scripts/content/prepare_model_reference_import.py` 生成的审核 JSON，不在服务端调用第三方目录或翻译 API。
2. 每个正式记录必须绑定 `/media/` R2 图片；R2 对象存在、英文 ALT、来源和语种字段通过校验后才能从 draft 变为 published。
3. 发布会递增 publish revision；构建快照按产品族、排序、slug 确定顺序，静态生成后才进入分类页。删除只允许草稿，已发布记录先撤回并重新构建。
4. 参考卡片仅复用现有询盘入口；如果资料缺少穴数、钢材、机台或交付证据，页面不补写推断值。
### LEYA 系统层、页面正文和发布流程

- `functions/_shared/leya-system.js` 只维护 LEYA 自有的 schema checkpoint 和共享 `site_state` 表。内容编辑沿用水杯项目的轻量流程：管理员认证、字段校验、D1 保存、publish revision 递增和构建验收。
- 普通页面的英文正文由 `xuyi_page_content` 管理。首次迁移数据已完成；后续只允许通过对应后台模块编辑并审核。西班牙语必须有完整 D1 翻译覆盖，不再使用渲染器基线回退。
- 历史一次性内容种子接口、日期命名迁移接口及其授权代码已删除；生产发布链只读取 D1 快照。
- 管理后台的普通图片上传和 Blog 封面上传先在浏览器压缩为 WebP（最长边 2400px、质量约 0.88）再进入 R2；替换图片仍保留原文件备份和同路径回滚。

## 安全与回滚

- `functions/_shared/route-manifest.js` 是模具路由和分类的唯一生成白名单；不再接受水杯型号。
- 构建快照只输出模具路由、九个模具分类和公开内容，不输出询盘、密钥或其他私有表。
- 发布失败时不修改线上站点；修正数据后重新递增发布版本并重跑双构建。需要回滚模板时回滚 GitHub 提交，需要回滚业务内容时恢复 D1/R2 的已审核记录。


## 附录 H：复用边界和后续缺口

## 当前原则

1. 本仓库只复用水杯项目已经验证的模板、渲染器、Pages Functions、D1/CMS 后台和发布门禁。
2. 水杯项目仓库、Pages、D1、R2、域名、凭据和线上内容在本项目中全程只读；遇到不明规则，先查水杯项目的项目圣经。
3. LEYA MOULD 使用独立的 GitHub 仓库、Cloudflare Pages、D1、R2、KV、域名和 CI 凭据。
4. 水杯项目的产品、Blog、评价、询盘、图片和历史发布数据不迁移；LEYA 自己已经审核的业务数据只进入 LEYA D1/CMS 和 R2。
5. 当前 112 条型号参考记录已经进入 LEYA D1，112 个压缩后的产品媒体已进入 LEYA R2，并由 `build-meta.json` 与 `r2-usage-index.json` 验证；这不是水杯项目数据，也不代表所有产品事实都已补齐。

## 已纳入系统

- Cloudflare Pages 静态预渲染、Pages Functions、D1/CMS 内容真源与 R2 媒体管理。
- 共享页面模板、后台认证、询盘、产品/页面/SEO/翻译/Blog 管理和发布 revision。
- GitHub Actions 构建、文件数保护、链接/结构化数据/多语言/媒体引用回归检查。
- LEYA MOULD 独立部署配置和资源绑定；不复用水杯项目的运行时资源。

## 代码分层与接手规则（2026-12-02）

- `i18n/catalog.py` 是语言目录的唯一聚合入口；旧的 `mould_localization.py`、`mould_locale_catalog.py` 已彻底移除，不得重新引入。审核过的语言数据统一放在 `i18n/locale_catalog/`。`mould_static_catalog.py` 只保存样品、辅助设备和旧新闻卡片数据；`mould_ui_catalog.py` 只保存审核过的公共 UI 文案与共享 CTA 数据；新增文案先改对应目录，再补对应门禁。
- 任何模块只能有一个职责：数据目录不执行渲染，`leya_renderer.py` 只做兼容外观，具体语义边界归 state/locale/chrome/seo/site-pages/product-pages/news/generic-page 模块；渲染器不负责发布，发布脚本不写 D1/R2；公共导入名称可以保留兼容，但新代码不得把兼容外壳当业务入口。
- D1 的历史表名只在 `functions/_shared/table-names.js` 的 `TABLES`/`INDEXES` 中定义；Functions SQL 必须插值这些常量，不得在业务 API 中重复写存储标识符。
- `scripts/release/script_inventory.py` 是脚本分类的唯一机器索引；已确认的历史实现归档到 `scripts/legacy/`，其余维护/审计/测试脚本按机器索引归类，新增脚本必须归入 release/tests/migrations/audits/content/legacy 类别。
- 拆分模块时必须保持公开导入兼容，并逐行核对迁移前后的数据；至少执行编译、翻译权威、产品内容、双语完整性、发布、路由和仓库卫生门禁。
- 本地视觉构建使用 `leya_build.py` 时必须设置 `LEYA_OUTPUT_DIR` 或改用 `scripts/release/build_release.py`；正式产物只能来自隔离的 `dist/`，禁止把生成 HTML 写回源码根目录后提交。
- 结构重构不改变 D1/CMS 字段所有者、路由、模板视觉或生产发布边界；若测试失败来自既有水杯兼容脚本，应标记为非 LEYA 门禁，不得借机改动水杯项目。
- 运行时上下文必须通过 `RenderContext` 和直接只读 `RendererStateView` 以命名字段传入；`DomainBindings` 仅是历史类型别名。禁止 `bind_state(globals())`、`bind_context(globals(), ...)`、`namespace[...]` 或其他隐式模块注入。
- 页面域按单一路由职责维护：`renderer_domains/about_page.py`、`capabilities_page.py`、`service_page.py`、`contact_page.py`、`faq_page.py` 各自负责一个页面；`company_pages.py` 只做兼容转发，不再承载页面正文。
- 产品族页面按数据、内容规范化和 HTML 组合三层维护：`renderer_domains/product_category_data.py` 只保存审核过的产品族常量与媒体引用，`product_category_content.py` 只负责 D1 字段、FAQ 和采购简报的规范化，`product_category.py` 只负责页面组合；不得把新的产品事实直接塞回渲染函数。
- 状态域按数据来源维护：`renderer_state_snapshot_loader.py` 负责快照/媒体来源，`renderer_state_content_snapshot.py` 负责结构化正文，`renderer_state_catalog_state.py` 负责产品目录，`renderer_state_brand_state.py` 负责品牌与联系方式；`renderer_state_assembly.py` 是唯一状态总装配器，`leya_renderer_state.py` 只做显式兼容导出，不再绑定全局或动态注入。 状态域和页面域的规范化函数必须只接收命名参数并返回新值；页面域只接受组合根登记的 `bind(context)`，不得再通过 `configure()`、散落 `global` 或运行时重绑隐藏依赖。
- 脚本必须物理归档到 `scripts/release/`、`tests/`、`content/`、`audits/`、`migrations/` 或 `legacy/`；`scripts/` 根目录不得新增可执行脚本。路径变更必须同步 workflow、package scripts、门禁和维护文档。

## 当前缺口

- 前台视觉已经按目标站冻结；后续不得以后台数据任务名义改动共享 CSS、导航、页脚或侧栏布局。
- 以 cap-molds.com 为前端参考、以 hmould.com 为资料参考的边界已经写入型号参考库流程；引用资料不等于 LEYA 自有交付事实。
- 112 条型号参考记录、R2 对象、ALT 和线上静态回退已完成基础链路；产品事实、PDF、案例和多语言仍需逐项审核。
- DNS、GitHub Actions、Pages、D1/R2 独立凭据与生产回读已接通；每次内容发布仍须重新核对 source revision、publish revision 和 R2 索引。

## 下一阶段（只在后台数据准备完成后执行）

1. 完成 112 条参考记录的 LEYA 自有资料审核，并补齐真实参数、PDF、图片来源和英语/西班牙语字段；没有资料的字段保持待确认。
2. 在 LEYA D1/CMS 建立并审核 News/Blog、YouTube 视频、评价/案例和页面 SEO；不复制水杯固定批次或评价规则。
3. 通过后台保存后先做 D1/R2 回读，再按统一双构建、媒体引用、SEO、多语和线上路由门禁发布；前台模板与 CSS 继续冻结。
4. 新增模具类别先登记 `functions/_shared/route-manifest.js`、公开路由和详情模板，再从草稿转为发布状态。

## 禁止误操作

不得修改水杯项目，不得连接水杯项目 D1/R2，不得复制水杯项目业务数据或凭据，不得把参考资料写成 LEYA 事实，也不得在 D1/R2、CI、revision 和线上回读未完成前宣称内容已上线。




## 历史设计归因与可安全清理边界（2026-12-29）

本节根据 `main` 的完整历史和当前生产 `build-meta.json` 复核，目的是让接手者不再从旧提交重新猜测“为什么还留着”。历史迁移从最初的临时内容初始化（2026-10-08）经过 LEYA 独立 D1/R2、结构化内容和渲染拆分，当前生产源为 `0c8d618ff58318f3340c39cf6b16b4e5f90274c7`。下面只把仍有理由的兼容边界保留；已经证明没有理由的入口由机器门禁持续阻断。

| 设计/文件 | 历史原因 | 当前归类 | 处理规则 |
| --- | --- | --- | --- |
| D1/R2 快照 → 双次干净构建 → Pages | 解决发布时读取在线内容不一致、静态产物不可复现 | 有意设计 | 必须保留；生产缺少快照立即失败 |
| `xuyi_*` 物理表名、`TABLES` 适配器 | 数据库迁移后仍需读取既有物理表，直接改名会破坏现有数据 | 有意兼容 | 业务代码只用语义表名；未经独立迁移和线上回读不得删表/改名 |
| `RendererAPI`、operation registry、`renderer_domains/compat/`、`legacy/renderer_compat/` | 旧后台/导入工具仍有公开导入，主路径已不依赖 | 有意兼容 | 只允许薄转发或归档；新代码禁止引用；连续迁移周期后才可单独评估删除 |
| 一次性 seed/bootstrap、定时发布器、旧根渲染器 | 初期建站和试运行遗留，已被 D1/CMS 正式写入和快照链替代 | 已废弃 | 正式路径中保持删除；`preflight.py` 拦截重新引入 |
| `dist/`、生成 HTML、旧本地 JSON fallback | 曾用于快速视觉调试，不能证明生产真源 | 已废弃为来源 | 只能作为输出或显式本地视觉检查；不能提交、不能写回 D1、生产不能回退 |
| `.html` 旧 URL、兼容路由和双语别名 | 已被搜索引擎/外部链接使用，贸然删除会造成 404 或跳转链 | 有意兼容 | 保留单跳兼容；canonical、hreflang 和 sitemap 以公开最终 URL 为准 |
| 西语精确兼容映射 | 历史 D1 旧词表曾把已审核 `Use` 改成 `uso`，用于保护线上过渡 | 待清理的唯一残项 | 不得继续扩展；仅在权威 D1 CAS 修正、revision 递进、双构建和线上复核后删除 |
| 日期 marker、临时 workflow、重复发布脚本 | 连接器不能 dispatch 时的传输手段，曾导致重复摸索和失败运行 | 可安全移除 | 当前均不在正式路径；不得提交新版本，门禁会拒绝 marker、schedule 和 dated workflow |

因此当前不存在“为了看起来干净就可以直接删除”的生产兼容层。可安全移除的历史包袱已经从主线移除，并由
`scripts/legacy/legacy_boundary_manifest.py` 和每日 `scripts/release/preflight.py` 固定守门；剩余兼容项均有
明确的旧调用或数据风险。任何新的清理必须先形成迁移计划、只读引用清单、回退点和完整回归，不得在日常内容发布中顺手改名或搬文件。

## 附录 I：架构闭环状态与兼容边界（2026-12-04）

本节用于接手验收，避免把“生产链路已闭环”和“所有历史兼容代码都删除”混为一谈。验收以线上 `build-meta.json` 的 `sourceRevision`、GitHub `main` 和发布工作流结果为准；不要以旧审计文本或本地生成目录为准。

### 已完成并受生产门禁保护

- `scripts/release/build_release.py → leya_build.py → leya_renderer.py → renderer_domains/ → templates/site/ → Pages` 是唯一生产构建主链。
- canonical renderer 不再使用 `configure()`、`set_context()`、`bind_state(globals())`、`namespace[...]` 或扫描模块命名空间来注入依赖。
- 各页面域使用一次性、上下文隔离的绑定；`DomainBindings` 只是历史类型别名，不是第二套状态代理。
- D1 快照、双重干净构建、路由/多语言/SEO/媒体门禁和线上 source revision 对账已纳入发布验收。
- 脚本已按 release、tests、content、audits、migrations、legacy 物理归档；`scripts/` 根目录不得新增可执行脚本。
- 产品族数据、正文规范化、FAQ 和页面组合已有明确的三层职责；`mould_category_pages.py`、`company_pages.py` 等旧入口仅供兼容导入。

### 有意保留，不视为遗留 Bug

以下项目是为了兼容历史后台、迁移脚本和旧导入而保留，不进入生产业务主路径：

- `leya_renderer_api.py` 中的 `RendererAPI`；
- `RendererSnapshot.__getattr__` 的只读属性兼容；
- `renderer_domains/compat/`、`legacy/renderer_compat/` 下的薄 facade；
- `LEGACY_D1_TABLES` 兼容别名；
- 物理 D1 表名中的 `xuyi_*` 前缀。

`functions/_shared/table-names.js` 和根目录 `d1_tables.py` 是当前正式表名适配器；它们把语义字段映射到已经存在的物理表。仅有本地备份不能证明线上表已无引用，因此不得直接删表或擅自重命名。除非另立 D1 迁移任务并完成只读引用核对、备份、灰度构建和线上回读，否则保持现状最简单且最安全。

### 仍可优化，但不是生产阻塞项

- `_RENDERER_OPERATIONS` 仍承载稳定入口和历史别名；
- `renderer_state_assembly.py` 仍是导入阶段的集中装配器；
- 页面域仍通过上下文隔离的 `_domain_state()` 读取状态，尚未全部改成显式参数；
- 产品目录和 release 路由还可以继续按目录/页面组合拆分。

这些项目属于后续架构简化，不影响当前生产发布。没有新的迁移计划、完整回归门禁和线上回读时，不要为了“看起来更干净”删除兼容层。

### 下一位工程师的最小验收

1. 打开 `https://leyamould.com/build-meta.json`，确认 `sourceRevision` 等于待验收的 `main` 提交。
2. 检查生产 workflow 的双构建、部署后 source revision、路由、多语言、SEO 和媒体门禁均为成功。
3. 只读搜索 canonical 生产路径，确认没有重新引入 `configure()`、`set_context()`、`globals()` 或隐式 namespace 注入。
4. 看到上述兼容文件或 `xuyi_*` 表名时，按本节标记为“保留兼容”，不要重复开同一整改任务。


### 本轮低风险架构收口（2026-12-04）

- `RendererOperation` 的数据类型已移到根目录 `renderer_operations.py`；`leya_renderer.py` 只保留组合根和显式操作表，`leya_renderer_api.py` 仅转出类型并保留历史 `RendererAPI` 兼容类。
- `renderer_bootstrap.assemble_context(...)` 是生产运行时上下文的唯一明确组合入口；它接收状态模块、已解析操作和快照，返回不可变 `RenderContext`。
- 这一步不删除旧导入、不改旧 URL、不改 `xuyi_*` 物理表名，也不改变 D1/R2 数据；后续若要把状态模块的导入期装配完全改为惰性，必须另行执行快照 fixture、双构建和线上回读门禁。


## 附录 J：渲染器导入期惰性边界（2026-12-04）

本轮把正式入口的快照装配移到首次实际渲染：`leya_renderer.py` 导入时只注册
稳定操作和页面域，`_load_renderer_snapshot()` 仅由 `_ensure_runtime_context()` 调用。
`leya_renderer_state.py` 是历史兼容出口，采用惰性 `__getattr__`，导入本身不会读取
D1 快照、页面正文或型号目录；结构化页面操作也由
`renderer_domains/compat/operation_registry.py` 在调用时解析状态。

验收门禁必须在全新进程中执行 `import leya_renderer`，并确认
`leya_renderer_state._ASSEMBLY_MODULE is None`；随后再通过正式 D1 snapshot 运行双构建。
旧导入名、66 个公开操作、旧 URL、`xuyi_*` 物理表名和归档 facade 继续保留，不能通过
删除兼容面或跳过契约测试来“修复”。
## 2026-12-09：生产代码体检和防复发

- 项目圣经只有本文件一份。Git 文件路径校验必须读取 `git ls-files -z`，不能把 `git` 屏幕上带双引号和八进制的路径重新当成文件名。错误伪路径只有 PowerShell 找不到文件的报错，已从树里移除，原文没有被替换；旧树在 Windows clone 能下载但 checkout 失败。
- `release_routes` 只负责实际生成的路由与 lastmod。News 与机器聚合页分别取其当前已发布卡片日期及页面已知更新时间，不用其他分类的日期或重新构建时间来填充。
- 西语词汇应走可见文本处理，禁止全页替换词语，特别是 `specification` 出现在用户自己的外链、URL 或 JSON 时。后续要把仍分散的历史文章修词规则逐步迁到来源字段/模板，不能默认旧答复是 CMS 原文。新回归从真实生成入口验证人工链接、JSON 和可见文字。
- 公开视频 GET 只读，不初始化、迁移或覆盖后台审核内容。审核补全由后台写路径负责；已有审核西语可按原 seed 投影，不能使用英文冒充，也不能覆盖不同的人工英文标题。视频表未建立应显式返回未就绪，不把它伪装成正常列表。
- 验收时必须记录分支、正式双构建、最新 `build-meta`、两语 sitemap/视频与代表性文章。还需单独核实 D1 快照坏行是否静默丢失、发布版本是否并发安全；本批不宣称这两项已修，也不直接改生产 D1/R2。


### 2026-12-09：认证快照完整性与西语文章字段边界

- 构建快照中，缺失或非法 D1 版本、已发布文章 JSON 损坏或超出原边界、已纳管产品非对象会明确使快照失败，而不是把坏记录当空集合继续发布。合法空集合、版本 0 及已兼容的产品形状不变。跨表一致性和其他版本写入竞争仍需单独验证。
- 文章来源先分离出版物显示名和原 URL；西语补正只能对明确审核过的完整旧标签、完整标题生效。不同的人工标签和附注不覆盖，已复核的来源 href、属性及脚本保持原样。通用西语术语只处理可见文字，禁止再次在整页叠加宽匹配或二次套壳补丁。
- 新门禁用正式渲染入口复验公开来源、栏目日期、旧文章重复尾句与人工字段；本地历史资料未覆盖的生产记录仍须在真实 D1 双构建和线上低速抽查中验证。


### 2026-12-09：并发发布修订号

- 不允许先读 `publish_revision`、在 JS 里 +1 再普通覆盖；并发事务会拿到相同号，较迟提交的旧版本甚至能覆盖较新水位。共享入口在 D1 原子 UPSERT 中取号，通过 `RETURNING` 回报本次事务的号码和请求时间；品牌配置和两项状态同事务提交，错误要回滚。
- 只在确实没有该行时从 1 开始，合法 0 和安全整数范围受保护；已有坏值不重置成零。内存 SQLite 模拟八路并发、无效旧值、版本耗尽和品牌回滚。验收不造线上事故/不运行生产写入测试。
- 本批没有把所有业务写都与水位合到同一事务。剩余私有版本实现及依赖 CAS 的翻译审批、跨 R2 的媒体写必须分别验证事务边界；不能把共用助手通过当成全部并发正确。


### 2026-12-09：翻译批准的冲突回滚

- 翻译正文、文章索引、任务审批状态、发布版本和请求时间必须同一 D1 事务。SQLite 条件更新零行不是错误；不能等提交后才凭 `changes=0` 报冲突。批准时按实际审阅的任务版本和文章索引原值进行检查，条件不符让事务中止，不能部分上稿。
- 自动任务先领取当前准确版本；领取后只改自己持有的任务行。有他人更新的记录不打上自己的 error；保留并发冲突与真实翻译或数据库错误的不同处理。人工批准仍使用原有客户端可识别的错误语义。
- 本地真 SQL 回归覆盖手工、交互和队列入口，索引删除/改动、任务变化、失败与回滚。此批不含独立页面翻译批量接口或 Blog 批发发布；其 CAS 边界另查，不以离线竞态冒充线上事故。


### 2026-12-09：后台发布入口与精确回执

- 页面和产品 SEO、重定向、导航、后台路径的业务写入与发布计数、请求时间及适用的发布原因一起提交。只返回本次分配的版本；不在事务后重新 SELECT 另一个请求的版本。损坏的旧计数或事务失败必须回滚，不得把旧值重置成零来继续。
- 后台路径和密码各自只更新本动作的字段，双向并发不相互覆盖，坏 JSON 不隐式重置。改密码与保存同路径不产生发布，认证方式和对外字段边界不变。
- 已在离线真实 handler 验证四类保存、坏值、版本上界、后段回滚、权限和两个并发顺序；线上只回读可公开版本及页面，不以生产写入进行测试。其他批量接口继续按自己的写事务验证。


### 2026-12-09：模具批量文章的人工内容与正式路由

- 草稿晋升只允许现存草稿，不可借同一个标记覆盖不同的已发布人工正文。已发布内容继续由正式编辑入口显式修改；已发布完全相同的审核批次应幂等，不重复推进版本，也不覆盖已有人工 SEO。
- 批量本语稿按正式 English 文章类别投影到 News 或机器文章的已存在真实资源键，不再写一个已不用的旧 /blog 键却返回成功。批量模式先验证索引和条件，再让文章、语言、索引及版本在同一事务写完；错误或并发变化均不得残留半份更新。
- 离线真实 API 回归含草稿/正式正文、canonical 键、缺失/坏索引、并发变更与晚期回滚。生产只用正式发布和只读访问复查；不在生产发测试文章。

### 2026-12-09：公司经营统计的公开口径
- 在产品目录、公司介绍、联系和询盘页，英文及西文历史模板曾同时给出 40+/60+ 个服务国家和 2000+/500+ 套已交付模具。项目资料只重复了这些数字，未提供定义一致的原始台账、统计范围和截止日；不得择一当真，也不得自行估算。刊登此类数字前，负责人需要确认统计期间、去重及交付口径、证据出处，并同步所有语种和页面。
- 产品系列个数继续取本次发布登记的实际产品系列（非累计交付），公司联系信息和其他独立字段不随之改写。修订范围只限已识别的默认字段及静态旧卡片，不改写数据库。自定义标签、附有来源的结构化记录、人工说明和嵌入代码不得随默认文案批量替换。
- 复核覆盖英西 /products/、/about/、/contact/、/request-sample/，包括旧 D1 正文优先于模板时的显示；首页脚本不得把退休的国家数当作备用轮播标题。离线回归：`python -B scripts/tests/test_company_claims.py`。正式发布后的页面验证另行记录，不以离线构建代替。


### 历史 24 篇模具采购指南：受审发布与防返工（2026-12-09）
- 正式所有者是 D1 已发布文章的 editorial。仓库的 data/mould-news-editorial.json 只提供已知旧值及本地预览，不是线上正文；删掉模板尾句不等于文章已经独立。
- 审核批只含现有的 24 个 slug。仅替换 intro、sections、checklist、matrix、faqs、cta；以固定摘要追加经过审核的第一方来源、双语标签和适用边界，既有证据保留、按 URL 去重。不改图、SEO、日期栏位 published_at、slug、相关产品和其他人工字段。仅当本次有实质变化且原 lastReviewed 仍为已知 2026-11-24 才写实际审稿日 2026-12-09；人工另设时间照留，重跑不会延后日期。
- 候选源、核准摘要在 content_batches/reviewed-legacy24。准备人本地运行 node scripts/content/review_legacy24.mjs manifest，经同行审阅以后提交。CI 的 check 不生成审批。正式 main 的 Review historical LEYA editorial content 为手工任务，默认 plan 只读；遇冲突仅给 slug、六字段各自摘要和是否匹配历史/目标，不泄露正文。不要自动把线上当前值变成批准的旧基线。
- 经批准的 apply 必须填入上次 plan 的精确 SHA-256；通过既有已鉴权 blog-batch 入口做 24 行整批原子提交并同步发布水位，任何一行变化、缺失、未发布、旧摘要不符或数据库失败，整批不写；重跑相同数据不加版本。提交后对正式快照逐行回读，除该行数据库修改时间戳以外任何差异均失败。不创建公网写入口、不给普通构建加写、不碰 R2。需要回退时根据本地审前备份逐行反校当前仍为目标状态，不得全库覆盖。
- D1 成功不等于 Pages 上线；再运行标准源构建发布并验收 48 个双语页面。每语 7 独立小节、10 条清单、决策表、4 个问答、3+3 条产品/相关链接；每篇 canonical、可见 FAQ 与 FAQPage 一致，可见受审来源与 Article.citation 一致。ISO目录不等于认证，不捏造客户、性能阈值或工厂实测。仅实证通过项可关闭。

### 已审西语不可再翻译（2026-12-09）
旧混语编辑字段仍沿用兼容词表，但新稿是人工审定的本语原文。对已审记录，只在当前 slug 对应的 intro、section、checklist、matrix、FAQ、CTA 中精确匹配已批准文本时保留字面；不得拿仓库副本回填 D1。结构化选字段、最终正文与页面外壳三道处理均遵此规则。不同路由、陌生字符串、导航、产品和相关阅读不能借用此豁免。不要修改生产正文、删除全局词条、放宽逐字门禁去修展示问题。
验收必须拿 24×2 篇的最终 HTML 与正式稿逐项逐字比对所有段落、小标题、引言、清单、矩阵表头与单元格、问答、CTA，并核对 FAQPage 与同语原文；“项数相同”“可见内容与同样被改写的 schema 一致”均不能替代源文对照。保留 #128 的历史混语及人工 HTML 回归。发布后至少复测已知受影响的全部页面。

### 2026-12-09 新采购文章批次：首开、翻盖铰链和腔号

批次 `content_batches/2026-12-09-b2b-purchasing-articles/payload.json`，媒体溯源看同目录 media-review.json。分别验证防盗环在上盖和初次开启的表现、区分翻盖几何样与注塑铰链功能样、将散装盖腔号盲读回唯一模位；不代表认证、通用寿命或实际产线报告。英西须逐字段对照，不能只看段数。3 篇仅新增，禁止覆盖存量；本节记录源与流程，不替代正式 R2/D1、CI 和公开页面验收。


## 附录 K：通用文章发布最低标准与 LEYA 增强规则（2026-12-17）

本节把外部《ARTICLE_PUBLISHING_STANDARD.md》（版本 2026-12-17）正式纳入本项目唯一项目圣经。该标准是所有 Blog/News、采购指南、FAQ、案例、比较文和技术说明的最低发布门槛；本节叠加 LEYA 模具行业和 B 端采购场景的增强要求。以后发布文章先读本节，不另建第二套发布指南。

### 1. 文章必须先解决真实采购问题

每篇发布前先建立选题卡，至少写清：

- 用户实际问题、主搜索意图（信息/比较/商业调查/交易/导航）；
- 目标角色（采购、包装工程师、模具工程师、质量负责人、灌装厂或贸易商）、项目阶段和地区；
- 真实存在的主查询/长尾问句及 3–8 个相关查询；不得凭空编造关键词；
- 证据来源、独特信息增量、站内父主题/相邻文章/产品入口；
- 不写边界：没有资料就不写参数、价格、交期、寿命、认证、客户、案例或性能保证。

选题必须先查 D1 已发布文章、站点地图、产品族和已有内链。同一搜索意图只能有一个主文；仅替换“供应商/采购/批发/价格”等词、换同义词或复制相同结论不得作为新文章。

### 2. 内容最低质量

正文开头 60–100 字先回答问题，再给依据、条件和边界；不得从品牌口号或空泛定义开始。按主题组织正文，至少覆盖：

1. 直接结论；
2. 适用与不适用范围；
3. 买家要确认的参数、证据或差异；
4. 决策表、检查表、计算示例或决策树至少一种；
5. 可执行的 3–7 步流程；
6. 常见错误及纠正；
7. 何时暂停、升级或咨询；
8. 3–6 个真实 FAQ；
9. 相关产品、相邻文章和下一步行动。

每篇至少提供 3 项信息增量：可复用字段清单、有效比较表、计算/核对示例、脱敏第一方观察、失败边界、来源与结论对应说明、或直接相关的实拍/流程媒体。单纯“专业、质量好、交付快”不算信息增量。

LEYA 模具文章必须围绕真实 B 端采购决策写：模具族与应用场景、瓶口/封口接口、材料与机台、穴数/冷却/顶出、报价资料、试模样件、测量与验收记录、责任边界。不得把模具写成消费品，也不得把参考资料写成 LEYA 已交付事实。

### 3. 事实、来源和 GEO

来源优先级为监管/政府、标准组织、原厂/官方技术资料、LEYA 已核验第一方记录、行业协会或可信研究。关键数字、法规、性能和时效必须能回答来源、适用条件和时间范围；来源必须对应正文结论，不能在文末堆无关链接。

GEO 要求：

- 每个 H2 只解决一个子问题；
- 使用短段落、定义、表格、步骤和明确边界；
- 写全对象、规格、适用条件、时间、地区和责任方；
- 用“事实 + 条件 + 来源”替代形容词；
- 说明“这份资料不能推出什么”；
- 不编造作者、客户、认证、实验、评价、案例、产能、交期或工厂数据；
- 结论必须能被采购人员复核、引用和转交工程/质量团队。

每篇 LEYA 文章保留边界声明：英文为“Final acceptance is governed by the approved drawing, mould trial and project confirmation records.”；西班牙语为“La aceptación definitiva se rige por el plano aprobado, la prueba del molde y los registros de confirmación del proyecto.” 具体措辞可按语境自然调整，但不得删除边界含义。

### 4. SEO、内链和结构化数据

- 标题前置主问题/实体；英文和西班牙语独立写标题与摘要，摘要通常 120–155 字符，不能承诺正文没有提供的结果；
- 唯一 H1，H2/H3 连续；稳定、可读 slug 上线后不随意改；
- 每篇至少 3–5 条有语义的站内链接，覆盖产品/服务、父主题、相邻步骤和联系/下一步；目标必须同语、相关且 HTTP 200；
- self-canonical；多语言页面使用稳定独立 URL，canonical、hreflang、x-default（适用时）双向一致；
- Article/BlogPosting、FAQPage、BreadcrumbList 只在页面可见内容真实存在时使用；FAQPage 必须与可见 FAQ 完全一致；
- sitemap、robots、内链、结构化数据和页面实际 URL 必须同一套最终公开路由；不以富结果或排名作完成标准。

### 5. 图片和媒体

图片必须真实、自然、直接服务主题；不得用抽象宣传图、工程插画冒充实拍，不得把第三方图片写成 LEYA 工厂、客户现场或测试凭证。每张图记录来源/许可、原始 URL、处理尺寸和 SHA-256；文件名描述主题，压缩后清晰，HTTP 200，ALT/图注按语言独立撰写。不同文章默认使用不同主题主图；图片、标题、正文和结构化数据必须描述同一事实。

LEYA 默认使用审核过的第一方或明确许可媒体，压缩为 WebP 后再进 R2；没有合格图片时暂缓发布或使用明确的待核状态，不用占位宣传图充数。

### 6. 多语言

英文和西班牙语分别维护正文、标题、摘要、FAQ、ALT、图注、锚文本、来源标签和 CTA。禁止英文词组直接嵌入西语句子，禁止机器译文混语。没有高质量译文时宁可延迟或 noindex，不公开混合语言页面。语言、可见正文、canonical、hreflang 和 sitemap 必须一致。

### 7. LEYA 固定发布链与门禁

1. 先读本项目圣经、D1 文章/产品/路由和历史内容，完成选题卡、去重和来源审核；
2. 生成英文与西语完整 payload、图片审查记录、来源边界和内链清单；
3. 通过现有正式后台/API 写入 D1/R2；不得直接 SQL、直接改静态 HTML、浏览器上传、一次性 seed/bootstrap 或另写发布脚本；
4. GitHub Actions 读取已鉴权 D1 快照，执行标准构建、双重干净构建、SEO/多语/路由/媒体/结构化数据门禁后部署 Pages；
5. 逐页回读正式 URL、状态码、H1、摘要、正文结构、FAQ、内链、图片、canonical、hreflang、sitemap、build-meta 和 publish revision；
6. 只有“D1 写入成功 + 两次干净构建成功 + Pages 部署成功 + 线上逐页验收通过”才算发布完成。

批量发布必须低速、可审计、幂等；发现已有人工修改、字段冲突或旧路由差异时停止，不覆盖、不重复 POST。生产凭据只由受控 Actions Secret 注入，不能复制到本地、聊天、仓库或日志。AI/API 不操作浏览器，不要求用户点击 Run workflow，不索取登录密码或明文 token。

### 8. 评分和阻断

建议总分 100 分，90 分以下不发布。以下任一项直接阻断：

- 主题不符合 LEYA 实际业务；
- 主要内容是模板复制或同义词改写；
- 关键事实/数字/案例/认证无证据；
- 语言混合、占位符、错误 hreflang、重复 URL；
- 失效内链、损坏图片、错误 Schema；
- 文章、图片、标题、摘要和结构化数据互相矛盾；
- 高风险结论缺少合格依据；
- 通过批量低价值页面制造索引量。

### 9. 发布后维护

7 天检查 HTTP、抓取、图片、摘要和内链；30 天检查 Search Console 的查询意图匹配；60–90 天合并重复主题、补充真实问题、更新过期资料。法规、价格、规格、库存或服务范围变化时先更新事实，再更新摘要和结构化数据。正文更新默认不改 URL；确需改 URL 必须保留必要、可验证的重定向和线上回读。

**最终标准：只有在真实用户需要、正文确实解决、证据可核验、页面可抓取、多语言不混乱、图片与主题相符、上线后可维护七项同时成立时，文章才算完成。**

## 附录 L：2026-12-18 B2B 新文章发布复盘与防复发规则

本附录记录 2026-12-18 三篇 B2B 采购文章批次的真实故障和处理边界，作为以后发布同类文章的固定检查项。它不是临时脚本说明，也不允许通过降低门禁来规避问题。

### 1. 先分清“D1 已写入”与“Pages 已上线”

- 本批 3 篇文章及英西正文、FAQ、产品链接、相关阅读和 R2 图片先通过正式批量入口写入 D1/R2；这一步成功不代表页面已经可访问。
- 随后的标准源构建曾因 D1 中一个旧产品内链不属于当前产品公开路由而失败，线上仍保持旧版本。以后必须把“D1/R2 写入回执、源构建、第二次干净构建、Pages 部署、线上逐页回读”分别记录，不能用其中任何一步替代全部验收。
- 正式上线判断以 `build-meta.json` 的 `sourceRevision`、`publishRevision`、部署结果和目标 URL 的真实 HTTP 200 为准；不能以合并 PR、绿色内容写入工作流或本地静态文件宣布完成。

### 2. 已发布记录发生差异时，普通批量重跑必须停下

- `blog-batch` 对已发布文章采用字节级保护：完全相同的审核批次可幂等重跑；只要线上已有正文与审核 payload 不同，就返回冲突并保护负责人内容。
- 这类冲突不是“再 POST 一次”或改 `promoteDrafts` 就能解决的。不得用新的一次性写入口、直接 SQL、静态 HTML 覆盖或删除旧行来绕过。
- 正确顺序是：先读取冲突字段和差异来源；若是负责人确实要改正文，走正常 CMS 所有者编辑/发布；若只是旧路由别名，则优先在 canonical 路由层建立一个明确、可测试的兼容映射，不改写 D1 人工正文。

### 3. 产品内链必须与当前公开路由同一真源

- 本批暴露了一个具体错误：文章保留了 `/product/Flip-top-cap-mould`，当前正式产品路由是 `/product/Flip-top-caps-mould`。严格 D1 门禁正确地阻断了发布；这不是应被删除的门禁。
- 产品链接验收必须同时覆盖：D1 `products[].content.route`、路由清单、生成页面中的最终 `href`、英西本语路径以及目标 HTTP 200。不能只检查产品名称或链接字符串存在。
- 对已审 D1 正文中的历史链接，只允许在渲染输出和完整性门禁使用同一个显式 alias→canonical 映射；不得使用模糊词替换或全站字符串替换。映射必须有回归测试，并确保输出不再暴露死链。
- 新文章 payload 在进入正式批量入口前，应先对每个产品链接做 canonical route 校验；发现旧别名时在审核阶段修正，避免写入后才由构建发现。

### 4. 认证令牌按用途区分，不能混用

- `CLOUDFLARE_API_TOKEN` 是受控 Actions 中用于项目级构建快照/正式 reviewed batch 的令牌；批量写入口还必须携带项目规定的显式 owner intent。
- `ADMIN_TOKEN` 是 Pages 生产环境的后台管理员凭据；`LEYA_ADMIN_TOKEN` 只是 GitHub Secret 的约定名称，不能因为名称相似就认为它等于生产 Pages 的 `ADMIN_TOKEN`。
- 本批一次性修复工作流使用了不匹配的管理员令牌，API 返回 401。以后不得反复试 token、把 token 打到日志或把 Cloudflare 项目令牌当作后台密码。若后台编辑确有必要，应由负责人在生产环境确认正确的受控凭据，再走已有 CMS 写路径；无法确认时停在只读审计。
- 任何临时修复工作流若确需创建，必须先证明已有正式入口无法表达该动作，并在任务结束后删除；优先不创建一次性入口，避免把临时写能力留在仓库。

### 5. 公开 URL 与静态存储文件名要分别验收

- LEYA 的历史构建可能使用 `.html` 作为静态文件名，但最终公开链接、canonical、hreflang、News 卡片和 sitemap 可能使用无后缀 URL。两者不能混为一谈。
- 每批文章至少验证：列表实际 `href`、无后缀公开 URL 的 HTTP 200、必要的 `.html` 兼容入口、canonical/hreflang 是否指向同一最终公开地址；不要仅凭构建目录文件名判断线上路由。
- 部署前请求得到 404 不能直接证明最终生产路由错误；必须在 Pages 部署完成后重新回读，并记录最终 `Location`、状态码和 `build-meta`。

### 6. 本批固定验收清单

以后每批三篇（或任意批量）文章在关闭前必须逐语逐页记录：

1. 选题卡、真实查询意图、D1 查重结果和来源边界；
2. 英文/西班牙语标题、摘要、7 个独立小节、10 项清单、决策表、4 个 FAQ；
3. 3 个同语产品链接和 3 个同语相关阅读均为当前公开 200 路由；
4. 图片 R2 路径、WebP 尺寸、HTTP 200、ALT、来源记录和 SHA-256；
5. Article、FAQPage、BreadcrumbList 与可见正文一致；
6. D1/R2 写入回执、首次构建、第二次干净构建、Pages 部署和生产 `build-meta`；
7. 英西 6 个正式 URL、News 汇总页、canonical、hreflang、sitemap 和旧入口兼容回读。

本批最终以生产 `sourceRevision=9a2b4f7760180f4ccbc514d7ec2bad46cf4be775`、`publishRevision=66` 完成验收。以后遇到同类问题，先按本附录定位是“内容写入、路由门禁、认证边界还是部署回读”哪一层，不得把不同层的问题混成一次盲目重发。


### 7. 媒体归因、主题契合与日常复核硬门禁（2026-12-27）

- 文章封面在写入 R2 前必须实际查看最终文件，并记录原作品名、作者/创作者、原始来源页、准确许可标识、许可说明页（如有）、修改说明、尺寸、MIME、压缩后大小和 SHA-256。Public domain/CC0 也必须保留出处；不得把作者、作品名或 CC 标识翻译成不准确的名称。
- 英文和西班牙语正文都必须可见显示归因：原作品名、作者、许可、可点击的原始来源页和适用边界。仅在 D1 保存来源、仅显示“External image”或只给一个不带来源的许可短语，均不算通过。
- 封面主题必须与文章实际讨论的产品/采购问题相符。主题不符时保持草稿或使用已核验、合法、同路径受控替换；不得用酒瓶冠盖、通用宣传图、工程插画或不相干图片冒充个人护理、试模或客户证据。
- 复用 LEYA/业主自有站素材时，披露“业主自有参考插图”等真实边界；不能把站点栏目图片写成 LEYA 实拍、客户项目、测试结果或工厂证据。R2 替换、D1 image/cover、双语 ALT、来源字段和页面归因必须同批一致。
- 发布前逐语逐页检查可见归因、可点击来源、封面主题、R2 HEAD/MIME/大小/SHA、Article/OG 图片和列表卡是否指向同一对象。发现当前 D1 行已被负责人改动时，停止旧 payload 重写并按现有 CAS/owner-safe 入口处理；不要改生成 HTML、不要路径盲覆盖、不要临时开启自动发布触发器。
- 若连接器不能调用现有手动 workflow 且没有安全的受控写入口，只记录具体阻塞和待执行批次，不能把本地通过或 CI 通过当作已上线。


### 2026-12-29 已发布文章单字段 CAS 修订

- 已发布 D1 文章的单个已核验字段，不允许用普通新文章批次覆盖，也不允许用静态渲染补丁伪装源数据。使用 `reviewed-editorial-fields-v1`，只接受明确 slug、locale、field、index、expectedQuestion 和 replacementQuestion。
- 入口仍是 `/api/admin/blog-batch`，必须带 `x-xuyi-publish-intent: explicit-owner-approval`；服务端先读取当前 D1 文章、对应语种 override 和 publish_revision，逐项校验旧值，再用 `check()` + `finishReview()` + `readOverride()/writeOverride()` 在同一事务中更新。任何负责人改动、版本变化或 override 差异都返回冲突并保持不写。
- 先用 action=plan 取得当前行 SHA、override SHA、发布版本和 approvalDigest；apply 必须提交完全一致的 approval。成功只递增一次 publish_revision，其他正文、日期、slug、媒体和英语字段不得变化。
- 2026-12-29 的西语 FAQ 修订计划保存在 `content_batches/reviewed-editorial-20261229/cavity-label-faq.json`；正常流程是执行现有 `publish-reviewed-mould-blog.yml`，完成 D1 CAS 后再走两次干净构建和生产逐页复核。不得直接 SQL、改静态 HTML、添加逐文章渲染替换或创建自动触发器。
- 编辑修订工作流使用独立的 `reviewed_editorial_approval` 输入，不能复用媒体批准框；先留空执行 `action=plan`，再把计划返回的完整 `{approval, approvalDigest}` 原样传回一次 `action=apply`。Python 请求固定为 `request_json(path, token, payload)`，服务端对 approval 对象做排序键的规范化 SHA-256，避免 JSON 键序造成误拒；无真实 plan 回执和负责人批准不得 Apply。



### 附录 M：2026-12-30 B2B 采购文章批次

- 本批通过正式 reviewed batch 发布链写入 3 篇英文/西班牙语 News：`cap-mould-cooling-water-leak-test-rfq`、`bottle-cap-mould-shipping-checklist-before-dispatch`、`cap-mould-injection-machine-compatibility-rfq`。
- R2 封面为三张独立 1200×800 WebP，SHA-256 分别为 `a833d33093fa42fd4085b6fd885efc41338b1b9e940d96336a8b8a7da34970c7`、`65e95a88fc9278c2ad3c04c3c3ffb57344f8a6dcab7697a0dd03150bcec104e2`、`aae5f21b17b64048fb02ddf13b9c730a5bd7dd44dc278f25e1018d83a0f77a03`；来源、作者、许可、裁剪说明和适用边界随 D1 字段保存。
- D1 回执：3 posts、3 translations、3 routes，`publishRevision=75`。这条记录只作发布追踪；最终完成仍须以双次干净构建、Pages 部署和 6 个正式语言 URL 的逐页线上复核为准。


### 附录 N：2026-12-30 西语采购文章源修订

- 对 `cap-mould-cooling-water-leak-test-rfq`、`bottle-cap-mould-shipping-checklist-before-dispatch`、`cap-mould-injection-machine-compatibility-rfq` 的西语源字段执行了 reviewed-editorial-content-v1 精确 CAS：移除 21 处跨段机械重复尾句，并修正冷却、发运清单和机器兼容性中的四处语法/术语问题；英文、URL、日期、图片归因、FAQ 其余字段保持不变。
- 计划回执为 `publishRevision=75`，Apply 实际 `changed=3`、`publishRevision=76`；计划/审批摘要和三条 before/after 字段 SHA 保存在 Actions 回执，未写普通 CMS 整行、未改静态 HTML。
- 新文章门禁已加入通用重复尾句检测（仅新稿/草稿转发布，保留必要最终边界声明和旧已发布文章兼容），并验证西语字段与可见 HTML/FAQPage 同步。后续仍须以双次干净构建、Pages 部署和三篇英西六个正式 URL 的逐页线上复核为准。


- 2026-12-30 追加规则：`reviewed-editorial-content-v1` 的 `introEs` 修订必须同步 flat `post.introEs` 与 `post.editorial.intro.es`；若 override 已先写入新值，CAS 允许幂等读回但仍必须证明至少一个 D1 owner 字段持有旧值。这样不会让结构化渲染重新显示旧 lede。

- 2026-12-30 追加回执：机器兼容性稿的西语 `introEs` 已用同一 reviewed CAS 同步 `post.introEs` 与 `post.editorial.intro.es`，计划 revision 76，Apply `changed=1`、revision 77；override 原值 SHA 与 after SHA 相同，说明不再重复写已修正 HTML。后续验收必须同时检查结构化 D1 字段和最终可见 lede。


- 2026-12-30 追加回执：机器兼容性稿西语 CTA 通过 reviewed-editorial-content-v1 字段级 CAS 修正 `el envolvente`→`la envolvente`，仅同步 `post.cta.es`、`post.editorial.cta.es` 与相应 override；Plan revision 77（changed=0），Apply changed=1、revision 78。与此同时移除全局 `reduce→reducen` 西语替换并加入单复数正负回归，避免已审核西语再次被英文回退词表污染。最终仍以双次干净构建和线上六页逐语复核为准。


### 附录 O：2026-12-31 B2B 采购批次的元数据与内容独立性门禁

- 文章发布前，英文和西班牙语的 `description` 必须分别维护为完整、自然、约 120–160 字符的句子；禁止把英文描述放进西语 translation override，也禁止让 renderer 在 240 字符处截断单词。`post.editorial.description.en/es`、`post.description` 与西语 override 的 description 必须按字段职责一致，不能只检查 HTML 正文。
- 同一批文章的七个采购章节不得用相同尾句、同义词换字或重复模板凑长度。门禁必须逐篇、逐语拆句统计完全重复段落；仅保留真正必要的最终边界声明，并把每篇的参数、责任、试模或询价动作写在对应章节。
- 产品/采购意图必须和章节一致：替换镶件 RFQ 讨论已安装件身份、定位基准、磨损证据、互换性和交付，不得把报价比较稿的穴数/产能计算整段复制进去；供应商资格稿讨论同一 RFQ、工程证据、试模责任、所有权和下单门槛。
- 需要修订已发布元数据或结构化字段时，继续使用 `reviewed-editorial-content-v1` 的 Plan→完整 approval→Apply CAS。该入口支持 `descriptionEn`、`descriptionEs` 和 `translation.description` 字段，只更新相应 D1 owner 字段与语种 override；不得直接 SQL、改生成 HTML、添加逐文章前台字符串替换或覆盖其他人工字段。Apply 后必须读回事务后的独立 D1 行 SHA，再走双次干净构建和每语真实页面复核。
- 同一文章的正文修订在一个 `locale: es` reviewed item 中用 section patch 的 `locale: en/es` 明确标注：英文段落只更新 D1 英文 owner 字段，西语段落同时更新 D1 西语字段和西语 override；两语与元数据在同一 CAS 事务内读旧值、写新值，不能只改可见语言或只改 schema。
- 日常入口在 `scripts/tests/test_b2b_batch_quality.py`，由 `publish-reviewed-mould-blog.yml` 在 D1 写入前按 `BATCH_PATH` 执行；它检查中英/西描述长度与语言混合、七段最低实质长度、同篇同语重复句和 translation description 同步。旧已发布批次只记录兼容跳过，新批次不得以“CI 绿”替代实际正文、FAQ、内链、图片归因、canonical/hreflang 和线上回读。
