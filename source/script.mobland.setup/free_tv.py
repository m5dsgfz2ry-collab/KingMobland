"""Generate a separate, reversible Kodi 21 IPTV Simple instance for Mobland.
No platform binary, media or EPG data is redistributed. Only local playlist
references and a remote guide URL are configured. Other PVR instances are
never modified or deleted.
"""
from pathlib import Path
import os, tempfile, zlib
import xml.etree.ElementTree as ET
from chan_sky import CHANNELS, EPG as EPG_URL, FAST_EPG, split, render

INSTANCE_NAME="Mobland Free TV"
PLAYLIST_FILENAME="mobland-free-tv.m3u"
PUBLIC_PLAYLIST_URL="https://raw.githubusercontent.com/m5dsgfz2ry-collab/KingMobland/main/mobland/mobland-free-tv.m3u"
PLAYLIST_SPECIAL="special://profile/addon_data/script.mobland.setup/"+PLAYLIST_FILENAME
FAST_NAME="Mobland Streaming TV"
FAST_FILENAME="mobland-streaming-tv.m3u"
FAST_SPECIAL="special://profile/addon_data/script.mobland.setup/"+FAST_FILENAME
FAST_PUBLIC_URL=PUBLIC_PLAYLIST_URL.replace(PLAYLIST_FILENAME,FAST_FILENAME)
CACHE_FILENAME="mobland-channel-cache.m3u"
EXPECTED_CHANNELS=len(CHANNELS)
UK_COUNT=sum(not c.epg.startswith("UK:.") for c in CHANNELS)
FAST_COUNT=EXPECTED_CHANNELS-UK_COUNT

def atomic_write(path,data):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=".mobland-",dir=str(path.parent))
    try:
        with os.fdopen(fd,"wb") as f:f.write(data)
        os.replace(tmp,str(path))
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def settings_for(playlist_special=None,fast=False):
    return {
        "kodi_addon_instance_name":FAST_NAME if fast else INSTANCE_NAME,
        "kodi_addon_instance_enabled":"true",
        "m3uPathType":"0",
        "m3uPath":playlist_special or (FAST_SPECIAL if fast else PLAYLIST_SPECIAL),
        "m3uCache":"false",
        "epgPathType":"1",
        "epgUrl":FAST_EPG if fast else EPG_URL,
        "epgCache":"false",
        "m3uRefreshMode":"2",
        "m3uRefreshHour":"5",
    }

def read_settings(path):
    try:
        root=ET.parse(path).getroot()
        if root.tag!="settings":return {}
        return {e.get("id"):e.text or "" for e in root.findall("setting") if e.get("id")}
    except (OSError,ET.ParseError):return {}

def owned_instance(directory,fast=False):
    directory=Path(directory)
    for path in sorted(directory.glob("instance-settings-*.xml")):
        s=read_settings(path)
        if (s.get("kodi_addon_instance_name")==(FAST_NAME if fast else INSTANCE_NAME) and
            s.get("m3uPath")==(FAST_SPECIAL if fast else PLAYLIST_SPECIAL)):
            return path
    return None

def write_instance(directory,playlist_dir,resource_dir,playlist_data=None,fast=False):
    """Write own playlist and own instance; preserve all unrelated config."""
    directory,playlist_dir=Path(directory),Path(playlist_dir)
    filename=FAST_FILENAME if fast else PLAYLIST_FILENAME
    source=Path(resource_dir)/"free_tv"/filename
    data=playlist_data if playlist_data is not None else source.read_bytes()
    if data.count(b"#EXTINF:")!=(FAST_COUNT if fast else UK_COUNT) or not data.startswith(b"#EXTM3U"):
        raise ValueError("Invalid bundled Mobland playlist")
    directory.mkdir(parents=True,exist_ok=True)
    dest=owned_instance(directory,fast)
    desired=settings_for(fast=fast)
    if dest is not None:
        old=read_settings(dest)
        changed=any(old.get(k)!=v for k,v in desired.items())
        root=ET.parse(dest).getroot()
    else:
        root=ET.Element("settings",{"version":"2"})
        ident=zlib.crc32((FAST_NAME if fast else INSTANCE_NAME).encode()) & 0x7fffffff
        while True:
            dest=directory/("instance-settings-%d.xml"%ident)
            if not dest.exists():break
            ident=ident+1
        changed=True
    # Keep custom instance settings outside the specific Mobland setup keys.
    for key,value in desired.items():
        el=root.find("setting[@id='%s']"%key)
        if el is None:el=ET.SubElement(root,"setting",{"id":key})
        el.attrib.pop("default",None);el.text=value
    atomic_write(playlist_dir/filename,data)
    if changed:
        ET.indent(root,space="  ")
        atomic_write(dest,ET.tostring(root,encoding="utf-8",xml_declaration=True))
    return dest,changed


def write_instances(directory,playlist_dir,resource_dir,combined):
    uk,fast=split(combined)
    one=write_instance(directory,playlist_dir,resource_dir,uk)
    two=write_instance(directory,playlist_dir,resource_dir,fast,fast=True)
    atomic_write(Path(playlist_dir)/CACHE_FILENAME,combined)
    return one,two

def refresh_owned_playlists(directory,playlist_dir,combined):
    uk,fast=split(combined)
    if owned_instance(directory):atomic_write(Path(playlist_dir)/PLAYLIST_FILENAME,uk)
    if owned_instance(directory,fast=True):atomic_write(Path(playlist_dir)/FAST_FILENAME,fast)
    atomic_write(Path(playlist_dir)/CACHE_FILENAME,combined)
