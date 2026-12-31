"""Film and series channels: the French ones from every free service that carries them, and a group per country for the rest.
Groups are named "14 Movies | France", "15 Series | USA" and so on. Edit WANT or LAND to change them."""
import csv,gzip,json,re,unicodedata
FILM='14 Movies'; SERIES='15 Series'
flat=lambda s:''.join(c for c in unicodedata.normalize('NFKD',s) if not unicodedata.combining(c)).casefold()
# French channels: name shown, then other ways the lists write it (no accents, small letters)
WANT={FILM:{
 'Ciné Nanar':'(zylo )?cine nanar','Ciné Western':'(zylo )?cine ?western',"Emotion'L":"(zylo )?emotion ?' ?l","Scream'IN":"(zylo )?scream ?'? ?in",
 'MyTime Movie Network France':'my ?time movies?( network)?( france)?','Moviesphere France':'moviesphere( by lionsgate)?','Grjngo - Films de Western':'grjngo( - (films de )?western( films| movies)?)?',
 'Sony One Hits Action':'sony one ?\\|? ?(hits action|action hits)','Sony One Hits Comédie':'sony one ?\\|? ?hits comedie','Sony One Favoris':'sony one ?\\|? ?favoris',
 'Top Films - Rakuten TV':'top films( - )?( ?rakuten tv)?',"Films d'action - Rakuten TV":"films d'action - rakuten tv",'Comédies - Rakuten TV':'comedies - rakuten tv','Drames - Rakuten TV':'drames - rakuten tv',
 'Thrillers - Rakuten TV':'thrillers - rakuten tv','Films Romantiques - Rakuten TV':'films romantiques - rakuten tv','Sci-Fi - Rakuten TV':'sci-?fi - rakuten tv','Noël - Rakuten TV':'(100% )?noel - rakuten tv','Famille - Rakuten TV':'famille - rakuten tv',
 'Top Action':'top action','Top Sci-Fi':'top ?sci[-_ ]?fi','Action Club':'action club','100% Cinéma':'100% cinema','100% Romance':'100% romance','Box Office Thriller':'box office thriller','Box Office Action':'box office action','Box Office Drama':'box office drama',
 'Shadowz':'shadowz','Runtime France':'runtime','Shark TV':'shark tv','Dragon TV':'dragon tv','Monstres et Créatures TV':'monstres et creatures tv','Brefcinema':'brefcinema','Allociné':'allocine','TF1 Séries Films':'tf1 series films','Action':'action'},
 SERIES:{
 'Un Village Français':'(itv )?un villages? francais','Ma sorcière bien-aimée':'ma sorciere bien-aimee','Sony One Blacklist':'(sony one )?blacklist','BBC Drama France':'bbc drama( france)?','BBC Series France':'bbc series','Les Détectives':'les detectives','Crime - Rakuten TV':'crime - rakuten tv',
 '12 Monkeys':'12 monkeys','Fréquence Novelas':'(zylo )?frequence novelas','Passion Novelas':'passion novelas','Tele.Novela':'tele\\.novela','Les riches pleurent aussi':'les riches pleurent aussi','Les Changements du Destin':'les changements du destin','Soap':'soap',
 'FilmRise Séries':'filmrise (serie populaire|series( france)?)','FilmRise Binge Watch':'filmrise binge watch( france)?','Degrassi':'(filmrise )?degrassi( ?:? la nouvelle generation)?','Les Routes du Paradis':'(filmrise )?les routes du paradis','Z Nation':'(filmrise )?z nation( france)?',
 'Un si grand soleil':'un si grand soleil','Plus belle la vie':'plus belle la vie','Génération Sitcoms':'generation sitcoms','Rookie Blue':'rookie blue','Alerte Cobra':'alerte cobra','Rex, chien flic':'rex(, chien flic)?','Crime District':'crime district'}}
