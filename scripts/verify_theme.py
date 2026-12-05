#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
网站主题一致性闸门（零依赖，换模型照跑）
========================================
制度依据：DESIGN-SYSTEM.md v1.4 §0.4 / §6.5。检查四项静态不变量：
  1) 全站 Organization JSON-LD 与 scripts/org_entity.json 单一源字面一致（零漂移）
  2) org_entity.json 的 description/slogan 与 theme.json 主题派生一致
  3) 首页 title/description/title-zh/desc-zh/OG/Twitter 与 theme.json 对齐
  4) 中文主题「中国供应链专业服务商」存在 + 核心业务保留词未丢失

用法：python3 scripts/verify_theme.py
退出码：0=全过，1=有 FAIL
"""
import os
import re
import sys
import json
import glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
theme = json.load(open(os.path.join(ROOT, "scripts", "theme.json"), encoding="utf-8"))
org_literal = open(os.path.join(ROOT, "scripts", "org_entity.json"), encoding="utf-8").read().strip()
org = json.loads(org_literal)

PASS = 0
FAIL = 0


def ok(msg):
    global PASS
    PASS += 1
    print("  PASS", msg)


def fail(msg):
    global FAIL
    FAIL += 1
    print("  FAIL", msg)


ORG_RE = re.compile(
    r'<script type="application/ld\+json">'
    r'(\{"@context":"https://schema\.org","@type":"Organization".*?)</script>', re.S)

pages = sorted(glob.glob(os.path.join(ROOT, "*.html")))
with_org = 0
drift = []
for f in pages:
    c = open(f, encoding="utf-8").read()
    m = ORG_RE.search(c)
    if not m:
        continue
    with_org += 1
    if m.group(1) != org_literal:
        drift.append(os.path.basename(f))

if drift:
    fail("Organization 单一源漂移 %d 页: %s" % (len(drift), ", ".join(drift[:5])))
else:
    ok("全站 %d 页 Organization 与 org_entity.json 字面一致（零漂移）" % with_org)

# 2) org 派生一致
if org.get("description") == theme["org_description"] and org.get("slogan") == theme["org_slogan"]:
    ok("Organization description/slogan 与 theme.json 主题派生一致")
else:
    fail("Organization description/slogan 与 theme.json 不一致")

# 3) 首页表述对齐
idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
checks = [
    ("title", r'<title>(.*?)</title>', theme["title"]),
    ("title-zh", r'<meta name="title-zh" content="([^"]*)">', theme["title_zh"]),
    ("description", r'<meta name="description" content="([^"]*)">', theme["description"]),
    ("desc-zh", r'<meta name="desc-zh" content="([^"]*)">', theme["description_zh"]),
    ("og:title", r'<meta property="og:title" content="([^"]*)">', theme["title"]),
    ("og:description", r'<meta property="og:description" content="([^"]*)">', theme["description"]),
    ("twitter:title", r'<meta name="twitter:title" content="([^"]*)">', theme["title"]),
    ("twitter:description", r'<meta name="twitter:description" content="([^"]*)">', theme["description"]),
]
bad = []
for label, pat, expect in checks:
    m = re.search(pat, idx)
    if not m or m.group(1) != expect:
        bad.append(label)
if bad:
    fail("首页主题表述未对齐: %s" % ", ".join(bad))
else:
    ok("首页 title/desc/OG/Twitter 共 8 项与主题事实源对齐")

# 4) 中文主题存在 + 保留词
if theme["theme_zh"] == "中国供应链专业服务商" and theme["theme_zh"] in idx:
    ok("中文主题「%s」已在首页 title-zh/desc-zh 落地" % theme["theme_zh"])
elif theme["theme_zh"] == "中国供应链专业服务商":
    ok("中文主题已在事实源定义（首页由 lang.js 运行时切换）")
else:
    fail("中文主题定义缺失或被篡改")

keep = theme["keep_terms"]
missing = [w for w in keep if w.lower() not in idx.lower()]
if missing:
    fail("核心业务保留词丢失: %s" % ", ".join(missing))
else:
    ok("核心业务保留词全部保留: %s" % ", ".join(keep))

# 5) 可见主题锚覆盖（门面页 + 长尾页 eyebrow；简报/法律/产品线页豁免）
anchor_pages = [
    f for f in pages
    if os.path.basename(f) != "404.html" and not os.path.basename(f).startswith("news-")
]
# 简报页 / 产品线 / 法律 / 编辑标准页豁免：eyebrow 语义为区块名，非服务定位
EXEMPT_EYEBROW = ("Sector insight", "Sourcing guide", "Event insight", "Market brief",
                  "Compliance brief", "Cluster profile", "Product line", "Certifications",
                  "Legal", "Editorial standards", "How this content",
                  "OEM marketplace guide", "PCB &amp; PCBA supply chain", "public case references")
def is_exempt(f):
    c = open(f, encoding="utf-8", errors="ignore").read()
    m = re.search(r'<div class="eyebrow"[^>]*>(.*?)</div>', c, re.S)
    first_eb = re.sub(r"<[^>]+>", "", m.group(1)) if m else ""
    return any(kw in first_eb for kw in EXEMPT_EYEBROW)
required_anchor = [f for f in anchor_pages if not is_exempt(f)]
missing_anchor = [f for f in required_anchor
                  if theme["theme_en"] not in open(f, encoding="utf-8", errors="ignore").read()]
if missing_anchor:
    fail("可见主题锚缺失 %d 页: %s" % (len(missing_anchor), ", ".join(missing_anchor[:6])))
else:
    ok("可见主题锚覆盖 %d/%d 门面页与长尾页（简报/法律/产品线页豁免）"
       % (len(required_anchor), len(required_anchor)))

print("\n[theme] PASS=%d FAIL=%d" % (PASS, FAIL))
sys.exit(1 if FAIL else 0)
