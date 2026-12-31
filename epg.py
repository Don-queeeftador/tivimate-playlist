"""Builds guide.xml.gz: one TV guide with only the channels in the playlist.
Full run (nightly): national guides + streaming-service guides, matched by channel id or name.
Channels still missing are looked up by collect.py in its own step, and a second --quick run adds what it found (collected.json).
Channels no guide covers get a short description, clearly marked as having no schedule.
Quick run (--quick, every few hours): refreshes only the streaming services, whose guides cover less time ahead."""
import collections,csv,datetime,gzip,html,io,json,os,re,sys,time,unicodedata,urllib.request,uuid
import usonly
from concurrent.futures import ThreadPoolExecutor
PL='TiviMate_Playlist.m3u'; OUT='guide.xml.gz'; MAP='mapping.json'; REP='EPG.md'
MJH='https://raw.githubusercontent.com/matthuisman/i.mjh.nz/master/'; SHARE='https://epgshare01.online/epgshare01/'
OLD='https://raw.githubusercontent.com/Don-queeeftador/tivimate-playlist/epg/'
AGENT={'User-Agent':'tivimate-playlist/1.0 (+https://github.com/Don-queeeftador/tivimate-playlist)'}
SERVICES={'PlutoTV':'ar br ca cl de dk es fr gb it mx no se us','SamsungTVPlus':'at au be ca ch de es fr gb ie in it kr nz us','Plex':'au ca es fr gb mx nz us','Roku':'all','DStv':'za','PBS':'all','MeTV':'epg'}
GROUPS={'01 Ivory Coast':'ci','02 Cameroon':'cm','03 Senegal':'sn','04 Ghana':'gh','05 Nigeria':'ng','06 South Africa':'za','07 Kenya':'ke','08 France':'fr','09 Belgium':'be','10 Switzerland':'ch'}
GROUPS.update({f'{k} | {n}':c for k in('14 Movies','15 Series') for n,c in(('France','fr'),('USA','us'),('UK','uk'),('Canada','ca'),('Spain','es'),('Italy','it'),('Mexico','mx'))})
WORLD={'Albania':'al','Argentina':'ar','Armenia':'am','Australia':'au','Austria':'at','Azerbaijan':'az','Belarus':'by','Bosnia and Herzegovina':'ba','Brazil':'br','Bulgaria':'bg','Canada':'ca','Chile':'cl','China':'cn','Costa Rica':'cr','Croatia':'hr','Cyprus':'cy','Czech Republic':'cz','Denmark':'dk','Egypt':'eg','Estonia':'ee','Finland':'fi','Georgia':'ge','Germany':'de','Greece':'gr','Hong Kong':'hk','Hungary':'hu','Iceland':'is','India':'in','Indonesia':'id','Iran':'ir','Iraq':'iq','Ireland':'ie','Israel':'il','Italy':'it','Italy (Free streaming)':'it','Japan':'jp','Latvia':'lv','Lebanon':'lb','Lithuania':'lt','Luxembourg':'lu','Malta':'mt','Mexico':'mx','Moldova':'md','Mongolia':'mn','Montenegro':'me','Netherlands':'nl','North Macedonia':'mk','Norway':'no','Peru':'pe','Poland':'pl','Portugal':'pt','Qatar':'qa','Romania':'ro','Russia':'ru','Saudi Arabia':'sa','Serbia':'rs','Slovakia':'sk','Slovenia':'si','South Korea':'kr','Spain':'es','Sweden':'se','Taiwan':'tw','Trinidad and Tobago':'tt','Turkey':'tr','UK':'uk','USA':'us','Ukraine':'ua','United Arab Emirates':'ae','Venezuela':'ve'}
AFRICAN='14 African Movies & Series'                       # its channels without an id come from free services, whose guides are filed under the US
# where else to look when a country's own guide has no match
NEAR={'us':['ca','uk'],'uk':['ie','us'],'ie':['uk'],'ca':['us','uk'],'au':['uk','us'],'nz':['au','uk'],'be':['fr','nl'],'ch':['fr','de','it'],'lu':['fr','de','be'],'mc':['fr'],'at':['de'],'de':['at','ch'],'fr':['be','ch'],'nl':['be'],
 'ci':['za','fr','ng','ke'],'cm':['za','ng','fr','ke'],'sn':['za','fr','ng'],'gh':['za','ng','ke'],'ng':['za','ke'],'ke':['za','ng'],'za':['ng','ke'],'tz':['ke','za'],'ug':['ke','za'],'cg':['fr','za'],'cd':['fr','za'],
 'ba':['hr','rs'],'me':['rs','ba'],'mk':['rs','al'],'xk':['al'],'si':['hr'],'rs':['ba','hr'],'hr':['ba','rs'],'md':['ro'],'by':['ua'],'sk':['cz'],'cz':['sk'],'qa':['ae','sa'],'ae':['sa'],'sa':['ae'],'eg':['ae','sa'],'lb':['ae','sa'],'iq':['ae','sa'],'kw':['ae','sa'],'jo':['ae','sa'],'ma':['ae','fr'],'tn':['ae','fr'],'dz':['ae','fr'],
 'mx':['us','cl','co'],'ar':['uy','cl'],'uy':['ar'],'cl':['ar','pe'],'co':['mx','pe'],'pe':['cl','co'],'ve':['co'],'ec':['co','pe'],'do':['pr','us'],'pr':['us','do'],'cr':['pa','mx'],'es':['pt'],'pt':['es','br'],'br':['pt'],'dk':['se','no'],'se':['dk','no','fi'],'no':['se','dk'],'fi':['se'],'ee':['lv','lt'],'lv':['lt','ee'],'lt':['lv'],'my':['sg','id'],'sg':['my'],'tw':['hk'],'cn':['hk'],'pk':['in','uk'],'bd':['in'],'lk':['in'],'np':['in']}
