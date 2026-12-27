"""Apply the new Real-Debrid home tab to a previously generated stock Mobland
home layout. Never overwrite a modified Home.xml or unrelated skin files.
"""
from pathlib import Path
import hashlib,os,stat,tempfile
import xml.etree.ElementTree as ET
from skin_builder import SKIN_ID,MARKER,new_home

# Exact generated Home.xml variants from Mobland 1.0, 1.1–1.2, 1.3–1.7.
OLD_LAYOUTS={
    "527d646a49ee8d2fa82d8287ab28a8f3ca55bdd5a6b494046cdd74857db5a544",
    "8b4307f79e257187032ee385084d49b07ae0e98ce15e95912aa8772f89020c80",
    "4314c3f58f5398b72ea89a005ec78b825ee4fa9638c12da51569ec1ce406a999",
}
MAX_HOME=256*1024

def digest(data):return hashlib.sha256(data).hexdigest()

def apply_home_tab(addons_root):
    skin=Path(addons_root).resolve()/SKIN_ID
    if not skin.is_dir():return "no-skin"
    marker=skin/MARKER
    home=skin/"xml"/"Home.xml"
    manifest=skin/"addon.xml"
    temp=None
    try:
        if skin.is_symlink() or skin.resolve()!=skin or not all(
            f.is_file() and not f.is_symlink() and f.resolve()==f
            for f in (marker,home,manifest)
        ):return "modified"
        if marker.stat().st_size>4096 or not marker.read_text(encoding="utf-8").startswith("Mobland Media Center "):return "modified"
        if manifest.stat().st_size>MAX_HOME or ET.parse(manifest).getroot().get("id")!=SKIN_ID:return "modified"
        if home.stat().st_size>MAX_HOME:return "modified"
        before=home.read_bytes()
        fd,tmp=tempfile.mkstemp(prefix=".mobland-home-",suffix=".tmp",dir=str(home.parent))
        os.close(fd);temp=Path(tmp)
        new_home(temp)
        after=temp.read_bytes()
        if before==after:return "current"
        if digest(before) not in OLD_LAYOUTS:return "modified"
        # Keep a one-time backup; don't replace previous backups or symlinks.
        backup=skin/"mobland-home-before-1.8.xml"
        if not backup.exists() and not backup.is_symlink():
            with backup.open("xb") as out:out.write(before)
        if home.read_bytes()!=before:return "modified"
        os.chmod(temp,stat.S_IMODE(home.stat().st_mode))
        os.replace(temp,home)
        temp=None
        return "updated"
    except (OSError,UnicodeError,ET.ParseError,ValueError):
        return "error"
    finally:
        if temp is not None:
            try:temp.unlink()
            except OSError:pass
