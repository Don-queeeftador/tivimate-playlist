"""Weekly job: build Movies.m3u, full-length movies that are free to watch legally, each one tested.
A film is used only if one of these is true:
  - it is old enough to be US public domain (published more than 95 years ago)
  - Wikimedia Commons has checked and hosts it as free (matched by IMDb number, or by title and year)
  - it is on Wikipedia's list of US public domain films (public_domain_films.txt)
Upload labels on the Internet Archive are not trusted on their own, because anyone can set them."""
import collections,datetime,io,json,os,re,sys,tarfile,threading,time,unicodedata,urllib.request
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import unquote,quote,urlencode
import checker
RAW='https://raw.githubusercontent.com/'; OUT='Movies.m3u'; REP='MOVIES.md'
AGENT={'User-Agent':'tivimate-playlist/1.0 (+https://github.com/Don-queeeftador/tivimate-playlist)'}
OLD=datetime.date.today().year-95            # published before this year = public domain in the US
P='22 Free Movies | '
NAMES={'C':P+'Comedy','N':P+'Crime and Noir','H':P+'Horror and Sci-Fi','W':P+'Westerns','D':P+'Drama and Classics','S':P+'Silent Era','F':P+'World Cinema','X':P+'Documentaries'}
SKIP=re.compile(r'debbie does|deep throat|syphilis|concentration camp|\bshorts\b|compilation|collection|\bsilents\b|trailer|episode|newsreel|home movie|in color!|\bAI enh|\bpart\s*-?\s*\d|\bvol\b|cartoon|\bserial\b|chapter|\breel \d|double feature|commentary|footage|apollo \d|press conference|activities|training|paywall|influenza|madness of china|\bmission\b|journeys of apollo',re.I)
POOR=re.compile(r'coloriz|colou?red|\bAI\b|subtit|legendado|espa[nñ]ol|spanish|intert[ií]tulos|dubbed|doblad|italiano|sub ita|deutsch|portugu|remix|edit\b|cam\b|widescreen crop',re.I)
RIP=re.compile(r'criterion|blu.?-?ray|\bdts\b|x.?26[45]|h.?265|hevc|remux|2160p|\brip\b|bd.?rip|web.?dl|\[P&M\]|yify|\byts\b',re.I)   # copies of commercial discs
def grab(u):
    with urllib.request.urlopen(urllib.request.Request(u,headers=AGENT),timeout=90) as r: return r.read()
def nt(t):
    t=unicodedata.normalize('NFKD',t); t=''.join(c for c in t if not unicodedata.combining(c)).casefold().replace('&',' and ')
    if re.search(r'.{3,}\b(18|19|20)\d\d\b',t): t=re.sub(r'[\(\[]?\b(18|19|20)\d\d\b[\)\]]?.*$','',t)
    t=re.sub(r"['’`.]",'',t); t=re.sub(r'[\W_]+',' ',t).strip(); t=re.sub(r'^(the|a|an) ','',t); return re.sub(r' (the|a|an)$','',t).strip()
def yr(t,y):
    m=re.findall(r'\b(1[89]\d\d|20[0-2]\d)\b',t); return int(m[0]) if m else int(y or 0)
def latin(t):
    a=[c for c in t if c.isalpha()]; return bool(a) and sum(c<'\u0250' for c in a)>=0.8*len(a)
