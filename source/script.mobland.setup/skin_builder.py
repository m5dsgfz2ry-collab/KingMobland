"""Mobland Media Center skin builder for Kodi 21 Omega.
Creates a private, separate derivative from the user's installed GPL/CC Estuary.
No network use or changes to Kodi's databases, system files or existing add-ons.
"""
from pathlib import Path
from dialog_theme import patch_dialog, THEME_MARKER
import os
import shutil
import tempfile
import xml.etree.ElementTree as ET

SKIN_ID = "skin.mobland.media"
SKIN_NAME = "Mobland Media Center"
VERSION = "2.8.0"
MARKER = "mobland-build.txt"
PALETTE = {
    "primary_background": "FF15120F",
    "secondary_background": "338A612A",
    "dialog_tint": "FF15120F",
    "background": "FF080706",
    "bg_image": "FFB49B70",
    "bg_overlay": "2FFFFFFF",
    "black": "FF000000",
    "white": "FFF5EEE1",
    "grey": "FFB6A48A",
    "blue": "FFE3B965",
    "red": "FFCE4421",
    "button_focus": "FFC79743",
    "button_alt_focus": "A0C79743",
    "text_shadow": "48000000",
    "border_alpha": "80D0A45C",
    "disabled": "60FFFFFF",
    "selected": "FFFFDEA0",
    "invalid": "FFFF4444",
    "mobland_gold": "FFF0D38F",
    "mobland_dim": "FFB5A17B",
}
TEXTURES = {
    "buttons/button-fo.png": "focus.png",
    "buttons/button-nofo.png": "normal.png",
    "buttons/button-alt-nofo.png": "card.png",
    "buttons/dialogbutton-fo.png": "focus.png",
    "buttons/dialogbutton-nofo.png": "card.png",
    "lists/focus.png": "focus.png",
    "lists/panel.png": "panel.png",
    "dialogs/dialog-bg-nobo.png": "dialog.png",
    "dialogs/dialog-bg.png": "dialog.png",
}
OLD_COLORS = {
    "FF0E597E": "FF15120F", "330BAA8E": "338A612A",
    "FF1A2123": "FF15120F", "FF7ACAFE": "FFE3B965",
    "FF12A0C7": "FFC79743", "8012A0C7": "A0C79743",
    "FFFFB70F": "FFFFDEA0",
}
NEW_FONTS = {
    "fontMoblandBrand": ("MoblandRoyal.ttf", 60),
    "fontMoblandSub": ("MoblandSans.ttf", 22),
    "fontMoblandNav": ("MoblandRoyal.ttf", 33),
    "fontMoblandDialogTitle": ("MoblandRoyal.ttf", 43),
    "fontMoblandTile": ("MoblandRoyal.ttf", 30),
    "fontMoblandWidget": ("MoblandSans.ttf", 25),
    "fontMoblandSmall": ("MoblandSans.ttf", 20),
    "fontMoblandClock": ("MoblandSans.ttf", 32),
}
# Sections are assigned by the Mobland Hub to user-installed add-ons or favourites.
# Their original native Kodi destination remains the default.
SECTIONS = {
    "movies": ("Movies", "ActivateWindow(Videos,videodb://movies/titles/,return)", "video"),
    "tv": ("TV Shows", "ActivateWindow(Videos,videodb://tvshows/titles/,return)", "video"),
    "netflix": ("Netflix", "ActivateWindow(addonbrowser)", "video"),
    "prime": ("Prime Video", "ActivateWindow(addonbrowser)", "video"),
    "livetv": ("Live TV", "ActivateWindow(TVGuide)", "video"),
    "sports": ("Live Sports", "ActivateWindow(Videos,root,return)", "video"),
    "music": ("Music", "ActivateWindow(Music,root,return)", "audio"),
    "debrid": ("Real-Debrid", "ActivateWindow(addonbrowser)", "video"),
    "videos": ("Videos", "ActivateWindow(Videos,root,return)", "video"),
    "pictures": ("Pictures", "ActivateWindow(Pictures)", "image"),
    "xxx": ("XXX", "ActivateWindow(Programs)", "video"),
}
HOME_TILES = {k:v for k,v in SECTIONS.items() if k not in ("videos","pictures","xxx")}
HOME_TILES["xxx"] = SECTIONS["xxx"]
HOME_TILES["games"] = ("Games","ActivateWindow(Games)","game")
HOME_TILES["vpn"] = ("VPN","ActivateWindow(Programs)","vpn")
NAV = [
    ("Movies", "RunScript(script.mobland.setup,launch,movies)"),
    ("TV Shows", "RunScript(script.mobland.setup,launch,tv)"),
    ("Live TV", "RunScript(script.mobland.setup,launch,livetv)"),
    ("Live Sports", "RunScript(script.mobland.setup,launch,sports)"),
    ("Music", "RunScript(script.mobland.setup,launch,music)"),
    ("Real-Debrid", "RunScript(script.mobland.setup,launch,debrid)"),
    ("Videos", "RunScript(script.mobland.setup,launch,videos)"),
    ("Add-ons", "ActivateWindow(addonbrowser)"),
    ("Favourites", "ActivateWindow(favouritesbrowser)"),
    ("Pictures", "RunScript(script.mobland.setup,launch,pictures)"),
    ("Games", "ActivateWindow(Games)"),
    ("Settings", "ActivateWindow(Settings)"),
    ("Power", "ActivateWindow(shutdownmenu)"),
]
SHORTCUTS = [
    ("File manager", "ActivateWindow(filemanager)"),
    ("Radio", "ActivateWindow(RadioChannels)"),
    ("Mobland Hub", "RunScript(script.mobland.setup,hub)"),
    ("System info", "ActivateWindow(systeminfo)"),
]

