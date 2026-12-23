#!/usr/bin/env python3
"""Builds the static site into ./site from ./content and ./products.json.

Usage:  python3 build.py
Paste each tagged Amazon link into products.json ("link"), set the store tag
and site URL in config.json, run this again, and upload the ./site folder.
No dependencies beyond Python 3.
"""
import base64
import hashlib
import html
import json
import re
import shutil
from pathlib import Path
from urllib.parse import quote_plus

from art import icon, scene, SNOW_LAYER

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
OUT = ROOT / "docs"

CONFIG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
PRODUCTS = json.loads((ROOT / "products.json").read_text(encoding="utf-8"))
# Cache-buster for the files that change most: GitHub Pages serves assets with
# max-age=600 and no version in the URL, so a returning visitor could get new
# HTML/JS with a stale site.css (2026-12-22: blank cart panel on desktop).
# Hashing the sources means every change ships under a fresh URL.
ASSET_V = hashlib.md5(
    (ROOT / "assets/css/site.css").read_bytes()
    + (ROOT / "assets/js/splitter.js").read_bytes()
).hexdigest()[:8]

IG = CONFIG["instagram_url"]
IG_HANDLE = '<bdi dir="ltr">' + html.escape(CONFIG["instagram_handle"]) + "</bdi>"
TG = CONFIG.get("telegram_url", "")
SITE_NAME = CONFIG["site_name"]
BASE_URL = CONFIG["base_url"].rstrip("/")
AUTHOR_NAME = CONFIG.get("author_name", SITE_NAME)
AUTHOR_EMAIL = CONFIG.get("author_email", "")

DISCLOSURE_SHORT = (
    "הקישורים לאמזון באתר הם קישורי שותפים: אם תקנו דרכם, אני מקבל עמלה קטנה, "
    "בלי שום תוספת למחיר שלכם."
)
AMAZON_STATEMENT = "As an Amazon Associate I earn from qualifying purchases."
DISCLOSURE_SHORT_EN = (
    "Amazon links on this site are affiliate links: if you buy through them, "
    "I earn a small commission at no extra cost to you."
)
# Pages that exist in both languages: Hebrew path -> English path.
LANG_PAIRS = {
    "index.html": "en/index.html",
    "products.html": "en/products.html",
    "about.html": "en/about.html",
    "disclosure.html": "en/disclosure.html",
    "split-calculator.html": "en/split-calculator.html",
    "privacy.html": "en/privacy.html",
    "guides.html": "en/guides.html",
    "posts/amazon-ski-gear-israel-guide.html": "en/posts/amazon-ski-gear-israel-guide.html",
    "posts/split-orders-under-75.html": "en/posts/split-orders-under-75.html",
    "posts/camel-crown-ski-jacket.html": "en/posts/camel-crown-ski-jacket.html",
}
CAT_EN = {"מעיל": "Jackets", "מכנסיים": "Pants", "כפפות": "Gloves", "משקפי סקי": "Goggles",
          "קסדה": "Helmets", "שכבה תרמית": "Base layers", "אביזרים": "Accessories",
          "נעלי סקי": "Ski boots", "ילדים": "Kids"}


def parse(path):
    raw = path.read_text(encoding="utf-8")
    m = re.match(r"\s*<!--(.*?)-->\s*", raw, re.S)
    meta = {}
    for line in m.group(1).strip().splitlines():
        k, _, v = line.partition(":")
        meta[k.strip()] = v.strip()
    meta["body"] = raw[m.end():]
    meta["order"] = int(meta.get("order", 99))
    return meta


def amazon_href(pid):
    p = PRODUCTS[pid]
    tag = CONFIG.get("associate_tag", "").strip()
    if p.get("link"):
        url = p["link"]
        if tag:
            url += ("&" if "?" in url else "?") + "tag=" + quote_plus(tag)
        return url, True
    # Placeholder until the tagged link is pasted into products.json
    url = "https://www.amazon.com/s?k=" + quote_plus(p["search"])
    if tag:
        url += "&tag=" + quote_plus(tag)
    return url, False


def asin_of(pid):
    m = re.search(r"/dp/([A-Z0-9]{10})", PRODUCTS[pid].get("link", ""))
    return m.group(1) if m else ""


# Shekel ranges are converted at this rate to show package totals in dollars.
ILS_PER_USD = 3.3


def usd_range(pid):
    """(low, high) in dollars, from the product's price range."""
    rng = PRODUCTS[pid]["range_en"]
    nums = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", rng.replace(",", ""))]
    lo, hi = min(nums), max(nums)
    if "₪" in rng:
        lo, hi = lo / ILS_PER_USD, hi / ILS_PER_USD
    return lo, hi


MISSING = set()

POST_ART = {
    "amazon-ski-gear-israel-guide": ("box", "day"),
    "split-orders-under-75": ("coins", "gold"),
    "camel-crown-ski-jacket": ("jacket", "dawn"),
    "ski-pants-outdoor-ventures-vs-arctix": ("pants", "mint"),
    "ski-goggles-guide": ("goggles", "day"),
    "ski-helmet-guide": ("helmet", "night"),
    "sizing-guide": ("ruler", "mint"),
    "first-ski-trip-checklist": ("checklist", "gold"),
    "rent-or-buy": ("skis", "dusk"),
    "kids-ski-gear-amazon": ("helmet", "day"),
    "bansko-gear-guide": ("mountain", "day"),
    "gudauri-gear-guide": ("mountain", "night"),
    "alps-gear-guide": ("mountain", "dawn"),
}
POST_PHOTO = {
    "amazon-ski-gear-israel-guide": ("assets/img/skier-red.jpg", "גולש סקי במעיל אדום יורד במדרון מושלג"),
    "first-ski-trip-checklist": ("assets/img/hero-sm.jpg", "גולש סקי בשלג טרי בשקיעה"),
}


def banner_art(slug, prefix, height, uid, skier=True):
    if slug in POST_PHOTO:
        src, alt = POST_PHOTO[slug]
        return f'<img class="photo" src="{prefix}{src}" alt="{html.escape(alt)}" loading="lazy">'
    return scene(POST_ART[slug][1], height, skier=skier, uid=uid)


