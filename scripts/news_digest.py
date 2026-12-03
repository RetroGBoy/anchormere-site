#!/usr/bin/env python3
"""
Anchormere daily news digest generator.

- Pulls curated RSS feeds (consumer electronics / smart devices / GBA manufacturing).
- Keeps only items relevant to the buyer's scope (keyword filter).
- Generates an original, bilingual (EN/中文) short post per item:
  headline (quoted from source) + buyer-focused commentary + an internal
  product-link (SEO keyword association) + outbound link to the original source.
- Prepends a card to news.html and de-duplicates via news_state.json.

Pure standard library (no pip installs) so it runs on GitHub Actions' ubuntu runner.
"""

import os
import os as _wa_os, sys as _wa_sys
_wa_sys.path.insert(0, _wa_os.path.dirname(_wa_os.path.abspath(__file__)))
import io_util  # workarea: write_if_changed / selected
from news_theme import is_off_theme  # shared news-relevance rule (source layer)

ORG_LD = open(os.path.join(os.path.dirname(__file__), "org_entity.json"), encoding="utf-8").read().strip()
import re
import json
import html
import datetime
from email.utils import parsedate_to_datetime
import urllib.request
import urllib.error
import urllib.parse
import xml.etree.ElementTree as ET

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
STATE_FILE = os.path.join(ROOT, "news_state.json")
NEWS_INDEX = os.path.join(ROOT, "news.html")
SITE = "https://anchormere.com"
MAX_POSTS_PER_RUN = 4
MAX_AGE_DAYS = 4  # only surface items newer than this

UA = "Mozilla/5.0 (compatible; AnchormereNewsBot/1.0; +https://anchormere.com)"

# ---- Single source of truth for outbound citations & domain terms ----
# briefings.json holds the HTTP-verified authority URLs and the glossary that the
# sourcing briefings use. Daily digest posts draw from the same pool so the whole
# news section shares one citation standard (no duplicated / drifting link lists).
_DATA_PATH = os.path.join(os.path.dirname(__file__), "briefings.json")
BRIEFINGS = json.load(open(_DATA_PATH, encoding="utf-8"))
CITED = BRIEFINGS["sources"]      # key -> {name,url,title,zh}
TERMS = BRIEFINGS["glossary"]     # key -> {term,en,zh}

# Two authority references per category, chosen for relevance to the digest topic.
CAT_SOURCES = {
    "consumer": ["ipc", "usb_docs"],
    "toys": ["bluetooth", "epa"],
    "datacenter": ["ocp", "bicsi"],
    "ev": ["charin", "iec"],
    "gba": ["wto", "comtrade"],
    "procurement": ["icc", "wco_hs"],
}
# Domain terms per category; one is rotated per post to keep pages distinct.
CAT_TERMS = {
    "consumer": ["pcba", "smt", "aoi", "yield", "dfm", "bom"],
    "toys": ["pcba", "fcc", "ce", "rohs", "moq", "golden_sample"],
    "datacenter": ["rack_unit", "pdu", "pue", "structured_cabling", "blanking_panel", "bend_radius"],
    "ev": ["ccs", "iec_62196", "mode_3", "ocpp", "ip_rating", "chademo"],
    "gba": ["hs_code", "incoterms", "rules_of_origin", "fob", "landed_cost", "moq"],
    "procurement": ["hs_code", "incoterms", "moq", "qms", "factory_audit", "golden_sample"],
}
URL_STYLE = ("font-size:12px;color:var(--slate);word-break:break-all;"
             "font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace")


def source_attribution(url, title, publisher, zh=""):
    """Render one cited source with its FULL URL printed verbatim (source attribution)."""
    u = html.escape(url, quote=False)
    ua = html.escape(url, quote=True)
    return (
        f'<a href="{ua}" target="_blank" rel="noopener noreferrer">{html.escape(title)}</a>'
        f' — {html.escape(publisher)}'
        + (f' <span class="cn">（{html.escape(zh)}）</span>' if zh else "")
        + f'<br><span style="{URL_STYLE}">Source URL: '
          f'<a href="{ua}" target="_blank" rel="noopener noreferrer"><code>{u}</code></a></span>'
    )


def citation_objects(keys, extra=None):
    """schema.org citation array for Article JSON-LD."""
    objs = []
    for k in keys:
        s = CITED[k]
        objs.append({"@type": "CreativeWork", "name": s["title"], "url": s["url"],
                     "publisher": {"@type": "Organization", "name": s["name"]}})
    if extra:
        objs.append({"@type": "CreativeWork", "name": extra[0], "url": extra[1],
                     "publisher": {"@type": "Organization", "name": extra[2]}})
    return objs

# ---- Curated feeds (consumer electronics / smart devices / GBA manufacturing) ----
FEEDS = [
    {"url": "https://techcrunch.com/feed/", "lang": "en", "name": "TechCrunch"},
    {"url": "https://www.theverge.com/rss/index.xml", "lang": "en", "name": "The Verge"},
    {"url": "https://www.engadget.com/rss.xml", "lang": "en", "name": "Engadget"},
    {"url": "http://feeds.arstechnica.com/arstechnica/index", "lang": "en", "name": "Ars Technica"},
    {"url": "https://spectrum.ieee.org/feeds/topic/consumer-electronics.rss", "lang": "en", "name": "IEEE Spectrum"},
    {"url": "https://spectrum.ieee.org/feeds/topic/robotics.rss", "lang": "en", "name": "IEEE Spectrum (Robotics)"},
    {"url": "https://www.wired.com/feed/rss", "lang": "en", "name": "Wired"},
    {"url": "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=10001115", "lang": "en", "name": "CNBC Technology"},
    {"url": "https://news.ycombinator.com/rss", "lang": "en", "name": "Hacker News"},
    {"url": "https://36kr.com/feed", "lang": "zh", "name": "36氪"},
]

# ---- Relevance keywords, grouped by product category ----
# 聚焦：采购 / 大湾区 / 产品（OEM·PCBA·外壳·模组·整机）。
KEYWORDS = {
    "consumer": ["smartphone", "phone", "tablet", "laptop", "wearable", "smartwatch",
                 "earbuds", "headphones", "display", "oled", "lcd", "battery", "charger",
                 "usb", "pcb", "pcba", "semiconductor", "chip", "electronics",
                 "speaker", "iot", "smart home", "appliance", "consumer tech",
                 "手机", "平板", "可穿戴", "消费电子", "半导体", "芯片", "显示", "智能硬件", "模组"],
    "toys": ["toy", "robot", "drone", "educational", "kids", "children", "gaming",
             "console", "ar/vr", "vr", "玩具", "机器人", "无人机", "教育硬件", "编程"],
    "datacenter": ["data center", "data-centre", "server", "rack", "cabling", "edge",
                   "数据中心", "服务器", "机柜", "算力"],
    "ev": ["electric vehicle", "ev battery", "ev ", "新能源汽车", "电动车", "电池", "充电桩"],
    "gba": ["shenzhen", "greater bay", "guangdong", "china manufactur", "factory",
            "supply chain", "export", "tariff", "made in china", "china's",
            "大湾区", "深圳", "广东", "制造", "供应链", "出口", "工厂", "东莞", "长三角"],
    # 采购/代工信号：命中即视为与买家采购高度相关
    "procurement": ["sourcing", "oem", "odm", "contract manufacturer", "contract manufacturing",
                    "manufactur", "assembly", "supplier", "suppliers", "production",
                    "import", "trade war", "tariffs", "moq", "prototype",
                    "采购", "代工", "制造", "工厂", "供应链", "出口", "关税", "贸易", "打样", "量产"],
}

