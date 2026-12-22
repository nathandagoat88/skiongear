#!/usr/bin/env python3
"""Builds the static site into ./site from ./content and ./products.json.

Usage:  python3 build.py
Paste each tagged Amazon link into products.json ("link"), set the store tag
and site URL in config.json, run this again, and upload the ./site folder.
No dependencies beyond Python 3.
"""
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


MISSING = set()

POST_ART = {
    "amazon-ski-gear-israel-guide": ("box", "day"),
    "split-orders-under-75": ("coins", "gold"),
    "camel-crown-ski-jacket": ("jacket", "dawn"),
    "ski-pants-outdoor-ventures-vs-arctix": ("pants", "mint"),
    "ski-gloves-trendoux-vs-mcti": ("glove", "dusk"),
    "ski-goggles-guide": ("goggles", "day"),
    "ski-helmet-guide": ("helmet", "night"),
    "base-layers-guide": ("layers", "dawn"),
    "sizing-guide": ("ruler", "mint"),
    "first-ski-trip-checklist": ("checklist", "gold"),
    "rent-or-buy": ("skis", "dusk"),
    "ski-gear-under-75": ("coins", "day"),
    "ski-boots-guide": ("skis", "mint"),
    "small-add-ons-free-shipping": ("socks", "gold"),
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
        checked = CONFIG.get("prices_checked_en", "")
        checked_line = f' <span class="product-checked">(checked {html.escape(checked)})</span>' if checked and not p.get("unchecked") else ""
    else:
        checked = CONFIG.get("prices_checked", "")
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
  <a class="btn" href="{html.escape(href)}" target="_blank" rel="sponsored nofollow noopener"
     data-product="{pid}">See the current price on Amazon \u2192</a>
  <p class="product-small">Prices and availability change. On the product page, check that it says "No Import Charges" and that the order total stays under $75.</p>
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
  <a class="btn" href="{html.escape(href)}" target="_blank" rel="sponsored nofollow noopener"
     data-product="{pid}">לצפייה במחיר העדכני באמזון ←</a>
  <p class="product-small">המחיר והזמינות משתנים. בדקו בעמוד המוצר שמופיע "No Import Charges" ושסכום המוצרים בהזמנה נשאר מתחת ל-$75.</p>
  </div>
</div>"""


def render_body(body, prefix=""):
    body = re.sub(r"\[\[product:([a-z0-9-]+)\]\]", lambda m: product_card(m.group(1), prefix), body)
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
    <a href="{pre}index.html#guides">Guides</a>
    <a href="{pre}en/products.html">Products</a>
    <a href="{pre}split-calculator.html">Order splitter</a>
    <a class="ig-pill" href="{IG}" target="_blank" rel="noopener">{icon('instagram', 16, 'ig-ico')}<span>Instagram</span></a>
    {lang_switch(pre, lang, alt_path)}
  </nav>
</header>
<div class="disclosure-bar">{DISCLOSURE_SHORT_EN} <a href="{pre}en/disclosure.html">Details</a></div>"""
    return f"""<header id="topbar">
  <a class="logo" href="{pre}index.html">{icon('snowflake', 24, 'logo-ico')}<span>{html.escape(SITE_NAME)}</span></a>
  <nav>
    <a href="{pre}index.html#guides">המדריכים</a>
    <a href="{pre}products.html">המוצרים</a>
    <a href="{pre}split-calculator.html">מחשבון פיצול</a>
    <a class="ig-pill" href="{IG}" target="_blank" rel="noopener">{icon('instagram', 16, 'ig-ico')}<span>אינסטגרם</span></a>
    {lang_switch(pre, lang, alt_path)}
  </nav>
</header>
<div class="disclosure-bar">{DISCLOSURE_SHORT} <a href="{pre}disclosure.html">פרטים</a></div>"""


def author_box(pre):
    mail = (f' · <a href="mailto:{html.escape(AUTHOR_EMAIL)}" dir="ltr">{html.escape(AUTHOR_EMAIL)}</a>'
            if AUTHOR_EMAIL else "")
    return f"""<aside class="author-box">
  <p class="author-name">נכתב על ידי {html.escape(AUTHOR_NAME)}</p>
  <p>גולש סקי עם כמה עונות ניסיון בניו המפשייר (ארה״ב), גודאורי (גאורגיה) ובורובץ (בולגריה). כותב את מדריכי skiongear בעברית כדי שישראלים יוכלו להצטייד לסקי מאמזון בלי לשלם מע״מ מיותר. <a href="{pre}about.html">עוד עליי ועל האתר</a>{mail}</p>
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
    <p><a href="{pre}en/disclosure.html">Disclosure</a> · <a href="{pre}privacy.html">Privacy (Hebrew)</a> · <a href="{pre}en/about.html">About</a>{f' · <a href="mailto:{html.escape(AUTHOR_EMAIL)}">{html.escape(AUTHOR_EMAIL)}</a>' if AUTHOR_EMAIL else ""}</p>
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
    <p><a href="{pre}disclosure.html">גילוי נאות</a> · <a href="{pre}privacy.html">פרטיות</a> · <a href="{pre}about.html">אודות</a>{f' · <a href="mailto:{html.escape(AUTHOR_EMAIL)}" dir="ltr">{html.escape(AUTHOR_EMAIL)}</a>' if AUTHOR_EMAIL else ""}</p>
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
<link rel="stylesheet" href="{pre}assets/css/site.css">
<noscript><link rel="stylesheet" href="{pre}assets/css/noscript.css"></noscript>
</head>
<body class="is-preload">
<div id="wrapper" class="divided">
{header(pre, lang, alt_path)}
{sections}
{footer(pre, lang)}
</div>
<script src="{pre}assets/js/jquery.min.js"></script>
<script src="{pre}assets/js/jquery.scrollex.min.js"></script>
<script src="{pre}assets/js/jquery.scrolly.min.js"></script>
<script src="{pre}assets/js/browser.min.js"></script>
<script src="{pre}assets/js/breakpoints.min.js"></script>
<script src="{pre}assets/js/util.js"></script>
<script src="{pre}assets/js/main.js"></script>
{"".join(f'<script src="{pre}assets/js/{js}"></script>' for js in scripts)}
</body>
</html>
"""


PRICE_BANDS = [("small", "פריטים קטנים להשלמה"), ("medium", "פריטים בינוניים"), ("large", "פריטים גדולים"), ("vat", "מעל התקרה (עם מע\"מ)")]
PRICE_BANDS_EN = [("small", "Small top-up items"), ("medium", "Medium items"), ("large", "Large items"), ("vat", "Over the cap (VAT applies)")]


def price_band(p):
    if p.get("band"):
        return p["band"]
    rng = p["range"]
    nums = [int(n) for n in re.findall(r"\d+", rng.replace(",", ""))]
    top = max(nums) if nums else 0
    if "מע" in rng or top > 400:
        return "vat"
    if top <= 120:
        return "small"
    if top <= 200:
        return "medium"
    return "large"


def products_page(posts, lang="he"):
    used = {}
    for post in posts:
        for pid in re.findall(r"\[\[product:([a-z0-9-]+)\]\]", post["body"]):
            used.setdefault(pid, [])
            if post["slug"] not in [x[0] for x in used[pid]]:
                used[pid].append((post["slug"], post["tag"], post["title"]))
    cat_order = list(CAT_ICON)
    pids = sorted(PRODUCTS, key=lambda k: (cat_order.index(PRODUCTS[k]["category"]) if PRODUCTS[k]["category"] in cat_order else 99))
    def cat_label(c):
        return CAT_EN.get(c, c) if lang == "en" else c
    cats = []
    for k in pids:
        if PRODUCTS[k]["category"] not in cats:
            cats.append(PRODUCTS[k]["category"])
    items = []
    for pid in pids:
        p = PRODUCTS[pid]
        guides = used.get(pid, []) if lang == "he" else []
        g_html = ""
        if guides:
            links = " · ".join(f'<a href="posts/{slug}.html">{html.escape(title)}</a>' for slug, _, title in guides[:3])
            g_html = f'<p class="prod-guides">במדריך: {links}</p>'
        card = product_card(pid, "../" if lang == "en" else "", lang)
        card = card.replace('<p class="product-small">', g_html + '<p class="product-small">', 1) if g_html else card
        items.append(f'<div class="prod-item" data-cat="{html.escape(cat_label(p["category"]))}" data-band="{price_band(p)}">{card}</div>')
    cat_chips = "".join(f'<button type="button" class="chip" data-cat="{html.escape(cat_label(c))}">{html.escape(cat_label(c))}</button>' for c in cats)
    bands = PRICE_BANDS_EN if lang == "en" else PRICE_BANDS
    band_chips = "".join(f'<button type="button" class="chip" data-band="{b}">{label}</button>' for b, label in bands)
    if lang == "en":
        return f"""
<section class="wrapper style1 tool-head">
  <div class="inner">
    <p class="crumbs"><a href="index.html">Home</a> / Products</p>
    <h1>All products</h1>
    <p class="major">All the gear we recommend in the guides, in one place. Filter by item type, or by how much room it takes in an order between $49 and $75. Small items are perfect top-ups when you are a few dollars short of free shipping.</p>
    <p class="prod-count">{len(pids)} products · price ranges in shekels, before shipping. <a href="../split-calculator.html">Got a cart ready? Split it into orders with the calculator (in Hebrew for now) \u2192</a></p>
  </div>
</section>
<section class="wrapper style1 tool-wrap">
  <div class="inner">
    <div class="prod-filters" id="small">
      <div class="filter-chips" role="group" aria-label="Filter by type"><span class="fl">Type:</span><button type="button" class="chip is-active" data-cat="all">All</button>{cat_chips}</div>
      <div class="filter-chips" role="group" aria-label="Filter by order size"><span class="fl">In the order:</span><button type="button" class="chip is-active" data-band="all">All</button>{band_chips}</div>
    </div>
    <p class="prod-empty" hidden>No products match both filters. Try choosing "All" in one of them.</p>
    <div class="prod-grid">
{chr(10).join(items)}
    </div>
  </div>
</section>"""
    return f"""
<section class="wrapper style1 tool-head">
  <div class="inner">
    <p class="crumbs"><a href="index.html">ראשי</a> / המוצרים</p>
    <h1>כל המוצרים</h1>
    <p class="major">כל הציוד שהמלצנו עליו במדריכים, במקום אחד. סננו לפי סוג הפריט, או לפי כמה מקום הוא תופס בהזמנה של בין $49 ל-$75. פריטים קטנים טובים להשלמה כשחסרים כמה דולרים למשלוח חינם.</p>
    <p class="prod-count">{len(pids)} מוצרים · טווחי המחירים בשקלים, לפני משלוח. <a href="split-calculator.html">יש לכם סל מוכן? חלקו אותו להזמנות במחשבון ←</a></p>
  </div>
</section>
<section class="wrapper style1 tool-wrap">
  <div class="inner">
    <div class="prod-filters" id="small">
      <div class="filter-chips" role="group" aria-label="סינון לפי סוג"><span class="fl">סוג:</span><button type="button" class="chip is-active" data-cat="all">הכל</button>{cat_chips}</div>
      <div class="filter-chips" role="group" aria-label="סינון לפי גודל בהזמנה"><span class="fl">בהזמנה:</span><button type="button" class="chip is-active" data-band="all">הכל</button>{band_chips}</div>
    </div>
    <p class="prod-empty" hidden>אין מוצרים שמתאימים לשני הסינונים. נסו לבחור "הכל" באחד מהם.</p>
    <div class="prod-grid">
{chr(10).join(items)}
    </div>
  </div>
</section>"""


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
    REMOVED_SLUGS = {"bansko-gear-guide", "gudauri-gear-guide", "alps-gear-guide"}
    posts = sorted(
        (m for m in (parse(p) for p in (CONTENT / "posts").glob("*.html")) if m["slug"] not in REMOVED_SLUGS),
        key=lambda m: m["order"],
    )
    for slug in REMOVED_SLUGS:
        (OUT / "posts" / f"{slug}.html").write_text(
            '<!DOCTYPE html><html lang="he" dir="rtl"><head><meta charset="utf-8">'
            '<meta http-equiv="refresh" content="0; url=../index.html">'
            '<title>הדף הועבר | skiongear</title></head><body>'
            '<p>הדף הזה הוסר. <a href="../index.html">חזרה למדריכי הציוד</a></p></body></html>\n',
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

    gallery = "\n".join(
        f"""<section class="guide" data-tag="{html.escape(p['tag'])}">
  <a href="posts/{p['slug']}.html" class="guide-img"><img src="{art_src(p['slug'])[0]}" alt="{html.escape(art_src(p['slug'])[1])}" loading="lazy"><span class="badge">{icon(POST_ART[p['slug']][0], 30)}</span></a>
  <span class="tag">{html.escape(p['tag'])}</span>
  <h3><a href="posts/{p['slug']}.html">{html.escape(p['title'])}</a></h3>
  <p>{html.escape(p['description'])}</p>
  <a href="posts/{p['slug']}.html" class="button small">לקריאה</a>
</section>"""
        for p in posts
    )
    home = render_body((CONTENT / "home.html").read_text(encoding="utf-8")).replace("{{GALLERY}}", gallery)
    (OUT / "index.html").write_text(
        page(f"{SITE_NAME} | ציוד סקי מאמזון בלי מכס", CONFIG["description"], home, "index.html"),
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

    # English version (slice 1: home, products, about, disclosure).
    # Audience: English-speaking Israelis, so the under-$75 VAT hook stays.
    (OUT / "en").mkdir(parents=True, exist_ok=True)
    en_home = render_body((CONTENT / "en" / "home.html").read_text(encoding="utf-8"))
    (OUT / "en" / "index.html").write_text(
        page(f"{SITE_NAME} | Ski gear from Amazon to Israel, under $75 an order",
             "Ski gear guides for Israelis ordering from Amazon: jackets, pants, gloves, goggles and helmets at sane prices, in orders that stay under the $75 VAT-exemption cap.",
             en_home, "en/index.html", lang="en"),
        encoding="utf-8",
    )
    for name, title in [("about", "About"), ("disclosure", "Disclosure")]:
        body = render_body((CONTENT / "en" / f"{name}.html").read_text(encoding="utf-8"))
        sections = f'<section class="wrapper style1 post-wrap simple-page"><div class="inner post-body">{body}</div></section>'
        (OUT / "en" / f"{name}.html").write_text(
            page(f"{title} | {SITE_NAME}", f"{title} - {SITE_NAME}", sections, f"en/{name}.html", lang="en"),
            encoding="utf-8",
        )
    (OUT / "en" / "products.html").write_text(
        page(f"All products: ski gear from Amazon in VAT-free orders | {SITE_NAME}",
             "All the ski gear we recommend in one place: jackets, pants, gloves, goggles, helmets and base layers, filterable by category and by item size in the order.",
             products_page(posts, lang="en"), "en/products.html", scripts=("products.js",), lang="en"),
        encoding="utf-8",
    )

    # All products
    (OUT / "products.html").write_text(
        page(f"כל המוצרים: ציוד סקי מאמזון בהזמנה בלי מע\"מ | {SITE_NAME}",
             "כל ציוד הסקי שהמלצנו עליו במקום אחד: מעילים, מכנסיים, כפפות, משקפיים, קסדות ושכבות, עם סינון לפי קטגוריה ולפי גודל הפריט בהזמנה.",
             products_page(posts), "products.html", scripts=("products.js",)),
        encoding="utf-8",
    )

    notfound = f"""
<section class="wrapper style1 align-center">
  <div class="inner">
    <h1>אופס, הדף הזה ירד מהמסלול</h1>
    <p class="major">הקישור שחיפשתם לא קיים או שהדף עבר מקום. הנה הדרך חזרה למדריכים:</p>
    <ul class="actions special">
      <li><a class="button primary" href="index.html#guides">לכל המדריכים</a></li>
      <li><a class="button" href="posts/amazon-ski-gear-israel-guide.html">המדריך המלא למתחילים</a></li>
    </ul>
  </div>
</section>"""
    (OUT / "404.html").write_text(
        page(f"הדף לא נמצא | {SITE_NAME}", "הדף שחיפשתם לא קיים. חזרו למדריכי ציוד הסקי.", notfound, "404.html"),
        encoding="utf-8",
    )

    urls = [("index.html", "2026-12-21"), ("about.html", "2026-12-21"), ("disclosure.html", "2026-12-18"), ("privacy.html", "2026-12-18"), ("products.html", "2026-12-21"), ("split-calculator.html", "2026-12-21"),
            ("en/index.html", "2026-12-22"), ("en/products.html", "2026-12-22"), ("en/about.html", "2026-12-22"), ("en/disclosure.html", "2026-12-22")] + \
           [(f"posts/{p['slug']}.html", iso_date(p)) for p in posts]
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

    print(f"Built {len(posts)} posts + 4 pages + 4 English pages into {OUT}")
    if MISSING:
        print("Still using placeholder search links (paste links into products.json):")
        for pid in sorted(MISSING):
            print("  -", pid)


if __name__ == "__main__":
    main()
