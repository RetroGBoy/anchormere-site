# Anchormere 网站结构与视觉规范 · 维护必读契约

**版本**：v1.0　｜　**约定日期**：2026-12-04　｜　**状态**：强制生效
**适用范围**：Anchormere 全站（218 页静态站，GitHub + Cloudflare Pages）
**配套文档**：`网站配色规范-色号约定.md`（v1.0，色号唯一事实源）——本文件引用其色值，不重复定义

---

## ⚠️ 第 0 条：强制维护流程（最高优先级）

> **任何修改、修理、新增页面、调整样式之前，必须先完整阅读本文件与配套色号约定，逐条对照后再动手。**

维护前检查清单（每次必过，不得跳过）：

- [ ] **读本文件** `网站结构与视觉规范-维护必读.md` + `网站配色规范-色号约定.md`
- [ ] 改动涉及颜色 → 只用色号约定中的令牌，**禁止硬编码 HEX**、禁止引入近似色
- [ ] 改动涉及字号/字体 → 只用本文件约定的字号阶梯与字体栈，**禁止新建像素值**
- [ ] 改动涉及布局 → 遵守容器/网格/断点约定，**不新造断点**
- [ ] 新增组件 → 复用现有 `.card` / `.grid` / `.btn-*` 类，不另起一套
- [ ] 改完跑验证闸门：`verify_seo --gate`、`verify_responsive`、`verify_contrast` 全绿
- [ ] 改动若需变更本规范任何约定 → **先改本文件并升版本号**，再改代码，禁止"代码先改、文档后补"

**违反后果**：风格漂移、字体颜色不统一——这是本规范要根除的问题。

---

## 一、结构框架约定

### 1.1 页面骨架（全站统一，不得增减层级）

```
<body>
  <div class="topbar">…</div>          ← 吸顶信任条（首页/全站）
  <nav class="mainnav">                ← 主导航
    <div class="container">
      <div class="brand">Anchormere</div>
      <a class="nav">…</a> ×5
      <details class="nav-more">…</details>   ← More 折叠菜单
      <a class="nav btn-quote">Request a Quote</a>
    </div>
  </nav>
  <header class="hero">                ← 仅首页有；内页用 .page-banner
    <div class="container">…</div>
  </header>
  <section class="l1|l2">              ← 内容区块，交替底色
    <div class="container">…</div>
  </section>
  …
  <footer>
    <div class="container">…</div>
  </footer>
</body>
```

**规则**：
- 所有内容必须包在 `.container` 内，不允许裸放。
- 区块只用 `.l1`（页面底 `--bg`）与 `.l2`（交替底 `--surface`）两种，交替出现。
- 首页首屏用 `header.hero`；内页用 `.page-banner`，不得混用。
- 导航结构由 `scripts/nav_source.json` + `inject_nav.py` 统一注入，**不手写导航**。

### 1.2 容器与网格

| 项 | 约定值 | 令牌/类 |
|---|---|---|
| 容器最大宽 | 1200px | `--container:1200px`，`.container{width:100%;max-width:var(--container);margin:0 auto;padding:0 16px}` |
| 三栏网格 | `repeat(3,1fr)` | `.grid.grid-3`，gap **16px** |
| 两栏网格 | `repeat(2,1fr)` | `.grid.grid-2`，gap **16px** |
| 五步流程 | `repeat(5,1fr)` | `.steps`，gap **12px** |
| 页脚四栏 | `repeat(4,1fr)` | `footer .cols`，gap **20px** |
| 表单两栏 | `1fr 1fr` | `.form-grid`，gap **14px** |

**规则**：网格 gap 只用 12/14/16/20px 四个值，不新造。

### 1.3 断点约定（唯一断点集合）

| 断点 | 用途 | 关键行为 |
|---|---|---|
| `max-width:1024px` | 平板横 | 导航变化 |
| `max-width:900px` | 平板 | 局部布局 |
| `max-width:760px` | **主移动断点** | `.grid-3/.grid-2/.steps/footer .cols` 折叠为 1 栏（页脚 2 栏），导航适配 |
| `max-width:600px` | 小屏 | 信任条字号 12px |
| `max-width:480px` | 手机 | 主导航单行横滑、语言切换内联、WhatsApp 圆形图标 |

**规则**：只允许以上 5 个断点，禁止新增（第十轮已删除 5 个零引用的 `--bp-*` 死变量，断点直接写在 `@media` 中）。

---

## 二、字体排印约定（字底 / 字号 / 字重 / 行高）

### 2.1 字体栈（字底）—— 全站唯一

```css
font-family:-apple-system,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;
```

