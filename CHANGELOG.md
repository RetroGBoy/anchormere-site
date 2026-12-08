## 2026-12-08｜独立CTA触控区≥44px + 更新作业强制流程
- 需求：实测发现独立行动链接（首页服务卡 .src / 首屏 .btn-link / news 卡片「阅读全文」/ 页脚 social-domain）在触屏下高度仅 16–24px，低于 WCAG 2.1 AA 2.5.8 建议的 44×44。
- assets/style.css：追加第 8 节`@media(pointer:coarse)`规则，仅对独立成块的 CTA 链接用 min-height:44px + inline-flex 扩命中区；正文行内链接依 2.5.8 豁免不动。纯命中区扩展，不改字号/颜色/文案/链接目标，零视觉回归。
- 修复前本地快照验证：48 个目标全≥44px、零横向溢出；修复后线上复测：首页/news/contact/capabilities/knowledge 共 50 个独立 CTA 全≥44px、零溢出。
- WORKFLOW.md：新增第 16 节「更新作业强制流程：拉取→修改→上传→验证」——因本地工作区长期停留在旧 commit（d28b904）而线上已多次更新，导致基于旧快照误判。明确每次更新必须先取远端最新 SHA/blob、只在远端版本上改、Git Data API 单 commit（base_tree）上传、CI+线上+行为三确认。
- 红线核验：未动 GA4/Consent/tracking、CTA 文案与路径、表单、导航、sitemap、Gmail、protected 文件；触控规则仅在 pointer:coarse 生效，桌面端无变化。
- CI：gate success / Cloudflare Pages success。

VERIFY: assets/style.css WORKFLOW.md

## 2026-12-07｜新闻板块转型业务知识板块（每日轮转，4 大类 40 条）
- 需求：News 页改为核心业务知识/常识经验板块，更有利于 SEO；选题=采购流程与避坑 / 质量与检验 / 贸易合规与单证 / 产业带与供应链；机制=每日轮转业务知识。
- 新增 scripts/knowledge_base.json：4 类 × 10 条 = 40 条业务知识，中英双语 + 要点 + 专业术语 + buyer tip + 内链；仅基于真实能力与公开标准，零编造。
- 新增 scripts/knowledge_digest.py：从知识库产出 40 个稳定 URL 知识页 knowledge-{id}.html；每日按 toordinal()%40 轮换 /news 首页今日焦点；幂等写盘。
- news.html：改造为业务知识板块首页（今日知识焦点 + 4 类 40 条卡片）；原科技新闻索引被取代。
- .github/workflows/news-auto.yml：Generate 步骤 news_digest.py → knowledge_digest.py；commit message 改 daily business knowledge。
- scripts/news_theme.py：新增 NEWS_RETIRED=True，is_off_theme 一律 True → 全部 news-20 页 sitemap 排除 + govern 注入 noindex（存量 URL 保留，避免 404）。False 可回滚。
- scripts/nav_source.json：/news 标签 News/资讯动态 → Knowledge/业务知识（防 inject_nav 兜底覆盖）。
- WORKFLOW.md 新增 15.8 业务知识板块规范。
- 红线核验：自曝词=0；Product/Offer schema=0；JSON-LD 40页×4块+首页2块全有效；顶层 Organization 与 org_entity.json 完全一致（1个）；consent.js/lang.js/CTA/WhatsApp/footer 全保留。
- 未动：GA4/Consent/tracking、CTA 路径与文案、询盘表单、其他页面、sitemap 生成逻辑（仅靠 news_theme 规则排除）、Gmail。

VERIFY: scripts/knowledge_base.json scripts/knowledge_digest.py .github/workflows/news-auto.yml scripts/news_theme.py scripts/nav_source.json news.html WORKFLOW.md knowledge-sourcing-01.html knowledge-sourcing-02.html knowledge-sourcing-03.html knowledge-sourcing-04.html knowledge-sourcing-05.html knowledge-sourcing-06.html knowledge-sourcing-07.html knowledge-sourcing-08.html knowledge-sourcing-09.html knowledge-sourcing-10.html knowledge-quality-01.html knowledge-quality-02.html knowledge-quality-03.html knowledge-quality-04.html knowledge-quality-05.html knowledge-quality-06.html knowledge-quality-07.html knowledge-quality-08.html knowledge-quality-09.html knowledge-quality-10.html knowledge-trade-01.html knowledge-trade-02.html knowledge-trade-03.html knowledge-trade-04.html knowledge-trade-05.html knowledge-trade-06.html knowledge-trade-07.html knowledge-trade-08.html knowledge-trade-09.html knowledge-trade-10.html knowledge-clusters-01.html knowledge-clusters-02.html knowledge-clusters-03.html knowledge-clusters-04.html knowledge-clusters-05.html knowledge-clusters-06.html knowledge-clusters-07.html knowledge-clusters-08.html knowledge-clusters-09.html knowledge-clusters-10.html

## 2026-12-05｜开发说明新增第15节：专业性内容的技术规范
- 用户要求：凡涉及技术型/专业型的内容改动，都抽象成规则纳入开发说明，供换模型/换会话照章执行。
- WORKFLOW.md：新增「15. 专业性内容的技术规范」，7 个子节——15.1 专业术语中英对照表（强制）、15.2 无案例的能力证据叙事规范（禁自曝）、15.3 身份层建设规范（禁编造人名/人数/案例）、15.4 内容来源边界（防混入其他品牌数据）、15.5 社媒内容规范、15.6 专业型改动落地检查表、15.7 部署与真相源重申。
- 沉淀来源：本轮专业术语升级、交付物证据模块、身份层工程团队、社媒方案等技术型改动的经验教训。
- 未动：任何站点页面/样式/脚本；仅开发说明文档。未碰 protected 文件、tracking、CTA、表单。

VERIFY: WORKFLOW.md

## 2026-12-05｜身份层：工程团队专业背景模块（AppArt 资料提炼）
- 需求：补齐专业性 L2 身份层；依据用户授权的真实团队信息，从 AppArt/资料库提炼并专门呈现。
- 真实内容（用户提供）：SMT 工程师、PCBA 设计研发、塑胶壳与 CNC 结构件专业团队，本领域均 15 年以上工作经验。
- about.html：在 The team 与 The operator 之间新增「工程团队 / Engineering team」section——三条专业线卡片，各自 15+ 年本领域经验，配专业中英术语（stencil design / reflow profiling / AOI、schematic & stack-up / DFM / DFT、draft angle / sink-mark / CNC tolerance fit）；价值锚定报价前 DFM 评审，正向陈述。
- Organization schema：knowsAbout 补充 SMT process engineering / reflow profiling / AOI / PCBA design and R&D / DFM and DFT / plastic enclosure design / CNC structural machining 等工程领域身份信号。
- 红线核验：自曝词=0（未编造人名/人数/案例）；Product/Offer=0；JSON-LD 4 块全有效；标签平衡；consent.js/social-domains.js/CTA/WhatsApp 全部保留。
- 未动：GA4/Consent/tracking、CTA 路径与文案、询盘表单、导航、sitemap、新闻流程、Gmail、其他页面。
- 基于 GitHub 仓库真相源改动，未将 CF beacon 写回仓库。

VERIFY: about.html

## 2026-12-05｜专业术语与营销表达升级（承接交付物证据模块）
- 需求：涉及专业名词改用行业标准中英术语；提升内容营销水准。
- index.html：买家三问升级为「采购决策三问」——单点责任 (Single Point of Accountability)、质量保障 (Quality Assurance)、贸易合规 (Trade Compliance)；引入 Dedicated Project Engineer、Golden Sample、AQL (ISO 2859 / ANSI Z1.4 Level II 2.5)、IQC/FAI/IPQC/FQC、Incoterms 2020、Commercial Invoice / Packing List / B/L / Certificate of Origin。
- about.html：「运营能力」(Operational Capability)——行业纵深 (Industry Tenure)、产业带覆盖 (Cluster Coverage)、文件化质量体系 (Documented QMS)；补 NPI / DFM、Audit & Credential Verification。
- capabilities.html：「交付物矩阵」(Deliverable Matrix)——四条服务线配 Should-cost Analysis、Vendor Qualification File、DFM report、Golden Sample、FAI、Frozen Spec、Packing List / Commercial Invoice / CO；ISO 17025 第三方检测限定。
- china-sourcing-agent.html：「五道风险控制」(Five Risk Controls)——RFQ / Vendor Qualification / Production / QA & QC / Payment，补 Dual-sourcing、配置漂移、资金风险、设计 IP 保护。
- process.html：「流程、交付物、责任人与时效 (SLA)」——六阶段明确 Deliverable / Owner / SLA，统一 Dedicated Project Engineer、Incoterms 2020、IPQC/FQC 术语。
- quality.html：「一份检验报告的构成」(Anatomy of an Inspection Report)——九字段改用 QMS、ISO 2859 / ANSI Z1.4、IQC/FAI/IPQC/FQC、CR/MAJ/MIN、Concession、ISO 17025 术语。
- 红线核验：自曝词全站=0；Product/Offer schema=0；JSON-LD 全有效（3/4/4/7/2/2）；consent/CTA/WhatsApp 全部保留。
- 未动：GA4/Consent/tracking、CTA 路径与文案、询盘表单、导航、sitemap、新闻流程、Gmail；未编造任何客户/案例/费率/背书。
- 基于 GitHub 仓库真相源改动，未将 CF beacon 写回仓库。

