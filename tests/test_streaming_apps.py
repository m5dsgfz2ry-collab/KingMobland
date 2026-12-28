import json,sys,tempfile,unittest,subprocess
from pathlib import Path
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'source'/'script.mobland.setup'
sys.path.insert(0,str(SRC))
from streaming_apps import SERVICES,android_command,default_route
from widgets import routes
from skin_builder import new_home,parse,SKIN_ID,MARKER
from platinum_upgrade import apply_platinum,verify,STAMP
from test_dialog_theme import FONT,SHARED,CONTEXT

class StreamingApps(unittest.TestCase):
    def test_official_app_commands(self):
        self.assertEqual(android_command("netflix"),"StartAndroidActivity(com.netflix.ninja)")
        self.assertEqual(android_command("prime"),"StartAndroidActivity(com.amazon.amazonvideo.livingroom)")
        for key in SERVICES:
            self.assertIn("market://details?id="+SERVICES[key]["package"],android_command(key,True))
            self.assertEqual(default_route(key)["kind"],"official_streaming")
            self.assertNotIn("url",default_route(key))
    def test_optional_widgets(self):
        links={"netflix":default_route("netflix"),"prime":{"url":"plugin://plugin.video.example/watchlist"}}
        r=routes(links,lambda _:True)
        self.assertEqual(r["netflix"]["path"],"")
        self.assertEqual(r["prime"]["path"],links["prime"]["url"])
        self.assertEqual(routes(links,lambda _:False)["prime"]["path"],"")
    def test_home_tiles(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"Home.xml";new_home(p)
            panel=parse(p).getroot().find(".//control[@id='9000']")
            for key,name in (("netflix","Netflix"),("prime","Prime Video")):
                item=next(x for x in panel.findall("content/item") if x.findtext("label")==name)
                self.assertEqual(item.findtext("onclick"),"RunScript(script.mobland.setup,launch,"+key+")")
                self.assertEqual(item.find("property[@name='streaming']").text,"true")
    def test_upgrade_from_prior_release(self):
        release=ROOT/"mobland/zips/script.mobland.setup/script.mobland.setup-2.6.0.zip"
        if not release.is_file():self.skipTest("Previous release ZIP not available")
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);addons=d/"addons";skin=addons/SKIN_ID;xml=skin/"xml";xml.mkdir(parents=True)
            (skin/MARKER).write_text("Mobland Media Center 2.6.0")
            (skin/"addon.xml").write_text('<addon id="skin.mobland.media"/>')
            (skin/"mobland-royal-platinum-2.6.0").write_text("Royal Platinum 2.6.0; verified")
            (xml/"Font.xml").write_text(FONT);(xml/"Includes.xml").write_text(SHARED)
            (xml/"DialogContextMenu.xml").write_text(CONTEXT)
            with ZipFile(release) as z:
                for f in ("skin_builder.py","dialog_theme.py"): (d/f).write_bytes(z.read("script.mobland.setup/"+f))
            subprocess.run([sys.executable,"-c","from skin_builder import new_home;import sys;new_home(sys.argv[1])",str(xml/"Home.xml")],cwd=d,check=True)
            prior=(xml/"Home.xml").read_bytes()
            profile=d/"userdata"/"addon_data"/"script.mobland.setup";profile.mkdir(parents=True)
            raw=b'{"movies":{"url":"plugin://plugin.video.example/"},"xxx":{"url":"plugin://plugin.video.example/folder"}}';(profile/"sections.json").write_bytes(raw)
            bookmarks=b'{"bookmarks":[{"label":"Example","url":"https://example.org/"}]}';(profile/"private_hub.json").write_bytes(bookmarks)
            self.assertEqual(apply_platinum(addons,SRC/"resources"),"updated")
            self.assertTrue(verify(skin));self.assertTrue((skin/STAMP).is_file())
            self.assertEqual((skin/"mobland-platinum-backup-2.7.0/xml/Home.xml").read_bytes(),prior)
            self.assertEqual((profile/"sections.json").read_bytes(),raw)
            self.assertEqual((profile/"private_hub.json").read_bytes(),bookmarks)
            self.assertEqual(apply_platinum(addons,SRC/"resources"),"current")

if __name__=="__main__":unittest.main()
