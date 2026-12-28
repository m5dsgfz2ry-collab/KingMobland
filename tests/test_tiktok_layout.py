import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];SRC=ROOT/"source/script.mobland.setup"
sys.path.insert(0,str(SRC))
from tiktok_hub import normalise_handle,destination,android_command,store_command,menu,installed_packages,launch_command,TV_BRO,TV_BRO_ACTIVITY,PLAY_STORE,TIKTOK_APP,ANDROID_APPS
from skin_builder import new_home,parse,SECTIONS,HOME_TILES
from widgets import routes

class TikTok(unittest.TestCase):
    def test_safe_urls(self):
        for x in ["","https://example.org","@evil,command","ab)","user name","test.","../x","x?remote=1",None]:
            self.assertEqual(normalise_handle(x),"")
            self.assertEqual(destination("profile",x),"")
        self.assertEqual(destination("profile","@King_Mobland"),"https://www.tiktok.com/@King_Mobland")
        self.assertEqual(destination("live"),"https://www.tiktok.com/live")
        self.assertEqual(destination("qr"),"https://www.tiktok.com/login/qrcode")
        self.assertEqual(destination("login"),"https://www.tiktok.com/login")
        self.assertEqual(android_command("qr"),"StartAndroidActivity(com.phlox.tvwebbrowser,android.intent.action.VIEW,,https://www.tiktok.com/login/qrcode)")
        self.assertEqual(android_command("home"),"StartAndroidActivity(com.phlox.tvwebbrowser,android.intent.action.VIEW,,https://www.tiktok.com/)")
        self.assertEqual(store_command(),"StartAndroidActivity(com.android.vending)")
        self.assertEqual(android_command("home",package="invalid.package"),"")
        self.assertTrue(android_command("qr",explicit=True).endswith(TV_BRO_ACTIVITY+")"))
        self.assertEqual(len(android_command("qr",explicit=True).removeprefix("StartAndroidActivity(").removesuffix(")").split(",")),9)
    def test_home_swap(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"Home.xml";new_home(p);root=parse(p).getroot()
            items=root.findall(".//control[@id='9000']/content/item")
            self.assertEqual(len(items),11)
            self.assertEqual([x.findtext("label") for x in items][-3:],["XXX","Games","VPN"])
            self.assertEqual(items[-3].findtext("onclick"),"RunScript(script.mobland.setup,xxx)")
            self.assertEqual(items[-2].findtext("onclick"),"RunScript(script.mobland.setup,games)")
            for id,key in (("9300","pictures"),("9301","videos")):
                el=root.find(".//control[@id='"+id+"']")
                self.assertEqual(el.findtext("onclick"),"RunScript(script.mobland.setup,launch,"+key+")")
            for k in ("pictures","videos"):
                self.assertIn(k,SECTIONS);self.assertNotIn(k,HOME_TILES)
                self.assertEqual(routes({k:{"url":"plugin://plugin.video.example/"}},lambda _:True)[k]["path"],"plugin://plugin.video.example/")
    class D:
        def __init__(self,picks):self.picks=iter(picks);self.messages=[]
        def select(self,*args):return next(self.picks)
        def input(self,*args):return "@king.test"
        def ok(self,*args):self.messages.append(args)
    def test_detect_only_known_apps(self):
        self.assertEqual(installed_packages(lambda uri: ([],[TV_BRO,PLAY_STORE,"com.example.private"])),{TV_BRO,PLAY_STORE})
        self.assertEqual(installed_packages(lambda uri:([],["com.example.private"])),set())
        self.assertIsNone(installed_packages(lambda uri:([],[])))
    def test_menu_first_run_and_profile(self):
        data={};calls=[]
        load=lambda name,default:data.get(name,default)
        save=lambda name,value:data.update({name:value.copy()})
        no_browser=lambda uri:([],[PLAY_STORE,"com.example.other"])
        menu(self.D([0,0]),True,calls.append,load,save,no_browser)
        self.assertEqual(calls,[store_command()]);self.assertEqual(data,{})
        browser=lambda uri:([],[PLAY_STORE,TV_BRO])
        menu(self.D([4,3,0]),True,calls.append,load,save,browser)
        self.assertEqual(calls[-1],android_command("profile","king.test",explicit=True))
        self.assertEqual(data["tiktok.json"],{"handle":"king.test","browser_package":TV_BRO})
        menu(self.D([2]),True,calls.append,load,save,browser)
        self.assertEqual(calls[-1],android_command("live",explicit=True))
        menu(self.D([0]),True,calls.append,load,save,browser)
        self.assertEqual(calls[-1],android_command("qr",explicit=True))
        menu(self.D([8,1]),True,calls.append,load,save,browser)
        self.assertEqual(calls[-1],android_command("login",explicit=True))
        self.assertEqual(data["tiktok.json"],{"handle":"king.test","browser_package":TV_BRO})
    def test_stale_browser_and_repair(self):
        data={"tiktok.json":{"handle":"king.test","browser_confirmed":True,"browser_package":TV_BRO}};calls=[]
        load=lambda name,default:data.get(name,default)
        save=lambda name,value:data.update({name:value.copy()})
        other="com.tcl.browser";browse=lambda uri:([],[other,PLAY_STORE])
        menu(self.D([1,0]),True,calls.append,load,save,browse)
        self.assertEqual(calls[-1],android_command("home",package=other))
        self.assertEqual(data["tiktok.json"]["browser_package"],other)
        self.assertNotIn("browser_confirmed",data["tiktok.json"])
        menu(self.D([5,1]),True,calls.append,load,save,browse)
        self.assertEqual(calls[-1],launch_command(other))
        self.assertEqual(data["tiktok.json"]["launch_mode"],"manual")
        menu(self.D([0]),True,calls.append,load,save,browse)
        self.assertEqual(calls[-1],launch_command(other))
        menu(self.D([5,2,-1]),True,calls.append,load,save,browse)
        self.assertEqual(data["tiktok.json"]["launch_mode"],"direct")
    def test_mobile_app_is_not_assumed_installed(self):
        data={};calls=[];load=lambda name,default:data.get(name,default);save=lambda name,value:data.update({name:value.copy()})
        menu(self.D([6,-1]),True,calls.append,load,save,lambda uri:([],[PLAY_STORE]))
        self.assertEqual(calls,[])
        menu(self.D([6]),True,calls.append,load,save,lambda uri:([],[TIKTOK_APP]))
        self.assertEqual(calls,[launch_command(TIKTOK_APP)])

if __name__=="__main__":unittest.main()
