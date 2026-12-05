#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
全站内容垂直化闸门（静态、零依赖、换模型照跑）
================================================
制度依据：DESIGN-SYSTEM.md v1.3「全站内容垂直化强制契约」。

核心业务：面向海外采购商/品牌商/贸易商的代采、OEM、ODM、批量采购、多 SKU 集采拼柜。

检查四件事（全站静态不变量）：
  A. 导航服务优先：218 页 NAV 块含四项核心业务服务 href（代采/OEM/ODM/集采拼柜）
  B. 业务定位锚：核心静态页含至少一个核心业务定位词（accountable/sourcing partner 等）
  C. 禁用措辞清零：业绩暗示、品类当主业、B2C 语气词全站为 0
  D. 核心服务页可达：四类服务落点文件存在

不依赖浏览器/网络/历史对话。任何模型接手跑本脚本即可判定内容垂直化是否达标。
退出码：0 = 全通过；1 = 存在不合规。
"""
import os
import re
import glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# A. 四项核心业务服务落点（与 nav_source.json primary 一致）
SERVICE_HREFS = ["/china-sourcing-agent", "/oem-manufacturer-china",
                 "/odm-factory-guangdong", "/shipping"]
SERVICE_FILES = ["china-sourcing-agent.html", "oem-manufacturer-china.html",
                 "odm-factory-guangdong.html", "shipping.html"]

# B. 业务定位锚（任一命中即视为该页有核心业务定位）
POSITIONING = re.compile(
    r'one engineer|accountable|China sourcing partner|sourcing &amp; procurement|'
    r'named engineer|代采|集采|联合制造|端到端', re.I)

# C. 禁用措辞（业绩暗示 / 品类当主业 / B2C 促销语气）
BANNED = [
    re.compile(r'category best[- ]seller', re.I),
    re.compile(r'we lead in (AI )?data[- ]center', re.I),
    re.compile(r"world'?s leading", re.I),
    re.compile(r'\b#1 manufacturer\b', re.I),
    re.compile(r'\b下单立减\b|\b限时折扣\b|\bshop now\b|\bbuy now\b', re.I),
]


def main():
    htmls = sorted(glob.glob(os.path.join(ROOT, "*.html")))
    names = [os.path.basename(p) for p in htmls]
    news = [n for n in names if n.startswith("news-")]
    core = [n for n in names if not n.startswith("news-")]
    checks = []

    page_cache = {}
    for n in names:
        with open(os.path.join(ROOT, n), encoding="utf-8") as fh:
            page_cache[n] = fh.read()

    # A 导航服务优先（全站，含新闻页——注入器覆盖全站）
    nav_block = re.compile(r"<!-- NAV:BEGIN -->(.*?)<!-- NAV:END -->", re.S)
    bad = []
    for n in names:
        m = nav_block.search(page_cache[n])
        body = m.group(1) if m else ""
        missing = [h for h in SERVICE_HREFS if h not in body]
        if missing:
            bad.append(n)
    checks.append(("导航服务优先（四项核心业务 href 全站一致）", not bad,
                   "%d/%d 页" % (len(names) - len(bad), len(names)),
                   "缺服务入口: " + ", ".join(bad[:5]) if bad else ""))

    # B 业务定位锚（核心静态页，排除 legal/404）
    skip = {"404.html", "privacy.html", "terms.html", "editorial-standards.html"}
    target = [n for n in core if n not in skip]
    no_anchor = [n for n in target if not POSITIONING.search(page_cache[n])]
    checks.append(("核心页业务定位锚覆盖", not no_anchor,
                   "%d/%d 页" % (len(target) - len(no_anchor), len(target)),
                   "缺定位锚: " + ", ".join(no_anchor[:5]) if no_anchor else ""))

    # C 禁用措辞清零（全站）
    banned_hits = []
    for n in names:
        for pat in BANNED:
            if pat.search(page_cache[n]):
                banned_hits.append((n, pat.pattern))
    checks.append(("禁用措辞清零（业绩暗示/品类当主业/促销语气）", not banned_hits,
                   "0 命中" if not banned_hits else "%d 命中" % len(banned_hits),
                   ", ".join("%s(%s)" % x for x in banned_hits[:4]) if banned_hits else ""))

    # D 核心服务页可达
    missing_files = [f for f in SERVICE_FILES
                     if not os.path.isfile(os.path.join(ROOT, f))]
    checks.append(("核心服务页文件可达", not missing_files,
                   "%d/%d" % (len(SERVICE_FILES) - len(missing_files), len(SERVICE_FILES)),
                   "缺: " + ", ".join(missing_files) if missing_files else ""))

    print("\n============ 全站内容垂直化闸门 ============")
    print("静态检查 | HTML %d 页（核心 %d / 新闻 %d）" % (len(names), len(core), len(news)))
    passed = 0
    for label, ok, count, detail in checks:
        if ok:
            passed += 1
            print("  [PASS] %s %s" % (label, count))
        else:
            print("  [FAIL] %s %s %s" % (label, count, detail))
    failed = len(checks) - passed
    print("PASS=%d FAIL=%d" % (passed, failed))
    if failed:
        print("修复：改 nav_source.json / 页面文案后，跑 inject_nav.py 重注入，再跑本闸门。")
    else:
        print("结论：全站导航服务优先、业务定位锚齐备、禁用措辞清零，核心业务垂直化达标。")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
