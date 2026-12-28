"""Mobland Hub for Kodi 21. User-managed repositories and home-section mapping."""
import json, os, re, shutil, sys, traceback, time
from pathlib import Path
from urllib.parse import urlsplit

import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

from skin_builder import install_skin, SKIN_ID, SKIN_NAME, VERSION, SECTIONS
from repository_cleanup import menu as repository_menu, install_own as install_own_repository
from free_tv import write_instances, refresh_owned_playlists, owned_instance, EPG_URL, PUBLIC_PLAYLIST_URL, EXPECTED_CHANNELS, CACHE_FILENAME, FAST_PUBLIC_URL, FAST_EPG
from chan_sky import refresh as refresh_chan_sky, UPSTREAM_COUNT
from debrid_hub import menu as real_debrid_menu
from update_watch import update_menu
from platinum_upgrade import apply_platinum, layout_status
from widgets import publish as publish_widgets, plugin_id
from streaming_apps import SERVICES, android_command, default_route

SETUP_ID="script.mobland.setup"
TITLE="Mobland Media Center"
RES=Path(__file__).resolve().parent/"resources"
PVR_ID="pvr.iptvsimple"
YTM_PACKAGE="com.google.android.youtube.tvmusic"
MEDIA_DEFAULTS={
    "music":{"kind":"youtube_music","label":"YouTube Music"},
    "livetv":{"kind":"pvr","label":"IPTV Simple Client / TV Guide"},
    "debrid":{"kind":"real_debrid","label":"Real-Debrid Account Centre"},
    **{key:default_route(key) for key in SERVICES},
}
SAFE_ID=re.compile(r"^[A-Za-z0-9_.-]{1,100}$")

def translate(path):return xbmcvfs.translatePath(path)
def addons_dir():return Path(translate("special://home/addons/"))
def profile():
    p=Path(translate(xbmcaddon.Addon(SETUP_ID).getAddonInfo("profile")))
    p.mkdir(parents=True,exist_ok=True)
    return p
def load_json(name,default):
    try:
        p=profile()/name
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError,ValueError):return default
def save_json(name,value):
    p=profile()/name
    temp=p.with_suffix(".tmp")
    temp.write_text(json.dumps(value,indent=2,ensure_ascii=False),encoding="utf-8")
    os.replace(str(temp),str(p))
    if name=="sections.json":sync_widgets()
def rpc(method,params=None):
    data={"jsonrpc":"2.0","id":1,"method":method}
    if params is not None:data["params"]=params
    r=json.loads(xbmc.executeJSONRPC(json.dumps(data)))
    if "error" in r:raise RuntimeError(str(r["error"]))
    return r.get("result")
def supported():
    return xbmc.getInfoLabel("System.BuildVersion").startswith("21.")
def unknown_sources():
    try:return bool(rpc("Settings.GetSettingValue",{"setting":"addons.unknownsources"}).get("value"))
    except Exception:return bool(xbmc.getCondVisibility("System.GetBool(addons.unknownsources)"))
def addon_details(ident):
    try:return rpc("Addons.GetAddonDetails",{"addonid":ident,"properties":["name","enabled","version","installed"]})["addon"]
    except Exception:return None

def sync_widgets():
    try:
        def enabled(ident):
            detail=addon_details(ident) or {}
            return detail.get("enabled") and detail.get("installed",True)
        publish_widgets(profile(),xbmcgui.Window(10000),enabled)
    except Exception:
        # Do not log plugin URLs, which may contain user-specific parameters.
        pass

def apply_royal():
    d=xbmcgui.Dialog()
    if xbmc.Player().isPlaying():
        d.ok(TITLE,"Stop playback before applying the new skin.");return
    if not supported():
        d.ok(TITLE,"Royal Platinum requires Kodi 21 Omega.");return
    if not d.yesno(TITLE,"Apply or repair Royal Platinum? Only the separate Mobland skin files will be changed. Installed add-ons, account settings, playlists and section links are retained. The previous home XML is backed up."):
        return
    result=apply_platinum(addons_dir(),RES,force=True)
    if result=="no-skin":
        build_skin();return
    if result in ("updated","current"):
        sync_widgets()
        if xbmc.getSkinDir()==SKIN_ID:
            # Ensure the pulse is enabled when the user explicitly applies/repairs.
            xbmc.executebuiltin("Skin.Reset(MoblandStaticGold)")
            d.ok(TITLE,"Royal Platinum is installed and checked. Kodi will reload the skin now.")
            xbmc.executebuiltin("ReloadSkin()")
        else:
            d.ok(TITLE,"Royal Platinum files are installed. Select Mobland Media Center in Settings > Interface > Skin.")
            xbmc.executebuiltin("ActivateWindow(InterfaceSettings)")
    else:
        d.ok(TITLE,"Could not apply Royal Platinum in place ("+result+"). Switch to Estuary and choose Build or update Mobland skin only in the Hub. Do not run Complete setup or reset Kodi.")

