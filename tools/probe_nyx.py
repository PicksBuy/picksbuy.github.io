import urllib.request, os, json, gzip
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36','Accept':'text/html,application/xhtml+xml,application/json','Accept-Language':'en-US,en;q=0.9'}
U={'g-wonder':'https://global.nyxcosmetics.com/en_IN/face/blush/wonder-stick-blush/NYX_1030.html',
'g-brow':'https://global.nyxcosmetics.com/en_IN/eyes/eyebrows/thick-it-stick-it-brow-gel/NYX_159.html',
'u-wonder':'https://www.ulta.com/p/wonder-stick-cream-blush-contour-stick-pimprod2032504',
'u-brow':'https://www.ulta.com/p/thick-it-stick-it-thickening-brow-gel-mascara-pimprod2029852'}
os.makedirs('import/nyx',exist_ok=True); out={}
for k,u in U.items():
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=40); b=r.read()
        try: b=gzip.decompress(b)
        except Exception: pass
        open(f'import/nyx/{k}.gz','wb').write(gzip.compress(b)); out[k]=len(b)
    except Exception as e: out[k]=str(e)[:120]
json.dump(out,open('import/nyx-probe.json','w'),indent=1)
