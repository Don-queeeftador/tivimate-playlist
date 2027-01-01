import functools,json,re,urllib.request,subprocess,base64,time,collections,datetime
print=functools.partial(print,flush=True)
import checker
from concurrent.futures import ThreadPoolExecutor
def get(u,h={},t=30):
    with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':checker.UA,**h}),timeout=t) as r: return r.read().decode('utf-8','replace')

import os,threading
def go(e):
    p='';t=''; u=e['ua'] or checker.UA
    c=['timeout','-k','2','40','ffmpeg','-v','error','-user_agent',u]+(['-headers',f"Referer: {e['ref']}\r\n"] if e['ref'] else [])+['-allowed_segment_extensions','ALL','-i',e['url'],'-frames:v','1','-vf','scale=256:144','-q:v','8','-f','mjpeg','-']
    try: r=subprocess.run(c,capture_output=True,timeout=50,stdin=subprocess.DEVNULL); p=base64.b64encode(r.stdout).decode(); t=datetime.datetime.utcnow().strftime('%Y%m%d%H%M%S')
    except Exception as x: pass
    print('RES '+json.dumps(dict(id=e['id'],t=t,tags='',pic=p)))
L=json.load(open('list12.json')); slow=[e for e in L if 'jmp2.uk' in e['url']]
threading.Timer(600,lambda:os._exit(0)).start()
with ThreadPoolExecutor(20) as p: list(p.map(go,[e for e in L if 'jmp2.uk' not in e['url']]))
for e in slow: go(e); time.sleep(4)
print('DONE'); os._exit(0)
