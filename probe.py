import json,subprocess,base64,time
from concurrent.futures import ThreadPoolExecutor
import checker,placeholder
L=json.load(open('list.json'))
def go(e):
    for _ in range(3):
        e['why']=checker.test(e)
        if not e['why']: break
        time.sleep(2)
    if not e['why']: e['why']=placeholder.test(e,checker.UA)
    e['pic']=''
    if not e['why']:
        try:
            r=subprocess.run(['ffmpeg','-v','error','-user_agent',e['ua'] or checker.UA,'-i',e['url'],'-frames:v','1','-vf','scale=128:72','-q:v','9','-f','mjpeg','-'],capture_output=True,timeout=45); e['pic']=base64.b64encode(r.stdout).decode()
        except Exception as x: e['pic']=''
    return e
with ThreadPoolExecutor(12) as p:
    for e in p.map(go,L): print('RES '+json.dumps(dict(url=e['url'],n=e['name'],g=e['g'],why=e['why'],pic=e['pic'])),flush=True)
