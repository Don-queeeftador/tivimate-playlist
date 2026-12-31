"""Daily job: collect channels, test every one, replace dead links where possible, publish what works."""
import collections,datetime,os,random,re,sys,threading,time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse
import channels,checker,geolock,placeholder
OUT='TiviMate_Playlist.m3u'
WORKERS=int(os.environ.get('WORKERS','120')); PER_HOST=int(os.environ.get('PER_HOST','6')); PAUSE=int(os.environ.get('PAUSE','120'))
hosts=collections.defaultdict(lambda:threading.Semaphore(PER_HOST)); lock=threading.Lock()
def run(items,label):
    items=list(items); random.shuffle(items); done=[0]; t=time.time()   # shuffled so one server isn't hit all at once
    def one(e):
        with lock: s=hosts[urlparse(e['url']).hostname]
        with s: e['why']=checker.test(e) or placeholder.test(e,checker.UA)
        with lock:
            done[0]+=1
            if done[0]%500==0: print(f'  {label}: {done[0]}/{len(items)}',flush=True)
    with ThreadPoolExecutor(WORKERS) as p: list(p.map(one,items))
    print(f'{label}: {sum(e["why"] is None for e in items)} of {len(items)} work ({time.time()-t:.0f}s)',flush=True)
# jmp2.uk hands out the Pluto TV and Samsung TV Plus links, free, and turns away anyone who asks too fast (about 30 a minute).
# So those links are checked one after another, and only for channels that nothing else can play.
GAP=float(os.environ.get('GAP','2.6')); slow=lambda e:'//jmp2.uk/' in e['url']; turn=[0.0]; gate=threading.Lock()
def ask(e):
    for n in range(4):
        with gate:
            w=turn[0]-time.time(); turn[0]=max(turn[0],time.time())+GAP
        if w>0: time.sleep(w)
        e['why']=checker.test(e,60)
        if e['why']!='HTTP 429': break
        with gate: turn[0]=max(turn[0],time.time())+20*(n+1)       # told to slow down: everyone waits
    if e['why'] is None: e['why']=placeholder.test(e,checker.UA)
    return e['why'] is None
def gently(sets,label):
    todo=[s for s in sets if all(e['why'] for _,e in s) and any(slow(e) and e['why']!='HTTP 404' for _,e in s)]; random.shuffle(todo); t=time.time(); n=[0]; off=set()
    def one(s):
        for _,e in sorted((x for x in s if slow(x[1]) and x[1]['why']!='HTTP 404'),key=lambda x:x[1]['ord'])[:3]:
            k='/stvp-' in e['url']
            if k and k in off: e['why']='service not answering tonight'; continue
            n[0]+=1
            if ask(e): return
    first=[s for s in todo if all('/stvp-' in e['url'] for _,e in s if slow(e))][:12]      # if a dozen Samsung links all fail, the rest are left for another night
    with ThreadPoolExecutor(6) as p: list(p.map(one,first))
    if len(first)==12 and not any(e['why'] is None for s in first for _,e in s): off.add(True)
    done={id(s) for s in first}
    with ThreadPoolExecutor(6) as p: list(p.map(one,[s for s in todo if id(s) not in done]))
    print(f'{label}: {sum(any(e["why"] is None for _,e in s) for s in todo)} of {len(todo)} channels work, {n[0]} links asked ({time.time()-t:.0f}s)',flush=True)
