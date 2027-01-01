import json,re,gzip,html,io,base64,random,subprocess,datetime,os,threading,urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw,ImageFont
import checker
subprocess.run('git init -q /tmp/m; cd /tmp/m; git fetch -q --depth 1 https://github.com/Don-queeeftador/tivimate-playlist.git main && git show FETCH_HEAD:TiviMate_Playlist.m3u > pl.m3u',shell=True,check=True)
import shutil,sys; shutil.copy('/tmp/m/pl.m3u','TiviMate_Playlist.m3u'); r=subprocess.run([sys.executable,'epg.py'],capture_output=True,text=True); print('BUILD',r.stdout[-700:],r.stderr[-800:])
L=open('TiviMate_Playlist.m3u',encoding='utf-8').read().split('\n'); M=json.load(open('mapping.json')); g=gzip.open('guide.xml.gz','rt',encoding='utf-8').read(); P={}
for c,a,b,x in re.findall(r'<programme channel="([^"]*)" start="(\d+) \+0000" stop="(\d+) \+0000">(.*?)</programme>',g): P.setdefault(html.unescape(c),[]).append((a,b,html.unescape(' / '.join(re.findall(r'<(?:title|sub-title)>(.*?)</',x)))))
R=[]
for i in range(1,len(L)-1,2):
    t=re.search(r'tvg-id="([^"]*)"',L[i])[1]; u,_,o=L[i+1].partition('|'); gr=re.search(r'group-title="([^"]*)"',L[i])[1]
    R.append(dict(id=t,n=L[i].rpartition('",')[2].split(' (')[0],u=u,ua=(re.search(r'User-Agent=([^&]*)',o) or [0,''])[1],ref=(re.search(r'Referer=([^&]*)',o) or [0,''])[1],g=gr))
dis={'UniversalCrime.us','BBCDrama.uk','MyTimeMovieNetworkEast.us','ACCDigitalNetwork.us','TheAsylum.us','HellsKitchen.us','Columbo.us'}; skip=('16 News','12 Music','20 Weather','19 Business'); random.seed(21)
A=[r for r in R if r['id'] in M and (r['id'] in dis or r['id'].split('__')[0] in dis)]; rest=[r for r in R if r['id'] in M and r not in A and not r['g'].startswith(skip) and 'jmp2.uk' not in r['u'] and not r['id'].startswith('tubi.')]
A+=random.sample(rest,90-len(A)); print('CHECKING',len(A),'of',len(rest)+len(A))
def shot(r):
    c=['timeout','-k','2','40','ffmpeg','-v','error','-user_agent',r['ua'] or checker.UA]+(['-headers',f"Referer: {r['ref']}\r\n"] if r['ref'] else [])+['-allowed_segment_extensions','ALL','-i',r['u'],'-frames:v','1','-vf','scale=256:144','-f','image2pipe','-c:v','png','-']
    try: r['pic']=Image.open(io.BytesIO(subprocess.run(c,capture_output=True,timeout=50,stdin=subprocess.DEVNULL).stdout)).convert('RGB')
    except Exception: r['pic']=None
    t=datetime.datetime.utcnow().strftime('%Y%m%d%H%M%S'); r['now']=next((x for a,b,x in P.get(r['id'],[]) if a<=t<b),'(nothing)'); return r
with ThreadPoolExecutor(24) as p: A=[r for r in p.map(shot,A) if r['pic']]
f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',11); W=7
for s in range(0,len(A),42):
    Q=A[s:s+42]; im=Image.new('RGB',(W*260,(len(Q)+W-1)//W*188),'white'); d=ImageDraw.Draw(im)
    for k,r in enumerate(Q):
        x,y=k%W*260,k//W*188; im.paste(r['pic'],(x+2,y+2)); d.text((x+3,y+147),f"{s+k} {r['n'][:34]}",fill='blue',font=f); d.text((x+3,y+160),r['now'][:40],fill='black',font=f); d.text((x+3,y+172),r['now'][40:80],fill='black',font=f)
    b=io.BytesIO(); im.save(b,'JPEG',quality=70); z=base64.b64encode(b.getvalue()).decode(); [print(f'SHEET{s//42}:{z[i:i+8000]}') for i in range(0,len(z),8000)]
for k,r in enumerate(A): print('ROW',k,r['n'],'|',M[r['id']][0],'|',r['now'][:110])
import sys; sys.stdout.flush(); os._exit(0)