# ---- Off-theme blocklist: 命中任一词即丢弃（与采购/制造无关的消费/娱乐/金融/政安新闻）----
BLOCK = [
    "fashion app", "stylish", "vrchat", "dating", "social media app", "influencer",
    "streaming", "netflix", "spotify", "tiktok", "instagram", "snapchat", "tiktok shop",
    "crypto", "bitcoin", "ethereum", "nft", "web3", "meme coin", "blockchain game",
    "celebrity", "box office", "movie", "tv show", "album", "concert",
    "restaurant", "recipe", "travel", "vacation", "sports", "football", "fashion week",
    "makeup", "beauty", "skincare",
    # 政安 / 法务 / 八卦噪声（与采购无关）
    "spy", "investigation", "investigated", "lawsuit", "arrest", "indict",
    "breach", "hacked", "fraud", "scam", "rumor", "leak", "layoff", "fired",
    "bankrupt", "bribe", "corruption", "protest", "sanction",
    # 促销/折扣/优惠券聚合类：与采购、制造无关，命中标题或摘要即丢弃
    # 背景（2026-11-28 运营体检）：11-16 只补了软件类噪声，折扣页靠
    # appliances/headphones 等硬件词绕过 STRONG_HW 门槛混入 6 篇/11天。
    "promo code", "promo codes", "coupon code", "coupon codes",
    "discount code", "coupons", "promo", "voucher", "% off",
    "off today", "deal of the day", "best deals", "black friday deals",
]

# 纯软件／应用技巧类：与采购、制造无关，命中标题即丢弃
# 背景（2026-11-16 GSC 复盘）：旧过滤器只靠 "phone/electronics" 等宽词命中，
# 结果把 "iPhone Notes app tips"、"手机当热点" 这类纯软件内容发成新闻稿，
# 既稀释站点主题，也拉低收录率（405 未编入索引 / 34 已收录）。
SOFTWARE_BLOCK = [
    "notes app", "app store", "ios ", "ipados", "android ", "software update",
    "operating system", "hotspot", "wallpaper", "ringtone", "emoji", "settings",
    "how to use", "tips and tricks", "hidden feature", "web browser", "chatbot",
    "chatgpt", "openai", "copilot", "password manager", "streaming app",
    "social app", "photo app", "camera app", "keyboard app",
]

# 消费类（仅命中 consumer）必须在标题里出现明确的硬件名词，才算采购相关
STRONG_HW = [
    "chip", "semiconductor", "pcb", "pcba", "battery", "charger", "adapter",
    "display", "oled", "lcd", "wearable", "earbuds", "headphone", "speaker",
    "camera", "sensor", "module", "tablet", "laptop", "smartphone", "handset",
    "console", "robot", "drone", "toy", "appliance", "device", "electronics",
    "hardware", "component", "connector", "cable", "enclosure", "molding",
    "tooling", "assembly", "factory",
]

# 命中后用于排序的权重：产品/采购类优先，泛科技靠后
CAT_WEIGHT = {"consumer": 3, "toys": 3, "ev": 3, "datacenter": 2,
              "procurement": 3, "gba": 2}

CATEGORY_TARGET = {
    "consumer": ("consumer-smart-electronics.html", "consumer &amp; smart electronics", "消费与智能电子"),
    "toys": ("smart-toys-devices.html", "smart toys &amp; devices", "智能玩具与设备"),
    "datacenter": ("rack-accessories.html", "rack accessories", "机架配件"),
    "ev": ("supply-base.html", "Greater Bay Area supply base", "大湾区供应基地"),
    "gba": ("supply-base.html", "Greater Bay Area supply base", "大湾区供应基地"),
    "procurement": ("supply-base.html", "Greater Bay Area supply base", "大湾区供应基地"),
}
PRIMARY_ORDER = ["consumer", "toys", "datacenter", "ev", "procurement", "gba"]

FRAMING = {
    "consumer": {
        "en": "For buyers, this is a reminder of why sourcing <a href='{t}'>{a}</a> through the Greater Bay Area is efficient: PCBA, enclosures and display modules sit within a single day's logistics.",
        "zh": "对买家而言，这再次说明经由大湾区采购<a href='{t}'>{a}</a>的高效：PCBA、外壳与显示模组在一天物流半径内高度密集。",
    },
    "toys": {
        "en": "For buyers, this highlights the depth of <a href='{t}'>{a}</a> manufacturing in the GBA — screen, connected and educational products are prototyped and built here at speed.",
        "zh": "对买家而言，这凸显了大湾区的<a href='{t}'>{a}</a>制造纵深——带屏、联网与教育类产品在此被快速打样与量产。",
    },
    "datacenter": {
        "en": "For buyers, this reinforces demand for <a href='{t}'>{a}</a> and structured cabling as AI and hyperscale builds expand across the region.",
        "zh": "对买家而言，随着 AI 与超大规模建设在区域内扩张，对<a href='{t}'>{a}</a>与结构化布线的需求持续走强。",
    },
    "ev": {
        "en": "For buyers, this points to the <a href='{t}'>{a}</a> behind one of the world's largest EV ecosystems — batteries, components and electronics sourcing opportunities.",
        "zh": "对买家而言，这指向全球最大电动汽车生态背后的<a href='{t}'>{a}</a>——电池、零部件与电子采购机会。",
    },
    "gba": {
        "en": "For buyers, this is a signal to map the <a href='{t}'>{a}</a>: Shenzhen, Dongguan and the surrounding cluster concentrate the factories that matter.",
        "zh": "对买家而言，这是一个梳理<a href='{t}'>{a}</a>的信号：深圳、东莞及周边集群集中了最关键的工厂。",
    },
    "procurement": {
        "en": "For buyers, this is a reminder to map the <a href='{t}'>{a}</a>: the Greater Bay Area concentrates the factories, PCBA and assembly capacity that turn a spec sheet into a shipment.",
        "zh": "对买家而言，这提醒你梳理<a href='{t}'>{a}</a>：大湾区集中了把规格变成出货的工厂、PCBA 与组装产能。",
    },
}


def local(tag):
    """Return an element's local name ignoring any XML namespace."""
    return tag.rsplit("}", 1)[-1]