def widget_folder(key=None):
    d=xbmcgui.Dialog()
    if key not in SECTIONS:
        keys=list(SECTIONS)
        i=d.select("Mobland | Choose widget section",[SECTIONS[k][0] for k in keys])
        if i<0:return
        key=keys[i]
    links=section_mapping()
    route=links.get(key,{})
    if not isinstance(route,dict) or not plugin_id(route.get("url")):
        d.ok(TITLE,"Assign an installed add-on to this section first.");return
    ident=plugin_id(route["url"])
    if not (addon_details(ident) or {}).get("enabled"):
        d.ok(TITLE,"The assigned add-on is not enabled.");return
    options=["Use assigned add-on/folder automatically","Use a saved Favourite folder in this add-on"]
    if key=="xxx":options.append("Turn off home widgets for XXX")
    choice=d.select(SECTIONS[key][0]+" | Widget source",options)
    if choice==0:
        route.pop("widget_url",None);route.pop("widget_label",None);route.pop("widget_disabled",None)
    elif choice==1:
        try: favs=rpc("Favourites.GetFavourites",{"type":"window","properties":["windowparameter","path"]}).get("favourites",[])
        except Exception:favs=[]
        valid=[]
        for f in favs:
            url=f.get("windowparameter") or f.get("path")
            if plugin_id(url)==ident:valid.append((str(f.get("title") or "Saved folder"),url))
        if not valid:
            d.ok(TITLE,"Open the add-on and add the desired folder (e.g. Popular Movies or Live Channels) to Kodi Favourites. Return here and choose that folder.");return
        pick=d.select("Select favourite widget folder",[x[0] for x in valid])
        if pick<0:return
        route["widget_label"],route["widget_url"]=valid[pick]
        route.pop("widget_disabled",None)
    elif choice==2 and key=="xxx":route["widget_disabled"]=True
    else:return
    links[key]=route
    save_json("sections.json",links)
    d.notification(TITLE,"Home widget source saved",xbmcgui.NOTIFICATION_INFO)

def vfs_copy_tree(src,dest):
    local=translate(str(src))
    if os.path.isdir(local):
        shutil.copytree(local,dest);return
    dest.mkdir(parents=True,exist_ok=False)
    dirs,files=xbmcvfs.listdir(str(src).rstrip("/\\")+"/")
    if not dirs and not files:raise RuntimeError("Kodi could not read built-in Estuary.")
    for name in dirs:
        if name not in (".","..") and "/" not in name and "\\" not in name:
            vfs_copy_tree(str(src).rstrip("/\\")+"/"+name,dest/name)
    for name in files:
        if name not in (".","..") and "/" not in name and "\\" not in name:
            if not xbmcvfs.copy(str(src).rstrip("/\\")+"/"+name,str(dest/name)):
                raise RuntimeError("Unable to copy "+name)

