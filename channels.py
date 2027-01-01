"""Collects the channel lists, cleans and sorts them. Used by update.py."""
import re,csv,glob,gzip,json,collections,unicodedata,os,subprocess,time,urllib.request
from urllib.parse import quote
import films,regions,usnews,usonly
S=os.environ.get('SRC_DIR','src')+'/'
OFFICIAL={'PlutoTV':('plu','us gb ca fr'),'SamsungTVPlus':('stvp','us gb ca ie au nz fr be')}
RAW='https://raw.githubusercontent.com/'
def grab(u,tries=5):
    for n in range(tries):                                        # a busy server shouldn't cost a whole nightly run
        try:
            with urllib.request.urlopen(u,timeout=90) as r: return r.read()
        except OSError:
            if n==tries-1: raise
            time.sleep(15*2**n)
def fetch():
    os.makedirs(S,exist_ok=True)
    want={'free_world.m3u8':RAW+'Free-TV/IPTV/master/playlist.m3u8','free_france.m3u8':RAW+'Free-TV/IPTV/master/playlists/playlist_france.m3u8'}
    for k in 'ci cm sn gh ng za ke fr be ch'.split(): want[f'ghp_{k}.m3u']=RAW+f'iptv-org/iptv/gh-pages/countries/{k}.m3u'
    for k in 'sports music entertainment movies series animation kids'.split(): want[f'ghp_{k}.m3u']=RAW+f'iptv-org/iptv/gh-pages/categories/{k}.m3u'
    for f,u in want.items():
        d=grab(u)
        assert d.lstrip(b'\xef\xbb\xbf').startswith(b'#EXTM3U'),u
        open(S+f,'wb').write(d)
    for n in OFFICIAL:                                            # channel lists of the free, ad-supported services
        open(S+n+'.json.gz','wb').write(grab(RAW+f'matthuisman/i.mjh.nz/master/{n}/.channels.json.gz'))
    try: open(S+'lg_fr.m3u','wb').write(grab(films.LG,2))         # extra links for the French film channels; french.m3u has the usual ones
    except OSError as x: print('LG list not available:',x)
    for n in('feeds.csv','regions.csv'):
        open(S+n,'wb').write(grab(RAW+'iptv-org/database/master/data/'+n))
    if not os.path.isdir(S+'repo/iptv'):
        subprocess.run(['git','clone','-q','--depth','1','https://github.com/iptv-org/iptv.git',S+'repo/iptv'],check=True)
def parse(p):
    out=[];ex=None;o={}
    for l in open(p,encoding='utf-8-sig'):
        l=l.strip()
        if l.startswith('#EXTINF'):
            m=re.match(r'#EXTINF:-?\d+((?:\s+[\w-]+="[^"]*")*)\s*,(.*)$',l)
            assert m,l
            a=dict(re.findall(r'([\w-]+)="([^"]*)"',m[1])); ex=(a,m[2].strip()); o={}
        elif l.startswith('#EXTVLCOPT:'):
            k,v=l[11:].split('=',1); o[k]=v
        elif l and not l.startswith('#') and ex:
            a,n=ex; out.append(dict(name=n,id=a.get('tvg-id',''),logo=a.get('tvg-logo',''),group=a.get('group-title',''),
                ua=o.get('http-user-agent') or a.get('http-user-agent',''),ref=o.get('http-referrer') or a.get('http-referrer',''),url=l)); ex=None
    return out
