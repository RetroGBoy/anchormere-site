#!/usr/bin/env python3
"""Business-knowledge板块生成器（2026-12-07）。

取代 news_digest.py 的消费科技 RSS 摘要：从 scripts/knowledge_base.json
读取 4 大类业务知识，生成稳定 URL 的知识页 knowledge-{id}.html，并把
/news 这个已收录 URL 改造成知识板块首页。

设计原则（SEO）：
  1. 稳定 URL：40 个知识点用 knowledge-{id}.html，不按日期新建，避免重复内容。
  2. 每日轮转：每天按 UTC 日期轮换一个知识点作为 /news 首页的「今日知识」焦点，
     首页 therefore 每天有真实内容更新（freshness 信号），知识页本身保持稳定。
  3. 零编造：内容全部来自 knowledge_base.json（本站真实能力 + 公开行业标准），
     不含客户案例、费率、背书。
  4. 红线：Article/FAQPage/BreadcrumbList/Organization schema，不用 Product/Offer；
     consent.js / lang.js / CTA / WhatsApp / footer 与现有页面完全一致。
  5. 幂等：内容无变化不写盘（io_util.write_if_changed），CI 每天跑也不产生噪声提交。

Pure stdlib; safe on GitHub Actions.
"""
import os
import re
import json
import html
import datetime

import io_util

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SITE = "https://anchormere.com"
KB_PATH = os.path.join(os.path.dirname(__file__), "knowledge_base.json")
NEWS_INDEX = os.path.join(ROOT, "news.html")
ORG_LD = open(os.path.join(os.path.dirname(__file__), "org_entity.json"),
              encoding="utf-8").read().strip()
# 单一事实源：主题锚 + 硬件 meta 从脚本源派生，禁止在本生成器内硬编码
THEME = json.load(open(os.path.join(os.path.dirname(__file__), "theme.json"),
                       encoding="utf-8"))
DEVICE_CFG = json.load(open(os.path.join(os.path.dirname(__file__), "device_meta.json"),
                            encoding="utf-8"))
THEME_EN = THEME["theme_en"]
THEME_ZH = THEME["theme_zh"]

# 与 inject_device_meta.py build_block 完全一致的 DEVICE-META 标记块
DEVICE_BEGIN = "<!-- DEVICE-META:BEGIN -->"
DEVICE_END = "<!-- DEVICE-META:END -->"


def device_meta_block():
    """从 device_meta.json 生成硬件 meta 块（顺序固定，与 inject_device_meta.py 一致）。"""
    rows = [
        ('theme-color', DEVICE_CFG['theme_color']),
        ('format-detection', DEVICE_CFG['format_detection']),
        ('color-scheme', DEVICE_CFG['color_scheme']),
        ('apple-mobile-web-app-capable', DEVICE_CFG['apple_mobile_web_app_capable']),
        ('apple-mobile-web-app-status-bar-style',
         DEVICE_CFG['apple_mobile_web_app_status_bar_style']),
        ('apple-mobile-web-app-title', DEVICE_CFG['apple_mobile_web_app_title']),
        ('mobile-web-app-capable', DEVICE_CFG['mobile_web_app_capable']),
    ]
    lines = [DEVICE_BEGIN]
    for name, value in rows:
        lines.append(f'<meta name="{name}" content="{value}">')
    lines.append(DEVICE_END)
    return "\n".join(lines) + "\n"

KB = json.load(open(KB_PATH, encoding="utf-8"))
TOPICS = []
CAT_BY_ID = {}
for _c in KB["categories"]:
    for _t in _c["topics"]:
        TOPICS.append(_t)
        CAT_BY_ID[_t["id"]] = _c


def esc(s):
    return html.escape(html.unescape(s), quote=True)


def page_url(slug):
    return f"{SITE}/{slug}"


# ---- Shared chrome: identical to existing news posts (no CTA/tracking change) ----
TOPBAR_NAV = '''<div class="topbar"><span data-zh="⚓ <b>48 小时报价</b>">⚓ <b>48h quote</b></span><span data-zh="🏭 <b>20+ 家认证工厂</b>">🏭 <b>20+ vetted factories</b></span><span data-zh="📦 <b>500 件起订</b>">📦 <b>500 pcs MOQ</b></span><span data-zh="📑 <b>完整出口单证</b>">📑 <b>Full export docs</b></span></div>
<nav class="mainnav"><div class="container">
  <div class="brand" data-zh="Anchormere <small>锚泊 · 中国采购合作伙伴</small>">Anchormere <small>锚泊 · 中国采购合作伙伴</small></div>
  <a class="nav" href="index.html" data-zh="首页">Home</a><a class="nav" href="rack-accessories.html" data-zh="机架配件">Rack Accessories</a>
  <a class="nav" href="cable-management.html" data-zh="线缆管理">Cable Mgmt</a><a class="nav" href="consumer-smart-electronics.html" data-zh="消费与智能电子">Consumer</a><a class="nav" href="smart-toys-devices.html" data-zh="智能玩具与设备">Toys &amp; Devices</a><a class="nav" href="capabilities.html" data-zh="供应能力">Capabilities</a>
  <a class="nav" href="certifications.html" data-zh="认证说明">Certifications</a>
  <a class="nav" href="about.html" data-zh="关于我们">About</a>  <a class="nav" href="faq.html" data-zh="常见问题">FAQ</a>
  <a class="nav" href="supply-base.html" data-zh="供应基地">Supply Base</a>
  <a class="nav" href="news.html" data-zh="业务知识">Knowledge</a>
  <a class="btn-quote" href="contact.html" data-zh="获取报价">Request a Quote</a>
</div></nav>'''

