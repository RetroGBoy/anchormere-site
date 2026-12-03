#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配色对比度验证器 (verify_contrast)
==================================
依据资料库《品牌美学与全终端 UI 执行规范》FINAL（2026-12-03）：
单一冷墨蓝色相阶梯 + 唯一火红强调色，WCAG 2.1 AA（文字≥4.5:1 / 非文字≥3:1）。

零依赖，仅标准库。退出码：0=全通过 / 1=存在不达标。
用法：python3 scripts/verify_contrast.py
"""
import sys

def lum(hexc):
    h = hexc.lstrip('#')
    c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    c = [x/12.92 if x <= 0.03928 else ((x+0.055)/1.055)**2.4 for x in c]
    return 0.2126*c[0] + 0.7152*c[1] + 0.0722*c[2]

def ratio(a, b):
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)

C = {
    "ink": "#16283C", "ink-soft": "#304659", "slate": "#5B6B7C",
    "line": "#8291A0", "line-soft": "#D9E0E7", "surface": "#EDF1F5",
    "bg": "#F7F9FB", "accent": "#C4401F", "accent-hover": "#A83316",
    "white": "#FFFFFF",
}

# (名称, 前景, 背景, WCAG 最低要求)
CHECKS = [
    ("正文 ink/bg",            C["ink"],        C["bg"],     4.5),
    ("eyebrow ink-soft/bg",    C["ink-soft"],   C["bg"],     4.5),
    ("次要文字 slate/bg",      C["slate"],      C["bg"],     4.5),
    ("主CTA 白字/accent",      C["white"],      C["accent"], 4.5),
    ("CTA hover 白字/hover",   C["white"],      C["accent-hover"], 4.5),
    ("功能边框 line/white",    C["line"],       C["white"],  3.0),
    ("功能边框 line/bg",       C["line"],       C["bg"],     3.0),
    ("深底主文字 bg/ink",      C["bg"],         C["ink"],    4.5),
    ("深底次要 surface/ink",   C["surface"],    C["ink"],    4.5),
    ("交替底卡片 ink/surface", C["ink"],        C["surface"],4.5),
]

def main():
    ok = True
    for name, fg, bg, need in CHECKS:
        r = ratio(fg, bg)
        passed = r >= need
        ok = ok and passed
        print(f"{'PASS' if passed else 'FAIL'}  {name:24s} {r:6.2f}:1  (需≥{need})")
    print("\n✅ 全部通过，全站 WCAG AA 达标" if ok else "\n❌ 存在不达标项，请修正")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
