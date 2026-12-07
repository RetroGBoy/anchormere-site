# Anchormere 网站开发与维护技术规范（强制）

**版本**：v1.4.2　｜　**生效日期**：2026-12-07　｜　**效力**：**强制性**——全站所有开发、修改、维护、新增内容均须遵守
**地位**：本文件是 Anchormere 网站的**最高技术契约**。与既往任何口头约定、旧文档冲突时，以本文件为准。
**配套**：`COLOR-TOKENS.md`（色值唯一事实源）、`scripts/theme.json`（网站主题唯一事实源）、`scripts/org_entity.json`（Organization 唯一源）、`scripts/device_meta.json`（硬件参数唯一事实源）、`scripts/nav_source.json`（导航唯一源）、`scripts/verify_theme.py`（主题闸门）、`scripts/verify_device.py`（硬件闸门）、`scripts/verify_copy.py`（内容垂直化闸门）、`scripts/verify_responsive.py`（多形态实测）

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

- [ ] 已完整阅读本规范 + `COLOR-TOKENS.md` + `scripts/theme.json` + `scripts/device_meta.json`
- [ ] 网站主题表述只从 `scripts/theme.json` 派生，禁止手写改 title/description/slogan
- [ ] 颜色只用色号令牌，禁止硬编码 HEX / 近似色
- [ ] 字号只用字号阶梯令牌，禁止新造像素值
- [ ] 布局只用约定断点与网格，禁止新造断点
- [ ] 硬件参数只从 `scripts/device_meta.json` 派生，由 `inject_device_meta.py` 注入，禁止手写
- [ ] 导航只从 `scripts/nav_source.json` 派生，服务优先（代采/OEM/ODM/集采拼柜），品类入 More
- [ ] 新增文案聚焦核心业务，含业务定位锚，禁用业绩暗示 / 品类当主业 / 促销语气
- [ ] 新增内容复用现有组件类，不另起一套
- [ ] 改完跑六闸门（主题 / 内容 / 硬件 / SEO / 响应式 / 对比度）全绿
- [ ] 约定如需变更，已先改本文件并升版本

## 0.3 模型无关执行契约（换模型 / 换开发者必须遵守）

本规范刻意写成**不依赖任何历史对话、不依赖特定模型记忆**的强制契约。任何新模型或开发者接手时，唯一合法工作路径：

1. **先读文档**：本文件全文 + `COLOR-TOKENS.md` + `scripts/theme.json` + `scripts/device_meta.json`。不读就动手属违规。
2. **只认脚本产物**：主题表述、导航、色值、硬件 meta、双语、分析、sitemap 均由脚本生成；禁止手写覆盖脚本产物。
3. **先改事实源，后改代码**：
   - 网站主题 → 改 `theme.json` + `org_entity.json` + §0.4 表 → 跑 `inject_theme.py` → 跑 `verify_theme.py`；
   - 硬件参数 → 改 `device_meta.json` 与 §4.6 表 → 跑 `inject_device_meta.py` → 跑 `verify_device.py`；
   - 色值 → 改 `COLOR-TOKENS.md` → 改 `:root` → 跑对比度闸门；
   - 断点 / 组件 / 结构 → 先升本规范版本，再改代码。
4. **六闸门全绿才算完成**：`verify_theme.py`（5 项）、`verify_copy.py`（4 项）、`verify_device.py`（22 项）、`verify_seo.py --gate`（54/0/0）、`verify_responsive.py`（208/208）、`verify_contrast.py`（全 PASS）。任一红不得提交。
5. **实测优先于记忆**：任何“应该没问题”的判断必须跑脚本证明；闸门输出是唯一验收依据。
6. **无变更不落盘**：生成器统一走 `io_util.write_final`，字节相同不写盘；禁止绕过。
7. **回滚有路**：`inject_device_meta.py --rollback` 可字节级还原硬件 meta；其他生成器按各自 `--rollback` 执行。

> 换模型的判定标准不是“它懂不懂设计”，而是**六闸门是否全绿、diff 是否符合本规范**。做到这一点，即模型无关。

## 0.4 网站主题唯一定义（v1.4）

**网站主题是最高层定位，一切对外表述必须由它派生，禁止各自措辞。**

