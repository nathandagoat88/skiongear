# skiongear: ski gear guide site

Static Hebrew (RTL) site: 14 gear guides + home, about, disclosure, privacy.
The ready-to-upload site is in `docs/` (GitHub Pages serves this folder). Everything else is the source.

## Before applying to Amazon Associates
1. `config.json`: set `instagram_handle` / `instagram_url` (currently `INSTAGRAM_HANDLE` placeholders).
   Optional: `telegram_url` adds a small secondary Telegram link in the footer (empty = hidden).
2. `config.json` → `associate_tag`: paste your Associates tracking ID (e.g. `skiongear-20`) once; it gets added to every Amazon link on rebuild.
   `products.json`: paste each plain Amazon link into `"link"`. Until then, buttons go to a plain
   Amazon search for the product (untagged unless `associate_tag` is set in config.json).
3. After hosting, set `base_url` (e.g. `https://USERNAME.github.io/shelegbezol`) to get sitemap.xml + robots.txt.
4. Run `python3 build.py`, then upload the `docs/` (GitHub Pages serves this folder) folder.

## Content rules baked in
- Price ranges only, no exact prices or star counts (Amazon only allows live API prices/ratings).
- Disclosure bar on every page + "As an Amazon Associate I earn from qualifying purchases." in the footer.
- Every recommended order: goods under $75 (VAT exemption, as of Dec 2026), aiming for the ~$49 free-shipping line.
- No Amazon product images (not allowed without the API). Add your own photos if you want images.

## Editing
Posts are in `content/posts/*.html` (metadata at the top). `[[product:id]]` inserts a product card from products.json.
