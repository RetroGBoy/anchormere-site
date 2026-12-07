#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
主题锚可见文案注入器（换模型不依赖聊天记录）
============================================
制度依据：DESIGN-SYSTEM.md v1.4 §0.4 / §6.5。

问题背景：主题此前只存在于 title / Organization JSON-LD（结构化数据），
买家在正文看不到。本脚本把主题锚落到 hero 首 eyebrow（第一眼可见位置），
中英双语，从 theme.json 派生，禁止硬编码。

覆盖范围（语义匹配，避免误伤简报/法律/产品线页）：
  1) 44 长尾页 eyebrow「Greater Bay Area OEM sourcing / 大湾区 OEM 采购」
     → 升级为「Your China Supply Chain Partner · GBA OEM sourcing」；
     同步改 longtail.py 模板，重跑生成器不回退。
  2) 首页 eyebrow「China Sourcing · OEM · ODM · Greater Bay Area」
     → 前置主题锚。
  3) 4 服务页 eyebrow「Greater Bay Area OEM sourcing」（手写页）同样升级。
  4) 知识页 eyebrow「Knowledge · {分类}」→ 前置主题锚（通用规则，见 process 末尾）。
     与 knowledge_digest.py 生成器双保险：生成器已产出带锚版本，本规则兜底
     防止其他生成路径/手工操作回退；已含锚则跳过，幂等不叠加。

幂等：目标模式已替换则跳过；io_util.write_final 字节相同不写盘。
范围：遵守 io_util.selected()。

用法：
  python3 scripts/inject_theme_anchor.py
  python3 scripts/verify_theme.py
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

# eyebrow 升级规则：(旧EN, 旧ZH) -> (新EN模板, 新ZH模板), 限定文件集合(None=全部)
# 主题词从 theme.json 派生，禁止硬编码。
RULES = [
    # 长尾页 + 服务页共用
    (("Greater Bay Area OEM sourcing", "大湾区 OEM 采购"),
     ("{en_anchor} · GBA OEM sourcing", "{zh_anchor} · 大湾区 OEM 代采"), None),
    # 首页
    (("China Sourcing · OEM · ODM · Greater Bay Area", "中国代采 · OEM · ODM · 大湾区"),
     ("{en_anchor} · Sourcing · OEM · ODM · GBA", "{zh_anchor} · 代采 · OEM · ODM · 大湾区"),
     {"index.html"}),
    # 门面页：保留原区块名，前置主题锚（限定文件，避免通用词误伤）
    (("Your China Sourcing Partner", "您的中国采购合作伙伴"),
     ("{en_anchor}", "{zh_anchor}"), {"supply-base.html"}),
    (("About Anchormere", "关于 Anchormere"),
     ("{en_anchor} · About", "{zh_anchor} · 关于"), {"about.html"}),
    (("How we deliver", "我们如何交付"),
     ("{en_anchor} · How we deliver", "{zh_anchor} · 我们如何交付"), {"capabilities.html"}),
    (("Process", "合作流程"),
     ("{en_anchor} · Process", "{zh_anchor} · 合作流程"), {"process.html"}),
    (("Quality", "品质管控"),
     ("{en_anchor} · Quality", "{zh_anchor} · 品质管控"), {"quality.html"}),
    (("Logistics", "物流"),
     ("{en_anchor} · Logistics", "{zh_anchor} · 物流"), {"shipping.html"}),
    (("FAQ", "常见问题"),
     ("{en_anchor} · FAQ", "{zh_anchor} · 常见问题"), {"faq.html"}),
    (("News &amp; Insights", "资讯与洞察"),
     ("{en_anchor} · News", "{zh_anchor} · 资讯"), {"news.html"}),
    # 联系页（高频转化入口）
    (("Request a quote", "发起询价"),
     ("{en_anchor} · Request a quote", "{zh_anchor} · 发起询价"), {"contact.html"}),
]


def process(text, en_anchor, zh_anchor, name):
    changed = False
    for (old_en, old_zh), (new_en_t, new_zh_t), only in RULES:
        if only is not None and name not in only:
            continue
        new_en = new_en_t.format(en_anchor=en_anchor)
        new_zh = new_zh_t.format(zh_anchor=zh_anchor)
        # 精确匹配含旧 EN + 旧 ZH 的 eyebrow div
        pat = re.compile(
            r'(<div class="eyebrow"[^>]*data-zh=")' + re.escape(old_zh) +
            r'("[^>]*>)' + re.escape(old_en) + r'(</div>)')
        repl = lambda m: m.group(1) + new_zh + m.group(2) + new_en + m.group(3)
        new_text, n = pat.subn(repl, text)
        if n:
            text = new_text
            changed = True

    # 知识页通用兜底：eyebrow「Knowledge · {分类}」前置主题锚。
    # 限定：仍是纯知识页 eyebrow（不含主题锚），避免重复叠加、避免误伤已升级页。
    # 模式与 knowledge_digest.py 生成器的输出保持一致（双保险）。
    kb_pat = re.compile(
        r'(<div class="eyebrow"[^>]*data-zh=")([^"]*)("[^>]*>)'
        r'(Knowledge · )([^<]*)(</div>)')
    def kb_repl(m):
        zh_old = m.group(2)
        # 已含中文主题锚则跳过（幂等）
        if zh_anchor in zh_old:
            return m.group(0)
        return (m.group(1) + zh_anchor + " · " + zh_old + m.group(3)
                + en_anchor + " · " + m.group(4) + m.group(5) + m.group(6))
    new_text, n = kb_pat.subn(kb_repl, text)
    if n:
        text = new_text
        changed = True
    return text, changed


def main():
    theme = json.load(open(THEME_JSON, encoding="utf-8"))
    en_anchor = theme["theme_en"]
    zh_anchor = theme["theme_zh"]
    files = sorted(glob.glob(os.path.join(ROOT, "*.html")))
    written = 0
    for path in files:
        name = os.path.basename(path)
        if not io_util.selected(name):
            continue
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        new_text, changed = process(text, en_anchor, zh_anchor, name)
        if changed:
            io_util.write_final(path, new_text)
            written += 1
    print("[theme-anchor:inject] html=%d written=%d" % (len(files), written))
    return 0


if __name__ == "__main__":
    sys.exit(main())
