"""Official TikTok website shortcuts for Android TV / desktop.

TikTok's dedicated TV app was discontinued. This launcher uses the open-source
TV Bro browser installed by the user, or a desktop's normal web browser.
No TikTok credentials, videos, sessions, or private APIs are accessed.
Only TikTok itself generates the temporary QR sign-in challenge; it is
opened directly in the user-owned browser and confirmed using the phone.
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
    if kind=="qr":return BASE+"login/qrcode"
    if kind=="login":return BASE+"login"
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
        actions=[
            ("qr","Scan QR code to sign in"),
            ("home","Watch TikTok (official website)"),
            ("live","TikTok LIVE (official website)"),
            ("profile","My TikTok profile"+(" — @"+username if username else "")),
            ("handle","Set / change my TikTok username"),
            ("browser","Install TV Bro browser from Google Play"),
            ("cast","Cast TikTok from my phone to Shield"),
            ("qr_help","QR sign-in help / standard login page"),
            ("about","About TikTok on Shield"),
        ]
        i=dialog.select("MOBLAND | TikTok", [label for _,label in actions])
        if i<0:return
        kind=actions[i][0]
        if kind=="qr_help":
            choice=dialog.select("TikTok | QR sign-in",[
                "How to scan the login QR code",
                "Open the standard TikTok sign-in page (choose Use QR code)",
            ])
            if choice==0:
                dialog.ok("TikTok | QR sign-in","On the TV, choose Scan QR code to sign in. On your signed-in TikTok phone app, open Profile, find My QR code / QR code, then tap the scan icon. Point at the TikTok code on your own TV and approve the login only if the details match. Refresh the official page if its code expires. Do not share a login code or screenshot.")
                continue
            if choice==1:kind="login"
            else:continue
        if kind in ("qr","home","live","profile","login"):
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
        elif kind=="handle":
            raw=dialog.input("Public TikTok username (not password)",username)
            if not raw:continue
            value=normalise_handle(raw)
            if not value:
                dialog.ok("TikTok","Use your public @username, with letters, numbers, underscores or periods (up to 24 characters).");continue
            data["handle"]=value;save("tiktok.json",data)
        elif kind=="browser":
            if is_android:builtin(store_command());return
            dialog.ok("TikTok","TV Bro is for Android TV. Use your usual browser on this device.")
        elif kind=="cast":
            dialog.ok("Cast to Shield","Connect your phone and Shield to the same Wi-Fi network. If your TikTok app offers Cast to TV, select it, choose SHIELD and play. If not available, use another supported casting method. Availability depends on your TikTok app, region and device.")
        elif kind=="about":
            dialog.ok("TikTok","TikTok's dedicated TV app has been discontinued. Install TV Bro from Google Play and use the official TikTok website via the shortcuts. For QR login, select Scan QR code to sign in and approve TikTok’s own code in the phone app. If the QR route is unavailable, open the standard sign-in page and choose Use QR code. Website video, LIVE and sign-in compatibility depend on the browser and TikTok. Mobland does not collect your password, copy videos or access private account data.")
