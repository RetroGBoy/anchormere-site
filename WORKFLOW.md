# Anchormere 站点 · 模块化增量工作制度

> 本文件是工作方式的**唯一制度说明**，与 `scripts/modules.json`（分区与依赖）、`scripts/module_state.json`（内容哈希基线）共同构成一套**与模型无关**的协作协议。
> 任何新会话、新模型、新机器接手本项目：**先读这三个文件，再动手**；不需要、也不应该依赖聊天记录里的历史结论。

---

## 1. 制度要解决的问题

旧模式是"全量重跑型"：每次改动都重写全部页面、重复读取同一批文件十余遍、全量扫描校验、整站重新部署。由此产生四类消耗：

| 消耗 | 旧模式 | 本制度 |
|---|---|---|
| 磁盘写入 | 生成器无条件写全部页面，内容没变也产生 mtime 漂移与 git diff | 字节相同即跳过写盘，不进提交、不触发部署、不污染 sitemap lastmod |
| 重复 IO | `verify_seo.py` 把同一批 HTML 反复 `open()` 十余次 | 页面一次性读入内存缓存，全站只读一遍 |
| 无效扫描 | 每次都扫全站，包括没需求、没问题的板块 | 只对脏模块及其依赖闭包读取 / 重建 / 校验 |
| 认知重建 | 换模型后要重新理解全站、重新全量审查 | 状态、分区、依赖、红线全在仓库里，`handoff` 一条命令即可交接 |

核心目标**始终不变**：引流、询盘、关键词覆盖、转化路径。本制度只改工作方式，不动业务内容与线上效果。

---

## 2. 分区：工作区域按板块隔离

`scripts/modules.json` 的 `modules` 数组自上而下匹配，**第一个命中的模块即该文件归属，一个文件只属于一个模块**。未归属文件会被 `audit` / `status` 报警，防止制度出现盲区。

| 模块 id | 板块 | 策略 | 大致文件数 | 生成器 |
|---|---|---|---|---|
| `governance` | 制度与驱动器 | governance | 5 | — |
| `data-org` | Organization 单一数据源 | manual | 1 | — |
| `data-longtail` | 长尾页数据源 | manual | 1 | — |
| `data-depth` | 品类专属深度内容（差异化 / E-E-A-T） | manual | 1 | — |
| `data-cases` | 公开案例数据源（含来源 URL） | manual | 1 | — |
| `data-briefings` | 简报数据源 | manual | 1 | — |
| `social-domains` | 品牌域名文字动态展示（无图标资源，默认零侵入） | auto | 3 | `inject_social_domains.py` |
| `data-news` | 新闻去重状态 | auto | 1 | — |
| `engine` | 生成器 / 校验器代码 | manual | 20+ | — |
| `briefings` | 采购情报简报 | auto | 10 | `build_briefings.py` |
| `news-digest` | 每日新闻摘要 | **scheduled** | 42 | `news_digest.py` |
| `news-index` | 新闻列表 / 归档 | auto | 2 | 随 digest 生成 |
| `cases-hub` | 公开案例枢纽页 | auto | 1 | `build_cases.py` |
| `editorial` | 编辑标准 / 内容核验页 | auto | 1 | `build_editorial.py` |
| `longtail` | 长尾关键词品类页 | auto | 36 | `longtail.py` |
| `framework` | 框架页 / 核心转化路径 | **manual** | 28 | 人工维护 |
| `assets` | 静态资源 | manual | 若干 | 人工维护 |
| `config` | sitemap / robots / llms.txt 等 | config | 8 | `build_sitemap.py` |
| `ci` | GitHub Actions | manual | 4 | 人工维护 |
| `docs` | 报告与说明 | manual | 若干 | 人工维护 |
| `archive` | 部署包归档 | **frozen** | 1 | 不读不算 |

策略语义：

- **auto** — 由生成器产出，依赖变更时允许自动重建。
- **manual** — 人工维护页，自动流程**只读不写**，仅做校验。对应"没有问题的不做变动"。
- **scheduled** — 只由每日定时 CI 处理；增量流程默认**连扫描都跳过**。对应"没有需求的不用重新扫描"。
- **frozen** — 归档大文件，默认连哈希都不计算（省约 3 MB 无谓 IO），仅 `--include-frozen` 时纳入。
- **config / governance** — 前者由专用生成器重建，后者只触发状态重算、不触发页面重建。

---

## 3. 三条硬机制

### 3.1 无变更不落盘（物理保证）

所有生成器写 HTML 统一经 `scripts/io_util.py::write_final()`：先调用 `html_finalize.normalize()` 归一化为**线上最终态**，再走 `write_if_changed()`，内容字节相同就直接返回、不写文件。非 HTML 产物（sitemap.xml、JSON 状态）用 `write_if_changed()`。

这里顺带根治了一个历史架构缺陷：以前生成器输出的是"中间态"（含 `.html` 内链、中文块缺 `lang`、Article 内联实体），必须靠后续 `site_normalize.py` 改回，因此**单独重跑一次生成器会先写 38 个文件、再被改回**，产生双重写盘与 mtime 漂移。现在归一化前置到写盘之前，生成器单独重跑即 **零写盘、零 diff**；`site_normalize.py` 保留为兜底检查（`--check` 应为 0 个）。

`scripts/html_finalize.py` 是纯函数模块，生成器与兜底扫描共用同一套规则，避免两处口径漂移。这样"没有问题的不做变动"不再靠自觉，而是脚本层强制，同时避免 mtime 漂移导致 `sitemap.xml` 的 `lastmod` 被误刷新成当天。

### 3.2 依赖闭包决定影响范围

注册表里每个模块声明 `invalidates`（本模块变更会波及哪些下游）。`workarea.py plan` 沿这些边做闭包扩散，只把闭包内的模块纳入重建与校验。

典型闭包：

```
data-longtail  →  longtail  →  config(sitemap)
data-cases     →  cases-hub + longtail → config(sitemap)
data-depth     →  editorial + longtail  → config(sitemap)
data-briefings →  briefings →  config(sitemap)
data-news      →  news-digest → news-index → config
engine         →  longtail + briefings + news-* + config   （并提示 framework 人工复核）
data-org       →  全部生成页 + config                      （并提示 framework 人工复核）
assets / config 变更 → 强制跑一次全站全局不变量
```