**规则**：`（1）` 全站仅此一套系统字体栈，不引入第三方字体、不加载 webfont（零渲染阻塞是关键优势）；`（2）` 中文/英文共用，`PingFang SC` 覆盖中文，`Segoe UI` 覆盖英文；`（3）` 禁止 `font-family:inherit` 之外的第二套字体声明。

### 2.2 字号阶梯（唯一标准）

| 层级 | 令牌 | clamp 值 | 用途 |
|---|---|---|---|
| H1 | `--fs-h1` | `clamp(28px,5vw,44px)` | 页面主标题；首页 hero 另有 `.hero h1` 专用放大 |
| H2 | `--fs-h2` | `clamp(22px,3.5vw,30px)` | 区块标题 |
| H3 | `--fs-h3` | `clamp(18px,2.5vw,22px)` | 卡片标题 |
| 正文 | `--fs-body` | `16px` | 正文（iOS 输入框亦须 ≥16px，防聚焦缩放） |
| 小字 | `--fs-small` | `14px` | 辅助文字 |
| 行高 | `--lh-body` | `1.65` | 正文行高 |

**⚠️ 已知的碎片化现状（P1 重构待清理，不得再新增）**：当前代码存在多处互相覆盖的硬编码字号——`h1` 同时有 `var(--fs-h1)`、`34px`、`28px`；`h2` 同时有 `var(--fs-h2)`、`24px`、`21px`、`27px`；全站 font-size 实测 41 种值（13/13.5/14/14.5/15/15.5px 像素漂移）。**维护时只允许用上表令牌，遇到旧硬编码值不得参照复制。**

### 2.3 字重与行高

| 项 | 约定值 | 用途 |
|---|---|---|
| font-weight | **800** | H1 / 关键数据 / 强调 |
| font-weight | **700** | H2 / H3 / 按钮 / eyebrow |
| font-weight | **600** | banner 提示文字 |
| font-weight | **400** | 正文默认 |
| line-height | **1.65**（`--lh-body`） | 正文 |
| line-height | **1.06–1.2** | 标题（越大的标题越紧） |
| letter-spacing | eyebrow **2px**；标题负值（-1 至 -2px） | 仅此两处，不滥用 |

**规则**：字重只用 400/600/700/800 四档，不引入 500/650 等中间值。

---

## 三、颜色搭配约定

**完整色号表见配套文档 `网站配色规范-色号约定.md`（v1.0，唯一事实源）。** 本文件只约定搭配规则，不重复定义色值。

### 3.1 底色搭配

- 页面底 `--bg #F7F9FB` ↔ 交替底 `--surface #EDF1F5` —— `.l1`/`.l2` 交替，形成呼吸节奏
- 卡片底 `--surface` 或 `--white #FFFFFF`；深底 `--ink #16283C`
- 深底上的文字一律 `--on-dark`（bg）/ `--on-dark2`（surface），不写死浅色

### 3.2 文字层级

- 主文字 `--ink`、次文字 `--slate`、eyebrow/深底次层 `--ink-soft`
- 层级由**明度阶梯**承担（ink 0.020 → slate 0.142），不靠换色相

### 3.3 强调色使用

- 唯一强调色 `--accent #C4401F`，仅 CTA 按钮、关键数据、链接强调
- 屏幕占比 <5%；hover 用 `--accent-hover`
- **禁止**：把火红用于正文、大面积背景、装饰线；禁止引入第二个暖色（黄铜/暖米已退场）

### 3.4 状态色成套

- 错误提示三件套：`--error-bg`（底）/ `--error`（边框）/ `--error-ink`（文字），成套使用
- 成功：`--success`；禁止自造近似红/绿

---

## 四、组件复用约定

| 组件 | 类名 | 规则 |
|---|---|---|
| 主按钮 | `.btn-primary` | accent 底 + cta-fg 字，唯一强调按钮 |
| 报价按钮 | `.btn-quote` | 导航内 CTA，13.5px |
| 次按钮 | `.btn-ghost` / `.btn-link` | 中性，不抢主按钮 |
| 卡片 | `.card` | 全站 1180 处复用，不另造卡片类 |
| 标签 | `.card-label` | 12px 大写，accent 色 |
| 语言切换 | `.lang-switch` | 由 lang.js 注入，不手写 |

---

## 五、规范维护记录

| 版本 | 日期 | 变更 |
|---|---|---|
| v1.0 | 2026-12-04 | 首次成文：结构框架、字体栈、字号阶梯、字重行高、断点、组件复用 + 强制维护流程。整合配色规范 v1.0 作为色号事实源。 |

---

> **最后一句**：这份文档存在的唯一目的，是让任何人（包括 AI）在动手前知道自己该遵守什么。**先读，再改，改完对照验证。**
