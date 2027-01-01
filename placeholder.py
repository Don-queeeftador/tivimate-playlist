"""Spots links that play a stand-in picture instead of programmes, such as a holiday fireplace or a "subscription required" card.
checker.py only sees that video arrives, so this looks at one frame with ffmpeg and compares it with the pictures below.
A channel comes back by itself once its link shows something else. If ffmpeg is missing, nothing is left out."""
import re,shutil,subprocess
SUSPECT=re.compile(r"^(now|that'?s) ?(\d0'?s|rock|music|christmas|xmas)",re.I); HOSTS=re.compile(r'//cdn\.mycloudstream\.io/|//c\.mjh\.nz/abc-tv-plus|//rcavlive\.akamaized\.net/')
W,H=32,18; CLOSE=10                                   # same picture: average difference of about 1; other channels: 30 or more
PICTURES={                                            # 32x18 greyscale, one byte per pixel
 'fireplace video instead of programmes':'423e3a4b3436392f4244363749483a373a413237453f4346484131415c6a6864494f3c2b2730272d3a341a3a3b283b2e242d32482e1d2625353b3635323b6f6f4f6d392c392125242727281c608d3b3f92541e579249373d3f403d404f616c7841453f4c482f3134363935202471501a5e7722237676475051504b5994836b5c2d38444b4e302f3326282317181716191f1d1418242f312b29494068a2804d422c334750553a313e3d3f36201a241a172d291d194058594729564176a572363727234e52583e354244463e321e262722243032203056614f2c594371a355242b31293954583e364144502c0d0a0c0f100f110d0b0a0f4a5f30533e69945234593329364b543f333e4d574211080e111617140f0a06134e57304f3a626f302f2c144f373f4f3f343e434f511b101c2044632219130c215252314d3754522e1e21231d2c2d3c3b363e5360682d16295d679c474a1c123257432f44313f3639202421213e3b3338343c4e616d3b204fa18dae7f9b2b1940644c3138292b24283e1e151722363b35303b4a596b4433716e6c9a4863491d4561492d2f252b2d1b40192a2b48243e362d37455a5a302a4647495967352f212f513f292b2021352022292519272e2b2c2e37445343111823223f4b321a1c1014443c26281f24342c2d1b0b20283d3146452e424c3a13151e2a32332e24150e0d363021222d5a4c39100f212021635c5f643e53565956615f68747c7a6d615a5958473529302b39452c2a331e11544f585a39454f464a4c40464e4f514b5057504e432a1b231c1f202a31',
 'subscription card instead of programmes':'010101010101010101010100000000000000000101010101010101010101010101010101010101010101000000000000000000000101010101010101010101010101010101010101000694b5b3b3b3b3b3b3b65000010101010101010101010101010101010101010007d9ffffffffffffffff7200010101010101010101010101010101010101010007d2fffefffefeffffff6e00010101010101010101010101010101010101010007d0f9f8f7f9f8f0dafd6e00010101010101010101010101010101010101010008ced4cbccd1d0b08bea7000010101010101010101010101010101010101010007d1f3d691948d9fcaf86f00010101010101010101010101010101010101010007d2fff6d2d9d6eaffff6e00010101010101010101010101010101010101010007d3fffffffffffefcff6e00010101010101010101010101010101010101010007daffffffffffffffff7200010101010101010101010101010101020100000002748f8e8d8e8e8e8e903c00010000000003020101010101010100002938372e3831201b292729281e2b312f2d3d3b453b000001010101010101242e465149485241473158584a46473c4139403d5459473b3a08010101010101263131292a2c2a262f1d232f303241251916271f2c2f23393707010101010101000000000000000000000000000000000000000000000000000001010100000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000',
 'notice instead of programmes (stream unavailable)':'1a1b1c1c1d1d1d1c1a1a1b1b1c1c1d1c1d202021212222221f2020212122232320202224222223211f1e1f1f1f22221f202628282829292928262528292a2b2c1f1f20212f30272522352f2c3526242c27262d31332d2e31302d3c2d282a2b2b1f201e174b917a6e65858c767e7c65867b85866f8272857a8786957627292b2b20201f1a1e2723303327282d647672708b81907e3d3035303331343d272a2b2b20201f1b1a1a1d1e1e1f1e214f5257505659565c3627292a2a2a2626282b2b2c20201f1c1c1c1f20202020211c191b1d1d1d1e22292a2b2b2b2b2a29292b2c2c20201f1c1c1e2020201d191b1b2f21202020212429292a2b2c2c2b29292b2c2c2122211d1d1f20201d3e7878614e393a44474c3d463e3a292c2c2c2a2a2b2c2d2222211d1e2020201969d5b3b2585d5d6d797d646d6c3a2a2c2c2c2b2a2c2c2d2223221d1f2020211d4f9f96804146464a574d484a582c2c2c2c2d2d2b2c2d2e2323221f2021222222211e1e1f2222232323242526292c2c2c2d2d2d2c2d2d2e2324231f2122222323222122222323242425262627292b2b2d2d2d2d2e2d2e2f24242320222323222a353535363336353333393736363b332c2d2e2f2f2e2f2f24242422232323232f3f3d3a413d3c3b3a404140404146342c2e2f2f2f2f2f302525252323242424282a28272a2c292a2a2c2c2d2c2e2f2e2e2f2f2f2f2f303026262625252626262524242525272727282929292a2a2b2f30303030303131311d1e1e1d1d1d1e1e1d1d1d1d1e1f1f2021212121212222242525252526262627',
 'notice instead of programmes (not available here)':'fffffffffffffffffffffffffffffffffffffffffffffffffffffffffee3fafffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff1ecfffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff9ecfffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffefffffffffffffffffffffffffffbfdfffffffffffeffffffffffffffffffffffffffffffffffffffffffffffffaa8f93a9b49f8bc8ffffffffffffffffffffffffffffffffffffffffffffffffb495868a899181c2fffffffffffffffffffffffffffffffffffffffffffff7f8f6fbfafbfbfefff9f7fafffffffffffffffffffffffffffffffffffffffdd0c5c2c8c2c4cacccec9c2d2ffffffffffffffffffffffffffffffffffffffffdbcec2c9c8d4dac1d1cdbbe8ffffffffffffffffffffe8ecf9fffffffffffffff7d5ccd4cbd6d1cdcac5e3f9fffffffffffffffffffff9f1e3edffffffffffffffe8daded7e0dbdad9d7f2fffffffffffffffffffffffffffee5effffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffee3fbfffffffffffffffffcbbb9fcffffffffffffffffffffffffffffffffffffeef1fffffffffffffffff37d7bf3fffffffffffffffbf2eeedf0f8fffffffffff4ecfffffffffffffffffedfdefefffffffffffeebe6eff6f7f2e9e8fffffffff3ecfffffffffffffffffffffffffffffffffce6f0fffffffffffffaffffffffebf2ffffffffffffffffffffffffffffffffe9f2fffeffffffffffff',
}
PICTURES={k:bytes.fromhex(v) for k,v in PICTURES.items()}
def frame(e,ua,secs=40):
    c=['ffmpeg','-v','error','-nostdin','-user_agent',e['ua'] or ua]
    if e['ref']: c+=['-headers',f"Referer: {e['ref']}\r\n"]
    c+=['-i',e['url'],'-map','0:v:0','-vf',f'scale={W}:{H},format=gray','-frames:v','1','-f','rawvideo','-']
    try: d=subprocess.run(c,capture_output=True,timeout=secs).stdout
    except (subprocess.TimeoutExpired,OSError): return None
    return d if len(d)==W*H else None
def match(d):
    for name,p in PICTURES.items():
        if sum(abs(a-b) for a,b in zip(d,p))/len(p)<CLOSE: return name
def all_or_none(links):
    """One company runs the SUSPECT channels and swaps them all at once. Some links open with an advert, which hides the picture
    from a single look, so when a third or more of the links show the stand-in, all of them are left out."""
    L=[e for e in links if SUSPECT.match(e['name']) and (not e['why'] or e.get('standin'))]; seen=[e for e in L if e.get('standin')]
    if L and len(seen)*3>=len(L):
        for e in L: e['why']=seen[0]['standin']
    return len(seen),len(L)
def test(e,ua):
    """The reason to leave the link out, or None."""
    if not (SUSPECT.match(e['name']) or HOSTS.search(e['url'])) or not shutil.which('ffmpeg'): return None
    d=frame(e,ua) or frame(e,ua)
    if d:
        m=match(d)
        if m: e['standin']=m
        return m
    return 'picture could not be read' if SUSPECT.match(e['name']) else None     # all their links carry the same video, so don't trust one that can't be checked
