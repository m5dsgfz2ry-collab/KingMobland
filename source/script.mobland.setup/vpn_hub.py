"""Launch the official Proton VPN Android TV app; no built-in tunnel or credentials."""
PROTON="ch.protonvpn.android"
PLAY_STORE="com.android.vending"
ANDROID_APPS="androidapp://sources/apps/"
TITLE="MOBLAND | VPN"
SETUP=("Install Proton VPN from Google Play on Shield and open it. A Proton account is required. "
       "For first sign-in without a phone, select Trouble signing in? on the TV and note its verification code. "
       "On your computer, visit https://protonvpn.com/tv, sign in or create an account and enter the TV code. "
       "You can also use the official app's QR code. Approve Android's VPN connection permission on Shield if prompted, "
       "then select Connect. After initial authorization, the Shield app handles the connection independently. "
       "Never share your verification code or password with Mobland.")
AUTOCONNECT=("After signing in, open Proton VPN Settings > Auto-connect and enable it if available for your plan/device. "
             "Choose a connection in the Proton app. Check the app's actual Connected status and test that your Shield "
             "traffic is using the VPN before relying on it. Mobland cannot enable or verify a VPN tunnel itself.")
LIMITS=("Proton VPN offers a free account with limits; some locations, streaming features and settings require a paid plan. "
        "AVG credentials are not Proton credentials. Mobland launches the official app only. "
        "Android and Proton manage the tunnel, sign-in, permissions, routing, and disconnection. "
        "A VPN may affect streaming apps, local network services or your connection speed.")

def installed_packages(listdir):
    if not listdir:return None
    try:
        folders,files=listdir(ANDROID_APPS)
        names={str(p).rstrip("/").rsplit("/",1)[-1] for p in list(folders)+list(files)}
        if not names:return None
        return names.intersection({PROTON,PLAY_STORE})
    except Exception:return None

def launch_command():
    return "StartAndroidActivity("+PROTON+")"

def show_apps(builtin):
    builtin("ActivateWindow(Programs,"+ANDROID_APPS+",return)")

def install(dialog,builtin,installed):
    dialog.ok(TITLE,"Install the official Proton VPN app by Proton AG from Shield Google Play. "
              "If the Play Store does not open from Kodi, go to Shield Home > Apps > Google Play Store "
              "and search Proton VPN. Return to the VPN tile after installation.")
    if installed is not None and PLAY_STORE in installed:
        builtin("StartAndroidActivity("+PLAY_STORE+",android.intent.action.VIEW,,market://details?id="+PROTON+")")
    else:show_apps(builtin)

def open_app(dialog,builtin,installed):
    if installed is not None and PROTON in installed:
        builtin(launch_command());return True
    choices=["Install Proton VPN from Google Play","Show installed Shield apps"]
    if installed is None:choices.insert(0,"I already installed Proton VPN — open it")
    i=dialog.select(TITLE+" | Proton VPN not detected" if installed is not None else TITLE+" | App detection unavailable",choices)
    if i<0:return False
    if installed is None:
        if i==0:builtin(launch_command());return True
        i-=1
    if i==0:install(dialog,builtin,installed);return True
    if i==1:show_apps(builtin);return True
    return False

def menu(dialog,is_android,builtin,listdir=None,direct=False):
    if not is_android:
        dialog.ok(TITLE,"The VPN tile opens Proton VPN on Shield / Android TV. Install the official Proton VPN app for your device separately if needed.")
        return
    if direct:
        installed=installed_packages(listdir)
        if installed is not None and PROTON in installed:
            builtin(launch_command());return
    while True:
        installed=installed_packages(listdir)
        choice=dialog.select(TITLE,["Open Proton VPN — connect / disconnect",
            "Install Proton VPN (Google Play)","First-time sign-in without a phone (use computer)",
            "Auto-connect at startup / check connection","Show Shield apps","About VPN and subscription"])
        if choice<0:return
        if choice==0:
            if open_app(dialog,builtin,installed):return
        elif choice==1:install(dialog,builtin,installed);return
        elif choice==2:dialog.ok(TITLE,SETUP)
        elif choice==3:dialog.ok(TITLE,AUTOCONNECT)
        elif choice==4:show_apps(builtin);return
        elif choice==5:dialog.ok(TITLE,LIMITS)