SAME={'gb':'uk'}
# regional versions: words at the end of a name, and the countries whose guide has that version
REGION={'romania':['ro'],'hungary':['hu'],'adria':['hr','rs','ba'],'poland':['pl'],'czechia':['cz'],'czech republic':['cz'],'slovakia':['sk'],'bulgaria':['bg'],'germany':['de'],'france':['fr'],'uk':['uk'],'usa':['us'],'us':['us'],'spain':['es'],'italy':['it'],'portugal':['pt'],'turkey':['tr'],'greece':['gr'],'netherlands':['nl'],'russia':['ru'],'ukraine':['ua'],'india':['in'],'asia':['sg','my','id','hk'],
 'latin america':['mx','cl','co','ar','pe','sv'],'latin america south':['ar','cl','uy'],'latin america north':['mx','co'],'latin america colombia':['co'],'latin america mexico':['mx'],'colombia':['co'],'mexico':['mx'],'argentina':['ar'],'chile':['cl'],'peru':['pe'],'brazil':['br'],'africa':['za','ng','ke'],'middle east':['ae','qa'],'mena':['ae','qa'],'arabia':['ae','sa'],'panregional':['mx','cl','co'],'europe':['uk','de']}
def grab(u,tries=3):
    for n in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers=AGENT),timeout=180) as r: return r.read()
        except Exception as x:
            err=x; time.sleep(5*(n+1))
    raise err
def flat(s):
    s=unicodedata.normalize('NFKD',s); return ''.join(c for c in s if not unicodedata.combining(c)).casefold()
def nkey(s):
    s=flat(html.unescape(s)); s=re.sub(r'\s+- backup \d+','',s); s=re.sub(r'\[[^\]]*\]|\([^)]*\)','',s); s=re.sub(r'\s+[–-]\s+pluto tv$','',s.strip()); s=s.replace('&',' and ').replace('+',' plus ')
    s=re.sub(r'\b(hd|fhd|uhd|4k|8k|sd|hevc|1080p|720p|576p|raw|backup)\b','',s); return re.sub(r'[\W_]+','',s)
