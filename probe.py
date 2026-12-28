import base64,json,subprocess,os,urllib.request,ssl
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin
os.makedirs('out',exist_ok=True); L=json.load(open('list.json')); C=ssl._create_unverified_context(); UA='TiviMate/5.1.6 (Android 11)'
def get(u,e):
    h={'User-Agent':e['ua'] or UA}
    if e['ref']: h['Referer']=e['ref']
    with urllib.request.urlopen(urllib.request.Request(u,headers=h),timeout=15,context=C) as r: return r.read(300000).decode('utf-8','replace'),r.geturl()
def one(x):
    i,e=x; e['i']=i
    try:
        t,b=get(e['url'],e)
        if '#EXT-X-STREAM-INF' in t:
            v=[l for l in t.splitlines() if l.strip() and not l.startswith('#')]; e['variants']=len(v); t,b=get(urljoin(b,v[0].strip()),e)
        k=[l for l in t.splitlines() if l.startswith('#EXT-X-KEY')]; e['m3u']=k[0][:200] if k else ('segments' if '#EXTINF' in t else t[:100])
    except Exception as x: e['m3u']='ERR '+str(x)[:80]
    f=f'out/{i:03d}.jpg'; g=f'out/{i:03d}.raw'; cmd=['ffmpeg','-v','error','-nostdin','-y','-user_agent',e['ua'] or UA]
    if e['ref']: cmd+=['-headers',f'Referer: {e["ref"]}\r\n']
    cmd+=['-i',e['url'],'-map','0:v:0','-vf','scale=160:90','-frames:v','1','-q:v','9',f,'-map','0:v:0','-vf','fps=1,scale=32:18,format=gray','-frames:v','8','-f','rawvideo',g]
    try: r=subprocess.run(cmd,capture_output=True,text=True,timeout=60); err=(r.stderr.strip().splitlines() or ['no frame'])[-1][:120]
    except subprocess.TimeoutExpired: err='timed out'
    ok=os.path.exists(f) and os.path.getsize(f)>0; e['ff']='ok' if ok else err
    if ok:
        d=open(g,'rb').read(); F=[d[k:k+576] for k in range(0,len(d)-575,576)]
        e['move']=round(max((sum(abs(x-y) for x,y in zip(F[0],z))/576 for z in F[1:]),default=-1),1); e['light']=round(sum(F[0])/576) if F else -1
        e['jpg']=base64.b64encode(open(f,'rb').read()).decode()
    return e
with ThreadPoolExecutor(12) as p: R=list(p.map(one,enumerate(L)))
for e in R: print('RES '+json.dumps(e),flush=True)
