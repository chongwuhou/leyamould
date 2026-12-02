# LEYA MOULD 统一执行手册（人工 + 任意 AI）

版本：2026-11-30（发布链定稿）
适用仓库：`chongwuhou/leyamould`
生产站点：`https://leyamould.com`
统一时区：Asia/Shanghai

本手册把水杯项目已经验证的工程原则转换为 LEYA MOULD 的执行规则。它只约束本仓库，水杯项目全程只读。前台视觉模板已经冻结；后续工作优先放在 D1/CMS、R2、共享渲染器、测试和发布链路，不通过生成后的 HTML 打补丁。

## 0. 新接手工程师先读什么

先读仓库根目录的 [`ARCHITECTURE.md`](../ARCHITECTURE.md) 和
[`OWNERSHIP.md`](../OWNERSHIP.md)。它们定义当前唯一生产构建入口、D1/R2
真源、模板/Functions/发布边界和字段负责人。`build.py`、`site_renderer.py`
以及 `functions/_shared/xuyi-routes.js` 仅是历史兼容层；新代码不得继续扩展
这些入口。若本手册与旧 XUYI/水杯脚本说明冲突，以本节和当前 release workflow
为准。

## 1. 四个真源

| 内容 | 唯一真源 | 验收方式 |
| --- | --- | --- |
| 品牌、导航、页面正文、产品/型号、Blog/News、视频、翻译、SEO、发布状态 | LEYA Cloudflare D1/CMS | 读取 snapshot、字段所有者和 publish revision |
| 图片、PDF 和媒体对象 | LEYA Cloudflare R2 | HEAD、MIME、大小、SHA、ALT 和引用关系 |
| 模板、Functions、构建器、测试和工作流 | 本 GitHub 仓库 | 两次干净构建、CI、源码审查 |
| 静态页面、sitemap、build-meta | 标准构建产物 | 线上 revision、路由、canonical/hreflang、媒体回读 |

`dist/`、线上 HTML、浏览器缓存、聊天记录和临时 JSON 只能用于诊断，不能作为发布源。数量、语种、排序和公开状态不能写死为历史数字。

News/Blog 的 Title、关键词、GEO 正文、真实图片、ALT、结构化数据和线上验收统一以《文章SEO-GEO-图片固定标准.md》为硬门禁；不得临时另定一套标准。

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
    -> scripts/fetch_build_snapshot.py（只读快照）
    -> scripts/build_release.py（唯一发布入口）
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
| 产品和站点路由 | `data/mould-route-manifest.json` | `route_manifest.py`、`functions/_shared/route-manifest.js` |
| Product/Article/FAQ/Breadcrumb JSON-LD | 渲染器结构化模型 | `seo_schema.py`、`blog-seo.js` |

### 模块职责

- Blog 持久化：`functions/_shared/blog-repository.js`；只负责 D1 查询、校验和归一化；
- Blog HTML 与证据：`functions/_shared/blog-renderer.js`；不负责 D1 schema；
- Blog Schema：`functions/_shared/blog-seo.js`；只接收已归一化文章；
- 翻译队列与审核：`functions/_shared/translation.js`；
- 翻译供应商 payload：`functions/_shared/translation-providers.js`；不写 D1、不参与发布构建；
- 后台领域模块：`admin/ADMIN_MODULES.md`；每个模块只调用对应 `/api/admin/*`；
- 脚本正式入口：`scripts/SCRIPT_MANIFEST.md`；一次性脚本不得进入发布链。

### 兼容边界

以下文件只为历史测试、旧数据或迁移消费者保留，新生产代码不得新增引用：

- `build.py`、`mould_build.py`、`site_renderer.py`；
- `seo_structured_components.py`；
- `functions/_shared/mould-routes.js`、`xuyi-routes.js`、`blog-cms.js`、`publish-scheduler.js`。

机器清单和门禁在 `scripts/legacy_boundary_manifest.py` 与
`scripts/test_architecture_contract.py`。在历史引用清零、D1 兼容迁移完成、
双周期生产回归通过之前，不得删除这些文件。

`xuyi_*` D1 表名是数据库兼容名称，不代表存在第二套 LEYA 业务真源。重命名
必须单独设计 D1 双读、回滚和线上验证，不能只改 JavaScript 字符串。

### 接手顺序

1. 先读本项目圣经，再读 `ARCHITECTURE.md`、`OWNERSHIP.md` 的契约索引；
2. 修改前先确定字段所有者，不改生成 HTML；
3. 运行架构、路由、多语、SEO、媒体和数据真源门禁；
4. 从同一审核快照执行两次干净构建；
5. 只有 CI、Pages revision、代表 URL 和媒体回读齐全，才可报告完成。

当前主要认知债务是 `leya_renderer.py`（约 2800 行）、
`mould_localization.py`（约 1460 行）和 `scripts/` 平铺历史脚本。后续拆分
必须保持当前入口兼容、逐模块迁移、每批双构建；禁止一次性删除或另造发布链。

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
