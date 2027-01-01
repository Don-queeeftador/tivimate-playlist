"""Free channels that only play in the United States, from the services' own lists. LIST says where each one goes:
name | group | its guide (service and channel number) | logo, when the service's own list has none | what it is, for channels without a guide.
To take a channel out, put its name in SKIP. A new channel in those services is put in a group by the kind the service gives it."""
import glob,json,gzip,re
FILES='us_samsung us_firetv us_tubi us_cineversetv us_glewedtv us_roku'.split()
ONLY={'us_pbs':'pbs national east','us_turner':'adult swim'}       # only these from the lists with many local or paid channels
# left out: the same shows are already in the list under another name, or the link is broken
SKIP={'dog whisperer with cesar millan','bbc top gear','adult swim mr. pickles','adult swim superjail'}
# not wanted: Spanish, local news, shopping, screensavers and test cards
NOT=re.compile(r"espa[nñ]ol|telemundo|noticias|estrella|charlotte|deal zone|fireplace|vibes|\btest \d|envoy fast|william's stream|\bnba\b",re.I)
FREE=re.compile(r'\.(akamaized\.net|amagi\.tv|cloudfront\.net|wurl\.tv|wurl\.com|tubi\.io|turner\.com|frequency\.stream|pbs\.org)/',re.I)
AS='https://upload.wikimedia.org/wikipedia/commons/thumb/e/e4/Adult_Swim_2003_logo.svg/960px-Adult_Swim_2003_logo.svg.png'
SP='11 Sports'; EN='13 Entertainment'; MO='14 Movies | USA'; SE='15 Series | USA'; UK='15 Series | UK'; NE='16 News - US'; BU='19 Business'; DO='21 Documentaries'; AN='22 Anime'; TO='23 Animation'; KI='24 Kids'
KIND={'Sports & Outdoors':SP,'Motor Sports':SP,'Movies':MO,'News & Opinion':NE,'Nature, History & Science':DO,'Kids':KI,'Home & Food':EN,'Lifestyle & Pop Culture':EN,'Music':'12 Music'}
LIST={}
for l in f"""Outside TV|{SP}|samsung.USAJ3504707A
Torque|{SP}|samsung.USBB5200027Z5
WBTV HBO Boxing|{SP}|tubi.400000083|https://canvas-lb.tubitv.com/opts/WGHcNsnAV2ZzZQ==/85396ad7-4f62-4df1-a6a6-433b0e027106/CHgQeDoFMS4xLjlAAQ==
America's Test Kitchen|{EN}|samsung.USBA3800002KI
BYU TV|{EN}|samsung.US410000230
Conan O'Brien TV|{EN}|samsung.USBD120001614
FailArmy|{EN}|samsung.USAJ3504702A
FGTEEV|{EN}|roku.e63d49e8acd7557596d091b3fa262999|https://images.sr.roku.com/idType/roku-trc/context/trc/id/e63d49e8acd7557596d091b3fa262999/https%3A%2F%2Fimage.roku.com%2Fbh-uploads%2Fproduction%2FinfoHUDLogo%2F1716490196649_FGTeeV_HUD_logo_260x147.png
Jamie Oliver|{EN}|samsung.USBC4400016CL
Million Dollar Dream Home|{EN}|samsung.US300067FX
Mythical 24/7|{EN}|samsung.US2900008FP
PBS National East|{EN}||https://i.imgur.com/8c8isLj.png
Property & Reno|{EN}|info||Buying, selling, renovating and restoring homes.
Rovr Pets|{EN}|samsung.USBC2400024FN
Supermarket Sweep|{EN}|samsung.USBC44000087O
Tastemade|{EN}|samsung.USBD7000189R
Tastemade Home|{EN}|samsung.USBC3200022W6
Tastemade Travel|{EN}|samsung.USBD700017WC
The Pet Collective|{EN}|samsung.USAJ3504704A
Tony Robbins|{EN}|samsung.US370001124
WBTV How To|{EN}|tubi.715952|https://canvas-lb.tubitv.com/opts/762KTCjtPl2nNw==/e7c157ef-0e36-4131-9218-f27076ce26f4/CHgQeDoFMS4xLjlAAQ==
WBTV In The Garage|{EN}|tubi.400000073|https://canvas-lb.tubitv.com/opts/i8bjHzfbFfhq1A==/8ec6200b-cbe1-4e2b-9883-24a37f5f4ab7/CHgQeDoFMS4xLjlAAQ==
WBTV Paws and Claws|{EN}|tubi.715939|https://canvas-lb.tubitv.com/opts/Xy_fFJ2HP2eLiA==/9aa4b3ac-db29-4a50-9c78-973cdeb2bed6/CHgQeDoFMS4xLjlAAQ==
WBTV Sweet Escapes|{EN}|tubi.715938|https://canvas-lb.tubitv.com/opts/FZ3_BVJbTDY7uA==/db730c00-68a8-4147-bbab-a07b081c3179/CHgQeDoFMS4xLjlAAQ==
WBTV Welcome Home|{EN}|tubi.715945|https://canvas-lb.tubitv.com/opts/DuU9Cn6o7BqCBg==/2f1fd1c5-7bdc-475f-841f-9a2a9f3ae75b/CHgQeDoFMS4xLjlAAQ==
Adult Swim Daily Live Action|{EN}|info|{AS}|Adult Swim's live-action shows, one after another.
Adult Swim Dream Corp LLC|{EN}|info|https://i.imgur.com/TSuWOBP.png|Every episode of Dream Corp LLC, one after another.
Adult Swim Off The Air|{EN}|info|https://i.imgur.com/X2qhBpO.png|Every episode of Off the Air, one after another.
Adult Swim Tim and Eric|{EN}|info|{AS}|Tim and Eric's comedy shows, one after another.
Cinevault Westerns|{MO}|samsung.USAK3508709A
Lifetime Movie Favorites|{MO}|samsung.USBB5200019FO
Miramax Channel|{MO}|samsung.US18000163F
National Lampoon|{MO}|samsung.US1800015K5
Shades of Black|{MO}|samsung.USBC1000004G8
WBTV At the Movies|{MO}|tubi.715950|https://canvas-lb.tubitv.com/opts/xAQ95D6WQgEvXg==/fa937ce5-3630-46c4-bdd6-e48132ffdd50/CHgQeDoFMS4xLjlAAQ==
WBTV Classic Cinema|{MO}|tubi.400000069|https://canvas-lb.tubitv.com/opts/XVod67K_ugYtJw==/0e4ed995-2f32-48bb-a0f5-c0082c66f37e/CHgQeDoFMS4xLjlAAQ==
Wild West TV|{MO}|samsung.US4500003B0
American Crimes|{SE}|samsung.USBD42000250Q
American Pickers by History|{SE}|samsung.USBD3500041ZF
Bring It!|{SE}|samsung.USBD17000040J
Caught on Tape|{SE}|samsung.US700007CV
Cheaters|{SE}|samsung.USBD3500031F3
Crime & Justice|{SE}||https://tvpnlogopeu.samsungcloud.tv/platform/image/sourcelogo/vc/00/02/34/GBBD260000189_20250107T030614SQUARE.png|True crime: investigations, trials and the people behind them.
Crime 24/7|{SE}|samsung.USAK3508703A
Dance Moms|{SE}|samsung.USBC3900021HS
Dungeons & Dragons Adventures|{SE}|samsung.US3400005I4
Forged In Fire|{SE}|samsung.USBD2700014QW
Intervention by A&E|{SE}|samsung.USBD3500040WX
Kitchen Nightmares|{SE}|samsung.USBA3000042O6
Little Women LA|{SE}|samsung.USBD170000771
Matched Married Meet|{SE}|samsung.USBC440000193
Mountain Men|{SE}|samsung.USBD17000051M
Pawn Stars|{SE}|samsung.US300003S3
Project Runway|{SE}|samsung.USBB3500004RC
Real Crime|{SE}||https://tvpnlogopus.samsungcloud.tv/platform/image/sourcelogo/vc/00/02/34/AUBA4800005HB_20260812T042739SQUARE.png|True crime documentaries and series.
Road Renegades|{SE}|samsung.US700002ZB
Storage Wars LA|{SE}|samsung.USBD1700006T2
Swamp People|{SE}|samsung.USBD2700013UK
The Curse of Oak Island|{SE}|samsung.US300002BE
The First 48|{SE}|samsung.US3300011V9
World’s Most Evil Killers|{SE}|samsung.USBC1000002NP
WBTV Chasing Criminals|{SE}|tubi.400000074|https://canvas-lb.tubitv.com/opts/eRrzABhCqX5_Lw==/9f0a41fe-3e4d-44cf-ab49-e27914cdd8c1/CHgQeDoFMS4xLjlAAQ==
WBTV Crime scenes|{SE}|tubi.715949|https://canvas-lb.tubitv.com/opts/HsA80vuoV4SktQ==/4f7b9117-d773-4dbc-a9e2-4bb77bae1126/CHgQeDoFMS4xLjlAAQ==
WBTV Family Unscripted|{SE}|tubi.715948|https://canvas-lb.tubitv.com/opts/g-TnN7dezapq7Q==/6ea6276d-0cdb-4348-a68f-5b6cc575c8cb/CHgQeDoFMS4xLjlAAQ==
WBTV Generation Drama|{SE}|tubi.400000070|https://canvas-lb.tubitv.com/opts/95HEwdQAa2iY7A==/6e4b7a38-ccc1-4f1f-b4ce-626221c91a06/CHgQeDoFMS4xLjlAAQ==
WBTV Ghosts are Real|{SE}|tubi.715951|https://canvas-lb.tubitv.com/opts/RkmPNUN41gLzWg==/f0784641-0d22-4eb3-88a2-f2854aa235f9/CHgQeDoFMS4xLjlAAQ==
WBTV Living With Evil|{SE}|tubi.400000067|https://canvas-lb.tubitv.com/opts/edxSmlIDu3pWYA==/e4f84ab2-4935-4063-ad29-cc852b91e3b7/CHgQeDoFMS4xLjlAAQ==
WBTV Love and Marriage|{SE}|tubi.715947|https://canvas-lb.tubitv.com/opts/QVwlsOJ3Ig8OfA==/7b9a7209-d8b1-4c1e-9132-0407a473ed8f/CHgQeDoFMS4xLjlAAQ==
WBTV Nikita|{SE}|tubi.400000071|https://canvas-lb.tubitv.com/opts/-Qup7p-9U8QS9Q==/bf6f69f6-4495-4bc2-94f9-fd91877e36f0/CHgQeDoFMS4xLjlAAQ==
WBTV The FBI|{SE}|tubi.400000066|https://canvas-lb.tubitv.com/opts/aHkRMXjL2FQbvg==/44ac2d3a-3a63-46f3-badb-fe3f8afa7600/CHgQeDoFMS4xLjlAAQ==
WBTV Unique Lives|{SE}|tubi.715942|https://canvas-lb.tubitv.com/opts/a6d1zbKRNg80Ug==/7e6e7cce-6d2b-45ce-a1b3-053aa98bfec6/CHgQeDoFMS4xLjlAAQ==
Antiques Road Trip|{UK}||https://tvpnlogopus.samsungcloud.tv/platform/image/sourcelogo/vc/00/02/34/AUBD41000051D_20260812T044136SQUARE.png|Antiques experts travel around Britain, hunting for bargains to sell at auction.
BBC Drama|{UK}|roku.b303cec301d263aec839829966112628|https://images.sr.roku.com/idType/roku-trc/context/trc/id/b303cec301d263aec839829966112628/https%3A%2F%2Fimage.roku.com%2Fbh-uploads%2Fproduction%2FinfoHUDLogo%2F1794003987416_ROKU_BBC_DRAMA_HUD_LOGO_260x147.png
BritBox Mysteries|{UK}|samsung.US3700007E4
The Young Turks|{NE}|samsung.USBA30002142
Dateline 24/7|{SE}||https://i.imgur.com/8mAJuut.png
Entrepreneur TV|{BU}|info|https://i.imgur.com/isRfHYZ.png|Shows for founders and small-business owners, from Entrepreneur magazine.
Ancient Aliens|{DO}|samsung.US3300010F5
BBC Earth|{DO}|samsung.USBD1700001RW
Clarity 4K|{DO}|samsung.USBA3800005NI
History 365|{DO}|samsung.USBD35000428O
Love Nature 4K|{DO}|samsung.USBA3400003IP
MagellanTV TV Now|{DO}||https://i.imgur.com/gEraSp5.png|History, science, nature and space documentaries.
Modern Marvels Presented by History|{DO}|samsung.USBB5200025DO
Real Disaster Channel|{DO}||https://tvpnlogopus.samsungcloud.tv/platform/image/sourcelogo/vc/00/02/34/AU320000150_20261026T043943SQUARE.png|Mayday: Air Disaster and other disaster documentaries.
Samsung Wild Life|{DO}|samsung.USBA3000043LH
The Jack Hanna Channel|{DO}|samsung.USBC2100009GT
The UnXplained with William Shatner|{DO}|samsung.US700011JL
Universe Mysteries Solved|{DO}|samsung.US900001CX
WBTV Mysterious Worlds|{DO}|tubi.715946|https://canvas-lb.tubitv.com/opts/CqSYtT2lYvQOPQ==/686ca4a9-30ac-42d6-bdbf-70199f7912d9/CHgQeDoFMS4xLjlAAQ==
WBTV Travel and Adventure|{DO}|tubi.400000068|https://canvas-lb.tubitv.com/opts/dnrWe24DU2G4iw==/d2ad86e1-c1b3-4758-abec-a75aabd439d0/CHgQeDoFMS4xLjlAAQ==
Adult Swim Toonami|{AN}|info|{AS}|Toonami's anime and action cartoons, one after another.
Pokémon|{AN}|samsung.US5100003NU
Adult Swim Daily Animated|{TO}|info|{AS}|Adult Swim's cartoons for grown-ups, one after another.
Adult Swim Squidbillies|{TO}|info|{AS}|Every episode of Squidbillies, one after another.
Transformers|{TO}|samsung.US29000168D
Power Rangers|{KI}|samsung.US2900012T8""".split('\n'):
    a=(l.split('|') if ' | ' not in l else [x.replace('~',' | ') for x in l.replace(' | ','~').split('|')])+['']*3; LIST[a[0].casefold()]=a[1:5]