def parse(path):
    return ET.parse(str(path), parser=ET.XMLParser(target=ET.TreeBuilder(insert_comments=True)))

def write(tree, path):
    if hasattr(ET, "indent"):
        ET.indent(tree, space="\t")
    tree.write(str(path), encoding="utf-8", xml_declaration=True)

def set_node(parent, tag, value, attrs=None):
    node = parent.find(tag)
    if node is None:
        node = ET.SubElement(parent, tag)
    node.text = str(value)
    if attrs is not None:
        node.attrib.clear()
        node.attrib.update(attrs)
    return node

def child(parent, tag, text=None, **attrs):
    node = ET.SubElement(parent, tag, attrs)
    if text is not None:
        node.text = str(text)
    return node

def media(name):
    return "mobland/" + name

def replace_texture(node, name, border=None):
    node.text = media(name)
    node.attrib.pop("colordiffuse", None)
    if border is not None:
        node.set("border", str(border))

def control(parent, typ, x, y, w, h, id=None):
    el = ET.SubElement(parent, "control", {"type": typ})
    if id is not None:
        el.set("id", str(id))
    for tag, val in (("left", x), ("top", y), ("width", w), ("height", h)):
        child(el, tag, val)
    return el

def picture(parent, name, x, y, w, h, border=None, keep=False):
    el = control(parent, "image", x, y, w, h)
    child(el, "aspectratio", "keep" if keep else "stretch")
    t = child(el, "texture", media(name))
    if border is not None:
        t.set("border", str(border))
    return el

def label(parent, text, x, y, w, h, font="fontMoblandNav", color="white", align="left", visible=None):
    el = control(parent, "label", x, y, w, h)
    for tag,val in (("label",text),("font",font),("textcolor",color),("align",align),("aligny","center")):
        child(el,tag,val)
    if visible:
        child(el,"visible",visible)
    return el

