"""Daily job: collect channels, test every one, replace dead links where possible, publish what works."""
import collections,datetime,os,random,re,sys,threading,time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse
import channels,checker
OUT='TiviMate_Playlist.m3u'
WORKERS=int(os.environ.get('WORKERS','120')); PER_HOST=int(os.environ.get('PER_HOST','6')); PAUSE=int(os.environ.get('PAUSE','120'))
hosts=collections.defaultdict(lambda:threading.Semaphore(PER_HOST)); lock=threading.Lock()
def run(items,label):
    items=list(items); random.shuffle(items); done=[0]; t=time.time()   # shuffled so one server isn't hit all at once
    def one(e):
        with lock: s=hosts[urlparse(e['url']).hostname]
        with s: e['why']=checker.test(e)
        with lock:
            done[0]+=1
            if done[0]%500==0: print(f'  {label}: {done[0]}/{len(items)}',flush=True)
    with ThreadPoolExecutor(WORKERS) as p: list(p.map(one,items))
    print(f'{label}: {sum(e["why"] is None for e in items)} of {len(items)} work ({time.time()-t:.0f}s)',flush=True)
def main():
    if '--no-fetch' not in sys.argv: channels.fetch()
    groups,bank=channels.collect(); every=[e for E in groups.values() for e in E]; total=len(every)
    run(every,'Test 1')
    for n in(2,3):                                       # a channel must fail three separate tries before it goes
        bad=[e for e in every if e['why']]
        if bad: time.sleep(PAUSE); run(bad,f'Retry {n}')
    # look for another link for each dead channel, and test that too
    used={e['url'] for e in every}; cand=[]
    for e in every:
        if e['why'] and e['id']:
            i=e['id'].lower(); c=[b for b in bank.get(i.partition('@')[0],[]) if b['url'] not in used and ('@' not in i or b['id'].lower()==i)]
            for b in c[:4]:
                used.add(b['url']); n,geo,pt=channels.clean(b['name']); cand.append(dict(b,name=e['name'],logo=e['logo'],geo=geo,pt=pt,rank=e['rank'],why=None,old=e))
    if cand: run(cand,'Replacement links')
    fixed=0
    for c in cand:
        o=c.pop('old')
        if c['why'] is None and o['why']: o.update(url=c['url'],ua=c['ua'],ref=c['ref'],why=None); fixed+=1
    good={g:[e for e in E if not e['why']] for g,E in groups.items()}; good={g:E for g,E in good.items() if E}
    n=sum(map(len,good.values())); prev=len(re.findall(r'#EXTINF(?!.*tvg-type="movie")',open(OUT,encoding='utf-8').read())) if os.path.exists(OUT) else 0
    print(f'{n} of {total} channels work; {fixed} fixed with a new link; last list had {prev}')
    if n<max(int(os.environ.get('MIN_OK','500')),prev*0.4): sys.exit('Far fewer working channels than usual: likely a network problem here, so the old playlist stays.')
    text=channels.render(good); films=0
    if os.path.exists('Movies.m3u'):                     # movies go after the genre groups, before the world channels
        m=open('Movies.m3u',encoding='utf-8').read().split('\n',1)[1]; films=m.count('#EXTINF'); i=re.search(r'^#EXTINF.*group-title="World \|',text,re.M)
        text=text[:i.start()]+m+text[i.start():] if i else text+m
    open(OUT,'w',encoding='utf-8',newline='\n').write(text)
    R=[f'# Playlist check, {datetime.datetime.now(datetime.timezone.utc):%Y-%m-%d %H:%M} UTC','',f'**{n} of {total} channels work.** {total-n} were removed, {fixed} got a new link. The playlist also has {films} movies ([details](MOVIES.md)).','','| Group | Work | Removed |','|---|---|---|']
    R+=[f'| {g.replace("|","/")} | {len(good.get(g,[]))} | {len(groups[g])-len(good.get(g,[]))} |' for g in sorted(groups)]
    R+=['','## Why channels were removed','']+[f'- {w}: {c}' for w,c in collections.Counter(e['why'] for e in every if e['why']).most_common()]
    R+=['','## Removed channels','','They are tested again every day and return on their own if they come back.','']
    for g in sorted(groups):
        b=[e for e in groups[g] if e['why']]
        if b: R+=[f'**{g}:** '+'; '.join(f"{e['name']} ({e['why']})" for e in b),'']
    open('REPORT.md','w',encoding='utf-8').write('\n'.join(R)+'\n')
if __name__=='__main__': main()
