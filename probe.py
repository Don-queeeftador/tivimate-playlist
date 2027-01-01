import subprocess,json,re,gzip,sys,html
r=subprocess.run([sys.executable,'-X','faulthandler','epg.py'],capture_output=True,text=True,timeout=900); print(r.stdout[-3000:]); print(r.stderr[-3500:])
if r.returncode: sys.exit(1)
g=gzip.open('guide.xml.gz','rt',encoding='utf-8').read(); M=json.load(open('mapping.json')); cap=json.load(open('cap.json')); P={}
for c,a,b,x in re.findall(r'<programme channel="([^"]*)" start="(\d+) \+0000" stop="(\d+) \+0000">(.*?)</programme>',g):
    if c in cap and a<=cap[c]<b: P[c]=re.sub(r'<[^>]+>','¦',re.sub(r'<desc>.*','',x))
for c in cap: print('NEW '+json.dumps([c,M.get(c),html.unescape(P.get(c,''))[:110]],ensure_ascii=False))
import base64; b=base64.b64encode(gzip.compress(json.dumps(M).encode(),9)).decode(); [print('MAPB',b[i:i+4000]) for i in range(0,len(b),4000)]
