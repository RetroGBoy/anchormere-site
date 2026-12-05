# Anchormere 网站开发与维护技术规范（强制）

**版本**：v1.1　｜　**生效日期**：2026-12-05　｜　**效力**：**强制性**——全站所有开发、修改、维护、新增内容均须遵守
**地位**：本文件是 Anchormere 网站的**最高技术契约**。与既往任何口头约定、旧文档冲突时，以本文件为准。
**配套**：`网站配色规范-色号约定.md`（色值唯一事实源）、`网站结构与视觉规范-维护必读.md`（UI 细则）

---

# 第零章 总则（强制性）

## 0.1 核心原则

1. **单一事实源**：所有约定（色值、字号、断点、导航、结构）只有一个权威定义处，禁止多处定义。
2. **先文档后代码**：任何约定变更，必须先改本规范并升版本号，再改代码。禁止"代码先改、文档后补"。
3. **改前必读**：任何维护动作前必须阅读本文件，逐条对照（见第九章流程）。
4. **验证即闸门**：任何改动必须通过全部验证闸门才能提交；闸门不绿，不得推送。
5. **零幻觉**：所有技术判断基于脚本实测数据，禁止凭记忆、凭印象下结论。
6. **不编造**：禁止编造客户案例、虚假背书、不存在的认证；商业与法律主体由业务方承担，内容只做如实呈现。

## 0.2 强制检查清单（每次维护必过）

- [ ] 已完整阅读本规范 + 配套两份文档
- [ ] 颜色只用色号令牌，禁止硬编码 HEX / 近似色
- [ ] 字号只用字号阶梯令牌，禁止新造像素值
- [ ] 布局只用约定断点与网格，禁止新造断点
- [ ] 新增内容复用现有组件类，不另起一套
- [ ] 改完跑三闸门（SEO / 响应式 / 对比度）全绿
- [ ] 约定如需变更，已先改本文件并升版本

---

# 第一章 技术路线框架（强制）

## 1.1 技术栈锁定

| 层 | 技术 | 强制约束 |
|---|---|---|
| 站点形态 | **纯静态 HTML/CSS/JS** | 禁止引入 CMS、前端框架（React/Vue 等）、后端；保持零构建、零运行时依赖 |
| 目录托管 | GitHub 仓库 `RetroGBoy/anchormere-site` | main 分支为唯一发布源 |
| 托管/CDN | Cloudflare Pages + Cloudflare CDN/WAF | push 到 main 自动部署，禁止手动上传覆盖 |
| 分析 | GA4 `G-EZE1LV2MRH` + Cloudflare Web Analytics | 由 `inject_ga4.py` 统一注入，禁止手写标签 |
| 表单 | Web3Forms（`api.web3forms`） | 无后端；表单字段变更须同步验证 |
| 自动化 | GitHub Actions（5 个工作流） | 见 1.3 |
| 脚本 | Python 3.11（31 个脚本） | 见第二章 |

**强制**：不得擅自更换技术栈。任何"换框架/上 CMS"的提议须经正式评审并升本规范版本。

## 1.2 目录结构（固定）

```
/
├── *.html                  218 个页面（含 news/、cases 等）
├── assets/
│   ├── style.css           全站统一设计系统（唯一 :root 源）
│   ├── home-v2.css         首页增强样式
│   ├── consent.css / .js   Cookie 同意 + WhatsApp 追踪
│   ├── lang.js             中英切换（data-zh 机制）
│   ├── social-domains.js   品牌域名文本注入
│   └── img/                webp + jpg 双格式（picture 渐进增强）
├── scripts/
│   ├── modules.json        模块分区与依赖（唯一事实源）
│   ├── module_state.json   内容哈希基线（纳入 git，跨机器继承）
│   ├── nav_source.json     导航数据源（导航唯一源，禁止手写导航）
│   ├── verify_*.py         三个验证闸门
│   ├── build_*.py / inject_*.py / govern_*.py  构建与治理脚本
│   └── workarea.py         模块工作流入口（plan/apply/verify/init）
├── .github/workflows/      5 个自动化工作流
├── DESIGN-SYSTEM.md        本规范（仓库内契约）
├── COLOR-TOKENS.md         色号契约
├── llms.txt / robots.txt / sitemap.xml   SEO/GEO 资产
└── .gitignore
```

