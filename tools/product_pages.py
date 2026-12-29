"""Builds one small page per product under p/<id>/ so a shared link shows the product's own photo,
name and price in WhatsApp / Instagram / Facebook previews, and Google can index each product.
A shared link (p/<id>/?s) goes straight into the shop with that product open; the plain p/<id>/ address is a real page
(photos, price, shades, similar products), so Google can index it.
Also writes sitemap.xml, data/shop.json (the last known products, so the shop opens at once and still opens if the
database is slow or down) and card-size copies of photos uploaded from the admin (img/t/st/). Runs on the GitHub runner (reads the public product list with the publishable key)."""
import io, json, os, re, shutil, urllib.parse, urllib.request, html, datetime

SITE = 'https://picksbuy.github.io'
src = open('index.html', encoding='utf8').read()
SB_URL = re.search(r'const SB_URL = "([^"]+)"', src).group(1)
SB_KEY = re.search(r'const SB_KEY = "([^"]+)"', src).group(1)
H = {'apikey': SB_KEY, 'Authorization': 'Bearer ' + SB_KEY}


def get(q):
    return json.load(urllib.request.urlopen(urllib.request.Request(f'{SB_URL}/rest/v1/{q}', headers=H), timeout=60))


products = get('products?select=*&limit=5000&order=id')
cat_rows = get('categories?select=*&order=id')
country_rows = get('countries?select=*&order=id')
cats = {c['id']: c for c in cat_rows}
countries = {c['id']: c for c in country_rows}
settings = (get('settings?select=data&id=eq.1') or [{}])[0].get('data') or {}
cur = settings.get('currency') or 'L.E'
now = datetime.datetime.now(datetime.timezone.utc)


def expired(p):
    for r in settings.get('expire') or []:
        u = r.get('until')
        if not u:
            continue
        hit = p['id'] in r['ids'] if isinstance(r.get('ids'), list) else bool(r.get('prefix')) and p['id'].startswith(r['prefix'])
        try:
            if hit and datetime.datetime.fromisoformat(u.replace('Z', '+00:00')) <= now:
                return True
        except Exception:
            pass
    return False


def img_url(i):
    if re.match(r'^https?:', i):
        return i
    if i.startswith('img/'):
        return f'{SITE}/{i}'
    return f'{SB_URL}/storage/v1/object/public/products/{i}'


def stock(p):
    s = p.get('sizes') or []
    return sum(int(float(x.get('q') or 0)) for x in s) if s else int(float(p.get('qty') or 0))


def low_price(p):
    ps = [float(x['p']) for x in (p.get('sizes') or []) if x.get('p') not in (None, '') and float(x['p']) > 0]
    return min([float(p['price'])] + ps) if ps else float(p['price'])


def fmt(n):
    return f'{int(round(n)):,}'


e = lambda s: html.escape(str(s or ''), quote=True)
safe_id = re.compile(r'^[A-Za-z0-9._-]{1,120}$')

TPL = '''<!DOCTYPE html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<script>if(location.search.slice(0,2)==='?s')location.replace('/#p-'+{jid});</script>
<title>{title} | PicksBuy</title>
<meta name="description" content="{desc_meta}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="product">
<meta property="og:site_name" content="PicksBuy">
<meta property="og:title" content="{og_title}">
<meta property="og:description" content="{og_desc}">
<meta property="og:image" content="{image}">
<meta property="og:url" content="{url}">
<meta property="og:locale" content="ar_EG">
<meta property="product:price:amount" content="{price_num}">
<meta property="product:price:currency" content="EGP">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#FCF5F3">
<link rel="icon" href="/img/icon-192.png?v=2">
<link rel="preload" as="font" type="font/woff2" href="/fonts/cairo-ar.woff2" crossorigin>
<link rel="stylesheet" href="/p.css">
<script type="application/ld+json">{ld}</script></head>
<body><header><a href="/"><img src="/img/icon.jpg?v=2" alt="" width="38" height="38"><b dir="ltr">Picks<i>Buy</i></b></a><a class="all" href="/">كل المنتجات ←</a></header>
<main><nav>{crumbs}</nav>
<div class="gal">{gallery}</div>
<div class="br" dir="ltr">{brand}</div><h1>{name}</h1>
<div class="pr">{price_html}{old_html}</div>
<div class="tags">{tags}</div>
{shades}
<a class="cta" href="/#p-{id}">🛒 اطلبيه من المتجر</a>
{ask}
<ul class="why"><li>✅ أصلي 100%</li><li>📍 توصيل لكل المحافظات أو استلام من دايرة سبيس</li><li>💬 بنأكد معاكي الطلب على واتساب</li></ul>
<div class="desc">{desc}</div>
{similar}</main>
<footer><a href="/">PicksBuy · منتجات أصلية من كل العالم</a></footer></body></html>
'''

