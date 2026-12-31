import json,subprocess,base64,re,urllib.request
import checker
K='https://cdnapisec.kaltura.com/p/6234172/sp/623417200/playManifest/entryId/%s/protocol/https/format/applehttp/a.m3u8'
for n,i in(('RTI 1','1_l7esl2lg'),('RTI 2','1_i50dd97e'),('La 3','1_vobpak2o')):
    e=dict(url=K%i,ua='',ref='',name=n); w=checker.test(e)
    r=subprocess.run(['ffmpeg','-v','error','-i',e['url'],'-frames:v','1','-vf','scale=200:112','-q:v','8','-f','mjpeg','-'],capture_output=True,timeout=75)
    print('RES '+json.dumps(dict(n=n,why=w,pic=[base64.b64encode(r.stdout).decode()])),flush=True)
    m=urllib.request.urlopen(urllib.request.Request(e['url'],headers={'User-Agent':'TiviMate/5.1.6 (Android 11)'})).read().decode(); print('MAN',n,re.findall(r'RESOLUTION=\S+',m))
def get(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':checker.UA,'Accept-Language':'en-US'}),timeout=40) as r: return r.status,r.read().decode('utf-8','replace')
    except Exception as x: return str(x),''
s,t=get('https://tubitv.com/live'); print('TUBI',s,len(t),[t[max(0,m.start()-300):m.end()+300].replace('\n',' ') for m in list(re.finditer(r'WB ?TV|Mysterious Worlds|At the Movies|Welcome Home',t))[:4]])
ids=re.findall(r'"content_id":"?(\d+)',t) or re.findall(r'"contents":\[?"?(\d{5,})',t); print('TIDS',len(ids),ids[:10])
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome'); g=b.new_page(); S=[]
    def on(r):
        if re.search(r'epg|programming|linear|live',r.url) and 'json' in (r.headers.get('content-type') or ''):
            try: x=r.text(); S.append((r.status,r.url[:260],len(x))); [print('HIT',r.url[:200],x[max(0,m.start()-250):m.end()+500].replace('\n',' ')) for m in list(re.finditer(r'Mysterious Worlds|At the Movies|Chasing Criminals',x))[:2]]
            except Exception as z: pass
    g.on('response',on)
    try: g.goto('https://tubitv.com/live',timeout=60000); g.wait_for_timeout(15000)
    except Exception as x: print('ERR',str(x)[:200])
    print('NET',json.dumps(S[:25])); print('TITLE',g.title(),g.url); b.close()
