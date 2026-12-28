"""Royal dialog frame styling and an idle-time in-place visual-only migration.

Frames are passive images. Original Kodi control IDs, input, navigation and
visibility stay intact. No Kodi databases or other add-ons are modified.
"""
import copy
import os
from pathlib import Path
import shutil
import tempfile
import xml.etree.ElementTree as ET

THEME_MARKER = "mobland-dialog-theme-1.10.0"
FRAME = "mobland/dialog-gold-frame.png"
PANEL = "mobland/dialog-gold-panel.png"
DESCRIPTION = "Mobland royal gold frame"
STATIC = "MoblandStaticGold"
DIALOG_INCLUDE_FILES = {"Includes_DialogSelect.xml", "Includes_Games.xml"}
FULL_PAGE_INFO = {
    "DialogAddonInfo.xml", "DialogMusicInfo.xml", "DialogVideoInfo.xml",
    "DialogPVRInfo.xml",
}
POSITION = {"left", "top", "right", "bottom", "width", "height",
            "centerleft", "centertop", "posx", "posy", "depth", "visible"}
CONDITIONAL = "!Skin.HasSetting(" + STATIC + ")"

def node(parent, tag, text=None, **attrs):
    el = ET.SubElement(parent, tag, attrs)
    el.text = None if text is None else str(text)
    return el

def pulse(el, diffuse=False):
    # 2.2-second gentle cycle, not a high-frequency strobe. Keep text steady.
    attrs = dict(effect="fadediffuse" if diffuse else "fade",
                 start="FF686868" if diffuse else "24",
                 end="FFFFFFFF" if diffuse else "100",
                 time="1100", pulse="true", tween="sine", easing="inout",
                 condition=CONDITIONAL)
    node(el, "animation", "Conditional", **attrs)

def frame(geometry=None, **coords):
    el = ET.Element("control", {"type":"image"})
    node(el, "description", DESCRIPTION)
    if geometry is not None:
        for c in geometry:
            if c.tag in POSITION or c.tag == "animation":
                el.append(copy.deepcopy(c))
    else:
        for k,v in coords.items():
            node(el,k,v)
    node(el,"aspectratio","stretch")
    node(el,"texture",FRAME,border="24")
    pulse(el)
    return el

def geometry_signature(el):
    return sorted((c.tag,(c.text or "").strip(),tuple(sorted(c.attrib.items())))
                  for c in el if c.tag in POSITION)

def has_frame(root):
    return any(el.findtext("description")==DESCRIPTION or
               el.findtext("texture")==PANEL for el in root.iter("control"))

def patch_dialog(root, filename):
    """Add a frame to recognised dialog surfaces, not the entire playback UI."""
    changed = False
    # Existing frames from v1.10.0 must be refreshed, rather than skipped.
    for el in root.iter("control"):
        if el.findtext("description")==DESCRIPTION or el.findtext("texture")==PANEL:
            for anim in el.findall("animation"):
                if anim.get("condition")==CONDITIONAL and anim.get("pulse")=="true":
                    attrs={"time":"1100","start":"FF686868" if anim.get("effect")=="fadediffuse" else "24"}
                    for key,value in attrs.items():
                        if anim.get(key)!=value:anim.set(key,value);changed=True
    if filename == "Includes.xml":
        for inc in root.findall("include"):
            if inc.get("name")!="DialogBackgroundCommons":continue
            for grp in inc.iter("control"):
                if grp.get("type")!="group" or grp.findtext("width")!="$PARAM[width]":
                    continue
                if not has_frame(grp):
                    grp.append(frame(left=0,top=0,right=0,bottom=0))
                    changed=True
                header=grp.find("control[@id='$PARAM[header_id]']")
                if header is not None:
                    for key,value in (("font","fontMoblandDialogTitle"),("textcolor","mobland_gold")):
                        el=header.find(key)
                        if el is None:node(header,key,value);changed=True
                        elif el.text!=value:el.text=value;changed=True
        return changed
    is_dialog = filename.startswith("Dialog") or filename in DIALOG_INCLUDE_FILES or filename=="VideoOSDBookmarks.xml" or (
        root.tag=="window" and root.get("type","").lower()=="dialog")
    if not is_dialog:return False
    # Standard modal dialogs use the shared background. Stand-alone panels
    # (keyboard, toast, slider, seek options, game selectors, etc.) have their
    # own image backgrounds. Ignore list-item layouts and the keyboard's
    # smaller text-entry/option surfaces.
    def visit(parent,in_list=False):
        nonlocal changed
        if parent.tag in ("itemlayout","focusedlayout"):in_list=True
        for el in list(parent):
            if el.tag=="control" and el.get("type")=="image" and not in_list:
                t=el.find("texture")
                txt=(t.text or "").strip() if t is not None else ""
                if txt in ("mobland/dialog.png","dialogs/dialog-bg.png","dialogs/dialog-bg-nobo.png") or (
                    t is not None and txt=="colors/white.png" and t.get("colordiffuse")=="dialog_tint"):
                    if filename=="DialogKeyboard.xml" and el.findtext("height")!="470":
                        continue
                    # Context menu background control is resized by Kodi at
                    # runtime. Animate its actual texture so the frame follows.
                    if filename=="DialogContextMenu.xml" and el.get("id")=="999":
                        t.text=PANEL
                        t.set("border","24")
                        t.attrib.pop("colordiffuse",None)
                        pulse(el,diffuse=True)
                        changed=True
                    elif not any(c.findtext("description")==DESCRIPTION and
                                 geometry_signature(c)==geometry_signature(el) for c in parent.findall("control")):
                        # Overlay follows the original panel geometry and local
                        # visibility/animation. Its transparent centre shows
                        # the original dark fill.
                        index=list(parent).index(el)
                        parent.insert(index+1,frame(el))
                        changed=True
            visit(el,in_list)
    visit(root)
    # Full-window information dialogs have no one rectangular main panel.
    # Use an unobtrusive 18px-inset frame around their complete information view.
    if filename in FULL_PAGE_INFO:
        controls=root.find("controls")
        if controls is not None and not any(c.findtext("description")==DESCRIPTION for c in controls):
            controls.append(frame(left=18,top=18,width=1884,height=1044))
            changed=True
    # PVR side panels are extended beyond the top/left screen edge by the
    # stock ContentPanel include; frame just the actual visible panel.
    if filename in ("DialogPVRChannelGuide.xml","DialogPVRChannelsOSD.xml"):
        for grp in root.iter("control"):
            if grp.get("type")!="group":continue
            inc=grp.find("include[@content='ContentPanel']")
            if inc is None or any(c.findtext("description")==DESCRIPTION for c in grp):continue
            width=inc.find("param[@name='width']")
            if width is None:continue
            try:w=max(200,int(width.get("value") or width.text)-40)
            except (TypeError,ValueError):continue
            grp.append(frame(left=6,top=6,width=w-12,height=1068))
            changed=True
    return changed

