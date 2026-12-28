"""Phone mirroring shortcuts. The installed receiver, not Kodi, handles pairing."""
CAST_TV="com.sand.aircasttv"
AIRSCREEN="com.ionitech.airscreen"
PLAY_STORE="com.android.vending"
ANDROID_APPS="androidapp://sources/apps/"
RECEIVERS={CAST_TV:"AirDroid Cast TV",AIRSCREEN:"AirScreen - AirPlay & Cast"}
TITLE="MOBLAND | Phone"
QR_HELP=("Connect the iPhone and Shield to the same home network (Wi-Fi or Ethernet). "
         "Install AirDroid Cast TV on Shield from Google Play and AirDroid Cast on iPhone from the App Store. "
         "Open the TV receiver to display its live QR code. Open AirDroid Cast on iPhone, scan the TV's QR code "
         "or enter its cast code, accept any receiver prompt, then tap Start Broadcast on the iPhone. "
         "Stop mirroring from your iPhone when finished. Never share your live pairing code. "
         "The receiver app controls pairing, availability and any fees.")
AIRPLAY_HELP=("Install AirScreen - AirPlay & Cast from Google Play on Shield and start its AirPlay receiver. "
              "Connect both devices to the same home network. On iPhone, open Control Centre, tap Screen Mirroring, "
              "choose the receiver name displayed on TV, and enter the TV's passcode if prompted. "
              "To stop, open Screen Mirroring and choose Stop Mirroring. AirScreen can contain ads or paid features.")
LIMITS=("Mobland opens the installed receiver; it does not implement an AirPlay server or capture your screen. "
        "Neither activation nor credentials are stored by Mobland. Protected videos may display a black screen. "
        "If a receiver is not available for your Shield, use the other option or an AirPlay-compatible TV. "
        "Keep both devices on the same non-guest network and approve pairing only on your own TV.")

def installed_packages(listdir):
    if not listdir:return None
    try:
        folders,files=listdir(ANDROID_APPS)
        names={str(v).rstrip("/").rsplit("/",1)[-1] for v in list(folders)+list(files)}
        if not names:return None
        return names.intersection(set(RECEIVERS)|{PLAY_STORE})
    except Exception:return None

def launch_command(package):
    if package not in RECEIVERS and package!=PLAY_STORE:return ""
    return "StartAndroidActivity("+package+")"

def apps(builtin):
    builtin("ActivateWindow(Programs,"+ANDROID_APPS+",return)")

def install(dialog,builtin,installed,package):
    dialog.ok(TITLE,"In Google Play on Shield, search for "+RECEIVERS[package]+
              ". Install the official receiver, then reopen Phone in Mobland. "
              "If Google Play does not open here, use Shield Home > Apps > Google Play Store. "
              "No APK is downloaded or installed by Mobland.")
    if installed is not None and PLAY_STORE in installed:builtin(launch_command(PLAY_STORE))
    else:apps(builtin)

def receiver(dialog,builtin,installed,package):
    if installed is not None and package in installed:
        builtin(launch_command(package));return True
    if installed is None:
        options=["I already installed "+RECEIVERS[package]+" — open it",
                 "Install "+RECEIVERS[package]+" using Google Play","Show apps on Shield"]
        choice=dialog.select(TITLE+" | App detection unavailable",options)
        if choice==0:builtin(launch_command(package));return True
        if choice==1:install(dialog,builtin,installed,package);return True
        if choice==2:apps(builtin);return True
        return False
    choice=dialog.select(TITLE+" | Receiver not detected",[
        "Install "+RECEIVERS[package]+" using Google Play","Show apps on Shield",
        "How to connect"])
    if choice==0:install(dialog,builtin,installed,package);return True
    if choice==1:apps(builtin);return True
    if choice==2:dialog.ok(TITLE,QR_HELP if package==CAST_TV else AIRPLAY_HELP)
    return False

def menu(dialog,is_android,builtin,listdir=None):
    if not is_android:
        dialog.ok(TITLE,"These receiver shortcuts are for Shield / Android TV. Use a compatible mirroring receiver on this device instead. "+LIMITS)
        return
    while True:
        installed=installed_packages(listdir)
        choice=dialog.select(TITLE,[
            "Scan QR code to mirror iPhone (AirDroid Cast TV)",
            "AirPlay screen mirroring (AirScreen)",
            "How to connect with QR code",
            "How to connect with AirPlay",
            "Show installed Shield apps",
            "Compatibility / troubleshooting"])
        if choice<0:return
        if choice in (0,1):
            if receiver(dialog,builtin,installed,CAST_TV if choice==0 else AIRSCREEN):return
        elif choice==2:dialog.ok(TITLE,QR_HELP)
        elif choice==3:dialog.ok(TITLE,AIRPLAY_HELP)
        elif choice==4:apps(builtin);return
        elif choice==5:dialog.ok(TITLE,LIMITS)