# ---- Translation: DeepL (if TRANSLATE_KEY set) else keyless best-effort ----
def _translate_deepl(text, src, tgt, key):
    """DeepL Free API. src/tgt are 'en'/'zh-CN'."""
    src_d = "EN" if src == "en" else "ZH"
    tgt_d = "ZH" if tgt == "zh-CN" else "EN"
    try:
        url = "https://api-free.deepl.com/v2/translate"
        body = urllib.parse.urlencode({
            "text": text[:500],
            "source_lang": src_d,
            "target_lang": tgt_d,
        }).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers={
            "Authorization": f"DeepL-Auth-Key {key}",
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": UA,
        })
        with urllib.request.urlopen(req, timeout=15) as r:
            resp = json.loads(r.read().decode("utf-8"))
        out = resp.get("translations", [{}])[0].get("text", "")
        if out:
            return out.strip()
    except Exception as e:
        print(f"    (translate deepl failed: {e})")
    return ""


def translate(text, src, tgt):
    """Translate text; return original on any failure (graceful degradation)."""
    text = (text or "").strip()
    if not text:
        return text
    key = os.environ.get("TRANSLATE_KEY")
    if key:
        out = _translate_deepl(text, src, tgt, key)
        if out:
            return out
        print("    (no DeepL result; falling back to keyless)")
    # Keyless best-effort (flaky on CI shared IPs; kept only as last resort)
    q = urllib.parse.quote(text[:500])
    try:
        url = (f"https://translate.googleapis.com/translate_a/single"
               f"?client=gtx&sl={src}&tl={tgt}&dt=t&q={q}")
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.loads(r.read().decode("utf-8"))
        parts = [seg[0] for seg in data[0] if seg and seg[0]]
        out = "".join(parts).strip()
        if out:
            return out
    except Exception:
        pass
    try:
        url = f"https://api.mymemory.translated.net/get?q={q}&langpair={src}|{tgt}"
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.loads(r.read().decode("utf-8"))
        out = data.get("responseData", {}).get("translatedText", "")
        if out and "MYMEMORY WARNING" not in out:
            return out.strip()
    except Exception:
        pass
    return text


def make_titles(item):
    """Return (en_title, zh_title), translating the missing language."""
    if item.get("lang") == "zh":
        zh = item["title"].strip()
        en = translate(zh, "zh-CN", "en")
        return en, zh
    en = item["title"].strip()
    zh = translate(en, "en", "zh-CN")
    return en, zh


CATEGORY_LABELS = {
    "consumer": ("consumer electronics", "消费电子"),
    "toys": ("smart toys & devices", "智能玩具与设备"),
    "datacenter": ("data-center hardware", "数据中心硬件"),
    "ev": ("EV & battery", "电动车与电池"),
    "gba": ("Greater Bay Area supply", "大湾区供应链"),
    "procurement": ("sourcing & procurement", "采购与供应链"),
}

STATIC_KEYWORDS = ["Anchormere", "China sourcing", "Greater Bay Area",
                   "Shenzhen manufacturing", "中国采购", "大湾区",
                   "深圳制造", "OEM", "export docs", "PCBA"]


def matched_terms(item, cats):
    blob = (item["title"] + " " + item["summary"]).lower()
    seen, out = set(), []
    for c in cats:
        for k in KEYWORDS[c]:
            k = k.strip()
            if k and k in blob and k not in seen:
                seen.add(k)
                out.append(k)
    return out


def build_keywords(item, cats):
    kws = []
    for c in cats:
        en, zh = CATEGORY_LABELS.get(c, (c, c))
        kws.append(en)
        kws.append(zh)
    kws.extend(matched_terms(item, cats))
    kws.extend(STATIC_KEYWORDS)
    seen, out = set(), []
    for k in kws:
        k = k.strip()
        if k and k.lower() not in seen:
            seen.add(k.lower())
            out.append(k)
    return ", ".join(out[:24])


def load_state():
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"posted": []}


def save_state(state):
    io_util.write_if_changed(STATE_FILE, json.dumps(state, ensure_ascii=False, indent=2))


def parse_date(s):
    if not s:
        return None
    s = s.strip()
    try:
        dt = parsedate_to_datetime(s)
        if dt:
            return dt.replace(tzinfo=None)
    except Exception:
        pass
    try:
        return datetime.datetime.fromisoformat(s.replace("Z", "+00:00")).replace(tzinfo=None)
    except Exception:
        pass
    return None


def get_link(el):
    # RSS: <link>url</link>  |  Atom: <link href="url" rel="alternate"/>
    for c in el:
        if local(c.tag) != "link":
            continue
        if c.text and c.text.strip():
            return c.text.strip()
        rel = c.get("rel")
        if rel in (None, "alternate"):
            href = c.get("href")
            if href:
                return href.strip()
    return None


def get_text(el, *tags):
    wanted = set(tags)
    for c in el.iter():
        if local(c.tag) in wanted and c.text and c.text.strip():
            return c.text.strip()
    return ""


def fetch_feed(feed):
    out = []
    try:
        req = urllib.request.Request(feed["url"], headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=20) as r:
            data = r.read()
        root = ET.fromstring(data)
        is_rss = local(root.tag) == "rss"
        for it in root.iter():
            if local(it.tag) not in ("item", "entry"):
                continue
            title = get_text(it, "title")
            link = get_link(it)
            summary = get_text(it, "description", "summary", "content")
            pub = get_text(it, "pubDate", "published", "updated")
            if not (title and link):
                continue
            out.append({
                "title": title,
                "link": link,
                "summary": re.sub(r"<[^>]+>", " ", summary or "")[:280],
                "pub": parse_date(pub),
                "lang": feed["lang"],
                "source": feed["name"],
            })
    except Exception as e:
        print(f"  ! feed failed: {feed['name']} ({feed['url']}) -> {e}")
    return out


def categorize(item):
    blob = (item["title"] + " " + item["summary"]).lower()
    cats = [c for c, kws in KEYWORDS.items() if any(k in blob for k in kws)]
    return cats


def slugify(text):
    text = re.sub(r"[^\w\s-]", "", text.lower())
    text = re.sub(r"[\s_-]+", "-", text).strip("-")
    return text[:50] or "update"


# --- SERP display-layer constraints (Google: title ~60 / description ~155 display chars) ---
# Only the <title>/meta/og/twitter tags are clipped. The on-page headline, the
# Article JSON-LD headline and the body keep the full source wording untouched.
NEWS_TITLE_SUFFIX = " | Anchormere"


def clip_serp_title(raw, limit=60):
    t = html.unescape(raw).strip()
    budget = limit - len(NEWS_TITLE_SUFFIX)
    if len(t) <= budget:
        return t
    cut = t[:budget]
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip(" ,;:-–—")


# RSS 噪声摘要：站点模板词（如 "Comments"）不能作为 SERP 描述。
# 低于 MIN_SERP_DESC 的片段信息量不足，Google 通常会自行改写，且不利于引流。
NOISE_SUMMARY = {
    "comments", "read more", "continue reading", "advertisement",
    "sponsored", "share", "sign up", "subscribe", "n/a", "na", "-", "",
}
MIN_SERP_DESC = 60


