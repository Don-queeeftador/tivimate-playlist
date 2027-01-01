"""Finds schedules for channels that no ready-made guide covers, with the open-source collector github.com/iptv-org/epg.
Runs as its own step with read-only access: it reads missing.json and writes collected.json, nothing else."""
import collections,datetime,glob,html,json,os,re,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
import epg
TOOL=os.environ.get('TOOL','/tmp/iptv-org-epg'); TURNS=3
# African channels are often listed under another country's edition of the same satellite service
SHARED={'ci':['cm','sn','bf','tg','bj'],'cm':['ci','ga','cg','sn'],'sn':['ci','ml','cm'],'gh':['ng','ci'],'ng':['gh','ke','za'],'ke':['ng','ug','tz','za'],'za':['ng','ke','bw'],'td':['cm'],'so':['ke']}
def options(rest):
    """{channel id: {site: (site, language, site's own id)}}"""
    byid=collections.defaultdict(list); byname=collections.defaultdict(list)
    for f in sorted(glob.glob(TOOL+'/sites/*/*.channels.xml')):
        m=re.search(r'_([a-z]{2})(?:_\w+)?\.channels',os.path.basename(f)); c=epg.SAME.get(m[1],m[1]) if m else None
        for m in re.finditer(r'<channel ([^>]*)>([^<]*)</channel>',open(f,encoding='utf-8').read()):
            a=dict(re.findall(r'([\w-]+)="([^"]*)"',m[1])); v=(a.get('site'),a.get('lang',''),a.get('site_id'))
            if not v[0] or not v[2] or v[0]=='i.mjh.nz': continue
            i=a.get('xmltv_id','').split('@')[0]
            if i: byid[i.casefold()].append(v)
            if c: byname[c,epg.nkey(html.unescape(m[2]))].append(v)
    out={}
    for r in rest:
        o=list(byid.get(r.get('base',r['id']).casefold(),[])); ks=[k for k in dict.fromkeys([epg.nkey(r['name']),epg.ikey(r['id']) if not r['id'].startswith(('name.','pluto.','samsung.')) else '']) if len(k)>=3]
        for c in dict.fromkeys([r['cc'],r['gc'],*SHARED.get(r['gc'] or r['cc'],[])]):
            for k in ks:
                for a in [k,*(epg.loose(k) if len(k)>=4 else [])]: o+=byname.get((c,a),[]) if c else []
        d={}
        for v in o: d.setdefault(v[0],v)
        if d: out[r['id']]=d
    return out
def main():
    rest=json.load(open('missing.json')); now=datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None); lo,hi=now-datetime.timedelta(hours=3),now+datetime.timedelta(hours=60)
    opts=options(rest); print(len(opts),'of',len(rest),'channels are listed on some site',flush=True); got={}; good=collections.Counter(); bad=collections.Counter()
    if '--list' in sys.argv: return opts
    for turn in range(TURNS):
        todo={k:d for k,d in opts.items() if k not in got and d}
        if not todo: break
        pop=collections.Counter(s for d in todo.values() for s in d); jobs=collections.defaultdict(list)
        for k,d in todo.items():
            s=max(d,key=lambda s:(good[s]-3*bad[s],pop[s],s)); jobs[s].append((k,d.pop(s)))
        def one(job):
            s,items=job; b='/tmp/site_'+re.sub(r'\W','_',s)+f'_{turn}'; esc=lambda x:html.escape(html.unescape(x))
            open(b+'.channels.xml','w',encoding='utf-8').write('<?xml version="1.0" encoding="UTF-8"?>\n<channels>\n'+'\n'.join(f'<channel site="{esc(v[0])}" lang="{esc(v[1])}" xmltv_id="{esc(k)}" site_id="{esc(v[2])}">{esc(k)}</channel>' for k,v in items)+'\n</channels>\n')
            try: subprocess.run(['npm','run','grab','---',f'--channels={b}.channels.xml',f'--output={b}.xml','--days=2','--timeout=15000','--maxConnections=1'],cwd=TOOL,stdout=open(b+'.log','w'),stderr=subprocess.STDOUT,timeout=480)
            except subprocess.TimeoutExpired: pass
            if not os.path.exists(b+'.xml'): return s,items,{}
            t=open(b+'.xml',encoding='utf-8').read(); return s,items,{html.unescape(i):[p[x] for x in sorted(p)] for i,p in epg.programmes(t,{y for k,_ in items for y in (k,html.escape(k))},lo,hi).items()}
        with ThreadPoolExecutor(6) as p:
            for s,items,g in p.map(one,jobs.items()):
                for k,v in g.items(): got[k]=[s,v]
                good[s]+=bool(g); bad[s]+=not g; print(f'  try {turn+1} {s}: {len(g)} of {len(items)}',flush=True)
    json.dump(got,open('collected.json','w')); print('found schedules for',len(got),'more channels',flush=True)
if __name__=='__main__': main()
