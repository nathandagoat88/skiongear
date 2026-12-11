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
            "קסדה": "helmet", "שכבה תרמית": "layers", "אביזרים": "socks"}


def product_card(pid):
    p = PRODUCTS[pid]
    href, real = amazon_href(pid)
    if not real:
        MISSING.add(pid)
    return f"""
<div class="product" id="p-{pid}">
  <div class="product-thumb">{icon(CAT_ICON.get(p['category'], 'snowflake'), 40)}</div>
  <div class="product-main">
  <div class="product-top">
    <span class="product-cat">{html.escape(p['category'])}</span>
    <span class="product-range">טווח מחיר: {html.escape(p['range'])}</span>
  </div>
  <h3 class="product-name">{html.escape(p['name'])}</h3>
  <p class="product-note">{p['note']}</p>
  <a class="btn" href="{html.escape(href)}" target="_blank" rel="sponsored nofollow noopener"
     data-product="{pid}">לצפייה במחיר העדכני באמזון ←</a>
  <p class="product-small">המחיר והזמינות משתנים. בדקו בעמוד המוצר שמופיע "No Import Charges" ושסכום המוצרים בהזמנה נשאר מתחת ל-$75.</p>
  </div>
</div>"""


def render_body(body):
    body = re.sub(r"\[\[product:([a-z0-9-]+)\]\]", lambda m: product_card(m.group(1)), body)
    body = re.sub(r"\{\{ICON:([a-z]+)\}\}", lambda m: icon(m.group(1), 40), body)
    body = re.sub(r"\{\{SCENE:([a-z]+):([a-z0-9]+):(\d+)\}\}",
                  lambda m: scene(m.group(1), int(m.group(3)), uid=m.group(2)), body)
    body = body.replace("{{SNOW}}", SNOW_LAYER)
    body = body.replace("{{IG}}", IG).replace("{{IG_HANDLE}}", IG_HANDLE)
    return body