def button(parent, id, name, action, x, y, w, h, up, down, left, right, center=False):
    el = control(parent, "button", x, y, w, h, id)
    for tag,val in (("label",name), ("font","fontMoblandNav"), ("textcolor","white"),
                    ("focusedcolor","white"), ("align","center" if center else "left"),
                    ("aligny","center"), ("textoffsetx","0" if center else "30"),
                    ("onclick",action), ("onup",up), ("ondown",down),
                    ("onleft",left), ("onright",right), ("pulseonselect","no")):
        child(el,tag,val)
    child(el,"texturefocus",media("focus.png"), border="4")
    child(el,"texturenofocus",media("card.png" if center else "normal.png"), border="4")
    return el

def gold_pulse(parent,x,y,w,h):
    el=picture(parent,"dialog-gold-frame.png",x,y,w,h,24)
    child(el,"animation","Conditional",effect="fade",start="25",end="100",time="1100",pulse="true",tween="sine",easing="inout",condition="!Skin.HasSetting(MoblandStaticGold)")
    return el

def item_image(parent,expression,x,y,w,h):
    el=control(parent,"image",x,y,w,h)
    child(el,"aspectratio","keep")
    child(el,"texture",expression)
    return el

def new_home(path):
    window=ET.Element("window")
    child(window,"defaultcontrol","9000",always="true")
    child(window,"onload","RunScript(script.mobland.setup,widgets)",condition="System.HasAddon(script.mobland.setup)")
    child(window,"backgroundcolor","background")
    root=child(window,"controls")
    picture(root,"platinum-background.jpg",0,0,1920,1080)
    picture(root,"mk-shield.jpg",110,50,76,76,keep=True)
    label(root,"MOBLAND",210,44,555,68,"fontMoblandBrand","mobland_gold")
    label(root,"R O Y A L   P L A T I N U M",212,111,555,32,"fontMoblandSub","mobland_dim")
    header=[("Add-ons","ActivateWindow(addonbrowser)"),("Favourites","ActivateWindow(favouritesbrowser)"),("Settings","ActivateWindow(Settings)")]
    for i,(name,action) in enumerate(header):
        button(root,9100+i,name,action,1090+192*i,66,181,68,9000,9000,9100+(i-1)%3,9100+(i+1)%3,True)
    label(root,"$INFO[System.Time]",1686,66,124,68,"fontMoblandClock","mobland_gold","right")
    picture(root,"line.png",110,159,1700,2)
    picture(root,"platinum-card.png",110,190,488,394,24)
    picture(root,"mobland-logo.jpg",132,204,444,344,keep=True)
    label(root,"M E D I A   C E N T E R",143,544,422,33,"fontMoblandSub","mobland_gold","center")
    label(root,"Explore your media",675,176,1130,42,"fontMoblandNav","mobland_gold")
    panel=control(root,"panel",675,233,1136,338,9000)
    for tag,val in (("orientation","vertical"),("onup","9100"),("onleft","noop"),("onright","noop"),("scrolltime","180")):child(panel,tag,val)
    child(panel,"ondown","9200",condition="!String.IsEmpty(Container(9000).ListItem.Property(widget)) + !Integer.IsEqual(Container(9200).NumItems,0)")
    child(panel,"ondown","9300")
    for tag in ("itemlayout","focusedlayout"):
        lay=child(panel,tag,width="189",height="169")
        focus=tag=="focusedlayout"
        picture(lay,"platinum-card-focus.png" if focus else "platinum-card.png",0,0,177,155,24)
        item_image(lay,"$INFO[ListItem.Icon]",57,13,63,63)
        label(lay,"$INFO[ListItem.Label]",4,83,169,58,"fontMoblandTile","mobland_gold" if focus else "white","center")
        if focus:gold_pulse(lay,0,0,177,155)
    items=child(panel,"content")
    for key,(name,default,kind) in HOME_TILES.items():
        item=child(items,"item")
        child(item,"label",name)
        child(item,"icon",media("platinum-icon-"+key+".png"))
        action="RunScript(script.mobland.setup,"+key+")" if key in ("games","xxx","vpn") else "RunScript(script.mobland.setup,launch,"+key+")"
        child(item,"onclick",action,condition="System.HasAddon(script.mobland.setup)")
        child(item,"onclick",default,condition="!System.HasAddon(script.mobland.setup)")
        if key in ("netflix","prime"):child(item,"property","true",name="streaming")
        if key in ("games","xxx","vpn"):
            child(item,"property",key,name="special")
        if key not in ("games","vpn"):
            for k,v in (("widget","path"),("target","target"),("source","label")):
                child(item,"property","$INFO[Window(Home).Property(Mobland.Widget."+key+"."+v+")]",name=k)
    picture(root,"line.png",110,608,1700,2)
    label(root,"$INFO[Container(9000).ListItem.Label]  •  $INFO[Container(9000).ListItem.Property(source)]",110,623,1700,43,"fontMoblandNav","mobland_gold",visible="!String.IsEmpty(Container(9000).ListItem.Property(widget))")
    label(root,"$INFO[Container(9000).ListItem.Label]",110,623,1700,43,"fontMoblandNav","mobland_gold",visible="String.IsEmpty(Container(9000).ListItem.Property(widget))")
    ready="!String.IsEmpty(Container(9000).ListItem.Property(widget))"
    widget=control(root,"list",110,684,1700,236,9200)
    for tag,val in (("orientation","horizontal"),("onup","9000"),("ondown","9300"),("onleft","9200"),("onright","9200"),("scrolltime","200"),("visible",ready)):child(widget,tag,val)
    content=child(widget,"content","$INFO[Container(9000).ListItem.Property(widget)]",target="$INFO[Container(9000).ListItem.Property(target)]",limit="12",browse="never")
    empty=ready+" + Integer.IsEqual(Container(9200).NumItems,0)"
    for tag in ("itemlayout","focusedlayout"):
        lay=child(widget,tag,width="283",height="236")
        focus=tag=="focusedlayout"
        picture(lay,"platinum-card-focus.png" if focus else "platinum-card.png",0,0,271,224,24)
        # All other sections retain their native artwork. Use a neutral icon in
        # the XXX widget row so personal artwork is not exposed on shared Home.
        is_xxx="String.IsEqual(Container(9000).ListItem.Property(special),xxx)"
        thumb=item_image(lay,"$INFO[ListItem.Art(thumb)]",10,10,251,158)
        child(thumb,"visible","!"+is_xxx)
        fallback=item_image(lay,"$INFO[ListItem.Icon]",37,22,197,134)
        child(fallback,"visible","String.IsEmpty(ListItem.Art(thumb)) + !"+is_xxx)
        neutral=picture(lay,"platinum-icon-xxx.png",83,37,105,105,keep=True)
        child(neutral,"visible",is_xxx)
        l=label(lay,"$INFO[ListItem.Label]",13,170,245,43,"fontMoblandWidget","white","center")
        child(l,"scroll","true")
        if focus:gold_pulse(lay,0,0,271,224)
    label(root,"Assign an add-on in Mobland Hub to display its content here.",110,712,1700,66,"fontMoblandWidget","mobland_dim","center",visible="String.IsEmpty(Container(9000).ListItem.Property(widget)) + !String.IsEqual(Container(9000).ListItem.Property(streaming),true) + String.IsEmpty(Container(9000).ListItem.Property(special))")
    label(root,"12 offline games  •  Classic games  •  Retro console emulators",110,712,1700,66,"fontMoblandWidget","mobland_gold","center",visible="String.IsEqual(Container(9000).ListItem.Property(special),games)")
    label(root,"Assign a video add-on or choose a widget folder in XXX",110,712,1700,66,"fontMoblandWidget","mobland_gold","center",visible="String.IsEqual(Container(9000).ListItem.Property(special),xxx) + String.IsEmpty(Container(9000).ListItem.Property(widget))")
    label(root,"Select the tile to open the official app. Link an installed Kodi add-on for widgets.",110,712,1700,66,"fontMoblandWidget","mobland_dim","center",visible="String.IsEmpty(Container(9000).ListItem.Property(widget)) + String.IsEqual(Container(9000).ListItem.Property(streaming),true)")
    label(root,"Open Proton VPN on Shield • Connect or disconnect in the official app",110,712,1700,66,"fontMoblandWidget","mobland_gold","center",visible="String.IsEqual(Container(9000).ListItem.Property(special),vpn)")
    # Empty-state notices must reflect a missing or empty directory, not fabricate media.
    label(root,"Loading the assigned add-on…",110,712,1700,66,"fontMoblandWidget","mobland_gold","center",visible=empty+" + Container(9200).IsUpdating")
    label(root,"No items returned. Open this section or choose a widget folder in Mobland Hub.",110,712,1700,66,"fontMoblandWidget","mobland_dim","center",visible=empty+" + !Container(9200).IsUpdating")
    picture(root,"line.png",110,947,1700,2)
    footer=[("Pictures","RunScript(script.mobland.setup,launch,pictures)"),("Videos","RunScript(script.mobland.setup,launch,videos)"),("Radio","ActivateWindow(RadioChannels)"),("Mobland Hub","RunScript(script.mobland.setup,hub)"),("File manager","ActivateWindow(filemanager)"),("System info","ActivateWindow(systeminfo)"),("Power","ActivateWindow(shutdownmenu)")]
    for i,(name,action) in enumerate(footer):
        btn=button(root,9300+i,name,action,110+244*i,963,230,65,9000,9100,9300+(i-1)%7,9300+(i+1)%7,True)
        if i in (0,1):
            btn.find("onclick").set("condition","System.HasAddon(script.mobland.setup)")
            child(btn,"onclick",SECTIONS["pictures" if i==0 else "videos"][1],condition="!System.HasAddon(script.mobland.setup)")
    write(ET.ElementTree(window),path)

