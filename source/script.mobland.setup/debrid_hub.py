"""Local Real-Debrid account setup via add-ons' own authorisation UI.

No credentials, tokens, Kodi user settings, account data, streams, or network
requests are read, copied, saved or sent by Mobland. The installed resolver or
individual add-on performs its own official device authorisation.
"""
from pathlib import Path
import re
import xml.etree.ElementTree as ET

RESOLVER = "script.module.resolveurl"
TITLE = "Mobland | Real-Debrid"
SAFE_ID = re.compile(r"^[A-Za-z0-9_.-]{1,100}$")
# Identifier/label hints in the installed (not profile) settings schema only.
RD_HINT = re.compile(r"real[\s_.-]*debrid|(?:^|[_.-])rd(?:[_.-]|$)", re.I)
MAX_SCHEMA = 1024 * 1024

HELP = (
    "REAL-DEBRID ACCOUNT CENTRE\n\n"
    "1. Use Authorise shared Real-Debrid to open ResolveURL's own account authorization. "
    "If prompted, install or enable ResolveURL via Kodi. Only install a resolver you trust.\n"
    "2. On your phone, visit https://real-debrid.com/device, sign in there, and enter the code shown on Kodi. "
    "Allow the requested app. Never send your code, password, API key or token to Mobland.\n"
    "3. Add-ons genuinely using this same ResolveURL instance can use its account automatically, "
    "if they support and enable Real-Debrid. No token copying is needed.\n"
    "4. Select Detected add-ons to open individual account settings. An add-on implementing its own "
    "Real-Debrid API integration needs its own authorization. Support and authorization are not implied "
    "by detection; check the native add-on settings. Some add-ons do not support Real-Debrid at all.\n\n"
    "Newly installed add-ons are discovered in the background while Kodi is idle and each time you open this centre. "
    "The authorizations remain on your own device. Mobland does not read tokens, "
    "store your login, change other add-ons' private settings, or access account contents. "
    "Real-Debrid is not an IPTV subscription or live channel entitlement. Only use content you are authorized to access."
)

def safe_id(value):
    return isinstance(value, str) and SAFE_ID.fullmatch(value) is not None

def get_installed(rpc):
    """Read Kodi's public installed-addon metadata, never user settings."""
    data = rpc("Addons.GetAddons", {
        "installed": True, "enabled": "all",
        "properties": ["name", "enabled", "installed", "version", "dependencies", "path"]
    })
    if not isinstance(data,dict) or not isinstance(data.get("addons"),list):
        raise ValueError("Kodi add-on catalogue unavailable")
    return {a["addonid"]:a for a in data["addons"]
            if isinstance(a,dict) and safe_id(a.get("addonid")) and a.get("installed", True)}

def direct_deps(item):
    return {d["addonid"] for d in item.get("dependencies",[]) or []
            if isinstance(d,dict) and safe_id(d.get("addonid"))}

def uses_shared(ident, installed):
    """Dependency reachability is only a potential compatibility signal."""
    seen=set()
    stack=list(direct_deps(installed.get(ident,{})))
    while stack:
        dep=stack.pop()
        if dep==RESOLVER:return True
        if dep not in seen:
            seen.add(dep)
            stack.extend(direct_deps(installed.get(dep,{}))-seen)
    return False

def schema_hint(item, translate):
    """Optional check of packaged settings definitions only, not profile/settings.xml."""
    try:
        root=Path(translate(item.get("path",""))).resolve(strict=True)
        # Kodi public metadata points to the add-on installation, not its profile.
        # Skip non-standard paths, files outside the install directory and symlinks.
        if root.name!=item.get("addonid") or not (root/"addon.xml").is_file():return False
        if "addon_data" in root.parts or "userdata" in root.parts:return False
        file=root/"resources"/"settings.xml"
        if not file.is_file() or file.resolve(strict=True)!=file:return False
        with file.open("rb") as f: raw=f.read(MAX_SCHEMA+1)
        if len(raw)>MAX_SCHEMA or b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():return False
        schema=ET.fromstring(raw)
        if schema.tag!="settings":return False
        return any(RD_HINT.search(node.get(key,""))
                   for node in schema.iter() for key in ("id","label"))
    except (OSError,ValueError,TypeError,AttributeError,ET.ParseError):return False

def classify(installed,translate):
    rows=[]
    for ident,item in installed.items():
        # Plugins and stand-alone scripts, not every library or repository.
        if ident==RESOLVER or ident=="script.mobland.setup":continue
        if not (ident.startswith("plugin.") or (ident.startswith("script.") and
                not ident.startswith("script.module."))):continue
        shared=uses_shared(ident,installed)
        own=schema_hint(item,translate)
        rows.append({"id":ident,"name":str(item.get("name") or ident),
                     "enabled":bool(item.get("enabled")),"shared":shared,"own":own})
    return sorted(rows,key=lambda x:(not (x["shared"] or x["own"]),x["name"].casefold(),x["id"]))

