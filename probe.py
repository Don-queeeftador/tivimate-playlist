import functools,json,re,urllib.request
print=functools.partial(print,flush=True)
import epg,usonly,uuid
from concurrent.futures import ThreadPoolExecutor
u='https://epg-cdn.production-public.tubi.io/content/epg/programming?platform=web&device_id='+str(uuid.uuid4())+'&lookahead=2&content_id='+'%2C'.join(usonly.tubi())
d=epg.grab(u); t=epg.text(d); J=json.loads(d)
print('PRG',json.dumps(J['rows'][0]['programs'][0])[:900])
print('XML',t.count('<channel'),t.count('<programme'),re.findall(r'<programme.*',t)[0][:400],re.findall(r'<programme.*',t)[-1][:200])
now=epg.datetime.datetime.utcnow(); P=epg.programmes(t,set(usonly.tubi()),now-epg.datetime.timedelta(hours=3),now+epg.datetime.timedelta(hours=60)); print('PARSED',{k:(len(v),str(max(v))) for k,v in P.items()})
for r in J['rows']: print('LOGO '+json.dumps([r['content_id'],r['title'],r.get('images',{}).get('thumbnail'),(r.get('description') or '')[:140]]))
L={}
for m in re.finditer(r'tvg-id="([^"]*)" tvg-logo="([^"]*)" group-title="[^"]*",(.*)',open('pl.m3u',encoding='utf-8').read()):
    if m[1].startswith(('samsung.','roku.','info.','name.')) or m[1] in('PBS.us','MagellanTVNow.us','RTI1.ci','RTI2.ci','RTILa3.ci','AlloCine.cm','LollywoodHDTV.cd','AntiquesRoadTrip.us'): L[m[3]]=m[2]
for r in J['rows']: L['T '+r['title']]=(r['images'].get('thumbnail') or [''])[0]
def chk(x):
    n,u=x
    if not u: return n,'none'
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'TiviMate/5.1.6 (Android 11)'}),timeout=25) as r: b=r.read(); return n,f'{r.status} {r.headers.get("content-type")} {len(b)}'
    except Exception as z: return n,str(z)[:80]
with ThreadPoolExecutor(10) as p: R=list(p.map(chk,L.items()))
print('LOGOS ok',sum('200 image' in s for _,s in R),'of',len(R)); print('BAD',[x for x in R if '200 image' not in x[1]])