def ikey(s):
    s=s.partition('@')[0]; b,_,c=s.rpartition('.')
    if b and re.fullmatch(r'[A-Za-z]{2,3}\d?',c): s=b
    s=flat(s).replace('&','and').replace('+','plus'); s=re.sub(r'\b(hd|fhd|uhd|sd)\b','',re.sub(r'[._]',' ',s)); return re.sub(r'[\W_]+','',s)
def loose(k):
    """Other ways the same name gets written."""
    o=[]
    for a in ('tv','channel','television','network'):
        if k.endswith(a) and len(k)-len(a)>=4: o.append(k[:-len(a)])
        if k.startswith(a) and len(k)-len(a)>=4: o.append(k[len(a):])
    if len(k)>=4: o+=[k+'tv',k+'channel','tv'+k,'the'+k]
    if k.startswith('the') and len(k)>=7: o.append(k[3:])
    return o
def regional(name,tid):
    """(countries, keys) if the name ends with a region, e.g. 'AXN Latin America South'."""
    n=flat(re.sub(r'\s*(\[[^\]]*\]|\(\d+[pi]\)|- backup \d+)','',name)).strip()
    m=re.match(r'^(.*?)\s*\((.+)\)$',n)
    for a,b in ([(m[1],m[2])] if m else [])+[(n[:-len(w)].strip(),w) for w in sorted(REGION,key=len,reverse=True) if n.endswith(' '+w)]:
        if b in REGION and len(nkey(a))>=2: return REGION[b],[nkey(a)]
    m=re.match(r'^(.{2,}?)LatinAmerica',tid)
    return (REGION['latin america'],[ikey(m[1]+'.xx')]) if m else ([],[])
def service(u):
    m=re.search(r'jmp2\.uk/plu-([0-9a-f]{24})|pluto\.tv/.*?/channel/([0-9a-f]{24})',u)
    if m: return 'PlutoTV',m[1] or m[2]
    m=re.search(r'jmp2\.uk/stvp-([A-Za-z0-9]+)',u)
    if m: return 'SamsungTVPlus',m[1]
PREFIX={'pluto':'PlutoTV','samsung':'SamsungTVPlus','roku':'Roku','tubi':'Tubi'}      # an id like samsung.US300003S3 names the guide to use
def playlist():
    L=open(PL,encoding='utf-8').read().split('\n'); R=[]
    for i in range(1,len(L)-1,2):
        a,u=L[i],L[i+1]; tid=re.search(r'tvg-id="([^"]*)"',a)[1]; tid=tid if re.fullmatch(r'[\w.\-+&]+',tid) else ''; g=re.search(r'group-title="([^"]*)"',a)[1]; n=a[a.rindex('",')+2:]
        gc=GROUPS.get(g) or WORLD.get(g.replace('World | ','')) or ('us' if g==AFRICAN and not tid else None); s=service(u); m=re.search(r'\.([a-z]{2})$',tid); cc=m[1] if m and not tid.startswith(('pluto.','samsung.','info.')) else None
        if s: tid={'PlutoTV':'pluto','SamsungTVPlus':'samsung'}[s[0]]+'.'+s[1]
        elif tid.partition('.')[0] in PREFIX: a,_,b=tid.partition('.'); s=(PREFIX[a],b); cc='us'
        elif not tid: tid='name.'+(nkey(n) or 'x')+'.'+(gc or 'xx')
        cc=SAME.get(cc or gc,cc or gc)
        R.append(dict(i=i,id=tid,name=n,group=g,url=u,cc=cc,gc=SAME.get(gc,gc),svc=s))
    return L,R
CH=re.compile(r'<channel\b[^>]*?\bid="([^"]*)"[^>]*>(.*?)</channel>',re.S); DN=re.compile(r'<display-name[^>]*>([^<]*)</display-name>')
PR=re.compile(r'<programme\b([^>]*)>(.*?)</programme>',re.S)
def text(data):
    if data[:2]==b'\x1f\x8b': data=gzip.decompress(data)
    t=data.decode('utf-8','replace'); return tubi(t) if t[:1]=='{' else t