def clip_serp_desc(raw, limit=155, fallback_title=None):
    d = html.unescape(raw or "").strip()
    key = d.lower().strip(" .!?:;·—–-\n\t")
    # 噪声词或过短 → 用真实标题构造符合站点口径的兜底（不编造事件/数据/背书）。
    # 句式固定且短，保证 title 较长时整句仍在 155 字符内、SERP 不截断。
    if key in NOISE_SUMMARY or len(d) < MIN_SERP_DESC:
        if fallback_title:
            t = html.unescape(fallback_title).strip()
            d = f"{t} — what it signals for overseas buyers sourcing through the Greater Bay Area."
    if len(d) <= limit:
        return d
    cut = d[:limit]
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip(" ,;:-–—")


def build_post(item, cats, today, title_en, title_zh):
    primary = next((c for c in PRIMARY_ORDER if c in cats), "gba")
    t, a_en, a_zh = CATEGORY_TARGET[primary]
    framing = FRAMING.get(primary, FRAMING["gba"])
    en_why = framing["en"].format(t=t, a=a_en)
    zh_why = framing["zh"].format(t=t, a=a_zh)

    gba_extra_en = ""
    gba_extra_zh = ""
    if "gba" in cats and primary != "gba":
        gba_extra_en = " See how it connects to the wider <a href='supply-base.html'>Greater Bay Area supply base</a>."
        gba_extra_zh = "了解它与更广阔的<a href='supply-base.html'>大湾区供应基地</a>如何关联。"

    en_title = html.escape(html.unescape(title_en))
    zh_title = html.escape(html.unescape(title_zh))
    src_title = html.escape(html.unescape(item["title"]))
    src_name = html.escape(item["source"])
    src_url = html.escape(item["link"])
    keywords = build_keywords(item, cats)
    kw_esc = html.escape(keywords)
    # SERP display layer (clipped); full headline still used in body + Article JSON-LD.
    serp_t = html.escape(clip_serp_title(title_en))
    _summary_raw = item["summary"] or item["title"]
    # 净化 RSS 噪声/过短摘要，避免 "Comments" 之类脏值进入 SERP / OG / JSON-LD。
    # limit 足够大：正常页 _desc_clean 与原始 summary 逐字节一致（不触发截断）。
    _desc_clean = clip_serp_desc(_summary_raw, 1000, fallback_title=title_en)
    serp_d = html.escape(clip_serp_desc(_desc_clean))

    en_lead = (f"Anchormere's digest bot is tracking “{en_title}” and what it signals "
               f"for overseas buyers who source through the Greater Bay Area.{gba_extra_en}")
    zh_lead = (f"Anchormere 摘要机器人正在追踪「{zh_title}」，以及它对经由大湾区采购的"
               f"海外买家的信号意义。{gba_extra_zh}")

    # ---- Outbound editorial citations + one domain term (single source: briefings.json) ----
    # Two HTTP-verified authority links per category, plus one rotated glossary term.
    # Rotating by headline keeps same-category posts textually distinct.
    ref_keys = CAT_SOURCES.get(primary, CAT_SOURCES["gba"])
    ref_items = [CITED[k] for k in ref_keys]
    term_keys = CAT_TERMS.get(primary, CAT_TERMS["gba"])
    term_key = term_keys[sum(ord(c) for c in title_en) % len(term_keys)]
    term = TERMS[term_key]
    context_en = " and ".join(
        f'<a href="{html.escape(s["url"], quote=True)}" target="_blank" '
        f'rel="noopener noreferrer">{html.escape(s["name"])}</a>' for s in ref_items
    )
    context_zh = "、".join(html.escape(s["zh"], quote=True) for s in ref_items)
    term_en = html.escape(term["term"])
    term_def_en = html.escape(term["en"])
    term_def_zh = html.escape(term["zh"])
    src_lines = [source_attribution(item["link"], item["title"], item["source"])]
    src_lines += [source_attribution(s["url"], s["title"], s["name"], s["zh"])
                  for s in ref_items]
    sources_html = "\n".join(f"    <li>{x}</li>" for x in src_lines)
    cite = citation_objects(ref_keys, extra=(item["title"], item["link"], item["source"]))

    slug = slugify(item["title"])
    filename = f"news-{today.strftime('%Y-%m-%d')}-{slug}.html"
    # avoid collisions
    base = filename
    i = 1
    while os.path.exists(os.path.join(ROOT, filename)):
        filename = base.replace(".html", f"-{i}.html")
        i += 1

    # canonical / hreflang / og:url / JSON-LD 一律用 clean URL（无 .html）：
    # Cloudflare Pages 把 /xxx.html 308 到 /xxx，sitemap 也是无扩展名形式。
    page_url = f"{SITE}/{filename[:-5]}"

    json_ld = json.dumps({
        "@context": "https://schema.org", "@type": "Article",
        "headline": title_en,
        "keywords": keywords,
        "datePublished": today.strftime("%Y-%m-%d"),
        "author": {"@type": "Organization", "name": "Anchormere"},
        "publisher": {"@type": "Organization", "name": "Anchormere"},
        "description": html.unescape(_desc_clean[:160]),
        "mainEntityOfPage": page_url,
        "citation": cite,
    }, ensure_ascii=False)

    html_doc = f"""<!DOCTYPE html><html lang="en"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{serp_t} | Anchormere</title>
<meta name="title-zh" content="{zh_title}">
<meta name="card-title" content="{en_title}">
<meta name="card-title-zh" content="{zh_title}">
<meta name="content-kind" content="digest">
<meta name="keywords" content="{kw_esc}">
<meta name="description" content="{serp_d}">
<meta name="desc-zh" content="{html.escape(html.unescape(_desc_clean[:155]))}">
<link rel="canonical" href="{page_url}">
<link rel="alternate" hreflang="en" href="{page_url}">
<link rel="alternate" hreflang="x-default" href="{page_url}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Anchormere">
<meta property="og:locale" content="en_US">
<meta property="og:title" content="{serp_t} | Anchormere">
<meta property="og:description" content="{serp_d}">
<meta property="og:url" content="{page_url}">
<meta property="og:image" content="{SITE}/assets/img/warehouse.jpg">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{serp_t} | Anchormere">
<meta name="twitter:description" content="{serp_d}">
<meta name="twitter:image" content="{SITE}/assets/img/warehouse.jpg">
<link rel="stylesheet" href="assets/style.css">
<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="assets/consent.css">
<script type="application/ld+json">
{json_ld}
</script>
<script type="application/ld+json">{ORG_LD}</script>
<script defer src="assets/consent.js"></script>
</head><body>
<div class="topbar"><span data-zh="⚓ <b>48 小时报价</b>">⚓ <b>48h quote</b></span><span data-zh="🏭 <b>20+ 家认证工厂</b>">🏭 <b>20+ vetted factories</b></span><span data-zh="📦 <b>500 件起订</b>">📦 <b>500 pcs MOQ</b></span><span data-zh="📑 <b>完整出口单证</b>">📑 <b>Full export docs</b></span></div>
<nav class="mainnav"><div class="container">
  <div class="brand" data-zh="Anchormere <small>锚泊 · 中国采购合作伙伴</small>">Anchormere <small>锚泊 · 中国采购合作伙伴</small></div>
  <a class="nav" href="index.html" data-zh="首页">Home</a><a class="nav" href="rack-accessories.html" data-zh="机架配件">Rack Accessories</a>
  <a class="nav" href="cable-management.html" data-zh="线缆管理">Cable Mgmt</a><a class="nav" href="capabilities.html" data-zh="供应能力">Capabilities</a>
  <a class="nav" href="certifications.html" data-zh="认证说明">Certifications</a>
  <a class="nav" href="about.html" data-zh="关于我们">About</a>  <a class="nav" href="faq.html" data-zh="常见问题">FAQ</a>
  <a class="nav" href="supply-base.html" data-zh="供应基地">Supply Base</a>
  <a class="nav" href="news.html" data-zh="资讯动态">News</a>
  <a class="btn-quote" href="contact.html" data-zh="获取报价">Request a Quote</a>
</div></nav>
<section class="l1"><div class="container">
  <div class="crumb"><a href="index.html" data-zh="首页">Home</a> / <a href="news.html" data-zh="资讯动态">News</a> / <span data-zh="{zh_title}">{en_title}</span></div>
  <div class="eyebrow" data-zh="自动摘要 · {today.strftime('%Y-%m-%d')}">Auto digest · {today.strftime('%Y-%m-%d')}</div>
  <h1 data-zh="{zh_title}">{en_title}</h1>
  <p class="lead">{en_lead}</p>
  <p class="cn">{zh_lead}</p>
  <h2 data-zh="为何关乎买家">Why it matters for buyers</h2>
  <p>{en_why}</p>
  <p class="cn">{zh_why}</p>
  <h2 data-zh="延伸阅读与专有名词">Further reading &amp; key term</h2>
  <p data-zh="背景参考：{context_zh}的公开标准与官方资料。">Background reference: public standards and official material from {context_en}.</p>
  <p class="cn">背景参考：{context_zh}的公开标准与官方资料。</p>
  <div style="background:var(--surface);border-left:3px solid var(--ink-soft);padding:12px 16px;margin:14px 0;border-radius:0 6px 6px 0">
    <b data-zh="专有名词释义">Key term: {term_en}</b>
    <p style="margin:4px 0 0">{term_def_en}</p>
    <p class="cn" style="margin:3px 0 0">{term_def_zh}</p>
  </div>
  <h2 data-zh="来源与外链网址标注">Sources &amp; references</h2>
  <ul>
{sources_html}
  </ul>
  <p class="cn">每条来源均标注完整链接网址（Source URL），便于独立核验。</p>
  <p style="color:var(--slate);font-size:13px">This is an automated news digest. The headline and link credit the original publisher; outbound references are editorial citations to public standards bodies and government sources. Anchormere adds buyer-focused commentary only and is not affiliated with, nor endorsed by, any cited source. 本内容为自动资讯摘要，标题与链接归属原发布方；外部引用为对公开标准机构与政府来源的编辑性引用，Anchormere 仅补充买家视角解读，与来源无隶属关系，亦不主张其背书。</p>
  <div style="background:var(--surface);border-left:4px solid var(--ink-soft);padding:14px 18px;margin:18px 0;border-radius:0 8px 8px 0">
    <b data-zh="想要一份属于你产品的集群地图？">Want a cluster map for your product?</b> <span data-zh="告诉我们品类，我们将为你匹配最合适的大湾区城市与认证工厂。">Tell us the category and we'll map the right GBA cities and vetted factories.</span> <a href="contact.html" data-zh="获取报价 →">Request a Quote →</a>
  </div>
</div></section>
<footer><div class="container">
  <div class="cols">
    <div><h4 data-zh="Anchormere 锚泊 · 中国采购合作伙伴">Anchormere 锚泊 · 中国采购合作伙伴</h4><ul><li data-zh="中国采购合作伙伴 · OEM · 采购 · 联合制造 · 大湾区">China sourcing partner · OEM · sourcing · joint manufacturing · Greater Bay Area</li><li data-zh="中国 · 大湾区">Greater Bay Area, China</li><li>中国广东深圳市光明区特发工业园B座</li></ul></div>
    <div><h4 data-zh="产品">Products</h4><ul><li><a href="rack-accessories.html" data-zh="机架配件">Rack Accessories</a></li><li><a href="cable-management.html" data-zh="线缆管理">Cable Management</a></li><li><a href="consumer-smart-electronics.html" data-zh="消费与智能电子">Consumer &amp; Smart Electronics</a></li><li><a href="smart-toys-devices.html" data-zh="智能玩具与设备">Smart Toys &amp; Devices</a></li><li><a href="supply-base.html" data-zh="供应基地">Supply Base</a></li></ul></div>
    <div><h4 data-zh="公司">Company</h4><ul><li><a href="about.html" data-zh="关于我们">About</a></li><li><a href="capabilities.html" data-zh="供应能力">Capabilities</a></li><li><a href="certifications.html" data-zh="认证说明">Certifications</a></li><li><a href="faq.html" data-zh="常见问题">FAQ</a></li>
    <li><a href="process.html" data-zh="合作流程">Process</a></li><li><a href="quality.html" data-zh="品质管控">Quality</a></li><li><a href="shipping.html" data-zh="包装物流">Shipping</a></li></ul></div>
    <div><h4 data-zh="法律">Legal</h4><ul><li data-zh="运营主体：深圳森亚实业有限公司（Shenzhen Senya Industrial Co., Ltd.）">Operator: 深圳森亚实业有限公司 (Shenzhen Senya Industrial Co., Ltd.)</li><li data-zh="商标：Anchormere / Buyeex">Trade mark: Anchormere / Buyeex</li></ul></div>
  </div>
  <p style="margin-top:20px;text-align:center;color:var(--surface)" data-zh="© 2026 Anchormere · 由深圳森亚实业有限公司运营">© 2026 Anchormere · Operated by 深圳森亚实业有限公司</p>
  <p style="margin-top:6px;text-align:center;color:var(--surface);font-size:12px;opacity:.75" data-zh="最后更新：{today.strftime('%Y-%m-%d')}">Last updated: {today.strftime('%Y-%m-%d')}</p>
</div><p style="text-align:center;margin-top:10px;font-size:12px"><a href="privacy.html" data-zh="隐私政策">Privacy Policy</a> · <a href="terms.html" data-zh="服务条款">Terms &amp; Conditions</a></p>
</footer>
<a class="wa-float" href="https://wa.me/8619068984158" data-zh="💬 WhatsApp 咨询">💬 WhatsApp</a>
<script defer src="assets/lang.js"></script>
</body></html>
"""
    return filename, html_doc