def build_skin(show=True):
    dialog=xbmcgui.Dialog()
    if not supported():
        dialog.ok(TITLE,"This version requires Kodi 21 Omega. 21.3 is recommended.");return False
    if xbmc.getSkinDir()==SKIN_ID:
        dialog.ok(TITLE,"Switch to Estuary under Settings > Interface > Skin before rebuilding the Mobland skin. Your existing Mobland configuration is retained.")
        return False
    source="special://xbmc/addons/skin.estuary"
    try:
        p=xbmcaddon.Addon("skin.estuary").getAddonInfo("path")
        if p and (os.path.isdir(translate(p)) or xbmcvfs.exists(p.rstrip("/\\")+"/addon.xml")):source=p
    except RuntimeError:pass
    busy=xbmcgui.DialogProgress()
    busy.create(TITLE,"Building Mobland Royal Edition "+VERSION+"...")
    try:
        busy.update(15,"Copying installed Estuary and Mobland artwork...")
        report=install_skin(source,addons_dir(),RES,vfs_copy_tree)
        busy.update(85,"Registering the separate skin...")
        xbmc.executebuiltin("UpdateLocalAddons",True)
        xbmc.executebuiltin("EnableAddon("+SKIN_ID+")",True)
        busy.update(100,"Done")
    except Exception as err:
        xbmc.log("Mobland: "+traceback.format_exc(),xbmc.LOGERROR)
        busy.close();dialog.ok(TITLE,"Skin setup failed. Existing skin remains available.\n"+str(err));return False
    busy.close()
    if show:
        dialog.ok(TITLE,"Skin built. Choose Mobland Media Center in Settings > Interface > Skin (restart Kodi if not listed).")
        xbmc.executebuiltin("ActivateWindow(InterfaceSettings)")
    return True

def my_repositories():
    repository_menu(xbmcgui.Dialog(),rpc,xbmc.executebuiltin)

def open_real_debrid():
    real_debrid_menu(xbmcgui.Dialog(),addon_details,rpc,xbmc.executebuiltin,xbmcaddon.Addon,translate,profile())

def repair_home_tab():
    apply_royal()

def enabled_plugins(content):
    try:
        data=rpc("Addons.GetAddons",{"type":"xbmc.python.pluginsource","content":content,
                   "enabled":True,"installed":True,"properties":["name"]})
        return sorted([a for a in data.get("addons",[]) if SAFE_ID.fullmatch(a.get("addonid",""))],
                      key=lambda a:a.get("name",a["addonid"]).lower())
    except Exception:return []

def plugin_target(url):
    if not isinstance(url,str) or len(url)>8192 or any(ord(c)<32 for c in url):return None
    try:s=urlsplit(url)
    except ValueError:return None
    if s.scheme!="plugin" or not SAFE_ID.fullmatch(s.netloc):return None
    return s.netloc

def section_mapping():
    items=load_json("sections.json",{})
    return items if isinstance(items,dict) else {}

def effective_route(key):
    # Default links apply to existing installations too, unless explicitly customised.
    route=section_mapping().get(key)
    return route if isinstance(route,dict) else MEDIA_DEFAULTS.get(key,{})

def android_tv():
    return xbmc.getCondVisibility("System.Platform.Android")

def open_youtube_music():
    if not android_tv():
        xbmcgui.Dialog().ok(TITLE,"The YouTube Music TV launcher is available on Android TV / NVIDIA Shield. Use the Music library or assign another installed add-on on this device.")
        xbmc.executebuiltin(SECTIONS["music"][1]);return
    # Official Google LLC Android TV launcher. No scraping, sideloading or credentials.
    xbmc.executebuiltin("StartAndroidActivity("+YTM_PACKAGE+")")

def open_youtube_music_store():
    if not android_tv():
        xbmcgui.Dialog().ok(TITLE,"On your NVIDIA Shield, open Google Play Store and install YouTube Music by Google LLC.");return
    xbmc.executebuiltin("StartAndroidActivity(com.android.vending,android.intent.action.VIEW,,market://details?id="+YTM_PACKAGE+")")

def open_streaming(key,store=False):
    service=SERVICES[key]
    d=xbmcgui.Dialog()
    if android_tv():
        if store:
            xbmc.executebuiltin(android_command(key,True))
        else:
            # Official TV app uses its own login, subscription and profiles.
            xbmc.executebuiltin(android_command(key))
        return
    if not store and any(xbmc.getCondVisibility("System.Platform."+p) for p in ("Windows","Linux","OSX")):
        try:
            import webbrowser
            if webbrowser.open(service["website"],new=2):return
        except Exception:pass
    d.ok(service["title"],"Open the official "+service["title"]+" app or "+service["website"]+" on a supported device and sign in there. You can also link a compatible installed Kodi add-on through Mobland Hub. Never enter your password into Mobland.")