def patch_colors(path):
    tree=parse(path)
    root=tree.getroot()
    existing={c.get("name"):c for c in root.findall("color")}
    for name,value in PALETTE.items():
        if name not in existing:
            existing[name]=ET.SubElement(root,"color",{"name":name})
        existing[name].text=value
    write(tree,path)

def patch_fonts(path):
    tree=parse(path)
    for fset in tree.getroot().findall("fontset"):
        # Keep Kodi's alternate Arial set as a fallback for non-Latin languages.
        if fset.get("id") == "Default":
            for font in fset.findall("font"):
                name=font.findtext("name","")
                filename=font.find("filename")
                if filename is None or "mono" in name.lower():
                    continue
                if name.endswith("_title") and int(font.findtext("size","0")) >= 25:
                    filename.text="MoblandRoyal.ttf"
                    style=font.find("style")
                    if style is not None:
                        font.remove(style)
                elif name in ("font_flag","font_MainMenu","WeatherTemp") or name.endswith("_title"):
                    filename.text="MoblandSansBold.ttf"
                    style=font.find("style")
                    if style is not None:
                        font.remove(style)
                else:
                    filename.text="MoblandSans.ttf"
                    style=font.find("style")
                    if style is not None and style.text=="lighten":
                        font.remove(style)
        for name,(file,size) in NEW_FONTS.items():
            f=fset.find("font[name='%s']" % name)
            if f is None:
                f=child(fset,"font")
                child(f,"name",name)
            set_node(f,"filename",file if file=="MoblandRoyal.ttf" or fset.get("id")!="Arial" else "arial.ttf")
            set_node(f,"size",size)
    write(tree,path)