## 1.3 自动化工作流（固定，不得随意增删）

| 工作流 | 触发 | 作用 |
|---|---|---|
| `module-gate.yml` | push / PR | 模块审计 + `verify --gate`（push 轻量闸门）/ `--all`（PR 全量） |
| `site-health.yml` | cron `17 2 * * *` | 线上健康巡检 |
| `news-auto.yml` | cron `0 1 * * *` | 每日资讯生成 + normalize + nav/lang/domain 注入（幂等） |
| `news-watchdog.yml` | cron `0 5 * * *` | 资讯看门狗，失败补跑 |
| `indexing-submit.yml` | cron `17 3 * * *` | sitemap 提交 IndexNow |

---

# 第二章 构建与验证流程（强制）

## 2.1 模块工作流（workarea.py）

所有改动走模块工作流，禁止绕过：

```bash
python3 scripts/workarea.py plan    --all          # 规划变更
python3 scripts/workarea.py apply                   # 应用 + 自动校验（不通过则不提交）
python3 scripts/workarea.py verify --gate          # 轻量不变量闸门（push 前必过）
python3 scripts/workarea.py verify --all           # 全量校验（PR 前必过）
python3 scripts/workarea.py init                   # 刷新哈希基线（须先 --all PASS）
python3 scripts/workarea.py handoff                # 打印交接状态
```

- `modules.json` 是模块划分唯一事实源；`module_state.json`（纳入 git）跨机器继承基线。
- 提交后基线落后正好 1 个 commit 属正常，不得据此判定异常。

## 2.2 三验证闸门（全部必过）

| 闸门 | 命令 | 基线（必须达到） |
|---|---|---|
| SEO | `python3 scripts/verify_seo.py --gate` | PASS=54 / WARN=0 / FAIL=0 |
| 响应式 | `python3 scripts/verify_responsive.py`（全量）/ `--quick` | 全量 208/208；quick 32/32 |
| 对比度 | `python3 scripts/verify_contrast.py` | 全 PASS（WCAG AA） |

**响应式覆盖 12 个视口**：320×640、360×780、375×812、390×844、414×896、600×960、768×1024、834×1112、1024×768、1280×800、1440×900、1920×1080。

**响应式硬指标**：
- 320px 无横向滚动
- 触控目标 ≥44×44（WCAG 2.1 AA 2.5.8）
- iOS 输入框字号 ≥16px（防聚焦缩放）
- ≤480px 信任条高度 ≤60px
- 折叠菜单展开可用、图片全加载、无 JS 错误

**对比度硬指标**：正文 ≥4.5:1、非文字边框 ≥3:1。

## 2.3 提交与推送

- 验证全绿方可 `git commit`；提交信息须说明改动与验证结果。
- 推送目标 `origin main`；如遇 GitHub 502/网络波动，诊断端点连通性后再重试，禁止盲目连试。
- token 只在推送命令中使用，禁止写入 git config 或任何文件；用后提醒轮换。

---

# 第三章 HTML 开发规范（强制）

1. **导航**：由 `scripts/nav_source.json` + `inject_nav.py` 统一注入，禁止手写；5 项一级 + More 折叠 + CTA。
2. **双语**：所有可见文本须有 `data-zh` 中文对应（现有 20,201 处覆盖 218 页）；新增文本必须同步 `data-zh`。
3. **结构**：`nav` > `header.hero`（首页）或 `.page-banner`（内页）> `section.l1/.l2` 交替 > `footer`；所有内容包在 `.container` 内。
4. **可访问性**：图片有 alt、按钮有可访问名、表单有 label、语义标签优先。
5. **SEO 资产**：JSON-LD（Organization/ContactPoint/Place/ImageObject 等）由脚本注入；sitemap 由 `build_sitemap.py` 生成；robots.txt 放行 AI 爬虫（GEO 策略）。
6. **禁止**：孤立破损标签、重复信任结构、编造客户案例、把知名品牌写成客户。

---

# 第四章 CSS / UI 设定规则（强制）

> 完整色值见 `网站配色规范-色号约定.md`；UI 细则见 `网站结构与视觉规范-维护必读.md`。本章为强制摘要。

