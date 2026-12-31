import json,re,urllib.request,uuid,time
import checker
W=json.load(open('tubi.json')); U={m:n for n,u in W for m in re.findall(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f-]{22}',u)}; print('UU',len(W),len(U))
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':checker.UA,'Accept-Language':'en-US'}),timeout=60) as r: return r.read().decode('utf-8','replace')
t=get('https://tubitv.com/live'); ids=sorted(set(re.findall(r'(?<![\w.-])(\d{6}|4000\d{5})(?![\w.-])',t))); print('IDS',len(ids))
dev=str(uuid.uuid4()); R=[]
for i in range(0,len(ids),60):
    try: d=json.loads(get(f'https://epg-cdn.production-public.tubi.io/content/epg/programming?platform=web&device_id={dev}&limit_resolutions%5B%5D=h264_1080p&lookahead=1&content_id='+'%2C'.join(ids[i:i+60])))
    except Exception as x: print('ERR',i,x); continue
    if not R: print('KEYS',list(d),str(d.get('rows',d))[:1500])
    R+=d.get('rows',[]); time.sleep(1)
print('ROWS',len(R)); T=json.dumps(R); print('FOUND',sum(u in T for u in U))
for r in R:
    s=json.dumps(r); m=[n for u,n in U.items() if u in s]; print('CH',r.get('content_id'),'|',r.get('title'),'|',m,'|',len(r.get('programs',[])))
