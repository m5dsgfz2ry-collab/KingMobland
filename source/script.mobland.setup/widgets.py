"""Native Kodi home widgets for user-assigned plugin directories.

No content is scraped, proxied, cached by Mobland or fetched from a service.
Kodi renders the directory returned by the installed, enabled add-on.
"""
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

SECTION_TARGETS = {"movies":"videos","tv":"videos","livetv":"videos",
                   "sports":"videos","music":"music","debrid":"videos",
                   "netflix":"videos","prime":"videos",
                   "videos":"videos","pictures":"pictures","xxx":"videos"}
SAFE_ID = re.compile(r"^[A-Za-z0-9_.-]{1,100}$")

def plugin_id(url):
    if not isinstance(url,str) or not url or len(url)>8192 or any(ord(c)<32 for c in url):
        return None
    try:s=urlsplit(url)
    except ValueError:return None
    if s.scheme!="plugin" or not SAFE_ID.fullmatch(s.netloc):return None
    return s.netloc

def routes(links, is_enabled):
    """Choose each widget from its assigned route; never guess plugin paths."""
    if not isinstance(links,dict):links={}
    result={}
    for key,target in SECTION_TARGETS.items():
        route=links.get(key)
        route=route if isinstance(route,dict) else {}
        entry=route.get("url","")
        ident=plugin_id(entry)
        label=str(route.get("label") or ident or "")
        path=""
        if ident and is_enabled(ident) and not route.get("widget_disabled",False):
            override=route.get("widget_url","")
            if plugin_id(override)==ident:
                path=override
                label=str(route.get("widget_label") or label)
            else:path=entry
        result[key]={"path":path,"target":target,"label":label if path else ""}
    return result

def load_links(profile):
    try:
        file=Path(profile)/"sections.json"
        if file.stat().st_size>1024*1024:return {}
        data=json.loads(file.read_text(encoding="utf-8"))
        return data if isinstance(data,dict) else {}
    except (OSError,ValueError):return {}

def publish(profile,window,is_enabled):
    """Set properties directly, never interpolate plugin URLs into builtins."""
    for section,route in routes(load_links(profile),is_enabled).items():
        for key,value in route.items():
            prop="Mobland.Widget."+section+"."+key
            if value:window.setProperty(prop,value)
            else:window.clearProperty(prop)
