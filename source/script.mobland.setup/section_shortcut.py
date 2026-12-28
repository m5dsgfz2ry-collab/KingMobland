"""Open a user-assigned, installed video plugin via structured Kodi JSON-RPC."""
from widgets import plugin_id

def open_video_shortcut(dialog,route,addon_details,rpc):
    url=route.get("url","") if isinstance(route,dict) else ""
    ident=plugin_id(url)
    if not ident:
        dialog.ok("MOBLAND","Choose an installed video add-on first.")
        return False
    details=addon_details(ident) or {}
    if not details.get("enabled") or not details.get("installed",True):
        dialog.ok("MOBLAND","The assigned add-on is unavailable. Enable it or choose a different add-on.")
        return False
    try:rpc("GUI.ActivateWindow",{"window":"videos","parameters":[url,"return"]})
    except Exception:
        dialog.ok("MOBLAND","Couldn't open the assigned add-on. Check it is working in Kodi's Add-ons menu.")
        return False
    return True
