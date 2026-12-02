import urllib.request, os, json, gzip, re
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36','Accept':'text/html,application/xhtml+xml','Accept-Language':'en-US,en;q=0.9'}
U={'fat-oil':'https://www.nyxcosmetics.com/lip/lip-oil/fat-oil-slick-click/NYX_1094.html',
'shine-loud':'https://www.nyxcosmetics.com/lip/lip-gloss/shine-loud-high-shine-lip-color/NYX_935.html',
'lingerie':'https://www.nyxcosmetics.com/lip/liquid-lipstick/lip-lingerie-xxl-matte-liquid-lipstick/NYX_955.html',
'smushy':'https://www.nyxcosmetics.com/lip/lip-balm/smushy-matte-lip-balm/NYX_1143.html',
'fat-cheeks':'https://www.nyxcosmetics.com/face/blush/fat-cheeks-juicy-liquid-blush/NYX_1145.html',
'soft-matte':'https://www.nyxcosmetics.com/lip/lipstick/soft-matte-lip-cream/NYX_007.html',
'pro-fix':'https://www.nyxcosmetics.com/face/concealer/pro-fix-stick-correcting-concealer/NYX_1097.html',
'jelly-job':'https://www.nyxcosmetics.com/lip/lip-gloss/jelly-job-full-bodied-high-shine-gloss/NYX_1164.html'}
os.makedirs('import/nyx',exist_ok=True); out={}
for k,u in U.items():
    try:
        b=urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=40).read()
        try: b=gzip.decompress(b)
        except Exception: pass
        open(f'import/nyx/{k}.html.gz','wb').write(gzip.compress(b)); out[k]=len(b)
    except Exception as e: out[k]=str(e)[:120]
json.dump(out,open('import/nyx-probe.json','w'),indent=1)