## 4.1 固定色彩色值（不得更改）

**底色体系**：
| 角色 | 令牌 | 固定 HEX |
|---|---|---|
| 页面底 | `--bg` | `#F7F9FB` |
| 交替底/卡片底 | `--surface` | `#EDF1F5` |
| 纯白底 | `--white` | `#FFFFFF` |
| 深底 | `--ink` | `#16283C` |

**文字体系**：主 `--ink #16283C`、次 `--slate #5B6B7C`、eyebrow/深底次层 `--ink-soft #304659`、深底主 `--on-dark #F7F9FB`、深底次 `--on-dark2 #EDF1F5`。

**唯一强调色**：`--accent #C4401F`（火红 12°，仅 CTA/关键动作，屏幕占比 <5%）、hover `--accent-hover #A83316`、CTA 字 `--cta-fg #FFF4E5`。

**状态色**：`--success #1B7A3D`、`--error #B3261E`、`--error-bg #FDECEC`、`--error-ink #7A1F17`。

**边框/分隔**：`--line #8291A0`（功能边框）、`--line-soft #D9E0E7`（装饰）。

**强制**：只用令牌，禁止硬编码；禁止引入色相约定外的新颜色（尤其黄铜/暖米/WhatsApp 绿）。

## 4.2 固定字体（字底）

```css
font-family:-apple-system,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;
```

**强制**：全站唯一系统字体栈，零 webfont、零第三方字体。

## 4.3 固定字号阶梯

| 层级 | 令牌 | 值 |
|---|---|---|
| H1 | `--fs-h1` | `clamp(28px,5vw,44px)` |
| H2 | `--fs-h2` | `clamp(22px,3.5vw,30px)` |
| H3 | `--fs-h3` | `clamp(18px,2.5vw,22px)` |
| 正文 | `--fs-body` | `16px` |
| 小字 | `--fs-small` | `14px` |
| 行高 | `--lh-body` | `1.65` |

**字重仅 400/600/700/800**；**禁止新造像素字号**。

**辅助字号令牌（v1.1 新增）**——用于正文以下的密集信息（导航/标签/注释/eyebrow），禁止在上述场景写死像素值：

| 令牌 | 值 | 典型用途 |
|---|---|---|
| `--fs-2xs` | `11px` | 面包屑、极小标注 |
| `--fs-xs` | `12px` | eyebrow、lang-switch、small |
| `--fs-sm` | `13px` | 信任条、字段、紧凑正文 |
| `--fs-md` | `14px` | 卡片正文、FAQ、常规辅助 |
| `--fs-lg` | `15px` | lead、卡片标题 |
| `--fs-xl` | `18px` | 区块小标题、品牌名 |
| `--fs-2xl` | `20px` | 白卡数字标题、引语 |

## 4.4 固定间隔与容器

| 项 | 固定值 |
|---|---|
| 容器最大宽 | 1200px（`.container`，padding 0 16px） |
| 网格 gap | 仅 12/14/16/20px |
| 断点 | 仅 1024 / 900 / 760 / 600 / 480px |
| 卡片圆角 | 8px 为主（现有 10 种圆角为历史遗留，P1 待统一） |

**间距令牌（v1.1 新增）**：`--sp-1:4px; --sp-2:8px; --sp-3:12px; --sp-4:16px; --sp-5:20px; --sp-6:24px; --sp-8:32px; --sp-10:40px; --sp-12:48px`。用于新增样式；历史硬编码值 P1 逐步迁移，**迁移须保持视觉等价**。

**圆角令牌（v1.1 新增）**：`--radius-sm:6px; --radius:8px; --radius-lg:10px; --radius-pill:999px; --radius-circle:50%`。新增组件只用这四个，禁止再写死其他圆角值。

## 4.5 组件复用

主按钮 `.btn-primary`、报价按钮 `.btn-quote`、次按钮 `.btn-ghost/.btn-link`、卡片 `.card`、标签 `.card-label`、语言切换 `.lang-switch`（lang.js 注入）。新增组件优先复用，禁止另起一套。

---

# 第五章 JavaScript 规范（强制）