改一个关键词种子，只会重建长尾页集合和 sitemap；**新闻、简报、框架页一律不动**。

### 3.3 生成器范围闸门

`workarea.py apply` 通过环境变量 `WORKAREA_FILES` 下发本次允许处理的文件名。生成器在循环开头调用 `io_util.selected()`，范围外的文件**连读取都不发生**。单独手动运行脚本时环境变量为空，行为退化为全量，保持兼容。

---

## 4. 校验分层

| 层级 | 内容 | 何时跑 |
|---|---|---|
| **local（逐页）** | hreflang、中文版本声明、canonical、JSON-LD、Organization 一致性、E-E-A-T、`wordCount`、clean URL、`lang`、Article `@id` | 仅对脏模块闭包内的页面 |
| **global（全站不变量）** | 孤儿页、sitemap lastmod、robots AI 爬虫、IndexNow、GSC/Bing 验证、实体类型覆盖、SEO URL 绝对形式 clean URL（无 .html）、meta description 有效性（60–170 字符、无 RSS 噪声词）、站内锚点 0 死锚 | 每次校验跑一次（基于单次读取缓存，开销极小） |
| **full（全量复审）** | 上述全部，对全部页面 | 仅 `verify --all`、显式复审需求、或 `engine`/`data-org` 等强变更触发 |

`verify_seo.py` 退出码：`1 = FAIL 阻断推送`，`2 = WARN 提示`，`0 = PASS`。24 项 PASS 基线保持不变。

---

## 5. 红线：核心目标不变

`scripts/modules.json` 的 `protected` 列表包含 `contact.html`、`index.html`、`assets/consent.js`、`assets/consent.css`、`assets/lang.js`、`_headers`、`robots.txt`。自动重建与批量脚本**禁止写入**这些文件；`apply` 会在每次构建后比对快照，若生成器误写则立即还原并中止。

红线业务含义：引流、询盘、关键词覆盖、转化路径、GA4 / Consent Mode v2、CTA 跟踪不得因"顺带优化"被改动。需要改时必须显式声明目标文件与理由。

**结构化数据红线**：全站禁止声明 `@type: Product` / `Offer`，也禁止 `offers` / `aggregateRating` 字段。本站是 B2B 询价制、无固定价格与评价体系，Google 产品摘要会强制要求 `Product` 补齐 `offers` / `review` / `aggregateRating`；虚构这些字段既违反 Search Essentials，又会让站点被重新误归类为"电商/购物"。主题实体统一使用 `@type: Service`（关键词保留在 `name` / `description` / `serviceType`，实体链经 `provider.@id` 串联唯一 Organization），由 `verify_seo.py` 的 3d 全局闸门强制，不受增量范围影响。

---

## 6. 标准作业流程（SOP）

```bash
# 0) 接手 / 换模型后第一件事：读交接单
python3 scripts/workarea.py handoff

# 1) 看状态（默认零内容读取，只比 git diff 与基线）
python3 scripts/workarea.py status

# 2) 声明本次要动的板块，先看影响范围（不执行）
python3 scripts/workarea.py plan --module longtail
#    或按文件声明：plan --change scripts/longtail_seeds.json
#    或改了某页：  plan --change about.html

# 3) 确认计划无误后执行：只重建闭包、只校验脏模块
python3 scripts/workarea.py apply --module longtail

# 4) 变更日志驱动的定向验证（推荐日常默认）——只读 CHANGELOG 最近条目登记的文件
#    先在 CHANGELOG 本条改动下写一行： VERIFY: contact.html faq.html
python3 scripts/changes_verify.py --last 1 --online     # 只验本轮改动文件 + 核心红线
#    只列不验：python3 scripts/changes_verify.py --last 3 --list

# 5) 推送前最小闸门（无变更时只跑全局不变量）
python3 scripts/workarea.py verify --gate

# 6) 仅在显式复审需求时做全量
python3 scripts/workarea.py verify --all
python3 scripts/workarea.py audit
```

### 6.1 变更日志驱动的定向验证（changes_verify）

每轮改动都做「全站 grep + 全量复审」会重复消耗时间与资源。`changes_verify.py`
把 **CHANGELOG.md 当作本轮改了什么的唯一事实来源**，避免全量扫描：

- 在每条结构性变更下写一行机器可读清单：`VERIFY: contact.html faq.html`（列出本轮实际改的文件）。
- 运行 `python3 scripts/changes_verify.py --last 1 --online`：只对这些文件做定向断言
  （HTML 存活、Product/Offer 红线），并对 `contact.html` 的 `generate_lead` 等核心不变量快检。
- 无 `VERIFY:` 标记的旧条目，自动回退为「只取正文中的 .html 页面」验证，不会误把脚本名当验证目标。
- 退出码：`0=PASS`（无需全量）/`1=FAIL`（阻断）/`2=WARN`（需人工确认）。
- **它与 workarea 的关系**：`changes_verify` 是「按变更日志定向验证」的日常快检；
  `workarea.py verify --gate` 是 push 时的全局不变量闸门；`verify --all` 仅在显式复审时做。
  三者分层，日常只需第一步 + 闸门，不必每轮全量。

### 6.2 本地 checkout 落后时的安全重建（一条龙）

若发现本地 HEAD 落后远端多个 commit（例如会话中断后从旧快照恢复），
增量基线会失效、`status` 误报全模块 DIRTY。此时**不要全量重扫**，按此顺序重建：

```bash
# 1) 安全网：备份工作区 + 未提交改动（放 artifact，可完整回滚）
BK=<artifact>/backup_$(date +%Y%m%d); mkdir -p "$BK"
tar czf "$BK/worktree.tar.gz" --exclude=.git . ; git diff > "$BK/uncommitted.patch"

# 2) 核对差异方向：确认没有「本地独有、远端缺失」的有效内容
git fetch origin
git ls-files --others --exclude-standard | while read f; do
  git cat-file -e origin/main:"$f" 2>/dev/null || echo "LOCAL_ONLY: $f"
done   # 应为空；若非空需人工确认这些文件是否要保留

# 3) 同步到远端干净树（线上不受影响，纯本地操作）
git reset --hard origin/main && git clean -fd

# 4) 一次全量验证确认健康，再刷新基线
python3 scripts/workarea.py verify --all   # 期望 FAIL=0
python3 scripts/workarea.py init            # 基线刷新到新 HEAD
python3 scripts/workarea.py status          # 期望「脏模块：无」
```

