#!/usr/bin/env python3
"""Idempotently inject noindex,follow into OFF-THEME news posts.

Uses scripts/news_theme.py as the single source of truth, so the decision is
identical to the generation-time filter and the sitemap exclusion. Safe to run
any number of times: a page already carrying noindex is skipped. Neutral and
on-theme posts are never touched.

Only touches <head> of news-20*.html files. No CTA/GA4/Consent/canonical/
structured-data changes. Prints a summary; writes only when bytes change.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import io_util
from news_theme import is_off_theme

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ROBOTS_TAG = '<meta name="robots" content="noindex, follow">'


def headline_of(text):
    m = re.search(r"<h1[^>]*>(.*?)</h1>", text, re.S)
    if not m:
        return ""
    import html
    return html.unescape(re.sub(r"<[^>]+>", "", m.group(1)).strip())


def main():
    changed, kept = [], 0
    for fn in sorted(os.listdir(ROOT)):
        if not re.match(r"^news-20.*\.html$", fn):
            continue
        path = os.path.join(ROOT, fn)
        text = open(path, encoding="utf-8").read()
        # Detect any existing noindex robots meta regardless of spacing/case
        # (legacy promo pages used "noindex,follow" without a space).
        if re.search(r'<meta\s+name=["\']robots["\']\s+content=["\'][^"\']*noindex', text, re.I):
            kept += 1
            continue
        if not is_off_theme(headline_of(text)):
            continue
        # inject right after <meta charset ...> / viewport line within <head>
        m = re.search(r"(<meta\s+charset=[^>]*>)", text, re.I)
        if not m:
            continue
        new = text[: m.end()] + "\n" + ROBOTS_TAG + text[m.end():]
        if io_util.write_if_changed(path, new):
            changed.append(fn)
    print(f"noindex already present: {kept}")
    print(f"newly governed (off-theme): {len(changed)}")
    for fn in changed:
        print("  +", fn)


if __name__ == "__main__":
    main()
