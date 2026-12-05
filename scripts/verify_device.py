#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多形态硬件适配闸门（静态、零依赖、换模型照跑）
================================================
制度依据：DESIGN-SYSTEM.md v1.2 第 4.6 节。

检查两类对象：
  A. 218 页 HTML head：viewport + 7 项硬件 meta（值与 device_meta.json 一致）
  B. assets/style.css：动态视口 / 深色锁定 / 安全区 / 触控反馈 / 横屏 / hover 隔离

不依赖浏览器、不依赖网络、不依赖历史对话。任何模型或开发者接手，只要：
  python3 scripts/verify_device.py
即可判定硬件适配是否合规；失败项会直接打印修复命令。

退出码：0 = 全通过；1 = 存在不合规。
"""
import os
import re
import sys
import json
import glob

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import io_util

ROOT = io_util.ROOT
CFG = os.path.join(ROOT, "scripts", "device_meta.json")
BEGIN = "<!-- DEVICE-META:BEGIN -->"
END = "<!-- DEVICE-META:END -->"

CSS_REQUIRED = [
    ":root{color-scheme:light}",
    "min-height:100vh",
    "min-height:100dvh",
    "touch-action:manipulation",
    "-webkit-tap-highlight-color:transparent",
    "env(safe-area-inset-left)",
    "env(safe-area-inset-right)",
    "env(safe-area-inset-bottom)",
    "@media(hover:hover) and (pointer:fine)",
    "@media(pointer:coarse)",
    "@media(prefers-reduced-motion:reduce)",
    "@media(orientation:landscape) and (max-height:500px)",
]


def main():
    with open(CFG, encoding="utf-8") as fh:
        cfg = json.load(fh)
    expected = [
        ('theme-color', cfg['theme_color']),
        ('format-detection', cfg['format_detection']),
        ('color-scheme', cfg['color_scheme']),
        ('apple-mobile-web-app-capable', cfg['apple_mobile_web_app_capable']),
        ('apple-mobile-web-app-status-bar-style',
         cfg['apple_mobile_web_app_status_bar_style']),
        ('apple-mobile-web-app-title', cfg['apple_mobile_web_app_title']),
        ('mobile-web-app-capable', cfg['mobile_web_app_capable']),
    ]
    checks = []
    files = sorted(glob.glob(os.path.join(ROOT, "*.html")))

    # A1 viewport（与 verify_seo 4i 同源要求，独立复核）
    bad = []
    for path in files:
        with open(path, encoding="utf-8") as fh:
            t = fh.read()
        if ('name="viewport"' not in t or 'width=device-width' not in t
                or 'initial-scale=1.0' not in t):
            bad.append(os.path.basename(path))
    checks.append(("viewport 全站正确（width=device-width, initial-scale=1.0）",
                   not bad, "%d/%d 页" % (len(files) - len(bad), len(files)),
                   "缺: " + ", ".join(bad[:5]) if bad else ""))

    # A2 标记块存在且唯一
    bad = []
    for path in files:
        with open(path, encoding="utf-8") as fh:
            t = fh.read()
        if t.count(BEGIN) != 1 or t.count(END) != 1:
            bad.append(os.path.basename(path))
    checks.append(("DEVICE-META 标记块全站唯一", not bad,
                   "%d/%d 页" % (len(files) - len(bad), len(files)),
                   "缺/重复: " + ", ".join(bad[:5]) if bad else ""))

    # A3 每项 meta 值精确匹配配置
    for name, value in expected:
        needle = '<meta name="%s" content="%s">' % (name, value)
        bad = []
        for path in files:
            with open(path, encoding="utf-8") as fh:
                t = fh.read()
            if needle not in t:
                bad.append(os.path.basename(path))
        checks.append(("meta %s = %s" % (name, value), not bad,
                       "%d/%d 页" % (len(files) - len(bad), len(files)),
                       "不符: " + ", ".join(bad[:5]) if bad else ""))

    # A4 meta 块必须在 </head> 之前（否则浏览器不读）
    bad = []
    for path in files:
        with open(path, encoding="utf-8") as fh:
            t = fh.read()
        if BEGIN in t and t.find(BEGIN) > t.find("</head>"):
            bad.append(os.path.basename(path))
    checks.append(("DEVICE-META 块位于 </head> 内", not bad,
                   "%d/%d 页" % (len(files) - len(bad), len(files)),
                   "位置错误: " + ", ".join(bad[:5]) if bad else ""))

    # B CSS 硬件形态规则
    css_path = os.path.join(ROOT, "assets", "style.css")
    with open(css_path, encoding="utf-8") as fh:
        css = fh.read()
    for rule in CSS_REQUIRED:
        checks.append(("CSS 含 " + rule, rule in css, "",
                       "缺该规则" if rule not in css else ""))

    # 输出
    print("\n============ 多形态硬件适配闸门 ============")
    print("静态检查 | HTML %d 页 | CSS 1 文件 | 规则 %d 项" %
          (len(files), len(checks)))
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
        print("修复：先改 scripts/device_meta.json 或 assets/style.css，"
              "再跑 python3 scripts/inject_device_meta.py，最后重跑本闸门。")
    else:
        print("结论：移动/平板/桌面/横屏/深色偏好全形态硬件参数齐备，"
              "换模型只需跑本闸门即可自检。")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
