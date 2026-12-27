"""Import selected public broadcaster links from chan-sky/iptv_m3u.
This is a data-only import. Never load the upstream playlist as a whole,
execute its directives, follow per-channel headers, or download media.
"""
import concurrent.futures
from dataclasses import dataclass
import re
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

BASE="https://raw.githubusercontent.com/chan-sky/iptv_m3u/master/streams/"
EPG="https://epgshare01.online/epgshare01/epg_ripper_UK1.xml.gz"
FAST_EPG="https://epgshare01.online/epgshare01/epg_ripper_RAKUTEN1.xml.gz"
@dataclass(frozen=True)
class Channel:
    file: str
    ident: str
    epg: str
    name: str
    group: str
    allowed: str
    snapshot: str

# The allowed hostname and path are both restricted to the named broadcaster.
# Preserve Sky News from the previous Mobland lineup; the fork's UK file does
# not currently contain that channel. All other entries are from the fork.
CHANNELS=(
    Channel("", "", "Sky.News.HD.uk", "Sky News", "News", r"https://linear417-gb-hls1-prd-ak\.cdn\.skycdp\.com/100e/Content/HLS_001_1080_30/Live/channel\(skynews\)/index_1080-30\.m3u8", "https://linear417-gb-hls1-prd-ak.cdn.skycdp.com/100e/Content/HLS_001_1080_30/Live/channel(skynews)/index_1080-30.m3u8"),
    Channel("uk", "GBNews.uk@SD", "GB.News.HD.uk", "GB News", "News", r"https://live-gbnews\.simplestreamcdn\.com/live5/gbnews/[A-Za-z0-9_./-]+\.m3u8", "https://live-gbnews.simplestreamcdn.com/live5/gbnews/bitrate1.isml/manifest.m3u8"),
    Channel("fr", "France24.fr@English", "FRANCE.24.HD.uk", "France 24 English", "News", r"https://live\.france24\.com/hls/live/2037218(?:-b)?/F24_EN_HI_HLS/[A-Za-z0-9_.-]+\.m3u8", "https://live.france24.com/hls/live/2037218/F24_EN_HI_HLS/master_2300.m3u8"),
    Channel("qa", "AlJazeera.qa@English", "Al.Jazeera.HD.uk", "Al Jazeera English", "News", r"https://live-hls-apps-aje(?:-v3)?-fa\.getaj\.net/AJE/index\.m3u8", "https://live-hls-apps-aje-fa.getaj.net/AJE/index.m3u8"),
    Channel("jp", "NHKWorldJapan.jp@SD", "NHK.World.HD.uk", "NHK World Japan", "News", r"https://(?:masterpl|media-osa|media-tyo)\.hls\.nhkworld\.jp/hls/w/live/(?:smarttv|master)\.m3u8", "https://masterpl.hls.nhkworld.jp/hls/w/live/smarttv.m3u8"),
    Channel("kr", "ArirangTV.kr@SD", "Arirang.TV.HD.uk", "Arirang TV", "News", r"https://amdlive-ch0[123]-ctnd-com\.akamaized\.net/arirang_1ch/smil:arirang_1ch\.smil/playlist\.m3u8", "https://amdlive-ch01-ctnd-com.akamaized.net/arirang_1ch/smil:arirang_1ch.smil/playlist.m3u8"),
    Channel("uk", "BloombergTV.us@Europe", "Bloomberg.HD.uk", "Bloomberg Europe", "News", r"https://(?:www\.)?bloomberg\.com/media-manifest/streams/eu\.m3u8", "https://bloomberg.com/media-manifest/streams/eu.m3u8"),
    Channel("fr", "EuronewsEnglish.fr@SD", "Euronews.uk", "Euronews English", "News", r"https://cdn-euronews\.akamaized\.net/live/eds/euronews-en/[0-9]+/index\.m3u8", "https://cdn-euronews.akamaized.net/live/eds/euronews-en/25002/index.m3u8"),
    Channel("uk", "QVC.uk@SD", "QVC.HD.uk", "QVC UK", "Shopping", r"https://qvcuk-live\.akamaized\.net/hls/live/2097112/qvc/[A-Za-z0-9_./-]+\.m3u8", "https://qvcuk-live.akamaized.net/hls/live/2097112/qvc/master.m3u8"),
    Channel("uk", "QVCBeauty.uk@SD", "QVC.Beauty.uk", "QVC Beauty", "Shopping", r"https://qvcuk-live\.akamaized\.net/hls/live/2097112/qby/[A-Za-z0-9_./-]+\.m3u8", "https://qvcuk-live.akamaized.net/hls/live/2097112/qby/master.m3u8"),
    Channel("uk", "QVCExtra.uk@SD", "QVC.Extra.uk", "QVC Extra", "Shopping", r"https://qvcuk-live\.akamaized\.net/hls/live/2097112/qex/[A-Za-z0-9_./-]+\.m3u8", "https://qvcuk-live.akamaized.net/hls/live/2097112/qex/master.m3u8"),
    Channel("uk", "QVCStyle.uk@SD", "QVC.Style.HD.uk", "QVC Style", "Shopping", r"https://qvcuk-live\.akamaized\.net/hls/live/2097112/qst/[A-Za-z0-9_./-]+\.m3u8", "https://qvcuk-live.akamaized.net/hls/live/2097112/qst/master.m3u8"),
    Channel("uk", "TJC.uk@SD", "TJC.HD.uk", "TJC", "Shopping", r"https://cdn-shop-lc-01\.akamaized\.net/Content/HLS_HLS/Live/channel\(TJCOTT\)/index\.m3u8", "https://cdn-shop-lc-01.akamaized.net/Content/HLS_HLS/Live/channel(TJCOTT)/index.m3u8"),
    Channel("uk", "GemsTV.uk@SD", "Gems.TV.uk", "Gems TV", "Shopping", r"https://lo3\.gemporia\.com/abrgemporiaukgfx/smil:livestream\.smil/playlist\.m3u8", "https://lo3.gemporia.com/abrgemporiaukgfx/smil:livestream.smil/playlist.m3u8"),
    Channel('uk', 'Blaze.uk@SD', 'BLAZE.uk', 'BLAZE', 'Documentaries', 'https://live\\-blaze\\-ssai\\.simplestreamcdn\\.com/v1/master/774d979dd66704abea7c5b62cb34c6815fda0d35/blaze\\-live\\-broadcast\\-scte/index\\.m3u8', 'https://live-blaze-ssai.simplestreamcdn.com/v1/master/774d979dd66704abea7c5b62cb34c6815fda0d35/blaze-live-broadcast-scte/index.m3u8'),
    Channel('uk', 'S4C.uk@SD', 'S4C.HD.uk', 'S4C', 'UK TV', 'https://v2\\.uk\\.live\\.s4c\\-cdn\\.co\\.uk/out/v1/S4C/UK_TX/uk_live/uk\\-tx\\-hls\\.m3u8', 'https://v2.uk.live.s4c-cdn.co.uk/out/v1/S4C/UK_TX/uk_live/uk-tx-hls.m3u8'),
    Channel('uk', 'TogetherTV.uk@SD', 'Together.uk', 'Together TV', 'UK TV', 'https://d1uw9hvdgmm030\\.cloudfront\\.net/v1/master/8a60d8d801256399c3819ed2744d4bbee0de11a6/TTV_Website_Desktop/0c33ef5f1fd4407db5f78d488a6718cf/index\\.m3u8', 'https://d1uw9hvdgmm030.cloudfront.net/v1/master/8a60d8d801256399c3819ed2744d4bbee0de11a6/TTV_Website_Desktop/0c33ef5f1fd4407db5f78d488a6718cf/index.m3u8'),
    Channel('uk', 'HobbyMaker.uk@SD', 'HobbyMaker.uk', 'HobbyMaker', 'Shopping', 'https://lo3\\.gemporia\\.com/abrhobbymakerukgfx/smil:livestreamFullHD\\.smil/playlist\\.m3u8', 'https://lo3.gemporia.com/abrhobbymakerukgfx/smil:livestreamFullHD.smil/playlist.m3u8'),
    Channel('uk', 'FaithUK.uk@SD', 'Faith.UK.uk', 'Faith UK', 'Faith', 'https://faithnow\\-hls\\.secdn\\.net/faithnow\\-c\\-channel/play/FaithUK\\.smil/playlist\\.m3u8', 'https://faithnow-hls.secdn.net/faithnow-c-channel/play/FaithUK.smil/playlist.m3u8'),
    Channel('uk', 'FaithWorldTV.uk@SD', 'Faith.World.TV.uk', 'Faith World TV', 'Faith', 'https://faithworldtv\\.abs\\.tv/1826926230/index\\.m3u8', 'https://faithworldtv.abs.tv/1826926230/index.m3u8'),
    Channel('uk', 'TBNUK.uk@SD', 'TBN.UK.uk', 'TBN UK', 'Faith', 'https://live\\-tbn\\-ssai\\.simplestreamcdn\\.com/v1/master/774d979dd66704abea7c5b62cb34c6815fda0d35/tbn\\-live/manifest\\.m3u8', 'https://live-tbn-ssai.simplestreamcdn.com/v1/master/774d979dd66704abea7c5b62cb34c6815fda0d35/tbn-live/manifest.m3u8'),
    Channel('uk', 'IslamChannel.uk@SD', 'Islam.Channel.uk', 'Islam Channel', 'Faith', 'https://live\\.islamchannel\\.tv/live11/islamtv_english/bitrate1\\.isml/live\\.m3u8', 'https://live.islamchannel.tv/live11/islamtv_english/bitrate1.isml/live.m3u8'),
    Channel('uk', 'RevelationTV.uk@SD', 'revelation.uk', 'Revelation TV', 'Faith', 'https://stream\\.mdc\\.akamaized\\.net/live/20260615/ngrp:revelationtvhd\\.stream_web/playlist\\.m3u8', 'https://stream.mdc.akamaized.net/live/20260615/ngrp:revelationtvhd.stream_web/playlist.m3u8'),
    Channel('uk', 'IranInternational.uk@SD', 'Iran.Intl.HD.uk', 'Iran International', 'International', 'https://hlspackager\\.akamaized\\.net/live/DB/IRAN_INTERNATIONAL/HLS/IRAN_INTERNATIONAL\\.m3u8', 'https://hlspackager.akamaized.net/live/DB/IRAN_INTERNATIONAL/HLS/IRAN_INTERNATIONAL.m3u8'),
    Channel('uk', 'KanshiTV.uk@SD', 'Kanshi.TV.uk', 'Kanshi TV', 'International', 'https://live\\.kanshitv\\.co\\.uk/mobile/kanshitvkey\\.m3u8', 'https://live.kanshitv.co.uk/mobile/kanshitvkey.m3u8'),
    Channel('tr', 'TRTWorld.tr@SD', 'TRT.World.HD.uk', 'TRT World', 'News', 'https://tv\\-trtworld\\.medya\\.trt\\.com\\.tr/master\\.m3u8', 'https://tv-trtworld.medya.trt.com.tr/master.m3u8'),
    Channel('pk', 'DunyaNewsUK.uk@SD', 'Dunya.News.uk', 'Dunya News UK', 'International', 'https://ukintl\\.dunyanews\\.tv/liveuk/ngrp:dunyalive_all/playlist\\.m3u8', 'https://ukintl.dunyanews.tv/liveuk/ngrp:dunyalive_all/playlist.m3u8'),
    Channel('uk', 'FIFAPlus.uk@English', 'UK:.FIFA+.be', 'FIFA+', 'Sports', 'https://a62dad94\\.wurl\\.com/master/f36d25e7e52f1ba8d7e56eb859c636563214f541/UmFrdXRlblRWLWV1X0ZJRkFQbHVzRW5nbGlzaF9ITFM/playlist\\.m3u8', 'https://a62dad94.wurl.com/master/f36d25e7e52f1ba8d7e56eb859c636563214f541/UmFrdXRlblRWLWV1X0ZJRkFQbHVzRW5nbGlzaF9ITFM/playlist.m3u8'),
    Channel('uk', 'EurovisionSport.uk@Europe', 'UK:.Eurovision.Sport.be', 'Eurovision Sport', 'Sports', 'https://amg26268\\-amg26268c34\\-amgplt0018\\.playout\\.now3\\.amagi\\.tv/ts\\-us\\-e2\\-n1/playlist/amg26268\\-amg26268c34\\-amgplt0018/playlist\\.m3u8', 'https://amg26268-amg26268c34-amgplt0018.playout.now3.amagi.tv/ts-us-e2-n1/playlist/amg26268-amg26268c34-amgplt0018/playlist.m3u8'),
    Channel('uk', 'talkSPORT.uk@SD', 'UK:.talkSPORT.be', 'talkSPORT TV', 'Sports', 'https://af7a8b4e\\.wurl\\.com/master/f36d25e7e52f1ba8d7e56eb859c636563214f541/TEctZ2JfdGFsa1NQT1JUX0hMUw/playlist\\.m3u8', 'https://af7a8b4e.wurl.com/master/f36d25e7e52f1ba8d7e56eb859c636563214f541/TEctZ2JfdGFsa1NQT1JUX0hMUw/playlist.m3u8'),
    Channel('uk', 'TalkTV.uk@SD', 'UK:.Talk.be', 'Talk', 'News', 'https://488f4ce4\\.wurl\\.com/master/f36d25e7e52f1ba8d7e56eb859c636563214f541/TEctZ2JfVGFsa19ITFM/playlist\\.m3u8', 'https://488f4ce4.wurl.com/master/f36d25e7e52f1ba8d7e56eb859c636563214f541/TEctZ2JfVGFsa19ITFM/playlist.m3u8'),
    Channel('uk', 'MrBeanLiveAction.uk@English', 'UK:.Mr..Bean.-.Live.Action.be', 'Mr Bean - Live Action', 'Entertainment', 'https://amg00627\\-amg00627c40\\-rakuten\\-uk\\-5725\\.playouts\\.now\\.amagi\\.tv/playlist/amg00627\\-banijayfast\\-mrbeanpopupcc\\-rakutenuk/playlist\\.m3u8', 'https://amg00627-amg00627c40-rakuten-uk-5725.playouts.now.amagi.tv/playlist/amg00627-banijayfast-mrbeanpopupcc-rakutenuk/playlist.m3u8'),
    Channel('uk', 'TheGrahamNortonShow.uk@SD', 'UK:.Graham.Norton.be', 'The Graham Norton Show', 'Entertainment', 'https://amg00654\\-itv\\-amg00654c35\\-rakuten\\-gb\\-7598\\.playouts\\.now\\.amagi\\.tv/playlist\\.m3u8', 'https://amg00654-itv-amg00654c35-rakuten-gb-7598.playouts.now.amagi.tv/playlist.m3u8'),
    Channel('uk', 'Pop.uk@SD', 'UK:.POP.be', 'POP', 'Kids', 'https://amg01753\\-narrativeentert\\-popkids\\-lggb\\-xyy5k\\.amagi\\.tv/ts\\-eu\\-w1\\-n2/playlist/amg01753\\-narrativeentert\\-popkids\\-lggb/playlist\\.m3u8', 'https://amg01753-narrativeentert-popkids-lggb-xyy5k.amagi.tv/ts-eu-w1-n2/playlist/amg01753-narrativeentert-popkids-lggb/playlist.m3u8'),
    Channel('uk', 'TinyPop.uk@SD', 'UK:.Tiny.Pop.be', 'Tiny Pop', 'Kids', 'https://amg01753\\-narrativeuk\\-amg01753c1\\-lg\\-gb\\-1830\\.playouts\\.now\\.amagi\\.tv/playlist/amg01753\\-narrativeuk\\-tinypop\\-lggb/playlist\\.m3u8', 'https://amg01753-narrativeuk-amg01753c1-lg-gb-1830.playouts.now.amagi.tv/playlist/amg01753-narrativeuk-tinypop-lggb/playlist.m3u8'),
    Channel('uk', 'InsideCrime.us@UK', 'UK:.Inside.Crime.be', 'Inside Crime', 'Documentaries', 'https://blaze\\-fast\\-inside\\-crime\\-ssai\\.simplestreamcdn\\.com/v1/master/774d979dd66704abea7c5b62cb34c6815fda0d35/blaze\\-fast\\-inside\\-crime\\-amagi/playlist\\.m3u8', 'https://blaze-fast-inside-crime-ssai.simplestreamcdn.com/v1/master/774d979dd66704abea7c5b62cb34c6815fda0d35/blaze-fast-inside-crime-amagi/playlist.m3u8'),
    Channel('uk', 'MysteryTV.us@UK', 'UK:.Mystery.TV.be', 'Mystery TV', 'Entertainment', 'https://blaze\\-fast\\-mystery\\-tv\\-ssai\\.simplestreamcdn\\.com/v1/master/774d979dd66704abea7c5b62cb34c6815fda0d35/blaze\\-fast\\-mystery\\-tv\\-amagi/playlist\\.m3u8', 'https://blaze-fast-mystery-tv-ssai.simplestreamcdn.com/v1/master/774d979dd66704abea7c5b62cb34c6815fda0d35/blaze-fast-mystery-tv-amagi/playlist.m3u8'),
    Channel('cn', 'CGTN.cn@SD', 'UK:.CGTN.be', 'CGTN', 'International', 'https://amg00405\\-rakutentv\\-cgtn\\-rakuten\\-i9tar\\.amagi\\.tv/master\\.m3u8', 'https://amg00405-rakutentv-cgtn-rakuten-i9tar.amagi.tv/master.m3u8'),
    Channel('cn', 'CGTNDocumentary.cn@SD', 'UK:.CGTN.Documentary.be', 'CGTN Documentary', 'Documentaries', 'https://amg00405\\-rakutentv\\-cgtndocumentary\\-rakuten\\-0ql8j\\.amagi\\.tv/master\\.m3u8', 'https://amg00405-rakutentv-cgtndocumentary-rakuten-0ql8j.amagi.tv/master.m3u8'),
    Channel('de', 'DW.de@English', 'UK:.DW.be', 'DW English', 'News', 'https://dwamdstream102\\.akamaized\\.net/hls/live/2015525/dwstream102/master\\.m3u8', 'https://dwamdstream102.akamaized.net/hls/live/2015525/dwstream102/master.m3u8'),
    Channel('us', 'YuGiOh.us@SD', 'UK:.Yu-Gi-Oh!.be', 'Yu-Gi-Oh!', 'Kids', 'https://amg01796\\-amg01796c19\\-rakuten\\-gb\\-7486\\.playouts\\.now\\.amagi\\.tv/playlist/amg01796\\-fastmediafast\\-yugioh2en\\-rakutengb/playlist\\.m3u8', 'https://amg01796-amg01796c19-rakuten-gb-7486.playouts.now.amagi.tv/playlist/amg01796-fastmediafast-yugioh2en-rakutengb/playlist.m3u8'),
)
UPSTREAM_COUNT=sum(bool(c.file) for c in CHANNELS)
FILES=tuple(sorted({c.file for c in CHANNELS if c.file}))
MAX=1024*1024
ID_RE=re.compile(r'\btvg-id="([^"]+)"')

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise ValueError("Unexpected redirect from playlist source")

