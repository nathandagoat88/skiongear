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


def amazon_href(pid, tag=None):
    p = PRODUCTS[pid]
    tag = (tag or CONFIG.get("associate_tag", "")).strip()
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


def product_card(pid, prefix="../"):
    p = PRODUCTS[pid]
    href, real = amazon_href(pid)
    if not real:
        MISSING.add(pid)
    checked = CONFIG.get("prices_checked", "")
    checked_line = f' <span class="product-checked">(נבדק ב-{html.escape(checked)})</span>' if checked and not p.get("unchecked") else ""
    if p.get("image"):
        thumb = (f'<div class="product-thumb has-img">'
                 f'<img src="{prefix}{html.escape(p["image"])}" alt="{html.escape(p["name"])}" '
                 f'loading="lazy" width="800" height="800"></div>')
    else:
        thumb = f'<div class="product-thumb">{icon(p.get("icon", CAT_ICON.get(p["category"], "snowflake")), 40)}</div>'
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


def header(pre):
    return f"""<header id="topbar">
  <a class="logo" href="{pre}index.html">{icon('snowflake', 24, 'logo-ico')}<span>{html.escape(SITE_NAME)}</span></a>
  <nav>
    <a href="{pre}index.html#guides">המדריכים</a>
    <a href="{pre}products.html">המוצרים</a>
    <a href="{pre}split-calculator.html">מחשבון פיצול</a>
    <a class="ig-pill" href="{IG}" target="_blank" rel="noopener">{icon('instagram', 16, 'ig-ico')}<span>אינסטגרם</span></a>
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


def footer(pre):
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


def page(title, description, sections, path, extra_head="", scripts=()):
    pre = "../" if path.startswith("posts/") else ""
    canonical = f"{BASE_URL}/{path}" if BASE_URL else ""
    canon_tag = f'<link rel="canonical" href="{canonical}">' if canonical else ""
    return f"""<!DOCTYPE HTML>
<!--
	Design based on Story by HTML5 UP
	html5up.net | @ajlkn
	Free for personal and commercial use under the CCA 3.0 license (html5up.net/license)
-->
<html lang="he" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(description)}">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(description)}">
<meta property="og:locale" content="he_IL">
<meta property="og:image" content="{BASE_URL}/assets/img/og.jpg">
<meta name="twitter:card" content="summary_large_image">
{extra_head}
{canon_tag}
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>❄</text></svg>">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Rubik:wght@300;400;500;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{pre}assets/css/main.css">
<link rel="stylesheet" href="{pre}assets/css/site.css">
<noscript><link rel="stylesheet" href="{pre}assets/css/noscript.css"></noscript>
</head>
<body class="is-preload">
<div id="wrapper" class="divided">
{header(pre)}
{sections}
{footer(pre)}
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


def products_page(posts):
    used = {}
    for post in posts:
        for pid in re.findall(r"\[\[product:([a-z0-9-]+)\]\]", post["body"]):
            used.setdefault(pid, [])
            if post["slug"] not in [x[0] for x in used[pid]]:
                used[pid].append((post["slug"], post["tag"], post["title"]))
    cat_order = list(CAT_ICON)
    pids = sorted(PRODUCTS, key=lambda k: (cat_order.index(PRODUCTS[k]["category"]) if PRODUCTS[k]["category"] in cat_order else 99))
    cats = []
    for k in pids:
        if PRODUCTS[k]["category"] not in cats:
            cats.append(PRODUCTS[k]["category"])
    items = []
    for pid in pids:
        p = PRODUCTS[pid]
        guides = used.get(pid, [])
        g_html = ""
        if guides:
            links = " · ".join(f'<a href="posts/{slug}.html">{html.escape(title)}</a>' for slug, _, title in guides[:3])
            g_html = f'<p class="prod-guides">במדריך: {links}</p>'
        card = product_card(pid, "")
        card = card.replace('<p class="product-small">', g_html + '<p class="product-small">', 1) if g_html else card
        items.append(f'<div class="prod-item" data-cat="{html.escape(p["category"])}" data-band="{price_band(p)}">{card}</div>')
    cat_chips = "".join(f'<button type="button" class="chip" data-cat="{html.escape(c)}">{html.escape(c)}</button>' for c in cats)
    band_chips = "".join(f'<button type="button" class="chip" data-band="{b}">{label}</button>' for b, label in PRICE_BANDS)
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