PAGE=re.compile(r'^https?://(?!cdndirector)([\w.-]*\.)?(youtube\.com|youtu\.be|twitch\.tv|dailymotion\.com|ok\.ru|citizentv\.co\.ke|standardmedia\.co\.ke|lcp\.fr|publicsenat\.fr|vk\.com|smotrim\.ru/iframe|\S+\.html?$)(/|$)',re.I)
TWIN={'bbcdrama.uk':'bbcdrama','bbcdrama':'bbcdrama','mytimemovienetworkeast.us':'mytime','mytimemovienetwork.uk':'mytime','rmclife.fr':'rmclife'}      # two names, one broadcast (compared on screen)
SHADY=re.compile(r'rundle\.tv/proxy|\.cfd[/:]|\.cfd%2F|\bvavoo\.to|\bgeil\.to|vuvuu|212\.5\.144\.156:8080/jimjam',re.I)
OLDPLUTO=re.compile(r'//(?:service-stitcher\.clusters|[\w.-]*service-channel-stitcher[\w.-]*\.prd)\.pluto\.tv/.*?/channel/([0-9a-f]{24})')   # these now only play a "Pluto TV is no longer available on this device" card
ANIME=re.compile(r"\banime|animax|aniplus|naruto|one piece|yu-?gi-?oh|dragon ball|crunchyroll|hidive|retro ?crush|\bmangas?\b|japanim|detective conan|inazuma|shin-?chan|sailor moon|\bbleach\b|hunter x|gundam|captain tsubasa|digimon|beyblade|bakugan|pok[eé]mon|toonami",re.I)
TOONS=re.compile(r'south park|adult swim|animat|cartoon|toon|avatar|sonic tv|mr bean animated|dreamworks',re.I)
NOTKIDS=re.compile(r'tortues|mcn6|indie beat|pinball|placid|free stuff|god stands|knowledge network|abc entertains|starz',re.I)
SPEAK={}
def languages(e):
    """Spoken languages of a channel, main one first, from the iptv-org database."""
    if not SPEAK:
        for r in csv.DictReader(open(S+'feeds.csv',encoding='utf-8')):
            i,l=r['channel'].casefold(),r['languages'].split(';'); SPEAK[i+'@'+r['id'].casefold()]=l
            if r['is_main'].upper()=='TRUE': SPEAK[i]=l
    i=e['id'].casefold(); return SPEAK.get(i) or SPEAK.get(i.partition('@')[0]) or []
def english(e):
    """English is the main language, and the channel is made for an English-speaking audience."""
    l=languages(e); i,_,f=e['id'].partition('@'); c=i.rpartition('.')[2].lower()
    return l[:1]==['eng'] and (c in('us','uk','ca','au','nz','ie','sg') or f.upper() in('GB','UK','US','CA','AU','ENGLISH') or c=='in' and l==['eng']) and not NOTKIDS.search(e['name'])
LEFT=collections.Counter()
SPORT=re.compile(r'sport|hockey|soccer|football|rugby|baseball|cricket|basketball|tennis|golf|racing|motor|boxing|\bmma\b|wrestl|combat',re.I)
NOTSPORT=re.compile(r'poker|\bwpt\b|pocket\.watch|meateater|podcast|joe media|discovery turbo|power ?nation|gear\b|pluto tv cars|wired2fish|fishing|outdoor|horse|surfer|monster jam|slvr socal|roku',re.I)
ALSO={'Golazo Network':'CBS Sports Golazo Network','beIN Sports XTRA ñ':'beIN SPORTS XTRA en Espanol','FloHockey 24/7':'FloHockey','Rally.TV FAST+':'Rally TV','Strongman Champion League':'Strongman Champions League','Trace Sport Stars':'Trace Sports Stars','MLB Channel':'MLB','PFL MMA':'PFL','ViX Deportes 24/7':'ViX Deportes','FIFA +':'FIFA+'}
MUSIC=re.compile(r'^(music|musique)',re.I)
TRACE=re.compile(r'^trace\b',re.I); ISLANDS=re.compile(r'\.(mq|gp|gf|ht|tt|jm|sx|cw|lc|bb|dm|gd|bs)(@|$)',re.I); TOGETHER='12 Music - Trace and Caribbean'
RTI='https://cdnapisec.kaltura.com/p/6234172/sp/623417200/playManifest/entryId/'
AFRICAN='14 African Movies & Series'                       # films and series made in Africa; african.m3u has the channels
PAID=re.compile(r'//channels\.trace\.plus/')            # Trace+ sells these, so a free link to the same channel wins
KEPT=set('AFRICA_EN_hd AFRICA_FR_hd AYITI_hd CARIBBEAN_hd GOSPEL_FR_hd GOSPEL_ROA_hd JAMA_hd KITOKO_hd MBOA_hd MUZIKA_hd MZIKI_hd NAIJA_hd TERANGA_hd TOCA_hd TRACE_CHRISTMAS_hd TRACE_IVOIRE_hd URBAN_INTER_hd VANILLA_hd'.split())   # the ones already in the list; no others get added
def official():
    """(group, channel) for the sports and music channels that Pluto TV and Samsung TV Plus give away in English- and French-speaking countries."""
    for n,(slug,places) in OFFICIAL.items():
        d=json.load(gzip.open(S+n+'.json.gz')); tv=d.get('headers',{}).get('user-agent','') if slug=='stvp' else ''; d=d['regions']
        for p in places.split():
            for i,c in d.get(p,{}).get('channels',{}).items():
                name=re.sub(r'\s+',' ',c['name'].replace('’',"'")).strip()
                kind='11 Sports' if SPORT.search(str(c.get('group'))) and not NOTSPORT.search(name) else '12 Music' if TRACE.match(name) or n=='PlutoTV' and MUSIC.match(str(c.get('group'))) else None
                if kind and not c.get('license_url'):
                    yield kind,dict(name=ALSO.get(name,name),id='',logo=c.get('logo') or '',group='',ua=tv,ref='',url=f'https://jmp2.uk/{slug}-{i}.m3u8')