# ---- Index / archive management (bounded growth) ----
# /news shows only the latest MAX_INDEX_CARDS; older posts are paginated into
# news-archive.html, news-archive-2.html, ... so no single page grows forever.
MAX_INDEX_CARDS = 48
ARCHIVE_PAGE_SIZE = 48

EN_BLURB = "Daily auto-digest: what this development means for sourcing through the Greater Bay Area."
ZH_BLURB = "每日自动摘要：这一动向对经由大湾区采购意味着什么。"

TOPBAR_NAV = '''<div class="topbar"><span data-zh="⚓ <b>48 小时报价</b>">⚓ <b>48h quote</b></span><span data-zh="🏭 <b>20+ 家认证工厂</b>">🏭 <b>20+ vetted factories</b></span><span data-zh="📦 <b>500 件起订</b>">📦 <b>500 pcs MOQ</b></span><span data-zh="📑 <b>完整出口单证</b>">📑 <b>Full export docs</b></span></div>
<nav class="mainnav"><div class="container">
  <div class="brand" data-zh="Anchormere <small>锚泊 · 中国采购合作伙伴</small>">Anchormere <small>锚泊 · 中国采购合作伙伴</small></div>
  <a class="nav" href="index.html" data-zh="首页">Home</a><a class="nav" href="rack-accessories.html" data-zh="机架配件">Rack Accessories</a>
  <a class="nav" href="cable-management.html" data-zh="线缆管理">Cable Mgmt</a><a class="nav" href="consumer-smart-electronics.html" data-zh="消费与智能电子">Consumer</a><a class="nav" href="smart-toys-devices.html" data-zh="智能玩具与设备">Toys &amp; Devices</a><a class="nav" href="capabilities.html" data-zh="供应能力">Capabilities</a>
  <a class="nav" href="certifications.html" data-zh="认证说明">Certifications</a>
  <a class="nav" href="about.html" data-zh="关于我们">About</a>  <a class="nav" href="faq.html" data-zh="常见问题">FAQ</a>
  <a class="nav" href="supply-base.html" data-zh="供应基地">Supply Base</a>
  <a class="nav" href="news.html" data-zh="资讯动态">News</a>
  <a class="btn-quote" href="contact.html" data-zh="获取报价">Request a Quote</a>
</div></nav>'''