1. **加载方式**：所有外部 JS 必须 `defer`（现有 3 个全部 defer），禁止阻塞渲染。
2. **追踪**：WhatsApp 点击按 `a[href*="wa.me"]` 匹配记录 `whatsapp_click`；按钮形态变化不得改变 href。
3. **语言切换**：由 `lang.js` 管理，localStorage 键 `am-lang`；禁止绕过机制直接改 DOM 文本。
4. **同意管理**：`consent.js` 处理 Cookie 同意与追踪，禁止在同意前加载分析。
5. **无框架**：保持原生 JS，禁止引入库。

---

# 第六章 内容与诚信规范（强制）

1. **禁止编造**：不得编造客户案例、真实客户背书、认证、检测报告。
2. **品牌表述**：DJI/华为/美的等只能作为"产业带孕育的品牌"客观提及，不得写成 Anchormere 客户；案例页合规声明（NOT Anchormere client projects）因 `verify_seo` 强制保留，不得删除。
3. **B2B 定位**：面向海外采购商/品牌方/贸易商，代采/OEM/ODM/批量集采拼柜；文案主角是买家痛点，硬数字做证据。
4. **真实素材优先**：客户案例、产品页须基于业务方提供的真实素材；素材不足时如实标注，不得虚构。

---

# 第七章 SEO / GEO 规范（强制）

1. JSON-LD 结构化数据由脚本注入，页面 @type 与业务一致。
2. `sitemap.xml` 由 `build_sitemap.py` 生成，禁止手工编辑；娱乐新闻隔离页（noindex）不进 sitemap。
3. `robots.txt` 放行 GPTBot/ClaudeBot/PerplexityBot 等 AI 爬虫（GEO 早期优势）。
4. `llms.txt` 保持更新，供 AI 检索引用。
5. 页面 title/description/H1 唯一且不重复；内链使用相对路径。

---

# 第八章 部署与缓存规范（强制）

1. push 到 main → Cloudflare Pages 自动部署，禁止手动上传覆盖。
2. CDN 缓存可能有边缘节点暂态不一致：用 cache-bust 查询参数复验，多次探测确认，禁止据此误判部署失败。
3. 部署后须线上复验：核心页面 200、关键文案/CSS 生效、图片可达。
4. 复验截图存 `anchormere-audit/assets/`，交付记录同步更新。

---

# 第九章 维护流程（强制）

## 9.1 每次维护的标准动作

1. **读规范**：本文件 + 配套两份文档。
2. **走工作流**：`workarea.py plan → apply → verify`。
3. **跑三闸门**：SEO / 响应式 / 对比度全绿。
4. **截图复验**：涉及 UI 改动须桌面 + 移动 + 中英多端截图。
5. **提交推送**：验证全绿方可提交；推送失败按第八章诊断。
6. **写交付记录**：`anchormere-audit/上线交付记录.md` 追加本轮记录（改动/验证/提交号）。

## 9.2 约定变更流程

任何色值、字号、断点、结构、组件约定的变更：
1. 先改本规范对应章节 + 升版本号 + 写变更日志；
2. 同步代码与配套文档；
3. 跑全量验证；
4. 更新 `module_state.json` 基线（`workarea.py init`）。

## 9.3 禁止事项（红线）

- ❌ 不读规范就动手
- ❌ 硬编码 HEX / 新造字号 / 新造断点
- ❌ 手写导航 / 绕过双语 data-zh
- ❌ 编造案例 / 虚假背书
- ❌ 闸门不绿仍提交
- ❌ token 写入仓库
- ❌ 擅自更换技术栈

---

# 第十章 变更日志

| 版本 | 日期 | 变更 |
|---|---|---|
| v1.1 | 2026-12-05 | 新增辅助字号令牌 7 个、间距令牌 10 个、圆角令牌 5 个（4.3/4.4 节），为 P1 令牌化整改提供依据；迁移须视觉等价。 |
| v1.0 | 2026-12-04 | 首次成文：技术路线、构建验证、HTML/CSS/JS、内容诚信、SEO/GEO、部署缓存、维护流程，全部标注强制性；整合配色规范 v1.0 与 UI 规范 v1.0。 |

---

> **本规范是强制契约，不是建议。任何开发和维护行为都必须依据它执行。**