FOOTER = '''<footer><div class="container">
  <div class="cols">
    <div><h4 data-zh="Anchormere 锚泊 · 中国采购合作伙伴">Anchormere 锚泊 · 中国采购合作伙伴</h4><ul><li data-zh="中国采购合作伙伴 · OEM · 采购 · 联合制造 · 大湾区">China sourcing partner · OEM · sourcing · joint manufacturing · Greater Bay Area</li><li data-zh="中国 · 大湾区">Greater Bay Area, China</li><li>中国广东深圳市光明区特发工业园B座</li></ul></div>
    <div><h4 data-zh="产品">Products</h4><ul><li><a href="rack-accessories.html" data-zh="机架配件">Rack Accessories</a></li><li><a href="cable-management.html" data-zh="线缆管理">Cable Management</a></li><li><a href="consumer-smart-electronics.html" data-zh="消费与智能电子">Consumer &amp; Smart Electronics</a></li><li><a href="smart-toys-devices.html" data-zh="智能玩具与设备">Smart Toys &amp; Devices</a></li><li><a href="supply-base.html" data-zh="供应基地">Supply Base</a></li></ul></div>
    <div><h4 data-zh="公司">Company</h4><ul><li><a href="about.html" data-zh="关于我们">About</a></li><li><a href="capabilities.html" data-zh="供应能力">Capabilities</a></li><li><a href="certifications.html" data-zh="认证说明">Certifications</a></li><li><a href="faq.html" data-zh="常见问题">FAQ</a></li>
      <li><a href="process.html" data-zh="合作流程">Process</a></li><li><a href="quality.html" data-zh="品质管控">Quality</a></li><li><a href="shipping.html" data-zh="包装物流">Shipping</a></li></ul></div>
    <div><h4 data-zh="法律">Legal</h4><ul><li data-zh="运营主体：深圳森亚实业有限公司（Shenzhen Senya Industrial Co., Ltd.）">Operator: 深圳森亚实业有限公司 (Shenzhen Senya Industrial Co., Ltd.)</li><li data-zh="商标：Anchormere / Buyeex">Trade mark: Anchormere / Buyeex</li></ul></div>
  </div>
  <p style="margin-top:20px;text-align:center;color:var(--surface)" data-zh="© 2026 Anchormere · 由深圳森亚实业有限公司运营">© 2026 Anchormere · Operated by 深圳森亚实业有限公司</p>
  <p style="margin-top:6px;text-align:center;color:var(--surface);font-size:12px;opacity:.75" data-zh="最后更新：{LAST}">Last updated: {LAST}</p>
</div><p style="text-align:center;margin-top:10px;font-size:12px"><a href="privacy.html" data-zh="隐私政策">Privacy Policy</a> · <a href="terms.html" data-zh="服务条款">Terms &amp; Conditions</a></p>
</footer>
<a class="wa-float" href="https://wa.me/8619068984158" data-zh="💬 WhatsApp 咨询">💬 WhatsApp</a>'''


def head(title_en, title_zh, desc_en, desc_zh, url, og_image, page_type="article", last=None):
    return f'''<!DOCTYPE html><html lang="en"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
{device_meta_block()}<title>{esc(title_en)} | Anchormere</title>
<meta name="title-zh" content="{esc(title_zh)} | Anchormere 锚泊">
<meta name="card-title" content="{esc(title_en)}">
<meta name="card-title-zh" content="{esc(title_zh)}">
<meta name="content-kind" content="knowledge">
<meta name="description" content="{esc(desc_en)}">
<meta name="desc-zh" content="{esc(desc_zh)}">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="en" href="{url}">
<link rel="alternate" hreflang="x-default" href="{url}">
<meta property="og:type" content="{page_type}">
<meta property="og:site_name" content="Anchormere">
<meta property="og:locale" content="en_US">
<meta property="og:title" content="{esc(title_en)} | Anchormere">
<meta property="og:description" content="{esc(desc_en)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/assets/img/{og_image}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title_en)} | Anchormere">
<meta name="twitter:description" content="{esc(desc_en)}">
<meta name="twitter:image" content="{SITE}/assets/img/{og_image}">
<link rel="stylesheet" href="assets/style.css">
<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="assets/consent.css">
<script defer src="assets/consent.js"></script>
</head><body>
'''


