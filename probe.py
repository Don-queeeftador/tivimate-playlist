import base64,json,subprocess,os,time,urllib.request,urllib.error
from concurrent.futures import ThreadPoolExecutor
import checker
os.makedirs('out',exist_ok=True); L=json.load(open('list.json')); UA='TiviMate/5.1.6 (Android 11)'
for i,e in enumerate(L): e.update(i=i,ua='',ref='')
def pic(e):
    e['why']=checker.test(e); f=f"out/{e['i']}.jpg"
    try: r=subprocess.run(['ffmpeg','-v','error','-nostdin','-y','-user_agent',UA,'-i',e['url'],'-map','0:v:0','-vf','scale=192:108','-frames:v','1','-q:v','8',f],capture_output=True,text=True,timeout=45); err=(r.stderr.strip().splitlines() or ['no frame'])[-1][:100]
    except subprocess.TimeoutExpired: err='timed out'
    if os.path.exists(f) and os.path.getsize(f): e['jpg']=base64.b64encode(open(f,'rb').read()).decode()
    else: e['ff']=err
    return e
def slow(e):
    t=time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(e['url'],headers={'User-Agent':UA}),timeout=20) as r: d=r.read(300); e['why']='ok '+r.geturl()[:60]+' '+str(d[:7])
    except urllib.error.HTTPError as x: e['why']=f'HTTP {x.code}'; e['hdr']={k:v for k,v in x.headers.items() if k.lower() in('retry-after','server','x-ratelimit-limit','x-ratelimit-remaining','ratelimit-limit','ratelimit-reset','cf-mitigated')}; e['body']=x.read(150).decode('utf-8','replace')
    except Exception as x: e['why']=str(x)[:80]
    e['at']=round(time.time()-T0,1); return e
T0=time.time(); A=[e for e in L if 'jmp2.uk' not in e['url']]; B=[e for e in L if 'jmp2.uk' in e['url']]
with ThreadPoolExecutor(13) as p:
    F=p.map(pic,A)
    n429=0
    for e in B:
        slow(e); print('RES '+json.dumps(e),flush=True)
        if e['why']=='HTTP 429':
            n429+=1
            if n429>=4: break
        time.sleep(1.5)
    for e in F: print('RES '+json.dumps(e),flush=True)
