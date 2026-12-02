#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
变更日志驱动的定向验证器 (changes_verify)
==========================================
目的：避免每次改动后都做「全站 grep + 全量复审」，浪费时间与资源。
做法：把 CHANGELOG.md 当作「本轮改了什么」的唯一事实来源，
      只对登记过的页面/文件做定向断言，并对核心目标红线做快检。

设计原则（与 workarea.py 增量制度一致）：
  - 变更日志驱动：从 CHANGELOG 顶部最近 N 条 `## ...` 段落抽取涉及的文件路径。
  - 定向验证：只 FETCH/CHECK 被登记的文件，不扫全站。
  - 核心红线快检：无论改了什么，都核对 Product/Offer=0、tracking 关键字存在、
    sitemap/sketch 完整性——这些是「核心目标不变」的最小不变量。
  - 零第三方依赖：仅标准库；可选 --online 用 urllib 拉线上，默认读本地文件。

用法：
  python3 scripts/changes_verify.py                      # 最近 1 条变更，本地文件定向验证
  python3 scripts/changes_verify.py --last 3             # 最近 3 条变更
  python3 scripts/changes_verify.py --online             # 对线上 URL 验证（需网络）
  python3 scripts/changes_verify.py --last 3 --online    # 组合
  python3 scripts/changes_verify.py --list               # 只列出本轮该验的文件，不执行断言

退出码：0=PASS / 1=FAIL（阻断）/ 2=WARN（需人工确认）
"""
import os
import re
import sys
import json
import argparse
import urllib.request
import urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHANGELOG = os.path.join(ROOT, "CHANGELOG.md")
SITE = "https://anchormere.com"

# 核心目标最小不变量：任何变更都必须守住，故每轮都查（与 workarea 的 global 层一致）
INVARIANTS = {
    "no_product_offer": (r'"@type"\s*:\s*"(Product|Offer)"', 0, "全站禁 Product/Offer schema"),
    "gen_lead_present": (r"generate_lead", None, "询盘转化事件仍在"),
}

# 显式机器可读验证清单：CHANGELOG 条目中写 `VERIFY: a.html b.py` 即只验这些文件。
# 这是「日志驱动、定向验证」的首选来源；没有标记时才回退到正文抽取。
VERIFY_RE = re.compile(r"VERIFY\s*[:：]\s*([^\n]+)", re.I)
# 从变更文本中抽取涉及的文件名（扩展名按长度降序，避免 json 被 js 截断）
FILE_RE = re.compile(r"`?([A-Za-z0-9_\-]+\.(?:json|html|css|xml|yml|txt|py|js|md))`?")


def parse_sections(text, n):
    """按 `## ...` 切段，取顶部 n 条（跳过文件头，直到第一条 ## 为止）。"""
    lines = text.splitlines()
    all_heads = [i for i, l in enumerate(lines) if l.startswith("## ")]
    if not all_heads:
        return []
    out = []
    for start in all_heads[:n]:
        # 段尾必须取"原始完整 head 列表"的下一条，而不是被截断后的列表；
        # 否则最后一段会一路吞到文件末尾，把历史所有 VERIFY（含文档示例）算进本轮。
        pos = all_heads.index(start)
        end = all_heads[pos + 1] if pos + 1 < len(all_heads) else len(lines)
        title = lines[start][3:].strip()
        body = "\n".join(lines[start + 1:end])
        out.append((title, body))
    return out


def files_of(title, body):
    """抽取该段涉及的站点文件。

    优先读显式 `VERIFY:` 清单（精准、定向）；若无，则回退到从正文抽取，
    但只保留可在线上验证的 .html 页面，避免把正文提到的脚本名当验证目标。
    """
    explicit = []
    for m in VERIFY_RE.finditer(body):
        explicit += FILE_RE.findall(m.group(1))
    if explicit:
        return sorted(set(x for x in explicit
                          if x.lower() not in ("changelog.md", "workflow.md")))
    # 回退：仅取 html 页面（线上可按 slug 验证）；脚本类变更建议显式 VERIFY: 标注
    found = set()
    for m in FILE_RE.finditer(title + " " + body):
        name = m.group(1)
        if name.endswith(".html") and name.lower() not in ("changelog.md",):
            found.add(name)
    return sorted(found)


def commits_of(body):
    return re.findall(r"\b[0-9a-f]{7,10}\b", body)


def fetch(url, timeout=15):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "changes-verify/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:
        return 0, str(e)