def build_knowledge_post(topic, today):
    cat = CAT_BY_ID[topic["id"]]
    slug = f"knowledge-{topic['id']}"
    url = page_url(slug)
    title_en = topic["en"]
    title_zh = topic["zh"]
    desc_en = topic["points_en"][0]
    desc_zh = topic["points_zh"][0]
    last = today.strftime("%Y-%m-%d")

    # JSON-LD: Article + FAQPage + BreadcrumbList + Organization (no Product/Offer)
    article = {
        "@context": "https://schema.org", "@type": "Article",
        "headline": title_en,
        "description": html.unescape(desc_en[:200]),
        "datePublished": "2026-12-07",
        "dateModified": last,
        "author": {"@type": "Organization", "name": "Anchormere"},
        "publisher": {"@type": "Organization", "name": "Anchormere"},
        "mainEntityOfPage": url,
        "about": {"@type": "Thing", "name": cat["en"]},
    }
    faq = {
        "@context": "https://schema.org", "@type": "FAQPage",
        "mainEntity": [{
            "@type": "Question",
            "name": f"{title_en} — what should a buyer check?",
            "acceptedAnswer": {"@type": "Answer", "text": " ".join(topic["points_en"])},
        }],
    }
    bread = {
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Knowledge", "item": SITE + "/news"},
            {"@type": "ListItem", "position": 3, "name": title_en, "item": url},
        ],
    }
    ld = "\n".join(
        '<script type="application/ld+json">' + json.dumps(x, ensure_ascii=False) + '</script>'
        for x in (article, faq, bread)
    ) + f"\n<script type=\"application/ld+json\">{ORG_LD}</script>"

    # body
    points_en = "\n".join(f"    <li>{esc(p)}</li>" for p in topic["points_en"])
    points_zh = "\n".join(f"    <li class=\"cn\">{esc(p)}</li>" for p in topic["points_zh"])
    links = []
    for lk in topic["links"]:
        lab = lk.replace('.html', '').replace('-', ' ').title()
        links.append(f'<a href="{lk}" data-zh="{esc(lab)}">{esc(lab)}</a>')
    links_html = " · ".join(links)

    h = head(title_en, title_zh, desc_en, desc_zh, url, "warehouse.jpg", "article", last)
    # inject LD right before </head>
    h = h.replace("</head>", f"{ld}\n</head>")

    body = f'''{TOPBAR_NAV}
<section class="l1"><div class="container">
  <div class="crumb"><a href="index.html" data-zh="首页">Home</a> / <a href="news.html" data-zh="业务知识">Knowledge</a> / <span data-zh="{esc(cat['zh'])}">{esc(cat['en'])}</span></div>
  <div class="eyebrow" data-zh="{esc(THEME_ZH)} · {esc(cat['zh'])}">{esc(THEME_EN)} · Knowledge · {esc(cat['en'])}</div>
  <h1 data-zh="{esc(title_zh)}">{esc(title_en)}</h1>
  <p class="lead">{esc(desc_en)}</p>
  <p class="cn">{esc(desc_zh)}</p>
  <h2 data-zh="要点">What to check</h2>
  <ol>
{points_en}
{points_zh}
  </ol>
  <h2 data-zh="专有名词">Key term</h2>
  <div style="background:var(--surface);border-left:3px solid var(--ink-soft);padding:12px 16px;margin:14px 0;border-radius:0 6px 6px 0">
    <b data-zh="术语：{esc(topic['term_en'])}">Term: {esc(topic['term_en'])}</b>
    <p style="margin:4px 0 0">{esc(topic['term_def_en'])}</p>
    <p class="cn" style="margin:3px 0 0">{esc(topic['term_def_zh'])}</p>
  </div>
  <div style="background:var(--surface);border-left:4px solid var(--accent);padding:14px 18px;margin:18px 0;border-radius:0 8px 8px 0">
    <b data-zh="买家提示">Buyer tip</b>
    <p style="margin:4px 0 0">{esc(topic['tip_en'])}</p>
    <p class="cn" style="margin:3px 0 0">{esc(topic['tip_zh'])}</p>
  </div>
  <h2 data-zh="相关主题">Related</h2>
  <p>{links_html}</p>
  <div style="background:var(--surface);border-left:4px solid var(--ink-soft);padding:14px 18px;margin:18px 0;border-radius:0 8px 8px 0">
    <b data-zh="把这份清单用于你的下一个 RFQ 吗？">Put this checklist to work on your next RFQ?</b> <span data-zh="把产品规格发给我们，48 小时内拿到书面报价。">Send us your spec and get a written quote within 48 hours.</span> <a href="contact.html" data-zh="获取报价 →">Request a Quote →</a>
  </div>
</div></section>
{FOOTER.replace('{LAST}', last)}
<script defer src="assets/lang.js"></script>
</body></html>
'''
    return slug + ".html", h + body