def page(title, description, main, path, extra_head=""):
    canonical = f"{BASE_URL}/{path}" if BASE_URL else ""
    canon_tag = f'<link rel="canonical" href="{canonical}">' if canonical else ""
    tg_line = (f'<span class="small-link">מעדיפים טלגרם? יש גם <a href="{TG}" target="_blank" rel="noopener">רשימת דילים בטלגרם</a>.</span>' if TG else "")
    return f"""<!doctype html>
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
{canon_tag}
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>❄</text></svg>">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Rubik:wght@400;500;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{'../' if path.startswith('posts/') else ''}assets/style.css">
{extra_head}
</head>
<body>
<header class="site-header">
  <div class="wrap header-row">
    <a class="logo" href="{'../' if path.startswith('posts/') else ''}index.html">{icon('snowflake', 26, 'logo-ico')}<span>{html.escape(SITE_NAME)}</span></a>
    <nav>
      <a href="{'../' if path.startswith('posts/') else ''}index.html#guides">המדריכים</a>
      <a href="{'../' if path.startswith('posts/') else ''}about.html">אודות</a>
      <a class="tg" href="{IG}" target="_blank" rel="noopener">{icon('instagram', 16, 'ig-ico')} באינסטגרם</a>
    </nav>
  </div>
</header>
<div class="disclosure-bar"><div class="wrap">{DISCLOSURE_SHORT} <a href="{'../' if path.startswith('posts/') else ''}disclosure.html">פרטים</a></div></div>
<main class="wrap">
{main}
</main>
<footer class="site-footer">
  <div class="wrap">
    <div class="tg-box">
      <strong>רוצים לראות את הדילים לפני כולם?</strong>
      <span>סרטונים קצרים, השוואות ודילים חדשים 2-3 פעמים בשבוע, בלי שבת.</span>
      <a class="btn btn-light" href="{IG}" target="_blank" rel="noopener">עקבו אחרי {IG_HANDLE} באינסטגרם</a>
      {tg_line}
    </div>
    <p>{DISCLOSURE_SHORT}</p>
    <p dir="ltr" class="ltr">{AMAZON_STATEMENT}</p>
    <p>המחירים, המשלוח ותקרת הפטור ממע"מ משתנים. תמיד בדקו את סל הקניות לפני התשלום. האתר אינו מייעץ ייעוץ מס או מכס.</p>
    <p><a href="{'../' if path.startswith('posts/') else ''}disclosure.html">גילוי נאות</a> · <a href="{'../' if path.startswith('posts/') else ''}privacy.html">פרטיות</a> · <a href="{'../' if path.startswith('posts/') else ''}about.html">אודות</a></p>
    <p class="muted">© {CONFIG['year']} {html.escape(SITE_NAME)}</p>
  </div>
</footer>
</body>
</html>
"""


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "posts").mkdir(parents=True)
    shutil.copytree(ROOT / "assets", OUT / "assets")

    posts = sorted((parse(p) for p in (CONTENT / "posts").glob("*.html")), key=lambda m: m["order"])
    for i, post in enumerate(posts):
        nxt = posts[(i + 1) % len(posts)]
        body = render_body(post["body"])
        main = f"""
<div class="post-banner">{banner_art(post['slug'], '../', 220, 'b')}<span class="badge">{icon(POST_ART[post['slug']][0], 54)}</span></div>
<article class="post">
  <p class="crumbs"><a href="../index.html">ראשי</a> / {html.escape(post['tag'])}</p>
  <h1>{html.escape(post['title'])}</h1>
  <p class="meta">עודכן: {post['updated']} · {html.escape(post['read'])} דקות קריאה</p>
  <p class="lead">{html.escape(post['description'])}</p>
  <div class="post-body">
  {body}
  </div>
  <div class="cta">
    <p><strong>הדילים החמים, ההשוואות והסרטונים עולים קודם לאינסטגרם.</strong> מחפשים משהו ספציפי? שלחו לנו הודעה שם.</p>
    <a class="btn" href="{IG}" target="_blank" rel="noopener">עקבו אחרי {IG_HANDLE} באינסטגרם</a>
  </div>
  <p class="next">המדריך הבא: <a href="{nxt['slug']}.html">{html.escape(nxt['title'])}</a></p>
</article>"""
        (OUT / "posts" / f"{post['slug']}.html").write_text(
            page(f"{post['title']} | {SITE_NAME}", post["description"], main, f"posts/{post['slug']}.html"),
            encoding="utf-8",
        )

    cards = "\n".join(
        f"""<a class="card" href="posts/{p['slug']}.html">
  <div class="card-art">{banner_art(p['slug'], '', 150, p['slug'][:6] + str(i), skier=False)}<span class="badge">{icon(POST_ART[p['slug']][0], 34)}</span></div>
  <div class="card-body">
  <span class="card-tag">{html.escape(p['tag'])}</span>
  <h3>{html.escape(p['title'])}</h3>
  <p>{html.escape(p['description'])}</p>
  </div>
</a>"""
        for i, p in enumerate(posts)
    )
    home = render_body((CONTENT / "home.html").read_text(encoding="utf-8")).replace("{{CARDS}}", cards)
    (OUT / "index.html").write_text(
        page(f"{SITE_NAME} | ציוד סקי מאמזון בלי מכס", CONFIG["description"], home, "index.html"),
        encoding="utf-8",
    )
    for name, title in [("about", "אודות"), ("disclosure", "גילוי נאות"), ("privacy", "מדיניות פרטיות")]:
        body = render_body((CONTENT / f"{name}.html").read_text(encoding="utf-8"))
        (OUT / f"{name}.html").write_text(
            page(f"{title} | {SITE_NAME}", f"{title} - {SITE_NAME}", f'<article class="post">{body}</article>', f"{name}.html"),
            encoding="utf-8",
        )

    urls = ["index.html", "about.html", "disclosure.html", "privacy.html"] + [f"posts/{p['slug']}.html" for p in posts]
    if BASE_URL:
        sm = "\n".join(f"  <url><loc>{BASE_URL}/{u}</loc></url>" for u in urls)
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