VERIFY: index.html about.html capabilities.html china-sourcing-agent.html process.html quality.html

## 2026-12-05｜交付物证据模块：用能力内容承接采购决策（主题：中国供应链合作服务商）
- 需求：以正向能力内容支撑采购说服力，措辞不含任何自曝式表述。
- index.html：首屏新增「买家三问」（谁负责/质量怎么控/条款单证），每题给出对应交付物；auto-fit 响应式。
- about.html：新增 Service + ItemList schema；新增「能力档案：报价背后的能力看得见」（团队/网络/体系三卡 + 核验方式内链）。
- capabilities.html：新增 Service + ItemList schema；新增「每项能力对应您拿到手的东西」交付物清单表（四项服务 × 过程节点 × 交付物）。
- china-sourcing-agent.html：新增「采购代理靠什么保护您的订单」机制表（询价/准入/生产/质检/付款五环节）。
- process.html：新增「每一步的交付物、责任人与时效」表（6 步四列）。
- quality.html：新增「验货报告包含哪些字段」表（9 字段）。
- 红线核验：自曝词全站=0；Product/Offer schema=0；JSON-LD 全有效（3/4/4/7/2/2）；consent/CTA/WhatsApp 全部保留。
- 未动：GA4/Consent/tracking、CTA 路径与文案、询盘表单、导航、sitemap、新闻生成流程、Gmail。
- 基于 GitHub 仓库真相源改动（线上=仓库+CF 注入 beacon），未将 beacon 写回仓库。

VERIFY: index.html about.html capabilities.html china-sourcing-agent.html process.html quality.html

## 2026-12-03｜获取报价按钮字体色 纯白→米白（仅视觉微调）
- 需求：仅调整「获取报价」按钮字体颜色，其他内容不变。用户选定米白 #FFF4E5。
- 令牌：style.css :root 新增 --cta-fg:#FFF4E5（火红底 4.71:1，达 WCAG AA）。
- 引用：.btn-primary（页面 CTA，style.css + home-v2.css）、.btn-quote（导航按钮）的 color:#fff → var(--cta-fg)。
- 覆盖修复：导航按钮为 class="nav btn-quote"，原被 .mainnav a.nav{color:var(--ink)} 盖住（墨蓝 2.92:1），补 .mainnav a.btn-quote{color:var(--cta-fg)} 提升优先级后实测生效。
- 未动：表单 .submit 与 .btn-link 仍为白字；背景/边框/CTA 路径/tracking/结构一律未动。
- 验证：浏览器实测 Hero + 导航两处 CTA 均为 #FFF4E5 on #C4401F=4.71:1 ✅；contact submit 仍 #FFFFFF。

VERIFY: assets/style.css assets/home-v2.css index.html