def streaming_menu():
    d=xbmcgui.Dialog()
    items=["Open Netflix (official app)","Open Prime Video (official app)",
           "Install Netflix (Google Play)","Install Prime Video (Google Play)",
           "Link Netflix to a Kodi add-on or folder","Link Prime Video to a Kodi add-on or folder",
           "How account sign-in works"]
    i=d.select("Mobland | Streaming accounts",items)
    if i in (0,1):open_streaming(("netflix","prime")[i])
    elif i in (2,3):open_streaming(("netflix","prime")[i-2],store=True)
    elif i in (4,5):choose_section(("netflix","prime")[i-4])
    elif i==6:
        d.ok(TITLE,"Sign in through each official streaming app using your own subscription. Existing official app sessions are reused when available. Mobland does not collect passwords, tokens or watch history. If you choose a separate Kodi add-on, use its own authorization flow. Widgets require an add-on which exposes a directory; official app sessions do not expose widgets to Kodi.")

def ensure_pvr():
    # Use Kodi's native add-on installer to choose a Kodi/platform compatible binary.
    # Do not download or copy binary packages from unofficial repositories.
    d=xbmcgui.Dialog()
    detail=addon_details(PVR_ID)
    if detail and detail.get("enabled") and detail.get("installed",True):
        return True
    if detail and detail.get("installed"):
        try:rpc("Addons.SetAddonEnabled",{"addonid":PVR_ID,"enabled":True})
        except Exception:xbmc.executebuiltin("EnableAddon("+PVR_ID+")",True)
    else:
        xbmc.executebuiltin("InstallAddon("+PVR_ID+")",True)
    detail=addon_details(PVR_ID)
    if detail and detail.get("enabled") and detail.get("installed",True):
        return True
    d.ok(TITLE,"IPTV Simple Client is not yet confirmed enabled. Accept any Kodi installation prompt. If needed, go to Add-ons > Install from repository > Kodi Add-on repository > PVR clients > IPTV Simple Client, then install and enable it. Return here to retry.")
    return False

def pvr_settings():
    if not ensure_pvr():return False
    xbmc.executebuiltin("Addon.OpenSettings("+PVR_ID+")",True)
    return True

def pvr_profile():
    return Path(translate("special://profile/addon_data/pvr.iptvsimple/"))

def free_tv_help():
    xbmcgui.Dialog().textviewer(TITLE+" | Manual PVR setup",
        "In Add-ons > My add-ons > PVR clients > IPTV Simple Client > Configure, add a NEW configuration named Mobland Free TV. Do not change your existing providers.\n\n"
        "General: choose Remote path and enter M3U playlist URL:\n"+PUBLIC_PLAYLIST_URL+
        "\n\nEPG: Remote path, XMLTV URL:\n"+EPG_URL+
        "\n\nAdd a SECOND configuration named Mobland Streaming TV. Remote playlist:\n"+FAST_PUBLIC_URL+
        "\n\nRemote EPG:\n"+FAST_EPG+
        "\n\nEnable the client and fully restart Kodi. Live TV opens the guide. Streams and programme listings may change. UK TV licence requirements apply.")

def pull_free_tv(force=False):
    """Refresh our curated playlist at setup and at most once/day on opening Live TV."""
    path=profile()/CACHE_FILENAME
    last=load_json("free-tv-refresh.json",{})
    if not force and path.is_file() and time.time()-float(last.get("attempt",0))<86400:
        return path.read_bytes(),None
    try:previous=path.read_bytes()
    except OSError:previous=None
    data,matched=refresh_chan_sky(previous)
    save_json("free-tv-refresh.json",{"attempt":time.time(),"matched":matched})
    return data,matched

