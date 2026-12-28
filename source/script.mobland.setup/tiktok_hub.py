"""Official TikTok website shortcuts for Android TV / desktop.

TikTok's TV app is discontinued. Kodi's Android app directory is used solely
to find installed, known browsers. Browser selection is kept local. Android
launches apps; TikTok handles all login, playback and account information.
"""
import re
import webbrowser
BASE="https://www.tiktok.com/"
TV_BRO="com.phlox.tvwebbrowser"
TV_BRO_ACTIVITY="com.phlox.tvwebbrowser.activity.main.MainActivity"
TIKTOK_APP="com.zhiliaoapp.musically"
PLAY_STORE="com.android.vending"
ANDROID_APPS="androidapp://sources/apps/"
BROWSERS={
    TV_BRO:"TV Bro",
    "com.tcl.browser":"BrowseHere",
    "com.internet.tvbrowser":"Browser for Android TV",
    "com.android.chrome":"Chrome",
    "org.mozilla.firefox":"Firefox",
}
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

def installed_packages(listdir):
    """Read Kodi's native app directory; keep only known app IDs, never log it.

    None indicates no reliable result (e.g. app visibility restrictions).
    An empty set means apps were discovered but no supported apps were found.
    """
    try:
        folders,files=listdir(ANDROID_APPS)
        names=set(str(p).rsplit("/",1)[-1] for p in list(folders)+list(files))
        if not names:return None
        return names.intersection(set(BROWSERS)|{TIKTOK_APP,PLAY_STORE})
    except Exception:return None

def android_command(kind,handle="",package=TV_BRO,explicit=False):
    url=destination(kind,handle)
    if not url or package not in BROWSERS:return ""
    command="StartAndroidActivity("+package+",android.intent.action.VIEW,,"+url
    # TV Bro's exported MainActivity accepts HTTPS VIEW; explicit component
    # avoids Android failing to find a matching implicit intent filter.
    if explicit and package==TV_BRO:command+=",,,,,"+TV_BRO_ACTIVITY
    return command+")"

def launch_command(package):
    if package not in BROWSERS and package not in (TIKTOK_APP,PLAY_STORE):return ""
    return "StartAndroidActivity("+package+")"

def store_command():
    return launch_command(PLAY_STORE)

def app_directory(builtin):
    builtin("ActivateWindow(Programs,"+ANDROID_APPS+",return)")

def open_store(dialog,builtin,installed):
    dialog.ok("TikTok | Install a TV browser","Open Google Play Store on your Shield and search for TV Bro or BrowseHere. Install one of them, then return to Mobland and choose the browser. If the Store doesn't open from Kodi, open it from Shield Home > Apps.")
    if installed is not None and PLAY_STORE in installed:builtin(store_command())
    else:app_directory(builtin)

def choose_browser(dialog,data,installed,save):
    # If Android/Kodi can't enumerate apps, ask the user to choose the one
    # they actually installed. Never infer that it is installed or offer a
    # third-party APK.
    candidates=[p for p in BROWSERS if installed is None or p in installed]
    if not candidates:return None
    title="Choose an installed browser" if installed is not None else "Choose the browser you have installed"
    choices=[BROWSERS[p]+(" (previously selected)" if data.get("browser_package")==p else "") for p in candidates]
    i=dialog.select(title,choices)
    if i<0:return None
    p=candidates[i];data["browser_package"]=p
    data.pop("browser_confirmed",None)
    save("tiktok.json",data)
    return p

def select_installed_browser(dialog,data,installed,save):
    preferred=data.get("browser_package")
    if preferred in BROWSERS and (installed is None or preferred in installed):return preferred
    return choose_browser(dialog,data,installed,save)

def missing_browser_menu(dialog,builtin,installed):
    choice=dialog.select("No supported TV browser detected",[
        "Install TV Bro or BrowseHere using Google Play",
        "Show apps installed on Shield",
        "Cancel and try casting from my phone",
    ])
    if choice==0:open_store(dialog,builtin,installed)
    elif choice==1:app_directory(builtin)
    return choice in (0,1)

def open_web(dialog,kind,username,is_android,builtin,data,save,installed):
    url=destination(kind,username)
    if not url:
        dialog.ok("TikTok","Set your public username first. Do not enter your password.")
        return False
    if not is_android:
        try:
            if webbrowser.open(url,new=2):return True
        except Exception:pass
        dialog.ok("TikTok","Open "+url+" in your usual browser.");return True
    if installed is not None and not any(p in installed for p in BROWSERS):
        return missing_browser_menu(dialog,builtin,installed)
    package=select_installed_browser(dialog,data,installed,save)
    if not package:return False
    if data.get("launch_mode")=="manual":
        dialog.ok("TikTok | Open browser","The browser will open without an app-link. Enter this official address or use a bookmark:\n"+url)
        builtin(launch_command(package))
    else:
        builtin(android_command(kind,username,package,explicit=True))
    return True