| 项 | 值（唯一事实源 `scripts/theme.json`） |
|---|---|
| 中文主题 | **中国供应链专业服务商** |
| 英文主题 | **Your China Supply Chain Partner** |
| 业务范围 | 代采寻源 Sourcing · OEM 代工 · ODM 开发 · 批量采购 · 多 SKU 集采拼柜 Consolidation |
| 首页 title | Anchormere \| Your China Supply Chain Partner — GBA OEM |
| Organization slogan | Your China supply chain partner in the Greater Bay Area |
| 保留业务词 | China sourcing partner、GBA OEM（SEO 排名资产，不得删除） |
| 可见主题锚 | 门面页 + 长尾页 hero eyebrow 首行（主题必须让买家在正文第一眼看到，不只是 title/结构化数据） |

**派生规则**：
1. 改主题 → 先改 `theme.json` 与 `org_entity.json` → 跑 `inject_theme.py`（title/desc/OG + Organization）与 `inject_theme_anchor.py`（可见 eyebrow 锚）→ 跑 `verify_theme.py`；
2. 首页 title / title-zh / description / desc-zh / OG / Twitter、全站 Organization JSON-LD、门面页与长尾页 eyebrow 锚均为**脚本产物**，禁止逐页手写；
3. 中文主题通过 `data-zh` 与 title-zh/desc-zh 落地，不新增独立中文 URL（见 SEO 闸门语言权威规则）；
4. 主题升级不得删除 `China sourcing partner` 与 `GBA OEM` 两个核心业务词；
5. 长尾 eyebrow 锚同时写入生成器 `longtail.py`（从 theme.json 派生），重跑生成器不回退；简报页 / 法律页 / 产品线页 eyebrow 语义为区块名，豁免主题锚。
6. **CI 兜底（v1.4.2）**：`news-auto.yml` normalize 链条固定包含 `inject_device_meta.py` 与 `inject_theme_anchor.py`（两者幂等、双保险）。任何生成器（含 `knowledge_digest.py`）产出的新页，即使自身未派生主题锚/硬件 meta，也在 CI 中被兜底补齐；`inject_theme_anchor.py` 含知识页 eyebrow「Knowledge · 分类」通用规则，已含锚则跳过不叠加。禁止从 CI 链条删除这两个注入器。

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
│   ├── device_meta.json    硬件参数唯一事实源（head 元信息，v1.2）
│   ├── verify_*.py         四个验证闸门（含 verify_device.py 硬件闸门）
│   ├── inject_device_meta.py  硬件 meta 注入器（幂等/可回滚，v1.2）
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
| `news-auto.yml` | cron `0 1 * * *` | 每日业务知识生成 + normalize + device-meta/theme-anchor/nav/lang/domain 注入（幂等，v1.4.2 补前两项兜底） |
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

## 2.2 六验证闸门（全部必过）

| 闸门 | 命令 | 基线（必须达到） |
|---|---|---|
| 网站主题 | `python3 scripts/verify_theme.py` | PASS=5 / FAIL=0（主题派生一致 + 首页对齐 + 中文主题 + 保留词） |
| 内容垂直化 | `python3 scripts/verify_copy.py` | PASS=4 / FAIL=0（导航服务优先 + 定位锚 + 禁用措辞 + 服务页） |
| 硬件适配 | `python3 scripts/verify_device.py` | PASS=22 / FAIL=0（218 页 head + CSS 硬件规则） |
| SEO | `python3 scripts/verify_seo.py --gate` | PASS=54 / WARN=0 / FAIL=0（已内含硬件参数最小闭环） |
| 响应式 | `python3 scripts/verify_responsive.py`（全量）/ `--quick` | 全量 208/208；quick 32/32 |
| 对比度 | `python3 scripts/verify_contrast.py` | 全 PASS（WCAG AA） |

> 硬件闸门为静态零依赖检查，换模型 / CI 均可直接跑；浏览器实测仍由 `verify_responsive.py` 承担，两者不可互相替代。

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

1. **导航**：由 `scripts/nav_source.json` + `inject_nav.py` 统一注入，禁止手写；v2.0 起一级导航为**核心业务服务优先**（Home + Sourcing/OEM/ODM/Consolidation + More 折叠品类 + CTA），品类页入 More 但保持真实入链。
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

## 4.6 硬件适配参数强制契约（v1.2 新增）

> **唯一事实源**：`scripts/device_meta.json`（head 元信息）与本节表格（CSS 规则）。
> **注入器**：`scripts/inject_device_meta.py`（幂等、可回滚、遵守 `WORKAREA_FILES` 范围闸门）。
> **闸门**：`scripts/verify_device.py`（22 项静态零依赖检查）。**禁止逐页手写 meta**。

### 4.6.1 head 元信息（218 页全站一致）

