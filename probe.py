import json,subprocess,re
import checker
L=[e for e in json.load(open('list.json')) if e['name'].split(' (')[0] in('Outside TV','Adult Swim Mr. Pickles','Adult Swim Superjail','Dog Whisperer with Cesar Millan','Supermarket Sweep','Tastemade','Tastemade Home','Tastemade Travel','Channel 4','Come Dine With Me','U&Laughs','U&Real Heroes','U&The Past','U&Transport')]
from concurrent.futures import ThreadPoolExecutor
def go(e):
    try:
        r=subprocess.run(['ffmpeg','-v','error','-user_agent',e['ua'] or checker.UA,'-i',e['url'],'-frames:v','1','-f','mjpeg','-y','/dev/null'],capture_output=True,timeout=100); s=r.returncode,r.stderr.decode()[-350:]
    except Exception as x: s=str(x)[:100]
    m=''
    try: d,_=checker.get(e['url'],e,60000,__import__('time').time()+25)[:2]; m=re.sub(r'\s+',' ',d.decode('utf-8','replace'))
    except Exception as x: m=str(x)
    return e['name'],e['url'],s,'DRM' if 'ContentProtection' in m or 'SAMPLE-AES' in m else '',m[:300]
with ThreadPoolExecutor(8) as p:
    for x in p.map(go,L): print('RES '+json.dumps(x),flush=True)
