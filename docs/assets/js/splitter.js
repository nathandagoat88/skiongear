/* skiongear order splitter
   Visitors type the prices from their Amazon cart, or paste the cart page text and the prices are parsed locally. The tool groups the items into orders that each stay
   at or under the VAT-exemption cap ($75) and, where possible, reach the free-shipping minimum (~$49).
   Exact search for up to 15 items (subset DP), best-fit heuristic above that. No data leaves the browser. */
(function () {
  'use strict';

  var root = document.getElementById('splitter');
  if (!root) return;

  var EXACT_LIMIT = 15;
  var STORE_KEY = 'skiongear-splitter-v1';
  var EN = document.documentElement.lang === 'en';
  var T = EN ? {
    example: ['Ski jacket', 'Ski pants', 'Gloves', 'Ski goggles', 'Balaclava', 'Merino socks (pair)'],
    item: 'Item', itemPh: 'e.g. gloves', price: 'Price ($)', qty: 'Qty', del: 'Delete item',
    itemN: function (n) { return 'Item ' + n; },
    empty: 'Add the prices from your Amazon cart (in dollars) and we will split them into orders.',
    bad: function (n) { return '⚠️ ' + n + ' price(s) could not be read (marked in red). Type just a number, e.g. 24.99.'; },
    summary: function (n, total, orders) { return n + ' items, ' + total + ' in total → ' + orders + (orders === 1 ? ' order' : ' orders'); },
    okWin: function (n, min, cap) { return '✅ ' + n + ' in the ' + min + '–' + cap + ' window'; },
    lowWin: function (n) { return '🟡 ' + n + ' under the free-shipping line'; },
    overWin: function (n, cap) { return '🔴 ' + n + ' item(s) over ' + cap + ' on their own'; },
    share: 'Copy a link to this split',
    order: function (n) { return 'Order ' + n; },
    day: function (d) { return '· day ' + d; },
    overStatus: function (cap, vat) { return 'This item alone is over ' + cap + '. You will pay 18% VAT on the whole amount (about ' + vat + '). Amazon shows it as an "Import Fees Deposit" at checkout.'; },
    lowStatus: function (need, lo, hi, cap) { return 'You are ' + need + ' short of free shipping. Add a small item costing ' + lo + '–' + hi + ' (<a href="products.html#small">small top-up items</a>), or pay for shipping. If you pay for shipping, keep products plus shipping together at or under ' + cap + '.'; },
    okStatus: function (room) { return 'In the window: free shipping (on items marked for it) and no VAT. Room left: ' + room + '.'; },
    cartBtn: 'Add this order to my Amazon cart',
    cartNote: 'The button adds the items in the default size and color — check them in your Amazon cart before paying.',
    cartMissing: function (n) { return ' ' + n + ' item(s) in this order have no direct link — add them manually.'; },
    gapTip: function (gap) { return '📅 <strong>Leave ' + gap + ' days between orders.</strong> Several packages from the same seller to the same person, shipped within 72 hours, can be treated as one shipment, and then VAT is charged on the combined total. Place each order after the previous one has shipped, and at least ' + gap + ' days after it.'; },
    heuristic: function (n) { return 'With more than ' + n + ' items the split is calculated with a fast method instead of checking every option. It is good, but not always the best.'; },
    barTitle: 'Free-shipping line',
    pasteErr: 'We could not find prices in that text. Try copying the whole Amazon cart page (Ctrl+A, then Ctrl+C) and pasting again, or fill the items in manually.',
    pasteOk: function (n) { return 'Found ' + n + ' items in your cart. Check the prices and quantities — every row can be edited.'; },
    pasteLinks: function (n) { return 'Added ' + n + ' items from the links. Fill in the prices from your Amazon cart.'; },
    amazonProduct: function (n) { return 'Amazon product ' + n; },
    copied: 'Link copied ✓', copyPrompt: 'Copy this link:',
    fromCart: '🛒 These prices came from your site cart and are estimates (mid-range prices) — the final price is on Amazon. If Amazon shows a different price, update the row before ordering. Keep each order under $75 and leave 3 days between orders.'
  } : {
    example: ['מעיל סקי', 'מכנסי סקי', 'כפפות', 'משקפי סקי', 'בלקלבה', 'גרבי מרינו (זוג)'],
    item: 'פריט', itemPh: 'למשל: כפפות', price: 'מחיר ($)', qty: 'כמות', del: 'מחיקת הפריט',
    itemN: function (n) { return 'פריט ' + n; },
    empty: 'הוסיפו את המחירים מסל הקניות באמזון (בדולרים), ונחלק אותם להזמנות.',
    bad: function (n) { return '⚠️ יש ' + n + ' מחירים שלא הצלחנו לקרוא (סומנו באדום). כתבו מספר בלבד, למשל 24.99.'; },
    summary: function (n, total, orders) { return n + ' פריטים, ' + total + ' בסך הכל → ' + orders + (orders === 1 ? ' הזמנה' : ' הזמנות'); },
    okWin: function (n, min, cap) { return '✅ ' + n + ' בחלון ' + min + '–' + cap; },
    lowWin: function (n) { return '🟡 ' + n + ' מתחת לרף המשלוח החינמי'; },
    overWin: function (n, cap) { return '🔴 ' + n + ' פריטים מעל ' + cap + ' לבד'; },
    share: 'העתיקו קישור לחלוקה',
    order: function (n) { return 'הזמנה ' + n; },
    day: function (d) { return '· יום ' + d; },
    overStatus: function (cap, vat) { return 'הפריט לבד עובר את ' + cap + '. ישולם 18% מע"מ על כל הסכום (בערך ' + vat + '). אמזון תציג את זה כ-"Import Fees Deposit" בקופה.'; },
    lowStatus: function (need, lo, hi, cap) { return 'חסרים ' + need + ' למשלוח חינם. אפשר להוסיף פריט קטן שעולה ' + lo + '–' + hi + ' (<a href="products.html#small">פריטים קטנים להשלמה</a>), או לשלם משלוח. אם משלמים משלוח, כדאי שגם המוצרים יחד עם דמי המשלוח לא יעברו ' + cap + '.'; },
    okStatus: function (room) { return 'בתוך החלון: משלוח חינם (על מוצרים שמסומנים לכך) ובלי מע"מ. נשאר מקום ל-' + room + '.'; },
    cartBtn: 'הוסיפו את ההזמנה לסל באמזון',
    cartNote: 'הכפתור מוסיף את הפריטים במידה ובצבע ברירת המחדל — בדקו בסל באמזון לפני התשלום.',
    cartMissing: function (n) { return ' ' + n + ' פריטים בהזמנה בלי קישור ישיר — הוסיפו אותם ידנית.'; },
    gapTip: function (gap) { return '📅 <strong>מרווח של ' + gap + ' ימים בין הזמנות.</strong> כמה חבילות מאותו ספק לאותו אדם שנשלחות בהפרש של עד 72 שעות עלולות להיחשב כמשלוח אחד, ואז המע"מ מחושב על הסכום של כולן יחד. בצעו כל הזמנה אחרי שהקודמת כבר יצאה למשלוח, ולפחות ' + gap + ' ימים אחריה.'; },
    heuristic: function (n) { return 'עם יותר מ-' + n + ' פריטים החלוקה מחושבת בשיטה מהירה ולא בבדיקה של כל האפשרויות. היא טובה, אבל לא תמיד הכי טובה.'; },
    barTitle: 'רף משלוח חינם',
    pasteErr: 'לא הצלחנו לזהות מחירים מהטקסט. נסו להעתיק את כל עמוד הסל באמזון (Ctrl+A ואז Ctrl+C) ולהדביק שוב, או מלאו ידנית.',
    pasteOk: function (n) { return 'זיהינו ' + n + ' פריטים מהסל. בדקו שהמחירים והכמויות נכונים — אפשר לתקן כל שורה.'; },
    pasteLinks: function (n) { return 'הוספנו ' + n + ' פריטים מהקישורים. השלימו את המחירים מהסל באמזון.'; },
    amazonProduct: function (n) { return 'מוצר מאמזון ' + n; },
    copied: 'הקישור הועתק ✓', copyPrompt: 'העתיקו את הקישור:',
    fromCart: '🛒 המחירים הגיעו מהסל באתר והם הערכות (אמצע טווח המחירים) — המחיר הסופי באמזון. אם המחיר באמזון שונה, עדכנו את השורה לפני ההזמנה. שמרו כל הזמנה מתחת ל-$75 והשאירו 3 ימים בין הזמנות.'
  };
  var EXAMPLE = [
    { name: T.example[0], price: '44.99', qty: 1 },
    { name: T.example[1], price: '39.99', qty: 1 },
    { name: T.example[2], price: '19.99', qty: 1 },
    { name: T.example[3], price: '27.99', qty: 1 },
    { name: T.example[4], price: '9.99', qty: 1 },
    { name: T.example[5], price: '14.99', qty: 2 }
  ];

  var rowsEl = root.querySelector('[data-rows]');
  var resultEl = root.querySelector('[data-result]');
  var capEl = root.querySelector('[name="cap"]');
  var minEl = root.querySelector('[name="min"]');
  var gapEl = root.querySelector('[name="gap"]');

  function $(tag, attrs, html) {
    var el = document.createElement(tag);
    if (attrs) for (var k in attrs) el.setAttribute(k, attrs[k]);
    if (html != null) el.innerHTML = html;
    return el;
  }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function money(n) { return '$' + n.toFixed(2); }
  function parsePrice(s) {
    s = String(s || '').replace(/[^\d.,]/g, '');
    if (s.indexOf('.') === -1) s = s.replace(',', '.'); else s = s.replace(/,/g, '');
    var n = parseFloat(s);
    return isFinite(n) && n > 0 ? Math.round(n * 100) / 100 : null;
  }
  function num(el, dflt) { var n = parseFloat(el.value); return isFinite(n) && n > 0 ? n : dflt; }

  /* ---------- rows ---------- */
  function addRow(item) {
    item = item || { name: '', price: '', qty: 1 };
    var i = rowsEl.children.length + 1;
    var row = $('div', { 'class': 'sp-row' });
    row.innerHTML =
      '<label class="sp-name"><span class="sp-lbl">' + T.item + '</span>' +
      '<input type="text" name="name" placeholder="' + T.itemPh + '" value="' + esc(item.name) + '" aria-label="' + T.item + ' ' + i + '"></label>' +
      '<label class="sp-price"><span class="sp-lbl">' + T.price + '</span>' +
      '<input type="text" name="price" inputmode="decimal" dir="ltr" placeholder="0.00" value="' + esc(item.price) + '" aria-label="' + T.price + ' ' + i + '"></label>' +
      '<label class="sp-qty"><span class="sp-lbl">' + T.qty + '</span>' +
      '<input type="number" name="qty" min="1" max="20" step="1" dir="ltr" value="' + (item.qty || 1) + '" aria-label="' + T.qty + ' ' + i + '"></label>' +
      '<button type="button" class="sp-del" aria-label="' + T.del + '">✕</button>';
    row.dataset.asin = item.asin || '';
    rowsEl.appendChild(row);
    return row;
  }
  function readItems() {
    var out = [], bad = 0;
    Array.prototype.forEach.call(rowsEl.children, function (row, idx) {
      var name = row.querySelector('[name="name"]').value.trim();
      var rawPrice = row.querySelector('[name="price"]').value.trim();
      var price = parsePrice(rawPrice);
      var qty = Math.max(1, Math.min(20, parseInt(row.querySelector('[name="qty"]').value, 10) || 1));
      row.classList.toggle('is-bad', !!rawPrice && price === null);
      if (!rawPrice && !name) return;
      if (price === null) { bad++; return; }
      for (var q = 0; q < qty; q++) {
        out.push({ name: name || T.itemN(idx + 1), price: price, unit: qty > 1 ? (q + 1) + '/' + qty : '', asin: row.dataset.asin || matchAsin(name) });
      }
    });
    return { items: out, bad: bad };
  }
  function save() {
    try {
      var rows = Array.prototype.map.call(rowsEl.children, function (row) {
        return { name: row.querySelector('[name="name"]').value, price: row.querySelector('[name="price"]').value,
                 qty: row.querySelector('[name="qty"]').value, asin: row.dataset.asin || '' };
      });
      localStorage.setItem(STORE_KEY, JSON.stringify({ rows: rows, cap: capEl.value, min: minEl.value, gap: gapEl.value }));
    } catch (e) { /* storage unavailable: fine */ }
  }
  function load() {
    try {
      var s = JSON.parse(localStorage.getItem(STORE_KEY) || 'null');
      if (s && s.rows && s.rows.length) {
        s.rows.forEach(addRow);
        if (s.cap) capEl.value = s.cap;
        if (s.min) minEl.value = s.min;
        if (s.gap) gapEl.value = s.gap;
        return true;
      }
    } catch (e) { /* ignore */ }
    return false;
  }


  /* ---------- shareable split link ---------- */
  function currentRows() {
    return Array.prototype.map.call(rowsEl.children, function (row) {
      return { name: row.querySelector('[name="name"]').value, price: row.querySelector('[name="price"]').value,
               qty: row.querySelector('[name="qty"]').value, asin: row.dataset.asin || '' };
    }).filter(function (r) { return r.name || r.price; });
  }
  function encodeState() {
    try { return btoa(unescape(encodeURIComponent(JSON.stringify(currentRows())))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, ''); }
    catch (e) { return ''; }
  }
  function decodeState(s) {
    try {
      s = s.replace(/-/g, '+').replace(/_/g, '/');
      while (s.length % 4) s += '=';
      var rows = JSON.parse(decodeURIComponent(escape(atob(s))));
      return Array.isArray(rows) ? rows : null;
    } catch (e) { return null; }
  }
  function syncHash() {
    try {
      var code = encodeState();
      history.replaceState(null, '', code ? '#c=' + code : location.pathname + location.search);
    } catch (e) { /* fine */ }
  }

  /* ---------- packing ---------- */
  // Cost of one order, compared lexicographically when summed:
  // [orders below the free-shipping minimum, number of orders, total dollars missing to reach the minimum]
  function exactSplit(prices, cap, min) {
    var n = prices.length, N = 1 << n;
    var sum = new Float64Array(N);
    for (var m = 1; m < N; m++) {
      var low = m & -m, bit = 31 - Math.clz32(low);
      sum[m] = sum[m ^ low] + prices[bit];
    }
    var bu = new Int32Array(N), bo = new Int32Array(N), bs = new Float64Array(N), pick = new Int32Array(N);
    for (m = 1; m < N; m++) {
      var lowBit = m & -m, rest = m ^ lowBit;
      var bestU = 1e9, bestO = 1e9, bestS = 1e18, bestPick = 0;
      var sub = rest;
      while (true) {
        var S = sub | lowBit, s = sum[S];
        if (s <= cap + 1e-9) {
          var R = m ^ S;
          var u = bu[R] + (s < min - 1e-9 ? 1 : 0);
          var o = bo[R] + 1;
          var sh = bs[R] + (s < min ? min - s : 0);
          if (u < bestU || (u === bestU && (o < bestO || (o === bestO && sh < bestS - 1e-9)))) {
            bestU = u; bestO = o; bestS = sh; bestPick = S;
          }
        }
        if (sub === 0) break;
        sub = (sub - 1) & rest;
      }
      bu[m] = bestU; bo[m] = bestO; bs[m] = bestS; pick[m] = bestPick;
    }
    var groups = [], cur = N - 1;
    while (cur) {
      var g = [], P = pick[cur];
      for (var b = 0; b < n; b++) if (P & (1 << b)) g.push(b);
      groups.push(g);
      cur ^= P;
    }
    return groups;
  }
  function heuristicSplit(prices, cap, min) {
    var idx = prices.map(function (p, i) { return i; }).sort(function (a, b) { return prices[b] - prices[a]; });
    var bins = [];
    idx.forEach(function (i) {
      var best = -1, bestLeft = 1e9;
      bins.forEach(function (bin, k) {
        var left = cap - bin.sum - prices[i];
        if (left >= -1e-9 && left < bestLeft) { best = k; bestLeft = left; }
      });
      if (best === -1) bins.push({ sum: prices[i], items: [i] });
      else { bins[best].sum += prices[i]; bins[best].items.push(i); }
    });
    // Try to lift orders below the minimum by moving single items out of orders that can spare them.
    for (var pass = 0; pass < 3; pass++) {
      bins.forEach(function (low) {
        if (low.sum >= min) return;
        bins.forEach(function (donor) {
          if (donor === low || low.sum >= min) return;
          donor.items.slice().forEach(function (i) {
            if (low.sum >= min) return;
            var p = prices[i];
            if (low.sum + p <= cap && donor.sum - p >= min) {
              donor.items.splice(donor.items.indexOf(i), 1); donor.sum -= p;
              low.items.push(i); low.sum += p;
            }
          });
        });
      });
    }
    return bins.filter(function (b) { return b.items.length; }).map(function (b) { return b.items; });
  }

  /* ---------- render ---------- */
  function render() {
    var cap = num(capEl, 75), min = Math.min(num(minEl, 49), cap), gap = Math.round(num(gapEl, 3));
    var read = readItems(), items = read.items;
    save();
    syncHash();
    if (!items.length) {
      resultEl.innerHTML = '<p class="sp-empty">' + T.empty + '</p>';
      return;
    }
    var over = items.filter(function (it) { return it.price > cap; });
    var fit = items.filter(function (it) { return it.price <= cap; });
    var prices = fit.map(function (it) { return it.price; });
    var groups = !fit.length ? [] : (fit.length <= EXACT_LIMIT ? exactSplit(prices, cap, min) : heuristicSplit(prices, cap, min));

    var orders = groups.map(function (g) {
      var its = g.map(function (i) { return fit[i]; }).sort(function (a, b) { return b.price - a.price; });
      var s = its.reduce(function (t, it) { return t + it.price; }, 0);
      return { items: its, sum: Math.round(s * 100) / 100 };
    }).sort(function (a, b) { return b.sum - a.sum; });
    over.forEach(function (it) { orders.push({ items: [it], sum: it.price, over: true }); });

    var total = items.reduce(function (t, it) { return t + it.price; }, 0);
    var okCount = orders.filter(function (o) { return !o.over && o.sum >= min; }).length;
    var lowCount = orders.filter(function (o) { return !o.over && o.sum < min; }).length;

    var html = '';
    if (read.bad) html += '<p class="sp-warn">' + T.bad(read.bad) + '</p>';
    html += '<div class="sp-summary"><strong>' + T.summary(items.length, money(total), orders.length) + '</strong>';
    var bits = [];
    if (okCount) bits.push(T.okWin(okCount, money(min), money(cap)));
    if (lowCount) bits.push(T.lowWin(lowCount));
    if (over.length) bits.push(T.overWin(over.length, money(cap)));
    html += '<span>' + bits.join(' · ') + '</span>' +
      '<span class="sp-share"><button type="button" class="button small" data-share>' + T.share + '</button> <span data-share-msg aria-live="polite"></span></span></div>';

    html += '<ol class="sp-orders">';
    orders.forEach(function (o, k) {
      var day = 1 + k * gap;
      var cls = o.over ? 'is-over' : (o.sum < min ? 'is-low' : 'is-ok');
      var status;
      if (o.over) {
        status = T.overStatus(money(cap), money(o.sum * 0.18));
      } else if (o.sum < min) {
        var need = min - o.sum, room = cap - o.sum;
        status = T.lowStatus(money(need), money(need), money(room), money(cap));
      } else {
        status = T.okStatus(money(cap - o.sum));
      }
      html += '<li class="sp-order ' + cls + '"><div class="sp-order-head"><span class="sp-order-title">' + T.order(k + 1) +
        (orders.length > 1 ? ' <span class="sp-day">' + T.day(day) + '</span>' : '') + '</span>' +
        '<span class="sp-order-sum" dir="ltr">' + money(o.sum) + '</span></div>' +
        '<div class="sp-bar"><span style="width:' + Math.min(100, o.sum / cap * 100).toFixed(1) + '%"></span>' +
        '<i style="' + (EN ? 'left:' : 'right:') + (min / cap * 100).toFixed(1) + '%" title="' + T.barTitle + '"></i></div><ul>';
      o.items.forEach(function (it) {
        html += '<li><span>' + esc(it.name) + (it.unit ? ' <small>(' + it.unit + ')</small>' : '') + '</span><span dir="ltr">' + money(it.price) + '</span></li>';
      });
      html += '</ul><p class="sp-status">' + status + '</p>';
      if (!o.over) {
        var groups = [], missing = 0;
        o.items.forEach(function (it) {
          if (!it.asin) { missing++; return; }
          var g = null;
          groups.forEach(function (x) { if (x.asin === it.asin) g = x; });
          if (g) g.qty++; else groups.push({ asin: it.asin, qty: 1 });
        });
        if (groups.length) {
          html += '<p class="sp-cart"><a class="button small" href="' + cartUrl(groups) + '" target="_blank" rel="nofollow sponsored noopener">' + T.cartBtn + '</a></p>' +
            '<p class="sp-note">' + T.cartNote +
            (missing ? T.cartMissing(missing) : '') + '</p>';
        }
      }
      html += '</li>';
    });
    html += '</ol>';

    if (orders.length > 1) {
      html += '<div class="tip sp-gap">' + T.gapTip(gap) + '</div>';
    }
    if (fit.length > EXACT_LIMIT) {
      html += '<p class="sp-note">' + T.heuristic(EXACT_LIMIT) + '</p>';
    }
    resultEl.innerHTML = html;
  }


  /* ---------- paste-your-cart parsing ---------- */
  // Reads prices from text the visitor pasted from their own Amazon cart page
  // (select-all + copy). Everything happens locally; nothing is sent anywhere.

  /* ---------- catalog matching (for add-to-cart links) ---------- */
  // Products from skiongear.com with direct ASINs. When a pasted cart item name
  // matches a catalog product, its order gets an "add to Amazon cart" button.
  var CATALOG = [
    { asin: 'B07TVMNQ9Z', tokens: ['outdoormaster', 'goggle'] },
    { asin: 'B0B682G99Z', tokens: ['outdoormaster', 'sock'] },
    { asin: 'B0CLGH1XVC', tokens: ['kelvin'] },
    { asin: 'B08CHDKLC4', tokens: ['odoland'] },
    { asin: 'B09G8Q34MK', tokens: ['retrospec'] },
    { asin: 'B07NZNQFQ9', tokens: ['tsla'] },
    { asin: 'B07PFGMG5F', tokens: ['achiou'] },
    { asin: 'B0DCYYJLRV', tokens: ['camel crown'] },
    { asin: 'B07PV69HTC', tokens: ['outdoor ventures'] },
    { asin: 'B0H1TSH3JG', tokens: ['arctix', 'pant'] },
    { asin: 'B0HB94XJ55', tokens: ['trendoux'] },
    { asin: 'B0D93YCMH2', tokens: ['mcti'] },
    { asin: 'B0BD96TCMJ', tokens: ['rossignol', 'evo'] },
    { asin: 'B0F3FTKJ5V', tokens: ['nordica', 'cruise'] },
    { asin: 'B0CJFV1LMY', tokens: ['advant'] },
    { asin: 'B01MFG1362', tokens: ['athletico'] }
  ];
  function matchAsin(name) {
    var n = String(name || '').toLowerCase();
    if (!n) return '';
    var kids = /kid|youth|child|toddler|boys|girls/.test(n);
    for (var i = 0; i < CATALOG.length; i++) {
      var c = CATALOG[i];
      if (kids && c.asin === 'B0H1TSH3JG') continue;
      var ok = true;
      for (var t = 0; t < c.tokens.length; t++) if (n.indexOf(c.tokens[t]) === -1) { ok = false; break; }
      if (ok) return c.asin;
    }
    return '';
  }
  function cartUrl(groups) {
    var q = ['AssociateTag=nateskishop-20'];
    groups.forEach(function (g, i) {
      q.push('ASIN.' + (i + 1) + '=' + g.asin);
      q.push('Quantity.' + (i + 1) + '=' + g.qty);
    });
    return 'https://www.amazon.com/gp/aws/cart/add.html?' + q.join('&');
  }
  function parseCartText(text) {
    if (!text) return [];
    var priceRe = /\$\s?(\d{1,3}(?:,\d{3})*\.\d{2}|\d+\.\d{2}|\d{1,3}(?:,\d{3})*)/;
    var skipRe = /subtotal|grand total|^total\b|list price|was:|you save|import fees|estimated|shipping & handling|order total|with coupon|coupon applied|per count|per ounce|per item|per unit|\/\s*(count|ounce|oz|item|unit)\b/i;
    var metaRe = /in stock|only \d+ left|eligible for|free shipping|free delivery|free returns|ships from|sold by|delete|save for later|add to list|add to cart|qty|quantity|gift options|this is a gift|add a gift|color:|size:|style:|pattern name:|unit count|brand:|visit the .* store|out of 5 stars|ratings|see all buying options|see options/i;
    var lines = String(text).split(/\r?\n/).map(function (l) { return l.trim(); });
    var items = [], lastTitle = '';
    for (var i = 0; i < lines.length; i++) {
      var line = lines[i];
      if (!line) continue;
      var m = line.match(priceRe);
      var isPriceLine = m && !skipRe.test(line) &&
        (line.indexOf('$') <= 2 || /^price/i.test(line)) && line.length <= 30;
      if (isPriceLine) {
        var price = parseFloat(m[1].replace(/,/g, ''));
        if (price > 0 && price < 10000) {
          var qty = 1;
          for (var j = i + 1; j < Math.min(lines.length, i + 7); j++) {
            var qm = lines[j].match(/qty:?\s*(\d{1,2})/i) || lines[j].match(/^(\d{1,2})$/);
            if (qm) { qty = Math.max(1, Math.min(20, parseInt(qm[1], 10) || 1)); break; }
            if (priceRe.test(lines[j]) && !skipRe.test(lines[j])) break;
          }
          var nm = lastTitle || T.itemN(items.length + 1);
          items.push({ name: nm, price: price.toFixed(2), qty: qty, asin: matchAsin(nm) });
          lastTitle = '';
        }
        continue;
      }
      if (skipRe.test(line) || metaRe.test(line)) continue;
      if (line.length >= 8 && /[a-zA-Z\u0590-\u05FF]/.test(line) && !/^https?:/i.test(line)) {
        lastTitle = line.slice(0, 80);
      }
    }
    if (!items.length) {
      lines.forEach(function (l) {
        var bm = l.match(/^(\d{1,4}\.\d{2})$/);
        if (bm) items.push({ name: T.itemN(items.length + 1), price: parseFloat(bm[1]).toFixed(2), qty: 1 });
      });
    }
    if (!items.length) {
      var seen = {}, asins = [], am, re = /(?:dp|gp\/product|product)\/([A-Z0-9]{10})/g;
      while ((am = re.exec(text))) { if (!seen[am[1]]) { seen[am[1]] = 1; asins.push(am[1]); } }
      asins.forEach(function (a, idx) { items.push({ name: T.amazonProduct(idx + 1), price: '', qty: 1, asin: a }); });
    }
    return items;
  }
  function fillFromPaste() {
    var ta = root.querySelector('[data-paste]');
    var msg = root.querySelector('[data-paste-msg]');
    if (!ta) return;
    var items = parseCartText(ta.value);
    if (!items.length) {
      if (msg) { msg.className = 'sp-paste-msg is-err'; msg.textContent = T.pasteErr; }
      return;
    }
    rowsEl.innerHTML = '';
    items.forEach(addRow);
    render();
    var priced = items.filter(function (it) { return it.price; }).length;
    if (msg) {
      msg.className = 'sp-paste-msg is-ok';
      msg.textContent = priced ? T.pasteOk(items.length) : T.pasteLinks(items.length);
    }
  }

  /* ---------- events ---------- */
  var timer;
  function schedule() { clearTimeout(timer); timer = setTimeout(render, 150); }
  root.addEventListener('input', schedule);
  root.addEventListener('click', function (e) {
    var t = e.target;
    if (t.classList.contains('sp-del')) {
      t.closest('.sp-row').remove();
      if (!rowsEl.children.length) addRow();
      render();
    } else if (t.hasAttribute('data-add')) {
      addRow().querySelector('[name="name"]').focus();
    } else if (t.hasAttribute('data-example')) {
      rowsEl.innerHTML = '';
      EXAMPLE.forEach(addRow);
      render();
    } else if (t.hasAttribute('data-clear')) {
      rowsEl.innerHTML = '';
      addRow(); addRow(); addRow();
      render();
    } else if (t.hasAttribute('data-paste-fill')) {
      fillFromPaste();
    } else if (t.hasAttribute('data-share')) {
      syncHash();
      var msgEl = root.querySelector('[data-share-msg]');
      var done = function () { if (msgEl) msgEl.textContent = T.copied; };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(location.href).then(done, function () { window.prompt(T.copyPrompt, location.href); });
      } else { window.prompt(T.copyPrompt, location.href); }
    }
  });
  root.addEventListener('paste', function (e) {
    if (e.target.matches('[data-paste]')) setTimeout(fillFromPaste, 50);
  });
  root.addEventListener('keydown', function (e) {
    if (e.key === 'Enter' && e.target.matches('.sp-row input')) {
      e.preventDefault();
      var row = e.target.closest('.sp-row');
      var next = row.nextElementSibling || addRow();
      next.querySelector('[name="name"]').focus();
    }
  });

  try {
    if (sessionStorage.getItem('skiongear-from-cart')) {
      sessionStorage.removeItem('skiongear-from-cart');
      var note = document.createElement('p');
      note.className = 'sp-note sp-from-cart';
      note.textContent = T.fromCart;
      resultEl.parentNode.insertBefore(note, resultEl);
    }
  } catch (e) { /* storage unavailable: fine */ }

  var hashRows = null;
  if (location.hash.indexOf('#c=') === 0) hashRows = decodeState(location.hash.slice(3));
  if (hashRows && hashRows.length) hashRows.forEach(addRow);
  else if (!load()) { EXAMPLE.forEach(addRow); }
  root.classList.add('is-ready');
  render();
})();