def customize_shared(root):
    for inc in root.findall("include"):
        name=inc.get("name")
        if name=="DialogBackgroundCommons":
            for el in inc.iter("control"):
                if el.get("type")=="image" and el.findtext("height")=="70":
                    t=el.find("texture")
                    if t is not None:
                        replace_texture(t,"dialog-header.png",4)
                if el.get("type")=="label" and el.get("id")=="$PARAM[header_id]":
                    set_node(el,"textcolor","mobland_gold")
        elif name=="ColoredBackgroundImages":
            for el in list(inc):
                if el.tag=="control":
                    inc.remove(el)
            el=child(inc,"control",type="image")
            child(el,"depth","DepthBackground")
            child(el,"include","FullScreenDimensions")
            child(el,"aspectratio","scale")
            child(el,"texture",media("dark-background.jpg"))
        elif name=="BreadcrumbsLabel":
            set_node(inc,"textcolor","mobland_gold")
        elif name=="ContentPanel":
            # The texture is globally remapped; preserve original positions.
            pass

def patch_window(path):
    tree=parse(path)
    root=tree.getroot()
    for elem in root.iter():
        if not isinstance(elem.tag,str):
            continue
        text=(elem.text or "").strip()
        if text in TEXTURES:
            replace_texture(elem,TEXTURES[text],4)
        elif text=="special://xbmc/media/vendor_icon.png":
            replace_texture(elem,"mk-shield.jpg")
        elif text=="colors/white.png" and elem.get("colordiffuse")=="dialog_tint":
            replace_texture(elem,"dialog.png",4)
        elif text.upper() in OLD_COLORS and elem.tag in ("textcolor","focusedcolor","backgroundcolor","selectedcolor"):
            elem.text=OLD_COLORS[text.upper()]
        for key in ("colordiffuse","textcolor","focusedcolor","backgroundcolor"):
            v=elem.get(key,"")
            if v.upper() in OLD_COLORS:
                elem.set(key,OLD_COLORS[v.upper()])
        # A copied skin must not accidentally point back to Estuary or its ID.
        if elem.text and ("skin.estuary" in elem.text):
            elem.text=elem.text.replace("skin.estuary",SKIN_ID)
        for k,v in list(elem.attrib.items()):
            if "skin.estuary" in v:
                elem.set(k,v.replace("skin.estuary",SKIN_ID))
    if path.name=="Includes.xml":
        customize_shared(root)
    patch_dialog(root,path.name)
    write(tree,path)

