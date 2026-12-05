#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
网站主题注入器（换模型不依赖聊天记录）
=====================================
制度依据：DESIGN-SYSTEM.md v1.4 第 0.4 / 6.5 节「网站主题唯一定义」。

单一事实源：scripts/theme.json（对外主题表述）+ scripts/org_entity.json
（Organization 结构化数据）。改主题 → 只改这两个 json + 规范表 → 重跑本脚本
→ 重跑 verify_theme.py。

注入内容：
  1) 全站 218 页 Organization JSON-LD 整块替换为 org_entity.json 唯一源
     （217 页含 Organization，404 无；整块替换避免逐字段漂移）。
  2) 首页 title / title-zh / description / desc-zh / og:title /
     og:description / twitter:title / twitter:description / BreadcrumbList 名称
     按 theme.json 对齐（保留 China sourcing partner 核心业务词）。

幂等：内容相同经 io_util.write_final 跳过写盘（不产生 mtime 漂移）。
范围：遵守 io_util.selected()（未设 WORKAREA_FILES 时全量）。

用法：
  python3 scripts/inject_theme.py          # 注入/刷新
  python3 scripts/verify_theme.py          # 闸门核对
"""
import os
import re
import sys
import json
import glob

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import io_util

ROOT = io_util.ROOT
THEME_JSON = os.path.join(ROOT, "scripts", "theme.json")
ORG_JSON = os.path.join(ROOT, "scripts", "org_entity.json")

ORG_RE = re.compile(
    r'<script type="application/ld\+json">'
    r'\{"@context":"https://schema\.org","@type":"Organization".*?</script>',
    re.S)


def sync_org(text, org_literal):
    """整块替换 Organization JSON-LD 为唯一源。"""
    new = '<script type="application/ld+json">%s</script>' % org_literal
    return ORG_RE.sub(lambda _m: new, text)


def sync_home(text, theme):
    """首页主题表述对齐：title/desc/OG/Twitter/Breadcrumb 名称。"""
    t = theme["title"]
    tz = theme["title_zh"]
    d = theme["description"]
    dz = theme["description_zh"]
    replacements = [
        (r'<title>.*?</title>', '<title>%s</title>' % t),
        (r'<meta name="title-zh" content="[^"]*">',
         '<meta name="title-zh" content="%s">' % tz),
        (r'<meta name="description" content="[^"]*">',
         '<meta name="description" content="%s">' % d),
        (r'<meta name="desc-zh" content="[^"]*">',
         '<meta name="desc-zh" content="%s">' % dz),
        (r'<meta property="og:title" content="[^"]*">',
         '<meta property="og:title" content="%s">' % t),
        (r'<meta property="og:description" content="[^"]*">',
         '<meta property="og:description" content="%s">' % d),
        (r'<meta name="twitter:title" content="[^"]*">',
         '<meta name="twitter:title" content="%s">' % t),
        (r'<meta name="twitter:description" content="[^"]*">',
         '<meta name="twitter:description" content="%s">' % d),
        # BreadcrumbList 第二项名称与 title 对齐（保留 GBA 后缀由 seo_inject 生成）
        (r'("item"\s*:\s*"https://anchormere\.com/"\}\])',
         r'\1'),
    ]
    out = text
    for pat, rep in replacements[:-1]:
        out = re.sub(pat, rep, out, count=1)
    # BreadcrumbList 的 name 字段（首页第二项）单独替换
    bc_name = re.search(r'"@type"\s*:\s*"BreadcrumbList"', out)
    if bc_name:
        out = re.sub(
            r'("itemListElement"\s*:\s*\[.*?"name"\s*:\s*")[^"]*(",\s*"item"\s*:\s*"https://anchormere\.com/"\s*\}\s*\])',
            lambda m: m.group(1) + t + m.group(2),
            out, count=1, flags=re.S)
    return out


def main():
    theme = json.load(open(THEME_JSON, encoding="utf-8"))
    org_literal = open(ORG_JSON, encoding="utf-8").read().strip()
    files = sorted(glob.glob(os.path.join(ROOT, "*.html")))
    changed = 0
    for path in files:
        name = os.path.basename(path)
        if not io_util.selected(name):
            continue
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        out = sync_org(text, org_literal)
        if name == "index.html":
            out = sync_home(out, theme)
        if out != text:
            io_util.write_final(path, out)
            changed += 1
    print("[theme:inject] html=%d written=%d" % (len(files), changed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
