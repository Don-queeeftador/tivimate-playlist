"""Which parts of the world to leave out of the playlist. Edit these lists to change it."""
import csv,re
OUT={
 'Eastern Europe':'AL AM AZ BA BG BY CZ EE GE HR HU LT LV MD ME MK PL RO RS RU SI SK UA XK',
 'South America':'AR BO BR CL CO EC FK GF GY PE PY SR UY VE',
 'Germany':'DE',
 'Asia':'AF BD BN BT CN HK ID IN JP KG KH KP KR KZ LA LK MM MN MO MV MY NP PH PK SG TH TJ TL TM TW UZ VN',
 'Middle East':'AE BH EG IL IQ IR JO KW LB OM PS QA SA SY TR YE'}
# languages of those regions, for channels made for them but based elsewhere (e.g. a Russian channel run from France)
SPOKEN={
 'Eastern Europe':'rus ukr bel pol ces cze slk hun ron rum bul srp hrv bos slv mkd mak sqi alb lit lav est kat hye aze cnr hbs crh',
 'Germany':'deu ger gsw nds',
 'Asia':'zho chi yue cmn nan wuu jpn jap kor vie tha ind msa may fil tgl ceb mya khm lao mon hin urd pan ben tam tel mal kan mar guj ori asm bho nep sin sat kok snd mai kas dzo div pus uzb kaz kir tuk tgk uig bod tib',
 'Middle East':'ara fas per prs heb tur kur ckb kmr'}
AFRICA=set('DZ LY MA TN MR SD SO TD DJ KM ER NG KE ZA CI CM SN GH'.split())     # Arabic channels from Africa stay
LATIN={'r/LATAM','r/HISPAM','r/LAC','r/SOUTHAM'}
WHERE={c:r for r,l in OUT.items() for c in l.split()}; TALK={l:r for r,s in SPOKEN.items() for l in s.split()}
WORLD={'Albania':'AL','Armenia':'AM','Azerbaijan':'AZ','Bosnia and Herzegovina':'BA','Bulgaria':'BG','Belarus':'BY','Czech Republic':'CZ','Estonia':'EE','Georgia':'GE','Croatia':'HR','Hungary':'HU','Lithuania':'LT','Latvia':'LV','Moldova':'MD','Montenegro':'ME','North Macedonia':'MK','Poland':'PL','Romania':'RO','Serbia':'RS','Russia':'RU','Slovenia':'SI','Slovakia':'SK','Ukraine':'UA','Kosovo':'XK',
 'Argentina':'AR','Brazil':'BR','Chile':'CL','Peru':'PE','Paraguay':'PY','Venezuela':'VE','Germany':'DE','Austria':'DE','China':'CN','Hong Kong':'HK','Indonesia':'ID','India':'IN','Japan':'JP','North Korea':'KP','South Korea':'KR','Kazakhstan':'KZ','Mongolia':'MN','Macau':'MO','Taiwan':'TW','Turkmenistan':'TM',
 'United Arab Emirates':'AE','Egypt':'EG','Israel':'IL','Iraq':'IQ','Iran':'IR','Lebanon':'LB','Qatar':'QA','Saudi Arabia':'SA','Turkey':'TR'}
NAMED=[(re.compile(p,re.I),r) for p,r in ((r'latin ?america|\blat ?am\b|latinoam[eé]rica','South America'),(r'middle east|\barabia\b|\barabic\b','Middle East'),(r'\basia\b','Asia'),(r'\bCEE\b|\badria\b|\b(ukraine|poland|romania|hungary|russia|czechia|bulgaria)\b','Eastern Europe'),(r'\b(brazil|brasil|argentina|colombia|chile|peru|venezuela)\b','South America'))]
KEEP_WORLD={'USA','UK','France','Switzerland','Canada'}      # the only countries that get a "World | ..." group; every other one is left out
# Only channels in French or English. The Trace and African groups, picked by hand, are left as they are.
SPEAK={'fra','eng'}; PICKED=('12 Music - Trace and Caribbean','14 African Movies & Series')
NOTFROM=set('IT MX ES PT DK NO SE FI IS NL GR CY AT AD SM'.split()); HOME={'us','gb','ca','fr'}      # countries to leave out, and the Pluto TV countries to keep
OTHERTALK=re.compile(r'espa[nñ]ol|deportes|noticias|\brtve\b|telemundo|univision|\bvix\b|combate|bar[cç]a 24|real madrid|\been\b|dfb play|peer tv|zona fox',re.I)      # for channels whose language isn't on file
def language(group,e,langs,places):
    """True for a channel that isn't in French or English. `places` are the countries whose Pluto TV carries it."""
    if e.get('fr') or group in PICKED: return False
    if re.search(r'\brsi la \d|en espa[nñ]ol|\bespa[nñ]ol\b|(flow|vevo|romance) latino|latin pop',e['name'],re.I): return True
    if langs: 
        if not SPEAK&set(langs) or group[:2]>'10' and langs[0] not in SPEAK: return True      # your country groups may mix in a local language
    elif OTHERTALK.search(e['name']): return True
    if places: return not HOME&set(places)
    return e['id'].partition('@')[0].rpartition('.')[2].upper() in NOTFROM
AREA={}; REGION={}
def load(folder):
    for r in csv.DictReader(open(folder+'feeds.csv',encoding='utf-8')):
        i=r['channel'].casefold(); a=r['broadcast_area'].split(';'); AREA[i+'@'+r['id'].casefold()]=a
        if r['is_main'].upper()=='TRUE': AREA[i]=a
    for r in csv.DictReader(open(folder+'regions.csv',encoding='utf-8')): REGION[r['code']]=r['countries'].split(';')
def left_out(group,e,langs):
    """The region a channel is left out for, or None to keep it."""
    if group.startswith('World | '):
        n=group[8:].split(' (')[0]; c=WORLD.get(n)
        if c: return WHERE[c]
        if n not in KEEP_WORLD: return 'Other countries'
    if group=='17 News (Arabic)': return 'Middle East'
    for p,r in NAMED:
        if p.search(e['name']): return r
    i=e['id'].casefold(); c=i.partition('@')[0].rpartition('.')[2].upper(); c={'UK':'GB'}.get(c,c) if len(c)==2 else ''
    mine=group[:2] in('01','02','03','04','05','06','07','08','09','10')          # the African and French-speaking groups you chose
    if langs and langs[0] in TALK and not (langs[0]=='ara' and c in AFRICA) and not (mine and {'fra','eng'}&set(langs)): return TALK[langs[0]]
    if group[:2]=='10' and (langs[:1]==['deu'] or c=='DE'): return 'Germany'
    if mine: return None
    if c in WHERE and not (c=='DE' and langs): return WHERE[c]                     # .de also marks Pluto TV's other European channels, so go by language there
    a=AREA.get(i) or AREA.get(i.partition('@')[0]) or []
    if LATIN&set(a): return 'South America'
    s={x for p in a if p for x in (REGION.get(p[2:],[]) if p.startswith('r/') else [p[2:4]])}
    if s and s<=set(WHERE): return WHERE[sorted(s)[0]]
    return None
