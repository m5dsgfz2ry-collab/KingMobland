"""Local-only private menu for user-selected media and manually added bookmarks."""
import hashlib,hmac,json,os,re,secrets,tempfile,time,webbrowser
from pathlib import Path
from urllib.parse import urlsplit,quote

TITLE="MOBLAND | XXX"
FILE="private_hub.json"
ROUNDS=240_000
MAX_ATTEMPTS=5
COOLDOWN=60
BROWSERS={"com.phlox.tvwebbrowser":"TV Bro","com.tcl.browser":"BrowseHere",
          "com.internet.tvbrowser":"Browser for Android TV","com.android.chrome":"Chrome",
          "org.mozilla.firefox":"Firefox"}
ANDROID_APPS="androidapp://sources/apps/"
VIDEO_EXT={".mp4",".mkv",".avi",".mov",".m4v",".webm",".mpeg",".mpg",".ts",".wmv"}
WARNING=("This PIN locks this Mobland menu, not the whole device. The bookmark file is stored locally "
         "without encryption; Kodi playback history, browser history and files may be visible elsewhere. "
         "Use device and browser privacy controls as needed. No sites or media feeds are supplied.")

def valid_pin(pin):
    return isinstance(pin,str) and re.fullmatch(r"[0-9]{6,8}",pin) is not None

def derive(pin,salt):
    return hashlib.pbkdf2_hmac("sha256",pin.encode("ascii"),salt,ROUNDS).hex()

def set_pin(data,pin):
    if not valid_pin(pin):raise ValueError("invalid PIN")
    salt=secrets.token_bytes(16)
    data.update(salt=salt.hex(),pin_hash=derive(pin,salt),failed=0,locked_until=0)

def verify_pin(data,pin):
    if not valid_pin(pin):return False
    try:return hmac.compare_digest(data["pin_hash"],derive(pin,bytes.fromhex(data["salt"])))
    except (KeyError,TypeError,ValueError):return False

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
    if not p.exists():return None
    if p.is_symlink() or p.stat().st_size>512_000:raise ValueError("invalid private state")
    data=json.loads(p.read_text(encoding="utf-8"))
    if (not isinstance(data,dict) or not re.fullmatch(r"[0-9a-f]{32}",str(data.get("salt",""))) or
        not re.fullmatch(r"[0-9a-f]{64}",str(data.get("pin_hash",""))) or
        type(data.get("failed")) is not int or data["failed"] not in range(MAX_ATTEMPTS) or
        type(data.get("locked_until")) not in (int,float) or not isinstance(data.get("bookmarks"),list) or
        len(data["bookmarks"])>100):raise ValueError("invalid private state")
    for row in data["bookmarks"]:
        if not isinstance(row,dict) or not valid_url(row.get("url")) or not safe_label(row.get("label")):
            raise ValueError("invalid bookmark")
    return data

def save_state(profile,data):
    profile=Path(profile);profile.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(prefix=".private-",dir=profile)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:json.dump(data,f,ensure_ascii=False)
        os.replace(name,profile/FILE)
    finally:
        if os.path.exists(name):os.unlink(name)

def enroll(dialog,ask_pin,data):
    pin=ask_pin("Create a 6–8 digit private PIN")
    if not pin:return False
    if not valid_pin(pin):
        dialog.ok(TITLE,"Choose a PIN with 6 to 8 digits.");return False
    if ask_pin("Confirm your private PIN")!=pin:
        dialog.ok(TITLE,"PINs did not match. Nothing was changed.");return False
    set_pin(data,pin);return True

def unlock(dialog,profile,ask_pin,now=time.time):
    try:data=read_state(profile)
    except (OSError,ValueError,TypeError):
        dialog.ok(TITLE,"Private settings could not be read. The menu remains locked.");return None
    if data is None:
        dialog.ok(TITLE,WARNING)
        data={"bookmarks":[]}
        if not enroll(dialog,ask_pin,data):return None
        save_state(profile,data);return data
    if now()<data["locked_until"]:
        dialog.ok(TITLE,"Too many incorrect attempts. Wait one minute before trying again.");return None
    pin=ask_pin("Enter your private PIN")
    if not pin:return None
    if not verify_pin(data,pin):
        data["failed"]+=1
        if data["failed"]>=MAX_ATTEMPTS:
            data["failed"]=0;data["locked_until"]=now()+COOLDOWN
        save_state(profile,data)
        dialog.ok(TITLE,"Incorrect PIN. The menu remains locked.");return None
    data["failed"]=0;data["locked_until"]=0;save_state(profile,data);return data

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

def menu(dialog,profile,ask_pin,choose_video,play,open_bookmark):
    try:
        data=unlock(dialog,profile,ask_pin)
        if data is None:return
        while True:
            i=dialog.select(TITLE,["Play your own local video","Open a saved bookmark","Add your own HTTPS bookmark",
                                   "Remove a bookmark","Change PIN","Privacy information","Lock & exit"])
            if i<0 or i==6:return
            if i==0:
                p=choose_video()
                if not p:continue
                if own_video(p):play(p);return  # leaving the menu ends this unlocked session
                dialog.ok(TITLE,"Choose a video file from your own local storage.")
            elif i in (1,3):
                rows=data["bookmarks"]
                if not rows:dialog.ok(TITLE,"No bookmarks saved. Use Add your own HTTPS bookmark.");continue
                j=dialog.select(TITLE,[safe_label(row["label"]) for row in rows])
                if j<0 or j>=len(rows):continue
                if i==1:open_bookmark(rows[j]["url"]);return
                if dialog.yesno(TITLE,"Remove this bookmark?"):
                    del rows[j];save_state(profile,data)
            elif i==2:
                if len(data["bookmarks"])>=100:dialog.ok(TITLE,"Remove a bookmark before adding another.");continue
                url=dialog.input("Enter your own HTTPS bookmark")
                if not url:continue
                if not valid_url(url):dialog.ok(TITLE,"Enter a valid HTTPS address without a password or embedded credentials.");continue
                label=safe_label(dialog.input("Bookmark name"))
                if not label:continue
                data["bookmarks"].append({"label":label,"url":url});save_state(profile,data)
            elif i==4:
                if verify_pin(data,ask_pin("Confirm current PIN")):
                    if enroll(dialog,ask_pin,data):save_state(profile,data);dialog.ok(TITLE,"PIN changed.");return
                else:
                    dialog.ok(TITLE,"Incorrect PIN. The menu is locked.");return
            elif i==5:dialog.ok(TITLE,WARNING)
    except (OSError,ValueError,TypeError):
        dialog.ok(TITLE,"Private menu could not complete the operation. It has been locked.")
