import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"source/script.mobland.setup"))
from vpn_hub import *
from skin_builder import new_home,parse,HOME_TILES
class Dialog:
    def __init__(self,picks=()):self.picks=iter(picks);self.options=[];self.messages=[]
    def select(self,title,choices):self.options.append(choices);return next(self.picks)
    def ok(self,*args):self.messages.append(args)
class VPN(unittest.TestCase):
    def test_allowlisted_detection(self):
        self.assertEqual(installed_packages(lambda _: ([],[PROTON,PLAY_STORE,"private.app"])),{PROTON,PLAY_STORE})
        self.assertEqual(installed_packages(lambda _: ([],["other.app"])),set())
        self.assertIsNone(installed_packages(lambda _: ([],[])))
    def test_direct_tile_launch(self):
        calls=[];menu(Dialog(),True,calls.append,lambda _: ([],[PROTON]),direct=True)
        self.assertEqual(calls,["StartAndroidActivity(ch.protonvpn.android)"])
    def test_missing_and_unknown_install(self):
        calls=[];d=Dialog([0,0])
        menu(d,True,calls.append,lambda _: ([],[PLAY_STORE]))
        self.assertEqual(calls,["StartAndroidActivity(com.android.vending,android.intent.action.VIEW,,market://details?id=ch.protonvpn.android)"])
        calls=[];menu(Dialog([0,0]),True,calls.append,lambda _: ([],[]))
        self.assertEqual(calls,[launch_command()])
        calls=[];menu(Dialog([1]),True,calls.append,lambda _: ([],[]))
        self.assertEqual(calls,["ActivateWindow(Programs,"+ANDROID_APPS+",return)"])
    def test_help_and_nonandroid(self):
        calls=[];d=Dialog([2,3,5,-1]);menu(d,True,calls.append,lambda _: ([],[PROTON]))
        self.assertEqual(calls,[])
        self.assertIn("https://protonvpn.com/tv",d.messages[0][1])
        self.assertIn("cannot enable or verify",d.messages[1][1])
        d=Dialog();menu(d,False,calls.append);self.assertEqual(calls,[])
    def test_home_grid_and_other_tiles(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"Home.xml";new_home(p);r=parse(p).getroot()
            panel=r.find(".//control[@id='9000']")
            tiles=panel.findall("content/item")
            self.assertEqual(len(tiles),11)
            self.assertEqual(tiles[-1].findtext("label"),"VPN")
            self.assertEqual(tiles[-1].findtext("onclick"),"RunScript(script.mobland.setup,vpn)")
            self.assertIsNone(tiles[-1].find("property[@name='widget']"))
            self.assertEqual(tiles[-1].findtext("property[@name='special']"),"vpn")
            self.assertEqual(panel.findtext("width"),"1136")
            self.assertEqual(panel.find("itemlayout").get("width"),"189")
            self.assertIn("xxx",HOME_TILES)
            self.assertIsNotNone(next(i for i in tiles if i.findtext("label")=="XXX").find("property[@name='widget']"))
if __name__=="__main__":unittest.main()