CAT_ICON = {"מעיל": "jacket", "מכנסיים": "pants", "כפפות": "glove", "משקפי סקי": "goggles",
            "קסדה": "helmet", "שכבה תרמית": "layers", "אביזרים": "socks", "נעלי סקי": "skis", "ילדים": "jacket"}


def product_card(pid, prefix="../", lang="he"):
    p = PRODUCTS[pid]
    href, real = amazon_href(pid)
    if not real:
        MISSING.add(pid)
    if lang == "en":
        checked = p.get("checked_en", CONFIG.get("prices_checked_en", ""))
        checked_line = f' <span class="product-checked">(checked {html.escape(checked)})</span>' if checked and not p.get("unchecked") else ""
    else:
        checked = p.get("checked", CONFIG.get("prices_checked", ""))
        checked_line = f' <span class="product-checked">(נבדק ב-{html.escape(checked)})</span>' if checked and not p.get("unchecked") else ""
    if p.get("image"):
        thumb = (f'<div class="product-thumb has-img">'
                 f'<img src="{prefix}{html.escape(p["image"])}" alt="{html.escape(p.get("name_en", p["name"]) if lang == "en" else p["name"])}" '
                 f'loading="lazy" width="800" height="800"></div>')
    else:
        thumb = f'<div class="product-thumb">{icon(p.get("icon", CAT_ICON.get(p["category"], "snowflake")), 40)}</div>'
    if lang == "en":
        cat = CAT_EN.get(p["category"], p["category"])
        rng = p.get("range_en", p["range"])
        name = p.get("name_en", p["name"])
        note = p.get("note_en", p["note"])
        return f"""
<div class="product" id="p-{pid}">
  {thumb}
  <div class="product-main">
  <div class="product-top">
    <span class="product-cat">{html.escape(cat)}</span>
    <span class="product-range">Price range: {html.escape(rng)}{checked_line}</span>
  </div>
  <h3 class="product-name">{html.escape(name)}</h3>
  <p class="product-note">{note}</p>
  <div class="card-actions">
  <a class="btn" href="{html.escape(href)}" target="_blank" rel="sponsored nofollow noopener"
     data-product="{pid}">See it on Amazon \u2192</a>
  </div>
  <p class="product-small">Prices and availability change, and shipping eligibility changes by size. On the product page, confirm your exact size ships to Israel, check that it says "No Import Charges", and check the cart total before paying — keep the order under $75.</p>
  </div>
</div>"""
    return f"""
<div class="product" id="p-{pid}">
  {thumb}
  <div class="product-main">
  <div class="product-top">
    <span class="product-cat">{html.escape(p['category'])}</span>
    <span class="product-range">טווח מחיר: {html.escape(p['range'])}{checked_line}</span>
  </div>
  <h3 class="product-name">{html.escape(p['name'])}</h3>
  <p class="product-note">{p['note']}</p>
  <div class="card-actions">
  <a class="btn" href="{html.escape(href)}" target="_blank" rel="sponsored nofollow noopener"
     data-product="{pid}">לצפייה באמזון ←</a>
  </div>
  <p class="product-small">המחיר והזמינות משתנים, וגם הזכאות למשלוח משתנה לפי מידה. בדקו בעמוד המוצר שהמידה המדויקת שלכם נשלחה לישראל, שמופיע "No Import Charges", ובדקו את סכום הסל לפני התשלום — שמרו את ההזמנה מתחת ל-$75.</p>
  </div>
</div>"""


def render_body(body, prefix="", lang="he"):
    body = re.sub(r"\[\[product:([a-z0-9-]+)\]\]", lambda m: product_card(m.group(1), prefix, lang), body)
    body = re.sub(r"\{\{ICON:([a-z]+)\}\}", lambda m: icon(m.group(1), 40), body)
    body = re.sub(r"\{\{SCENE:([a-z]+):([a-z0-9]+):(\d+)\}\}",
                  lambda m: scene(m.group(1), int(m.group(3)), uid=m.group(2)), body)
    body = body.replace("{{SNOW}}", SNOW_LAYER)
    body = body.replace("{{IG}}", IG).replace("{{IG_HANDLE}}", IG_HANDLE)
    return body



def scene_file(slug):
    return f"assets/img/scenes/{slug}.svg"


def art_src(slug):
    if slug in POST_PHOTO:
        return POST_PHOTO[slug]
    return scene_file(slug), ""


def lang_switch(pre, lang, alt_path):
    """HE | EN switch. alt_path is the counterpart page path (site-relative)
    or None, in which case the other language links to its home page."""
    if lang == "en":
        he_href = pre + (alt_path or "index.html")
        en_href = "#"
        return (f'<span class="lang-switch"><a href="{he_href}" hreflang="he" lang="he">HE</a>'
                f'<span aria-hidden="true">|</span>'
                f'<a href="{en_href}" hreflang="en" lang="en" aria-current="true" class="is-current">EN</a></span>')
    en_href = pre + (alt_path or "en/index.html")
    return (f'<span class="lang-switch"><a href="#" hreflang="he" lang="he" aria-current="true" class="is-current">HE</a>'
            f'<span aria-hidden="true">|</span>'
            f'<a href="{en_href}" hreflang="en" lang="en">EN</a></span>')


def header(pre, lang="he", alt_path=None):
    if lang == "en":
        return f"""<header id="topbar">
  <a class="logo" href="{pre}en/index.html">{icon('snowflake', 24, 'logo-ico')}<span>{html.escape(SITE_NAME)}</span></a>
  <nav>
    <a href="{pre}en/index.html#kits">Packages</a>
    <a href="{pre}en/products.html">Single items</a>
    {lang_switch(pre, lang, alt_path)}
  </nav>
</header>
<div class="disclosure-bar">{DISCLOSURE_SHORT_EN} <a href="{pre}en/disclosure.html">Details</a></div>"""
    return f"""<header id="topbar">
  <a class="logo" href="{pre}index.html">{icon('snowflake', 24, 'logo-ico')}<span>{html.escape(SITE_NAME)}</span></a>
  <nav>
    <a href="{pre}index.html#kits">חבילות</a>
    <a href="{pre}products.html">פריטים בודדים</a>
    {lang_switch(pre, lang, alt_path)}
  </nav>
</header>
<div class="disclosure-bar">{DISCLOSURE_SHORT} <a href="{pre}disclosure.html">פרטים</a></div>"""



