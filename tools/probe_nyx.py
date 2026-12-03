import urllib.request, os, json, gzip
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36','Accept':'text/html,application/xhtml+xml,application/json','Accept-Language':'en-US,en;q=0.9'}
U={'db-countries':'https://iozwfbafomkwlhlbkcuq.supabase.co/rest/v1/countries?select=*&apikey=sb_publishable_JdmfjPIw0VthxJSCGbzN3g_6Ymo-DhQ'}
os.makedirs('import/nyx',exist_ok=True); out={}
for k,u in U.items():
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=40); b=r.read()
        try: b=gzip.decompress(b)
        except Exception: pass
        open(f'import/nyx/{k}.gz','wb').write(gzip.compress(b)); out[k]=len(b)
    except Exception as e: out[k]=str(e)[:120]
json.dump(out,open('import/nyx-probe.json','w'),indent=1)
