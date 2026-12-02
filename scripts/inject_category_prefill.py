#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
幂等：为品类页正文区的询价 CTA 注入 ?category=<slug> 参数，
与 contact.html 的 URL 预填机制联动——买家从品类页点进来已预填产品线。

规则（保守，只动正文，不动导航/页脚通用 CTA）：
  - 目标页面：显式清单 CATEGORY_PAGES（5 个品类页）
  - 只处理 <NAV:END> 与 <footer 之间（正文区）的 href="/contact"
  - 已有 ?category= 的跳过（幂等）
  - 不改 nav 的 Request a Quote、footer 的通用链接
  - 不改 protected 文件（contact.html 等）

CI 位置：在 inject_social_domains 之后、govern_news_theme 之前。
"""
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# 品类页文件名(slug) → 预填参数值（与 contact.html aliases 一致）
CATEGORY_PAGES = {
    "rack-accessories.html": "rack-accessories",
    "cable-management.html": "cable-management",
    "consumer-smart-electronics.html": "consumer-smart-electronics",
    "smart-toys-devices.html": "smart-toys-devices",
    "smart-home-iot.html": "smart-home-iot",
}

HREF_CONTACT = re.compile(r'href="/contact(?:\?[^"]*)?"')


def inject_page(path, slug):
    text = open(path, encoding="utf-8").read()
    nav_end = text.find("NAV:END")
    footer = text.find("<footer")
    if nav_end < 0 or footer < 0 or footer <= nav_end:
        return 0, "skip(no-boundary)"

    head = text[:nav_end]
    body = text[nav_end:footer]
    tail = text[footer:]

    count = [0]

    def repl(m):
        href = m.group(0)
        if "category=" in href:
            return href  # 幂等
        count[0] += 1
        return 'href="/contact?category=%s"' % slug

    new_body = HREF_CONTACT.sub(repl, body)
    if count[0] == 0:
        return 0, "ok(already)"
    new_text = head + new_body + tail
    with open(path, "w", encoding="utf-8") as f:
        f.write(new_text)
    return count[0], "ok"


def main():
    total = 0
    changed = []
    for fn, slug in CATEGORY_PAGES.items():
        path = os.path.join(ROOT, fn)
        if not os.path.exists(path):
            continue
        n, status = inject_page(path, slug)
        if n:
            total += n
            changed.append(fn)
        print("[category-prefill] %-34s +%d (%s)" % (fn, n, status))
    print("[category-prefill] 注入 %d 处，涉及 %d 页" % (total, len(changed)))


if __name__ == "__main__":
    main()