此流程 2026-12-02 实测：从 `0a55f55` 同步到 `828ba2a`，本地独有文件 0 个，
verify --all PASS=54/FAIL=0，重建后 23 模块全 CLEAN，全程未触碰线上。

规则：

- **没有需求时什么都不做**。`status` 全 CLEAN 时，`apply` 会直接输出"不重建、不扫描、不写盘"并退出。
- **不要为了"顺手刷新"全量重跑生成器**；用 `--module` 精确声明。
- **判断变化一律用内容哈希，不用 mtime**（CI checkout 会把全站 mtime 重置成当天）。
- `status --deep` 强制内容哈希复核；`status --include-frozen` 才把归档纳入。
- 临时让某板块完全退出扫描：`python3 scripts/workarea.py freeze <id>` / `unfreeze <id>`。
- 新增文件后必须跑 `audit`，把新文件补进 `modules.json` 的对应模块，否则制度有盲区。

---

## 7. 换模型 / 换会话 / 换机器的交接协议 ⭐

这是本制度最重要的用途。设计前提：**认知不存于对话，只存于仓库**。

1. `module_state.json` 纳入 git，记录每个模块的内容哈希、文件数、上次验证时间与结论。
2. 新环境 clone 后先跑一次 `status --deep`（一次全量内容哈希，开销约几十毫秒）复核基线，之后 `status` 回到零内容读取的增量模式。state 随代码一起提交，因此**每次正常提交后基线恰好落后 1 个 commit 属预期，不提示**；只有落后多个提交或无法判定（换机器 / 换模型 / 他人连续提交）时才提示深扫。
3. 状态写入本身幂等：只有模块哈希或验证结论实质变化才落盘，避免 CI 在没有新内容时产生"只更新时间戳"的空提交与无意义部署。
4. `python3 scripts/workarea.py handoff` 打印自包含检查单：事实来源、五条硬纪律、禁止事项、标准命令、当前脏模块。把它贴给新模型即可，无需搬运聊天记录。
5. `llms.txt` 内含 `Maintenance & governance` 小节，外部 AI 抓取站点时也能读到同一套分区约定。
6. 制度本身（`WORKFLOW.md` / `modules.json` / `workarea.py` / `io_util.py`）归 `governance` 模块，变更只触发状态重算，**不会误触发全站页面重建**。

因此：换模型不会导致"重新理解全站 → 全量重跑 → 全量扫描"的资源浪费，也不会因为不记得历史结论而改坏核心页。

---

## 8. CI 闸门

| 工作流 | 原行为 | 现行为 |
|---|---|---|
| `news-auto.yml` | 每日全量 digest → 全站 normalize → 全站 sitemap → 全量 verify → 提交 | 先跑 digest，再由 `workarea.py` 只处理 `news-*` + `config` 闭包；**无新内容时不写盘、不提交**；提交前 `verify --gate` |
| `module-gate.yml` | — | 新增：push / PR 时 `audit` + `verify --gate`，FAIL 阻断 |
| `site-health.yml` | 每日线上探活 | 不变（线上监控与本地增量无关，仍需每日） |
| `indexing-submit.yml` | 每日提交 sitemap | 不变；仅在 sitemap 实际变化时才有新 URL 可提 |

**注意**：`site-health.yml` 与 `indexing-submit.yml` 保持全量/每日，因为它们监控的是线上真实状态，不属于"无需求不扫描"的本地模块范畴。

### 8.1 以远端 tree 为 base 推送时，必须先对齐 CI 产物 ⭐

GitHub 通道可用 PAT / API 但本地无法 `git pull` 时，推送走 `Git Data API`
单 commit：以远端 `main` 的 tree 为 `base_tree`，只提交「本地相对远端有差异」
的路径，`base_tree` 未提及的路径自动保留。**这一步有个必须先做的动作**：

> 推送前，先把远端 CI 自动生成的产物同步回本地，否则「本地相对远端有差异」
> 会把本地较旧的快照误判为待覆盖内容，把 CI 连续状态整体回退。

CI 自动生成、本地工作区通常落后的产物（每日 `news-auto.yml` 提交）：

- `news-20*.html`（每日新增新闻页）
- `news.html` / `news-archive*.html`（索引与归档，链接全部新闻页）
- `news_state.json`（去重记录，条数只增不减）
- `sitemap.xml`（含全部新闻页；由 `build_sitemap.py` 从本地全站 html 重建）

正确顺序：① 取回推送前远端 commit 的上述文件原始字节 → ② 本地跑
`inject_social_domains.py`（若该模块启用）与 `build_sitemap.py` → ③
`verify_seo.py --all` + `workarea.py audit` → ④ 再构造单 commit 推送。

**校验锚点**：`news_state.json` 的 `posted` 条数不得比远端少；sitemap URL 数
不得少于远端；`verify_seo.py` 的孤儿页与 `4f` 闸门必须全绿。这三个数字任一
回退，都说明本地快照落后于远端，禁止推送。

**为什么闸门没提前拦住**：`module-gate.yml` 设了
`if: github.actor != 'Anchormere Bot'`，bot 自己的每日提交跳过闸门，所以 CI
产物的缺陷只在**人工 / 非 bot 提交**时才会首次暴露。因此不要以「远端 CI 一直
success」推断产物合规；推送前必须本地全量复验。（2026-11-16 实录）

**生成链路根治**：`news_digest.py` 使用独立 FOOTER，每日新页不会自动带站点级
footer 模块。凡新增「全站每页都必须成立」的不变量（如 `4f` 品牌域名文字），
必须同步在 `news-auto.yml` 的 `Normalize` 之后、闸门之前加入对应幂等注入步骤，
否则新生成的新闻页会持续不合规。

---

## 9. 状态文件失效与维护

