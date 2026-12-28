import json,sys,tempfile,unittest
from pathlib import Path
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'source'/'script.mobland.setup'
sys.path.insert(0,str(SRC))
from skin_builder import SKIN_ID,MARKER,new_home,SECTIONS,HOME_TILES,parse
from platinum_upgrade import apply_platinum,verify,STAMP
from widgets import routes,publish
from test_dialog_theme import SHARED,FONT,CONTEXT

class Widgets(unittest.TestCase):
    def test_routes(self):
        x={"movies":{"url":"plugin://plugin.video.example/","label":"Example"},
           "tv":{"url":"plugin://plugin.video.example/tv","widget_url":"plugin://plugin.video.example/popular"},
           "sports":{"url":"plugin://plugin.video.disabled/"},
           "music":{"url":"plugin://plugin.audio.example/","widget_url":"plugin://plugin.video.other/"},
           "pictures":{"url":"https://example.org/"}}
        r=routes(x,lambda ident: "disabled" not in ident)
        self.assertEqual(set(r),set(SECTIONS))
        self.assertEqual(r["movies"]["path"],x["movies"]["url"])
        self.assertEqual(r["tv"]["path"],x["tv"]["widget_url"])
        self.assertEqual(r["sports"]["path"],"")
        self.assertEqual(r["music"]["path"],x["music"]["url"])
        self.assertEqual(r["music"]["target"],"music")
        self.assertEqual(r["pictures"]["path"],"")
    def test_xxx_widget_root_override_disable(self):
        entry={"url":"plugin://plugin.video.example/","label":"Example"}
        links={"xxx":entry}
        self.assertEqual(routes(links,lambda _:True)["xxx"],{"path":entry["url"],"target":"videos","label":"Example"})
        entry["widget_url"]="plugin://plugin.video.example/folder"
        entry["widget_label"]="Saved folder"
        self.assertEqual(routes(links,lambda _:True)["xxx"]["path"],entry["widget_url"])
        self.assertEqual(routes(links,lambda _:True)["xxx"]["label"],"Saved folder")
        entry["widget_url"]="plugin://plugin.video.other/folder"
        self.assertEqual(routes(links,lambda _:True)["xxx"]["path"],entry["url"])
        self.assertEqual(routes(links,lambda _:False)["xxx"]["path"],"")
        entry["widget_disabled"]=True
        self.assertEqual(routes(links,lambda _:True)["xxx"]["path"],"")
        self.assertEqual(routes({},lambda _:True)["xxx"]["path"],"")
    def test_publish(self):
        class Window:
            def __init__(self):self.p={}
            def setProperty(self,k,v):self.p[k]=v
            def clearProperty(self,k):self.p.pop(k,None)
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"sections.json";raw=json.dumps({"movies":{"url":"plugin://plugin.video.example/?folder=1","label":"Example"},"xxx":{"url":"plugin://plugin.video.example/folder","label":"Example"}})
            path.write_text(raw);w=Window()
            publish(Path(d),w,lambda _:True)
            self.assertEqual(w.p["Mobland.Widget.movies.path"],"plugin://plugin.video.example/?folder=1")
            self.assertEqual(w.p["Mobland.Widget.xxx.path"],"plugin://plugin.video.example/folder")
            publish(Path(d),w,lambda _:False)
            self.assertNotIn("Mobland.Widget.movies.path",w.p)
            self.assertNotIn("Mobland.Widget.xxx.path",w.p)
            self.assertEqual(path.read_text(),raw)
    def test_home(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"Home.xml";new_home(p);r=parse(p).getroot()
            panel=r.find(".//control[@id='9000']")
            self.assertEqual(len(panel.findall("content/item")),11)
            for key,item in zip(HOME_TILES,panel.findall("content/item")):
                if key in ("games","vpn"):self.assertIsNone(item.find("property[@name='widget']"))
                else:self.assertIn(key,item.find("property[@name='widget']").text)
                self.assertIn(key,item.findtext("onclick"))
            widget=r.find(".//control[@id='9200']/content")
            self.assertEqual(widget.get("limit"),"12")
            self.assertIn("ListItem.Property(widget)",widget.text)
            self.assertIn("ListItem.Property(target)",widget.get("target"))
            self.assertEqual(len(list(r.iter("itemlayout"))),2)
    def test_transaction(self):
        with tempfile.TemporaryDirectory() as d:
            addons=Path(d)/"addons"; skin=addons/SKIN_ID; xml=skin/"xml"
            xml.mkdir(parents=True)
            (skin/MARKER).write_text("Mobland Media Center 1.10.0")
            (skin/"addon.xml").write_text('<addon id="skin.mobland.media"/>')
            (xml/"Includes.xml").write_text(SHARED)
            (xml/"Font.xml").write_text(FONT)
            (xml/"DialogContextMenu.xml").write_text(CONTEXT)
            old=b'<window><controls/></window>';(xml/"Home.xml").write_bytes(old)
            other=addons/"plugin.video.example";other.mkdir();(other/"addon.xml").write_text("other")
            profile=Path(d)/"userdata"/"addon_data"/"script.mobland.setup";profile.mkdir(parents=True)
            original=b'{"movies":{"url":"plugin://plugin.video.example/"}}';(profile/"sections.json").write_bytes(original)
            self.assertIn("custom layout",apply_platinum(addons,SRC/"resources"))
            self.assertEqual(apply_platinum(addons,SRC/"resources",force=True),"updated")
            self.assertTrue(verify(skin));self.assertTrue((skin/STAMP).is_file())
            self.assertEqual((skin/"mobland-platinum-backup-2.8.0/xml/Home.xml").read_bytes(),old)
            self.assertEqual((profile/"sections.json").read_bytes(),original)
            self.assertEqual((other/"addon.xml").read_text(),"other")
            self.assertEqual(apply_platinum(addons,SRC/"resources"),"current")

if __name__=="__main__":unittest.main()