def fetch(file):
    if file not in FILES:raise ValueError("Unexpected country playlist")
    url=BASE+file+".m3u"
    r=Request(url,headers={"User-Agent":"Mobland-Media-Center/1.5.0","Accept":"text/plain, application/vnd.apple.mpegurl, */*"})
    with build_opener(NoRedirect()).open(r,timeout=5) as resp:
        if resp.geturl()!=url:raise ValueError("Unexpected source URL")
        raw=resp.read(MAX+1)
    if len(raw)>MAX:raise ValueError("Oversize playlist")
    text=raw.decode("utf-8-sig")
    if not text.lstrip().startswith("#EXTM3U"):raise ValueError("Not an M3U playlist")
    return text

def safe_url(ch,url):
    if not isinstance(url,str) or len(url)>1024 or '..' in url or not re.fullmatch(ch.allowed,url):return False
    parsed=urlsplit(url)
    return parsed.scheme=="https" and not any((parsed.username,parsed.password,parsed.query,parsed.fragment,parsed.port))

def parse(text):
    out={}; ident=None
    for raw in text.splitlines():
        line=raw.strip()
        if line.startswith("#EXTINF:"):
            m=ID_RE.search(line); ident=m.group(1) if m else None
        elif not line:continue
        elif line.startswith("#"):
            # Do not use entries that require player options, headers or keys.
            ident=None
        else:
            if ident:out.setdefault(ident,[]).append(line)
            ident=None
    return out