def configure_free_tv():
    d=xbmcgui.Dialog()
    if not supported():
        d.ok(TITLE,"Mobland Free TV is configured for Kodi 21 Omega.");return False
    if not d.yesno(TITLE,
        "Add the "+str(EXPECTED_CHANNELS)+"-channel Mobland Free TV playlist, importing the selected chan-sky GitHub broadcaster feeds and UK and streaming-TV programme guides? Your other PVR configurations and home shortcuts are retained. Free-to-watch streams remain subject to regional restrictions and UK TV licence requirements."):
        return False
    if not ensure_pvr():return False
    try:
        data,matched=pull_free_tv(force=True)
        write_instances(pvr_profile(),profile(),RES,data)
        links=section_mapping()
        links["livetv"]=dict(MEDIA_DEFAULTS["livetv"])
        save_json("sections.json",links)
    except Exception as err:
        xbmc.log("Mobland Free TV configuration failed: "+traceback.format_exc(),xbmc.LOGERROR)
        d.ok(TITLE,"Could not create the separate PVR configuration. Existing providers were not overwritten. Manual setup instructions follow.")
        free_tv_help();return False
    d.ok(TITLE,"Mobland Free TV: "+str(EXPECTED_CHANNELS)+" channel references configured. "+str(matched)+" of "+str(UPSTREAM_COUNT)+" selected source entries refreshed from chan-sky; known playlist entries retained for any unavailable source. Exit Kodi completely, then reopen Kodi and allow IPTV Simple Client time to import the channels and guide. Select Live TV to open the EPG. Availability depends on the broadcasters and guide provider.")
    return True

def open_live_tv():
    d=xbmcgui.Dialog()
    if not ensure_pvr():return
    if not xbmc.getCondVisibility("Pvr.HasTVChannels"):
        installed=owned_instance(pvr_profile())
        choices=["Open TV Guide","Install or refresh chan-sky Free TV + EPG","Configure my own IPTV source","Show manual setup details"]
        if installed:
            prompt="Channels not loaded yet. If you just configured Mobland Free TV, fully exit and restart Kodi."
        else:
            prompt="No channels loaded. Install the Mobland Free TV starter lineup or configure your own source."
        pick=d.select(prompt,choices)
        if pick==1:configure_free_tv();return
        if pick==2:pvr_settings();return
        if pick==3:free_tv_help();return
        if pick!=0:return
    # Only refresh our own playlist, never a user's custom IPTV configuration.
    if owned_instance(pvr_profile()) or owned_instance(pvr_profile(),fast=True):
        try:
            data,matched=pull_free_tv()
            if matched is not None:refresh_owned_playlists(pvr_profile(),profile(),data)
        except Exception:
            xbmc.log("Mobland Free TV source refresh failed: "+traceback.format_exc(),xbmc.LOGWARNING)
    xbmc.executebuiltin("ActivateWindow(TVGuide)")

def configure_media_links():
    d=xbmcgui.Dialog()
    if not d.yesno(TITLE,"Link Music to the official YouTube Music TV app and Live TV to Kodi IPTV Simple Client? This replaces only these two section shortcuts; other links remain unchanged."):
        return False
    links=section_mapping()
    for key in ("music","livetv"):links[key]=dict(MEDIA_DEFAULTS[key])
    save_json("sections.json",links)
    ready=ensure_pvr()
    d.ok(TITLE,"Music and Live TV links saved. Install YouTube Music by Google LLC from the Shield Play Store if not installed. "+("IPTV Simple Client is enabled. Use Install / refresh chan-sky Free TV + EPG in the Hub to add the starter channels." if ready else "IPTV Simple Client installation still needs confirmation or a retry.")+" The starter channels are added using the separate Free TV setup option.")
    return ready