def tidy(t):
    t=re.sub(r'(?<=[a-z])(?=(?:18|19|20)\d\d\b)',' ',t)
    t=re.sub(r'[★☆½]+.*$','',t); t=re.sub(r'\[[^\]]*\]','',t)
    m=re.match(r'^\W*((?:18|19|20)\d\d)\W+(.{3,})$',t)                       # "1941 Title" -> "Title"
    if m: t=m[2]
    t=re.sub(r'(?<=.{3})[\s,.\-_]*[\(\[]?\b(18|19|20)\d\d\b.*$','',t)      # cut at the year
    t=re.sub(r'\((?:[^)]*(?:cropped|high-res|hd|full|sound version|silent|film|dvd|original|restored)[^)]*)\)','',t,flags=re.I)
    t=re.sub(r'\b(full movie|dvd mkv|dvdrip|bluray|blu-ray|hd|1080p|720p|480p|restored|colorized|high quality print|mpeg|mp4)\b.*$','',t,flags=re.I)
    t=re.sub(r'\s*\([^)]*$','',t); t=re.sub(r'\s*\([^)]*(?:version|minutes|parts?)\b[^)]*\)','',t,flags=re.I)
    if ' - ' in t:                                            # "Original - English title" / "Title - director - notes"
        ps=[p.strip() for p in t.split(' - ') if len(p.strip())>2]; lat=[p for p in ps if re.search('[A-Za-z]',p)]
        if ps: t=lat[0] if lat and not lat[0]==ps[0] else ps[0]
    if ' ' not in t.strip() and re.search(r'[a-z][A-Z]',t): t=re.sub(r'(?<=[a-z])(?=[A-Z])',' ',t.strip())
    t=re.sub(r'\s+by [A-Z][\w.]+(?: [A-Z][\w.\-]+){1,3}$','',t); t=t.replace('_',' ')
    t=re.sub(r'\s+',' ',t).strip(' "\'“”.,-–|:~(')
    m=re.match(r'^(.*), (The|A|An)$',t); t=f'{m[2]} {m[1]}' if m else t
    m=re.match(r'^Why We Fight\b(?:\W*\d[ab]?\b)?\W*(?:The )?(.+)$',t,re.I)
    if m: t='Why We Fight: '+re.sub(r'^Nazi Strike','Nazis Strike',re.sub(r'^Battle Of',r'Battle of',m[1].replace(' And ',' and ')))
    if t.isupper() or t.islower(): t=re.sub(r"(?<=['’])S\b",'s',t.title())
    return t
def sources():
    st={}
    with tarfile.open(fileobj=io.BytesIO(grab(RAW+'biskyt/legalFreeIPTVplaylist/state/state.tar.gz'))) as z:
        for n in ('wikidata.json','health.json','snapshots/wikimedia-commons.json','snapshots/internet-archive-movies.json','snapshots/curated.json'): st[n.split('/')[-1]]=json.load(z.extractfile('state/'+n))
    return st,grab(RAW+'nexonic-technologies/nexonic-iptv/HEAD/playlists/vod/movies.m3u').decode()
