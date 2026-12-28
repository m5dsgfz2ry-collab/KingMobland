"""Upgrade only Mobland's generated skin. Back up originals and roll back on failure."""
from pathlib import Path
import hashlib,os,shutil,tempfile
import xml.etree.ElementTree as ET

STAMP="mobland-royal-platinum-2.8.0"
STOCK_HOME={
    "5a5e5a0cf6fdfaa50414c73f21a80ef40be96355bc74f848fc196a1308e4e343",
    "083051aef9f3a8b9237a89771d93d118a3c0194418e5fe81b63f64df59003b85",
    "0c8fde8fcccfc9c8aacd139b002c2a9a5fd6f773fd5934a5508eb99e3aec37a4",
    "5e143cfe558127f15f9e6cb8e712a83f18ee3952d3eaa8c302187f6c026c9a4d",
    "8bb6b2bb992c11d4aad4450069880d8b4329b5470e18f6c449307d25c2fd0d40",
    "d6fb3e8e59af6f58b613d4ea36de0d662675e6a20d6a61bbb262bdf01fcd0627",
    "d17e15046763b612424f9ea8d9284363f6ad99d4b7dfca1f662577ca882e09b8",
    "b123584420d3014e1a44471fe796a10ac39d75c86fabc3a4e2af093253e06e9c",
    "527d646a49ee8d2fa82d8287ab28a8f3ca55bdd5a6b494046cdd74857db5a544",
    "8b4307f79e257187032ee385084d49b07ae0e98ce15e95912aa8772f89020c80",
    "4314c3f58f5398b72ea89a005ec78b825ee4fa9638c12da51569ec1ce406a999",
    "44371a47a16feacfbf159288813c153737ab1d4823caa3d71b62105be6cb93ff",
}

def digest(data):return hashlib.sha256(data).hexdigest()

def verify(skin):
    from skin_builder import parse
    from dialog_theme import FRAME, PANEL
    try:
        home=parse(skin/"xml"/"Home.xml").getroot()
        fonts=parse(skin/"xml"/"Font.xml").getroot()
        includes=parse(skin/"xml"/"Includes.xml").getroot()
        h=home.find(".//control[@id='9200']/content")
        if h is None or "Mobland" not in (h.text or "") and "widget" not in (h.text or ""):return False
        if home.findtext(".//control[@id='9300']/onclick")!="RunScript(script.mobland.setup,launch,pictures)":return False
        if home.findtext(".//control[@id='9301']/onclick")!="RunScript(script.mobland.setup,launch,videos)":return False
        tiles=home.findall(".//control[@id='9000']/content/item")
        if len(tiles)!=11 or not {"Netflix","Prime Video","XXX","Games","VPN"}.issubset({x.findtext("label") for x in tiles}):return False
        private=next(x for x in tiles if x.findtext("label")=="XXX")
        if private.findtext("onclick")!="RunScript(script.mobland.setup,xxx)" or any(x.findtext("label") in ("TikTok","Phone") for x in tiles):return False
        if private.findtext("property[@name='widget']")!="$INFO[Window(Home).Property(Mobland.Widget.xxx.path)]":return False
        if private.findtext("property[@name='target']")!="$INFO[Window(Home).Property(Mobland.Widget.xxx.target)]":return False
        vpn=next(x for x in tiles if x.findtext("label")=="VPN")
        if vpn.findtext("onclick")!="RunScript(script.mobland.setup,vpn)" or vpn.find("property[@name='widget']") is not None:return False
        if home.find(".//control[@id='9000']/itemlayout").get("width")!="189":return False
        for fs in fonts.findall("fontset"):
            f=fs.find("font[name='fontMoblandTile']")
            if f is None or f.findtext("filename")!="MoblandRoyal.ttf":return False
        if not any(c.findtext("texture")==FRAME for c in includes.iter("control")):return False
        for name in ("platinum-background.jpg","platinum-card.png","platinum-card-focus.png","dialog-gold-frame.png","platinum-icon-netflix.png","platinum-icon-prime.png","platinum-icon-games.png","platinum-icon-xxx.png","platinum-icon-vpn.png"):
            if not (skin/"media"/"mobland"/name).is_file():return False
        return (skin/"fonts"/"MoblandRoyal.ttf").is_file()
    except (OSError,ET.ParseError,ValueError):return False