def sticky_bar(pre, lang="he"):
    """Thumb-friendly bottom bar on phones."""
    if lang == "en":
        return (f'<nav class="sticky-bar" aria-label="Quick actions">'
                f'<a href="{pre}en/index.html#kits">Packages</a>'
                f'<a href="{pre}en/products.html">Single items</a></nav>')
    return (f'<nav class="sticky-bar" aria-label="פעולות מהירות">'
            f'<a href="{pre}index.html#kits">חבילות</a>'
            f'<a href="{pre}products.html">פריטים בודדים</a></nav>')


def author_box(pre):
    mail = (f' · <a href="mailto:{html.escape(AUTHOR_EMAIL)}" dir="ltr">{html.escape(AUTHOR_EMAIL)}</a>'
            if AUTHOR_EMAIL else "")
    return f"""<aside class="author-box">
  <img class="author-photo" src="{pre}assets/img/natan.svg" alt="{html.escape(AUTHOR_NAME)}" width="320" height="320" loading="lazy">
  <div class="author-box-text">
  <p class="author-name">נכתב על ידי {html.escape(AUTHOR_NAME)}</p>
  <p>גולש סקי מבית שמש, עם כמה עונות ניסיון בניו המפשייר (ארה״ב), גודאורי (גאורגיה) ובורובץ (בולגריה). כותב את מדריכי skiongear בעברית כדי שישראלים יוכלו להצטייד לסקי מאמזון בלי לשלם מע״מ מיותר. <a href="{pre}about.html">עוד עליי ועל האתר</a>{mail}</p>
  </div>
</aside>"""


def author_box_en(pre):
    mail = (f' · <a href="mailto:{html.escape(AUTHOR_EMAIL)}">{html.escape(AUTHOR_EMAIL)}</a>'
            if AUTHOR_EMAIL else "")
    return f"""<aside class="author-box">
  <img class="author-photo" src="{pre}assets/img/natan.svg" alt="Natan Akselrud" width="320" height="320" loading="lazy">
  <div class="author-box-text">
  <p class="author-name">Written by Natan Akselrud</p>
  <p>A skier from Beit Shemesh, with several seasons of experience in New Hampshire (USA), Gudauri (Georgia) and Borovets (Bulgaria). I write the skiongear guides so Israelis can gear up for skiing from Amazon without paying unnecessary VAT. <a href="{pre}en/about.html">More about me and the site</a>{mail}</p>
  </div>
</aside>"""


def footer(pre, lang="he"):
    if lang == "en":
        return f"""<footer class="wrapper style1 align-center site-foot">
  <div class="inner">
    <ul class="icons">
      <li><a href="{IG}" class="icon brands style2 fa-instagram" target="_blank" rel="noopener"><span class="label">Instagram</span></a></li>
    </ul>
    <p>{DISCLOSURE_SHORT_EN}</p>
    <p>{AMAZON_STATEMENT}</p>
    <p class="small">Prices, shipping and the VAT-exemption cap change. Always check your cart before paying. This site does not give tax or customs advice.</p>
    <p><a href="{pre}en/guides.html">Guides</a> · <a href="{pre}en/split-calculator.html">Order calculator</a> · <a href="{pre}en/disclosure.html">Disclosure</a> · <a href="{pre}en/privacy.html">Privacy</a> · <a href="{pre}en/about.html">About</a>{f' · <a href="mailto:{html.escape(AUTHOR_EMAIL)}">{html.escape(AUTHOR_EMAIL)}</a>' if AUTHOR_EMAIL else ""}</p>
    <p class="small">&copy; {CONFIG['year']} {html.escape(SITE_NAME)} · Design: <a href="https://html5up.net" target="_blank" rel="noopener">HTML5 UP</a> (<a href="https://html5up.net/license" target="_blank" rel="noopener">CC BY 3.0</a>)</p>
  </div>
</footer>"""
    tg_line = (f'<p>מעדיפים טלגרם? יש גם <a href="{TG}" target="_blank" rel="noopener">רשימת דילים בטלגרם</a>.</p>' if TG else "")
    return f"""<footer class="wrapper style1 align-center site-foot">
  <div class="inner">
    <ul class="icons">
      <li><a href="{IG}" class="icon brands style2 fa-instagram" target="_blank" rel="noopener"><span class="label">Instagram</span></a></li>
    </ul>
    {tg_line}
    <p>{DISCLOSURE_SHORT}</p>
    <p dir="ltr">{AMAZON_STATEMENT}</p>
    <p class="small">המחירים, המשלוח ותקרת הפטור ממע"מ משתנים. תמיד בדקו את סל הקניות לפני התשלום. האתר אינו מייעץ ייעוץ מס או מכס.</p>
    <p><a href="{pre}guides.html">מדריכים</a> · <a href="{pre}split-calculator.html">מחשבון הזמנות</a> · <a href="{pre}disclosure.html">גילוי נאות</a> · <a href="{pre}privacy.html">פרטיות</a> · <a href="{pre}about.html">אודות</a>{f' · <a href="mailto:{html.escape(AUTHOR_EMAIL)}" dir="ltr">{html.escape(AUTHOR_EMAIL)}</a>' if AUTHOR_EMAIL else ""}</p>
    <p class="small">&copy; {CONFIG['year']} {html.escape(SITE_NAME)} · עיצוב: <a href="https://html5up.net" target="_blank" rel="noopener">HTML5 UP</a> (<a href="https://html5up.net/license" target="_blank" rel="noopener">CC BY 3.0</a>), מותאם לעברית</p>
  </div>
</footer>"""