- `module_state.json` 缺失 → `status` 提示 `init`；`init` 应在一次 `verify --all` PASS 之后执行，把当前状态记为可信基线。
- 手工绕过制度直接改了页面 → 下次 `status` 通过 git diff 发现该模块 DIRTY，`plan` 会把它纳入闭包，不会漏检。
- 新增生成器 / 数据源 / 页面 → 更新 `modules.json`（`audit` 会强制校验归属完整与 `invalidates` 引用有效），新生成器必须调用 `write_if_changed()` 与 `selected()`。
- **新增页面的顺序**：先在 `modules.json` 的 `paths` 写入新 slug，再跑 `apply`。`assign()` 对显式声明但尚未落盘的路径也归属该模块（2026-11-08 修复），否则新页会被挡在 `WORKAREA_FILES` 之外，出现「只重建旧页、新页不生成」。
- **中文 / 非 ASCII 文件名**：`git_changed()` 使用 `git -c core.quotePath=false status`（2026-11-08 修复），否则中文文档名被 git 转成八进制转义，与 `walk_files()` 的 Unicode 路径对不上，该模块永远显示 CLEAN，换模型接手时会漏判。
- `governance` 模块变更只影响 `HEAD` 与状态认知；按交接协议跑一次 `status --deep` 即可，**不会触发全站页面重建**。

---

## 10. 品牌域名文字动态展示：无图标资源的可逆模块

`social-domains` 模块回答的是「域名能否在网页响应加载过程中动态展示」。结论是
**能，且不需要任何图标**：用户明确要求不使用平台图标 / 徽标 / SVG，
footer 只放一个指向**本站自有域名首页**的**文字链接**，动态展示文字为品牌化写法 `Anchormere.com`。

| 层 | 放什么 | 时机 | 为什么 |
|---|---|---|---|
| 静态 HTML（生成器输出） | `<a href>`、`aria-label`、`data-zh-attrs`、`title`、**静态可见的域名文字**、锁定尺寸的占位 | 响应内容本身 | 爬虫与不执行 JS 的抓取器能读到真实外链与域名文字；禁用 JS / 脚本加载失败也不会空白；占位锁定尺寸 → 0 CLS |
| `<script defer>` | `assets/social-domains.js` | HTML 解析期下载，`DOMContentLoaded` 后注册 | 与 `consent.js` / `lang.js` 同模式，不阻塞解析 |
| `requestIdleCallback` | 从 `<a href>` 用 `URL()` 派生域名、校验 `data-domain` 同源后写入品牌文字 | 首屏渲染后的空闲期 | 域名是「动态展示」的；单一数据源是 href，`display` 只承载品牌大小写且被闸门强制同源 |

**零图标、零网络请求**：本模块不 `fetch`、不 `new Image`、不插入 `<svg>`/`<img>`、
不热链第三方 CDN，也没有任何品牌徽标合规负担。`verify_seo.py` 4f 会强制检查
`assets/threads.svg` / `social-icons.js` / `inject_social_icons.py` 不得残留、页面
内不得出现 `SOCIAL-ICONS` / `data-social-slot` 历史痕迹，且域名块内不得有
`<svg>` / `<img>`。

红线（由 `verify_seo.py` 4f 强制）：

- **不把 `<a href>` 或 `Organization.sameAs` 交给 JS 注入** —— Googlebot 第二波
  渲染有延迟，Bing / AI 抓取器多数不执行 JS，动态注入等于没写。`sameAs` 仍属
  `data-org` 模块，真实 URL 到位后单独补，不在此模块内顺手改全站 JSON-LD。
- **域名只从 href 派生** —— 生成器用 `urlparse` 写 `data-domain` 供闸门校验，
  运行时 JS 用 `URL()` 解析；`display` 只承载品牌大小写（`Anchormere.com`），
  `validate()` 与 4f 都要求它小写去 www. 后与 href 的 hostname 完全一致，
  避免链接与文字失配。配置里不存在第二份独立文案。
- **不碰 `assets/lang.js`** —— 中文 `aria-label` 走既有 `data-zh-attrs` 机制，
  动态写入的 slot 恒为 `aria-hidden`，不参与双语引擎。
- **不碰核心转化路径** —— `index.html` / `contact.html` 等 `protected` 页默认跳过，
  需 `allow_protected=true` 且提交信息显式说明。

当前状态与回滚（2026-11-16 按用户指示**改为展示自有品牌域名 Anchormere.com**）：

- `href` = `https://anchormere.com/`（本站首页），`display` = `Anchormere.com`，
  `aria-label` = `Anchormere.com home`（中文「Anchormere.com 首页」），
  `pages=["*"]` 全站 footer，`allow_protected=true` 已在此显式声明。
- **不再指向任何第三方平台**：旧版 `www.threads.net` 已从全站 145 页清除，
  4f 闸门逐页检查不得残留 `threads.net`；链接指向本站首页，不声称任何社媒
  官方账号 / 合作 / 认证，`Organization.sameAs` 不在此模块改动。
- 每页仅新增「1 行 defer 脚本 + 1 个 footer 标记块」，逐页剥离后与 `HEAD` 字节一致；
  生成器幂等（二次运行 0 写入）。生成器**内置历史图标痕迹迁移**：`strip_block()`
  会同时清掉新旧两套标记块与 script，因此从图标版重跑可一次替换干净，
  `--rollback` 也能清回 `HEAD` 字节一致，不依赖聊天记录。

```bash
# 查看影响范围 / 重建 / 校验
python3 scripts/workarea.py plan --change scripts/social_links.json
python3 scripts/workarea.py apply --module social-domains
python3 scripts/workarea.py verify --all
# 一键还原：清空 profiles / pages 后
python3 scripts/inject_social_domains.py --rollback
```

把 `profiles` / `pages` 清空后生成器**连页面都不读取**，直接退出，所以停用态下
`apply --all` 不会为这个模块产生任何 IO、mtime 漂移或部署。

## 11. PCB 产业链板块：上下游 / AI 趋势的增量维护

`data-pcb` + `pcb-hub` + `longtail` 三个模块回答「业务里有没有 PCB 板块、
上下游和 AI 热词怎么持续扩」。结论是**按 Pillar-Cluster 建板块，不改动任何既有页**：

