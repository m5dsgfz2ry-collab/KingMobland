"""Official TikTok website shortcuts for Android TV / desktop.

TikTok's dedicated TV app was discontinued. This launcher uses the open-source
TV Bro browser installed by the user, or a desktop's normal web browser.
No TikTok credentials, videos, sessions, or private APIs are accessed.
"""
import re
import webbrowser
BASE="https://www.tiktok.com/"
TV_BRO="com.phlox.tvwebbrowser"
HANDLE=re.compile(r"^[A-Za-z0-9_.]{1,24}$")

def normalise_handle(value):
    if not isinstance(value,str):return ""
    value=value.strip().lstrip("@")
    return value if HANDLE.fullmatch(value) and not value.endswith(".") else ""

def destination(kind,handle=""):
    if kind=="home":return BASE
    if kind=="live":return BASE+"live"
    if kind=="profile":
        name=normalise_handle(handle)
        return BASE+"@"+name if name else ""
    return ""

def android_command(kind,handle=""):
    url=destination(kind,handle)
    if not url:return ""
    return "StartAndroidActivity("+TV_BRO+",android.intent.action.VIEW,,"+url+")"

def store_command():
    return "StartAndroidActivity(com.android.vending,android.intent.action.VIEW,,market://details?id="+TV_BRO+")"

def menu(dialog,is_android,builtin,load,save):
    while True:
        data=load("tiktok.json",{})
        data=data if isinstance(data,dict) else {}
        username=normalise_handle(data.get("handle",""))
        items=["Watch TikTok (official website)","TikTok LIVE (official website)",
               "My TikTok profile"+(" — @"+username if username else ""),
               "Set / change my TikTok username","Install TV Bro browser from Google Play",
               "Cast TikTok from my phone to Shield","About TikTok on Shield"]
        i=dialog.select("MOBLAND | TikTok",items)
        if i<0:return
        if i in (0,1,2):
            kind=("home","live","profile")[i]
            url=destination(kind,username)
            if not url:
                dialog.ok("TikTok","Set your public TikTok username first. Do not enter your password.")
                continue
            if is_android:
                if not data.get("browser_confirmed"):
                    answer=dialog.select("TikTok uses TV Bro on Shield",["Open with TV Bro (already installed)","Install TV Bro from Google Play"])
                    if answer==1:builtin(store_command());return
                    if answer!=0:continue
                    data["browser_confirmed"]=True;save("tiktok.json",data)
                # User owns the browser and any logged-in TikTok session.
                builtin(android_command(kind,username));return
            try:
                if webbrowser.open(url,new=2):return
            except Exception:pass
            dialog.ok("TikTok","Open "+url+" in your usual browser.");return
        elif i==3:
            raw=dialog.input("Public TikTok username (not password)",username)
            if not raw:continue
            value=normalise_handle(raw)
            if not value:
                dialog.ok("TikTok","Use your public @username, with letters, numbers, underscores or periods (up to 24 characters).");continue
            data["handle"]=value;save("tiktok.json",data)
        elif i==4:
            if is_android:builtin(store_command());return
            dialog.ok("TikTok","TV Bro is for Android TV. Use your usual browser on this device.")
        elif i==5:
            dialog.ok("Cast to Shield","Connect your phone and Shield to the same Wi-Fi network. If your TikTok app offers Cast to TV, select it, choose SHIELD and play. If not available, use another supported casting method. Availability depends on your TikTok app, region and device.")
        elif i==6:
            dialog.ok("TikTok","TikTok's dedicated TV app has been discontinued. Install TV Bro from Google Play and use the official TikTok website via the shortcuts. Website video, LIVE and sign-in compatibility depend on the browser and TikTok. Mobland does not collect your password, copy videos or access private account data.")
