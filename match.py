"""Chooses the right schedule for a channel when several guides list one under the same name.
The same free channel often runs a different schedule on each service and in each country, so the name alone is not enough. What counts:
1. a channel number inside the link; 2. the service and country the link was made for; 3. how many guides agree on what is on, and when.
Guides that have run out, or only say things like "Channel No Longer Available", are never used."""
import base64,collections,datetime,html,re,unicodedata
SERVICE={'samsung':'SamsungTVPlus','plex':'Plex','roku':'Roku','rakuten':'Rakuten','xumo':'Xumo','vizio':'Vizio','firetv':'FireTV','lg':'LG'}
LAND={'us':'us','uk':'uk','gb':'uk','au':'au','aus':'au','nz':'nz','ca':'ca','can':'ca','fr':'fr','de':'de','es':'es','it':'it','nl':'nl','dk':'dk','be':'be','ch':'ch','at':'at','ie':'ie','mx':'mx','br':'br','in':'in'}
W='|'.join(SERVICE); C='|'.join(sorted(LAND,key=len,reverse=True))
def origin(u):
    """(service, country) the link was made for, as far as the link itself tells."""
    u=u.split('|')[0]; m=re.search(r'wurl\.com/master/[0-9a-f]+/([A-Za-z0-9+_-]{8,})',u)
    if m:
        try: u=base64.b64decode(m[1]+'='*(-len(m[1])%4),altchars=b'-_').decode('utf-8','replace')+' '+u
        except Exception: pass
    u=u.lower().replace('rakutentv','rakuten').replace('samsungheadend','samsung')
    s=c=None
    m=re.search(rf'-({C})\.(?:{W})\.wurl',u); c=LAND[m[1]] if m else None
    m=re.search(rf'(?<![a-z])({W})(?:tvplus|_tvplus|tv|aa|ent)?[-_]?({C})?(?![a-z])',u) or re.search(rf'({W})(?:tvplus|tv)?[-_]?({C})?(?![a-z])',u)
    if m: s=SERVICE[m[1]]; c=c or LAND.get(m[2] or '')
    if s in('Roku','Xumo','Vizio','FireTV','Plex') and not c: c='us'
    return s,c
JUNK=re.compile(r'no longer available|no information|no program|to be announced|^tba$|not available|^filler|off air|informations? non disponible|programme indisponible',re.I)
BARE=re.compile(r'^\W*(?:(?:episode|episodio|épisode|ep|part|partie|week|semaine|chapter|season|saison|show|vol|volume|#)\.?\s*[\d:.]+|s\d+\s*[:,]?\s*e\d+|\d+)\W*$',re.I)
def T(s): s=unicodedata.normalize('NFKD',html.unescape(s or '')); return re.sub(r'[\W_]+','',''.join(c for c in s if not unicodedata.combining(c)).casefold())
def grid(P):
    """[(start, stop, title, subtitle)] from the xml lines of one channel."""
    o=[]
    for x in P.values():
        a,b=re.findall(r'"(\d{14})',x)[:2]; f=lambda s:datetime.datetime.strptime(s,'%Y%m%d%H%M%S'); s=re.search(r'<sub-title>(.*?)</sub-title>',x)
        o.append((f(a),f(b),re.search(r'<title>(.*?)</title>',x,re.S)[1],s[1] if s else ''))
    return sorted(o)
def on(G,t):
    for a,b,n,s in G:
        if a<=t<b: return n,s
def alive(G,now):
    """Is something on now, does it go on for a few hours, and does it say anything?"""
    F=[x for x in G if x[1]>now]
    return bool(F) and on(G,now) is not None and F[-1][1]>=now+datetime.timedelta(hours=3) and sum(bool(JUNK.search(html.unescape(x[2]))) for x in F[:12])*2<len(F[:12])
def same(A,B,now):
    """Do two guides describe the same broadcast? By the names, or by programmes that start at the same odd minute."""
    hit=n=0; S=[]
    for k in range(0,36):
        t=now+datetime.timedelta(minutes=20*k); a,b=on(A,t),on(B,t)
        if a and b: S.append(([y for y in map(T,a) if y],[y for y in map(T,b) if y]))
    # a channel that runs one show all day has that name in every guide, so it proves nothing: compare the episodes
    often=[{w for w,c in collections.Counter(y for s in S for y in set(s[j])).items() if c>.4*len(S)} for j in(0,1)] if len(S)>=8 else [set(),set()]; often=often[0]|often[1]
    for x,z in S:
        n+=1; f=lambda y:y[-1] if y else ''                   # the episode if the guide gives one, else the title
        p,q=f(x),f(z); hit+=any(a and a not in often and any(a==w or len(a)>6 and a in w for w in o) for a,o in((p,z),(q,x)))
    hi=min(A[-1][0],B[-1][0],now+datetime.timedelta(hours=12)); a=[x[0] for x in A if now-datetime.timedelta(hours=1)<=x[0]<=hi]; b=[x[0] for x in B if now-datetime.timedelta(hours=1)<=x[0]<=hi]
    odd=lambda t:t.minute%5 or t.second; m=[x for x in a if odd(x) and any(abs((x-y).total_seconds())<=75 for y in b)]; o=[x for x in a if odd(x)]
    return n>=3 and hit>=.6*n or len(m)>=4 and len(m)>=.7*max(len(o),1) and len(o)>=.5*len(a)