FOOTER = '''<footer><div class="container">
  <div class="cols">
    <div><h4 data-zh="Anchormere 锚泊 · 中国采购合作伙伴">Anchormere 锚泊 · 中国采购合作伙伴</h4><ul><li data-zh="中国采购合作伙伴 · OEM · 采购 · 联合制造 · 大湾区">China sourcing partner · OEM · sourcing · joint manufacturing · Greater Bay Area</li><li data-zh="中国 · 大湾区">Greater Bay Area, China</li><li>中国广东深圳市光明区特发工业园B座</li></ul></div>
    <div><h4 data-zh="产品">Products</h4><ul><li><a href="rack-accessories.html" data-zh="机架配件">Rack Accessories</a></li><li><a href="cable-management.html" data-zh="线缆管理">Cable Management</a></li><li><a href="consumer-smart-electronics.html" data-zh="消费与智能电子">Consumer &amp; Smart Electronics</a></li><li><a href="smart-toys-devices.html" data-zh="智能玩具与设备">Smart Toys &amp; Devices</a></li><li><a href="supply-base.html" data-zh="供应基地">Supply Base</a></li></ul></div>
    <div><h4 data-zh="公司">Company</h4><ul><li><a href="about.html" data-zh="关于我们">About</a></li><li><a href="capabilities.html" data-zh="供应能力">Capabilities</a></li><li><a href="certifications.html" data-zh="认证说明">Certifications</a></li><li><a href="faq.html" data-zh="常见问题">FAQ</a></li>
      <li><a href="process.html" data-zh="合作流程">Process</a></li><li><a href="quality.html" data-zh="品质管控">Quality</a></li><li><a href="shipping.html" data-zh="包装物流">Shipping</a></li></ul></div>
    <div><h4 data-zh="法律">Legal</h4><ul><li data-zh="运营主体：深圳森亚实业有限公司（Shenzhen Senya Industrial Co., Ltd.）">Operator: 深圳森亚实业有限公司 (Shenzhen Senya Industrial Co., Ltd.)</li><li data-zh="商标：Anchormere / Buyeex">Trade mark: Anchormere / Buyeex</li></ul></div>
  </div>
  <p style="margin-top:20px;text-align:center;color:var(--surface)" data-zh="© 2026 Anchormere · 由深圳森亚实业有限公司运营">© 2026 Anchormere · Operated by 深圳森亚实业有限公司</p>
  <p style="margin-top:6px;text-align:center;color:var(--surface);font-size:12px;opacity:.75" data-zh="最后更新：{LAST}">Last updated: {LAST}</p>
</div><p style="text-align:center;margin-top:10px;font-size:12px"><a href="privacy.html" data-zh="隐私政策">Privacy Policy</a> · <a href="terms.html" data-zh="服务条款">Terms &amp; Conditions</a></p>
</footer>
<a class="wa-float" href="https://wa.me/8619068984158" data-zh="💬 WhatsApp 咨询">💬 WhatsApp</a>'''

TAIL = '''<script defer src="assets/lang.js"></script>
</body></html>'''

HEAD_INDEX = '''<!DOCTYPE html><html lang="en"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>News &amp; Insights | Anchormere</title>
<meta name="title-zh" content="资讯与洞察 | Anchormere 锚泊">
<meta name="description" content="Greater Bay Area supply-chain and trade insights for overseas buyers — events, clusters and sourcing signals from the region's manufacturing base.">
<meta name="desc-zh" content="面向海外买家的大湾区供应链与贸易洞察——来自区域制造基地的活动、产业带与采购信号。">
<link rel="canonical" href="https://anchormere.com/news">
<link rel="alternate" hreflang="en" href="https://anchormere.com/news">
<link rel="alternate" hreflang="x-default" href="https://anchormere.com/news">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Anchormere">
<meta property="og:locale" content="en_US">
<meta property="og:title" content="News &amp; Insights | Anchormere">
<meta property="og:description" content="Greater Bay Area supply-chain and trade insights for overseas buyers — events, clusters and sourcing signals from the region&#x27;s manufacturing base.">
<meta property="og:url" content="https://anchormere.com/news">
<meta property="og:image" content="https://anchormere.com/assets/img/office-team.jpg">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="News &amp; Insights | Anchormere">
<meta name="twitter:description" content="Greater Bay Area supply-chain and trade insights for overseas buyers — events, clusters and sourcing signals from the region&#x27;s manufacturing base.">
<meta name="twitter:image" content="https://anchormere.com/assets/img/office-team.jpg">
<link rel="stylesheet" href="assets/style.css">
<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="assets/consent.css">
<script type="application/ld+json">{ORG_LD}</script>
<script type="application/ld+json">{"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Home", "item": "https://anchormere.com/"}, {"@type": "ListItem", "position": 2, "name": "News & Insights", "item": "https://anchormere.com/news"}]}</script>
<script defer src="assets/consent.js"></script>
</head><body>
'''

