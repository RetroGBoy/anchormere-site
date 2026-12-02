#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
动态监控与推算（无需注册任何账号）。

数据源分层（按可用性自动降级）：
  A. 站点自身（零依赖，永远可用）：核心页 HTTP、sitemap 构成、robots/llms、证书有效期
  B. GitHub（token 可选，从 ~/.git-credentials 读取）：日更提交活性、CI 近 N 次健康
  C. 搜索端（预留）：GSC / GA4 API 授权后接入

用法：
  python3 scripts/dynamic_monitor.py                # 实时采集 + 打印
  python3 scripts/dynamic_monitor.py --json out.json  # 存快照
  python3 scripts/dynamic_monitor.py --trend         # 对比 history/ 下快照做趋势推算

快照存 scripts/monitor_history/（时序 JSON），--trend 读取全部快照按时间推算。
"""
import os
import re
import sys
import json
import ssl
import subprocess
import urllib.request
from datetime import datetime, timezone

BASE = "https://anchormere.com"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
HIST = os.path.join(ROOT, "scripts", "monitor_history")
CTX = ssl.create_default_context()

CORE_PATHS = ["", "news", "marketplaces", "how-to-find-manufacturer-china",
              "canton-fair-2026", "usb-c-charger-oem", "china-plus-one-sourcing",
              "contact", "sitemap.xml", "robots.txt", "llms.txt"]


def _get(url, timeout=15, token=None):
    headers = {"User-Agent": "anchormere-monitor/1.0"}
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
        return r.status, r.read().decode("utf-8", "ignore")


def _http_code(path):
    try:
        code = subprocess.run(
            ["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}", "-L",
             "--max-time", "12", BASE + "/" + path],
            capture_output=True, text=True, timeout=15).stdout.strip()
        return int(code) if code.isdigit() else None
    except Exception:
        return None


def _github_token():
    try:
        cred = open("/root/.git-credentials").read()
        m = re.search(r"password=([^@\s]+)", cred)
        return m.group(1) if m else None
    except Exception:
        return None


def collect_site():
    out = {"timestamp": datetime.now(timezone.utc).isoformat(), "site": {}}
    # 核心页
    codes = {}
    for p in CORE_PATHS:
        codes["/" + p] = _http_code(p)
    out["site"]["core_http"] = codes
    out["site"]["core_ok"] = sum(1 for v in codes.values() if v == 200)
    out["site"]["core_total"] = len(codes)
    # sitemap 构成
    try:
        _, xml = _get(BASE + "/sitemap.xml", timeout=20)
        urls = re.findall(r"<loc>([^<]+)</loc>", xml)
        news = [u for u in urls if "/news-" in u]
        promo = [u for u in urls if re.search(r"promo|coupon|discount|voucher", u, re.I)]
        out["site"]["sitemap"] = {
            "total": len(urls), "news": len(news),
            "evergreen": len(urls) - len(news), "promo": len(promo),
            "news_ratio": round(len(news) / len(urls), 3) if urls else 0,
        }
    except Exception as e:
        out["site"]["sitemap"] = {"error": str(e)[:80]}
    # 证书有效期
    try:
        r = subprocess.run(
            "echo | openssl s_client -servername anchormere.com -connect anchormere.com:443 2>/dev/null | openssl x509 -noout -dates 2>/dev/null",
            shell=True, capture_output=True, text=True, timeout=20).stdout
        m = re.search(r"notAfter=(.+)", r)
        out["site"]["cert_not_after"] = m.group(1).strip() if m else None
    except Exception:
        out["site"]["cert_not_after"] = None
    return out


def collect_github(days=7):
    out = {}
    token = _github_token()
    if not token:
        out["status"] = "no-token"
        return out
    try:
        _, data = _get("https://api.github.com/repos/RetroGBoy/anchormere-site/commits?per_page=100",
                       timeout=25, token=token)
        commits = json.loads(data)
        commits = commits[:100]
        recent = [c for c in commits
                  if (datetime.now(timezone.utc) -
                      datetime.fromisoformat(c["commit"]["author"]["date"].replace("Z", "+00:00"))).days <= days]
        auto = [c for c in recent if c["commit"]["message"].startswith("auto:")]
        out["status"] = "ok"
        out[f"commits_last_{days}d"] = len(recent)
        out[f"auto_daily_last_{days}d"] = len(auto)
        out["head"] = commits[0]["sha"][:12] if commits else None
        out["head_msg"] = commits[0]["commit"]["message"].split("\n")[0][:60] if commits else None
        # CI 近 30 次
        try:
            _, rd = _get("https://api.github.com/repos/RetroGBoy/anchormere-site/actions/runs?per_page=30",
                         timeout=25, token=token)
            runs = json.loads(rd).get("workflow_runs", [])
            from collections import defaultdict
            stat = defaultdict(lambda: [0, 0])
            for r in runs:
                if r["conclusion"] in ("success", "failure", "cancelled", "skipped"):
                    stat[r["name"]][1] += 1
                    if r["conclusion"] == "success":
                        stat[r["name"]][0] += 1
            out["ci"] = {k: f"{v[0]}/{v[1]}" for k, v in stat.items()}
        except Exception as e:
            out["ci"] = {"error": str(e)[:60]}
    except Exception as e:
        out["status"] = "error"
        out["error"] = str(e)[:80]
    return out


def health_score(snap):
    """推算健康度评分（0-100，站点自身维度）"""
    site = snap.get("site", {})
    score = 0
    core = site.get("core_ok", 0), site.get("core_total", 11)
    score += 40 * (core[0] / core[1]) if core[1] else 0
    sm = site.get("sitemap", {})
    if sm.get("promo", 0) == 0:
        score += 15
    if sm.get("total", 0) > 0:
        score += 10
    if site.get("cert_not_after"):
        score += 10
    gh = snap.get("github", {})
    if gh.get("status") == "ok":
        score += 15
        if gh.get(f"auto_daily_last_7d", 0) >= 5:
            score += 10
    return round(score, 1)


def trend():
    """对比历史快照，推算趋势"""
    if not os.path.isdir(HIST):
        print("无历史快照。先运行 --json 存几次快照后再用 --trend。")
        return
    files = sorted([f for f in os.listdir(HIST) if f.endswith(".json")])
    snaps = []
    for f in files:
        try:
            snaps.append(json.load(open(os.path.join(HIST, f))))
        except Exception:
            pass
    if len(snaps) < 2:
        print(f"仅 {len(snaps)} 份快照，至少需要 2 份才能推算趋势。")
        return
    first, last = snaps[0], snaps[-1]
    print("=== 动态趋势推算 ===")
    print(f"快照数: {len(snaps)}  跨度: {first['timestamp'][:10]} → {last['timestamp'][:10]}")
    for label, getter in [
        ("sitemap 总数", lambda s: s.get("site", {}).get("sitemap", {}).get("total")),
        ("新闻页", lambda s: s.get("site", {}).get("sitemap", {}).get("news")),
        ("常青页", lambda s: s.get("site", {}).get("sitemap", {}).get("evergreen")),
        ("新闻占比", lambda s: s.get("site", {}).get("sitemap", {}).get("news_ratio")),
        ("核心页200", lambda s: s.get("site", {}).get("core_ok")),
        ("健康度", lambda s: s.get("health_score")),
    ]:
        a, b = getter(first), getter(last)
        if a is None or b is None:
            continue
        d = b - a
        pct = f" ({100*d/a:+.1f}%)" if a else ""
        print(f"  {label:<12} {a} → {b}  {d:+g}{pct}")
    # 推算：按当前日更速度预测 30 天后新闻占比
    days = 1
    try:
        from datetime import datetime
        t1 = datetime.fromisoformat(first["timestamp"])
        t2 = datetime.fromisoformat(last["timestamp"])
        days = max(1, (t2 - t1).days)
    except Exception:
        pass
    na = first.get("site", {}).get("sitemap", {}).get("news")
    nb = last.get("site", {}).get("sitemap", {}).get("news")
    if na is not None and nb is not None and nb > na:
        per_day = (nb - na) / days
        proj = nb + per_day * 30
        print(f"\n推算：按当前 ~{per_day:.1f} 篇/天，30 天后新闻页约 {int(proj)} 篇"
              f"（增量 +{int(per_day*30)}）。")


def main():
    json_out = None
    do_trend = "--trend" in sys.argv
    if "--json" in sys.argv:
        i = sys.argv.index("--json")
        json_out = sys.argv[i + 1] if i + 1 < len(sys.argv) else "snapshot.json"

    if do_trend:
        trend()
        return

    snap = collect_site()
    snap["github"] = collect_github()
    snap["health_score"] = health_score(snap)

    # 打印
    s = snap["site"]
    print("=== 站点自身 ===")
    print(f"核心页: {s['core_ok']}/{s['core_total']} 200")
    sm = s.get("sitemap", {})
    if "total" in sm:
        print(f"sitemap: {sm['total']} 条 (新闻 {sm['news']} / 常青 {sm['evergreen']} / promo {sm['promo']}, "
              f"新闻占比 {sm['news_ratio']*100:.0f}%)")
    print(f"证书: {s.get('cert_not_after')}")
    gh = snap["github"]
    print("=== GitHub ===")
    if gh.get("status") == "ok":
        print(f"近7日提交 {gh.get('commits_last_7d')} (日更 {gh.get('auto_daily_last_7d')})")
        print(f"HEAD {gh.get('head')} {gh.get('head_msg')}")
        print("CI:", gh.get("ci"))
    else:
        print(f"状态: {gh.get('status')}")
    print(f"=== 健康度推算: {snap['health_score']}/100 ===")

    if json_out:
        os.makedirs(os.path.dirname(os.path.abspath(json_out)), exist_ok=True)
        with open(json_out, "w", encoding="utf-8") as f:
            json.dump(snap, f, ensure_ascii=False, indent=2)
        print(f"已存快照: {json_out}")


if __name__ == "__main__":
    main()
