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

_SOURCING_RE = [re.compile(p, re.I) for p in SOURCING_SIGNAL]
_NOISE_RE = [re.compile(p, re.I) for p in NOISE_SIGNAL]


def is_off_theme(headline):
    """True only when headline is clearly consumer/noise with no sourcing signal."""
    if not headline:
        return False
    if any(r.search(headline) for r in _SOURCING_RE):
        return False
    return any(r.search(headline) for r in _NOISE_RE)


def on_theme(headline):
    return not is_off_theme(headline)