HEAD_ARCHIVE = '''<!DOCTYPE html><html lang="en"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>News Archive{PAGE_TITLE} | Anchormere</title>
<meta name="title-zh" content="资讯归档{PAGE_TITLE_ZH} | Anchormere 锚泊">
<meta name="description" content="Archived Greater Bay Area supply-chain and trade insights for overseas buyers.">
<meta name="desc-zh" content="面向海外买家的大湾区供应链与贸易洞察归档。">
<link rel="canonical" href="https://anchormere.com/{CANON}">
<link rel="alternate" hreflang="en" href="https://anchormere.com/{CANON}">
<link rel="alternate" hreflang="x-default" href="https://anchormere.com/{CANON}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Anchormere">
<meta property="og:locale" content="en_US">
<meta property="og:title" content="News Archive | Anchormere">
<meta property="og:description" content="Archived Greater Bay Area supply-chain and trade insights for overseas buyers.">
<meta property="og:url" content="https://anchormere.com/{CANON}">
<meta property="og:image" content="https://anchormere.com/assets/img/office-team.jpg">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="News Archive | Anchormere">
<meta name="twitter:description" content="Archived Greater Bay Area supply-chain and trade insights for overseas buyers.">
<meta name="twitter:image" content="https://anchormere.com/assets/img/office-team.jpg">
<link rel="stylesheet" href="assets/style.css">
<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="assets/consent.css">
<script type="application/ld+json">{ORG_LD}</script>
<script type="application/ld+json">{"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Home", "item": "https://anchormere.com/"}, {"@type": "ListItem", "position": 2, "name": "News", "item": "https://anchormere.com/news"}, {"@type": "ListItem", "position": 3, "name": "Archive", "item": "https://anchormere.com/{CANON}"}]}</script>
<script defer src="assets/consent.js"></script>
</head><body>
'''

SECTION_INDEX = '''<section class="l1"><div class="container">
  <div class="crumb"><a href="index.html" data-zh="首页">Home</a> / <span data-zh="资讯动态">News</span></div>
  <div class="eyebrow" data-zh="资讯与洞察">News &amp; Insights</div>
  <h1 data-zh="大湾区贸易与供应链动态">Greater Bay Area trade &amp; supply-chain signals</h1>
    <p class="cn">大湾区贸易与供应链动态</p>
  <p class="lead" data-zh="来自区域制造基地的活动、产业带动向与采购信号——专为通过大湾区采购的海外买家撰写。">Events, cluster moves and sourcing signals from the region's manufacturing base — written for overseas buyers who source through the Greater Bay Area.</p>
  <div class="page-banner"><picture><source srcset="assets/img/office-team.webp" type="image/webp"><img src="assets/img/office-team.jpg" alt="Trade team tracking Greater Bay Area supply-chain signals" loading="lazy"></picture></div>
  <div class="grid grid-3">
{CARDS}
  </div>
{ARCHIVE_NOTE}
</div></section>
'''

SECTION_ARCHIVE = '''<section class="l1"><div class="container">
  <div class="crumb"><a href="index.html" data-zh="首页">Home</a> / <a href="news.html" data-zh="资讯动态">News</a> / <span data-zh="归档">Archive</span></div>
  <div class="eyebrow" data-zh="历史归档">Archived insights</div>
  <h1 data-zh="资讯归档{PAGE_H1}">News Archive{PAGE_H1}</h1>
  <p class="lead" data-zh="面向海外买家的大湾区供应链与贸易历史信号归档。">Older Greater Bay Area supply-chain and trade signals for overseas buyers.</p>
  <div class="grid grid-3">
{CARDS}
  </div>
  <nav class="pager" style="margin-top:24px;text-align:center">{PAGER}</nav>
</div></section>
'''

INDEX_TEMPLATE = (HEAD_INDEX.replace('{ORG_LD}', ORG_LD) + TOPBAR_NAV
                   + SECTION_INDEX + FOOTER + TAIL)
ARCHIVE_TEMPLATE = (HEAD_ARCHIVE.replace('{ORG_LD}', ORG_LD) + TOPBAR_NAV
                    + SECTION_ARCHIVE + FOOTER + TAIL)

NOTE_EMPTY = (
    '  <p style="margin-top:18px;color:var(--slate);font-size:14px" '
    'data-zh="随着大湾区供应基地的变化，更多洞察持续更新。<a href=\'contact.html\'>开启询盘 →</a>">'
    'More insights as the GBA supply base moves. <a href="contact.html">Open an inquiry →</a></p>'
)
ARCHIVE_NOTE_TEMPLATE = (
    '  <p style="margin-top:18px;color:var(--slate);font-size:14px" '
    'data-zh="共 {n} 篇历史资讯已归档。<a href=\'news-archive.html\'>浏览全部归档 →</a>">'
    'Older posts archived. <a href="news-archive.html">Browse all {n} archived posts →</a></p>'
)


def scan_articles():
    """Return all dated news posts (newest first): {filename, date, en, zh, kind}.

    card-title / card-title-zh hold the full headline (the <title> tag is clipped
    for SERP display); content-kind distinguishes editorial briefings from the
    daily auto digest. Old posts without either meta fall back gracefully.
    """
    arts = []
    for fn in os.listdir(ROOT):
        if not (fn.startswith("news-20") and fn.endswith(".html")):
            continue
        m = re.search(r"news-(\d{4}-\d{2}-\d{2})-", fn)
        if not m:
            continue
        date = m.group(1)
        t = open(os.path.join(ROOT, fn), encoding="utf-8", errors="ignore").read()
        # 2026-12-03: 跳过已被主题治理注入 noindex 的消费/娱乐快讯，
        # 避免它们出现在 News 首页与归档列表（与 sitemap 排除同规则）。
        if re.search(r'<meta\s+name=["\']robots["\'][^>]*noindex', t, re.I):
            continue
        em = re.search(r"<title>(.*?)\s*\|\s*Anchormere</title>", t, re.S)
        en = html.unescape(em.group(1).strip()) if em else fn
        zm = re.search(r'<meta name="title-zh" content="(.*?)"', t, re.S)
        zh = html.unescape(zm.group(1).strip()) if zm else en
        cm = re.search(r'<meta name="card-title" content="(.*?)"', t, re.S)
        if cm:
            en = html.unescape(cm.group(1).strip())
        cz = re.search(r'<meta name="card-title-zh" content="(.*?)"', t, re.S)
        if cz:
            zh = html.unescape(cz.group(1).strip())
        km = re.search(r'<meta name="content-kind" content="([^"]*)"', t)
        kind = km.group(1) if km else "digest"
        arts.append({"filename": fn, "date": date, "en": en, "zh": zh, "kind": kind})
    arts.sort(key=lambda a: (a["date"], a["filename"]), reverse=True)
    return arts


