"""Builds one small page per product under p/<id>/ so a shared link shows the product's own photo,
name and price in WhatsApp / Instagram / Facebook previews, and Google can index each product.
Each page sends a visitor straight into the shop with that product open (/#p-<id>).
Also writes sitemap.xml. Runs on the GitHub runner (reads the public product list with the publishable key)."""
import json, os, re, shutil, urllib.request, html, datetime

SITE = 'https://picksbuy.github.io'
src = open('index.html', encoding='utf8').read()
SB_URL = re.search(r'const SB_URL = "([^"]+)"', src).group(1)
SB_KEY = re.search(r'const SB_KEY = "([^"]+)"', src).group(1)
H = {'apikey': SB_KEY, 'Authorization': 'Bearer ' + SB_KEY}


def get(q):
    return json.load(urllib.request.urlopen(urllib.request.Request(f'{SB_URL}/rest/v1/{q}', headers=H), timeout=60))


products = get('products?select=*&limit=5000')
cats = {c['id']: c for c in get('categories?select=*')}
countries = {c['id']: c for c in get('countries?select=*')}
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
<script type="application/ld+json">{ld}</script>
<script>location.replace('/#p-'+{jid});</script>
<style>body{{margin:0;font-family:Cairo,system-ui,sans-serif;background:#F7F2F0;color:#1C1417;text-align:center}}
main{{max-width:460px;margin:0 auto;padding:24px 16px}}img{{width:100%;border-radius:18px;background:#fff}}
b{{display:block;color:#7D6F72;font-size:13px;margin-top:14px}}h1{{font-size:20px;margin:4px 0}}
.p{{color:#A6303D;font-size:22px;font-weight:800}}s{{color:#7D6F72;font-size:15px;margin-inline-start:8px}}
a{{display:block;margin-top:18px;background:#1C1417;color:#fff;padding:14px;border-radius:14px;text-decoration:none;font-weight:700}}
p{{white-space:pre-line;line-height:1.7;text-align:start}}</style></head>
<body><main><img src="{image}" alt="{title}"><b>{brand}</b><h1>{name}</h1>
<div class="p">{price_txt}{old_html}</div>
<a href="/#p-{id}">افتحي المنتج في PicksBuy 🛍️</a><p>{desc}</p></main></body></html>
'''

shutil.rmtree('p', ignore_errors=True)
os.makedirs('p', exist_ok=True)
urls = [f'{SITE}/']
n = 0
for p in products:
    if p.get('hidden') or not p.get('price') or float(p['price']) <= 0 or not safe_id.match(p['id']) or expired(p):
        continue
    ims = p.get('images') or []
    image = img_url(ims[0]) if ims else f'{SITE}/img/og.jpg'
    title = ' '.join(x for x in [p.get('brand'), p.get('name')] if x)
    lp = low_price(p)
    ranged = lp < float(p['price']) or len({x.get('p') for x in (p.get('sizes') or []) if x.get('p')}) > 1
    price_txt = f"{'من ' if ranged else ''}{fmt(lp)} {cur}"
    old = p.get('old_price')
    old_html = f'<s>{fmt(float(old))} {cur}</s>' if old and float(old) > float(p['price']) else ''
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
    page = TPL.format(title=e(title), desc_meta=e(f'{title} بـ {price_txt} من PicksBuy. {short}'), url=e(url),
                      og_title=e(f'{title} | {price_txt}'), og_desc=e(f'{tail}{origin} · اطلبي من PicksBuy 🛍️ {short}'),
                      image=e(image), price_num=int(lp), ld=json.dumps(ld, ensure_ascii=False).replace('</', '<\\/'),
                      jid=json.dumps(p['id']), brand=e(p.get('brand')), name=e(p.get('name')), price_txt=e(price_txt),
                      old_html=old_html, id=e(p['id']), desc=e(desc))
    os.makedirs(f'p/{p["id"]}', exist_ok=True)
    open(f'p/{p["id"]}/index.html', 'w', encoding='utf8').write(page)
    urls.append(url)
    n += 1

today = now.date().isoformat()
open('sitemap.xml', 'w', encoding='utf8').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + ''.join(f'<url><loc>{html.escape(u)}</loc><lastmod>{today}</lastmod></url>\n' for u in urls) + '</urlset>\n')
print('product pages:', n)