# ---------- the last known shop, served from the site itself ----------
def dump(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w', encoding='utf8').write(json.dumps(obj, ensure_ascii=False, separators=(',', ':')))


if products:   # never overwrite a good copy with an empty one
    pub = {k: v for k, v in settings.items() if k != 'imported'}
    dump('data/shop.json', {'products': [p for p in products if not p.get('hidden')], 'categories': cat_rows, 'countries': country_rows, 'settings': pub})

# ---------- card-size copies of photos uploaded from the admin (they live in Supabase storage) ----------
try:
    from PIL import Image, ImageOps
    keep = set()
    refs = {i for p in products for i in (p.get('images') or []) + [x.get(k) for x in (p.get('sizes') or []) for k in ('img', 'photo')] if i}
    for i in sorted(refs):
        if re.match(r'^(https?:|img/)', i):
            continue
        name = re.sub(r'[^A-Za-z0-9._-]', '_', re.sub(r'\.[A-Za-z0-9]+$', '', i)) + '.webp'
        out = f'img/t/st/{name}'
        keep.add(name)
        if os.path.exists(out) and os.path.exists(f'img/s/st/{name}'):
            continue
        try:
            raw = urllib.request.urlopen(f'{SB_URL}/storage/v1/object/public/products/{i}', timeout=60).read()
            im = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert('RGB')
            if im.width > 560:
                im = im.resize((560, round(im.height * 560 / im.width)), Image.LANCZOS)
            os.makedirs('img/t/st', exist_ok=True)
            im.save(out, 'WEBP', quality=78, method=6)
            im.thumbnail((240, 2000), Image.LANCZOS)
            os.makedirs('img/s/st', exist_ok=True)
            im.save(f'img/s/st/{name}', 'WEBP', quality=76, method=6)
            print('thumb', out, len(raw) // 1024, '->', os.path.getsize(out) // 1024, 'KB')
        except Exception as x:
            print('thumb failed', i, x)
    for d in ('img/t/st', 'img/s/st'):
        for f in os.listdir(d) if products and os.path.isdir(d) else []:
            if f not in keep:
                os.remove(f'{d}/{f}')
except ImportError:
    print('Pillow missing: no thumbs')

shutil.rmtree('p', ignore_errors=True)
os.makedirs('p', exist_ok=True)
urls = [(f'{SITE}/', now.date().isoformat())]
n = 0
live = [p for p in products if not (p.get('hidden') or not p.get('price') or float(p['price']) <= 0 or not safe_id.match(p['id']) or expired(p))]
instant = set(settings.get('instant') or [])
wa = re.sub(r'\D', '', settings.get('whatsapp') or '')


def main_cat(p):
    k = cats.get(p.get('category_id')) or {}
    return k.get('parent_id') or k.get('id')


def small(i):
    """card-size copy when the site has one"""
    if i.startswith('img/'):
        t = 'img/t/' + re.sub(r'\.\w+$', '', i[4:]) + '.webp'
        return '/' + (t if os.path.exists(t) else i)
    if not re.match(r'^https?:', i):
        t = 'img/t/st/' + re.sub(r'[^A-Za-z0-9._-]', '_', re.sub(r'\.[A-Za-z0-9]+$', '', i)) + '.webp'
        if os.path.exists(t):
            return '/' + t
    return img_url(i)


def full_name(p):
    return ' '.join(x for x in [p.get('brand'), p.get('name')] if x)


for p in live:
    ims = p.get('images') or []
    image = img_url(ims[0]) if ims else f'{SITE}/img/og.jpg'
    title = ' '.join(x for x in [p.get('brand'), p.get('name')] if x)
    lp = low_price(p)
    ranged = lp < float(p['price']) or len({x.get('p') for x in (p.get('sizes') or []) if x.get('p')}) > 1
    price_txt = f"{'من ' if ranged else ''}{fmt(lp)} {cur}"
    old = p.get('old_price')
    old_html = f'<s dir="ltr">{fmt(float(old))} {cur}</s>' if old and float(old) > float(p['price']) else ''
    c = countries.get(p.get('country_id')) or {}
    st = stock(p)
    tail = '✅ متاح' if st > 0 else '⏳ نفدت حالياً'
    origin = f" · {c.get('flag', '')} من {c.get('name')}" if c.get('name') else ''
    desc = (p.get('descr') or '').strip()
    short = re.sub(r'\s+', ' ', desc)[:150]
    url = f'{SITE}/p/{p["id"]}/'
    ld = {'@context': 'https://schema.org', '@type': 'Product', 'name': title, 'image': [img_url(i) for i in ims[:4]] or [image],
          'description': desc[:500] or title, 'sku': p['id'], 'url': url,
          'offers': {'@type': 'Offer', 'price': str(int(lp)), 'priceCurrency': 'EGP', 'url': url,
                     'availability': 'https://schema.org/InStock' if st > 0 else 'https://schema.org/OutOfStock'}}
    if p.get('brand'):
        ld['brand'] = {'@type': 'Brand', 'name': p['brand']}
    k = cats.get(p.get('category_id')) or {}
    par = cats.get(k.get('parent_id')) or {}
    crumbs = ' › '.join(e(x) for x in ['PicksBuy', par.get('name'), k.get('name')] if x)
    gallery = ''.join(f'<img src="{e(img_url(i))}" alt="{e(title)}"{"" if not q else " loading=lazy"}>' for q, i in enumerate(ims[:6]))
    tags = [f"<span class=ok>✅ متاح</span>" if st > 0 else '<span class=no>⏳ نفدت حالياً</span>']
    if st > 0 and (p['id'] in instant or p.get('category_id') == 'instant'):
        tags.append('<span class=now>⚡ متاح فوراً في مصر</span>')
    if c.get('name'):
        tags.append(f"<span>{e(c.get('flag'))} {e(c.get('name'))}</span>")
    names = [str(x.get('s')) for x in (p.get('sizes') or []) if float(x.get('q') or 0) > 0 and x.get('s')]
    shades = f'<div class="sh"><b>المتاح ({len(names)})</b>' + ''.join(f'<span dir="ltr">{e(x)}</span>' for x in names[:40]) + '</div>' if names else ''
    ask_txt = urllib.parse.quote(f'أهلاً PicksBuy 👋 عندي سؤال عن: {title}\n{url}?s')
    ask = f'<a class="ask" href="https://wa.me/{wa}?text={ask_txt}" rel="noopener">💬 اسألينا عنه على واتساب</a>' if wa else ''
    sims = sorted((x for x in live if x['id'] != p['id'] and stock(x) > 0 and main_cat(x) == main_cat(p)),
                  key=lambda x: (x.get('category_id') != p.get('category_id'), x.get('brand') != p.get('brand'), x['id']))[:8]
    similar = '<h2>ممكن يعجبك كمان</h2><div class="sim">' + ''.join(
        f'<a href="/p/{e(x["id"])}/"><img src="{e(small((x.get("images") or ["img/og.jpg"])[0]))}" alt="{e(full_name(x))}" loading="lazy"><b dir="ltr">{e(x.get("brand"))}</b><span>{e(x.get("name"))}</span><i dir="ltr">{fmt(low_price(x))} {e(cur)}</i></a>' for x in sims) + '</div>' if sims else ''
    page = TPL.format(price_html=('من ' if ranged else '') + f'<bdi dir="ltr">{fmt(lp)} {e(cur)}</bdi>', crumbs=crumbs, gallery=gallery, tags=''.join(tags), shades=shades, ask=ask, similar=similar, title=e(title), desc_meta=e(f'{title} بـ {price_txt} من PicksBuy. {short}'), url=e(url),
                      og_title=e(f'{title} | {price_txt}'), og_desc=e(f'{tail}{origin} · اطلبي من PicksBuy 🛍️ {short}'),
                      image=e(image), price_num=int(lp), ld=json.dumps(ld, ensure_ascii=False).replace('</', '<\\/'),
                      jid=json.dumps(p['id']), brand=e(p.get('brand')), name=e(p.get('name')), price_txt=e(price_txt),
                      old_html=old_html, id=e(p['id']), desc=e(desc))
    os.makedirs(f'p/{p["id"]}', exist_ok=True)
    open(f'p/{p["id"]}/index.html', 'w', encoding='utf8').write(page)
    urls.append((url, str(p.get('updated_at') or p.get('created_at') or '')[:10]))
    n += 1

open('sitemap.xml', 'w', encoding='utf8').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + ''.join(f'<url><loc>{html.escape(u)}</loc>' + (f'<lastmod>{d}</lastmod>' if d else '') + '</url>\n' for u, d in urls) + '</urlset>\n')
print('product pages:', n)
