#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多形态硬件适配 head 元信息注入器（换模型不依赖聊天记录）
==========================================================
制度依据：DESIGN-SYSTEM.md v1.2 第 4.6 节「硬件适配参数强制契约」。

为什么需要脚本化：
  viewport 之外，移动端浏览器/桌面 PWA 还读取 theme-color、format-detection、
  apple-mobile-web-app-* 等 head 元信息。这些参数决定地址栏配色、电话/邮箱误识别、
  添加到主屏后的启动形态。手工逐页改 218 个 HTML 必然遗漏，故统一由本脚本注入。

单一事实源：scripts/device_meta.json（值与 DESIGN-SYSTEM.md §4.6 表一致）。
  改参数 → 只改 json + 规范表 → 重跑本脚本 → 重跑 verify_device.py。

幂等：BEGIN/END 标记块整段替换；内容相同经 io_util.write_final 跳过写盘
  （不产生 mtime 漂移、不触发无意义部署）。
可逆：--rollback 移除所有标记块，字节级回到注入前。
范围：遵守 io_util.selected()，WORKAREA_FILES 可限定本次只处理指定页面。

用法：
  python3 scripts/inject_device_meta.py            # 注入/刷新
  python3 scripts/inject_device_meta.py --rollback # 移除
  python3 scripts/verify_device.py                 # 闸门核对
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
BLOCK_RE = re.compile(re.escape(BEGIN) + r".*?" + re.escape(END) + r"\n?", re.S)


def build_block(cfg):
    """按配置生成固定顺序的 meta 块（顺序固定 → diff 可预期）。"""
    rows = [
        ('theme-color', cfg['theme_color']),
        ('format-detection', cfg['format_detection']),
        ('color-scheme', cfg['color_scheme']),
        ('apple-mobile-web-app-capable', cfg['apple_mobile_web_app_capable']),
        ('apple-mobile-web-app-status-bar-style',
         cfg['apple_mobile_web_app_status_bar_style']),
        ('apple-mobile-web-app-title', cfg['apple_mobile_web_app_title']),
        ('mobile-web-app-capable', cfg['mobile_web_app_capable']),
    ]
    lines = [BEGIN]
    for name, value in rows:
        lines.append('<meta name="%s" content="%s">' % (name, value))
    lines.append(END)
    return "\n".join(lines) + "\n"


def process_file(path, block, rollback):
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    if "</head>" not in text:
        return False, "no </head>"
    if rollback:
        new = BLOCK_RE.sub("", text)
    elif BEGIN in text:
        new = BLOCK_RE.sub(lambda _m: block, text)
    else:
        new = text.replace("</head>", block + "</head>", 1)
    if new == text:
        return False, "unchanged"
    io_util.write_final(path, new)
    return True, "written"


def main():
    rollback = "--rollback" in sys.argv
    with open(CFG, encoding="utf-8") as fh:
        cfg = json.load(fh)
    block = "" if rollback else build_block(cfg)
    files = sorted(glob.glob(os.path.join(ROOT, "*.html")))
    changed = 0
    skipped = 0
    for path in files:
        name = os.path.basename(path)
        if not io_util.selected(name):
            continue
        done, _why = process_file(path, block, rollback)
        changed += int(done)
        skipped += int(not done)
    action = "rollback" if rollback else "inject"
    print("[device-meta:%s] html=%d written=%d unchanged=%d" %
          (action, len(files), changed, skipped))
    return 0


if __name__ == "__main__":
    sys.exit(main())