def build(st,nex):
    W,I=st['wikidata.json']['commons']['rows'],st['wikidata.json']['ia']['rows']; H=st['health.json']
    films=[]; byimdb={}; bynt=collections.defaultdict(list)
    def film(title,year,genre=None,imdb=None,poster=None,lang=None):
        k=nt(title); f=byimdb.get(imdb) if imdb else None
        if not f: f=next((x for x in bynt[k] if (not year or not x['year'] or abs(x['year']-year)<=1) and not(imdb and x['imdb'] and imdb!=x['imdb'])),None)
        if not f: f=dict(title=title,year=year,genre=None,imdb=None,poster=None,copies=[],votes=collections.Counter()); films.append(f)
        if f not in bynt[k]: bynt[k].append(f)
        f['year']=f['year'] or year; f['genre']=f['genre'] or genre; f['poster']=f['poster'] or poster
        if imdb: f['imdb']=f['imdb'] or imdb; byimdb.setdefault(imdb,f)
        return f
    for l in open('public_domain_films.txt',encoding='utf-8'):
        if l[0]!='#' and l.strip(): t,y,g=l.strip().split('|'); film(t,int(y),g)
    for e in st['wikimedia-commons.json']['entries']:
        if (e['duration'] or 0)<2400 or SKIP.search(e['title']) or 'QS:' in e['title']: continue
        r=W.get(unquote(e['page'].split('/File:')[-1]).replace(' ','_')) or {}; y=yr(e['title'],e['year']); y=y if y<1980 else 0
        t=tidy(e['title']); doc=e['group'].startswith('Doc'); im=str(e['imdb'] or r.get('imdb') or '')
        if len(t)<2 or not latin(t) or not im.startswith('tt') and (doc or not y or not t.isascii() and y>1950): continue   # not clearly a film
        foreign=not t.isascii() or (e['countries'] and not {'US','GB'}&set(e['countries'])) or ' - ' in t
        f=film(t,y,'X' if doc else None,(e['imdb'] or r.get('imdb')) if str(e['imdb'] or r.get('imdb') or '').startswith('tt') else None,r.get('poster') or e['logo'])
        f['foreign']=f.get('foreign') or foreign
        f['land']=f.get('land') or e['countries']
        h=H.get(e['url'],{}); low='.240p.' in e['url']
        if h.get('ok') and not h.get('fails'): f['copies'].append(dict(url=e['url'],score=-60-40*low-10*bool(POOR.search(e['title'])),kind='webm',low=low))
    cand=[(e['page'].split('/')[-1],e['title'],e['year'],e['duration'] or 0,e['url'],e['group']) for e in st['internet-archive-movies.json']['entries']]
    L=nex.split('\n')
    for a,b in zip(L,L[1:]):
        if a.startswith('#EXTINF'):
            d=dict(re.findall(r'([\w-]+)="([^"]*)"',a)); cand.append((d['x-source'].split('/')[-1],d['tvg-name'],d.get('x-year'),int(re.match(r'#EXTINF:(-?\d+)',a)[1]),b.strip(),d['group-title']))
    seen=set(); why=collections.Counter()
    for i,t,y,s,u,g in cand:
        if i in seen or not 2400<=s<=5*3600 or SKIP.search(t) or RIP.search(f'{i} {t} {unquote(u)}'): continue
        seen.add(i); r=I.get(i) or {}; im=r.get('imdb') if str(r.get('imdb') or '').startswith('tt') else None; y=yr(t,y); f=byimdb.get(im) if im else None
        if not f: f=next((x for x in bynt.get(nt(t),[]) if y and x['year'] and abs(x['year']-y)<=1 and not(im and x['imdb'] and im!=x['imdb'])),None)
        if f:
            why['matched']+=1
            if not f['year'] and 1894<y<1980: f['year']=y
        elif 1894<y<OLD:
            c=tidy(t)
            if len(c)<2 or not latin(c) or (' ' not in c and len(c)>14): continue
            f=film(c,y,None,im,r.get('poster')); why['old']+=1
        else: continue
        G=g.lower(); k='W' if 'western' in G else 'C' if 'comedy' in G else 'H' if 'horror' in G or 'sci' in G else 'N' if 'noir' in G or 'crime' in G or 'mystery' in G else 'X' if 'documentar' in G else None
        if k: f['votes'][k]+=1
        f['poster']=f['poster'] or r.get('poster')
        f['copies'].append(dict(url=u,score=20*(im is not None)-30*bool(POOR.search(t))-5*bool(re.search(r'\[|★|GB\)|MKV',t)),kind='mp4',low=False,img='https://archive.org/services/img/'+quote(i)))
    for i,r in I.items():                                # more Archive copies of the same films, file looked up later
        f=byimdb.get(r.get('imdb'))
        if f and i not in seen and not any(c['kind']=='mp4' for c in f['copies']): f['copies'].append(dict(item=i,score=0,kind='mp4',low=False,img='https://archive.org/services/img/'+quote(i)))
    for f in films:
        y=f['year']; v=f['votes'].most_common(1)
        if re.search(r'why we fight|battle ?(of|for) |negro soldier|combat america|fighting lady|memphis belle',f['title'],re.I) and y>=1940: f['genre']='X'
        far=f.get('foreign') or (not any(c['kind']=='mp4' for c in f['copies']) and f.get('land')==[])
        f['g']=NAMES[f['genre'] or ('S' if y and y<1929 else 'F' if far else v[0][0] if v else 'D')]
        f['copies'].sort(key=lambda c:-c['score'])
    return films,why
def lookup(item,want=None):
    """Best MP4 of an Archive item: full length, sensible size."""
    m=json.loads(grab('https://archive.org/metadata/'+quote(item))); best=None
    for x in m.get('files',[]):
        n=x['name']
        if not n.lower().endswith(('.mp4','.m4v')) or RIP.search(f'{item} {n}'): continue
        l=str(x.get('length') or 0); s=sum(float(p)*60**k for k,p in enumerate(reversed(l.split(':')))) if re.match(r'^[\d:.]+$',l) else 0
        if not 2400<=s<=5*3600: continue
        size=int(x.get('size') or 0); sc=min(size,1_500_000_000)-max(0,size-3_000_000_000)
        if best is None or sc>best[0]: best=(sc,f'https://archive.org/download/{quote(item)}/{quote(n)}')
    return best and best[1]