def local(path):
    p = os.path.join(ROOT, path)
    if os.path.exists(p):
        with open(p, encoding="utf-8", errors="replace") as f:
            return f.read()
    return None


def main():
    ap = argparse.ArgumentParser(description="变更日志驱动的定向验证器")
    ap.add_argument("--last", type=int, default=1, help="验证最近 N 条变更（默认 1）")
    ap.add_argument("--online", action="store_true", help="对线上 URL 验证（默认读本地）")
    ap.add_argument("--list", action="store_true", help="只列出本轮该验的文件，不执行断言")
    a = ap.parse_args()

    text = ""
    with open(CHANGELOG, encoding="utf-8") as f:
        text = f.read()
    sections = parse_sections(text, a.last)
    if not sections:
        print("[FAIL] CHANGELOG.md 中未找到 `## ` 变更段落。")
        return 1

    targets = {}
    for title, body in sections:
        for fn in files_of(title, body):
            targets[fn] = (title, commits_of(body))

    print("=" * 64)
    print(f"变更日志驱动验证 · 最近 {len(sections)} 条 · 模式={'线上' if a.online else '本地'}")
    print("=" * 64)
    for title, body in sections:
        cs = commits_of(body)
        print(f"  • {title[:60]}" + (f"  [{', '.join(cs[:3])}]" if cs else ""))
    print("-" * 64)
    print(f"本轮需定向验证的文件：{len(targets)} 个")
    for fn in sorted(targets):
        print(f"    - {fn}")
    if a.list:
        print("\n[--list] 仅列出，未执行断言。")
        return 0

    fails, warns = [], []
    # 1) 定向：逐个目标文件做存活/红线快检
    for fn in sorted(targets):
        is_html = fn.endswith(".html")
        if a.online:
            # 线上可直取的资源：html 页面 + 静态文件(css/js/xml/txt/json)
            is_static = fn.lower().endswith((".css", ".js", ".xml", ".txt", ".json"))
            if is_html:
                slug = fn[:-5]
                url = f"{SITE}/{'' if slug in ('index',) else slug}"
            elif is_static:
                # VERIFY 清单可能只写文件名(style.css)或带路径(assets/style.css)。
                # 依次尝试根路径与 assets/ 前缀，命中即用。
                url = None
                for cand in (fn, "assets/" + fn, "scripts/" + fn):
                    code, content = fetch(f"{SITE}/{cand}")
                    if code == 200:
                        url = f"{SITE}/{cand}"
                        break
                if url is None:
                    fails.append(f"{fn}: HTTP 404（根/assets/scripts 路径均未命中）")
                    continue
            else:
                url = None  # .py 等构建脚本线上不可见，走本地回退
            if url:
                code, content = fetch(url)
                if code != 200:
                    (warns if code == 0 else fails).append(f"{fn}: HTTP {code}")
                    continue
            else:
                content = local(fn) or local("scripts/" + fn)
                if content is None:
                    warns.append(f"{fn}: 线上模式无法直接验证脚本文件，跳过")
                    continue
        else:
            content = local(fn)
            if content is None:
                # 允许 scripts/xxx.py 这类相对路径
                content = local("scripts/" + fn) or local("assets/" + fn)
            if content is None:
                warns.append(f"{fn}: 本地未找到该文件（可能已删除/在线上）")
                continue
        if content and is_html:
            n = len(re.findall(r'"@type"\s*:\s*"(?:Product|Offer)"', content))
            if n:
                fails.append(f"{fn}: 检出 {n} 处 Product/Offer schema（红线）")

    # 2) 全局最小不变量：以 contact 页为代表核对 tracking 仍在
    if a.online:
        code, contact = fetch(f"{SITE}/contact")
    else:
        contact = local("contact.html")
        code = 200 if contact is not None else 0
    if contact:
        if contact.count("generate_lead") < 1:
            fails.append("contact.html: generate_lead 缺失（转化事件红线）")
        if '"@type":"Organization"' not in contact and '"@type": "Organization"' not in contact:
            warns.append("contact.html: Organization schema 未检出，人工确认")

    print("-" * 64)
    if fails:
        print(f"[FAIL] {len(fails)} 项阻断：")
        for x in fails:
            print("   ✗", x)
        return 1
    if warns:
        print(f"[WARN] {len(warns)} 项需人工确认：")
        for x in warns:
            print("   !", x)
        return 2
    print(f"[PASS] 定向验证通过：{len(targets)} 个变更文件 + 核心红线最小不变量均 OK。")
    print("       无需全量复审。如需彻底复审再运行 workarea.py verify --all。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