HE_MONTHS = {"ינואר": 1, "פברואר": 2, "מרץ": 3, "אפריל": 4, "מאי": 5, "יוני": 6,
             "יולי": 7, "אוגוסט": 8, "ספטמבר": 9, "אוקטובר": 10, "נובמבר": 11, "דצמבר": 12}


def iso_date(meta):
    if meta.get("updated_iso"):
        return meta["updated_iso"]
    m = re.match(r"(\S+)\s+(\d{4})", meta.get("updated", ""))
    if m and m.group(1) in HE_MONTHS:
        return f"{m.group(2)}-{HE_MONTHS[m.group(1)]:02d}-01"
    return ""


def read_minutes(body):
    words = len(re.sub(r"<[^>]+>", " ", body).split())
    return max(2, round(words / 180))


def page(title, description, sections, path, extra_head="", scripts=(), lang="he"):
    pre = "../" * path.count("/")
    canonical = f"{BASE_URL}/{path}" if BASE_URL else ""
    canon_tag = f'<link rel="canonical" href="{canonical}">' if canonical else ""
    # Counterpart in the other language, when one exists.
    if lang == "en":
        alt_path = next((he for he, en in LANG_PAIRS.items() if en == path), None)
        he_path, en_path = alt_path, path
    else:
        alt_path = LANG_PAIRS.get(path)
        he_path, en_path = path, alt_path
    hreflang_tags = ""
    if BASE_URL and he_path and en_path:
        hreflang_tags = (
            f'<link rel="alternate" hreflang="he" href="{BASE_URL}/{he_path}">\n'
            f'<link rel="alternate" hreflang="en" href="{BASE_URL}/{en_path}">\n'
            f'<link rel="alternate" hreflang="x-default" href="{BASE_URL}/{he_path}">'
        )
    direction = "ltr" if lang == "en" else "rtl"
    og_locale = "en_US" if lang == "en" else "he_IL"
    return f"""<!DOCTYPE HTML>
<!--
	Design based on Story by HTML5 UP
	html5up.net | @ajlkn
	Free for personal and commercial use under the CCA 3.0 license (html5up.net/license)
-->
<html lang="{lang}" dir="{direction}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(description)}">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(description)}">
<meta property="og:locale" content="{og_locale}">
<meta property="og:image" content="{BASE_URL}/assets/img/og.jpg">
<meta name="twitter:card" content="summary_large_image">
{extra_head}
{canon_tag}
{hreflang_tags}
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>❄</text></svg>">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Rubik:wght@300;400;500;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{pre}assets/css/main.css">
<link rel="stylesheet" href="{pre}assets/css/site.css?v={ASSET_V}">
<noscript><link rel="stylesheet" href="{pre}assets/css/noscript.css"></noscript>
</head>
<body class="is-preload">
<div id="wrapper" class="divided">
{header(pre, lang, alt_path)}
{sections}
{footer(pre, lang)}
{sticky_bar(pre, lang)}
</div>
<script src="{pre}assets/js/jquery.min.js"></script>
<script src="{pre}assets/js/jquery.scrollex.min.js"></script>
<script src="{pre}assets/js/jquery.scrolly.min.js"></script>
<script src="{pre}assets/js/browser.min.js"></script>
<script src="{pre}assets/js/breakpoints.min.js"></script>
<script src="{pre}assets/js/util.js"></script>
<script src="{pre}assets/js/main.js"></script>
{"".join(f'<script src="{pre}assets/js/{js}?v={ASSET_V}"></script>' for js in scripts)}
</body>
</html>
"""



# Packages: the main thing on the site. Each is one $50-75 order.
# "usd" is the package total as a range, set from prices checked on Amazon on
# "checked"; it must stay inside $50-$75. Packages without it (kids) show the
# sum of the items' estimated ranges.
# If every item has an ASIN, the button adds the package to the Amazon cart;
# otherwise there is one Amazon button per item.
CHECKED = {"checked": "23 בדצמבר 2026", "checked_en": "23 December 2026"}
KITS = [
    {"name_he": "מעיל + משקפי סקי", "name_en": "Jacket + goggles",
     "items": ["camel-crown-jacket", "odoland-goggles"], "usd": (58, 66), **CHECKED},
    {"name_he": "מכנסיים + משקפי סקי", "name_en": "Pants + goggles",
     "items": ["outdoor-ventures-pants", "odoland-goggles"], "usd": (60, 68), **CHECKED},
    {"name_he": "קסדה + משקפי סקי (סט אחד)", "name_en": "Helmet + goggles (one set)",
     "items": ["odoland-helmet"], "usd": (45, 55), **CHECKED},
    {"name_he": "ילדים: מכנסיים + משקפי סקי", "name_en": "Kids: pants + goggles",
     "items": ["arctix-kids-pants", "kids-ski-goggles"]},
    {"name_he": "ילדים: קסדה + משקפי סקי", "name_en": "Kids: helmet + goggles",
     "items": ["kids-ski-helmet", "kids-ski-goggles"]},
]