| 模块 | 唯一真源 / 产物 | 谁驱动谁 |
|---|---|---|
| `data-pcb`（manual） | `scripts/pcb_board.json`（上中下游 3 段、8 个 cluster slug、6 条 2026 AI 趋势词、4 条公开来源完整 URL、边界声明）、`scripts/build_pcb_hub.py` | 变更 → 重建 `pcb-hub` + `config`（sitemap） |
| `pcb-hub`（auto） | `pcb-supply-chain.html` 枢纽页（`CollectionPage + hasPart`、`FAQPage`、趋势词表、`Source URL:` 明文） | 由 `data-pcb` 驱动；读取 `longtail_seeds.json` 取 8 个页标题 |
| `longtail`（auto） | 8 个 `cluster=pcb` 长尾页，mother 统一指向枢纽页 | 由 `data-longtail` / `data-depth` 驱动 |

**为什么枢纽页不是孤儿页**：8 个 cluster 页的 CTA 用 `mother` 反链
`/pcb-supply-chain`，孤儿页检测（只计 `<a>` 导航链接）据此通过；**没有改动
`index.html` / `supply-base.html` 等任何既有页**，既有页仍指向原有母品类。

**内容边界（写进数据源与页面，3h 闸门强制）**：标准名（IPC / IEC / JEDEC /
IEEE / PCI-SIG / UL）只作编辑性引用；层数、Dk/Df、载板面积、交期都是公开
报道的行业典型区间，**不是** Anchormere 报价、能力或承诺；不主张任何认证，
不编造客户 / 价格 / 资质，不预留资质占位；公开来源保留完整 `Source URL:` 明文，
明确非客户项目、非背书。热门趋势词按 2026 公开报道校准（AI server PCB 20–30 层、
40+ 层背板、M8/M9 低损耗 CCL 与 HVLP / Q-glass、ABF / FC-BGA、HDI / mSAP /
Anylayer、800G / 1.6T 光模块板、液冷与供电）。

**换模型怎么扩这个板块**（不需要读聊天记录）：

1. 加词：把新 seed（`cluster: "pcb"`、`mother` 指向 `pcb-supply-chain.html`）
   追加到 `longtail_seeds.json`，把对应的页级专属 h2 / 4 条工程笔记 /
   6 个术语 / 4 条标准 / 决策场景 / 核验动作追加到 `longtail_depth.json`
   的 `pages`（`cluster: "pcb"`）；笔记与 h2 必须全局唯一（3g 闸门）。
2. 把新 slug 加入 `pcb_board.json` 对应分组的 `pages`，并同步
   `modules.json` 中 `longtail.paths`。
3. 用范围闸门只生成新增页，避免重跑覆盖既有页：

   ```bash
   WORKAREA_FILES="new-slug,pcb-supply-chain" python3 scripts/longtail.py
   WORKAREA_FILES="pcb-supply-chain" python3 scripts/build_pcb_hub.py
   python3 scripts/inject_social_domains.py   # 新页补 footer 域名文字（4f）
   python3 scripts/build_sitemap.py
   python3 scripts/workarea.py audit && python3 scripts/verify_seo.py --all
   ```

   也可以直接 `python3 scripts/workarea.py plan --change scripts/pcb_board.json`
   让依赖闭包自动定范围；生成器统一走 `io_util.write_final()` / `selected()`，
   内容相同不落盘。
4. `3h` 闸门从三个数据源推导期望值（分组页数、AI 趋势、来源 URL、
   cluster 归属、枢纽内链、反链、sitemap 收录），不写死页数；漏一环就 FAIL。

**一个刻意的例外（别当成漏做）**：公开案例区块由 `case_references.json`
的 `slugs` 按主题匹配，11 条案例里没有 PCB 材料 / 制板 / 载板主题，因此
8 个 cluster 页**不渲染** `class="case-refs"` 区块，也不硬挂不相关案例
（硬挂会破坏主题相关性、带回 scaled content 风险）。枢纽页已承载 4 条公开
来源完整 URL 与案例枢纽页内链；每页的 E-E-A-T 由工程笔记、公开标准引用、
术语表、决策场景、复核署名与编辑标准页内链支撑，3g 闸门全部通过。后续若补入
PCB 主题的真实公开案例，只需在 `case_references.json` 给该案例的 `slugs`
追加目标页，再用 `WORKAREA_FILES` 限定只重建这些页，避免覆盖既有页。

**不碰的东西**：`protected` 核心转化页、`assets/lang.js`、既有 36 个长尾页与
28 个框架页的既定内容；社媒域名模块对新页照常注入，规则不变。

## 12. 首页人本版 / 折叠导航 / 原文权威性（2026-11-16）

本轮三项都是**站点级不变量**，统一走「单一数据源 + 幂等注入器 + CI 步骤 +
验证闸门」四件套，换模型后照章接手即可。

### 12.1 收敛式折叠导航（闸门 4g）

- 单一真源 `scripts/nav_source.json`：`primary` 外露加权、`more` 折叠、
  `cta` 常驻。**不要手改** `longtail.py` / `news_digest.py` /
  `build_briefings.py` / `seo_inject.py` 里的旧 `NAV` 常量。
- `scripts/inject_nav.py` 用 `<!-- NAV:BEGIN/END -->` 标记块整段替换全站
  `*.html`；`--rollback` 渲染等价平铺版（链接一条不少）。生成器仍输出旧
  NAV，但 CI 在 `Normalize` 之后调用注入器兜底，每日新闻页不会回退。
- 折叠项在 `<details>` 内**仍是真实 `<a href>`**：爬虫可见、站内入链不减、
  孤儿页检测照常通过，关键词覆盖与转化路径零损失。原生 details 零 JS、
  零 fetch、可键盘 / 读屏操作、无 CLS。
- `assets/style.css` 的 `.nav-more*` 是全站唯一样式来源；`4g` 闸门逐页比对
  数据源 href 集合、details 结构与 clean URL。

### 12.2 新闻稿 / 引用页原文权威性（闸门 4h）

用户规则：**语言置换时，新闻稿与引用页保持原来的权威性**。落地为
「正文可译、来源不译 + 首访默认英文」。

