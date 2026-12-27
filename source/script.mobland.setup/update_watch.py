"""Mobland release watcher. Checks a small HTTPS release marker, delegates
all installation and update security decisions to Kodi's native repository
manager. Never downloads or executes code, edits Kodi databases, changes
global update rules, or installs an add-on itself.
"""
import json
import re
import time
from urllib.request import Request,build_opener,HTTPRedirectHandler

SETUP="script.mobland.setup"
REPO="repository.mobland.media"
RELEASE_URL="https://raw.githubusercontent.com/m5dsgfz2ry-collab/KingMobland/main/mobland/latest.json"
PERIOD=15*60
RETRY=30*60
MAX_BYTES=4096

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise ValueError("Unexpected release-marker redirect")

def version_tuple(v):
    if not isinstance(v,str) or not re.fullmatch(r"[0-9]{1,5}\.[0-9]{1,5}\.[0-9]{1,5}",v):
        raise ValueError("Invalid Mobland version")
    return tuple(int(x) for x in v.split("."))

def parse_release(raw):
    if len(raw)>MAX_BYTES:raise ValueError("Oversized release marker")
    data=json.loads(raw.decode("utf-8"))
    if not isinstance(data,dict) or data.get("schema")!=1 or data.get("addon_id")!=SETUP or data.get("repository_id")!=REPO:
        raise ValueError("Unexpected Mobland release marker")
    version_tuple(data.get("version"))
    version_tuple(data.get("repository_version"))
    return data

def fetch_release():
    req=Request(RELEASE_URL,headers={"Accept":"application/json","User-Agent":"Mobland-Update-Watcher","Cache-Control":"no-cache"})
    with build_opener(NoRedirect()).open(req,timeout=8) as r:
        if r.geturl()!=RELEASE_URL:raise ValueError("Unexpected release URL")
        raw=r.read(MAX_BYTES+1)
    return parse_release(raw)

def detail(rpc,ident):
    try:
        r=rpc("Addons.GetAddonDetails",{"addonid":ident,"properties":["version","installed","enabled"]})
        a=(r or {}).get("addon",{})
        return a if isinstance(a,dict) and a.get("installed",True) else {}
    except Exception:return {}

def mode(rpc):
    try:
        v=(rpc("Settings.GetSettingValue",{"setting":"general.addonupdates"}) or {}).get("value")
        return v if type(v) is int and v in (0,1,2) else None
    except Exception:return None

def newer(remote,local):
    try:return version_tuple(remote)>version_tuple(local)
    except ValueError:return False

class Watcher:
    def __init__(self,rpc,refresh,fetcher=fetch_release,clock=time.monotonic):
        self.rpc=rpc
        self.refresh=refresh
        self.fetcher=fetcher
        self.clock=clock
        self.last_trigger=None
        self.last_target=None

    def tick(self,playing=False):
        # A native repository refresh checks every enabled repo. Leave global
        # settings and addon-specific update rules untouched. Do not force checks
        # when Kodi is configured to notify only or never check.
        if playing:return "busy"
        if mode(self.rpc)!=0:return "automatic updates disabled"
        own=detail(self.rpc,SETUP)
        repo=detail(self.rpc,REPO)
        if not own.get("enabled") or not repo.get("enabled"):return "Mobland repository or setup not enabled"
        try:r=self.fetcher()
        except Exception:return "release check unavailable"
        desired=(r["version"],r["repository_version"])
        need_update=newer(r["version"],own.get("version")) or newer(r["repository_version"],repo.get("version"))
        if not need_update:return "current"
        now=self.clock()
        if self.last_target==desired and self.last_trigger is not None and now-self.last_trigger<RETRY:
            return "awaiting Kodi update"
        self.refresh("UpdateAddonRepos")
        self.last_trigger=now
        self.last_target=desired
        return "requested Kodi update"

HELP=(
    "MOBLAND AUTOMATIC UPDATES\n\n"
    "One-time fix for a setup installed directly from ZIP: Kodi 21 only updates third-party add-ons from "
    "their registered origin repository. Install the Mobland repository if needed. Then select Add-ons > "
    "Install from repository > MOBLAND MEDIA CENTER Repository > Program add-ons > Mobland Media Center Setup. "
    "If already installed, select Versions and choose the latest version from MOBLAND MEDIA CENTER Repository, "
    "not Local cache. Confirm the change of origin if prompted. Do not uninstall or delete user data.\n\n"
    "In Kodi Settings > System > Add-ons > Updates, select Install updates automatically. Also turn on "
    "Auto-update on Mobland Media Center Setup's Information screen. All Kodi automatic-update settings and "
    "individual add-on update rules remain under your control.\n\n"
    "Mobland checks its own release marker on startup (after a short delay) and about every 15 minutes "
    "while Kodi is running and not playing media. If a newer Mobland package is announced, it asks Kodi to "
    "refresh its enabled repositories. Kodi downloads and installs eligible updates using its normal security "
    "and update rules. This is polling, not a server push; GitHub caches, paused Kodi, network outages and "
    "Kodi's own update rules can delay it.\n\n"
    "A setup update doesn't replace your active generated skin or automatically authorise accounts. "
    "Your existing skin, home links, EPG and account settings are retained. New skin changes, if any, "
    "may require the normal Mobland skin rebuild. The Hub always shows the installed setup version."
)

def status(rpc):
    setup=detail(rpc,SETUP)
    repo=detail(rpc,REPO)
    m=mode(rpc)
    try:
        latest=fetch_release()
        avail=latest["version"]
        ravail=latest["repository_version"]
    except Exception:
        avail=ravail="Unavailable (try later)"
    return (
        "Installed setup: "+str(setup.get("version","Not detected"))+
        "\nPublished setup: "+avail+
        "\n\nInstalled repository: "+str(repo.get("version","Not installed"))+
        (" (disabled)" if repo and not repo.get("enabled") else "")+
        "\nPublished repository: "+ravail+
        "\n\nKodi update mode: "+{0:"Install automatically",1:"Notify only",2:"Never check"}.get(m,"Not available")+
        "\n\nIf updates are missing, install the current setup from the Mobland repository, not a ZIP or local cache. "
        "The watcher uses Kodi's native update mechanism and cannot override a disabled per-add-on auto-update rule."
    )

def update_menu(d,rpc,builtin):
    report=status(rpc)
    d.textviewer("Mobland | Update status",report)
    pick=d.select("Mobland | Updates",["Check Kodi repositories now","One-time repository setup instructions","Open Kodi system settings","Back"])
    if pick==0:
        if d.yesno("Mobland | Updates","Request Kodi to check all enabled repositories now? Kodi will decide which eligible add-ons to update using your chosen update rules."):
            builtin("UpdateAddonRepos")
            d.ok("Mobland | Updates","Update check requested. Wait for Kodi to finish. If you installed a ZIP directly, use the one-time repository setup instructions.")
    elif pick==1:d.textviewer("Mobland | Automatic updates",HELP)
    elif pick==2:builtin("ActivateWindow(SystemSettings)")
