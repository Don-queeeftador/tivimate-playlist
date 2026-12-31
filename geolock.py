"""Channels that only play in one country. Each country has a group, named "25 Geo-locked | UK" and so on.
The USA group holds the ones that pass the test, which runs in the US. The other groups hold channels whose own server refuses visitors
from the US, so nobody has checked that they play: with a VPN in that country they should. Put a name in SKIP to take one out."""
import glob,re
GROUP='25 Geo-locked'
SKIP={'arte','tv5 monde'}                                              # names to leave out, in small letters
BROKEN=re.compile(r'^(channel 4|adult swim (mr\. pickles|superjail))$',re.I)       # copy-protected, or broken video
# more country-locked channels, from the services' own lists: file, country, and which names (None: all)
MORE=[('us_samsung','USA',None),('us_firetv','USA',None),('us_tubi','USA',None),('us_cineversetv','USA',None),('us_glewedtv','USA',None),('us_roku','USA',None),('us_pbs','USA','pbs national east'),('us_turner','USA','adult swim'),
 ('ca','Canada',"cbc (comedy|heartland|kids|murdoch|news explore)|schitt|knowledge network|lcn|ici radio-canada tele$"),('uk','UK','cnbc'),('uk_samsung','UK',None),('uk_bbc','UK','bbc red button 1$'),('fr','France','tv5 ?monde (asia|pacifique)'),('be','Belgium','rtc')]
# not wanted: Spanish, local news, shopping, screensavers, test cards, and copies of paid channels
NOT=re.compile(r"espa[nñ]ol|telemundo|noticias|estrella|charlotte|deal zone|fireplace|vibes|\btest \d|dfb play|envoy fast|william's stream|\bnba\b",re.I)
FREE=re.compile(r'\.(akamaized\.net|akamaihd\.net|amagi\.tv|cloudfront\.net|wurl\.tv|wurl\.com|tubi\.io|turner\.com|bbci\.co\.uk|frequency\.stream|pbs\.org|tv5monde\.com|freecaster\.com|c4assets\.com)/',re.I)
# servers whose "no" means "not in your country" (others say no because of a missing password or a dead link)
LOCKS=re.compile(r'\.(akamaized\.net|akamaihd\.net|amagi\.tv|cloudfront\.net|mangomolo\.com|tv5monde\.com|infomaniak\.com|freecaster\.com|ssl\.fastly\.net|simplestreamcdn\.com|blaze\.tv|skycdp\.com|bidi\.net\.uk|bbci\.co\.uk|c4assets\.com|pbs\.org|mjh\.nz)/',re.I)
LAND={'fr':'France','be':'Belgium','ch':'Switzerland','uk':'UK','gb':'UK','ca':'Canada','au':'Australia','nz':'New Zealand','ie':'Ireland','za':'South Africa','us':'USA'}
AFRICA=set('ci cm sn gh ng ke bf ml ne tg bj ga cg cd gn'.split())
BY={'02 Cameroon':'Africa','01 Ivory Coast':'Africa','03 Senegal':'Africa','04 Ghana':'Africa','05 Nigeria':'Africa','07 Kenya':'Africa','14 African Movies & Series':'Africa','06 South Africa':'South Africa','08 France':'France','09 Belgium':'Belgium','10 Switzerland':'Switzerland'}
def more(S,parse,flat):
    """(group, channel) for the channels in MORE."""
    for f,land,names in MORE:
        for p in glob.glob(S+f'repo/iptv/streams/{f}.m3u'):
            for e in parse(p):
                n=re.sub(r'\s*(\([^)]*\)|\[[^\]]*\])','',e['name']).strip()
                if 'geo-blocked' not in e['name'].lower() and f not in('fr','be') or NOT.search(e['name']) or BROKEN.match(n) or n.casefold() in SKIP or not FREE.search(e['url'].split('?')[0]+'/'): continue
                if names and not re.match(f'(?:{names})',flat(n)): continue
                yield f'{GROUP} | {land}',dict(e,name=re.sub(r'\s*\(HEVC\)','',e['name']))
def locked(e): return e['why'] in('HTTP 403','HTTP 451') and bool(LOCKS.search(re.sub(r'^https?://','.',e['url'].split('?')[0])))
def group(g,e):
    """The geo-locked group for a channel of group g, or None when its country isn't clear."""
    if e['name'].partition(' (')[0].casefold() in SKIP: return None
    if g.startswith(GROUP): return None if g.endswith('| USA') else g       # the test runs in the US, so a refusal there isn't a country lock
    m=re.match(r'(?:World|14 Movies|15 Series) \| (.+)',g); c=e['id'].partition('@')[0].rpartition('.')[2].lower()
    land=BY.get(g) or (m[1] if m and m[1]!='Other countries' else None) or ('Africa' if c in AFRICA else LAND.get(c))
    return f'{GROUP} | {land}' if land and land!='USA' else None