| 参数 | 固定值 | 作用 | 缺失后果 |
|---|---|---|---|
| `viewport` | `width=device-width, initial-scale=1.0` | 禁用桌面布局缩放，按设备宽度渲染 | 移动端按 980px 虚拟宽度渲染，字号虚小、按钮不可点 |
| `theme-color` | `#16283C`（= `--ink`） | 浏览器地址栏 / Android 任务栏与 sticky 顶栏同色 | 深顶栏与白地址栏割裂，品牌色断裂 |
| `format-detection` | `telephone=no, email=no, address=no` | 关闭 iOS 电话 / 邮箱 / 地址自动识别 | 邮箱、型号数字被误变蓝色电话链接，版式与 WhatsApp 追踪被破坏 |
| `color-scheme` | `light` | 锁定浅色，禁止系统深色模式反色 | 深色偏好下表单 / 滚动条被反色，违反唯一配色契约 |
| `apple-mobile-web-app-capable` | `yes` | 添加到主屏后全屏启动 | 顶屏残留 Safari 地址栏 |
| `apple-mobile-web-app-status-bar-style` | `default` | 浅色状态栏配浅色底 | 状态栏文字不可读 |
| `apple-mobile-web-app-title` | `Anchormere` | 主屏图标名称 | 显示被截断的页面 title |
| `mobile-web-app-capable` | `yes` | Android PWA 独立窗口启动 | 以浏览器标签打开，无独立任务 |

> `theme-color` 是全站唯一允许在 HTML 中出现字面量 HEX 的位置（浏览器不接受 `var()`）；其值必须等于 `--ink`，不得另造颜色。

### 4.6.2 CSS 硬件规则（`assets/style.css` 第 7 段，固定）

| 规则 | 固定值 | 作用 |
|---|---|---|
| `:root{color-scheme:light}` | 锁定浅色 | 阻止系统深色偏好篡改品牌配色 |
| `body{min-height:100vh;min-height:100dvh}` | 动态视口回退 | 移动地址栏收起时不露底、不跳动 |
| `.container` 左右 padding | `max(16px, env(safe-area-inset-left/right))` | 横屏刘海左右避让 |
| `.wa-float` bottom | `max(12px, env(safe-area-inset-bottom))` | 底部手势条避让（用 `body .wa-float` 提高特异性，防首页样式覆盖） |
| 交互控件 `touch-action` | `manipulation` | 消除 300ms 点击延迟，保留横向滑动 |
| 交互控件 `-webkit-tap-highlight-color` | `transparent` | 去掉蓝色点击方块（与火红强调色冲突） |
| `@media(pointer:coarse)` | 已实现 | 按**交互能力**而非仅宽度保证 44px 命中（iPad / 横屏 / 触屏笔记本） |
| `@media(hover:hover) and (pointer:fine)` | 仅真鼠标保留 hover 效果 | 防止触屏点击后 hover 态粘滞 |
| `@media(orientation:landscape) and (max-height:500px)` | 压缩 section / hero 留白 | 手机横屏矮屏首屏不被挤爆 |
| `@media(prefers-reduced-motion:reduce)` | 已实现 | 尊重前庭障碍用户的减少动效偏好 |

### 4.6.3 多形态验收矩阵

| 形态 | 代表视口 / 设备 | 必过检查 |
|---|---|---|
| 小屏手机竖屏 | 320×640、375×812、iPhone SE DPR2 | 无横向滚动、触控 ≥44、主 CTA 在首屏内 |
| 大屏手机竖屏 | 414×896、Pixel 8 412 DPR2.6、393 DPR3 | 输入 ≥16px、图片全加载 |
| 手机横屏 | 852×393、915×412 | 横屏压缩规则生效、无溢出 |
| 平板竖 / 横 | 768×1024、834×1112、1194×834 | 导航回流、More 面板不越界 |
| 桌面 | 1024×768、1280×800、1440×900、1920×1080 | 导航 `top:38px`、hover 生效 |
| 触屏笔记本 | `pointer:coarse` + 宽视口 | 44px 命中、无粘滞 hover |
| 系统深色偏好 | `color_scheme=dark` | 页面仍为浅色品牌配色 |
| 减少动效 | `reduced_motion=reduce` | 所有 transition / animation 关闭 |
| 200% 缩放等效 | 640×800 | 内容不丢失 |
| PWA 添加到主屏 | iOS / Android | 全屏启动、状态栏可读、图标名 `Anchormere` |

### 4.6.4 变更流程（强制）

