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
from home_migration import apply_home_tab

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
    home_done=False
    next_check=time.monotonic()+35
    next_debrid=time.monotonic()+15
    profile=Path(xbmcvfs.translatePath(xbmcaddon.Addon("script.mobland.setup").getAddonInfo("profile")))
    while not monitor.abortRequested():
        try:
            playing=player.isPlaying()
            now=time.monotonic()
            if not home_done and not playing:
                active=xbmc.getSkinDir()==SKIN_ID
                if not active or (xbmc.getCondVisibility("Window.IsActive(Home)") and not xbmc.getCondVisibility("System.HasModalDialog")):
                    outcome=apply_home_tab(Path(xbmcvfs.translatePath("special://home/addons/")))
                    home_done=True
                    if outcome=="updated" and active:xbmc.executebuiltin("ReloadSkin()")
            if now>=next_check:
                result=watcher.tick(playing)
                next_check=now+(120 if result=="busy" else PERIOD)
            if now>=next_debrid:
                if not playing and not xbmc.getCondVisibility("System.HasModalDialog"):
                    scan_debrid(profile,rpc,xbmcvfs.translatePath,lambda msg:xbmcgui.Dialog().notification("Mobland | Real-Debrid",msg,xbmcgui.NOTIFICATION_INFO,6500))
                    next_debrid=now+DEBRID_PERIOD
                else:
                    next_debrid=now+20
            wait=max(1,min(20 if not home_done else PERIOD,next_check-time.monotonic(),next_debrid-time.monotonic()))
        except Exception:
            # Network and Kodi metadata outages are deliberately non-disruptive.
            wait=60
        if monitor.waitForAbort(wait):break

if __name__=="__main__":run()