def layout_status(addons,active):
    from skin_builder import SKIN_ID, VERSION
    skin=Path(addons).resolve()/SKIN_ID
    valid=verify(skin)
    return ("Setup version: "+VERSION+"\nActive skin: "+str(active)+
            "\nRoyal Platinum files: "+("verified" if valid else "not verified — apply/repair the skin")+
            "\nActive Mobland: "+("yes" if active==SKIN_ID else "no — select Mobland in Interface > Skin")+
            "\nHome widgets load from your enabled assigned add-ons. No add-ons or profiles are reset.")

def apply_platinum(addons,resources,force=False):
    from skin_builder import SKIN_ID,MARKER,parse,write,patch_fonts,new_home
    from dialog_theme import patch_dialog
    skin=Path(addons).resolve()/SKIN_ID
    if not skin.is_dir():return "no-skin"
    marker=skin/MARKER;stamp=skin/STAMP;home=skin/"xml"/"Home.xml"
    try:
        if skin.is_symlink() or skin.resolve()!=skin or marker.is_symlink() or stamp.is_symlink():return "modified"
        if not marker.is_file() or not marker.read_text(encoding="utf-8").startswith("Mobland Media Center "):return "modified"
        if parse(skin/"addon.xml").getroot().get("id")!=SKIN_ID:return "modified"
        if not force and stamp.is_file() and verify(skin):return "current"
        old=home.read_bytes()
        if len(old)>512*1024:return "modified"
        if not force and digest(old) not in STOCK_HOME and not verify(skin):return "custom layout — use Apply/repair in Hub"
        staged=Path(tempfile.mkdtemp(prefix=".platinum-stage-",dir=str(skin)))
    except (OSError,UnicodeError,ET.ParseError,ValueError):return "error"
    changes={};replaced=[]
    try:
        for src in sorted((skin/"xml").glob("*.xml")):
            if src.is_symlink() or src.resolve()!=src:return "modified"
            rel=src.relative_to(skin);out=staged/rel;out.parent.mkdir(parents=True,exist_ok=True)
            if src.name=="Home.xml":new_home(out)
            elif src.name=="Font.xml":
                shutil.copy2(src,out);patch_fonts(out)
            else:
                tree=parse(src)
                if not patch_dialog(tree.getroot(),src.name):continue
                write(tree,out)
            if out.read_bytes()!=src.read_bytes():changes[rel]=out
        resources=Path(resources)
        for group,dest in (("brand",Path("media/mobland")),("fonts",Path("fonts"))):
            for src in sorted((resources/group).iterdir()):
                if not src.is_file():continue
                if group=="brand" and not (src.name.startswith("platinum-") or src.name.startswith("dialog-gold-")):continue
                rel=dest/src.name;out=staged/rel;out.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,out)
                oldfile=skin/rel
                if not oldfile.is_file() or out.read_bytes()!=oldfile.read_bytes():changes[rel]=out
        backup=skin/"mobland-platinum-backup-2.8.0"
        for rel,out in changes.items():
            dest=skin/rel
            if dest.is_symlink() or dest.parent.resolve()!=dest.parent:return "modified"
            if dest.exists():
                back=backup/rel;back.parent.mkdir(parents=True,exist_ok=True)
                if back.is_symlink() or back.parent.resolve()!=back.parent:return "modified"
                if not back.exists():shutil.copy2(dest,back)
        for rel,out in changes.items():
            dest=skin/rel;previous=dest.read_bytes() if dest.exists() else None
            dest.parent.mkdir(parents=True,exist_ok=True);os.replace(out,dest)
            replaced.append((dest,previous))
        if not verify(skin):raise ValueError("Royal Platinum verification failed")
        tmp=staged/STAMP;tmp.write_text("Royal Platinum 2.8.0; verified\n",encoding="utf-8");os.replace(tmp,stamp)
        return "updated" if replaced else "current"
    except (OSError,ValueError,ET.ParseError,UnicodeError):
        for dest,previous in reversed(replaced):
            try:
                if previous is None:dest.unlink()
                else:
                    fd,name=tempfile.mkstemp(prefix=".platinum-rollback-",dir=str(dest.parent))
                    with os.fdopen(fd,"wb") as f:f.write(previous)
                    os.replace(name,dest)
            except OSError:pass
        return "error"
    finally:shutil.rmtree(staged,ignore_errors=True)