def tubi(t):
    """Tubi's own guide, rewritten in the format the other guides use."""
    X=[]; h=lambda s:html.escape(str(s or ''),quote=False); d=lambda s:re.sub(r'\D','',s[:19])
    for r in json.loads(t).get('rows',[]):
        c=r['content_id']; X.append(f'<channel id="{c}"><display-name>{h(r.get("title"))}</display-name></channel>')
        for p in r.get('programs') or []:
            if p.get('start_time') and p.get('end_time'): X.append(f'<programme channel="{c}" start="{d(p["start_time"])} +0000" stop="{d(p["end_time"])} +0000"><title>{h(p.get("title"))}</title><sub-title>{h(p.get("episode_title"))}</sub-title><desc>{h(p.get("description"))}</desc></programme>')
    return '\n'.join(X)
def when(s):
    m=re.match(r'(\d{12})(\d\d)?\s*([+-]\d{4})?',s); t=datetime.datetime.strptime(m[1],'%Y%m%d%H%M')
    if m[3]: t-=datetime.timedelta(minutes=(int(m[3][1:3])*60+int(m[3][3:]))*(1 if m[3][0]=='+' else -1))
    return t
def programmes(t,want,lo,hi):
    """{source channel: [xml lines]} for the wanted channels, trimmed to what a TV app shows."""
    out=collections.defaultdict(dict)
    for m in PR.finditer(t):
        c=re.search(r'\bchannel="([^"]*)"',m[1])
        if not c or c[1] not in want: continue
        a=re.search(r'\bstart="([^"]*)"',m[1]); z=re.search(r'\bstop="([^"]*)"',m[1])
        try: s=when(a[1]); e=when(z[1]) if z else s+datetime.timedelta(hours=1)
        except Exception: continue
        if e<lo or s>hi or e<=s: continue
        b=m[2]; ti=re.search(r'<title[^>]*>(.*?)</title>',b,re.S)
        if not ti or not ti[1].strip(): continue
        x=f'<title>{ti[1].strip()}</title>'
        su=re.search(r'<sub-title[^>]*>(.*?)</sub-title>',b,re.S)
        if su and su[1].strip(): x+=f'<sub-title>{cut(su[1],90)}</sub-title>'
        d=re.search(r'<desc[^>]*>(.*?)</desc>',b,re.S)
        if d and d[1].strip(): x+=f'<desc>{cut(d[1],220)}</desc>'
        out[c[1]][s]=f'start="{s:%Y%m%d%H%M%S} +0000" stop="{e:%Y%m%d%H%M%S} +0000">{x}</programme>'
    return out
def cut(s,n):
    s=re.sub(r'\s+',' ',html.unescape(s)).strip(); s=s if len(s)<=n else s[:n].rsplit(' ',1)[0]+'…'; return html.escape(s,quote=False)