def repair_menu(dialog,builtin,data,save,installed):
    preferred=data.get("browser_package")
    name=BROWSERS.get(preferred,"Not selected")
    status="Installed app list unavailable" if installed is None else ", ".join(BROWSERS[p] for p in BROWSERS if p in installed) or "No supported browser detected"
    choices=["Choose or change browser","Open browser normally (no deep link)","Use direct TikTok web links",
             "Install browser from Google Play","Show installed Shield apps","Browser troubleshooting"]
    i=dialog.select("TikTok browser repair | "+name,choices)
    if i==0:
        if not choose_browser(dialog,data,installed,save) and installed is not None and not any(p in installed for p in BROWSERS):
            return missing_browser_menu(dialog,builtin,installed)
    elif i==1:
        package=select_installed_browser(dialog,data,installed,save)
        if not package:
            if installed is not None and not any(p in installed for p in BROWSERS):return missing_browser_menu(dialog,builtin,installed)
            return False
        data["launch_mode"]="manual";save("tiktok.json",data)
        dialog.ok("TikTok","The browser will open normally. Type tiktok.com in its address bar, bookmark it, and use Log in > Use QR code. The same browser will be reused for TikTok.")
        builtin(launch_command(package));return True
    elif i==2:
        data["launch_mode"]="direct";save("tiktok.json",data)
        dialog.ok("TikTok","Direct web links restored. If an app cannot be found, choose Open browser normally instead.")
    elif i==3:open_store(dialog,builtin,installed);return True
    elif i==4:app_directory(builtin);return True
    elif i==5:
        dialog.ok("TikTok browser status",status+"\n\nIf TikTok's website displays Open app or a download prompt, stay on the official website instead. Open the browser normally and enter tiktok.com. If offered, use its desktop-site display mode. QR sign-in and LIVE depend on TikTok's browser support. Switch browser or cast from your phone if needed.")
    return False

def menu(dialog,is_android,builtin,load,save,listdir=None):
    while True:
        data=load("tiktok.json",{})
        data=dict(data) if isinstance(data,dict) else {}
        username=normalise_handle(data.get("handle",""))
        installed=installed_packages(listdir) if is_android and listdir else None
        actions=[
            ("qr","Scan QR code to sign in"),
            ("home","Watch TikTok (official website)"),
            ("live","TikTok LIVE (official website)"),
            ("profile","My TikTok profile"+(" — @"+username if username else "")),
            ("handle","Set / change my TikTok username"),
            ("repair","Browser setup / repair"),
            ("native","Open installed TikTok mobile app (if available)"),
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
                dialog.ok("TikTok | QR sign-in","On the TV, choose Scan QR code to sign in. In your signed-in TikTok phone app, open Profile, find My QR code / QR code, then tap the scan icon. Scan the code on your own TV and approve only if the device details match. Refresh the official page if its code expires. Do not share a live login code.")
                continue
            if choice==1:kind="login"
            else:continue
        if kind in ("qr","home","live","profile","login"):
            if open_web(dialog,kind,username,is_android,builtin,data,save,installed):return
        elif kind=="handle":
            raw=dialog.input("Public TikTok username (not password)",username)
            if not raw:continue
            value=normalise_handle(raw)
            if not value:
                dialog.ok("TikTok","Use your public @username, with letters, numbers, underscores or periods (up to 24 characters).");continue
            data["handle"]=value;save("tiktok.json",data)
        elif kind=="repair":
            if not is_android:
                dialog.ok("TikTok","This device uses your regular desktop browser.");continue
            if repair_menu(dialog,builtin,data,save,installed):return
        elif kind=="native":
            if is_android and installed is not None and TIKTOK_APP in installed:
                builtin(launch_command(TIKTOK_APP));return
            dialog.ok("TikTok","The TikTok mobile app has not been detected as a launchable installed app. The dedicated TV app was discontinued, so use a TV browser or phone casting. Mobland does not sideload apps.")
        elif kind=="cast":
            dialog.ok("Cast to Shield","Connect your phone and Shield to the same Wi-Fi network. If your TikTok app offers Cast to TV, select it, choose SHIELD and play. If not available, use another supported casting method. Availability depends on your TikTok app, region and device.")
        elif kind=="about":
            dialog.ok("TikTok","TikTok's dedicated TV app has been discontinued. Mobland can open installed browsers, an already-installed mobile app if detected, or guide you through casting. The website may not support every mobile feature. Use Browser setup / repair to choose another browser or launch it normally instead of opening a web link. TikTok handles sign-in; Mobland never handles your passwords or sessions.")