WANT={k:{n:re.compile(f'(?:{p})$') for n,p in d.items()} for k,d in WANT.items()}
NOTFILM=re.compile(r'animationvideophoto|webtv',re.I)
PLUTO={'Cinéma':FILM,'Séries Policières':SERIES,'À Binge-Watch':SERIES,'100% Français':SERIES}          # groups of Pluto TV France
PLUTO_ALSO={'Coeur Océan':SERIES,'Sœur Thérèse.com':SERIES}
SAMSUNG={'Cinéma':FILM,'Séries TV':SERIES,'Crime':SERIES}                                              # and of Samsung TV Plus France
NOT=re.compile(r'charme|trailers|bollywood|k-drama|c-drama|zee one|animated|h2o|homicide|docs crime|love crime|intocrime|enquetes|accuse|pluto tv',re.I)   # adult, Asian, children's and documentary channels
LG='https://raw.githubusercontent.com/joaquinito2036-rgb/iptvfast/main/output/lgchannels_fr.m3u'       # LG Channels France; only names in WANT are used
FREE=re.compile(r'^https://[\w.-]+\.(amagi\.tv|wurl\.com|wurl\.tv|rakuten\.tv|ottera\.tv|cloudfront\.net|amazonaws\.com|funkechannels\.de|jmp2\.uk)/|^https://jmp2\.uk/')
def bare(n):
    n=re.sub(r'\s*(\((\d+[pi]|SD|Ⓖ)\)|\[[^\]]*\])','',n.replace('’',"'")); n=re.sub('[\u24b6-\u24e9]','',n); return re.sub(r'\s+',' ',re.sub(r'^\d{3} ','',n)).strip()
def french(n):
    """(group, name shown) for a channel of a French list, or None."""
    f=flat(bare(n))
    return next(((k,w) for k,d in WANT.items() for w,p in d.items() if p.match(f)),None)
def tidy(u):
    """Drops the advertising fields that a TV would fill in."""
    b,_,q=u.partition('?'); q='&'.join(p for p in q.split('&') if p and '[' not in p and not re.match(r'ads\.(content|channel|xumo_(content|provider|stream))',p)); return b+('?'+q if q else '')
def pluto(S): return json.load(gzip.open(S+'PlutoTV.json.gz'))['regions']
def sources(S,parse):
    """(group, channel) for every free French film and series channel."""
    def e(name,url,logo='',i='',sub=''): return dict(name=name,id=i,logo=logo,group='',ua='',ref='',url=url,fr=sub or name)
    for i,c in pluto(S)['fr']['channels'].items():
        n=re.sub(r'\s+',' ',c['name'].replace('’',"'")).strip(); g=PLUTO.get(c.get('group')) or PLUTO_ALSO.get(n)
        if g and not c.get('license_url') and not re.search('charme',n,re.I): w=french(n); yield g,e(w[1] if w and w[0]==g else n,f'https://jmp2.uk/plu-{i}.m3u8',c.get('logo') or '')
    T=json.load(gzip.open(S+'SamsungTVPlus.json.gz')); tv=T.get('headers',{}).get('user-agent','')
    for i,c in T['regions']['fr']['channels'].items():
        g=SAMSUNG.get(c.get('group')); w=french(c['name'])
        if c.get('license_url') or not g or not w and (NOT.search(flat(c['name'])) or g==SERIES): continue
        yield (w[0] if w else g),dict(e(w[1] if w else bare(c['name']),f'https://jmp2.uk/stvp-{i}.m3u8',c.get('logo') or ''),ua=tv)
    lists=[S+'repo/iptv/streams/fr_rakuten.m3u',S+'repo/iptv/streams/fr_samsung.m3u',S+'lg_fr.m3u','french.m3u']
    for p in lists:
        try: L=parse(p)
        except (OSError,AssertionError): continue
        for x in L:
            w=french(x['name']); u=tidy(x['url'])
            if w and FREE.search(u): yield w[0],e(w[1]+(re.search(r' \(\d+[pi]\)',x['name']) or [''])[0]+(' [Geo-blocked]' if 'geo-blocked' in x['name'].lower() else ''),u,x['logo'],x['id'],w[1])
# the rest, by country
LAND={'us':'USA','uk':'UK','gb':'UK','ca':'Canada','fr':'France','es':'Spain','it':'Italy','mx':'Mexico','dk':'Denmark','no':'Norway','se':'Sweden'}
OTHER='Other countries'; NORDIC={'Denmark','Norway','Sweden'}
WHERE={}
def places(e,S):
    """The countries whose Pluto TV carries this channel."""
    if not WHERE:
        for r,v in pluto(S).items():
            for i in v['channels']: WHERE.setdefault(i,[]).append(r)
        WHERE['']=[]
    m=re.search(r'plu-([0-9a-f]{24})',e['url']); return WHERE.get(m[1],[]) if m else []
def country(e,S):
    r=places(e,S)
    c=next((x for x in('us','gb','ca','fr','es','it','mx','dk','no','se') if x in r),None)
    if not c:
        m=re.search(r'stvp-([A-Z]{2})',e['url']); c=m and m[1].lower()
    if not c:
        n=flat(e['name']); c='uk' if re.search(r'\buk\b|united kingdom',n) else e['id'].partition('@')[0].rpartition('.')[2].lower()
    l=LAND.get(c,OTHER); return 'Nordic countries' if l in NORDIC else l