def patch_metadata(path):
    tree=parse(path)
    root=tree.getroot()
    if root.get("id")!="skin.estuary":
        raise ValueError("The source is not Kodi's built-in Estuary skin.")
    root.set("id",SKIN_ID)
    root.set("name",SKIN_NAME)
    root.set("version",VERSION)
    root.set("provider-name","Mobland • based on Estuary by phil65 and Ichabod Fletchman")
    ext=root.find("extension[@point='xbmc.gui.skin']")
    if ext is None:
        raise ValueError("Estuary skin extension missing.")
    # Use a single 1920 x 1080 coordinate system; Kodi scales it to screen size.
    for res in list(ext.findall("res")):
        ext.remove(res)
    child(ext,"res",width="1920",height="1080",aspect="16:9",default="true",folder="xml")
    meta=root.find("extension[@point='xbmc.addon.metadata']")
    if meta is None:
        meta=child(root,"extension",point="xbmc.addon.metadata")
    for item in list(meta):
        if item.tag in ("summary","description","assets","disclaimer"):
            meta.remove(item)
    child(meta,"summary","Mobland Media Center | Royal Platinum",lang="en_GB")
    child(meta,"description",
          "Independent black-and-gold custom skin for Kodi 21 Omega. Original Estuary authors and licences retained. "
          "Royal Platinum home with assigned add-on widgets and Netflix and Prime Video app shortcuts, animated gold dialog frames, elegant royal-serif titles, backgrounds and highlights; dedicated Real-Debrid section and Mobland Hub shortcuts. No media sources are bundled.",lang="en_GB")
    assets=child(meta,"assets")
    child(assets,"icon","resources/icon.png")
    child(assets,"fanart","resources/fanart.jpg")
    write(tree,path)

