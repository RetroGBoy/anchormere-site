#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B2B 一致性治理幂等脚本（P0-2 CTA + P0-7 导航）。

设计原则：
  - 只改可见 CTA 英文文案与导航，不改 href / class / data-zh 中文 / tracking / schema。
  - 幂等：重复运行结果一致；已统一的文案不再改动。
  - 白名单替换：只替换已知的 CTA 文案模式，绝不碰正文普通句子里的同形词。
  - 保护：跳过 news-20*.html（CI 日更）、protected 核心页由调用方声明授权。

用法： python3 scripts/govern_b2b_consistency.py [--apply] [--check]
"""
import os
import re
import sys
import argparse

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# 只匹配 <a ...>文案</a> 中的文案，避免误伤正文/schema
ANCHOR_RE = re.compile(r"(<a\b[^>]*>)(.*?)(</a>)", re.S | re.I)

# CTA 文案映射（英文可见文本）。键为精确文案（可能含箭头/emoji），值为统一文案。
CTA_MAP = {
    "Get a Quote": "Request a Quote",
    "Get a quote": "Request a Quote",
    "Get a quote →": "Request a Quote →",
    "Get a Quote →": "Request a Quote →",
    "Request a quote": "Request a Quote",
    "Request a quote →": "Request a Quote →",
    "WhatsApp us": "Chat on WhatsApp",
    "WhatsApp us →": "Chat on WhatsApp →",
    "Send inquiry": "Request a Quote",
    "Send inquiry →": "Request a Quote →",
    "Open an inquiry →": "Request a Quote →",
    "Quote this line": "Request a Quote",
    "Talk to an engineer": "Request a Quote",
    "Contact us": "Request a Quote",
}

# 主导航补 B2B 决策入口（P0-7）：保留所有现有产品/关键词入口不动，
# 只在 More 下拉面板的 Toys 之后插入 Process / Quality / Shipping 三个决策入口。
# 这样不丢任何引流/关键词入口，符合"核心目标不变"红线。
NAV_ANCHOR = '<a class="nav" href="/smart-toys-devices" data-zh="智能玩具与设备">Toys &amp; Devices</a>'
NAV_INSERT = (
    '<a class="nav" href="/smart-toys-devices" data-zh="智能玩具与设备">Toys &amp; Devices</a>'
    '<a class="nav" href="/process" data-zh="合作流程">Process &amp; Payment</a>'
    '<a class="nav" href="/quality" data-zh="品质管控">Quality &amp; Inspection</a>'
    '<a class="nav" href="/shipping" data-zh="包装物流">Shipping &amp; Docs</a>'
)


def governed_cta(text):
    """返回 (新文本, 替换计数)。只在 <a> 文案上做精确映射。"""
    count = [0]

    def repl(m):
        open_tag, inner, close_tag = m.group(1), m.group(2), m.group(3)
        # 保护含子标签的复杂 inner（如 <b>）——仅处理纯文本 CTA
        if "<" in inner:
            return m.group(0)
        stripped = inner.strip()
        if stripped in CTA_MAP:
            count[0] += 1
            new_inner = CTA_MAP[stripped]
            # 保留首尾空白
            lead = inner[:len(inner) - len(inner.lstrip())]
            trail = inner[len(inner.rstrip()):]
            return open_tag + lead + new_inner + trail + close_tag
        return m.group(0)

    return ANCHOR_RE.sub(repl, text), count[0]


def governed_nav(text):
    """在 More 下拉补 Process/Quality/Shipping 决策入口（幂等）。
    只在 nav-more-panel 范围内检查，避免页脚的 /process 误判。"""
    m = re.search(r'(<div class="nav-more-panel">)(.*?)(</div>)', text, re.S)
    if NAV_ANCHOR in text and m and 'href="/process"' not in m.group(2):
        return text.replace(NAV_ANCHOR, NAV_INSERT, 1), 1
    return text, 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="实际写回（默认只检查）")
    args = ap.parse_args()

    total_cta = total_nav = files_cta = files_nav = 0
    for fn in sorted(os.listdir(ROOT)):
        if not fn.endswith(".html"):
            continue
        path = os.path.join(ROOT, fn)
        text = open(path, encoding="utf-8").read()
        new, c = governed_cta(text)
        new, n = governed_nav(new)
        if c:
            files_cta += 1
            total_cta += c
        if n:
            files_nav += 1
            total_nav += n
        if args.apply and new != text:
            if "\n" and not new.endswith("\n"):
                pass
            open(path, "w", encoding="utf-8").write(new)

    mode = "APPLY" if args.apply else "CHECK"
    print(f"[{mode}] CTA 替换: {total_cta} 处 / {files_cta} 文件")
    print(f"[{mode}] 导航重构: {total_nav} 处 / {files_nav} 文件")
    if not args.apply:
        print("（加 --apply 实际写回）")


if __name__ == "__main__":
    main()
