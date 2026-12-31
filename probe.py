import json,time,urllib.request,urllib.error,re,ssl
from concurrent.futures import ThreadPoolExecutor
L=json.load(open('list.json')); UA='TiviMate/5.1.6 (Android 11)'; C=ssl._create_unverified_context()
class NR(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a): return None
def go(e,follow=True):
    h={'User-Agent':e['ua'] or UA}
    if e['ref']: h['Referer']=e['ref']
    op=urllib.request.build_opener(urllib.request.HTTPSHandler(context=C),*([] if follow else [NR()]))
    try:
        with op.open(urllib.request.Request(e['url'],headers=h),timeout=20) as r: d=r.read(3000); e['st']=r.status; e['at']=r.geturl()[:110]
    except urllib.error.HTTPError as x: d=x.read(3000); e['st']=x.code; e['at']=(x.headers.get('location') or x.geturl())[:150]; e['srv']=str(x.headers.get('server'))+' '+str(x.headers.get('x-cache'))+' '+str(x.headers.get('x-amz-cf-pop'))
    except Exception as x: d=b''; e['st']=str(x)[:60]
    t=re.sub(r'<(style|script).*?</\1>','',d.decode('utf-8','replace'),flags=re.S); e['body']=re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',t)).strip()[:230]; return e
S=[e for e in L if 'jmp2.uk' in e['url']]
for e in S: go(e,False); print('RES '+json.dumps(e),flush=True); time.sleep(3)
with ThreadPoolExecutor(25) as p:
    for e in p.map(go,[e for e in L if 'jmp2.uk' not in e['url']]): print('RES '+json.dumps(e),flush=True)
