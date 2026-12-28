import json,subprocess,os,urllib.request,ssl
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
    f=f'out/{i:03d}.jpg'; cmd=['ffmpeg','-v','error','-nostdin','-y','-user_agent',e['ua'] or UA]
    if e['ref']: cmd+=['-headers',f'Referer: {e["ref"]}\r\n']
    cmd+=['-i',e['url'],'-t','12','-vf','fps=1/5,scale=240:135:force_original_aspect_ratio=decrease,pad=240:135:(ow-iw)/2:(oh-ih)/2,tile=2x1','-frames:v','1','-q:v','5',f]
    try: r=subprocess.run(cmd,capture_output=True,text=True,timeout=70); err=(r.stderr.strip().splitlines() or ['no frame'])[-1][:150]
    except subprocess.TimeoutExpired: err='timed out'
    e['ff']='ok' if os.path.exists(f) and os.path.getsize(f) else err
    return e
with ThreadPoolExecutor(12) as p: R=list(p.map(one,enumerate(L)))
json.dump(R,open('out/result.json','w'),indent=0)
for e in R: print(e['i'],e['t'],'|',e['n'],'|',e['url'][:90],'|',e['m3u'][:110],'|',e['ff'],flush=True)
