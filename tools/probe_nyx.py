import urllib.request, os, json, gzip
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36','Accept':'text/html,application/xhtml+xml,application/json','Accept-Language':'en-US,en;q=0.9'}
U={'ca-jelly':'https://www.nyxcosmetics.ca/en/lips/jelly-job-full-bodied-shine-gloss-NYX_1164.html',
'uk-jelly':'https://www.nyxcosmetics.co.uk/lips/jelly-job-full-bodied-shine-gloss/NYX_1164.html',
'in-jelly':'https://global.nyxcosmetics.com/en_IN/lips/jelly-job-full-bodied-shine-gloss/NYX_1164.html',
'lf-jelly':'https://www.lookfantastic.com/p/nyx-professional-makeup-jelly-job-full-bodied-shine-gloss-lip-smoothing-shine-various-shades/17623812/',
'bb-smushy':'https://www.beautybay.com/p/nyx-professional-makeup/smushy-matte-lip-balm/soft-sorbet/',
'ulta-jelly':'https://www.ulta.com/p/jelly-job-lip-gloss-pimprod2055909',
'tgt-smushy':'https://www.target.com/p/-/A-94675791',
'us-variation':'https://www.nyxcosmetics.com/on/demandware.store/Sites-nyxusa-Site/en_US/Product-Variation?pid=NYX_1164'}
os.makedirs('import/nyx',exist_ok=True); out={}
for k,u in U.items():
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=40); b=r.read()
        try: b=gzip.decompress(b)
        except Exception: pass
        open(f'import/nyx/{k}.gz','wb').write(gzip.compress(b)); out[k]=len(b)
    except Exception as e: out[k]=str(e)[:120]
json.dump(out,open('import/nyx-probe.json','w'),indent=1)
