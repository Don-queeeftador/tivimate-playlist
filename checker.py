"""Tests one stream the way a player would: open the link, follow it to the video, download some of it."""
import re,ssl,socket,threading,time,urllib.request,urllib.error
from urllib.parse import urljoin,urlparse,quote
CTX=ssl.create_default_context(); CTX.check_hostname=False; CTX.verify_mode=ssl.CERT_NONE
OPEN=urllib.request.build_opener(urllib.request.HTTPSHandler(context=CTX))
UA='TiviMate/5.1.6 (Android 11)'
SAFE="%/:=&?~#+!$,;'@()*[]|{}"
class Bad(Exception): pass
def get(url,e,limit,deadline):
    """Returns (first bytes, final url). Reads at most `limit` bytes; whole request must end by `deadline`."""
    left=deadline-time.monotonic()
    if left<=0: raise Bad('timed out')
    h={'User-Agent':e['ua'] or UA,'Accept':'*/*'}
    if e['ref']: h['Referer']=e['ref']
    try:
        with OPEN.open(urllib.request.Request(quote(url,safe=SAFE),headers=h),timeout=min(10,left)) as r:
            d=b''
            while len(d)<limit:
                if time.monotonic()>deadline: raise Bad('timed out')
                c=r.read1(min(16384,limit-len(d)))
                if not c: break
                d+=c
            return d,r.geturl()
    except Bad: raise
    except urllib.error.HTTPError as x: raise Bad(f'HTTP {x.code}')
    except (TimeoutError,socket.timeout): raise Bad('timed out')
    except urllib.error.URLError as x:
        t=str(x.reason); raise Bad('timed out' if 'timed out' in t else 'address no longer exists' if 'Name or service' in t or 'getaddrinfo' in t or 'No address' in t else 'connection failed')
    except Exception as x: raise Bad('broken reply ('+type(x).__name__+')')
def media(d):
    if len(d)<188: return False
    if d[0]==0x47 and (len(d)<377 or d[188]==0x47): return True           # MPEG-TS
    if d[4:8] in(b'ftyp',b'styp',b'moof',b'moov',b'sidx',b'emsg',b'prft'): return True  # fMP4
    if d[:3] in(b'ID3',b'FLV') or (d[0]==0xFF and d[1]&0xE0==0xE0): return True  # audio / flv
    if d[:4]==b'\x1a\x45\xdf\xa3': return True                             # webm / mkv
    i=d.find(b'\x47')                                                     # TS with junk in front
    return 0<=i<4096 and len(d)>i+376 and d[i+188]==0x47 and d[i+376]==0x47
def hls(text,base,e,deadline,depth=0):
    L=[l.strip() for l in text.splitlines() if l.strip()]
    if any(l.startswith('#EXT-X-STREAM-INF') for l in L):
        if depth>2: raise Bad('endless playlist')
        v=[L[i+1] for i,l in enumerate(L[:-1]) if l.startswith('#EXT-X-STREAM-INF') and not L[i+1].startswith('#')]
        err=Bad('empty playlist')
        for u in v[:3]:
            try:
                d,b=get(urljoin(base,u),e,2_000_000,deadline)
                if not d.lstrip(b'\xef\xbb\xbf \r\n').startswith(b'#EXTM3U'): raise Bad('broken playlist')
                return hls(d.decode('utf-8','replace'),b,e,deadline,depth+1)
            except Bad as x: err=x
        raise err
    seg=[l for l in L if not l.startswith('#')]
    if not seg: raise Bad('off air (empty playlist)')
    enc=any(l.startswith('#EXT-X-KEY') and 'METHOD=NONE' not in l for l in L)
    err=None
    for u in dict.fromkeys([seg[-1],seg[len(seg)//2],seg[0]]):
        try:
            d,_=get(urljoin(base,u),e,32768,deadline)
            if len(d)<188: raise Bad('no video data')
            if d.lstrip()[:1]==b'<' or b'<html' in d[:400].lower(): raise Bad('web page instead of video')
            if enc or media(d) or not d[:200].isascii(): return
            raise Bad('not a video')
        except Bad as x: err=err or x
    raise err
def test(e,secs=25):
    """None if the stream works, otherwise the reason it doesn't."""
    u=e['url']; dl=time.monotonic()+secs
    try:
        if u.startswith(('rtmp','rtsp')):
            p=urlparse(u)
            try: socket.create_connection((p.hostname,p.port or 1935),8).close(); return None
            except OSError: raise Bad('connection failed')
        d,b=get(u,e,65536,dl); t=d.lstrip(b'\xef\xbb\xbf \r\n')
        if t.startswith(b'#EXTM3U'):
            if len(d)>=65536: d,b=get(u,e,4_000_000,dl)
            hls(d.decode('utf-8','replace'),b,e,dl); return None
        if b'<MPD' in d[:4000]: return None
        if t[:1]==b'<' or b'<html' in d[:1000].lower(): raise Bad('web page instead of video')
        if media(d): return None
        raise Bad('no video data' if len(d)<188 else 'not a video')
    except Bad as x: return str(x)
    except Exception as x: return 'broken reply ('+type(x).__name__+')'
