import urllib.request, os, json, gzip
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36','Accept':'text/html,application/xhtml+xml,application/json','Accept-Language':'en-US,en;q=0.9'}
U={'fat-oil':'https://global.nyxcosmetics.com/en_IN/lips/fat-oil-slick-click/NYX_1094.html',
'shine-loud':'https://global.nyxcosmetics.com/en_IN/lips/shine-loud-high-shine-lip-color/NYX_935.html',
'lingerie':'https://global.nyxcosmetics.com/en_IN/lips/lip-lingerie-xxl-matte-liquid-lipstick/NYX_955.html',
'smushy':'https://global.nyxcosmetics.com/en_IN/lips/smushy-matte-lip-balm/NYX_1143.html',
'fat-cheeks':'https://global.nyxcosmetics.com/en_IN/face/fat-cheeks-juicy-blush/NYX_1145.html',
'soft-matte':'https://global.nyxcosmetics.com/en_IN/lips/soft-matte-lip-cream/NYX_007.html',
'pro-fix':'https://global.nyxcosmetics.com/en_IN/face/pro-fix-stick-correcting-concealer/NYX_1097.html',
'jelly-job':'https://global.nyxcosmetics.com/en_IN/lips/jelly-job-full-bodied-shine-gloss/NYX_1164.html'}
os.makedirs('import/nyx',exist_ok=True); out={}
for k,u in U.items():
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=40); b=r.read()
        try: b=gzip.decompress(b)
        except Exception: pass
        open(f'import/nyx/{k}.gz','wb').write(gzip.compress(b)); out[k]=len(b)
    except Exception as e: out[k]=str(e)[:120]
json.dump(out,open('import/nyx-probe.json','w'),indent=1)