def apply_existing(addons_root, resources):
    """Patch only recognised Mobland skin files while Kodi is idle.
    A one-time backup is retained; rollback on any failed replacement.
    """
    from skin_builder import SKIN_ID, MARKER, parse, write, patch_fonts
    root=Path(addons_root).resolve()/SKIN_ID
    if not root.is_dir():return "no-skin"
    marker=root/MARKER
    flag=root/THEME_MARKER
    manifest=root/"addon.xml"
    if flag.is_symlink():return "modified"
    if flag.is_file():return "current"
    try:
        if root.resolve()!=root or not marker.is_file() or marker.is_symlink():
            return "modified"
        if not marker.read_text(encoding="utf-8").startswith("Mobland Media Center "):
            return "modified"
        if manifest.is_symlink() or parse(manifest).getroot().get("id")!=SKIN_ID:return "modified"
        if not (root/"xml"/"Includes.xml").is_file() or not (root/"xml"/"Font.xml").is_file():
            return "modified"
        staged=Path(tempfile.mkdtemp(prefix=".mobland-dialog-stage-",dir=str(root)))
    except (OSError,ValueError,ET.ParseError,UnicodeError):return "error"
    changes={}
    replaced=[]
    try:
        for src in sorted((root/"xml").glob("*.xml")):
            if src.is_symlink() or src.resolve()!=src:return "modified"
            rel=src.relative_to(root)
            target=staged/rel;target.parent.mkdir(parents=True,exist_ok=True)
            if src.name=="Font.xml":
                shutil.copy2(src,target)
                patch_fonts(target)
            else:
                tree=parse(src)
                if not patch_dialog(tree.getroot(),src.name):continue
                write(tree,target)
            if target.read_bytes()!=src.read_bytes():changes[rel]=target
        for name in ("dialog-gold-frame.png","dialog-gold-panel.png"):
            rel=Path("media/mobland")/name
            target=staged/rel;target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(Path(resources)/"brand"/name,target)
            changes[rel]=target
        backup=root/"mobland-dialog-theme-backup-1.10.0"
        for rel,target in changes.items():
            dest=root/rel
            if dest.is_symlink() or dest.parent.resolve()!=dest.parent:return "modified"
            if dest.exists():
                back=backup/rel
                back.parent.mkdir(parents=True,exist_ok=True)
                if back.is_symlink() or back.parent.resolve()!=back.parent:return "modified"
                if not back.exists():shutil.copy2(dest,back)
        # Every original file is copied before replacing any live path.
        for rel,target in changes.items():
            dest=root/rel
            old=dest.read_bytes() if dest.exists() else None
            dest.parent.mkdir(parents=True,exist_ok=True)
            os.replace(target,dest)
            replaced.append((dest,old))
        tag=staged/THEME_MARKER
        tag.write_text("Royal gold dialog theme 1.10.0\n",encoding="utf-8")
        os.replace(tag,flag)
        return "updated"
    except (OSError,ValueError,ET.ParseError,UnicodeError):
        for dest,old in reversed(replaced):
            try:
                if old is None:dest.unlink()
                else:
                    fd,tmp=tempfile.mkstemp(prefix=".royal-rollback-",dir=str(dest.parent))
                    with os.fdopen(fd,"wb") as out:out.write(old)
                    os.replace(tmp,dest)
            except OSError:pass
        return "error"
    finally:
        shutil.rmtree(staged,ignore_errors=True)