def customize_skin(directory, resource_dir):
    """Transform a complete staged Estuary directory. No active skin is touched."""
    directory=Path(directory)
    resource_dir=Path(resource_dir)
    xml=directory/"xml"
    if not (xml/"Home.xml").is_file() or not (xml/"Includes.xml").is_file() or not (xml/"Font.xml").is_file():
        raise ValueError("The installed Estuary skin is incomplete.")
    patch_metadata(directory/"addon.xml")
    xfiles=sorted(xml.rglob("*.xml"))
    for path in xfiles:
        if path.name=="Font.xml":
            patch_fonts(path)
        elif path.name=="Home.xml":
            new_home(path)
        else:
            patch_window(path)
    colors=directory/"colors"
    colors.mkdir(exist_ok=True)
    if not (colors/"defaults.xml").exists():
        write(ET.ElementTree(ET.Element("colors")),colors/"defaults.xml")
    for path in colors.glob("*.xml"):
        patch_colors(path)
    target=directory/"media"/"mobland"
    target.mkdir(parents=True,exist_ok=True)
    for file in (resource_dir/"brand").iterdir():
        if file.is_file():
            shutil.copy2(file,target/file.name)
    fonts=directory/"fonts"
    fonts.mkdir(exist_ok=True)
    for file in (resource_dir/"fonts").iterdir():
        if file.is_file():
            shutil.copy2(file,fonts/file.name)
    meta=directory/"resources"
    meta.mkdir(exist_ok=True)
    shutil.copy2(target/"icon.png",meta/"icon.png")
    shutil.copy2(target/"royal-frame.jpg",meta/"fanart.jpg")
    (directory/MARKER).write_text(
        "Mobland Media Center "+VERSION+"\n"
        "Derivative of the locally installed Kodi Estuary skin.\n"
        "Original Estuary attribution and licences preserved in addon.xml and copied source files.\n"
        "Source: https://github.com/xbmc/xbmc/tree/21.3-Omega/addons/skin.estuary\n"
        "Mobland and MK artwork supplied by the user; royal logo wordmark edited for Media Center.\n",
        encoding="utf-8")
    (directory/THEME_MARKER).write_text("Royal gold dialog theme 1.10.0\n",encoding="utf-8")
    # All XML must be parseable after transformation.
    for path in list(xml.rglob("*.xml"))+list(colors.glob("*.xml"))+[directory/"addon.xml"]:
        parse(path)
    from platinum_upgrade import STAMP, verify
    if not verify(directory):raise ValueError("Royal Platinum verification failed")
    (directory/STAMP).write_text("Royal Platinum 2.3.0; verified\n",encoding="utf-8")
    return {"xml_files":len(xfiles),"dialogs":sum("dialog" in p.name.lower() for p in xfiles)}

def install_skin(base, addons_dir, resource_dir, copy_tree=None):
    """Copy to a staging directory, customise, then atomically publish. Roll back if needed."""
    addons_dir=Path(addons_dir)
    addons_dir.mkdir(parents=True,exist_ok=True)
    dest=addons_dir/SKIN_ID
    if dest.exists() and not (dest/MARKER).is_file():
        raise RuntimeError("A different skin already uses the Mobland ID. No files were changed.")
    # temp directory outside the addons scan path, on the same volume.
    stage_root=Path(tempfile.mkdtemp(prefix="mobland-stage-",dir=str(addons_dir.parent)))
    staged=stage_root/SKIN_ID
    backup=stage_root/"previous-skin"
    moved_old=False
    try:
        if copy_tree:
            copy_tree(base,staged)
        else:
            shutil.copytree(base,staged)
        report=customize_skin(staged,resource_dir)
        if dest.exists():
            os.replace(str(dest),str(backup))
            moved_old=True
        try:
            os.replace(str(staged),str(dest))
        except Exception:
            if moved_old and not dest.exists():
                os.replace(str(backup),str(dest))
            raise
        return report
    finally:
        # If rollback failed, keep the previous skin instead of deleting it.
        if backup.exists() and not dest.exists():
            pass
        else:
            shutil.rmtree(stage_root,ignore_errors=True)
