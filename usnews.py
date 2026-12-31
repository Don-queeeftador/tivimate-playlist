"""National US news channels, all in one group. Local stations are left out. Edit WANT to change the list."""
import re
GROUP='16 News - US'
WANT={                                                 # name shown: other ways the lists write it
 'CNN Headlines':r'cnn headlines','CNN Originals':r'cnn originals','ABC News Live':r'abc news live','CBS News 24/7':r'cbs news( 24/7)?','NBC News NOW':r'nbc news( now)?',
 'LiveNOW from FOX':r'livenow from fox|fox live ?now','FOX Weather':r'fox weather','Scripps News':r'scripps news|newsy','USA TODAY':r'usa today( news)?','Reuters':r'reuters( tv| now| 60)?',
 'BBC News (US)':r'bbc news north america','TODAY All Day':r'today all day','Cheddar News':r'cheddar( news)?','The Hill':r'the hill( tv)?','TYT Network':r'tyt network','Free Speech TV':r'free speech tv',
 'Newsmax 2':r'newsmax ?2','Newsmax TV':r'newsmax( tv)?','OAN Plus':r'oan ?plus',"Real America's Voice":r"(real )?america'?s voice( news)?",'Salem News Channel':r'salem news channel','The First':r'the first( tv)?','Blaze Live':r'blaze live',
 'Bloomberg TV':r'bloomberg( tv)?( us)?','Bloomberg TV+':r'bloomberg tv ?\+','Bloomberg Originals':r'bloomberg originals','Yahoo Finance':r'yahoo!? finance','Court TV':r'court tv','Law & Crime':r'law ?& ?crime( network)?','AccuWeather NOW':r'accuweather now','WeatherNation':r'weathernation( tv)?'}
WANT={k:re.compile(f'(?:{v})$',re.I) for k,v in WANT.items()}
# copies of paid channels, and feeds that belong to paid services or other countries
NOTFREE=re.compile(r'aynaott|usnlive|//\d+\.\d+\.\d+\.\d+|onrender\.com|protv\.ro|antik\.sk|smartplaytv|tangotv|pishow|ektv\.in|skygo|redge\.media|klowdtv|poland',re.I)
def name(e):
    """The channel's name in WANT, or None."""
    if NOTFREE.search(e["url"]+" "+e["id"]): return None
    n=re.sub(r'\s*(\([^)]*\)|\[[^\]]*\])','',e['name'].replace('’',"'")); n=re.sub('[\u24b6-\u24e9]','',n).strip()
    if n.lower()=='bbc news' and (e.get('us') or e['id'].lower().endswith('@northamerica')): return 'BBC News (US)'
    return next((k for k,p in WANT.items() if p.match(n)),None)
