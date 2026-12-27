"""User-controlled Kodi repository management. No preloaded repositories.

Use Kodi's native API to disable selected existing sources; completely
uninstalling a repository is an explicit native Kodi UI action. Never delete
repository, add-on, profile, credential, or database files directly.
"""
import re
TITLE="Mobland | My repositories"
PROTECTED={"repository.mobland.media","repository.xbmc.org"}
LEGACY={
    "repository.thecrew","repository.loop","repository.streamarmy",
    "repository.umbrella","repository.magnetic","repository.bugatsinho",
    "repository.jewrepo","repository.diggz","repository.kodifitzwell",
    "repository.nixgates","repository.redwizard","repository.angelitto"
}
SAFE=re.compile(r"^[A-Za-z0-9_.-]{1,100}$")
INSTALLED_REPOS="ActivateWindow(addonbrowser,addons://user/xbmc.addon.repository/,return)"

def list_repositories(rpc):
    result=rpc("Addons.GetAddons",{"type":"xbmc.addon.repository","installed":True,
        "enabled":"all","properties":["name","enabled","installed","version"]})
    rows=[]
    for item in (result or {}).get("addons",[]):
        ident=item.get("addonid","")
        if not isinstance(ident,str) or not SAFE.fullmatch(ident) or not item.get("installed",True):continue
        rows.append({"id":ident,"name":str(item.get("name") or ident),
            "enabled":bool(item.get("enabled")),"protected":ident.casefold() in PROTECTED,
            "legacy":ident.casefold() in LEGACY})
    return sorted(rows,key=lambda row:(not row["legacy"],row["name"].casefold()))

def enabled_status(rpc,ident):
    try:
        item=rpc("Addons.GetAddonDetails",{"addonid":ident,"properties":["enabled","installed"]}).get("addon",{})
        if item.get("installed",True) and type(item.get("enabled")) is bool:return item["enabled"]
    except Exception:pass
    return None

def disable_selected(d,rpc,builtin):
    try:rows=[row for row in list_repositories(rpc) if not row["protected"] and row["enabled"]]
    except Exception:
        d.ok(TITLE,"Kodi could not list your repositories. Use Kodi's My add-ons > Add-on repository to manage them.");return
    if not rows:
        d.ok(TITLE,"No enabled third-party repositories to clean up. Kodi and Mobland update repositories are retained.");return
    labels=[r["name"]+(" (formerly bundled)" if r["legacy"] else " (other repository)") for r in rows]
    picks=d.multiselect(TITLE+" | Select repositories to disable",labels,
                       preselect=[i for i,r in enumerate(rows) if r["legacy"]])
    if picks is None or not picks:return
    selected=[rows[i] for i in sorted(set(picks)) if type(i) is int and 0<=i<len(rows)]
    if not selected:return
    if not d.yesno(TITLE,"Disable these repositories?\n"+", ".join(r["name"] for r in selected)+
                   "\n\nThey will no longer provide new installations or updates. Installed add-ons and their settings remain. For full removal, use Kodi's Uninstall option afterwards. You can enable a repository again when you want."):
        return
    disabled=[];failed=[]
    for r in selected:
        if r["id"].casefold() in PROTECTED:continue
        try:
            rpc("Addons.SetAddonEnabled",{"addonid":r["id"],"enabled":False})
            if enabled_status(rpc,r["id"]) is False:disabled.append(r["name"])
            else:failed.append(r["name"])
        except Exception:failed.append(r["name"])
    d.ok(TITLE,("Disabled: "+", ".join(disabled)+"." if disabled else "No repository was confirmed disabled.")+
         (" Could not disable: "+", ".join(failed)+"." if failed else "")+
         "\n\nFor complete uninstall, open My repositories and select each unwanted repository > Uninstall. "
         "Do not uninstall Kodi Add-on repository or MOBLAND MEDIA CENTER Repository if you want automatic updates.")
    if d.yesno(TITLE,"Open Kodi's installed repository list now to uninstall unwanted entries?"):
        builtin(INSTALLED_REPOS)

def report(d,rpc):
    try:
        rows=list_repositories(rpc)
        lines=[r["name"]+" — "+("Enabled" if r["enabled"] else "Disabled")+
               (" | retained for updates" if r["protected"] else " | formerly bundled" if r["legacy"] else "")
               for r in rows]
        d.textviewer(TITLE,"\n".join(lines) or "No repositories found.")
    except Exception:d.ok(TITLE,"Kodi could not list installed repositories.")

def install_own(d,builtin):
    d.ok(TITLE,"Add your own repository source in Kodi File manager if needed, then choose Install from zip file. "
         "Only install repository ZIPs from publishers you trust. Mobland will not turn on Unknown sources or install a repository on your behalf.")
    builtin("InstallFromZip")

def menu(d,rpc,builtin):
    choice=d.select(TITLE,[
        "Disable old bundled or selected repositories",
        "Installed repositories (uninstall / enable)",
        "Install my own repository ZIP",
        "Add a source in File manager",
        "Repository status",
        "Back"
    ])
    if choice==0:disable_selected(d,rpc,builtin)
    elif choice==1:
        d.ok(TITLE,"Select an unwanted repository and choose Uninstall. Keep Kodi's official repository and Mobland Repository for automatic updates. Installed add-ons and their own profile settings are not deleted by this Mobland manager.")
        builtin(INSTALLED_REPOS)
    elif choice==2:install_own(d,builtin)
    elif choice==3:builtin("ActivateWindow(filemanager)")
    elif choice==4:report(d,rpc)
