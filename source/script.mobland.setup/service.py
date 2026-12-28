"""Quiet Kodi service: apply the official Mobland home-menu migration once,
then request standard repository refresh only for new Mobland releases.
"""
import json,time
from pathlib import Path
import xbmc
import xbmcvfs
import xbmcaddon
import xbmcgui
from debrid_watch import scan as scan_debrid, PERIOD as DEBRID_PERIOD
from update_watch import Watcher,PERIOD
from skin_builder import SKIN_ID
from platinum_upgrade import apply_platinum
from widgets import publish

def rpc(method,params):
    raw=xbmc.executeJSONRPC(json.dumps({"jsonrpc":"2.0","id":1,"method":method,"params":params}))
    msg=json.loads(raw)
    if "error" in msg:raise RuntimeError("Kodi metadata query unavailable")
    return msg.get("result")

def run():
    monitor=xbmc.Monitor()
    player=xbmc.Player()
    watcher=Watcher(rpc,xbmc.executebuiltin)
    # Apply the home XML only when not watching and the active Mobland skin is
    # idle on Home. An unrecognised/custom layout is never overwritten.
    if monitor.waitForAbort(10):return
    layout_done=False
    def sync_widgets():
        def enabled(ident):
            try:
                d=rpc("Addons.GetAddonDetails",{"addonid":ident,"properties":["enabled","installed"]})["addon"]
                return d.get("enabled") and d.get("installed",True)
            except Exception:return False
        publish(profile,xbmcgui.Window(10000),enabled)
    next_widgets=0
    resource_dir=Path(__file__).resolve().parent/"resources"
    next_check=time.monotonic()+35
    next_debrid=time.monotonic()+15
    profile=Path(xbmcvfs.translatePath(xbmcaddon.Addon("script.mobland.setup").getAddonInfo("profile")))
    while not monitor.abortRequested():
        try:
            playing=player.isPlaying()
            now=time.monotonic()
            if now>=next_widgets:
                sync_widgets()
                next_widgets=now+60
            if not layout_done and not playing:
                active=xbmc.getSkinDir()==SKIN_ID
                if not active or (xbmc.getCondVisibility("Window.IsActive(Home)") and not xbmc.getCondVisibility("System.HasModalDialog")):
                    addons=Path(xbmcvfs.translatePath("special://home/addons/"))
                    outcome=apply_platinum(addons,resource_dir)
                    layout_done=True
                    if active and outcome=="updated":
                        xbmc.executebuiltin("ReloadSkin()")
                    elif active and outcome not in ("current","no-skin"):
                        xbmcgui.Dialog().notification("Mobland Royal Platinum","Open Mobland Hub > Apply / repair Royal Platinum skin.",xbmcgui.NOTIFICATION_INFO,6000)
            if now>=next_check:
                result=watcher.tick(playing)
                next_check=now+(120 if result=="busy" else PERIOD)
            if now>=next_debrid:
                if not playing and not xbmc.getCondVisibility("System.HasModalDialog"):
                    scan_debrid(profile,rpc,xbmcvfs.translatePath,lambda msg:xbmcgui.Dialog().notification("Mobland | Real-Debrid",msg,xbmcgui.NOTIFICATION_INFO,6500))
                    next_debrid=now+DEBRID_PERIOD
                else:
                    next_debrid=now+20
            wait=max(1,min(20 if not layout_done else PERIOD,next_check-time.monotonic(),next_debrid-time.monotonic(),next_widgets-time.monotonic()))
        except Exception:
            # Network and Kodi metadata outages are deliberately non-disruptive.
            wait=60
        if monitor.waitForAbort(wait):break

if __name__=="__main__":run()