## 2026-12-03｜按资料库《品牌美学与全终端UI执行规范》FINAL 全新重构 UI
- 依据：资料库 FINAL 终极执行版（四合一：美学哲学/行业标准/全分辨率UI/可执行文案），取代上一版《UI最佳配色方案》。核心：单一冷墨蓝色相阶梯(212°) + 唯一火红强调色(12°，面积<5%)，层级靠字重/字号/留白/明度，不靠颜色。
- 令牌体系重写：style.css :root 收敛为 9 令牌(--ink/--ink-soft/--slate/--line/--line-soft/--surface/--bg/--accent/--accent-hover)，新增断点(576/768/992/1200/1400)、容器1200px、字号clamp；彻底删除 brass/paper/warm-ink/绿。home-v2.css 不再重复声明色值。
- 令牌迁移：233 HTML + 7 生成器模板 var(--旧)→var(--新)（paper→bg/paper2→surface/brass*→ink-soft或bg/on-dark*→bg或surface/fire*→accent/warm-ink→accent/wa→accent）。禁词 grep(brass/paper令牌/warm-ink/25d366)=0；硬编码旧色(#C9A227/#EFEADD/#FFF4E5 等)全部清零。
- 全终端 UI 硬规范：触控 44px 起/主按钮 48px、信任条 flex-wrap 防溢出(≤480px 由横向滚动改为换行不裁切)、h1 clamp(手机≥28px)、图片响应式、安全区 env(safe-area-inset)、容器 padding 16/24px。6 档分辨率(375/390/414/744/820/1440)实测：横向溢出 0、信任条裁切 0、触控<44px 0、CTA 可见 3。
- consent.css：仅改视觉色(黄铜→火红 CTA、链接→浅底)，行为逻辑/合规文本/id/class 完全不动。
- CTA 统一：4 篇遗留新闻的 Get a quote → Request a Quote；Send inquiry/Quote this line/A accountable=0。
- 邮箱：按用户决定暂不替换(保持 Anchormere@gmail.com)，待提供真实企业邮箱后单独处理。
- 对比度：verify_contrast.py 重写为新令牌，10 组全 PASS(ink/bg 14.18 / ink-soft/bg 9.27 / slate/bg 5.18 / accent白字 5.12 / line 3.23 / 深底 surface/ink 13.19)。
- 核心目标不变：Product/Offer=0、tracking 核心页存在、CTA 路径与询盘表单未动、sitemap/新闻生成流程未动。

VERIFY: assets/style.css assets/home-v2.css assets/consent.css scripts/verify_contrast.py index.html contact.html

## 2026-12-03｜按资料库《UI最佳配色方案》落地全站 WCAG AA 配色
- 依据：资料库文档 v1.0（实时抓取 CSS 实测），目标全站 WCAG 2.1 AA 达标，不改 CTA/ tracking / 结构。
- 令牌层（style.css + home-v2.css）：:root 补齐 --fire-hover/--brass-text/--brass-lt/--line-strong/--wa/--success/--error；保留 --fire-deep 兼容别名（模板仍在用）。
- 三处覆盖：浅底 eyebrow → --brass-text（深底保持 --brass-lt）；表单 input/select/textarea 边框 → --line-strong；WhatsApp 浮窗 .wa-float #25D366 → --wa（文档写 .btn-whatsapp，本站实际类名为 .wa-float，按实际类名落地）。
- 内联黄铜文字（文档未覆盖但影响达标）：49 个内页「下一步」eyebrow + 88 处新闻卡片标签的 color:var(--brass) → var(--brass-text)；5 个生成器模板同步（build_cases/build_editorial/build_pcb_hub/longtail/news_digest），日更不回退。共 51 个 HTML / 137 处 + 5 模板。background/border 装饰用黄铜未动。
- 实测修正（重要）：文档给的 --brass-text #8F731C 在 paper 底实测仅 4.09:1、--line-strong #A6926A 在 paper 底仅 2.74:1，均不达标。以「达标」为准保持色相微调明度，改为 #816818（白 5.35 / paper 4.84）与 #99855B（白 3.58 / paper 3.24），留安全余量。
- 新增 scripts/verify_contrast.py（零依赖，14 组关键组合），全部 PASS。
- 核心目标不变：未动 GA4/Consent/tracking、CTA 文案与路径、schema、sitemap、新闻生成流程；仅前景色/边框色变量替换。

VERIFY: assets/style.css assets/home-v2.css scripts/verify_contrast.py scripts/build_cases.py scripts/build_editorial.py scripts/build_pcb_hub.py scripts/longtail.py scripts/news_digest.py

## 2026-12-03｜changes_verify 支持静态资源线上校验
- 修复：VERIFY 清单里的 style.css/sitemap.xml 等静态资源原被当"脚本"跳过并 WARN；现按根路径/assets//scripts/ 依次 fetch，命中即验证。
- `--last 1 --online` 全 PASS（9 个变更文件），无需全量复审。

VERIFY: scripts/changes_verify.py

## 2026-12-03｜B2B 一致性整改 P0 全做 + 产业带品牌关联词
- P0-1 新闻隔离：news_theme.py 增加 CONSUMER_TOPIC + STRONG_B2B 护栏，25 篇消费娱乐快讯注入 noindex + 移出 sitemap(191→163) + 移出 /news 列表；AMD data-center/Nvidia GPU supply 两篇保留。生成器源头过滤同步。
- P0-2 CTA 统一：全站 476 处旧 CTA → Request a Quote(466)/Chat on WhatsApp(14)，7 个生成器模板同步；单一事实源 nav_source.json 的 cta 同步更新，CI 日更不回退。
- P0-3 企业邮箱：无真实企业邮箱，保留 gmail 不编造（待用户提供）。
- P0-4 数字口径：llms.txt 110-page → 180+；首页 20+ years 经验数字条与全站 20+ vetted factories 分维度不矛盾。
- P0-5 语法：A accountable → An accountable。
- P0-6 对比度：style.css --fire #E4572E → #C4401F（白字 5.12:1 达 WCAG AA），首页 --fire-deep 不受影响。
- P0-7 导航：nav_source.json 的 more 补 Process/Quality/Shipping 决策入口（保留全部原产品线入口，不丢关键词），inject_nav 全站 229 页同步。
- 品牌关联词：首页/supply-base/guangdong-manufacturing-clusters 新增「产业带坐标」模块——深圳大疆/影石/拓竹、东莞Labubu(石排茶山)/立讯、东莞清溪光电、中山古镇欧普/雷士/华艺、佛山美的/格兰仕/陶瓷、深圳华为/OPPO/vivo；均基于联网核实的真实产地，明确标注仅为产业带地标与工艺标杆、不构成供应/授权/客户关系（不编造红线）。
- 校验脚本修正：verify_seo 孤儿检查排除 noindex 页（隔离页按设计无内链）。
- 核心目标不变：tracking(consent/lang/wa-float)、3 组 schema、Product/Offer=0、44 专题入链(29)、6 sector、sitemap 163、响应式 208/208 全通过、verify_seo PASS=54/FAIL=0。

VERIFY: index.html supply-base.html guangdong-manufacturing-clusters.html china-sourcing-agent.html news.html news-archive.html sitemap.xml llms.txt assets/style.css

## 2026-12-02｜修复 changes_verify 定向验证误报 bug
- 症状：`--last 1` 却列出 6 个文件、把 CHANGELOG 文档示例 `file1.html file2.py` 当目标导致假 404 FAIL。
- 根因：parse_sections 先把 head 列表截断成前 N 条，又用截断后的列表算段尾，最后一段吞到文件末尾。
- 修复：段尾改取原始完整 head 列表的下一条；现在 --last 1 只锁定 index.html、PASS。
- 顺带修复：机制说明示例文本不再被解析为验证目标。

VERIFY: scripts/changes_verify.py

## 2026-12-02｜首页叙事框架重构：诚实机制 → 供应商实力展示
- 用户反馈：旧版叙事重「诚实/可核验」（六道机制、不声称、示意免责、口语对话），未体现代采/OEM/ODM 供应商实力，显得口语化。
- 重构为能力陈述框架，全部素材取自站点已有真实页面（about/capabilities/supply-base/quality/certifications），不编造：
  - 主屏 h1「大湾区代采、OEM 与联合制造——一个责任主体」+ 20+/10+/10+ 团队经验数字条 + 三大服务线（代采/OEM 按图/联合制造）。
  - 新增「九城供应基地」屏（深圳电子/东莞金属注塑/佛山中山五金/惠州储能 + 供应商准入/责任集成），替代旧六道机制。
  - 第三屏「质量与合规」：AQL II 2.5、五道检验、认证支持（ISO/IATF/CE/FCC/RoHS/IPC-A-610，标注工厂持有）、第三方验厂。
  - 第四屏「六步流程」：询价→48h报价→签样→30%定金→生产质检→尾款出货。
  - 第五屏「服务边界」用能力陈述替代旧「不声称」清单；收束 pullquote 由诚实口号改为能力陈述。
- 英文 you/your 68→2、中文 你/您 51→2（残留仅 FAQ 标准问句与长尾专题页标题，schema 一致不改）。
- 核心目标不变：44 专题入链(29 Explore/5 Read more)、sector-grid、49 卡片、#verify/#faq/#topic-index 三锚点、3 组 schema、tracking(consent/social-domains/lang/wa-float)、Product/Offer=0 全部保留。
- 验证：HTML 闭合无误、verify_seo PASS=54/FAIL=0、双语切换实测正常、视觉无错乱。

VERIFY: index.html

## 2026-12-02｜首页内容策略转向：共情对话体 → 采购能力陈述
- 口吻重构：移除大量第二人称与口语化共情话术（EN you/your 68→5、ZH 你/您 51→4，残留均为 FAQ 标准问句/长尾页标题）。
- 主屏：h1 改为「Verifiable delivery from China's Greater Bay Area / 大湾区采购，交付可核验」；三段对话卡改为三大采购保障卖点卡（具名工程师/签样/按工序照片）。
- 第二屏：从「大家真正问我们的几句话 / Things people actually ask us」改为「六道采购保障机制 / Six mechanisms」，逐条能力陈述，去引号对话体。
- 第三屏「笨办法」→「成文的贸易条款」；第四屏核验区去对话引号、步骤改客观陈述。
- 第五屏去掉「全球买家真实会问的问题 / Questions global buyers actually ask」→「采购常见问题 / FAQ」；保留 5 条 Q&A 与 schema 一致。
- 强调采购卖点与可核验证明：供应链板块（sector-grid）、按工序照片、单证、第三方验厂、48h 书面报价、500 MOQ。
- 核心目标不变：44 专题入链(29)、class="card"(34)、所有 CTA/锚点(#verify/#faq/#topic-index)完整；tracking(consent/social-domains/lang/wa-float)、3 组 schema、Product/Offer=0 全部原样。
- 验证：HTML 标签闭合无误、data-zh 238 处、verify_seo PASS=54/WARN=0/FAIL=0。

VERIFY: index.html

## 2026-12-02｜启用 Cloudflare Web Analytics（补上数据闭环）
- 用户在 Cloudflare Pages 后台 Metrics → Web Analytics 点 Enable，开启免费隐私统计。
- 本次 push 触发 Pages 重新部署，使 CF 自动注入 beacon 脚本（统计脚本在下次部署时注入）。
- 数据保留 30 天（免费版 2026-10 起新规），可做改造前后访问量对比。
- 无需 API token；站点代码、tracking、红线零改动。

VERIFY: index.html

## 2026-12-02｜本地增量基线重建（开发效率闭环）
- 诊断：本地 checkout 落后远端（0a55f55→828ba2a），基线停 11-10，status 误报 18 模块 DIRTY。
- 安全流程：备份工作区+patch → 核对无本地独有文件 → reset --hard origin/main → verify --all PASS=54/FAIL=0 → init 刷新基线。
- 结果：HEAD=基线=828ba2a，23 模块全 CLEAN，全程未触碰线上（稳定性零影响）。
- WORKFLOW 新增 6.2 节「本地 checkout 落后时的安全重建」一条龙命令；修复 6.1 节多余代码围栏。
- commit 见本条 HEAD。

VERIFY: WORKFLOW.md


## 2026-12-02｜建立「变更日志驱动的定向验证」机制（避免每轮全量检查）
- 新增 `scripts/changes_verify.py`：把 CHANGELOG 当作本轮改动的唯一事实来源，
  读顶部 N 条变更的 `VERIFY:` 清单，只对登记文件做定向断言 + 核心红线快检。
- CHANGELOG 每条变更新增机器可读 `VERIFY: file.html` 行；修复历史结构（新条目曾倒置到 H1 之前）。
- WORKFLOW SOP 增补 6.1 节：日常只需 `changes_verify.py --last 1 --online` + `workarea.py verify --gate`，
  全量 `verify --all` 仅在显式复审时做。三者分层。
- 验证：远端树上 `--last 2 --online` 只锁定 contact.html 一个文件、PASS；CI gate+Pages 双绿。
- commit 496ad8e。

VERIFY: WORKFLOW.md scripts/changes_verify.py


# Changelog

本文件记录 anchormere.com 站点的**结构性变更**，用于换模型 / 换维护者时快速建立上下文。
格式遵循 Keep a Changelog 思路，倒序排列。日常资讯由 `news-auto.yml` 自动提交，
不逐条登记（见 `git log --grep='auto: daily news digest'`）。

核心目标（任何变更不得偏移）：**引流 → 询盘 → 关键词覆盖 → 转化路径**。
保护文件（`contact.html` / `index.html` / `assets/consent.js` / `assets/lang.js` /
`_headers` / `robots.txt`）禁止自动重建，改动须显式指定目标并在提交信息说明。

---

> **变更日志驱动的增量验证**：每条结构性变更请附一行 `VERIFY: file1.html file2.py`，
> 列出本轮实际改动的文件。推送前只跑 `python3 scripts/changes_verify.py --last 1 --online`
> 做定向验证（而非全站扫描）；仅在显式复审需求时用 `workarea.py verify --all`。
> 无 VERIFY 标记的旧条目自动回退为「仅取其 html 页面」验证。



## 2026-12-02｜P0 表单增强（按最优方案，核心目标不变）
- B1 Phone 改选填（Email 仍必填，保联系）；标签/占位中英双语标注"选填"。
- B2 新增 4 项选填画像字段：Target market / Timeline / Order value / Your role —— 用于线索分级与跟进优先级。
- B4 UTM 与落地页透传：隐藏字段 utm_source/medium/campaign/landing_page，JS 注入随表单提交（来源归因）。
- C2 线索评分前缀：按完整度标 ⚡HOT/WARM/COLD 注入 Web3Forms subject，销售收件箱可直接过滤优先级。
- 未做（需授权/冲突/需素材）：sticky bar（与 WhatsApp 浮标冲突）、锚点表单/退出弹窗、lead magnet、GA4 漏斗事件、再营销像素、Web3Forms 自动回执（需后台配置）。
- 红线全守：generate_lead×2、access_key、Consent、lang.js、CTA、品类预填脚本一字未动；Product/Offer schema 仍 0。
- commit 2024477；CI gate+Cloudflare Pages 双绿；线上 HTTP 200、sitemap 187、首页信任模块完好。

VERIFY: contact.html
## 2026-12-02｜contact 信任替换模块（用可核验做法替代社会证明）
- 缺失的"客户评价/数字信任条"因无真实素材不编造，改用站点已有的六项可核验做法（具名工程师/按工序照片/量产前签样/证书单证墙/书面报价/装柜照片），前置到转化终点 contact 表单上方。
- 明确表述"不拿客户名单让你先信" —— 把无社会证明转化为诚实信任信号，与首页 "Things we won't tell you" 一致。
- 纯增量：不改表单、generate_lead、access_key、Consent、lang.js、CTA 与任何 tracking；Product/Offer schema 仍为 0。
- commit 3562258；线上 HTTP 200、六项文案全部生效，CI gate success。

VERIFY: contact.html

## [2026-12-02] · 行业费率基准（联网拉取，标注来源，非我方报价）

用户要求"费率直接拉取服务商官网公示最新费率"。联网拉取 Yeatru / Pupulan 官网当前公示费率
（2026-12-02 抓取），作为**行业参考基准**落地，严守真实性红线：**不把他人费率写成 Anchormere 报价**。

- 联网核实最新公示：Yeatru（订单管理 5% / 全程采购 5–8% / OEM 8–12%，低单加收 10%，工厂发票展示+佣金书面确认）；
  Pupulan（行业合理佣金 5–10%，固定费或点差书面确认）。来源 URL 与抓取日期均保留。
- `faq.html`：补 1 条"What is a reasonable sourcing agent commission?"（引用行业基准 5–10%、声明我方以书面报价为准），
  并加"公开费率基准"表格（含来源链接、抓取日期、"非 Anchormere 报价/非背书"声明）。FAQPage schema 同步至 11 问。
- 验证：SEO 闸门 54/0/0、模块审计 PASS。未改 protected 页、GA4/Consent/CTA、Product/Offer 仍 0。

## [2026-12-02] · 品类页预填链路 + FAQ 权威化 + 动态监控

用户授权"能改动的内容尽量改"+ 自建动态监控（无需账号）。三项纯增量改动，守红线（GA4/Consent/CTA、
Product/Offer、protected 页均未动；FAQ 不编造数字）。

- **品类页 CTA 预填链路**：新增 `scripts/inject_category_prefill.py`（幂等），把 4 个品类页正文区
  `href="/contact"` 注入 `?category=<slug>`，与 contact 表单预填联动——买家从品类页点进来已预填产品线。
  只动正文区（NAV:END～footer 之间），导航/页脚通用 CTA 不动。CI 接入 inject_social_domains 之后。
  实测 4 页×2 处=8 处，幂等复跑 0 新增。
- **FAQ 页权威化**：`faq.html` 补 3 条基于真实能力的 FAQ（出货前验货/量产前样品/贸易条款，不编数字），
  并从 10 条可见问答自动生成 FAQPage schema（含 `speakable`，可见与结构化一致）。faq.html 为人工维护页，无脚本重建。
- **动态监控与推算**：新增 `scripts/dynamic_monitor.py`（零账号，站点自身+GitHub token 分层降级），
  采集核心页 HTTP/sitemap 构成/证书/日更/CI，支持 `--json` 存快照、`--trend` 时序推算。
  `scripts/monitor_history/*.json` 登记入 engine 模块归属。首测健康度 100/100。
- 验证：SEO 闸门 53→54 PASS/FAIL=0、模块审计 PASS（23 模块）、预填幂等 0 新增。

## [2026-12-02] · 询盘表单 P0：URL 参数预填 + 无障碍关联

依据《内容代码全方位对标》对 pupulan/yeatru 原始 HTML 的代码层对标，执行 P0 两项纯增量改动（用户授权）。
目标：降低询盘表单摩擦、补齐无障碍。仅改 `contact.html`（protected 页，显式指定），不动 GA4/Consent/CTA 跟踪。

- **URL 参数预填**：`contact.html` 表单脚本读取 `?category=` / `?product_line=`（支持 slug 与英文文本、
  大小写不敏感、别名映射、无效值安全回退），自动选中 Product line 下拉。为后续品类页 CTA 带参数预留接口。
- **无障碍**：7 个 label 全部补 `for` 并对应控件 `id`（name/company/email/phone/product_line/qty/message）；
  WhatsApp 浮动按钮补 `aria-label`（含中英双语 data-zh-attrs）。
- **未做**：未改品类页 CTA 链接（避免触及生成器与扩大改动面）、未改 GA4/Consent、禁 Product/Offer 保持 0。
- 验证：预填浏览器实测 8/8（含无效值回退）、label[for] 失效 0；verify_seo 54/0/0；workarea audit PASS；
  响应式 32/32。GA4 generate_lead 事件仍为 2 处未动。
- **上线后修复（同日）**：线上默认语言为中文时，lang.js 会把 option 可见文本换成中文，初版按 `text` 匹配
  导致预填失效。修复：为每个 option 固化英文 `value` 属性，预填改按 `option.value` 匹配（语言无关）。
  修复后浏览器实测中文态 7/7 + 英文态 7/7。

---

## [2026-12-02] · 主题稀释治理：源头过滤 + 存量 noindex + sitemap 排除（三层）

问题：sitemap 中新闻页占比升至约 65%，多数来自 TechCrunch/Verge/Wired 等消费科技源的
打折/测评/软话题，与 B2B 采购主题无关、不产询盘、稀释抓取预算。用户显式授权治理。

- **单一规则 `scripts/news_theme.py`**：标题命中强消费/软话题信号且无采购/制造/OEM信号，
  才判为 off-theme；中性页一律保留（不缩小引流面）。
- **源头**：`news_digest.py` 生成时即丢弃 off-theme（实测过滤掉约 84% 消费快讯）。
- **存量**：新增幂等脚本 `govern_news_theme.py`，对 25 篇存量噪声页注入 `noindex,follow`；
  已治理的 18 篇 promo 页正确识别、不重复注入。接入 `news-auto.yml`，每晚新页自动覆盖。
- **sitemap**：`build_sitemap.py` 用同一规则排除 off-theme，212 → 187 条。
- **未触碰**：常青页、CTA、GA4/Consent、关键词覆盖、转化路径、任何 protected 文件。
- 验证：`verify_seo --all` PASS=54/0/0、模块审计 PASS、单测 6/6、CI gate+Pages 全绿、
  线上噪声页 noindex 生效、相关页 clean 未误伤。

---

## [2026-11-28] · 运营体检：促销/折扣噪声页源头治理

运营体检（间隔 12 天）发现 11-16 只补了软件类噪声过滤，promo/coupon 折扣页靠
appliances/headphones 等硬件词绕过 STRONG_HW 门槛，11 天又混入 6 篇、全站存量 18 篇，
且被 IndexNow 每日全量推送，稀释主题信号。三层修复：

- **源头过滤**：`news_digest.py` 的 `BLOCK` 增加 promo code / coupons / discount /
  % off / black friday deals 等词，命中标题+摘要即丢弃（与软件类同机制）。
- **sitemap 排除**：`build_sitemap.py` 新增 `SITEMAP_EXCLUDE_RE`，CI 每晚重建时
  自动排除 news-*promo* / *coupon* 页——sitemap 213 → 195 条，promo 18 → 0。
- **历史页 noindex**：18 篇存量 promo 页注入 `<meta name="robots" content="noindex,follow">`，
  保留页面与外链（供已入链访问）但不进索引，与 sitemap 排除形成双重信号。
- 新闻列表页（news.html / news-archive）历史卡片保留：noindex 页入链不传递权重，
  且列表由 CI 每晚按 state 重建，手工清理会被覆盖，故不介入。
- **验证**：合成数据测试 promo 拦截 3/3、真实采购新闻放行 2/2；
  `verify_seo --all` PASS=54 / WARN=0 / FAIL=0；`workarea audit` 23 模块 / 315 文件 PASS。

---

## [2026-11-16] · GSC 数据驱动整改：搜索意图对齐 + 收录质量（11 页 + 管道）

依据 GSC 截图数据（3 个月 475 展示 / 2 点击 / 平均排名 38.7；34 页已收录 /
405 页未收录；japan-2026-shenzhen 展示 -72%）做的内容整改：

- **意图对齐（按真实查询词）**：
  - `oem marketplace`（18 展示，Top1）→ `marketplaces.html` 由 17KB 薄索引页
    升级为完整《OEM 交易平台指南》：三种平台模式对比表、七项联系前核验、
    「何时平台是错的工具」、7 条可见 FAQ + FAQPage 结构化数据（此前 2 条
    schema 问题在页面上不可见，属 schema/内容不一致，已修复）。
  - `how to find a manufacturer in china`（13 展示）→ 页首新增「经得起验厂的
    六步」步骤卡 + 「四条渠道对比」表（展会/平台/代理/转介），直答查询意图。
  - `canton fair 2026`（14 展示，页面仅 1 条内链）→ 新增展前/展中/展后行程卡
    + 5 条可见 FAQ + FAQPage schema + 指向找厂页/平台页的内链。
  - `charging solution for oem`（6 展示）→ `usb-c-charger-oem.html` 新增
    「品牌方充电方案规格必须覆盖什么」清单 + 2 条 FAQ。
  - `odm alternative to china`（5 展示）→ `china-plus-one-sourcing.html` 新增
    「哪些能搬、哪些搬不走」章节 + 2 条 FAQ。
- **失效页 301**：`/japan-2026-shenzhen → /news`（GSC 建议项）。
- **新闻管道收紧**：`scripts/news_digest.py` 新增 SOFTWARE_BLOCK（纯软件/应用
  技巧类标题直接丢弃）+ 消费类标题须含明确硬件名词；修复当天误发的
  "iPhone Notes app / 手机热点" 类无关内容进入站点的根因。
- **顺手修复 3 类历史 HTML 缺陷（11 页）**：data-zh 属性内嵌 `<a>`/`<span>`
  未转义引号（34 处），导致中文态渲染与解析异常；全站 165 页现在 0 标签闭合问题。
- sitemap 5 个改动页 lastmod → 2026-11-16；各改动页页脚 Last updated 同步。
- **验证**：verify_seo --all PASS=54 / WARN=0 / FAIL=0；全站 165 页 0 标签
  闭合问题；5 个改动页 1280/375 双视口渲染溢出 0。

---

## [2026-11-16] · 多终端 / 多分辨率兼容（纯 CSS，全站 165 页）

按用户「兼容多终端、多设备、多平台、不同分辨率」要求落地，**只改表现层**：
`assets/style.css` 追加分层断点适配层、`assets/home-v2.css` 追加首页专用断点、
新增 `scripts/verify_responsive.py` 可复跑实测工具；**零 HTML 改动**，文案 /
外链 / 结构化数据 / 关键词覆盖 / 入链 / 转化路径全部不变。

- **断点**：`≤1024` 平板与横屏、`≤760` 手机、`≤480` 极窄视口；新增
  `(pointer:coarse)` 按触屏交互能力保证 ≥44×44 目标、
  `(prefers-reduced-motion:reduce)` 关闭动效。依据 WCAG 2.1 AA 1.4.10 /
  1.4.4 / 2.5.8 与 iOS Safari 输入 ≥16px。
- **修掉 5 类实测缺陷**：① topbar 折行高 75~184px 与写死 `top:38px` 的
  sticky 偏移冲突；② 长来源 URL 在 320px 溢出 93~95px（改为只换行不截断）；
  ③ 折叠面板未展开残留 338px 几何尺寸、左边缘负值与 834/915px 越界；
  ④ 导航 34px / 语言按钮 23px 触控目标，且触屏 iPad 漏检；⑤ 表单输入
  14px 触发 iOS 聚焦自动缩放。
- **验证**：Chromium 12 分辨率 × 8 页面 = 96/96 通过；平台矩阵 14 配置 ×
  4 页面 = 56/56 通过；**WebKit（iOS Safari 同引擎）24/24 通过**；
  `verify_responsive.py --quick` 32/32 通过。
- **闸门**：`verify_seo.py` 新增 `4i`（静态检查断点 / viewport / 首页专用样式
  零污染 / 实测脚本存在），CI `module-gate.yml` 自动兜底。
- 制度见 `WORKFLOW.md §13`。
- **推送状态**：本轮改动目前仅在工作区，线上 `main` 仍为 `4b34dc1`（上一轮
  已上线版本）。上一轮的 GitHub PAT 已按要求清理并建议撤销，本会话无可用写
  凭据；待重新授权后以远端 `main` tree 为 base 单 commit 推送。

---

## [2026-11-16] · 首页人本版 + 折叠导航 + 新闻稿原文权威性（已上线 · 6effd05）

- **首页 `index.html`（protected，用户已显式授权）**：正文换为买方风险视角的
  五屏人本叙事；`head` 全部技术资产、FAQ 五条与 `FAQPage` 结构化数据、
  `footer`（含 4f 域名块）、`wa-float`、`lang.js` 原样保留；44 专题与区域
  简报入链完整保留并折进 `<details>` 默认收起；原型里的 `/solutions` 死链
  改为 `#topic-index`；图片复用仓库同源素材，无新增二进制。新增
  `assets/home-v2.css`（仅首页引用，零污染其余 164 页）。
- **折叠导航**：新增 `scripts/nav_source.json` + `scripts/inject_nav.py`，
  核心 5 项外露、其余 7 项收进原生 `<details>`（仍是真实 `<a href>`，站内
  入链零损失）；`style.css` 加 `.nav-more*`，主按钮改用 `--fire-deep` 修
  WCAG AA 对比度；`news-auto.yml` 加幂等步骤，每日新闻页不回退。
- **语言权威性**：`assets/lang.js`（protected）新增 `data-lang-default="en"`
  与 `data-keep-en` 跳过机制；新增 `scripts/inject_lang_authority.py`，
  126 个新闻稿 / 引用页首访默认英文、来源标题与 1105 条外链锚文本锁英文，
  正文仍可切中文。刻意排除域名块 / WhatsApp，避免与域名注入器互相覆盖。
- **闸门**：`verify_seo.py` 新增 `4g`（折叠导航数据源一致）与 `4h`（原文
  权威性）；全量 `PASS=53 / WARN=0 / FAIL=0`（原 51），`workarea.py audit
  PASS`，三个注入器连续复跑均 0 写入。
- **浏览器实测**：折叠导航 / 索引默认收起，展开后 34 个专题链接可见；
  三张对话卡完整进首屏；死锚 0、横向溢出 0、图片全加载；中文态下新闻页
  来源标题与外链仍为英文、正文可译。
- **推送与上线**：2026-11-16 以远端 `main`（`b0ba05d`）的 tree 为 `base_tree`
  单 commit 推送 `6effd05`（176 文件、+2352/-2256、新增 4 文件），远端独有的
  CI 自动新闻页 0 覆盖。`Modular workspace gate` 与 `Cloudflare Pages` 两个
  check-run 均 success；线上首页 / sitemap / 新闻稿页 / 长尾页复检全部 200，
  首页人本版文案、收敛折叠导航、34 个专题入链、`Anchormere.com` 域名块、
  164 条 sitemap 与「来源锁英文」均生效。制度见 `WORKFLOW.md §12`。

---

## [2026-11-16] · 修复首次推送回退 CI 新闻状态 + 根治新闻页域名注入（二次 commit）

首个推送 commit（`230cc37`）上线后，`Modular workspace gate` 首次由非 bot 提交
触发（`module-gate.yml` 设 `if: github.actor != 'Anchormere Bot'`，此前 CI 自动
提交全部跳过闸门），暴露两个被长期掩盖的缺陷：

- **状态回退**：本地工作区不含 CI 在 11-11～11-15 生成的 20 个新闻页，且本地
  `news.html` / `news-archive.html` / `news_state.json` / `sitemap.xml` 是较旧
  快照。推送按「本地相对远端有差异」覆盖，把远端连续状态回退：去重记录
  78→58、sitemap 155→144、新闻索引不再链接 20 个页（孤儿页）。
- **新闻页缺域名块**：`news_digest.py` 自带独立 FOOTER，CI 生成链路从未执行
  `inject_social_domains.py`，因此 24 个新闻页都没有品牌域名文字；此前 bot
  提交跳过闸门所以 4f 从未对它们生效。

修复（本地与远端 CI 连续状态对齐 + 源头根治）：

- **回补**：从推送前远端 commit `a6c3454` 取回 20 个新闻页与 3 个状态文件
  原始字节，`news_state.posted` 恢复 78 条；全站 165 页注入域名块，
  sitemap 重建为 164 条 URL（含全部新闻页与 9 个 PCB 页）。
- **根治生成链路**：`.github/workflows/news-auto.yml` 在 `Normalize` 之后、
  `Rebuild sitemap` 与 `verify --gate` 之前新增幂等步骤
  `python3 scripts/inject_social_domains.py`，此后每日新生成的新闻页自动带
  域名块；无漂移时写 0 文件。
- **闸门漏洞根治**：`verify_seo.py` 的 `4f` 逐页检查原用 `S(pages)`，在
  `--global-only`（CI 无脏模块的 gate）下得到空集、逐页检查被静默跳过，
  增量模式也只查脏页——这是历史页缺陷能长期潜伏的机制原因。改为始终使用
  完整 `pages`（该模块已标 `force_global=true`），与「全局不变量始终使用完整
  页集」的既定语义一致；`--all` / `--global-only` / `verify --gate` 三模式复验全绿。
- **验证**：全站 `PASS=51 WARN=0 FAIL=0`；`workarea.py audit` PASS；
  165/165 页含域名块、`threads.net` 0 残留；注入器与 sitemap 幂等复跑 0 写入。

**制度教训（写入 WORKFLOW.md）**：以远端 tree 为 base 的增量推送，必须先把
本地工作区与远端 CI 自动生成的产物对齐，否则「本地相对远端有差异」会把
CI 连续状态误判为待覆盖的旧快照。

---

## [2026-11-16] · footer 动态域名文字改为自有品牌 Anchormere.com（全站同步检查）

用户指示「动态图标动态加载可以显示为 Anchormere.com，其他内容同步检查，不要有错漏」。
把 2026-11-15 的「平台域名」方案从 `www.threads.net` 整体改为**本站自有品牌域名**：

- **单一数据源** `scripts/social_links.json` 升到 v4：单条 profile
  `href=https://anchormere.com/`、`display=Anchormere.com`、
  `aria-label=Anchormere.com home`（中文「Anchormere.com 首页」）、
  `rel=noopener noreferrer`；`pages=["*"]`、`allow_protected=true` 不变。
  新增 `display` 字段承载品牌大小写，生成器与 4f 闸门强制其与 href 同源。
- **生成器** `scripts/inject_social_domains.py`：新增 `display_of()` / `norm_host()`，
  `validate()` 增加 charset 与同源校验；静态兜底文字、`data-domain`、`title`、
  占位宽度全部改用 display。保留 `--rollback` 与历史图标痕迹迁移。
- **加载器** `assets/social-domains.js`：仍 `defer` + `requestIdleCallback` +
  `URL()` 从 href 派生；读取 `data-domain` 的品牌写法用 `textContent` 动态写入，
  若与 href 不同源自动回退为真实 hostname，打 `data-domain-ready=1`。
  零 fetch / 零 innerHTML / 零图标资源 / 零 CLS 不变。
- **4f 闸门改为数据源驱动**：期望值全部从 `social_links.json` 推导，逐页校验
  `href` / `display` / `aria-label` 与配置逐字一致、display 与 href 同源、
  占位锁定、双语属性、禁止 `noscript` 与第三方 CDN；新增全站 `threads.net`
  残留检查、动态加载器 `new URL(` / `data-domain-ready` / `textContent` /
  `requestIdleCallback` 不变量检查；`data-domain` 正则放开品牌大小写。
- **制度同步**：`modules.json` 的 `social-domains` title / note、`WORKFLOW.md` §10
  与模块表；`llms.txt` 与 `SEO与SEM关键词地图.md` 核查后无相关登记，无需改动。
- **全站 145 页重注入**：旧 `www.threads.net` 块整段替换，其它内容零改动；
  生成器二次运行 0 写入；`verify_seo.py --all` 与 `workarea.py audit` 全通过。
- **边界**：链接指向本站首页，不声称任何社媒官方账号 / 合作 / 认证，
  `Organization.sameAs` 不在此模块改动。
- **推送状态**：2026-11-16 已随单个 commit 推送上线（含此前积压的 PCB 板块
  与社媒域名文字方案）。用户侧提供 PAT 后，以远端 main tree 为 `base_tree`
  构造单个 commit，经 Git Data API 更新 main ref；推送前 GitHub 连接器未授权
  （OAuth 网关返回 `Connector "github" is not authorized`），故先暂存本地。
  凭据用后立即清理，并建议用户在 GitHub 设置中吊销该 PAT。

---

## [2026-11-15] · PCB 产业链板块 + 上下游 / AI 趋势长尾词

用户问「业务内容有没有 PCB 相关的，如果没有请添加相关板块以及上下游长尾词，
特别是热门趋势 AI 相关等」。审查结论：站点**已有零散 PCB / PCBA 内容**
（`pcb-assembly-shenzhen` / `pcba-contract-manufacturer` / `tablet-pcba-sourcing` /
`ai-data-center-sourcing` 等），但**没有板块枢纽、没有上下游产业链长尾词、
没有 PCB × AI 趋势词**。按「核心目标不变、既有页零改动」补齐：

- **新增数据源**：`scripts/pcb_board.json`（上中下游 3 段分组、8 个 cluster
  slug、6 条 2026 AI 算力趋势词、4 条联网校验返回 200 的公开来源完整 URL、
  边界与免责声明、FAQ）；`scripts/build_pcb_hub.py` 渲染枢纽页。
- **新增枢纽页**：`pcb-supply-chain.html`（`CollectionPage + hasPart` /
  `BreadcrumbList` / `WebPage.citation` / `FAQPage`，趋势词表、完整
  `Source URL:` 明文、编辑标准页与案例枢纽内链）。
- **新增 8 个长尾页**（`cluster=pcb`，mother 反链枢纽页）：上游
  `ccl-copper-clad-laminate-sourcing`（FR-4 / 高 Tg / prepreg / IPC-4101）、
  `low-loss-m8-m9-laminate`（HVLP / Q-glass / Dk-Df）；中游
  `high-layer-count-pcb-ai-server`（20–30 层 / 40+ 背板）、
  `hdi-msap-anylayer-pcb`、`abf-fcbga-ic-substrate`；下游
  `800g-1-6t-optical-module-pcb`、`ai-server-pcba-ems`、
  `liquid-cooling-cold-plate-sourcing`（冷板 / UQD / CDU）。
- **真源纯追加**：`longtail_seeds.json` 36→44（0 行删除）、
  `longtail_depth.json` pages 36→44 / 新增 `clusters.pcb`；176 条工程笔记与
  44 个页级 h2 全部唯一，3g 相似度闸门继续通过。
- **制度同步**：`modules.json` 新增 `data-pcb` / `pcb-hub` 模块（排在 `engine`
  之前先认领），`longtail` 登记 44 页，`data-longtail` 增加 `pcb-hub` 依赖；
  `verify_seo.py` 新增 `3h` 数据源驱动闸门（分组 / 趋势 / 来源 / 归属 /
  枢纽内链 / 反链 / sitemap）；`WORKFLOW.md` §11、`llms.txt`、
  `SEO与SEM关键词地图.md` §16 同步。
- **验证**：全站 `PASS=51 WARN=0 FAIL=0`；`workarea.py audit` 归属完整；
  既有 136 个 HTML 逐页 sha256 比对**零改动**；sitemap 144 条 URL；
  新增 9 页已注入社媒域名文字（4f）。
- **边界**：标准名仅编辑性引用，不主张认证；层数 / 材料等级 / 交期为公开
  报道的行业典型区间，**不是** Anchormere 报价、能力或承诺；不编造客户 /
  价格 / 资质，不预留资质占位；公开来源非客户项目、非背书。
- **状态**：本批先本地落地，2026-11-16 用户侧提供 PAT 后随同一单 commit
  推送上线；此前 GitHub 通道不可用（连接器未授权 / 无凭据），故暂存本地。

## [2026-11-15] · 同日修订：去掉图标，改为动态展示域名文字（无图标资源）

用户明确要求「为什么要用 threads 图标？直接动态展示域名即可」。图标方案
（SVG 资源 / fetch / 品牌徽标合规 / 失败降级）对「显示一个域名文字」属于过度设计，
整体拆除，改为纯文字动态展示：

- **删除**：`assets/threads.svg`、`assets/social-icons.js`、
  `scripts/inject_social_icons.py`（不再有任何图标 / 徽标 / 图片资源）。
- **新增**：`assets/social-domains.js`（defer + `requestIdleCallback`，从 `<a href>`
  用 `URL()` 派生域名并 `textContent` 写入；**零 fetch、零第三方请求、零 SVG**）、
  `scripts/inject_social_domains.py`（幂等可逆生成器）。
- 静态 HTML 保留 `<a href>` + `aria-label` + `data-zh-attrs` + `title` +
  **初始就可见的域名文字**（放在锁定尺寸的占位内），→ 0 CLS；域名由 `href`
  单一派生，配置里不存第二份文案。爬虫、禁用 JS、脚本加载失败的浏览器都能
  读到域名；`defer` 脚本再从 `href` 派生并动态写入一次（动态展示 + 一致性校正）。
- 生成器**内置历史图标痕迹迁移**：`strip_block()` 同时清理新旧两套标记块与
  script，从图标版重跑可一次替换干净，`--rollback` 可回到 `HEAD` 字节一致。
- 制度同步：模块 id `social-icons` → `social-domains`（`modules.json` 路径 / 构建命令
  / 全局不变量描述、`WORKFLOW.md` §10 与模块表；`llms.txt` 只泛述制度文件、无模块
  清单，故无需改动）、`verify_seo.py` 4f 闸门改为校验域名文字 / 占位 / 零图标资源
  / 无第三方热链，并强制检查 `threads.svg` / `social-icons.js` /
  `inject_social_icons.py` 不得残留。
- 核心目标、引流 / 询盘 / 关键词覆盖 / 转化路径、其余页面内容均不变；仍以平台域名
  `https://www.threads.net/` 启用，`pages=["*"]`、`allow_protected=true` 在此显式声明。

---

## [2026-11-15] · 新增社媒图标动态加载模块（默认零侵入 / 可逆）

- 新增 `scripts/social_links.json` 单一数据源、`assets/threads.svg`（本地反白版，
  不热链 Meta CDN）、`assets/social-icons.js`（defer + `requestIdleCallback` +
  同域 fetch 注入 + 失败文字降级）、`scripts/inject_social_icons.py`（幂等生成器）。
- **初始 HTML 只输出静态语义**（`<a href>` + 固定 24×24 占位 + `aria-label` +
  `data-zh-attrs`），图标本体在页面加载空闲期动态注入；不执行 JS 的爬虫仍能读到
  外链，注入不改变布局尺寸 → 0 CLS，不抢 LCP，不引入第三方请求。
- **默认零侵入**：`profiles` / `pages` 为空时生成器连页面都不读取，全站 HTML
  零写盘、零 diff、零部署；`protected` 核心转化页默认跳过。清空配置后
  `--rollback` 一键还原。真实主页 URL 到位前不编造、不预置占位值。
- 登记 `modules.json` 的 `social-icons` 模块（排在 `engine` / `assets` 之前先认领
  文件）、`verify_seo.py` 4f 闸门（未启用时 no-op PASS；启用后校验静态链接、
  占位尺寸、双语 aria、rel 与无第三方热链）。初版默认零侵入，全站页面零改动。

### 同日激活：按用户指示改用平台域名

- `profiles[].href` 使用 `https://www.threads.net/`，`pages=["*"]` 全站 footer，
  `allow_protected=true` 显式放行 `index.html` / `contact.html`（按制度在此声明）。
- **链接语义修正**：域名入口不等于公司账号，故 `aria-label` 只用平台名 `Threads`、
  `rel` 去掉 `me`（仅保留 `noopener noreferrer`），不声称官方账号、不暗示合作。
  `rel` 改为按 profile 可配置，只有真实自有账号页才允许加 `me`。
- 生成器写入 **136 个 HTML 页面**；逐页与 `HEAD` 比对证明：剥离「1 行 defer 脚本 +
  1 个 footer 标记块」后**字节完全一致**，其余内容零改动（`git diff` 的 52 个
  deletion 只是 footer 单行被拆成多行的行级表示，原内容完整保留）。
- 全站 `verify_seo.py` `PASS=46 WARN=0 FAIL=0`；生成器二次运行 `0 页写入`；
  Chromium 抽测首页与长尾页：域名链接静态可见、图标空闲期动态注入、24×24 锁定。

---

## [2026-11-10] · 质量巡检：修案例页死锚 + news 页脏 description（技术硬问题）

### 全站质量体检（132 页 / 131 sitemap URL）
技术健康、内容体量、结构化数据、可访问性、安全响应头、线上一致性多维巡检结论：
常规项全绿（title/description 唯一性 0 重复、H1 唯一、图片 alt 全覆盖、
外链 noopener 全覆盖、496 个 JSON-LD 块 0 解析失败、36 长尾页 Jaccard 0.428
且 >0.70 组合 0、独有词 7.9%）；线上 HSTS/CSP/X-Frame-Options/Referrer-Policy/
COOP/CORP 齐全，HTTP/2+3、Brotli、TLS 正常，sitemap 全 200。

### 修复的 2 类真 bug
- **案例枢纽页 4 个死锚**：`build_cases.py` 的 TOC 生成 `#reshoring` 等 4 个
  锚点，但分组 `<section>` 从未写 `id`，导航链接全部无效。已给 section 加 id 并重建。
- **4 个 news 页脏/过短 description**：RSS 抓到模板噪声「Comments」或极短副标题
  （8/29/56/59 字符），污染 description / desc-zh / og / twitter / JSON-LD 五处。
  `news_digest.py` 新增 `NOISE_SUMMARY` + `MIN_SERP_DESC=60` 兜底，用真实标题构造
  133–144 字符完整句（不编造事件/数据/背书）；存量 4 页一次性修复，5 字段统一。

### 制度固化（换模型仍有效）
`verify_seo.py` 新增两条闸门：`4d` meta description 60–170 字符且无 RSS 噪声词、
`4e` 站内锚点 `href=#id` 必须可跳转（0 死锚）。PASS 43 → 45。
同步 `modules.json` verify.global / `WORKFLOW.md` 不变量清单。

### 明确不改（设计取舍 / 非缺陷）
footer 用 h4 造成的 heading 跳级（131 页，属可访问性建议非 WCAG 失败项、
改动会触碰全站骨架与 protected 边界）；图片缺 width/height（CSS 已固定容器
尺寸、无实际 CLS）；404 页薄内容 / 无 JSON-LD / 无 twitter:card（404 本就不该
索引）；TTFB ~1s（`_headers` 为 protected，属 CDN 层）。按「无问题不改动」制度
保留，列为建议项。protected 与简报页零改动；核心目标（引流/询盘/关键词覆盖/
转化路径）不变。

---

## [2026-11-10] · 修复 news 页 canonical 指向 .html（GSC「备用网页 / 自动重定向」）

### 问题
GSC「网页索引编制」显示 85 页未编入索引，原因含「备用网页（有适当的规范标记）」
与「网页会自动重定向」。站内排查定位：54 个 news 页的 canonical / hreflang /
og:url / JSON-LD `mainEntityOfPage` 写成 `https://anchormere.com/xxx.html`，
而 Cloudflare Pages 把 `.html` 308 到 clean URL、sitemap 也是无扩展名形式。
Google 因此把 clean URL 判为「备用网页」、把 `.html` URL 判为「重定向」，两者都不收录。
`verify_seo.py` 第 4 节的 `norm()` 会剥掉 `.html`，所以这个错误一直被判为 PASS。

### 根治（数据源 → 生成器 → 收口层 → 闸门）
- `scripts/news_digest.py`：新增 `page_url`（去 `.html`），5 处 URL 字段统一用它，
  CI 每夜重生不会再带回。
- `scripts/html_finalize.py`：收口层不变量 5 → 6 条，绝对 URL 形式的 SEO URL
  （`href` / `og:url` / JSON-LD 内所有同域 `.html`，含 `BreadcrumbList.item`）
  强制 clean；刻意不碰 `contact.html`（protected）的表单 `redirect`
  （功能性 `value=`，非 SEO 字段）。
- `scripts/verify_seo.py` 新增闸门 `4c`：检查原始字符串（含 JSON-LD 块），
  PASS 42 → 43。
- 一次性 `site_normalize.py` 归一化 54 个 news 页的 5 类 URL 字段。

### 边界与核验
- protected 文件零改动；`site_normalize --check` 0；全站归一化幂等。
- 线上 sitemap 131 URLs 全 200、clean URL、无 404 / 重定向；canonical 自引用 131/131。
- 唯一保留的同域 `.html` 绝对 URL 是 `contact.html` 表单 redirect（故意，功能所需）。
- 核心目标（引流 / 询盘 / 关键词覆盖 / 转化路径）不变。

---

## [2026-11-09] · 长尾页差异化（降 scaled content 风险）+ 内容权威性 E-E-A-T

### 新增
- `scripts/longtail_depth.json`：36 页品类专属深度内容唯一数据源。144 条全局
  唯一的工程/采购笔记、36 个 RFQ 决策场景、144 条公开标准引用（全英文，含适用
  范围）、216 条品类术语、36 个页级专属 h2、36 条下单前核验动作。
- `scripts/build_editorial.py` → `editorial-standards.html`：E-E-A-T Trust 枢纽，
  含可核验内容台账、四条编辑原则、明确不主张事项、更正渠道、AboutPage/FAQPage
  结构化数据；36 个长尾页均内链至此页。
- `scripts/longtail.py` 渲染深度区块；`WebPage` 增 `citation` / `dateModified` /
  `reviewedBy` 角色 / `isBasedOn`，新增 `DefinedTermSet`。

### 量化结果（复现评估报告口径实测）
- 平均可见正文 **988 → 1,240 词**；两两 Jaccard **0.437 → 0.418**；相似度
  >0.70 组合 **1 → 0**；**前 6 个 h2 完全相同的最多页数 19/36 → 1/36**（36 种
  结构）。严格 set 口径独有词占比 7.1% → 8.2%：分母含转化骨架 292 个共享词，
  不以堆砌方式刷到 25%，改以结构不变量固化。

### 边界与制度
- 标准名仅作编辑性引用，**不主张持有任何认证**；数字为典型区间、按 RFQ 确认；
  公开案例保留完整来源 URL 且非客户项目。公司资质不提供、不预留空间（沿用决定）。
- `scripts/verify_seo.py` 新增全局闸门 `3g`（10 项），PASS 24 → 42。
- `scripts/modules.json` 新增 `data-depth` / `editorial` 两模块（共 20 个），
  `data-depth` 排在 `engine` 前以确保 `scripts/*.json` 归属正确。
- protected 文件零改动；核心目标（引流 / 询盘 / 关键词覆盖 / 转化路径）不变。

---

## [2026-11-08] · 公开案例编排（联网核验 + 来源 URL 标注）

### 新增
- `scripts/case_references.json`：11 条真实公开案例的单一数据源，来自 Reuters、
  QIMA、U.S. CBP 裁定 / EAPA 案卷、上市公司年报，逐条带完整 `Source URL:` 明文、
  中英摘要与采购启示；口径明确为「行业参考，非 Anchormere 客户项目 / 背书」。
- `scripts/build_cases.py` → `sourcing-case-studies.html`：案例枢纽页，含
  `CollectionPage` / `FAQPage` / `WebPage` 结构化数据、醒目免责声明与询盘 CTA。
- 36/36 个长尾页的「案例分享」板块追加「公开报道的真实案例（附来源网址）」区块：
  每页按主题匹配最多 2 条案例，带明文来源 URL、外链与指向枢纽页的内链。

### 变更 / 清理
- `README.md` 移除「注册号…可补填」预留项：公司资质不提供、站内不新增资质板块
  或占位字段；`Organization.sameAs` / `foundingDate` 待外部 URL 到位后直接补入
  `org_entity.json`，当前不预置空值。
- `scripts/verify_seo.py` 新增全局闸门 3f：校验枢纽页与案例区块的来源 URL 明文、
  免责声明、枢纽页内链，并禁止把公开案例表述为自家客户。
- `scripts/modules.json` 新增 `data-cases` / `cases-hub` 两个模块（共 18 个），
  `WORKFLOW.md` / `llms.txt` / 关键词地图 §14 同步登记。
- `protected` 文件零改动；核心目标（引流 / 询盘 / 关键词覆盖 / 转化路径）不变。

---

## [2026-11-08] · 可直接执行批次（P2 收尾 + 监控兜底 + 回滚预案）

### 新增
- `.github/workflows/news-watchdog.yml`：每日 05:00 UTC 检查 `news-auto` 最近一次
  成功运行，超 26h 或最近一次失败且已过 2h 时，经 `workflow_dispatch` 自动补跑。
  不复制生成逻辑，完整复用原链路。
- `CHANGELOG.md`、`ROLLBACK.md`：变更台账与分级回滚预案。

### 变更
- `scripts/html_finalize.py`：收口层新增两条全站不变量
  1. `meta keywords` 按逗号词边界收敛到 ≤200 字符（41 页超标；Google 忽略该标签，
     零关键词损失，LSI 词仍保留在正文 / FAQ / 结构化数据里）；
  2. `FAQPage` JSON-LD 补 `speakable`，选择器按页面 DOM 自适应
     （长尾页 `.qa h3` / `.qa p`，早期框架页 `h3`）。
  放在收口层而非各生成器，是为杜绝历史上多次出现的「CI 重生带回旧模板」。
- `scripts/verify_seo.py`：新增全局闸门 3e（keywords 长度 + FAQPage speakable），
  始终全量扫描，FAIL 阻断推送。
- `scripts/health_check.py`：线上抽样软校验上述两项（WARN 级，避免 Cloudflare
  Pages 部署延迟造成误报）。
- `SEO与SEM关键词地图.md` §5 / §8：修正 sitemap URL 数（109 → 121），
  移除易漂移的写死校验项数，补登记收口层 / 模块化 / 巡检脚本。

### 本批明确**不做**（避免编造或越权）
- `Organization.foundingDate`、`sameAs`：需真实注册信息与 LinkedIn 等 URL，不编造。
- `Article.author`：全站 0 页缺失，已由收口层统一以 `@id` 串联唯一 Organization。
- GA4 关键事件标记 / Google Ads 导入、GSC 词级迭代、SEM 实投、GEO 引擎实测基线：
  需后台 OAuth 授权或用户拍板，不属于「可直接执行」范围。

---

## [2026-11-08] · `bd16af2` 热搜词诊断与扩词
新增 8 个 2026 目标群体高热词落地页（landed cost 2026 / China+1 / HTS 税则 /
AI 硬件智能眼镜 / 服务机器人 / 便携储能 / 电助力车 / 户外露营装备），
同步 `modules.json`、`llms.txt`、关键词地图 §13、`README.md`、`WORKFLOW.md`。
修复 `workarea.assign()` 未落盘新页被范围闸门排除、以及中文文档名被 git
八进制转义导致 `docs` 永远误判 CLEAN 两个制度缺陷。

## [2026-11-07] · `060547d` GSC 产品摘要根治
线上 34 页仍为 `@type: Product` 且缺 `offers/review/aggregateRating`。补齐会虚构
价格与评价并重新误归类为电商；全站改 `Service` 承载主题实体，新增全局不变量闸门
禁止 `Product/Offer/offers/aggregateRating`。需在 GSC 点「验证修复」。

## [2026-11-07] · `8fbc525` 模块化增量工作制度
新增 `scripts/modules.json`（16 模块 / protected / 策略 / invalidates）、
`module_state.json`、`workarea.py`（status/plan/apply/verify/init/audit/handoff/freeze）、
`io_util.py`（`write_if_changed` / `write_final` / `selected` / 内容哈希）、
`html_finalize.py`、`.github/workflows/module-gate.yml`。
目标：**没有问题的不做变动，没有需求的不用重新扫描，换模型也能直接运行制度**。

## [2026-11-07] · `cdc8907` / `1526b1e` 内容质量与权威度
10 篇带权威外链、明文 `Source URL:` 来源标注与专有名词的采购情报简报；
42 篇 digest 补 `Article.citation`；28 条长尾种子补品类专属工艺要点、
E-E-A-T 审核署名、Glossary；全站实体收敛到单一数据源。

## [2026-11-07] · `aad7cf8` / `be698c5` 两轮独立复审
修复 sitemap lastmod 同日漂移、`/index` 308、`wordCount` 不实、3785 个 `.html`
内链 308、1133 个中文块缺 `lang`、52 页 author/publisher 内联重复、死锚；
建立 CI 验证闸门。

## [2026-11-06] · `9dd98d6` 方案 A
移除 `Product/Offer` 电商字段，消除 GSC 购物误归类；确立「引流 + 询盘」口径。

---

维护约定：每批结构性改动在提交后补上实际 commit sha；生成器逻辑变更必须同步
`modules.json` 的影响声明并跑 `workarea.py audit`；任何页面级修复必须能追溯到
生成器 / 数据源 / 收口层，禁止只改 HTML 产物。