def choose_section(key=None):
    d=xbmcgui.Dialog()
    links=section_mapping()
    if key not in SECTIONS:
        keys=list(SECTIONS)
        options=[SECTIONS[k][0]+"   •   "+effective_route(k).get("label","Kodi default") for k in keys]
        selected=d.select("Mobland | Choose home section",options)
        if selected<0:return False
        key=keys[selected]
    title,_,content=SECTIONS[key]
    options=["Use Kodi default","Link installed "+content+" add-on","Link a saved Kodi favourite"]
    if key=="xxx":options[0]="Remove assigned add-on (keep menu, bookmarks and videos)"
    if key in SERVICES:options[0]="Use "+MEDIA_DEFAULTS[key]["label"]
    elif key in MEDIA_DEFAULTS:options.append("Use "+MEDIA_DEFAULTS[key]["label"])
    pick=d.select("Link "+title,options)
    if pick<0:return False
    if pick==0:
        if key in SERVICES:links[key]=default_route(key)
        elif key in MEDIA_DEFAULTS:links[key]={"kind":"native","label":"Kodi default"}
        else:links.pop(key,None)
    elif pick==3 and key in MEDIA_DEFAULTS:
        links[key]=dict(MEDIA_DEFAULTS[key])
    elif pick==1:
        plugins=enabled_plugins(content)
        if not plugins:
            d.ok(TITLE,"No enabled "+content+" add-ons yet. Install one using Kodi's Add-ons > Install from repository, then return here.")
            return False
        sel=d.select(title+" | Installed add-ons",[x.get("name",x["addonid"]) for x in plugins])
        if sel<0:return False
        a=plugins[sel]
        links[key]={"label":a.get("name",a["addonid"]),"url":"plugin://"+a["addonid"]+"/"}
    else:
        try: favs=rpc("Favourites.GetFavourites",{"type":"window","properties":["windowparameter","path","window"]}).get("favourites",[])
        except Exception:favs=[]
        usable=[]
        for f in favs:
            url=f.get("windowparameter") or f.get("path")
            ident=plugin_target(url)
            if ident and (addon_details(ident) or {}).get("enabled"):
                usable.append((f.get("title",ident),url))
        if not usable:
            d.ok(TITLE,"Open an installed add-on, highlight a folder such as Sports or Movies and add it to Favourites. Return here to link that exact folder.")
            return False
        sel=d.select(title+" | Favourites",[x[0] for x in usable])
        if sel<0:return False
        links[key]={"label":usable[sel][0],"url":usable[sel][1]}
    save_json("sections.json",links)
    d.notification(TITLE,title+" shortcut and home widget saved",xbmcgui.NOTIFICATION_INFO,3000)
    return True

def launch(key):
    if key=="xxx":private_menu();return
    if key not in SECTIONS:return
    title,action,content=SECTIONS[key]
    route=effective_route(key)
    kind=route.get("kind")
    if key in SERVICES and kind=="official_streaming":
        open_streaming(key);return
    if key=="debrid" and kind=="real_debrid":
        open_real_debrid();return
    if key=="music" and kind=="youtube_music":
        open_youtube_music();return
    if key=="livetv" and kind=="pvr":
        open_live_tv();return
    url=route.get("url","")
    ident=plugin_target(url)
    if ident:
        detail=addon_details(ident)
        if detail and detail.get("enabled"):
            # JSON-RPC avoids interpolating an arbitrary plugin URL in a Kodi built-in action.
            window={"audio":"music","image":"pictures"}.get(content,"videos")
            try:
                rpc("GUI.ActivateWindow",{"window":window,"parameters":[url,"return"]})
                return
            except Exception:
                xbmcgui.Dialog().notification(TITLE,"Couldn't open assigned shortcut; using Kodi default.",xbmcgui.NOTIFICATION_WARNING,3500)
        else:
            xbmcgui.Dialog().notification(TITLE,"Assigned add-on is unavailable; using Kodi default.",xbmcgui.NOTIFICATION_WARNING,3500)
    if key=="sports" and not ident:
        if xbmcgui.Dialog().yesno(TITLE,"Live Sports is not linked. Assign an installed video add-on now?"):
            choose_section(key)
            current=section_mapping().get(key,{})
            if plugin_target(current.get("url")):
                launch(key);return
    if key in SERVICES:
        open_streaming(key);return
    xbmc.executebuiltin(action)

def complete():
    dialog=xbmcgui.Dialog()
    if not supported():
        dialog.ok(TITLE,"Install Kodi 21.3 Omega before running this setup.");return
    if not dialog.yesno(TITLE,"Build the latest Mobland skin and set up the IPTV Simple Client? No third-party repositories will be installed. Add your own trusted repositories from My repositories."):
        return
    built=build_skin(show=False)
    # Install only the official PVR from Kodi.
    configure_media_links()
    configure_free_tv()
    if built:
        dialog.ok(TITLE,"Select Mobland Media Center under Settings > Interface > Skin. The Mobland Hub lets you link each section to an installed add-on.")
        xbmc.executebuiltin("ActivateWindow(InterfaceSettings)")