- `assets/lang.js`（protected）：
  - `<body data-lang-default="en">` → `decide()` 首访返回 `en`，不按访客
    地区自动切中文；用户主动点切换器后 `setStored()` 优先，仍可看中文正文。
  - `data-keep-en`（元素自身或祖先）→ `applyLang()` 永不置换 `innerHTML`，
    机构名、专有名词、引用原句、Source URL 在任何语言下保持英文原文。
- `scripts/inject_lang_authority.py`：权威页按**内容特征**判定（文件名
  `news-20*` 或正文含 `Source URL:` / `Sources & references`），无需维护
  白名单；给 `<body>` 打默认英文，给来源区标题（h2/h3 多种写法）与其后
  `ol/ul` 及全部来源外链锚文本打 `data-keep-en`。`--rollback` 一键还原。
- **排除项（刻意的）**：`social-domain` / `wa-float` / `anchormere.com` /
  `wa.me` 不是来源引用，且域名块由 `inject_social_domains.py` 幂等重渲染。
  若给它们打标，两个注入器会互相覆盖、每次复跑都写盘 —— 破坏幂等性。
  这条是实测踩过的坑，别删。
- CI 顺序：`Normalize → inject_nav → inject_lang_authority →
  inject_social_domains → sitemap → gate`；三者连续复跑均为 0 写入。
- `4h` 闸门逐页校验默认英文、来源标题 / 外链锁英文、lang.js 机制存在、
  非引用外链零误标。

### 12.3 首页人本版 v2（protected 页，改动需显式授权）

- `index.html` 正文换成买方风险视角的五屏叙事；叙事骨架固定：
  主屏共情 → 六段对话 → 制度型信任 → 可核验证据 → 不声称与收束。
- `assets/home-v2.css` **仅首页引用**，与 `style.css` 同名类的覆盖只影响
  首页，其余 164 页零污染。配色经 WCAG 2.1 AA 实测（主按钮 5.12:1、
  浅底 eyebrow 6.92:1），行宽 ≤62ch。
- 从原文件精确切片保留：`head`（meta / canonical / hreflang / OG / 3 组
  JSON-LD / consent / social-domains）、FAQ 五条（与 `FAQPage` 结构化数据
  逐句一致）、`footer`（含 4f 域名块）、`wa-float`、`lang.js`。
- **44 专题与区域简报入链完整保留**，只是折进 `<details class="fold-index">`
  默认收起，让主体突出；孤儿页检测照常通过。
- 图片复用仓库同源素材（`port-containers` / `handshake` /
  `engineering-drawings` / `datacenter-racks`），无新增二进制；示意配图
  全部标注「非客户 / 员工实拍」，不虚构资质、案例、成交量。
- 原型里的 `/solutions` 是死链，上线改为 `#topic-index`；`#verify` /
  `#faq` 锚点保留。

## 13. 多终端 / 多分辨率兼容（2026-11-16）

用户要求「兼容多终端、多设备、多平台与不同分辨率」。本轮**只改表现层**：
`assets/style.css`（全站 165 页）+ `assets/home-v2.css`（仅首页）+ 新增
`scripts/verify_responsive.py`；**零 HTML 改动**，文案、外链、结构化数据、
关键词覆盖、入链与转化路径全部不变。

### 13.1 断点体系与依据

| 断点 | 适用 | 关键规则 |
|---|---|---|
| `≤1024px` | 平板 / 横屏手机 | topbar 与 mainnav 均回文档流（`position:relative`），消除折行信任条与写死 `top:38px` 的偏移冲突；折叠面板 static 且展开时 `<details>` 占满整行；输入控件 ≥16px；多列网格收敛 |
| `≤760px` | 手机 | 全部网格单列；`.container` 内边距收紧；横幅图降高；表格 `table-layout:fixed` |
| `≤480px` | 小屏手机 / 320 CSS px | 信任条改为单行横向滚动（文案与 emoji 全保留在 DOM，不隐藏不截断）；字号、留白、页脚列收敛 |
| `(pointer:coarse)` | **所有触屏设备，不看宽度** | 导航项 / More / CTA / 语言切换 / 分页 / 折叠开关 ≥44×44（iPad、横屏、触屏笔记本宽度可能 >760px，只靠宽度断点会漏） |
| `(prefers-reduced-motion:reduce)` | 无障碍偏好 | 关闭 transition / animation / hover transform |

依据：WCAG 2.1 AA **1.4.10 重排**（320 CSS px 无横向滚动）、**1.4.4 文字缩放**
（200% 缩放等效窄视口内容不丢失）、**2.5.8 触控目标 ≥24×24**（本站移动端提升到
44×44，对齐 2.5.5 AAA）；iOS Safari 输入控件字号 <16px 会在聚焦时自动放大视口。

### 13.2 实测发现并修掉的 5 类真实缺陷

1. **sticky 偏移硬编码**：`.topbar` 是 `flex-wrap`，折行后实测高 75~184px，而
   `.mainnav{top:38px}` 写死 → 吸顶导航与信任条重叠（全站 165 页）。
2. **长引用 URL 撑破视口**：PCB 枢纽页与长尾页的来源 URL 在 320px 下溢出
   93~95px。修法：`overflow-wrap:anywhere;word-break:break-word`，**文本完整
   保留、只换行不截断**，不破坏「新闻稿 / 引用页保持原文权威性」。
3. **折叠面板越界**：`.nav-more-panel{display:grid}` 覆盖了浏览器对未展开
   `<details>` 的隐藏，面板在未展开时仍留下 338px 几何尺寸、左边缘跑到
   `-57px`(320) / `-199px`(852)；且 `position:absolute;right:0;min-width:210px`
   在 834px 被 flex-wrap 挤到行首时越界。修法：`display:none` 未展开 +
   面板 static + `.nav-more[open]{flex-basis:100%}`。
4. **触控目标 <44px**：导航项 34px、语言按钮 23px；原规则绑在 `≤760px`
   宽度断点上，触屏 iPad / 横屏（768~1194px）漏掉。改按 `pointer:coarse`。
5. **iOS 输入自动缩放**：`.field input/select/textarea` 原 14px，iOS Safari
   聚焦会放大整个视口。≤1024 提升到 16px。

