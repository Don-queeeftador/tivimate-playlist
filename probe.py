import json,subprocess,base64
from concurrent.futures import ThreadPoolExecutor
import checker
def go(x):
    e=dict(url=x[1],ua='',ref='',name=x[0]); w=checker.test(e); pic=[]
    if not w:
        for s in('0','25'):
            try: r=subprocess.run(['ffmpeg','-v','error','-user_agent',checker.UA,'-allowed_segment_extensions','ALL','-i',e['url'],'-ss',s,'-frames:v','1','-vf','scale=200:112','-q:v','8','-f','mjpeg','-'],capture_output=True,timeout=75); pic.append(base64.b64encode(r.stdout).decode())
            except Exception as z: pic.append('')
    return dict(n=x[0],why=w,pic=pic)
with ThreadPoolExecutor(8) as p:
    for e in p.map(go,json.load(open('list6.json'))): print('RES '+json.dumps(e),flush=True)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome',args=['--autoplay-policy=no-user-gesture-required'])
    for u in('rti1','rti2','la3'):
        g=b.new_page(); S=[]
        g.on('response',lambda r:S.append((r.status,r.url)) if '.m3u8' in r.url or '.mpd' in r.url else None)
        try: g.goto(f'https://rtiplay.ci/{u}/direct',timeout=60000); g.wait_for_timeout(22000)
        except Exception as x: print('ERR',str(x)[:200])
        print('PLAY '+json.dumps([u,list(dict.fromkeys(map(tuple,S)))[:5]]),flush=True); g.close()
    b.close()