def hub():
    d=xbmcgui.Dialog()
    items=[
       "Complete setup — skin + PVR (no bundled repositories)",
       "My repositories / clean up old repositories",
       "Build or update Mobland skin only",
       "Customise home section links",
       "Install my own repository ZIP",
       "Open Kodi add-ons",
       "Reset section links to native Kodi defaults",
       "Set up Music + Live TV (YouTube Music / IPTV Simple Client)",
       "Configure IPTV Simple Client (M3U / EPG)",
       "Install YouTube Music on Shield (Google Play)",
       "Install / refresh chan-sky Free TV + EPG",
       "Show Free TV manual setup details",
       "Real-Debrid Account Centre",
       "Automatic updates / installed version",
       "Apply / repair Royal Platinum skin",
       "Toggle gold border pulse (animated / steady)",
       "Choose widget folder for a section",
       "Royal Platinum skin status",
       "Netflix & Prime Video account centre",
       "Mobland Gaming Centre",
       "XXX (add-on, videos & bookmarks)",
       "VPN centre (Proton VPN)",
    ]
    pick=d.select("MOBLAND MEDIA CENTER | Hub "+VERSION,items)
    if pick==0:complete()
    elif pick==1:my_repositories()
    elif pick==2:build_skin()
    elif pick==3:choose_section()
    elif pick==4:install_own_repository(d,xbmc.executebuiltin)
    elif pick==5:xbmc.executebuiltin("ActivateWindow(addonbrowser)")
    elif pick==6 and d.yesno(TITLE,"Reset all home section shortcuts? This does not uninstall any add-ons."):
        save_json("sections.json",{k:(default_route(k) if k in SERVICES else {"kind":"native","label":"Kodi default"}) for k in MEDIA_DEFAULTS});d.notification(TITLE,"Section links reset",xbmcgui.NOTIFICATION_INFO)
    elif pick==7:configure_media_links()
    elif pick==8:pvr_settings()
    elif pick==9:open_youtube_music_store()
    elif pick==10:configure_free_tv()
    elif pick==11:free_tv_help()
    elif pick==12:open_real_debrid()
    elif pick==13:update_menu(d,rpc,xbmc.executebuiltin)
    elif pick==14:apply_royal()
    elif pick==15:
        if xbmc.getSkinDir()!=SKIN_ID:
            d.ok(TITLE,"Activate the Mobland skin first.")
        else:
            xbmc.executebuiltin("Skin.ToggleSetting(MoblandStaticGold)")
            d.notification(TITLE,"Gold border pulse setting changed",xbmcgui.NOTIFICATION_INFO)
    elif pick==16:widget_folder()
    elif pick==17:d.textviewer(TITLE,layout_status(addons_dir(),xbmc.getSkinDir()))
    elif pick==18:streaming_menu()
    elif pick==19:gaming_menu()
    elif pick==20:private_menu()
    elif pick==21:vpn_menu()

def vpn_menu(direct=False):
    from vpn_hub import menu
    menu(xbmcgui.Dialog(),android_tv(),xbmc.executebuiltin,xbmcvfs.listdir,direct=direct)

def private_menu():
    from private_hub import menu, open_user_bookmark
    d=xbmcgui.Dialog()
    def choose_video():
        path=d.browseSingle(1,"Choose your own local video","files",".mp4|.mkv|.avi|.mov|.m4v|.webm|.mpeg|.mpg|.ts|.wmv")
        return translate(path) if path else ""
    def assigned_label():
        route=effective_route("xxx")
        ident=plugin_target(route.get("url"))
        return route.get("label") or ident if ident else ""
    def open_assigned():
        from section_shortcut import open_video_shortcut
        return open_video_shortcut(d,effective_route("xxx"),addon_details,rpc)
    menu(d,profile(),choose_video,lambda p:xbmc.Player().play(p),
         lambda url:open_user_bookmark(d,url,android_tv(),xbmc.executebuiltin,xbmcvfs.listdir),
         assigned_label,lambda:choose_section("xxx"),open_assigned,lambda:widget_folder("xxx"))

def gaming_menu():
    from retro_hub import menu
    menu(profile(),addon_details,xbmc.executebuiltin)

if __name__=="__main__":
    args=sys.argv[1:]
    if len(args)>=2 and args[0]=="launch":launch(args[1])
    elif len(args)>=2 and args[0]=="assign":choose_section(args[1])
    elif args and args[0]=="widgets":sync_widgets()
    elif args and args[0]=="games":gaming_menu()
    elif args and args[0]=="vpn":vpn_menu(direct=True)
    elif args and args[0] in ("xxx","phone","tiktok"):private_menu()
    else:hub()