def main():
    if '--no-fetch' not in sys.argv: channels.fetch()
    groups,bank=channels.collect(); every=[e for E in groups.values() for e in E]; sets=channels.same(groups); total=len(sets); print('left out by region:',dict(channels.LEFT),flush=True)
    for e in every: e['why']='not needed: another link works'
    run([e for e in every if not slow(e)],'Test 1')
    dead=lambda:[e for s in sets if all(e['why'] for _,e in s) for _,e in s if not slow(e)]   # channels with no working copy
    for n in(2,3):                                       # a channel must fail three separate tries before it goes
        bad=dead()
        if bad: time.sleep(PAUSE); run(bad,f'Retry {n}')
    gently(sets,'Pluto TV and Samsung TV Plus')
    gently(sets,'Second try')
    busy=[s for s in sets if all(e['why'] for _,e in s) and any(e['why']=='HTTP 429' and '/plu-' in e['url'] for _,e in s)]
    for s in busy: next(e for _,e in s if e['why']=='HTTP 429' and '/plu-' in e['url'])['why']=None      # too busy to answer isn't off air, and Pluto TV's own list has these
    print(len(busy),'Pluto TV channels kept without a test, because the link service was busy',flush=True)
    # look for another link for each dead channel, and test that too
    used={e['url'] for e in every}; cand=[]
    for e in [e for s in sets if all(e['why'] for _,e in s) for _,e in s]:
        if e['id']:
            i=e['id'].lower(); c=[b for b in bank.get(i.partition('@')[0],[]) if b['url'] not in used and not slow(b) and ('@' not in i or b['id'].lower()==i)]
            for b in c[:4]:
                used.add(b['url']); n,geo,pt=channels.clean(b['name']); cand.append(dict(b,name=e['name'],logo=e['logo'],geo=geo,pt=pt,rank=e['rank'],why=None,old=e))
    if cand: run(cand,'Replacement links')
    fixed=0
    for c in cand:
        o=c.pop('old')
        if c['why'] is None and o['why']: o.update(url=c['url'],ua=c['ua'],ref=c['ref'],why=None); fixed+=1
    print('stand-in picture: %d of %d links'%placeholder.all_or_none(every),flush=True)
    film=lambda g:g[:9] in('14 Movies','15 Series')
    keep=set(); place={}; gone=[]; locks=0                          # one copy of each channel: the best one that works, in the first group that lists it
    for s in sets:
        ok=[e for _,e in s if not e['why']]
        if not ok:
            g,e=min(s,key=lambda x:x[1]['ord']); L=[(x,y) for x,y in s if geolock.locked(y)]; at=None
            if L: x,y=max(L,key=lambda z:channels.q(z[1]['name'])); at=geolock.group(g,y) or geolock.group(x,y)
            if at: place.setdefault(at,[]).append(dict(y,name=e['name'],geo=False,pt=False,rank=0,at=None)); locks+=1       # refused only because the test runs in the US
            else: gone.append((g,e))
            continue
        b=min(ok,key=lambda e:(e['geo'] or e['pt'],channels.PAID.search(e['url']) is not None,-channels.q(e['name']),e['ord'])); f,first=min(s,key=lambda x:x[1]['ord']); at=next(g for g,e in s if e is b); f=at if film(f) and film(at) else f; keep.add(id(b)); place.setdefault(f,[]).append(b); b['at']=first['ord'] if first['rank']==0 else None
        if first['rank']==0: b['rank']=0
    good={}
    for g,E in place.items(): good[g]=sorted(E,key=lambda e:(e['geo'] or e['pt'],e['geo'],e['rank'],e['at'] or 0,channels.key(e['name'])))
    for g,E in good.items():
        if g.startswith(geolock.GROUP):
            for e in E: e['geo']=False
    n=sum(map(len,good.values()))-locks; prev=open(OUT,encoding='utf-8').read().count('#EXTINF') if os.path.exists(OUT) else 0
    print(f'{len(every)} links are {total} different channels'); print(f'{n} of {total} channels work; {fixed} fixed with a new link; last list had {prev}')
    if n<max(int(os.environ.get('MIN_OK','500')),prev*0.25): sys.exit('Far fewer working channels than usual: likely a network problem here, so the old playlist stays.')
    open(OUT,'w',encoding='utf-8',newline='\n').write(channels.render(good))
    R=[f'# Playlist check, {datetime.datetime.now(datetime.timezone.utc):%Y-%m-%d %H:%M} UTC','',f'**{n} of {total} channels work.** {locks} more play only in their own country, so they are listed without a test. {total-n-locks} were removed, {fixed} got a new link. Each channel is listed once; {len(every)-total} extra copies were left out.','','Left out by region: '+', '.join(f'{k} {v}' for k,v in channels.LEFT.most_common())+'. The list of regions is in `regions.py`.','','| Group | Work | Removed |','|---|---|---|']
    R+=[f'| {g.replace("|","/")} | {len(good.get(g,[]))} | {sum(x==g for x,_ in gone)} |' for g in sorted({*groups,*good})]
    R+=['','## Why channels were removed','']+[f'- {w}: {c}' for w,c in collections.Counter(e['why'] for _,e in gone).most_common()]
    R+=['','## Removed channels','','They are tested again every day and return on their own if they come back.','']
    for g in sorted(groups):
        b=[e for x,e in gone if x==g]
        if b: R+=[f'**{g}:** '+'; '.join(f"{e['name']} ({e['why']})" for e in b),'']
    open('REPORT.md','w',encoding='utf-8').write('\n'.join(R)+'\n')
if __name__=='__main__': main()
