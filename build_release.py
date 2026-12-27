"""Build Kodi repository metadata and ZIPs from the checked-in source.
Run before publishing; commit release metadata, ZIPs, checksums together.
"""
from pathlib import Path
import hashlib
import json
import shutil
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/"source"
DIST=ROOT/"mobland"
DIST.mkdir(exist_ok=True)
ids=["repository.mobland.media","script.mobland.setup"]
def checksum(path,algo):
    return hashlib.new(algo,path.read_bytes()).hexdigest()
addons=ET.Element("addons")
versions={}
for ident in ids:
    src=SOURCE/ident
    meta=ET.parse(src/"addon.xml").getroot()
    assert meta.get("id")==ident
    version=meta.get("version")
    versions[ident]=version
    dest=DIST/"zips"/ident
    dest.mkdir(parents=True,exist_ok=True)
    package=dest/f"{ident}-{version}.zip"
    with ZipFile(package,"w",ZIP_DEFLATED,compresslevel=9) as z:
        for path in sorted(src.rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts and path.suffix!=".pyc":
                z.write(path,path.relative_to(SOURCE))
    with ZipFile(package) as z:
        assert z.testzip() is None
        assert z.read(f"{ident}/addon.xml")== (src/"addon.xml").read_bytes()
    (dest/(package.name+".sha256")).write_text(checksum(package,"sha256"),encoding="ascii")
    shutil.copy2(src/"addon.xml",dest/"addon.xml")
    for name in ("icon.png","resources/icon.png","resources/fanart.jpg"):
        if (src/name).exists():
            target=dest/name; target.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(src/name,target)
    if ident==ids[0]:
        shutil.copy2(package,DIST/package.name)
    addons.append(meta)
ET.indent(addons,space="  ")
ET.ElementTree(addons).write(DIST/"addons.xml",encoding="utf-8",xml_declaration=True)
for algo in ("sha256","md5"):
    (DIST/f"addons.xml.{algo}").write_text(checksum(DIST/"addons.xml",algo),encoding="ascii")
(DIST/"latest.json").write_text(json.dumps({"schema":1,"addon_id":ids[1],"repository_id":ids[0],"version":versions[ids[1]],"repository_version":versions[ids[0]]},indent=2)+"\n")
for name in ("mobland-free-tv.m3u","mobland-streaming-tv.m3u"):
    shutil.copy2(SOURCE/ids[1]/"resources/free_tv"/name,DIST/name)
shutil.copy2(SOURCE/ids[1]/"resources/free_tv/SOURCES.txt",DIST/"FREE-TV-SOURCES.txt")
repo_zip=f'{ids[0]}-{versions[ids[0]]}.zip'
setup_zip=f'{ids[1]}-{versions[ids[1]]}.zip'
(DIST/"index.html").write_text(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Mobland Media Center</title></head><body><h1>Mobland Media Center</h1><a href="{repo_zip}">{repo_zip}</a><br><a href="zips/{ids[1]}/{setup_zip}">{setup_zip}</a></body></html>')
(ROOT/"index.html").write_text(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Mobland Media Center</title></head><body><h1>Mobland Media Center</h1><a href="mobland/{repo_zip}">{repo_zip}</a><br><a href="mobland/">Mobland releases</a></body></html>')