def label(row):
    if row["shared"] and row["own"]:status="Shared resolver + possible own account"
    elif row["shared"]:status="Shared ResolveURL dependency"
    elif row["own"]:status="Possible own Real-Debrid settings"
    else:status="Real-Debrid support not detected"
    return row["name"]+"  |  "+status+(" (disabled)" if not row["enabled"] else "")

def installed_info(get_detail,ident):
    data=get_detail(ident)
    return data if isinstance(data,dict) and data.get("installed",True) else None

def ensure_shared(d,get_detail,rpc,builtin):
    item=installed_info(get_detail,RESOLVER)
    if item and item.get("enabled"):return True
    if not d.yesno(TITLE,
         "ResolveURL is "+("disabled" if item else "not installed")+
         ". Ask Kodi to "+("enable it" if item else "install it from your configured repositories")+
         "? Only proceed if you trust its publisher. Mobland will not add repositories or change Unknown sources."):
        return False
    try:
        if item:rpc("Addons.SetAddonEnabled",{"addonid":RESOLVER,"enabled":True})
        else:builtin("InstallAddon("+RESOLVER+")",True)
    except Exception:pass
    item=installed_info(get_detail,RESOLVER)
    if item and item.get("enabled"):return True
    d.ok(TITLE,"Kodi has not confirmed an enabled ResolveURL. Install or enable it through Kodi's Add-ons / Manage dependencies, then retry. Some add-ons install it as a dependency.")
    return False

def open_settings(d,addon_factory,ident):
    if not safe_id(ident):return False
    try:
        addon_factory(ident).openSettings()
        return True
    except Exception:
        d.ok(TITLE,"Could not open the add-on's settings. Open its Information page in Kodi and select Configure.")
        return False

def authorize_shared(d,get_detail,rpc,builtin,addon_factory):
    if not ensure_shared(d,get_detail,rpc,builtin):return
    d.ok(TITLE,"Open ResolveURL's Universal Resolvers / Real-Debrid section. Enable Real-Debrid if required, then choose (Re)Authorise My Account. On your phone visit https://real-debrid.com/device and enter the code shown on Kodi. The resolver handles the login; Mobland never reads or transfers your token.")
    open_settings(d,addon_factory,RESOLVER)

def choose_addon(d,get_detail,rpc,builtin,addon_factory,translate,only_detected=False):
    try:rows=classify(get_installed(rpc),translate)
    except Exception:
        d.ok(TITLE,"Kodi could not list installed add-ons. Try again after restarting Kodi.");return
    if only_detected:rows=[r for r in rows if r["shared"] or r["own"]]
    if not rows:
        d.ok(TITLE,"No matching installed add-ons found yet. Add-ons are rescanned whenever you return. Use All installed add-on settings to check any add-on manually.")
        return
    pick=d.select(TITLE+" | Choose add-on",[label(r) for r in rows])
    if not 0<=pick<len(rows):return
    row=rows[pick]
    if row["shared"]:
        select=d.select(row["name"]+" | Account options",
                        ["Open shared ResolveURL account settings",
                         "Open this add-on's own settings","Cancel"])
        if select==0:
            authorize_shared(d,get_detail,rpc,builtin,addon_factory);return
        if select!=1:return
    if not row["enabled"]:
        d.ok(TITLE,"This add-on is disabled. Enable it in Kodi's Add-ons only if you trust it, and then configure its account.");return
    d.ok(TITLE,"Look for Accounts, Debrid or Real-Debrid. If available, use that add-on's native authorisation; not every add-on has a Real-Debrid integration. Mobland cannot verify this add-on's login status.")
    open_settings(d,addon_factory,row["id"])

def menu(d,get_detail,rpc,builtin,addon_factory,translate,profile=None):
    from debrid_watch import enabled, set_enabled
    while True:
        resolver=installed_info(get_detail,RESOLVER)
        state="enabled" if resolver and resolver.get("enabled") else ("disabled" if resolver else "not installed")
        pick=d.select(TITLE,[
            "Authorise shared Real-Debrid (ResolveURL "+state+")",
            "Detected add-ons | shared / own account",
            "All installed add-on settings",
            "Account setup instructions & privacy",
            "Background add-on discovery: "+("On" if enabled(profile) else "Off") if profile is not None else "Background discovery unavailable",
            "Back to Kodi"
        ])
        if pick==0:authorize_shared(d,get_detail,rpc,builtin,addon_factory)
        elif pick in (1,2):choose_addon(d,get_detail,rpc,builtin,addon_factory,translate,only_detected=pick==1)
        elif pick==3:d.textviewer(TITLE,HELP)
        elif pick==4 and profile is not None:
            value=not enabled(profile)
            set_enabled(profile,value)
            d.ok(TITLE,"Background discovery "+("enabled. New potential Real-Debrid add-ons will be reported when Kodi is idle." if value else "disabled. Manual account-centre scans still work."))
        else:return