def render(urls,fast=None):
    # fast=None is an internal combined cache, never used as a PVR input.
    out=['#EXTM3U' if fast is None else '#EXTM3U x-tvg-url="'+(FAST_EPG if fast else EPG)+'"']
    for ch in CHANNELS:
        if fast is not None and ch.epg.startswith("UK:.")!=fast:continue
        url=urls.get(ch.epg,ch.snapshot)
        if not safe_url(ch,url):url=ch.snapshot
        out.append('#EXTINF:-1 tvg-id="'+ch.epg+'" tvg-name="'+ch.name+'" group-title="Mobland Free TV - '+ch.group+'",'+ch.name)
        out.append(url)
    return ("\n".join(out)+"\n").encode("utf-8")

def split(data):
    parsed=parse(data.decode("utf-8-sig"))
    urls={c.epg:next((u for u in parsed.get(c.epg,[]) if safe_url(c,u)),c.snapshot) for c in CHANNELS}
    return render(urls,False),render(urls,True)

def select(lists,previous=None):
    prev=parse(previous.decode("utf-8-sig")) if previous else {}
    candidates={k:parse(v) for k,v in lists.items()}
    urls={}; matched=0
    for ch in CHANNELS:
        valid=[u for u in candidates.get(ch.file,{}).get(ch.ident,[]) if safe_url(ch,u)] if ch.file else []
        if valid:
            # Prefer the bundled known address if still in the source.
            urls[ch.epg]=ch.snapshot if ch.snapshot in valid else valid[0]
            matched+=1
        else:
            # Keep a previously validated URL, otherwise the bundled snapshot.
            old=next((u for u in prev.get(ch.epg,[]) if safe_url(ch,u)),None)
            urls[ch.epg]=old or ch.snapshot
    return render(urls),matched

def refresh(previous=None,fetcher=fetch):
    lists={}
    def attempt(k):
        try:return k,fetcher(k)
        except Exception:return k,None
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(6,len(FILES))) as pool:
        for k,content in pool.map(attempt,FILES):
            if content:lists[k]=content
    return select(lists,previous)