1. 改 `scripts/device_meta.json` + 更新本节表格 + 升本规范版本；
2. 跑 `python3 scripts/inject_device_meta.py`（幂等刷新 218 页）；
3. 跑 `python3 scripts/verify_device.py`，须 PASS=22 / FAIL=0；
4. 再跑 SEO / 响应式 / 对比度三个闸门，连同硬件闸门共四个，全部全绿方可提交；
5. 回滚：`python3 scripts/inject_device_meta.py --rollback`（字节级还原）。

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

## 6.1 核心业务定义（唯一事实源，v1.3）

**核心业务 = 面向海外采购商 / 品牌商 / 贸易商的：代采寻源（Sourcing）· OEM 代工 · ODM 开发 · 批量采购 · 多 SKU 集采拼柜（Consolidation）。**

> 核心业务是**做什么**，网站主题（§0.4「中国供应链专业服务商 / Your China Supply Chain Partner」）是**我们是谁**。主题统摄核心业务，一切对外表述由主题事实源派生。

- 交付形态：一名具名工程师端到端负责，从寻源、报价、签样、生产、质检到拼柜出运。
- 硬数字证据：48h 书面报价、500 pcs MOQ、9 座产业带城市、1:1 具名工程师。
- 文案主角：买家痛点与可核验做法；品类是交付对象，**服务与责任**才是主体。

## 6.2 导航服务优先（全站强制）

- 一级导航由 `scripts/nav_source.json`（v2.0 起）定义：**Home + 四项核心业务服务（Sourcing / OEM / ODM / Consolidation）+ More + CTA**。
- 品类页一律入 More，保持真实 `<a href>` 入链——关键词覆盖与孤儿页检测零损失。
- **禁止**把品类页放回一级、禁止手写导航、禁止绕过 `inject_nav.py`。
- 生成器（longtail / briefings / news）内嵌旧导航属历史包袱，**CI 的 Normalize 阶段由 `inject_nav.py` 全站兜底**；任何本地直接跑生成器的场景，必须随后手动跑一次 `inject_nav.py`。

## 6.3 全站文案垂直化规则

| 规则 | 要求 |
|---|---|
| 业务定位锚 | 每个核心静态页须含至少一个定位词（one engineer / accountable / sourcing partner / named engineer / 代采 / 集采 / 联合制造 / 端到端） |
| 首屏聚焦 | hero / H1 / lead 须指向核心业务服务或买家痛点，不得把单一品类当主业 |
| 禁用措辞 | ❌ 业绩暗示（category best-seller / #1 manufacturer）、❌ 品类当主业（we lead in data-center hardware）、❌ 促销语气（shop now / 下单立减）、❌ 未经证实的"世界领先" |
| 转化钩子 | 服务页 / 长尾页保留 48h quote / 500 MOQ 钩子，与核心业务一致 |
| 长尾页 | 品类关键词覆盖照常（SEO 资产），但须挂回核心业务定位与 CTA，不做成孤立产品目录 |

> 新闻页（142 页，scheduled 自动生成）属外部资讯聚合，非业务介绍文案，不纳入定位锚检查；其原文权威性与来源锁定见 4h。

## 6.4 内容垂直化闸门（`scripts/verify_copy.py`，v1.3 新增）

四项全站静态不变量，换模型 / CI 均可零依赖自检：
1. **导航服务优先**：218 页 NAV 块均含四项核心业务 href；
2. **定位锚覆盖**：核心静态页（排除 legal/404/编辑标准页）均含业务定位词；
3. **禁用措辞清零**：业绩暗示 / 品类当主业 / 促销语气全站 0 命中；
4. **服务页可达**：四类服务落点文件存在。

基线：PASS=4 / FAIL=0。失败时改 `nav_source.json` 或页面文案后，跑 `inject_nav.py` 重注入再复验。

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

1. **读规范**：本文件 + `COLOR-TOKENS.md` + `scripts/theme.json` + `scripts/device_meta.json` + `scripts/nav_source.json`。
2. **走工作流**：`workarea.py plan → apply → verify`。
3. **跑六闸门**：主题 / 内容 / 硬件 / SEO / 响应式 / 对比度全绿。
4. **截图复验**：涉及 UI 改动须桌面 + 移动 + 中英多端截图。
5. **提交推送**：验证全绿方可提交；推送失败按第八章诊断。
6. **写交付记录**：`anchormere-audit/上线交付记录.md` 追加本轮记录（改动/验证/提交号）。

## 9.2 约定变更流程

