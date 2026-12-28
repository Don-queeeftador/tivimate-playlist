"""Collects the channel lists, cleans and sorts them. Used by update.py."""
import re,glob,collections,unicodedata,os,subprocess,urllib.request
from urllib.parse import quote
S=os.environ.get('SRC_DIR','src')+'/'
RAW='https://raw.githubusercontent.com/'
def fetch():
    os.makedirs(S,exist_ok=True)
    want={'free_world.m3u8':RAW+'Free-TV/IPTV/master/playlist.m3u8','free_france.m3u8':RAW+'Free-TV/IPTV/master/playlists/playlist_france.m3u8'}
    for k in 'ci cm sn gh ng za ke fr be ch'.split(): want[f'ghp_{k}.m3u']=RAW+f'iptv-org/iptv/gh-pages/countries/{k}.m3u'
    for k in 'sports music entertainment movies series'.split(): want[f'ghp_{k}.m3u']=RAW+f'iptv-org/iptv/gh-pages/categories/{k}.m3u'
    for f,u in want.items():
        with urllib.request.urlopen(u,timeout=90) as r: d=r.read()
        assert d.lstrip(b'\xef\xbb\xbf').startswith(b'#EXTM3U'),u
        open(S+f,'wb').write(d)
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
SHADY=re.compile(r'rundle\.tv/proxy|\.cfd[/:]|\.cfd%2F',re.I)
drop=collections.Counter(); dropped=[]
def why(e):
    u=e['url']
    if not re.match(r'^(https?|rtmp|rtsp)://',u): return 'no usable stream link'
    if PAGE.match(u): return 'YouTube/Twitch/Dailymotion web page'
    if SHADY.search(u): return 'proxied re-stream'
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
def collect():
    # replacement links for web-page entries
    bank=collections.defaultdict(list)
    for p in glob.glob(S+'repo/iptv/streams/*.m3u'):
        for e in parse(p):
            if e['id'] and not why(e):
                c,_,f=e['id'].partition('@'); st,_,cc=c.rpartition('.')
                bank[c.lower()].append(e)
                if f: bank[(st+f+'.'+cc).lower()].append(e)
    ALIAS={('08 France','africanews'):'africanewsfrench.fr',('16 News','africanews'):'africanewsenglish.fr'}
    groups=collections.OrderedDict(); seen=set(); swapped=0
    def add(g,e,rank=1):
        nonlocal swapped
        w=why(e)
        if w and w.startswith('YouTube') and (e['id'] or (g,key(clean(e['name'])[0])) in ALIAS):
            c=[b for b in bank.get(ALIAS.get((g,key(clean(e['name'])[0])),e['id'].partition('@')[0].lower()),[]) if b['url'] not in seen and not clean(b['name'])[1]]
            c.sort(key=lambda b:(clean(b['name'])[2],-q(b['name'])))
            if c: e=dict(c[0],logo=e['logo'] or c[0]['logo'],name=c[0]['name']); w=None; swapped+=1
        if w: drop[w]+=1; dropped.append((g,e['name'],w,e['url'])); return
        if e['url'] in seen: drop['duplicate']+=1; return
        seen.add(e['url']); n,geo,pt=clean(e['name'])
        groups.setdefault(g,[]).append(dict(e,name=n,geo=geo,pt=pt,rank=rank))
    C=[('ci','01 Ivory Coast'),('cm','02 Cameroon'),('sn','03 Senegal'),('gh','04 Ghana'),('ng','05 Nigeria'),('za','06 South Africa'),('ke','07 Kenya'),('fr','08 France'),('be','09 Belgium'),('ch','10 Switzerland')]
    G=[('sports','11 Sports'),('music','12 Music'),('entertainment','13 Entertainment'),('series','15 Series'),('movies','14 Movies')]
    for k,g in C:
        if k=='fr':
            for e in parse(S+'free_france.m3u8'): add(g,e,0)   # main national channels stay on top
        for e in parse(S+f'ghp_{k}.m3u'): add(g,e)
    for k,g in G:
        for e in parse(S+f'ghp_{k}.m3u'): add(g,e)
    M={'Nigeria':'05 Nigeria','Kenya':'07 Kenya','France':'08 France','Belgium':'09 Belgium','Switzerland':'10 Switzerland','Music (EN)':'12 Music',
     'News':'16 News','News (AR)':'17 News (Arabic)','News (ES)':'18 News (Spanish)','Business':'19 Business','Weather':'20 Weather','Documentaries (EN)':'21 Documentaries','Documentaries (AR)':'21 Documentaries',
     'VOD Movies (EN)':'14 Movies','VOD Italy':'World | Italy (Free streaming)','日本 / Japan':'World | Japan','Korea':'World | South Korea','Trinidad':'World | Trinidad and Tobago'}
    for e in parse(S+'free_world.m3u8'):
        add(M.get(e['group'],'World | '+e['group']),e)

    order={id(e):i for i,e in enumerate(groups.get('08 France',[]))}
    for g,E in groups.items():
        E.sort(key=lambda e:(e['geo'] or e['pt'],e['geo'],e['rank'],order.get(id(e),0) if e['rank']==0 else 0,key(e['name']),-q(e['name'])))
    return groups,bank
SAFE="%/:=&?~#+!$,;'@()*[]|{}"
def render(groups):
    guide='https://raw.githubusercontent.com/Don-queeeftador/tivimate-playlist/epg/guide.xml.gz'
    L=[f'#EXTM3U url-tvg="{guide}" x-tvg-url="{guide}"']
    for g in sorted(groups):
        cnt=collections.Counter()
        for e in groups[g]:
            b=key(e['name']); cnt[b]+=1; n=e['name'].replace('"',"'")
            if cnt[b]>1: n+=f' - backup {cnt[b]-1}'
            if e['pt']: n+=' [Not 24/7]'
            if e['geo']: n+=' [Geo-blocked]'
            u=quote(e['url'],safe=SAFE); h=[]
            if e['ua']: h.append('User-Agent='+e['ua'])
            if e['ref']: h.append('Referer='+e['ref'])
            if h: u+='|'+'&'.join(h)
            logo=quote(e['logo'].replace('"',''),safe=SAFE)
            L+=[f'#EXTINF:-1 tvg-id="{e["id"].partition("@")[0]}" tvg-logo="{logo}" group-title="{g}",{n}',u]
    return '\n'.join(L)+'\n'