def card_html(art):
    briefing = art.get("kind") == "briefing"
    headline = html.escape(art["en"], quote=False)
    headline_zh = html.escape(art["zh"], quote=True)
    label_en = "Sourcing briefing" if briefing else "Auto digest"
    label_zh = "采购情报简报" if briefing else "自动摘要"
    blurb_en = ("10 evidence-backed checks with cited external sources and a glossary of key terms."
                if briefing else EN_BLURB)
    blurb_zh = ("10 条可核对要点，附官方外链来源网址标注与专有名词释义。"
                if briefing else ZH_BLURB)
    return (
        '    <div class="card">\n'
        '      <div style="font-size:12px;color:var(--ink-soft);letter-spacing:.5px;text-transform:uppercase;margin-bottom:6px" data-zh="'
        + label_zh + ' · ' + art["date"] + '">' + label_en + ' · ' + art["date"] + '</div>\n'
        '      <h3 data-zh="' + headline_zh + '">' + headline + '</h3>\n'
        '      <p data-zh="' + blurb_zh + '">' + blurb_en + '</p>\n'
        '      <a href="' + art["filename"] + '" data-zh="阅读全文 →">Read more →</a>\n'
        '    </div>\n'
    )


def build_pager(p, n, prev_link, next_link):
    parts = []
    if prev_link:
        parts.append('<a class="pg" href="' + prev_link + '" data-zh="← 更新的文章">← Newer posts</a>')
    else:
        parts.append('<span class="pg pg-disabled" data-zh="← 更新的文章">← Newer posts</span>')
    parts.append('<span class="pg-cur" data-zh="第 ' + str(p) + ' / ' + str(n) + ' 页">Page ' + str(p) + ' of ' + str(n) + '</span>')
    if next_link:
        parts.append('<a class="pg" href="' + next_link + '" data-zh="更早的文章 →">Older posts →</a>')
    else:
        parts.append('<span class="pg pg-disabled" data-zh="更早的文章 →">Older posts →</span>')
    return " ".join(parts)


def rebuild_indexes(today):
    """Cap /news at MAX_INDEX_CARDS and paginate the rest into archive pages."""
    arts = scan_articles()
    index_arts = arts[:MAX_INDEX_CARDS]
    archive_arts = arts[MAX_INDEX_CARDS:]
    last = today.strftime("%Y-%m-%d")

    note = ARCHIVE_NOTE_TEMPLATE.format(n=len(archive_arts)) if archive_arts else NOTE_EMPTY
    idx = (INDEX_TEMPLATE
           .replace("{CARDS}", "".join(card_html(a) for a in index_arts))
           .replace("{ARCHIVE_NOTE}", note)
           .replace("{LAST}", last))
    io_util.write_final(NEWS_INDEX, idx)

    existing = [f for f in os.listdir(ROOT)
               if f.startswith("news-archive") and f.endswith(".html")]
    if not archive_arts:
        for f in existing:
            os.remove(os.path.join(ROOT, f))
        print(f"  index rebuilt: {len(index_arts)} cards; archive cleared ({len(existing)} removed)")
        return

    n_pages = (len(archive_arts) + ARCHIVE_PAGE_SIZE - 1) // ARCHIVE_PAGE_SIZE
    needed = set()
    for p in range(1, n_pages + 1):
        chunk = archive_arts[(p - 1) * ARCHIVE_PAGE_SIZE: p * ARCHIVE_PAGE_SIZE]
        fname = "news-archive.html" if p == 1 else f"news-archive-{p}.html"
        canon = "news-archive" if p == 1 else f"news-archive-{p}"
        prev_link = ("news.html" if p == 1
                     else "news-archive.html" if p == 2
                     else f"news-archive-{p - 1}.html")
        next_link = f"news-archive-{p + 1}.html" if p < n_pages else None
        page = (ARCHIVE_TEMPLATE
                .replace("{CARDS}", "".join(card_html(a) for a in chunk))
                .replace("{PAGER}", build_pager(p, n_pages, prev_link, next_link))
                .replace("{CANON}", canon)
                .replace("{LAST}", last)
                .replace("{PAGE_TITLE}", "" if p == 1 else f" · Page {p}")
                .replace("{PAGE_TITLE_ZH}", "" if p == 1 else f" · 第 {p} 页")
                .replace("{PAGE_H1}", "" if p == 1 else f" · Page {p}"))
        io_util.write_final(os.path.join(ROOT, fname), page)
        needed.add(fname)
        print(f"  archive page {p}/{n_pages}: {fname} ({len(chunk)} posts)")

    for f in existing:
        if f not in needed:
            os.remove(os.path.join(ROOT, f))
            print(f"  removed stale archive page: {f}")


def main():
    today = datetime.datetime.utcnow()
    state = load_state()
    posted = set(state.get("posted", []))

    print("Fetching feeds...")
    items = []
    for feed in FEEDS:
        items.extend(fetch_feed(feed))
    print(f"  collected {len(items)} raw items")

    # filter relevance + recency + dedup + off-theme blocklist
    candidates = []
    for it in items:
        cats = categorize(it)
        if not cats:
            continue
        blob = (it["title"] + " " + it["summary"]).lower()
        title_l = it["title"].lower()
        if any(b in blob for b in BLOCK):
            continue
        if any(b in title_l for b in SOFTWARE_BLOCK):
            continue
        if set(cats) <= {"consumer"} and not any(w in title_l for w in STRONG_HW):
            continue
        # Theme governance (2026-12-02): drop headlines that are clearly consumer
        # deals/reviews/soft-news with no sourcing signal. Shared rule with the
        # sitemap exclusion and the noindex injector so the three layers agree.
        if is_off_theme(it["title"]):
            continue
        if it["link"] in posted:
            continue
        if it["pub"]:
            age = (today - it["pub"]).days
            if age > MAX_AGE_DAYS:
                continue
        it["cats"] = cats
        it["score"] = sum(CAT_WEIGHT.get(c, 0) for c in cats)
        candidates.append(it)

    # rank: procurement/product relevance first, then recency
    candidates.sort(key=lambda x: (x["score"], x["pub"] or datetime.datetime.min), reverse=True)
    chosen = candidates[:MAX_POSTS_PER_RUN]

    print(f"  {len(chosen)} items selected for publishing")
    generated = []
    for it in chosen:
        title_en, title_zh = make_titles(it)
        filename, doc = build_post(it, it["cats"], today, title_en, title_zh)
        io_util.write_final(os.path.join(ROOT, filename), doc)
        posted.add(it["link"])
        generated.append((filename, it["title"], it["cats"]))
        print(f"  + {filename}  [{','.join(it['cats'])}]  {it['title'][:60]}")

    # Rebuild /news (capped) + paginated archive from all posts on disk.
    rebuild_indexes(today)

    state["posted"] = list(posted)
    save_state(state)
    print(f"Done. {len(generated)} post(s) generated.")


if __name__ == "__main__":
    main()