def search(f):
    """Archive search for a listed film with no known copy."""
    q=f'title:("{f["title"].replace(chr(34),"")}") AND mediatype:movies AND year:[{f["year"]-1} TO {f["year"]+1}]'
    d=json.loads(grab('https://archive.org/advancedsearch.php?'+urlencode({'q':q,'fl[]':'identifier,title','rows':12,'output':'json','sort[]':'downloads desc'})))
    return [x['identifier'] for x in d['response']['docs'] if nt(str(x['title']))==nt(f['title']) and not POOR.search(str(x['title'])) and not SKIP.search(str(x['title'])) and not RIP.search(x['identifier']+' '+str(x['title']))][:4]
slots=threading.Semaphore(8)
def pick(f):
    """First copy that really plays."""
    tries=0; last='no copy found'
    copies=list(f['copies'])
    if f['genre'] and f['year'] and not any(c['kind']=='mp4' for c in copies):
        try:
            with slots: copies=[dict(item=i,kind='mp4',low=False,img='https://archive.org/services/img/'+quote(i)) for i in search(f)]+copies
        except Exception as x: last='search failed'
    for c in sorted(copies,key=lambda c:c['kind']!='mp4'):
        if c['kind']=='webm':                              # Wikimedia files are checked by the source list
            if c['low']: continue
            f['use']=c; return f
        if tries>=5: continue
        tries+=1
        for n in range(3):
            try:
                with slots:
                    if 'url' not in c:
                        c['url']=lookup(c['item'])
                        if not c['url']: last='no full-length MP4'; break
                    last=checker.test(dict(url=c['url'],ua='',ref=''),45)
            except Exception as x: last=type(x).__name__
            if last is None: f['use']=c; return f
            if last in('HTTP 404','HTTP 403','HTTP 401'): break
            time.sleep(15*(n+1))
    f['why']=last; return f
def main():
    if os.path.exists(REP) and not os.environ.get('FORCE'):
        m=re.search(r'(\d{4}-\d\d-\d\d)',open(REP).read())
        if m and (datetime.date.today()-datetime.date.fromisoformat(m[1])).days<6: return print('Movies were checked this week, skipping')
    films,why=build(*sources()); films=[f for f in films if (f['copies'] or f['genre']) and (f['year'] or f['imdb'])]; print(len(films),'films to test',dict(why),flush=True)
    with ThreadPoolExecutor(16) as p: list(p.map(pick,films))
    ok=[f for f in films if f.get('use')]; urls=set(); ok=[f for f in ok if not(f['use']['url'] in urls or urls.add(f['use']['url']))]
    prev=open(OUT,encoding='utf-8').read().count('#EXTINF') if os.path.exists(OUT) else 0
    print(len(ok),'movies work; last list had',prev)
    if len(ok)<max(100,prev*0.5): sys.exit('Too few movies passed, so the old list stays')
    L=['#EXTM3U']; T=collections.Counter()
    for f in sorted(ok,key=lambda f:(f['g'],nt(f['title']),f['year'] or 0)):
        logo=(f['poster'] or f['use'].get('img') or '').replace('http://','https://').replace('"','%22'); n=f['title'].replace('"',"'")+(f" ({f['year']})" if f['year'] else '')
        L+=[f'#EXTINF:-1 tvg-id="" tvg-logo="{logo}" tvg-type="movie" group-title="{f["g"]}",{n}',f['use']['url']]; T[f['g']]+=1
    open(OUT,'w',encoding='utf-8',newline='\n').write('\n'.join(L)+'\n')
    R=[f'# Movie check, {datetime.date.today()}','',f'**{len(ok)} full-length movies work.** {sum(f["use"]["kind"]=="mp4" for f in ok)} play from the Internet Archive, {sum(f["use"]["kind"]=="webm" for f in ok)} from Wikimedia Commons.','','| Group | Movies |','|---|---|']+[f'| {g.replace("|","/")} | {c} |' for g,c in sorted(T.items())]
    R+=['','## Not included this time','']+[f"- {f['title']} ({f['year'] or '?'}): {f.get('why')}" for f in sorted(films,key=lambda f:f['title']) if not f.get('use')]
    open(REP,'w',encoding='utf-8').write('\n'.join(R)+'\n')
if __name__=='__main__': main()