任何色值、字号、断点、结构、组件约定的变更：
1. 先改本规范对应章节 + 升版本号 + 写变更日志；
2. 同步代码与配套文档；主题变更须先改 `scripts/theme.json` + `org_entity.json` 并跑 `inject_theme.py`；硬件参数还须先改 `scripts/device_meta.json` 并跑 `inject_device_meta.py`；导航变更须改 `scripts/nav_source.json` 并跑 `inject_nav.py`；
3. 跑六闸门全量验证；
4. 更新 `module_state.json` 基线（`workarea.py init`）。

## 9.3 禁止事项（红线）

- ❌ 不读规范就动手
- ❌ 硬编码 HEX / 新造字号 / 新造断点
- ❌ 逐页手写主题表述 / 绕过 `inject_theme.py` 与 `theme.json`
- ❌ 删除核心业务保留词 China sourcing partner / GBA OEM
- ❌ 手写导航 / 绕过双语 data-zh
- ❌ 逐页手写硬件 meta / 绕过 `inject_device_meta.py`
- ❌ 品类页放回一级导航 / 文案偏离核心业务 / 业绩暗示或促销语气
- ❌ 编造案例 / 虚假背书
- ❌ 闸门不绿仍提交
- ❌ token 写入仓库
- ❌ 擅自更换技术栈

---

# 第十章 变更日志

| 版本 | 日期 | 变更 |
|---|---|---|
| v1.4.2 | 2026-12-07 | 知识板块全站统一后加固 CI 兜底：`news-auto.yml` normalize 链条新增 `inject_device_meta.py` + `inject_theme_anchor.py`（幂等双保险），杜绝生成器绕过契约导致每日重跑永久回退；`inject_theme_anchor.py` 新增知识页 eyebrow「Knowledge · 分类」通用规则（已含锚跳过、幂等不叠加）；`knowledge_digest.py` 的 head/eyebrow 改从 device_meta.json/theme.json 派生。§0.4 派生规则 6、§1.3 工作流表同步。六闸门仍全绿。 |
| v1.4.1 | 2026-12-05 | 全盘审验后新增「可见主题锚」：主题此前只在 title/结构化数据，买家长文看不到；新增 `inject_theme_anchor.py` 把主题锚落到门面页 + 44 长尾页 hero eyebrow（54/54 覆盖），`longtail.py` 模板从 theme.json 派生防重跑回退；`verify_theme.py` 增至 6 项含可见锚覆盖检查；简报/法律/产品线页豁免。 |
| v1.4 | 2026-12-05 | 新增 §0.4「网站主题唯一定义」：中文主题「中国供应链专业服务商」/ 英文「Your China Supply Chain Partner」为最高层定位；新增 `theme.json` 主题唯一事实源 + `inject_theme.py` 幂等注入器 + `verify_theme.py` 主题闸门（5 项）；全站 217 页 Organization 主题对齐、首页 title/desc/OG/Twitter 8 项对齐；保留核心业务词；闸门体系升为六闸门；0.2/0.3/2.2/9.x 与红线同步。 |
| v1.3 | 2026-12-05 | 新增第六章 6.1–6.4「全站内容垂直化强制契约」：核心业务唯一定义、导航服务优先、全站文案垂直规则、禁用措辞、定位锚；新增 `verify_copy.py` 闸门（4 项）并纳入五闸门；0.2 清单与 2.2 闸门表更新为五闸门。全站导航 v2.0 已注入 218 页。 |
| v1.2.1 | 2026-12-05 | 第三章导航规则更新为 v2.0 服务优先（代采/OEM/ODM/集采拼柜一级，品类入 More），对应 `nav_source.json` v2.0 全站注入。 |
| v1.2 | 2026-12-05 | 新增 §0.3 模型无关执行契约（换模型/换开发者照跑）；新增 §4.6 硬件适配参数强制契约（head 元信息 + CSS 硬件规则 + 多形态验收矩阵）；四闸门新增 `verify_device.py`（22 项）；新增 `device_meta.json` 唯一事实源与 `inject_device_meta.py` 幂等注入器；SEO 闸门 4i 内含硬件参数最小闭环。218 页全站注入，四闸门全绿。 |
| v1.1 | 2026-12-05 | 新增辅助字号令牌 7 个、间距令牌 10 个、圆角令牌 5 个（4.3/4.4 节），为 P1 令牌化整改提供依据；迁移须视觉等价。 |
| v1.0 | 2026-12-04 | 首次成文：技术路线、构建验证、HTML/CSS/JS、内容诚信、SEO/GEO、部署缓存、维护流程，全部标注强制性；整合配色规范 v1.0 与 UI 规范 v1.0。 |

---

> **本规范是强制契约，不是建议。任何开发和维护行为都必须依据它执行。**