### 13.3 可复跑验证（换模型照跑）

```bash
python3 scripts/verify_responsive.py           # 完整：12 分辨率 × 8 页面 + 14 平台配置
python3 scripts/verify_responsive.py --quick   # 4 核心分辨率 × 8 页面
python3 scripts/verify_seo.py --all            # 4i 静态闸门（CI 用，不依赖浏览器）
```

`verify_responsive.py` 用 Chromium 模拟 iPhone / Android / iPad / 横竖屏 /
DPR 2~3 / 200% 缩放 / reduced-motion / 深色偏好，逐组合检查横向溢出、越界
元素、导航定位、触控目标、输入字号、图片加载、JS 错误与折叠展开交互。
WebKit（iOS Safari 同引擎）已另行复验 24/24 通过。`verify_seo.py 4i` 是
**静态闸门**，不依赖 playwright，CI `module-gate.yml` 会自动兜底断点、
viewport、首页专用样式零污染等规则。

### 13.4 别删的规则

- `.nav-more:not([open])>.nav-more-panel{display:none}` —— 删掉会重现越界。
- `@media(pointer:coarse)` —— 触控目标必须按交互能力判断，不能只按宽度。
- 极窄屏信任条的 `overflow-x:auto` —— 文案必须全留在 DOM，禁止 `display:none`
  隐藏条目（会削弱首页信任信号与 SEO 文本）。
- 长 URL 只允许换行，禁止 `text-overflow:ellipsis` / 截断（原文权威性红线）。
- `home-v2.css` **只被 `index.html` 引用**，4i 闸门会校验，别改成全站引用。

## 14. 一句话总结

**按板块声明改动 → 依赖闭包定范围 → 内容相同不写盘 → 只校验脏模块 → 状态写回仓库 → 换模型照章接手。** 全站页面不再因为改一个词而整体重跑；没有问题的板块永远保持原样。

---

## 15. 专业性内容的技术规范（2026-12-05）

用户要求：**凡涉及技术型 / 专业型的内容改动，都要抽象成规则纳入本开发说明**，供换模型、换会话后照章执行，而不是每次重新判断。以下是把近期几轮专业型改动提炼后的固化规范。

### 15.1 专业术语规范（中英对照，强制）

涉及工艺、质量、贸易的名词，**一律用行业标准术语的中英对照**，禁止口语化自造说法。写内容前先对照本表：

| 中文 | 英文（标准写法） | 使用场景 |
|---|---|---|
| 单点责任 | Single Point of Accountability | 具名工程师端到端负责 |
| 专属项目工程师 | Dedicated Project Engineer | 对接人 |
| 金样 / 签样 | Golden Sample (sign-off) | 冻结规格的确认样 |
| 首件检验 | First Article Inspection (FAI) | 量产前首件 |
| 抽样检验 | AQL sampling (ISO 2859 / ANSI Z1.4, Level II 2.5) | 质量判定标准 |
| 来料/首件/过程/终检 | IQC / FAI / IPQC / FQC | 检验节点 |
| 可制造性/可测试性设计 | DFM / DFT | 报价前设计评审 |
| 应本分析 / 同规格比价 | Should-cost analysis / like-for-like quotation | 寻源比价 |
| 拼箱集运 | LCL Consolidation | 多 SKU 合货 |
| 贸易条款 | Incoterms 2020 (FOB / CIF / DDP…) | 报价与 PO |
| 服务时效 | SLA (Service Level) | 流程时效 |
| 出口单证包 | Commercial Invoice / Packing List / B/L / Certificate of Origin | 出运交付 |
| 注塑缺陷 | draft angle / wall thickness / sink mark | 塑胶壳结构 |
| CNC 工艺 | tolerance fit / tool path / surface finishing | 结构件 |

规则：术语出现在正文与 `data-zh` 中文态两处；Schema 用 `knowsAbout` 收录同类专业领域，强化实体识别（GEO）。

### 15.2 无客户案例时的"能力证据"叙事规范

新领域 / 无真实案例时，**只用正向能力内容建立信任，禁止以自曝方式表述**（血泪教训：曾用"不展示客户名单""没有案例"等声明，被用户判定为自曝弱点并要求全部回滚）。

- ✅ 允许：讲"您拿到什么交付物、谁负责、质量怎么控、风险怎么兜"，让买家自己形成判断。
- ❌ 禁止：任何"我们没案例 / 不展示名单 / 无法验证 / no client list"字眼。
- 落地载体固定为四类：**交付物矩阵**（Deliverable Matrix）、**过程 SLA 表**、**检验报告字段结构**、**买家保护 / 风险控制机制**。
- 每轮相关改动后必须跑自曝词全站扫描，命中数必须为 0。

### 15.3 身份层（L2）建设规范

专业性 = 术语层（L1）+ 身份层（L2）+ 第三方层（L3）。身份层的可信信号来源**只允许**：

1. 运营主体实体（公司名、注册地）—— 如 `深圳森亚实业有限公司`。
2. 真实团队构成：专业线 + 本领域经验年限（如 SMT 工艺 / PCBA 设计研发 / 塑胶壳与 CNC，15+ 年）。
3. `Organization` Schema 的 `knowsAbout` 补专业领域。

红线：**不编造人名、人数、照片、案例**；用户未提供的身份数据一律留空待确认，不得自行填充。

### 15.4 内容来源边界规范（防张冠李戴）

资料库中存在多套品牌资产（如 Baysmith / 湾匠 的 12,000㎡、±0.05mm、Recent Programs 等）。这些数字**属于另一品牌，默认不得混入本站**。只有在用户明确确认"同样适用于 Anchormere"后才可提炼使用。引用资料库内容前先确认归属品牌。

### 15.5 社媒 / 站外内容规范

- 平台分工：LinkedIn（主，个人号为主、公司页为辅）、YouTube（能力证据库）、微信视频号（国内）、WhatsApp（转化承接，已存在）。
- 内容三支柱：教育型 50% / 证据型 30% / 观点型 20%。
- 所有站外文案同样受 15.1 术语规范、15.2 自曝禁令、15.4 来源边界约束。
- 社媒主页 URL 必须用户注册/确认后才写入 `sameAs`，不得预设不存在的账号。