drop=collections.Counter(); dropped=[]
NOTWANTED={'ibmsoultv.gn','ibm soul tv','tracebrazuca.fr','tracetoca.fr','tracelatina.fr','allocine.cm'}; NOTNAMED=re.compile(r'^trace (brazuca|brasil|toca|latina)\b',re.I)                   # channels you had taken out, by id or name; they stay out of every group
def why(e):
    u=e['url']
    if NOTNAMED.match(e['name']) or e['id'].partition('@')[0].casefold() in NOTWANTED or key(clean(e['name'])[0]) in NOTWANTED: return 'taken out on request'
    if not re.match(r'^(https?|rtmp|rtsp)://',u): return 'no usable stream link'
    if PAGE.match(u): return 'YouTube/Twitch/Dailymotion web page'
    if SHADY.search(u): return 'proxied re-stream'
    if PAID.search(u) and u.split('/')[-2] not in KEPT: return 'paid Trace+ link'
def clean(n):
    geo='Ⓖ' in n or 'geo-blocked' in n.lower(); pt='not 24/7' in n.lower(); sd='Ⓢ' in n
    n=re.sub(r'\s*\[[^\]]*(?:24/7|Geo-blocked)[^\]]*\]','',n,flags=re.I); n=re.sub('[\u24b6-\u24e9]','',n)
    n=re.sub(r'\s+',' ',n).strip()
    if sd and not re.search(r'\(\d+[pi]\)',n): n+=' (SD)'
    return n,geo,pt
def key(s):
    s=unicodedata.normalize('NFKD',s); s=''.join(c for c in s if not unicodedata.combining(c)).casefold()
    return re.sub(r'\s*\((\d+[pi]|sd)\)','',s)
def q(n):
    m=re.search(r'\((\d+)[pi]\)',n); return int(m[1]) if m else 0
AFR={}
def african(e):
    """0 for a French channel of the African films group, 1 for an English one, None for any other channel."""
    if not AFR:
        for x in parse('african.m3u'): AFR[x['id'].casefold() or key(clean(x['name'])[0])]=(int(x['group']!='French'),x)
    r=AFR.get(e['id'].partition('@')[0].casefold() or key(clean(e['name'])[0])); return r and r[0]