RENAME={'MagellanTV TV Now':'MagellanTV Now','WBTV Unique Lives':'WBTV Strangely Addicting','FGTEEV':'FGTeeV','WBTV Crime scenes':'WBTV Crime Scenes'}
def about():
    """{guide id: description} for the channels without a guide."""
    return {'info.'+key(n):a[3] for n,a in LIST.items() if a[1]=='info'}
def tubi(): return [a[1][5:] for a in LIST.values() if a[1].startswith('tubi.')]
def key(n): return re.sub(r'[\W_]+','',n.casefold())
def more(S,parse,flat):
    """(group, channel) for every channel above that the services list today."""
    svc={k:json.load(gzip.open(S+f+'.json.gz'))['regions']['us']['channels'] for k,f in(('samsung','SamsungTVPlus'),('pluto','PlutoTV'))}
    named={key(x['name']):(i,x) for i,x in svc['samsung'].items()}
    for f in[*FILES,*ONLY]:
        for p in glob.glob(S+f'repo/iptv/streams/{f}.m3u'):
            for e in parse(p):
                n=re.sub(r'\s*(\([^)]*\)|\[[^\]]*\])','',e['name']).strip()
                if 'geo-blocked' not in e['name'].lower() or NOT.search(n) or n.casefold() in SKIP or not FREE.search(e['url'].split('?')[0]+'/') or f in ONLY and not flat(n).startswith(ONLY[f]): continue
                g,i,logo,_=LIST.get(n.casefold(),('','','','')); x=None
                if not g and key(n) in named: j,x=named[key(n)]; g=KIND.get(x.get('group'),SE); i='samsung.'+j
                s,_,c=i.partition('.'); x=x or svc.get(s,{}).get(c) or {}
                yield g or EN,dict(e,name=RENAME.get(n,n)+''.join(re.findall(r' \(\d+[pi]\)',e['name'])),logo=logo or x.get('logo') or e['logo'],gid='info.'+key(n) if i=='info' else i or ('' if e['id'] else f'name.{key(n)}.us'),late=1)