def describe(rest,lo,hi):
    """Channels with no schedule: say what the channel is, in long blocks, and say there is no schedule."""
    db='https://raw.githubusercontent.com/iptv-org/database/master/data/'; rows=lambda n:csv.DictReader(io.StringIO(grab(db+n).decode()))
    C={r['id'].casefold():r for r in rows('channels.csv')}; land={r['code']:r['name'] for r in rows('countries.csv')}; kind={r['id']:r['name'] for r in rows('categories.csv')}; the={'United Kingdom','United States','Netherlands','United Arab Emirates'}
    out={}; t=lo.replace(minute=0,second=0,microsecond=0); t-=datetime.timedelta(hours=t.hour%6); T=[t+datetime.timedelta(hours=6*n) for n in range(int((hi-t).total_seconds()//21600)+1)]
    for r in rest:
        c=C.get(r['id'].casefold(),{}); ks=[kind[k].replace('Movies','Movie') for k in (c.get('categories') or '').split(';') if k in kind and k!='general']; g=re.sub(r'^\d+ ','',r['group'])
        if not ks and r['group'][:2]>='11' and r['group'][0].isdigit(): ks=[re.sub(r' \(.*','',g)]
        w=land.get(c.get('country','')) or land.get({'uk':'GB'}.get(r['gc'],(r['gc'] or '').upper())) or ''; w='' if r['group']==AFRICAN and r['id'].startswith('name.') else 'the '+w if w in the else w
        ti=f"{' / '.join(ks[:2]) or 'TV'} channel"+(f' from {w}' if w else ''); d=[usonly.about()[r['id']]] if usonly.about().get(r['id']) else []; d.append('No programme schedule is available for this channel.')
        if c.get('network'): d.append('Network: '+c['network'].split(';')[0].rstrip('.')+'.')
        elif c.get('owners'): d.append('Owner: '+c['owners'].split(';')[0].rstrip('.')+'.')
        if c.get('website'): d.append('Website: '+re.sub(r'^https?://(www\.)?|/$','',c['website']))
        x=f"<title>{html.escape(ti,quote=False)}</title><desc>{html.escape(' '.join(d),quote=False)}</desc>"
        out[r['id']]=[f'start="{a:%Y%m%d%H%M%S} +0000" stop="{a+datetime.timedelta(hours=6):%Y%m%d%H%M%S} +0000">{x}</programme>' for a in T]
    return out
def main():
    quick='--quick' in sys.argv; t0=time.time(); now=datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None); lo,hi=now-datetime.timedelta(hours=3),now+datetime.timedelta(hours=60)
    L,R=playlist(); files={}; ids={}                                  # files: name -> (country, url, kind)
    for s,cs in SERVICES.items():
        for c in cs.split(): files[f'{s}/{c}']=({'all':'us','epg':'us'}.get(c,SAME.get(c,c)),f'{MJH}{s}/{c}.xml.gz','svc')
    files['Tubi/us']=('us','https://epg-cdn.production-public.tubi.io/content/epg/programming?platform=web&device_id='+str(uuid.uuid4())+'&lookahead=2&content_id='+'%2C'.join(usonly.tubi()),'svc')
    last=lambda n:open(n,'rb').read() if quick and os.path.exists(n) else grab(OLD+n)     # the guide as it was before this run
    if quick:
        old=json.loads(last(MAP)); prev=text(last(OUT)); use={r['id'] for r in R}; pick={k:tuple(v) for k,v in old.items() if k in use}
        files={f:v for f,v in files.items() if any(p[0]==f for p in pick.values())}
    else:
        need={c for r in R for c in [r['cc'],r['gc'],*NEAR.get(r['cc'],[])] if c}; names=sorted(set(re.findall(r'epg_ripper_[A-Za-z0-9_.\-]+?\.xml\.gz',grab(SHARE).decode())))
        for n in names:
            m=re.fullmatch(r'epg_ripper_([A-Z]{2})\d+\.xml\.gz',n)
            if m and SAME.get(m[1].lower(),m[1].lower()) in need: files[n]=(SAME.get(m[1].lower(),m[1].lower()),SHARE+n,'nat')
        for n,c in (('US_SPORTS1','us'),('ALJAZEERA1','qa'),('BEIN1','qa'),('DISTROTV1','us'),('WHALETVPLUS1','us'),('RAKUTEN1','uk'),('ASIANTELEVISION1','in'),('TBNPLUS1','us'),('SPORTKLUB1','rs'),('DELUXEMUSIC1','de')):
            n=f'epg_ripper_{n}.xml.gz'
            if n in names: files[n]=(c,SHARE+n,'svc')
        for c in 'RU CN TW IN PH HK ID MY JP BR AU DE'.split():
            if c.lower() in need: files['epgpw/'+c]=(c.lower(),f'https://epg.pw/xmltv/epg_{c}.xml.gz','zpw')
        for n,u in (('kanya_ke','https://epg.kanya.io/ke/guide.xml.gz'),('atlas','https://broadcastatlas.com/guide.xml.gz')): files['made/'+n]=('*',u,'zid')
    failed=[]
    def load(f):
        try: open('/tmp/epg_'+re.sub(r'\W','_',f),'wb').write(grab(files[f][1])); return f,None
        except Exception as x: return f,str(x)
    with ThreadPoolExecutor(6) as p:
        for f,x in p.map(load,list(files)):
            if x: failed.append(f'{f}: {x}'); files.pop(f)
    read=lambda f:text(open('/tmp/epg_'+re.sub(r'\W','_',f),'rb').read())
    if not quick:
        byid=collections.defaultdict(dict); byname=collections.defaultdict(dict); direct={}; dump=[]; filled=set()
        for f,(c,u,k) in sorted(files.items(),key=lambda x:({'nat':0,'svc':1,'zid':2,'zpw':3}[x[1][2]],x[0])):       # national guides win over services
            t=read(f); has=collections.Counter(re.findall(r'<programme\b[^>]*?\bchannel="([^"]*)"',t))
            for i,b in CH.findall(t):
                if not has[i]: continue
                ns=[html.unescape(x).strip() for x in DN.findall(b)]; dump.append(f'{f}\t{c}\t{i}\t{" | ".join(ns)}'); v=(f,i)
                if k=='zid': byid['*'].setdefault(html.unescape(i).split('@')[0].casefold(),v); continue
                if k=='svc' and '/' in f: direct.setdefault((f.split('/')[0],i),v)
                if f=='Tubi/us': continue                              # used by number only, not by name
                else: byid[c].setdefault(ikey(html.unescape(i)),v)
                for n in ns[:3]:
                    q=nkey(n)
                    if q: byname[c].setdefault(q,v)
        pick={}; how=collections.Counter(); miss=[]
        for r in R:
            if r['id'] in pick: r['how']='same'; continue
            v=direct.get(r['svc']) if r['svc'] else None; w='exact' if v else None
            if not v and not r['id'].startswith('info.'):
                raw='' if r['id'].startswith(('name.','pluto.','samsung.','roku.','tubi.')) else r['id']; ks=[k for k in dict.fromkeys([ikey(raw) if raw else '',nkey(r['name'])]) if k]
                own=[c for c in dict.fromkeys([r['cc'],r['gc']]) if c]; near=[c for c in dict.fromkeys(x for c in own for x in NEAR.get(c,[])) if c not in own]
                for cs,strict in ((own,0),(near,1)):
                    for c in cs:
                        for k in ks:
                            if strict and len(k)<5: continue
                            v=v or byid[c].get(k) or byname[c].get(k)
                    if v: w='own country' if not strict else 'nearby country'; break
                    for c in cs:
                        for k in ks:
                            if len(k)<4 or strict and len(k)<6: continue
                            for a in loose(k): v=v or byid[c].get(a) or byname[c].get(a)
                    if v: w='similar name'; break
            if not v and not r['id'].startswith('info.'):
                cs,ks=regional(r['name'],r['id'])
                for c in cs:
                    for k in ks:
                        for a in [k,*loose(k)]: v=v or byid[c].get(a) or byname[c].get(a)
                w='regional version'
            if not v: v=byid['*'].get(r['id'].casefold()); w='ready-made guide'
            if v: pick[r['id']]=v; how[w]+=1; r['how']=w
            else: miss.append(r)
        open('/tmp/sources.tsv','w',encoding='utf-8').write('\n'.join(dump))
        print('matched ids',len(pick),dict(how),'unmatched',len(miss),'sources',len(files),f'{time.time()-t0:.0f}s',flush=True)
    byfile=collections.defaultdict(lambda:collections.defaultdict(list))
    for k,(f,i) in pick.items(): byfile[f][i].append(k)
    prog={}
    for f in files:
        if f in byfile:
            for i,p in programmes(read(f),byfile[f],lo,hi).items():
                for k in byfile[f][i]: prog[k]=[p[s] for s in sorted(p)]
    if quick:                                                          # keep last night's national guides, and any service that failed
        want={k for k in pick if k not in prog}
        for i,p in programmes(prev,want,lo,hi).items(): prog[html.unescape(i)]=[p[s] for s in sorted(p)]
    prog={k:v for k,v in prog.items() if v}; name={}
    for r in R: name.setdefault(r['id'],re.sub(r'\s*(\([^)]*\d+[pi]\)|\[[^\]]*\]|- backup \d+)','',r['name']).strip())
    ready=set(prog)-{k for k in prog if pick.get(k,('',))[0].startswith('site:')}
    if not quick:
        rest=[r for r in {r['id']:r for r in R}.values() if r['id'] not in prog]
        json.dump([{k:r[k] for k in('id','name','group','cc','gc')} for r in rest],open('missing.json','w'))
        try:                                                           # until tonight's lookup is done, keep what the last one found
            old=json.loads(last(MAP)); want={r['id'] for r in rest if old.get(r['id'],[''])[0].startswith('site:')}
            for i,p in (programmes(text(last(OUT)),want,lo,hi).items() if want else ()): k=html.unescape(i); prog[k]=[p[x] for x in sorted(p)]; pick[k]=tuple(old[k])
        except Exception as x: print('no earlier guide to reuse:',type(x).__name__,x)
    found=0
    if os.path.exists('collected.json'):
        ids={r['id'] for r in R}
        for k,(site,p) in json.load(open('collected.json')).items():
            if k in ids and k not in ready and p: prog[k]=p; pick[k]=('site:'+site,k); found+=1
        print('added from collect.py:',found)
    have=sum(r['id'] in prog for r in R)
    try: info=describe([r for r in {r['id']:r for r in R}.values() if r['id'] not in prog],lo,hi)
    except Exception as x: info={}; print('no channel info:',type(x).__name__,x)
    if have<300: sys.exit(f'Only {have} channels got a guide, so the old guide stays')
    X=['<?xml version="1.0" encoding="UTF-8"?>','<tv generator-info-name="tivimate-playlist">']
    X+=[f'<channel id="{html.escape(k)}"><display-name>{html.escape(name.get(k,k),quote=False)}</display-name></channel>' for k in sorted([*prog,*info])]
    X+=[f'<programme channel="{html.escape(k)}" {p}' for d in (prog,info) for k in sorted(d) for p in d[k]]+['</tv>']
    open(OUT,'wb').write(gzip.compress('\n'.join(X).encode(),9,mtime=0)); json.dump({k:pick[k] for k in sorted(prog)},open(MAP,'w'))
    for r in R: L[r['i']]=re.sub(r'tvg-id="[^"]*"',lambda m:f'tvg-id="{r["id"]}"',L[r['i']],count=1)
    s='\n'.join(L)
    if s!=open(PL,encoding='utf-8').read(): open(PL,'w',encoding='utf-8',newline='\n').write(s)
    print(f'{have} of {len(R)} channels have a guide, {len(X)} lines, {os.path.getsize(OUT)/1e6:.1f} MB, {time.time()-t0:.0f}s; failed: {failed}')
    if not quick or found:
        G=collections.Counter(r['group'] for r in R); H=collections.Counter(r['group'] for r in R if r['id'] in prog)
        M=[f'# TV guide, {now:%Y-%m-%d %H:%M} UTC','',f'**{have} of {len(R)} channels have a TV guide.** The rest have no schedule in any of the free guides checked, so they show a short channel description instead.','','| Group | With guide | Without |','|---|---|---|']+[f'| {g.replace("|","/")} | {H[g]} | {G[g]-H[g]} |' for g in sorted(G)]
        M+=['','## Channels without a guide','']
        for g in sorted(G):
            b=[r['name'] for r in R if r['group']==g and r['id'] not in prog]
            if b: M+=[f'**{g}:** '+'; '.join(b),'']
        open(REP,'w',encoding='utf-8').write('\n'.join(M)+'\n')
if __name__=='__main__': main()