def collect():
    # replacement links for web-page entries
    bank=collections.defaultdict(list); africa=[]
    for p in glob.glob(S+'repo/iptv/streams/*.m3u'):
        for e in parse(p):
            if african(e) is not None: africa.append(e)
            if e['id'] and not why(e):
                c,_,f=e['id'].partition('@'); st,_,cc=c.rpartition('.')
                bank[c.lower()].append(e)
                if f: bank[(st+f+'.'+cc).lower()].append(e)
    ALIAS={('08 France','africanews'):'africanewsfrench.fr',('16 News','africanews'):'africanewsenglish.fr'}
    groups=collections.OrderedDict(); seen=set(); swapped=0; pluto={i for r in films.pluto(S).values() for i in r['channels']}
    def add(g,e,rank=1):
        nonlocal swapped
        old=OLDPLUTO.search(e['url'])
        if old:
            if old[1] not in pluto: drop['old Pluto TV link']+=1; return
            e=dict(e,url=f'https://jmp2.uk/plu-{old[1]}.m3u8')
        w=why(e)
        if w and w.startswith('YouTube') and (e['id'] or (g,key(clean(e['name'])[0])) in ALIAS):
            c=[b for b in bank.get(ALIAS.get((g,key(clean(e['name'])[0])),e['id'].partition('@')[0].lower()),[]) if b['url'] not in seen and not clean(b['name'])[1]]
            c.sort(key=lambda b:(clean(b['name'])[2],-q(b['name'])))
            if c: e=dict(c[0],logo=e['logo'] or c[0]['logo'],name=c[0]['name']); w=None; swapped+=1
        if w: drop[w]+=1; dropped.append((g,e['name'],w,e['url'])); return
        if e['url'] in seen: drop['duplicate']+=1; return
        seen.add(e['url']); n,geo,pt=clean(e['name'])
        groups.setdefault(g,[]).append(dict(e,name=n,geo=geo,pt=pt,rank=rank,ord=len(seen)))
    us={i for i in json.load(gzip.open(S+'PlutoTV.json.gz'))['regions']['us']['channels']}
    for L in list(bank.values()):                              # national US news first, so it is listed there and nowhere else
        for e in L:
            if usnews.name(e) and e['id'].lower().rpartition('.')[2][:2] in('us','uk') and e['url'] not in seen and ('jmp2.uk/plu-' not in e['url'] or e['url'].split('plu-')[1][:24] in us): add(usnews.GROUP,e)
    for n,(slug,_) in OFFICIAL.items():
        d=json.load(gzip.open(S+n+'.json.gz')); tv=d.get('headers',{}).get('user-agent','') if slug=='stvp' else ''
        for i,x in d['regions']['us']['channels'].items():
            e=dict(name=x['name'],id='',logo=x.get('logo') or '',group='',ua=tv,ref='',url=f'https://jmp2.uk/{slug}-{i}.m3u8',us=1)
            if usnews.name(e) and not x.get('license_url') and e['url'] not in seen: add(usnews.GROUP,e)
    for g,e in films.sources(S,parse): add(g+' | France',e)    # French films and series, from every free service
    C=[('ci','01 Ivory Coast'),('cm','02 Cameroon'),('sn','03 Senegal'),('gh','04 Ghana'),('ng','05 Nigeria'),('za','06 South Africa'),('ke','07 Kenya'),('fr','08 France'),('be','09 Belgium'),('ch','10 Switzerland')]
    G=[('sports','11 Sports'),('music','12 Music'),('entertainment','13 Entertainment'),('series','15 Series'),('movies','14 Movies')]
    for k,g in C:
        if k=='fr':
            for e in parse(S+'free_france.m3u8'): add(g,e,0)   # main national channels stay on top
        for e in parse(S+f'ghp_{k}.m3u'): add(g,e)
    add('01 Ivory Coast',dict(name='RTI La 3 (1080p)',id='RTILa3.ci',logo='https://i.imgur.com/HdNshgF.png',group='',ua='',ref='',url=RTI+'1_vobpak2o/protocol/https/format/applehttp/a.m3u8'))      # RTI's own free stream, from rtiplay.ci
    for k in('animation','kids'):                              # English-language only
        for e in parse(S+f'ghp_{k}.m3u'):
            if english(e): e['name']=re.sub(r' \((?:Germany|Sweden)\)','',e['name']); n=clean(e['name'])[0]; add('22 Anime' if ANIME.search(n) else '23 Animation' if k=='animation' and TOONS.search(n) else '24 Kids',e)
    for k,g in G:
        for e in parse(S+f'ghp_{k}.m3u'): add('22 Anime' if ANIME.search(clean(e['name'])[0]) and english(e) else g,e)
    for g,e in official(): add(g,e)
    for L in list(bank.values()):                              # free links to Trace channels, from every service that carries them
        for e in L:
            if TRACE.match(e['name']) and not PAID.search(e['url']) and e['url'] not in seen: add('12 Music',e)
    for e in parse('african.m3u')+africa:                      # films and series made in Africa
        x=AFR[e['id'].partition('@')[0].casefold() or key(clean(e['name'])[0])][1]; r=re.search(r'\s*\(\d+[pi]\)',e['name'])
        add(AFRICAN,dict(e,name=clean(x['name'])[0].partition(' (')[0]+(r[0] if r else '')+(' [Not 24/7]' if clean(e['name'])[2] else '')+(' [Geo-blocked]' if clean(e['name'])[1] else ''),logo=e['logo'] or x['logo']))
    M={'Nigeria':'05 Nigeria','Kenya':'07 Kenya','France':'08 France','Belgium':'09 Belgium','Switzerland':'10 Switzerland','Music (EN)':'12 Music',
     'News':'16 News','News (AR)':'17 News (Arabic)','News (ES)':'18 News (Spanish)','Business':'19 Business','Weather':'20 Weather','Documentaries (EN)':'21 Documentaries','Documentaries (AR)':'21 Documentaries',
     'VOD Movies (EN)':'14 Movies','VOD Italy':'World | Italy (Free streaming)','日本 / Japan':'World | Japan','Korea':'World | South Korea','Trinidad':'World | Trinidad and Tobago'}
    for e in parse(S+'free_world.m3u8'):
        add(M.get(e['group'],'World | '+e['group']),e)

    for g in list(groups):                                     # Trace and Caribbean music, all in one place
        go=[e for e in groups[g] if TRACE.match(e['name']) or g=='12 Music' and ISLANDS.search(e['id'])]
        if go: groups.setdefault(TOGETHER,[]).extend(go); groups[g]=[e for e in groups[g] if e not in go]
    for g in list(groups):                                     # and the ones other lists put elsewhere
        go=[e for e in groups[g] if african(e) is not None]
        for e in go: e['rank']=african(e)
        if go and g!=AFRICAN: groups.setdefault(AFRICAN,[]).extend(go); groups[g]=[e for e in groups[g] if e not in go]
    for g in list(groups):
        if g in(usnews.GROUP,'16 News','World | USA','19 Business'):
            go=[e for e in groups[g] if usnews.name(e)]
            for e in go: r=re.search(r'\s*\(\d+[pi]\)',e['name']); e['name']=usnews.name(e)+(r[0] if r else ''); e['news']=1
            if g!=usnews.GROUP: groups[usnews.GROUP].extend(go); groups[g]=[e for e in groups[g] if e not in go]
    for g,e in usonly.more(S,parse,films.flat):                # free channels that only play in the US
        if e['url'] not in seen: add(g,e)
    kinds={k:{e['id'].partition('@')[0] for e in parse(S+f'ghp_{f}.m3u') if e['id']} for k,f in((films.FILM,'movies'),(films.SERIES,'series'))}
    for g in list(groups):                                     # film and series channels: one group per country
        go=[]
        for e in groups[g]:
            i,_,f=e['id'].partition('@'); n=clean(e['name'])[0]; w=films.french(n) if e.get('fr') or i.endswith(('.fr','.be','.lu')) or f.upper() in('FR','FRANCE','FRENCH') else None
            if e.get('fr'): to=g
            elif w: to=w[0]+' | France'; e['fr']=w[1]
            elif g in('08 France','09 Belgium','10 Switzerland') and not ANIME.search(n) and not films.NOTFILM.search(n): to=next((k+' | France' for k in kinds if i in kinds[k]),g); e['fr']=films.bare(n) if to!=g else None
            elif g in kinds: to=g+' | '+films.country(e,S)
            else: to=g
            if to!=g: go.append((to,e))
        for to,e in go: groups.setdefault(to,[]).append(e)
        if go: out={id(e) for _,e in go}; groups[g]=[e for e in groups[g] if id(e) not in out]
    for L in groups.values():
        for e in L:
            if e.get('late'): e['ord']+=9000000                # a channel that is already in another group stays there
    regions.load(S); LEFT.clear()
    for g in list(groups):
        stay=[]
        for e in groups[g]:
            why_not='Not in French or English' if regions.language(g,e,languages(e),films.places(e,S)) else regions.left_out(g,e,languages(e))
            if why_not: LEFT[why_not]+=1
            else: e['name']=re.sub(r'^France 24(?= \(|$)','France 24 English',e['name'].replace(' (Germany)','')) if e['id'].lower()=='france24.fr@english' else e['name'].replace(' (Germany)',''); stay.append(e)    # Pluto TV's UK, French and Spanish channels carry that label
        if stay: groups[g]=stay
        else: del groups[g]
    first=[' | '+x for x in('France','USA','UK','Canada')]      # a channel on air in several countries is listed under the first of these
    for g,E in groups.items():
        if g[:9] in('14 Movies','15 Series') and ' | ' in g:
            for e in E: e['ord']+=10**6*next((i for i,x in enumerate(first) if g.endswith(x)),len(first))
    order={id(e):i for i,e in enumerate(groups.get('08 France',[]))}
    for g,E in groups.items():
        E.sort(key=lambda e:(e['geo'] or e['pt'],e['geo'],e['rank'],order.get(id(e),0) if e['rank']==0 else 0,key(e['name']),-q(e['name'])))
    return groups,bank
