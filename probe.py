import subprocess,json,re,gzip,sys,html
r=subprocess.run([sys.executable,'-X','faulthandler','epg.py'],capture_output=True,text=True,timeout=900); print(r.stdout[-3000:]); print(r.stderr[-3500:])
if r.returncode: sys.exit(1)
g=gzip.open('guide.xml.gz','rt',encoding='utf-8').read(); M=json.load(open('mapping.json')); cap=json.load(open('cap.json')); P={}
for c,a,b,x in re.findall(r'<programme channel="([^"]*)" start="(\d+) \+0000" stop="(\d+) \+0000">(.*?)</programme>',g):
    if c in cap and a<=cap[c]<b: P[c]=re.sub(r'<[^>]+>','¦',re.sub(r'<desc>.*','',x))
for c in cap: print('NEW '+json.dumps([c,M.get(c),html.unescape(P.get(c,''))[:110]],ensure_ascii=False))
r=subprocess.run([sys.executable,'epg.py','--quick'],capture_output=True,text=True,timeout=900); print('QUICK',r.stdout[-900:],r.stderr[-1500:])
M2=json.load(open('mapping.json')); print('QUICK same picks',sum(M.get(k)==v for k,v in M2.items()),'of',len(M2),M2.get('_full'))
g=gzip.open('guide.xml.gz','rt',encoding='utf-8').read(); import datetime; n=datetime.datetime.utcnow(); E={}
for c,a,b in re.findall(r'<programme channel="([^"]*)" start="(\d+) \+0000" stop="(\d+)',g):
    if c in M2: E.setdefault(c,[0,'']); E[c][0]|=a<=n.strftime('%Y%m%d%H%M%S')<b; E[c][1]=max(E[c][1],b)
print('NOTHING ON NOW',[(c,M2[c][0]) for c,v in E.items() if not v[0]][:40]); print('channels with guide',len(E))
import base64; b=base64.b64encode(gzip.compress(json.dumps(M).encode(),9)).decode(); [print('MAPB',b[i:i+4000]) for i in range(0,len(b),4000)]
