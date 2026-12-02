import urllib.request, os, json, gzip
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36','Accept':'text/html,application/xhtml+xml,application/json','Accept-Language':'en-US,en;q=0.9'}
U={'u-fat-oil':'https://www.ulta.com/p/fat-oil-slick-click-lip-balm-pimprod2042632',
'u-smushy':'https://www.ulta.com/p/smushy-matte-lip-balm-pimprod2052066',
'u-fat-cheeks':'https://www.ulta.com/p/fat-cheeks-dewy-liquid-blush-pimprod2052350',
'u-pro-fix':'https://www.ulta.com/p/pro-fix-it-stick-color-correcting-concealers-pimprod2042801'}
os.makedirs('import/nyx',exist_ok=True); out={}
for k,u in U.items():
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=40); b=r.read()
        try: b=gzip.decompress(b)
        except Exception: pass
        open(f'import/nyx/{k}.gz','wb').write(gzip.compress(b)); out[k]=len(b)
    except Exception as e: out[k]=str(e)[:120]
json.dump(out,open('import/nyx-probe.json','w'),indent=1)