def kit_card(kit, pre, lang):
    en = lang == "en"
    pids = kit["items"]
    rel = ' target="_blank" rel="sponsored nofollow noopener"'

    def name(pid):
        return html.escape(PRODUCTS[pid]["name_en" if en else "name"])

    imgs = inside = ""
    for pid in pids:
        p = PRODUCTS[pid]
        if p.get("image"):
            imgs += f'<img src="{pre}{html.escape(p["image"])}" alt="{name(pid)}" loading="lazy" width="800" height="800">'
        else:
            imgs += f'<span class="kit-ico">{icon(p.get("icon", CAT_ICON.get(p["category"], "snowflake")), 48)}</span>'
        inside += f'<li><a href="{html.escape(amazon_href(pid)[0])}"{rel}>{name(pid)}</a></li>'

    if kit.get("usd"):
        lo, hi = kit["usd"]
        aim = f"About ${lo}–${hi}" if en else f"בערך בין ${lo} ל-${hi}"
        total = (f"Before shipping, checked {kit['checked_en']}" if en
                 else f"לפני משלוח, נבדק ב-{kit['checked']}")
    else:
        lo = round(sum(usd_range(pid)[0] for pid in pids))
        hi = round(sum(usd_range(pid)[1] for pid in pids))
        aim = "Aim for $50–$75 in the cart" if en else "המטרה: בין $50 ל-$75 בסל"
        total = (f"Estimated range: ${lo}–${hi} before shipping" if en
                 else f"הערכה: בין ${lo} ל-${hi} לפני משלוח")

    if all(asin_of(pid) for pid in pids):
        q = [f"AssociateTag={quote_plus(CONFIG.get('associate_tag', ''))}"]
        for i, pid in enumerate(pids, 1):
            q += [f"ASIN.{i}={asin_of(pid)}", f"Quantity.{i}=1"]
        href = "https://www.amazon.com/gp/aws/cart/add.html?" + "&".join(q)
        label = "Add the package to my Amazon cart" if en else "הוסיפו את החבילה לסל באמזון"
        btns = f'<a class="btn" href="{html.escape(href)}"{rel}>{label}</a>'
        note = ("Choose your size and color on Amazon. " if en else "בחרו מידה וצבע באמזון. ")
    else:
        short = {"pants": ("Pants", "מכנסיים"), "helmet": ("Helmet", "קסדה"), "goggles": ("Goggles", "משקפיים")}
        btns = "".join(
            f'<a class="btn" href="{html.escape(amazon_href(pid)[0])}"{rel}>'
            f'{short[PRODUCTS[pid]["icon"]][0 if en else 1]} {"on Amazon →" if en else "באמזון ←"}</a>' for pid in pids)
        note = ("Choose your size on Amazon. " if en else "בחרו מידה באמזון. ")
    if len(pids) > 1:
        note += ("Check the cart total before paying — over $75? Remove the cheapest item or order separately, 3 days apart. Confirm each item ships to Israel in your size." if en
                 else "בדקו את סכום הסל לפני התשלום — עבר את $75? הורידו את הפריט הזול ביותר או הזמינו בנפרד, בהפרש של 3 ימים. ודאו שכל פריט נשלח לישראל במידה שלכם.")
    else:
        note += ("Check the cart total before paying, that goggles are included, and that it ships to Israel in your size with free shipping." if en
                 else "בדקו את סכום הסל לפני התשלום, שהסט כולל משקפיים, ושהוא נשלח לישראל במידה שלכם עם משלוח חינם.")
    return f"""
<div class="kit-card">
  <div class="kit-imgs">{imgs}</div>
  <h3>{html.escape(kit["name_en" if en else "name_he"])}</h3>
  <ul class="kit-inside">{inside}</ul>
  <p class="kit-aim">{aim}</p>
  <p class="kit-total">{total}</p>
  <div class="kit-btns">{btns}</div>
  <p class="product-small">{note}</p>
</div>"""


def kits_section(pre, lang):
    cards = "".join(kit_card(k, pre, lang) for k in KITS)
    if lang == "en":
        title = "Pick a package"
        sub = ("Each package is one Amazon order, planned to land between $50 and $75 with headroom under the cap: "
               "above the free-shipping line, below the VAT cap. I check the prices and "
               "write the date on every package.")
        note = ("⚠️ Prices on Amazon move a lot, and I can't see live prices from here — "
                "so every package shows a price range, the date I checked it, and headroom "
                "under the $75 cap. <strong>Before you pay, check the total in your Amazon "
                "cart.</strong> If it drifted over $75, remove the cheapest item or split "
                "the order (3 days apart) — over the cap you pay 18% VAT on everything. "
                "Also confirm each item ships to Israel in your exact size: eligibility "
                "changes by size (for example, the jacket above ships in Large but not "
                "Medium, as of our last check).")
    else:
        title = "בחרו חבילה"
        sub = ("כל חבילה היא הזמנה אחת באמזון, מתוכננת לנחות בין $50 ל-$75 עם מרווח ביטחון מתחת לתקרה: "
               "מעל קו המשלוח החינם, מתחת לתקרת המע\"מ. אני בודק את המחירים וכותב "
               "את תאריך הבדיקה על כל חבילה.")
        note = ("⚠️ המחירים באמזון זזים הרבה, ואני לא יכול לראות מחירים חיים מכאן — "
                "לכן על כל חבילה מופיע טווח מחירים, תאריך הבדיקה ומרווח ביטחון מתחת "
                "לתקרת ה-$75. <strong>לפני התשלום, בדקו את הסכום בסל באמזון.</strong> "
                "אם הוא גלש מעל $75, הורידו את הפריט הזול ביותר או פצלו את ההזמנה "
                "(בהפרש של 3 ימים) — מעל התקרה משלמים 18% מע\"מ על הכל. "
                "ודאו גם שכל פריט נשלח לישראל במידה המדויקת שלכם: הזכאות למשלוח "
                "משתנה לפי מידה (למשל, המעיל שלמעלה נשלח במידה L אבל לא ב-M, "
                "נכון לבדיקה האחרונה שלנו).")
    return f"""
<section class="wrapper style1 tool-wrap kits-wrap" id="kits">
  <div class="inner">
    <h2>{title}</h2>
    <p>{sub}</p>
    <div class="kits">{cards}</div>
    <p class="price-note checkout-warn">{note}</p>
  </div>
</section>"""