def landing_page():
    """Ad landing page (bundles.html): ready-made $49-$75 bundles for paid social traffic.
    Uses config "ads_tag" (a separate Amazon tracking ID) when set, so ad-driven sales show up
    separately in Amazon Associates reports. noindex + not in the sitemap or menu."""
    data = json.loads((CONTENT / "bundles.json").read_text(encoding="utf-8"))
    ads_tag = CONFIG.get("ads_tag", "").strip() or None
    checked = CONFIG.get("prices_checked", "")
    cards = []
    for n, bnd in enumerate(data["bundles"], 1):
        rows = []
        for pid in bnd["items"]:
            p = PRODUCTS[pid]
            href, real = amazon_href(pid, ads_tag)
            if not real:
                MISSING.add(pid)
            thumb = (f'<img src="{html.escape(p["image"])}" alt="" loading="lazy" width="64" height="64">'
                     if p.get("image") else icon(p.get("icon", CAT_ICON.get(p["category"], "snowflake")), 30))
            rows.append(f"""<li class="lp-item">
        <span class="lp-thumb">{thumb}</span>
        <span class="lp-item-main"><strong>{html.escape(p['name'])}</strong><small>{html.escape(p['range'])}</small></span>
        <a class="lp-buy" href="{html.escape(href)}" target="_blank" rel="sponsored nofollow noopener" data-product="{pid}" data-bundle="{bnd['id']}">לאמזון ←</a>
      </li>""")
        cards.append(f"""<article class="lp-bundle" id="{bnd['id']}">
    <div class="lp-bundle-head"><span class="lp-num">{n}</span><div><h3>{html.escape(bnd['title'])}</h3><p>{html.escape(bnd['for'])}</p></div></div>
    <ul class="lp-items">
      {''.join(rows)}
    </ul>
    <p class="lp-tip">{html.escape(bnd['tip'])}</p>
  </article>""")
    checked_txt = f" (טווחי המחירים נבדקו ב-{html.escape(checked)})" if checked else ""
    return f"""
<section class="lp-hero">
  <div class="inner">
    <span class="eyebrow">עונת 2026/27 · ציוד סקי מאמזון לישראל</span>
    <h1>5 סלי ציוד סקי מוכנים מאמזון</h1>
    <p class="major">כל סל בנוי להישאר עד $75, כדי שלא תשלמו מע״מ, ומעל רף המשלוח החינמי. בוחרים סל, בוחרים מידה באמזון, ומזמינים.</p>
    <ul class="lp-badges">
      <li><strong>עד $75</strong><span>בלי 18% מע״מ</span></li>
      <li><strong>מעל ~$49</strong><span>משלוח חינם*</span></li>
      <li><strong>{len(data['bundles'])} סלים</strong><span>מכף רגל ועד ראש</span></li>
    </ul>
    <a class="button primary lp-cta" href="#bundles">לסלים ↓</a>
  </div>
</section>
<section class="wrapper style1 lp-wrap" id="bundles">
  <div class="inner">
    <h2>בחרו סל</h2>
    <p class="lp-sub">כל סל הוא הזמנה אחת. מתחילים מאפס? סלים 1, 2, 3 ו-4 הם ציוד כמעט מלא, בארבע הזמנות.</p>
    <div class="lp-grid">
  {''.join(cards)}
    </div>
    <p class="lp-small">* משלוח חינם לישראל על מוצרים שאמזון מסמנת ככאלה, כשסכום המוצרים בהזמנה עובר את הרף. המחירים משתנים לפי מידה, צבע ומבצעים{checked_txt}.</p>
  </div>
</section>
<section class="wrapper style1 lp-wrap lp-before">
  <div class="inner">
    <h2>3 דברים לפני שמזמינים</h2>
    <ol class="lp-steps">
      <li><strong>בדקו את הסכום בקופה.</strong> בשורת Items צריך להיות בין $49 ל-$75, ולא אמורה להופיע שורת "Import Fees Deposit". אם היא מופיעה, הסל עבר את התקרה: הסירו פריט.</li>
      <li><strong>3 ימים לפחות בין סל לסל.</strong> כמה חבילות מאותו ספק שנשלחות בהפרש של עד 72 שעות עלולות להיחשב משלוח אחד, ואז משלמים מע״מ על הסכום של כולן. הזמינו את הסל הבא אחרי שהקודם יצא למשלוח.</li>
      <li><strong>בחרו מידה לפי הטבלה באמזון.</strong> המידות אמריקאיות. <a href="posts/sizing-guide.html">המדריך למידות בלי למדוד</a>.</li>
    </ol>
    <p>רוצים להרכיב סל משלכם? <a href="split-calculator.html">מחשבון הפיצול</a> מחלק כל סל להזמנות בין $49 ל-$75.</p>
    {author_box("")}
  </div>
</section>
<section class="wrapper style1 lp-wrap lp-faq">
  <div class="inner">
    <h2>שאלות נפוצות</h2>
    <details><summary>זה חוקי?</summary><p>כן. משלוח ביבוא אישי שערך המוצרים בו עד $75 פטור ממסי יבוא לפי הכללים של רשות המסים (נכון לדצמבר 2026). הסלים פשוט בנויים להישאר מתחת לתקרה הזאת.</p></details>
    <details><summary>למה לא להזמין הכל בהזמנה אחת?</summary><p>מעל $75 משלמים 18% מע״מ על כל ההזמנה, לא רק על מה שמעל התקרה. הזמנה של $150 עולה בערך $27 יותר משתי הזמנות של $75.</p></details>
    <details><summary>כמה זמן לוקח משלוח?</summary><p>בדרך כלל בין שבוע לשלושה שבועות, ובעונת החגים לפעמים יותר. עם 3 ימים בין הזמנה להזמנה, כדאי להתחיל 5-6 שבועות לפני הטיסה.</p></details>
    <details><summary>אתם מרוויחים מזה?</summary><p>כן, הקישורים לאמזון הם קישורי שותפים. אם תקנו דרכם, נקבל עמלה קטנה, בלי שום תוספת למחיר שלכם. <a href="disclosure.html">גילוי נאות</a>.</p></details>
  </div>
</section>
<section class="wrapper style1 align-center color3 invert ig-section">
  <div class="inner">
    <h2>סלים חדשים וקופונים עולים קודם לאינסטגרם</h2>
    <ul class="actions special"><li><a class="button primary" href="{IG}" target="_blank" rel="noopener">עקבו אחרי {IG_HANDLE}</a></li></ul>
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

    # All products
    (OUT / "products.html").write_text(
        page(f"כל המוצרים: ציוד סקי מאמזון בהזמנה בלי מע\"מ | {SITE_NAME}",
             "כל ציוד הסקי שהמלצנו עליו במקום אחד: מעילים, מכנסיים, כפפות, משקפיים, קסדות ושכבות, עם סינון לפי קטגוריה ולפי גודל הפריט בהזמנה.",
             products_page(posts), "products.html", scripts=("products.js",)),
        encoding="utf-8",
    )

    # Ad landing page (not in menu or sitemap; noindex so it doesn't compete with the guides)
    (OUT / "bundles.html").write_text(
        page(f"5 סלי ציוד סקי מוכנים מאמזון, בלי מע\"מ | {SITE_NAME}",
             "סלי ציוד סקי מוכנים מאמזון: כל סל בנוי להישאר עד $75 בלי מע\"מ ומעל רף המשלוח החינמי.",
             landing_page(), "bundles.html", extra_head='<meta name="robots" content="noindex">'),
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

    urls = [("index.html", "2026-12-21"), ("about.html", "2026-12-21"), ("disclosure.html", "2026-12-18"), ("privacy.html", "2026-12-18"), ("products.html", "2026-12-21"), ("split-calculator.html", "2026-12-21")] + \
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

    print(f"Built {len(posts)} posts + 4 pages into {OUT}")
    if MISSING:
        print("Still using placeholder search links (paste links into products.json):")
        for pid in sorted(MISSING):
            print("  -", pid)


if __name__ == "__main__":
    main()