### 15.6 专业型改动的落地检查表（每次必跑）

内容型改动（尤其能力/身份/社媒）提交前逐项确认：

```bash
# 1) 自曝词全站 = 0
grep -oiE '客户名单|没有案例|无案例|不展示|无法验证|no client list|no case' *.html | wc -l
# 2) Product/Offer schema = 0
grep -oE '"@type"[[:space:]]*:[[:space:]]*"(Product|Offer)"' *.html | wc -l
# 3) JSON-LD 全部可解析（脚本）
# 4) tracking/CTA/表单/导航保留
grep -l 'consent.js' *.html | wc -l
grep -o 'href="/contact"' *.html | wc -l
# 5) 多端无横向溢出（375/768/1440 实测）
```

### 15.7 部署与真相源（重申，专业型改动同样适用）

- 线上渲染 HTML = GitHub 仓库文件 + Cloudflare 部署时自动注入的 beacon；**改动基于仓库真相源，不把 beacon 写回仓库**。
- 本地工作区可能是旧版，**一律用 GitHub Git Data API `base_tree` 单 commit 只提交目标文件**，不覆盖线上其他内容。
- CHANGELOG 顶部追加本轮说明 + `VERIFY:` 清单。
- Protected 文件（见第 5 节）非显式授权不动；GA4 / Consent / CTA / 表单 / 导航 / sitemap / Gmail 一律不碰。

### 15.8 业务知识板块规范（2026-12-07，取代消费科技新闻摘要）

背景：`/news` 原为每晚从 TechCrunch/Verge/Wired/36氪 抓消费科技新闻的自动摘要，92 页进 sitemap，主题稀释、无 B2B 采购意图。用户指示改为核心业务知识板块，选题限于 4 类：采购流程与避坑 / 质量与检验 / 贸易合规与单证 / 产业带与供应链。

- **内容源单一真相**：`scripts/knowledge_base.json`（4 类 × 10 条），每条含中英标题、要点、术语、buyer tip、内链；内容只基于本站真实能力与公开行业标准，**禁编造客户/案例/费率/背书**。
- **生成器**：`scripts/knowledge_digest.py` 取代 `news_digest.py`。40 个知识点用稳定 URL `knowledge-{id}.html`，**不按日期新建**（避免 duplicate content）；每日按 `toordinal() % 40` 轮换 `/news` 首页的「今日知识」焦点，制造 freshness 信号。幂等写盘。
- **CI**：`.github/workflows/news-auto.yml` 的 Generate 步骤改为 `knowledge_digest.py`；watchdog 复用同一工作流，无需改。
- **新闻体系退役**：`scripts/news_theme.py` 新增 `NEWS_RETIRED = True`，`is_off_theme()` 一律返回 True → `build_sitemap.py` 排除全部 news-20*、`govern_news_theme.py` 注入 noindex（存量 URL 保留不删，避免 404 破坏入链）。设 False 可整体回滚。
- **导航**：`scripts/nav_source.json` 的 `/news` 标签改为 Knowledge / 业务知识（否则 inject_nav 兜底会覆盖回 News）。
- **Schema**：知识页用 Article + FAQPage + BreadcrumbList + Organization（**不用 Product/Offer**）；顶层 Organization 必须与 org_entity.json 单一数据源完全一致（1 个，不可重复）。
- **红线**：consent.js / lang.js / CTA / WhatsApp / footer 与现有页面一致；tracking 不动。


## 16. 更新作业强制流程：拉取 → 修改 → 上传 → 验证（2026-12-08）

**背景（踩坑根因）**：本地工作区 `/workspace/2026-10-29_anchormere-deploy` 长期停留在旧 commit（如 `d28b904`），而线上/远端已通过 GitHub API 提交多次更新（知识板块、CI 加固等）。基于本地旧快照做检查或改动，会得出与线上不符的结论（例如误报 sitemap 163 URL、news 页仍是旧标题）。**此节为强制动作，每次更新变动都必须完整走一遍，不得省略第一步。**

### 16.1 四步不可跳

1. **拉取最新**：以远端 `main` 为唯一真相源。先取 `GET /git/ref/heads/main` 得到最新 commit SHA 与 tree SHA；需要改哪个文件，就用 `GET /git/blobs/{sha}` 取该文件的**远端最新版本**（sha 从 `GET /git/trees/{tree}?recursive=1` 拿）。**禁止基于本地工作区文件直接改。**
   - git 协议在本沙箱被 443 阻断、`git fetch` 会超时；**一律走 GitHub REST / Git Data API**。
   - 仓库 token 在 `~/.git-credentials`（`password=` 字段），API 用 `Authorization: Bearer <token>`。
2. **修改**：只在远端最新版本上做最小化改动；改动前先确认红线文件清单（第 5 节）不在其中。
3. **上传**：用 Git Data API 单 commit —— `POST /git/blobs`（新内容）→ `POST /git/trees`（`base_tree` = 上一步拉取时的 tree SHA，tree 数组只放本次改动的文件）→ `POST /git/commits`（parent = 最新 commit SHA）→ `PATCH /git/refs/heads/main`。**base_tree + 单文件 tree 保证不覆盖远端其他并发改动。**
4. **验证**：三确认缺一不可 ——
   - CI：`GET /commits/{sha}/check-runs`，`gate` 与 `Cloudflare Pages` 均 `conclusion=success`；
   - 线上：带时间戳参数请求线上文件（如 `?v=YYYYMMDD`）确认补丁已上线；
   - 行为：用 Playwright 对线上真实页面复测改动点，确认生效且无回归。

### 16.2 上传前先本地验证

改动在上传前，先把补丁注入线上抓取的页面快照，用 Playwright 跑一次目标检查（如触屏目标高度、横向溢出），确认通过再上传。避免「上传 → CI 红 → 回滚」的来回。

### 16.3 与既有规范的关系

- 本节是 15.7「部署与真相源」的**执行细化**：15.7 说「基于仓库真相源、单 commit 只提交目标文件」，本节补全「真相源 = 远端最新，且每次必须先拉取」。
- CHANGELOG 顶部追加本轮说明 + `VERIFY:` 清单的动作不变（15.7）。