def products_page(lang="he"):
    en = lang == "en"
    pre = "../" if en else ""
    order = list(CAT_ICON)
    pids = sorted(PRODUCTS, key=lambda k: order.index(PRODUCTS[k]["category"]))
    items = "\n".join(f'<div class="prod-item">{product_card(pid, pre, lang)}</div>' for pid in pids)
    if en:
        crumb, h1 = "Home", "Single items"
        lead = "Prefer to pick item by item? These are the same jackets, pants, goggles and helmets that go into the packages, one by one."
        singles_note = ('Heads up: a single item under $49 may not get free shipping to Israel, '
                        'and prices here are ranges with the date I checked them — the final price '
                        'is on Amazon. For most people the <a href="index.html#kits">packages</a> '
                        'work out better: one order, free shipping, no VAT. Either way, check the cart '
                        'total before paying — if it drifted over $75, remove the cheapest item '
                        'or split the order 3 days apart.')
    else:
        crumb, h1 = "ראשי", "פריטים בודדים"
        lead = "מעדיפים לבחור פריט-פריט? אלה אותם מעילים, מכנסיים, משקפיים וקסדות שבחבילות, כל אחד לבד."
        singles_note = ('שימו לב: פריט בודד מתחת ל-$49 עלול לא לכלול משלוח חינם לישראל, '
                        'והמחירים כאן הם טווחים עם תאריך הבדיקה — המחיר הסופי באמזון. '
                        'לרוב האנשים <a href="index.html#kits">החבילות</a> משתלמות יותר: '
                        'הזמנה אחת, משלוח חינם, בלי מע\"מ. בכל מקרה, בדקו את סכום הסל לפני התשלום — '
                        'אם הוא גלש מעל $75, הורידו את הפריט הזול ביותר או פצלו את ההזמנה '
                        'בהפרש של 3 ימים.')
    return f"""
<section class="wrapper style1 tool-head" id="items">
  <div class="inner">
    <p class="crumbs"><a href="index.html">{crumb}</a> / {h1}</p>
    <h1>{h1}</h1>
    <p class="major">{lead}</p>
    <p class="singles-note">{singles_note}</p>
  </div>
</section>
<section class="wrapper style1 tool-wrap">
  <div class="inner">
    <div class="prod-grid">
{items}
    </div>
  </div>
</section>
{kits_section(pre, lang)}"""


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "posts").mkdir(parents=True)
    shutil.copytree(ROOT / "assets", OUT / "assets", ignore=shutil.ignore_patterns("style-old.css"))
    (OUT / "assets/img/scenes").mkdir(parents=True, exist_ok=True)
    for slug, (_, theme) in POST_ART.items():
        svg = scene(theme, 700, uid="x").replace('<svg class="scene"', '<svg xmlns="http://www.w3.org/2000/svg" class="scene"', 1)
        svg = svg.replace('viewBox="0 0 1200 700"', 'viewBox="250 0 800 700"')
        (OUT / scene_file(slug)).write_text(svg, encoding="utf-8")
    for name, theme in [("home-gear", "dawn"), ("home-dest", "night"), ("home-ig", "dusk")]:
        svg = scene(theme, 700, uid="x").replace('<svg class="scene"', '<svg xmlns="http://www.w3.org/2000/svg" class="scene"', 1)
        svg = svg.replace('viewBox="0 0 1200 700"', 'viewBox="250 0 800 700"')
        (OUT / scene_file(name)).write_text(svg, encoding="utf-8")

    # Destination/packing guides removed 2026-12-21: the site sells gear, not trips.
    # Gloves, layers, boots, add-ons and mixed-basket guides removed 2026-12-22:
    # the site sells only jackets, pants, goggles and helmets.
    REMOVED_SLUGS = {"bansko-gear-guide", "gudauri-gear-guide", "alps-gear-guide",
                     "ski-gloves-trendoux-vs-mcti", "base-layers-guide", "ski-boots-guide",
                     "small-add-ons-free-shipping", "ski-gear-under-75"}
    posts = sorted(
        (m for m in (parse(p) for p in (CONTENT / "posts").glob("*.html")) if m["slug"] not in REMOVED_SLUGS),
        key=lambda m: m["order"],
    )
    for slug in REMOVED_SLUGS:
        (OUT / "posts" / f"{slug}.html").write_text(
            '<!DOCTYPE html><html lang="he" dir="rtl"><head><meta charset="utf-8">'
            '<meta http-equiv="refresh" content="0; url=../index.html">'
            '<title>הדף הועבר | skiongear</title></head><body>'
            '<p>הדף הזה הוסר. <a href="../index.html">לחבילות הציוד</a></p></body></html>\n',
            encoding="utf-8",
        )
    for i, post in enumerate(posts):
        nxt = posts[(i + 1) % len(posts)]
        body = render_body(post["body"], "../")
        src, alt = art_src(post["slug"])
        sections = f"""
<section class="banner style1 orient-left content-align-right image-position-center onload-image-fade-in onload-content-fade-left post-head">
  <div class="content">
    <p class="crumbs"><a href="../index.html">ראשי</a> / {html.escape(post['tag'])}</p>
    <h1>{html.escape(post['title'])}</h1>
    <p class="major">{html.escape(post['description'])}</p>
    <p class="meta">{icon(POST_ART[post['slug']][0], 22, 'meta-ico')} עודכן: {post['updated']} · {read_minutes(body)} דקות קריאה</p>
  </div>
  <div class="image"><img src="../{src}" alt="{html.escape(alt)}"></div>
</section>
<section class="wrapper style1 post-wrap">
  <div class="inner post-body">
  {body}
  {author_box("../")}
  </div>
</section>
<section class="wrapper style1 align-center color1 invert onscroll-fade-in">
  <div class="inner">
    <h2>הדילים עולים קודם לאינסטגרם</h2>
    <p>סרטונים קצרים, השוואות וקופונים חדשים 2-3 פעמים בשבוע. מחפשים משהו ספציפי? שלחו לנו הודעה שם.</p>
    <ul class="actions special">
      <li><a class="button primary" href="{IG}" target="_blank" rel="noopener">עקבו אחרי {IG_HANDLE}</a></li>
      <li><a class="button" href="{nxt['slug']}.html">המדריך הבא: {html.escape(nxt['tag'])}</a></li>
    </ul>
  </div>
</section>"""
        ld = json.dumps({
            "@context": "https://schema.org", "@type": "Article",
            "headline": post["title"], "description": post["description"],
            "inLanguage": "he", "dateModified": iso_date(post),
            "author": {"@type": "Person", "name": AUTHOR_NAME, "url": f"{BASE_URL}/about.html",
                       "sameAs": [IG]},
            "publisher": {"@type": "Organization", "name": SITE_NAME},
            "mainEntityOfPage": f"{BASE_URL}/posts/{post['slug']}.html",
        }, ensure_ascii=False)
        extra = (f'<meta property="og:type" content="article">\n'
                 f'<script type="application/ld+json">{ld}</script>')
        (OUT / "posts" / f"{post['slug']}.html").write_text(
            page(f"{post['title']} | {SITE_NAME}", post["description"], sections, f"posts/{post['slug']}.html", extra),
            encoding="utf-8",
        )

    home = render_body((CONTENT / "home.html").read_text(encoding="utf-8")).replace("{{KITS}}", kits_section("", "he"))
    (OUT / "index.html").write_text(
        page(f"{SITE_NAME} | ציוד סקי מאמזון בלי מכס", CONFIG["description"], home, "index.html"),
        encoding="utf-8",
    )
    guide_items = "\n".join(
        f'<li><a href="posts/{p["slug"]}.html">{html.escape(p["title"])}</a>'
        f'<span>{html.escape(p["description"])}</span></li>' for p in posts)
    guides_sections = f"""
<section class="wrapper style1 tool-head">
  <div class="inner">
    <p class="crumbs"><a href="index.html">ראשי</a> / מדריכים</p>
    <h1>כל המדריכים</h1>
    <p class="major">{len(posts)} מדריכים בעברית על ציוד סקי: מה לקנות, מה שווה את הכסף, ואיך להזמין נכון.</p>
  </div>
</section>
<section class="wrapper style1 tool-wrap">
  <div class="inner">
    <ul class="guides-list">
{guide_items}
    </ul>
  </div>
</section>"""
    (OUT / "guides.html").write_text(
        page(f"כל המדריכים | {SITE_NAME}", "כל מדריכי ציוד הסקי בעברית: מה לקנות מאמזון, מה לשכור, ואיך להזמין מתחת לתקרת הפטור ממע\"מ.",
             guides_sections, "guides.html"),
        encoding="utf-8",
    )
    for name, title in [("about", "אודות"), ("disclosure", "גילוי נאות"), ("privacy", "מדיניות פרטיות")]:
        body = render_body((CONTENT / f"{name}.html").read_text(encoding="utf-8"))
        sections = f'<section class="wrapper style1 post-wrap simple-page"><div class="inner post-body">{body}</div></section>'
        (OUT / f"{name}.html").write_text(
            page(f"{title} | {SITE_NAME}", f"{title} - {SITE_NAME}", sections, f"{name}.html"),
            encoding="utf-8",
        )

    # Order splitter
    calc = parse(CONTENT / "split-calculator.html")
    (OUT / "split-calculator.html").write_text(
        page(f"{calc['title']} | {SITE_NAME}", calc["description"], render_body(calc["body"]),
             "split-calculator.html", scripts=("splitter.js",)),
        encoding="utf-8",
    )

    # English version (home, products, calculator, about, disclosure, privacy).
    # Audience: English-speaking Israelis, so the under-$75 VAT hook stays.
    (OUT / "en").mkdir(parents=True, exist_ok=True)
    en_home = render_body((CONTENT / "en" / "home.html").read_text(encoding="utf-8")).replace("{{KITS}}", kits_section("../", "en"))
    (OUT / "en" / "index.html").write_text(
        page(f"{SITE_NAME} | Ski gear from Amazon to Israel, under $75 an order",
             "Ski gear guides for Israelis ordering from Amazon: jackets, pants, goggles and helmets at sane prices, in orders that stay under the $75 VAT-exemption cap.",
             en_home, "en/index.html", lang="en"),
        encoding="utf-8",
    )
    for name, title in [("about", "About"), ("disclosure", "Disclosure"), ("privacy", "Privacy")]:
        body = render_body((CONTENT / "en" / f"{name}.html").read_text(encoding="utf-8"))
        sections = f'<section class="wrapper style1 post-wrap simple-page"><div class="inner post-body">{body}</div></section>'
        (OUT / "en" / f"{name}.html").write_text(
            page(f"{title} | {SITE_NAME}", f"{title} - {SITE_NAME}", sections, f"en/{name}.html", lang="en"),
            encoding="utf-8",
        )
    en_calc = parse(CONTENT / "en" / "split-calculator.html")
    (OUT / "en" / "split-calculator.html").write_text(
        page(f"{en_calc['title']} | {SITE_NAME}", en_calc["description"], render_body(en_calc["body"]),
             "en/split-calculator.html", scripts=("splitter.js",), lang="en"),
        encoding="utf-8",
    )
    (OUT / "en" / "products.html").write_text(
        page(f"All products: ski gear from Amazon in VAT-free orders | {SITE_NAME}",
             "Ski jackets, ski pants, goggles and helmets from Amazon, as ready packages or one by one.",
             products_page(lang="en"), "en/products.html", lang="en"),
        encoding="utf-8",
    )

    # English guides: the top 3 translated so far; the rest stay Hebrew.
    en_posts = sorted(
        (parse(p) for p in (CONTENT / "en" / "posts").glob("*.html")),
        key=lambda m: m["order"],
    )
    (OUT / "en" / "posts").mkdir(parents=True, exist_ok=True)
    for i, post in enumerate(en_posts):
        nxt = en_posts[(i + 1) % len(en_posts)]
        body = render_body(post["body"], "../../", "en")
        src, alt = art_src(post["slug"])
        if post["slug"] == "amazon-ski-gear-israel-guide":
            alt = "Skier in a red jacket coming down a snowy slope"
        sections = f"""
<section class="banner style1 orient-left content-align-left image-position-center onload-image-fade-in onload-content-fade-left post-head">
  <div class="content">
    <p class="crumbs"><a href="../index.html">Home</a> / <a href="../guides.html">Guides</a> / {html.escape(post['tag'])}</p>
    <h1>{html.escape(post['title'])}</h1>
    <p class="major">{html.escape(post['description'])}</p>
    <p class="meta">{icon(POST_ART[post['slug']][0], 22, 'meta-ico')} Updated: {post['updated']} · {read_minutes(body)} min read</p>
  </div>
  <div class="image"><img src="../../{src}" alt="{html.escape(alt)}"></div>
</section>
<section class="wrapper style1 post-wrap">
  <div class="inner post-body">
  {body}
  {author_box_en("../../")}
  </div>
</section>
<section class="wrapper style1 align-center color1 invert onscroll-fade-in">
  <div class="inner">
    <h2>Deals go up on Instagram first</h2>
    <p>Short videos, comparisons and new coupons 2-3 times a week. Looking for something specific? Send us a message there.</p>
    <ul class="actions special">
      <li><a class="button primary" href="{IG}" target="_blank" rel="noopener">Follow {IG_HANDLE}</a></li>
      <li><a class="button" href="{nxt['slug']}.html">Next guide: {html.escape(nxt['tag'])}</a></li>
    </ul>
  </div>
</section>"""
        ld = json.dumps({
            "@context": "https://schema.org", "@type": "Article",
            "headline": post["title"], "description": post["description"],
            "inLanguage": "en", "dateModified": iso_date(post),
            "author": {"@type": "Person", "name": "Natan Akselrud", "url": f"{BASE_URL}/en/about.html",
                       "sameAs": [IG]},
            "publisher": {"@type": "Organization", "name": SITE_NAME},
            "mainEntityOfPage": f"{BASE_URL}/en/posts/{post['slug']}.html",
        }, ensure_ascii=False)
        extra = (f'<meta property="og:type" content="article">\n'
                 f'<script type="application/ld+json">{ld}</script>')
        (OUT / "en" / "posts" / f"{post['slug']}.html").write_text(
            page(f"{post['title']} | {SITE_NAME}", post["description"], sections,
                 f"en/posts/{post['slug']}.html", extra, lang="en"),
            encoding="utf-8",
        )
    en_guide_items = "\n".join(
        f'<li><a href="posts/{p["slug"]}.html">{html.escape(p["title"])}</a>'
        f'<span>{html.escape(p["description"])}</span></li>' for p in en_posts)
    en_guides_sections = f"""
<section class="wrapper style1 tool-head">
  <div class="inner">
    <p class="crumbs"><a href="index.html">Home</a> / Guides</p>
    <h1>Guides</h1>
    <p class="major">{len(en_posts)} guides in English so far, on ski gear from Amazon: what to buy, what is worth the money, and how to order under the VAT-exemption cap. The remaining guides are in Hebrew for now — <a href="../guides.html">see all guides in Hebrew</a>.</p>
  </div>
</section>
<section class="wrapper style1 tool-wrap">
  <div class="inner">
    <ul class="guides-list">
{en_guide_items}
    </ul>
  </div>
</section>"""
    (OUT / "en" / "guides.html").write_text(
        page(f"Guides | {SITE_NAME}", "Ski gear guides in English: what to buy from Amazon, what to rent, and how to order under the VAT-exemption cap.",
             en_guides_sections, "en/guides.html", lang="en"),
        encoding="utf-8",
    )

    # All products
    (OUT / "products.html").write_text(
        page(f"כל המוצרים: ציוד סקי מאמזון בהזמנה בלי מע\"מ | {SITE_NAME}",
             "מעילי סקי, מכנסי סקי, משקפיים וקסדות מאמזון, בחבילות מוכנות או כל פריט לבד.",
             products_page(), "products.html"),
        encoding="utf-8",
    )

    notfound = f"""
<section class="wrapper style1 align-center">
  <div class="inner">
    <h1>אופס, הדף הזה ירד מהמסלול</h1>
    <p class="major">הקישור שחיפשתם לא קיים או שהדף עבר מקום. הנה הדרך חזרה למדריכים:</p>
    <ul class="actions special">
      <li><a class="button primary" href="guides.html">לכל המדריכים</a></li>
      <li><a class="button" href="posts/amazon-ski-gear-israel-guide.html">המדריך המלא למתחילים</a></li>
    </ul>
  </div>
</section>"""
    (OUT / "404.html").write_text(
        page(f"הדף לא נמצא | {SITE_NAME}", "הדף שחיפשתם לא קיים. חזרו למדריכי ציוד הסקי.", notfound, "404.html"),
        encoding="utf-8",
    )

    urls = [("index.html", "2026-12-22"), ("guides.html", "2026-12-22"), ("about.html", "2026-12-21"), ("disclosure.html", "2026-12-18"), ("privacy.html", "2026-12-18"), ("products.html", "2026-12-22"), ("split-calculator.html", "2026-12-22"),
            ("en/index.html", "2026-12-22"), ("en/products.html", "2026-12-22"), ("en/about.html", "2026-12-22"), ("en/disclosure.html", "2026-12-22"), ("en/split-calculator.html", "2026-12-22"), ("en/privacy.html", "2026-12-22"), ("en/guides.html", "2026-12-23")] + \
           [(f"posts/{p['slug']}.html", iso_date(p)) for p in posts] + \
           [(f"en/posts/{p['slug']}.html", iso_date(p)) for p in en_posts]
    if BASE_URL:
        sm = "\n".join(
            f"  <url><loc>{BASE_URL}/{u}</loc>" + (f"<lastmod>{d}</lastmod>" if d else "") + "</url>"
            for u, d in urls)
        (OUT / "sitemap.xml").write_text(
            f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sm}\n</urlset>\n',
            encoding="utf-8",
        )
        (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n", encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    if CONFIG.get("custom_domain"):
        (OUT / "CNAME").write_text(CONFIG["custom_domain"] + "\n", encoding="utf-8")

    print(f"Built {len(posts)} posts + 4 pages + 7 English pages + {len(en_posts)} English guides into {OUT}")
    if MISSING:
        print("Still using placeholder search links (paste links into products.json):")
        for pid in sorted(MISSING):
            print("  -", pid)


if __name__ == "__main__":
    main()