FEED=re.compile(r'\s+(west|east|pacific|mountain|alaska|hawaii|eastern/central|central|hd|sd|fhd|uhd|4k)$',re.I)
def same(groups):
    """Groups entries that are the same channel: other links, SD/HD copies, East/West feeds, or listed in two places."""
    E=[(g,e) for g,L in groups.items() for e in L]; up=list(range(len(E)))
    def top(i):
        while up[i]!=i: up[i]=up[up[i]]; i=up[i]
        return i
    first={}
    for i,(g,e) in enumerate(E):
        n=e['name']; plain=re.sub(r'\s*\((\d+[pi]|SD)\)','',n).strip()
        while FEED.search(plain): plain=FEED.sub('',plain)
        plain=re.sub(r' (?:NO|DK|SE|CA|US|GB|UK)$','',re.sub(r'\s*\((?:Sweden|Germany|United States|Canada)\)?','',plain)) if 'pluto' in e['url'] or 'jmp2.uk' in e['url'] else plain
        k=re.sub(r'[\W_]+','',key(plain).replace('+','plus').replace('&','and')).replace('sportsstars','sportstars').replace('sportstarsaustralia','sportstars').replace('traceurbanaustralia','traceurban').replace('tracebrasil','tracebrazuca'); b=e['id'].partition('@')[0].casefold(); l=(languages(e) or ['?'])[0]
        cc=b.rpartition('.')[2] if '.' in b else ('us' if g[:2]>'10' and g[0]!='W' else g)
        two=e['id'].partition('@')[2].lower(); k=re.sub(r'(english|french)$','',k)+two if two in('english','french') and b=='france24.fr' else k     # France 24 in English and in French are two channels
        ks=[('name',k,cc)]
        if (g.startswith('World | ') or g=='11 Sports') and k: ks.append(('place',k,g))
        if e.get('news'): ks=[('news',k)]
        elif '@' in e['id'] and l!='?': ks.append(('id',b,l))
        if ('pluto' in e['url'] or 'jmp2.uk' in e['url']) and k and not e.get('news'): ks.append(('service',k,l if l!='?' else 'eng'))
        m=re.match(r'(?:now|thats)(\d0s\d0s|\d0s|rock)$',k)
        if e.get('fr'): ks=[('fr',re.sub(r'[\W_]+','',films.flat(films.bare(e['fr']))))]
        elif TRACE.match(e['name']): ks.append(('trace',k))
        if TWIN.get(b) or TWIN.get(k): ks.append(('twin',TWIN.get(b) or TWIN[k]))
        if m: ks.append(('decade',m[1]))                       # one company runs these under both names
        for x in ks:
            if x in first: up[top(i)]=top(first[x])
            else: first[x]=i
    C=collections.defaultdict(list)
    for i,x in enumerate(E): C[top(i)].append(x)
    return list(C.values())
