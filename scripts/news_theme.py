#!/usr/bin/env python3
"""Single source of truth for NEWS THEME relevance.

Background (2026-12-02): ~65% of sitemap URLs were auto-generated consumer-tech
news (Apple/Rivian/headphone deals, reviews, celebrity/AI chatter) sourced from
TechCrunch/Verge/Wired feeds. These carry no B2B sourcing intent, dilute the
site's procurement theme and waste crawl budget, while producing no inquiries.

This module is imported by three places so the rule can never drift:
  1. news_digest.py      — block off-theme items at generation time (source)
  2. build_sitemap.py    — exclude off-theme posts from sitemap (CI nightly)
  3. govern_news_theme.py— inject noindex into existing off-theme posts (one-off + idempotent)

The rule is deliberately CONSERVATIVE: a post is off-theme only when its HEADLINE
carries a strong consumer/noise signal AND no sourcing/manufacturing signal.
Neutral posts are always kept (never shrink the acquisition surface by mistake).
Pure stdlib; safe on GitHub Actions.
"""
import re

# Strong sourcing / manufacturing / supply-chain signals. If any appears in the
# headline the post is considered on-theme regardless of consumer words.
SOURCING_SIGNAL = [
    r"\bsourcing\b", r"\boem\b", r"\bodm\b", r"contract manuf", r"manufactur",
    r"\bfactor", r"\bsupplier", r"supply chain", r"\bexport", r"\btariff",
    r"\bmoq\b", r"prototype", r"assembl", r"greater bay", r"shenzhen",
    r"guangdong", r"\bchina", r"chinese", r"\bpcb", r"\bfab\b", r"foundry",
    r"production", r"\bplant\b", r"capacity", r"\bchip\b", r"semiconductor",
    r"data cent", r"\bserver", r"\brack\b", r"\brobot", r"\bdrone",
    r"采购", r"代工", r"制造", r"工厂", r"供应链", r"大湾区", r"深圳",
    r"量产", r"打样", r"产能", r"出口", r"关税",
]

# Strong consumer-deal / review / soft-news signals. A headline hitting one of
# these AND no sourcing signal is off-theme.
NOISE_SIGNAL = [
    r"\bsale\b", r"\bsales\b", r"\bdeal\b", r"\bdeals\b", r"\bdiscount",
    r"\boff\b", r"lowest price", r"\breview\b", r"hands-on", r"best-selling",
    r"best selling", r"\blooks great", r"\bcoolest", r"\bsays\b", r"\bsaid\b",
    r"\bclaims\b", r"\bweighs\b", r"\bgamble\b", r"\blawsuit\b",
    r"\bantibiotic", r"\brumor", r"\bleak", r"\bstylish", r"\bviral",
    r"\btrend", r"\baccuracy", r"\baward", r"\bteaser", r"\btrailer",
    r"first look", r"\$\d", r"prime day", r"black friday", r"cyber monday",
    r"\bbest\b", r"top \d", r"\bwinner",
]

# 2026-12-03 补充：消费设备"使用技巧/评测/教程/游戏"标题信号。
# 这些标题吸引消费者流量、与 B2B 采购主题无关，是内容目标漂移的主要来源。
# 仅在无 SOURCING_SIGNAL 时生效——含 data center / 供应 / 制造词的新闻仍保留。
CONSUMER_TOPIC = [
    r"\bgta\b", r"\bgame\b", r"\bgaming\b", r"\bconsole\b", r"\bxbox\b",
    r"\bairpods?\b", r"\biphone\b", r"\bipad\b", r"\bmacbook\b", r"\bnotes app\b",
    r"\bgoogle maps\b", r"\bandroid\b", r"\bbluetooth headph", r"\bcybertruck\b",
    r"\btesla\b", r"\bsamsung\b", r"\bgalaxy\b", r"\boled tv", r"\bpixel\b",
    r"\bparental control", r"\b140w charger\b", r"\bstream\b",
    r"how to (stream|connect|make|use)", r"\btips\b", r"\bfeatures? that\b",
    r"\bvs\.?\b", r"what's the difference", r"\bdreamcast\b", r"\bpsychedelic\b",
    r"set-top boxes", r"\bsues apple\b", r"\btap-to-share\b", r"\bgadgets?\b",
]

# 强 B2B 护栏：命中任一项即保留，优先级高于消费词。用于保住
# "Nvidia cuts GPU supply" / "AMD data center" 这类对采购有实质启示的新闻，
# 同时隔离"Dreamcast 游戏史 / iPhone 使用技巧"这类纯消费内容。
STRONG_B2B = [
    r"data cent", r"\bgpu\b", r"\bsupply\b", r"\bsupplier\b", r"\bchip\b",
    r"semiconductor", r"\boem\b", r"\bodm\b", r"contract manuf", r"\bexport\b",
    r"\btariff\b", r"\bmoq\b", r"manufactur", r"\bfoundry\b", r"production capacity",
]

_SOURCING_RE = [re.compile(p, re.I) for p in SOURCING_SIGNAL]
_NOISE_RE = [re.compile(p, re.I) for p in NOISE_SIGNAL]
_CONSUMER_RE = [re.compile(p, re.I) for p in CONSUMER_TOPIC]
_STRONG_B2B_RE = [re.compile(p, re.I) for p in STRONG_B2B]


# 2026-12-07: 新闻体系整体退役，站点转型为业务知识板块。
# 所有 news-20*.html 存量页一律视为 off-theme：build_sitemap 排除 + govern 注入 noindex。
# 知识页（knowledge-*.html）不走本函数，不受影响。设 False 可回滚到旧策略。
NEWS_RETIRED = True

def is_off_theme(headline):
    """True only when headline is clearly consumer/noise with no sourcing signal."""
    if NEWS_RETIRED:
        return True  # 新闻体系退役：所有 news 标题一律 off-theme
    if not headline:
        return False
    # 强 B2B 护栏优先：明确的供应链/制造信号一律保留
    if any(r.search(headline) for r in _STRONG_B2B_RE):
        return False
    if any(r.search(headline) for r in _CONSUMER_RE):
        return True
    if any(r.search(headline) for r in _SOURCING_RE):
        return False
    return any(r.search(headline) for r in _NOISE_RE)


def on_theme(headline):
    return not is_off_theme(headline)