def category_cards():
    """Static cards for all 4 categories on the index."""
    out = []
    for c in KB["categories"]:
        cards = []
        for t in c["topics"]:
            cards.append(
                f'      <div class="card">\n'
                f'        <div style="font-size:12px;color:var(--ink-soft);letter-spacing:.5px;text-transform:uppercase;margin-bottom:6px" data-zh="业务知识">{esc(c["en"])}</div>\n'
                f'        <h3 data-zh="{esc(t["zh"])}">{esc(t["en"])}</h3>\n'
                f'        <p data-zh="{esc(t["points_zh"][0])}">{esc(t["points_en"][0])}</p>\n'
                f'        <a href="knowledge-{t["id"]}.html" data-zh="阅读全文 →">Read more →</a>\n'
                f'      </div>\n'
            )
        out.append(
            f'  <h2 data-zh="{esc(c["zh"])}">{esc(c["en"])}</h2>\n'
            f'  <div class="grid">\n' + "".join(cards) + f'  </div>\n'
        )
    return "\n".join(out)


def build_index(today):
    """Rebuild /news as the business-knowledge hub with a rotating daily focus."""
    focus = TOPICS[today.toordinal() % len(TOPICS)]
    focus_cat = CAT_BY_ID[focus["id"]]
    last = today.strftime("%Y-%m-%d")
    url = page_url("news")

    title_en = "Sourcing Knowledge Base"
    title_zh = "中国供应链业务知识库"
    desc_en = "Practical buyer knowledge on sourcing, quality control, trade documentation and Greater Bay Area supply chains — written by people who do the work."
    desc_zh = "面向买家的实用业务知识：采购流程、质量检验、贸易单证与大湾区供应链——由一线实践者撰写。"

    bread = {
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Knowledge", "item": url},
        ],
    }
    ld = ('<script type="application/ld+json">' + ORG_LD + '</script>\n'
          '<script type="application/ld+json">' + json.dumps(bread, ensure_ascii=False) + '</script>')

    h = head(title_en, title_zh, desc_en, desc_zh, url, "office-team.jpg", "website", last)
    h = h.replace("</head>", f"{ld}\n</head>")

    focus_html = f'''<section class="l1"><div class="container">
  <div class="eyebrow" data-zh="今日知识 · {last}">Knowledge of the day · {last}</div>
  <h2 data-zh="{esc(focus['zh'])}">{esc(focus['en'])}</h2>
  <p data-zh="{esc(focus['points_zh'][0])}">{esc(focus['points_en'][0])}</p>
  <p style="color:var(--slate);font-size:13px" data-zh="分类：{esc(focus_cat['zh'])}">Category: {esc(focus_cat['en'])}</p>
  <a href="knowledge-{focus['id']}.html" data-zh="阅读全文 →">Read the full note →</a>
</div></section>
'''
    section = f'''<section class="l0"><div class="container">
  <div class="eyebrow" data-zh="中国供应链专业服务商 · 业务知识">Your China Supply Chain Partner · Knowledge</div>
  <h1 data-zh="{esc(title_zh)}">{esc(title_en)}</h1>
  <p class="lead" data-zh="{esc(desc_zh)}">{esc(desc_en)}</p>
</div></section>
'''
    body = (TOPBAR_NAV + section + focus_html
            + '<section class="l0"><div class="container">\n' + category_cards() + '</div></section>\n'
            + FOOTER.replace('{LAST}', last)
            + '\n<script defer src="assets/lang.js"></script>\n</body></html>\n')
    return h + body


def main():
    today = datetime.datetime.utcnow().date()
    generated = 0
    for t in TOPICS:
        fn, doc = build_knowledge_post(t, today)
        if io_util.write_if_changed(os.path.join(ROOT, fn), doc):
            generated += 1
    idx = build_index(today)
    idx_changed = io_util.write_if_changed(NEWS_INDEX, idx)
    print(f"knowledge pages: {generated} new/changed of {len(TOPICS)}")
    print(f"news.html (knowledge hub): {'updated' if idx_changed else 'unchanged'}")
    print(f"today's focus: {TOPICS[today.toordinal() % len(TOPICS)]['id']}")


if __name__ == "__main__":
    main()
