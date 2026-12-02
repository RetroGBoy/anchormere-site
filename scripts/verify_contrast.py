#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配色对比度验证器 (verify_contrast)
==================================
依据资料库《Anchormere UI 最佳配色方案》v1.0 + 2026-12-03 实测修正，
验证全站关键前景/背景组合是否满足 WCAG 2.1（正文≥4.5:1 / 非文字图形≥3:1）。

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

# (名称, 前景, 背景, WCAG 最低要求)
CHECKS = [
    ("主CTA白字",        "#FFFFFF", "#C4401F", 4.5),
    ("CTA hover白字",    "#FFFFFF", "#A83316", 4.5),
    ("浅底eyebrow/白",   "#816818", "#FFFFFF", 4.5),
    ("浅底eyebrow/paper", "#816818", "#F7F3EC", 4.5),
    ("深底eyebrow/ink",  "#E4C458", "#16283C", 4.5),
    ("正文 ink/paper",   "#16283C", "#F7F3EC", 4.5),
    ("次要 slate/白",    "#5B6B7C", "#FFFFFF", 4.5),
    ("次要 slate/paper2", "#5B6B7C", "#EFEADD", 4.5),
    ("表单边框/白",      "#99855B", "#FFFFFF", 3.0),
    ("表单边框/paper",   "#99855B", "#F7F3EC", 3.0),
    ("WhatsApp白字",     "#FFFFFF", "#0B7A3B", 4.5),
    ("receipt暖墨/白",   "#8C3A22", "#FFFFFF", 4.5),
    ("页脚次要/ink",     "#A9B8C9", "#16283C", 4.5),
    ("链接 fire/paper",  "#C4401F", "#F7F3EC", 4.5),
]

def main():
    ok = True
    for name, fg, bg, need in CHECKS:
        r = ratio(fg, bg)
        passed = r >= need
        ok = ok and passed
        print(f"{'PASS' if passed else 'FAIL'}  {name:22s} {r:5.2f}:1  (需≥{need})")
    print("\n✅ 全部通过，全站 WCAG AA 达标" if ok else "\n❌ 存在不达标项，请修正")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