GOOD={'nat':5,'PlutoTV':5,'Tubi':5,'SamsungTVPlus':4,'svc':3,'zpw':3,'zid':1,'made':1,'Roku':0,'Plex':1}       # how much a guide says: Plex gives only the episode's name, Roku only the show's
def varied(G,now):
    """How many of the coming programmes have a name of their own (a guide that says "LEGO Channel" all day scores near 0)."""
    F=[T(x[2])+T(x[3]) for x in G if now<x[1] and x[0]<now+datetime.timedelta(hours=12)]; return len(set(F))/len(F) if F else 0
def choose(r,cands,G,now):
    """cands: [(file, number, kind, country, exact name?)]; G: {(file, number): grid}. Gives (the schedule to use, the one that adds the show's name) or None."""
    s,c=r['from']; own=[x for x in dict.fromkeys([r['cc'],r['gc']]) if x]; L=[x for x in cands if alive(G.get(x[:2],[]),now)]
    if not L: return None
    fam=lambda x:x[0].split('/')[0]; E={}
    def base(x):
        f,i,k,l,ex=x; n=2*ex
        if x[1]==r.get('num'): n+=100
        if k=='svc':
            if s and fam(x)==s: n+=8 if c==l or s=='Roku' else 3 if not c else 1
            elif c and c==l: n+=4
        if l in own and not (c and c not in own): n+=4
        if k=='nat' and not s and l in own: n+=4
        if fam(x)=='Roku' and s!='Roku': n-=1
        if fam(x)=='PlutoTV' and s!='PlutoTV': n-=2                   # Pluto puts together its own versions
        if k=='zid': n-=3
        if r.get('prefer') and x[0].startswith(r['prefer']): n+=50
        return n
    for x in L: E[x]=[y for y in L if y is x or same(G[x[:2]],G[y[:2]],now)]
    val=lambda x:max(base(y)-(0 if y is x else 1) for y in E[x])+2*min(3,len({fam(y) for y in E[x]}))
    b=max(L,key=lambda x:(val(x),base(x))); K=E[b]
    near=[x for x in K if x[3]==b[3]] or K; g=lambda x:(GOOD['nat'] if x[2]=='nat' else GOOD.get(fam(x),GOOD[x[2]]))+5*varied(G[x[:2]],now)
    u=max(near,key=lambda x:(g(x),base(x))); show=next((x for f in('Roku','SamsungTVPlus') for x in near if fam(x)==f and x is not u),None) if fam(u) in('Plex','made') else None
    return u,show,val(b),len({fam(y) for y in K})
def write(P,Q,name,p):
    """The lines for the guide. Q adds the show's name when P only has the episode's; a bare "Episode 1" gets the channel's name."""
    plain=p[0].split('/')[0] in('Plex','made'); q=grid(Q) if Q else []; o=[]
    for s in sorted(P):
        x=P[s]; a=re.search(r'<title>(.*?)</title>',x,re.S)[1]
        if JUNK.search(html.unescape(a)) and name: a=html.escape(name,quote=False); x=re.sub(r'<title>.*?</title>(<sub-title>.*?</sub-title>)?',lambda _:f'<title>{a}</title>',x,count=1,flags=re.S)
        if plain:
            w=next((n for b,_,n,_ in q if abs((b-s).total_seconds())<=75),None); z=T(name); new=None
            if w and T(w) and T(w) not in T(a) and not JUNK.search(w): new=f'<title>{w}</title><sub-title>{a}</sub-title>'
            elif BARE.match(html.unescape(a)) and name: new=f'<title>{html.escape(name,quote=False)}</title><sub-title>{a}</sub-title>'
            if new: x=re.sub(r'<title>.*?</title>(<sub-title>.*?</sub-title>)?',lambda _:new,x,count=1,flags=re.S)
        if p[2:3]==('later',):
            f=lambda m:(datetime.datetime.strptime(m[1],'%Y%m%d%H%M%S')+datetime.timedelta(minutes=int(p[3]))).strftime('%Y%m%d%H%M%S'); x=re.sub(r'(?<=")(\d{14})',f,x,count=2)
        o.append(x)
    return o
