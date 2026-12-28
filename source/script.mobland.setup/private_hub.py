"""Local-only private menu for user-selected media and manually added bookmarks."""
import json,os,tempfile,webbrowser
from pathlib import Path
from urllib.parse import urlsplit,quote

TITLE="MOBLAND | XXX"
FILE="private_hub.json"
BROWSERS={"com.phlox.tvwebbrowser":"TV Bro","com.tcl.browser":"BrowseHere",
          "com.internet.tvbrowser":"Browser for Android TV","com.android.chrome":"Chrome",
          "org.mozilla.firefox":"Firefox"}
ANDROID_APPS="androidapp://sources/apps/"
VIDEO_EXT={".mp4",".mkv",".avi",".mov",".m4v",".webm",".mpeg",".mpg",".ts",".wmv"}
WARNING=("This menu is no longer PIN-protected. Anyone with access to Kodi can open it. "
         "Bookmarks, Kodi playback history and browser history are not encrypted. "
         "No sites or media feeds are supplied.")

def valid_url(value):
    # Only direct HTTPS bookmarks provided by the user; no Kodi commands, deep
    # links, credentials or URI schemes that could execute an action.
    if not isinstance(value,str) or not value or len(value)>2048 or any(c.isspace() or ord(c)<32 or ord(c)==127 for c in value):return False
    try:
        parsed=urlsplit(value)
        return (parsed.scheme=="https" and bool(parsed.hostname) and parsed.username is None
                and parsed.password is None and not any(c in value for c in '\\"<>') and
                not any(c in parsed.netloc for c in "%,()[]") and parsed.port in (None,443))
    except ValueError:return False

def safe_label(value):
    if not isinstance(value,str):return ""
    return "".join(c for c in value.strip() if c not in "[]" and ord(c)>=32 and ord(c)!=127)[:80]

def read_state(profile):
    p=Path(profile)/FILE
    if not p.exists():return {"bookmarks":[]}
    if p.is_symlink() or p.stat().st_size>512_000:raise ValueError("invalid private state")
    data=json.loads(p.read_text(encoding="utf-8"))
    if (not isinstance(data,dict) or not isinstance(data.get("bookmarks"),list) or
        len(data["bookmarks"])>100):raise ValueError("invalid private state")
    for row in data["bookmarks"]:
        if not isinstance(row,dict) or not valid_url(row.get("url")) or not safe_label(row.get("label")):
            raise ValueError("invalid bookmark")
    # Migrate earlier releases without prompting: only retain the bookmark
    # list, discard obsolete PIN hashes, salts and lockout fields atomically.
    result={"bookmarks":data["bookmarks"]}
    if data!=result:save_state(profile,result)
    return result

def save_state(profile,data):
    profile=Path(profile);profile.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(prefix=".private-",dir=profile)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:json.dump(data,f,ensure_ascii=False)
        os.replace(name,profile/FILE)
    finally:
        if os.path.exists(name):os.unlink(name)

def open_user_bookmark(dialog,url,is_android,builtin,listdir):
    if not valid_url(url):return
    if not is_android:
        try:
            if webbrowser.open(url,new=2):return
        except Exception:pass
        dialog.ok(TITLE,"Open your bookmark in your browser:\n"+url);return
    try:
        folders,files=listdir(ANDROID_APPS)
        names={str(p).rstrip("/").rsplit("/",1)[-1] for p in list(folders)+list(files)}
    except Exception:names=set()
    candidates=[p for p in BROWSERS if p in names]
    if not candidates:
        dialog.ok(TITLE,"No compatible installed browser detected. Open a browser on Shield and enter your saved URL:\n"+url);return
    i=dialog.select("Open your bookmark using", [BROWSERS[p] for p in candidates])
    if i<0 or i>=len(candidates):return
    # Escape delimiters that Kodi's built-in parser treats as separate arguments.
    target=quote(url,safe=":/?&=%+#;@!$*~-._")
    builtin("StartAndroidActivity("+candidates[i]+",android.intent.action.VIEW,,"+target+")")

def own_video(path):
    if not isinstance(path,str) or not path:return False
    try:
        p=Path(path)
        return p.is_absolute() and p.suffix.lower() in VIDEO_EXT and p.is_file()
    except (OSError,ValueError):return False

def menu(dialog,profile,choose_video,play,open_bookmark,assigned_label,assign,open_assigned,choose_widget):
    try:
        data=read_state(profile)
        while True:
            label=safe_label(assigned_label())
            options=["Open assigned add-on"+(" • "+label if label else " (not assigned)"),
                     "Assign / change installed add-on",
                     "Play your own local video","Open a saved bookmark","Add your own HTTPS bookmark",
                     "Remove a bookmark","Privacy information","Choose home widget folder / turn widgets off","Exit"]
            i=dialog.select(TITLE,options)
            if i<0 or i==8:return
            if i==0:
                if label:
                    if open_assigned():return
                else:assign()
            elif i==1:assign()
            elif i==2:
                p=choose_video()
                if not p:continue
                if own_video(p):play(p);return
                dialog.ok(TITLE,"Choose a video file from your own local storage.")
            elif i in (3,5):
                rows=data["bookmarks"]
                if not rows:dialog.ok(TITLE,"No bookmarks saved. Use Add your own HTTPS bookmark.");continue
                j=dialog.select(TITLE,[safe_label(row["label"]) for row in rows])
                if j<0 or j>=len(rows):continue
                if i==3:open_bookmark(rows[j]["url"]);return
                if dialog.yesno(TITLE,"Remove this bookmark?"):
                    del rows[j];save_state(profile,data)
            elif i==4:
                if len(data["bookmarks"])>=100:dialog.ok(TITLE,"Remove a bookmark before adding another.");continue
                url=dialog.input("Enter your own HTTPS bookmark")
                if not url:continue
                if not valid_url(url):dialog.ok(TITLE,"Enter a valid HTTPS address without a password or embedded credentials.");continue
                label=safe_label(dialog.input("Bookmark name"))
                if not label:continue
                data["bookmarks"].append({"label":label,"url":url});save_state(profile,data)
            elif i==6:dialog.ok(TITLE,WARNING)
            elif i==7:choose_widget()
    except (OSError,ValueError,TypeError):
        dialog.ok(TITLE,"The menu could not complete the operation. No automatic reset was performed.")