SAFE="%/:=&?~#+!$,;'@()*[]|{}"
def render(groups):
    guide='https://raw.githubusercontent.com/Don-queeeftador/tivimate-playlist/epg/guide.xml.gz'
    L=[f'#EXTM3U url-tvg="{guide}" x-tvg-url="{guide}"']
    for g in sorted(groups):
        cnt=collections.Counter()
        for e in groups[g]:
            b=key(e['name']); cnt[b]+=1; n=e['name'].replace('"',"'")
            c=e['id'].partition('@')[0].rpartition('.')[2].upper()
            if cnt[b]>1 and len(c)==2: n+=f' ({c})'            # different channels that share a name
            if e['pt']: n+=' [Not 24/7]'
            if e['geo']: n+=' [Geo-blocked]'
            u=quote(e['url'],safe=SAFE); h=[]
            if e['ua']: h.append('User-Agent='+e['ua'])
            if e['ref']: h.append('Referer='+e['ref'])
            if h: u+='|'+'&'.join(h)
            logo=quote(e['logo'].replace('"',''),safe=SAFE)
            L+=[f'#EXTINF:-1 tvg-id="{e.get("gid") or e["id"].partition("@")[0]}" tvg-logo="{logo}" group-title="{g}",{n}',u]
    return '\n'.join(L)+'\n'
