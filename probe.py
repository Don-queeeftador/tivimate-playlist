import functools,json,re,urllib.request,subprocess,base64,time,collections,datetime
print=functools.partial(print,flush=True)
import checker
from concurrent.futures import ThreadPoolExecutor
def get(u,h={},t=30):
    with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':checker.UA,**h}),timeout=t) as r: return r.read().decode('utf-8','replace')
now=datetime.datetime.utcnow().replace(minute=0,second=0,microsecond=0); f=lambda d:d.strftime('%Y-%m-%dT%H:%M:%S.000Z')
for k,ids in json.load(open('pluto.json')).items():
    for i in ids[:2]:
        for h in(24,48):
            try:
                d=json.loads(get(f'https://api.pluto.tv/v2/channels/{i}?start={f(now)}&stop={f(now+datetime.timedelta(hours=h))}')); t=d.get('timelines') or []; print('PLU',k,i,h,d.get('name'),len(t),t[0]['start'] if t else '',t[-1]['stop'] if t else '')
            except Exception as x: print('PLU',k,i,h,'ERR',str(x)[:100])
def go(e):
    h={'User-Agent':e['ua'] or checker.UA}
    if e['ref']: h['Referer']=e['ref']
    tags=''
    try:
        m=get(e['url'],h,20)
        v=[l for l in m.split('\n') if l and l[0]!='#']
        if '#EXT-X-STREAM-INF' in m and v: m=get(urllib.request.urljoin(e['url'],v[0]) if hasattr(urllib.request,'urljoin') else __import__('urllib.parse',fromlist=['x']).urljoin(e['url'],v[0]),h,20)
        tags='¦'.join(dict.fromkeys(re.sub(r'\d{4,}','#',l)[:170] for l in m.split('\n') if re.search(r'DATERANGE|TITLE|ASSET|X-PROGRAM-(?!DATE)|content-?id|EXTINF:[\d.]+,\S',l,re.I)))[:420]
    except Exception as x: tags='ERR '+str(x)[:60]
    p=''; t=''
    try:
        c=['ffmpeg','-v','error','-user_agent',h['User-Agent']]+(['-headers',f"Referer: {e['ref']}\r\n"] if e['ref'] else [])+['-allowed_segment_extensions','ALL','-i',e['url'],'-frames:v','1','-vf','scale=256:144','-q:v','8','-f','mjpeg','-']
        r=subprocess.run(c,capture_output=True,timeout=45); p=base64.b64encode(r.stdout).decode(); t=datetime.datetime.utcnow().strftime('%Y%m%d%H%M%S')
    except Exception: pass
    return dict(id=e['id'],t=t,tags=tags,pic=p)
L=json.load(open('list12.json'))
slow=[e for e in L if 'jmp2.uk' in e['url']]; fast=[e for e in L if 'jmp2.uk' not in e['url']]
with ThreadPoolExecutor(14) as p:
    for e in p.map(go,fast): print('RES '+json.dumps(e,ensure_ascii=False))
for e in slow: print('RES '+json.dumps(go(e),ensure_ascii=False)); time.sleep(6)
