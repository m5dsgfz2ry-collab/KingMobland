import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];SRC=ROOT/"source/script.mobland.setup"
sys.path.insert(0,str(SRC))
from tiktok_hub import normalise_handle,destination,android_command,store_command,menu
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
        self.assertIn("market://details?id=com.phlox.tvwebbrowser",store_command())
    def test_home_swap(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"Home.xml";new_home(p);root=parse(p).getroot()
            items=root.findall(".//control[@id='9000']/content/item")
            self.assertEqual(len(items),10)
            self.assertEqual([x.findtext("label") for x in items][-2:],["TikTok","Games"])
            self.assertEqual(items[-2].findtext("onclick"),"RunScript(script.mobland.setup,tiktok)")
            self.assertEqual(items[-1].findtext("onclick"),"RunScript(script.mobland.setup,games)")
            for id,key in (("9300","pictures"),("9301","videos")):
                el=root.find(".//control[@id='"+id+"']")
                self.assertEqual(el.findtext("onclick"),"RunScript(script.mobland.setup,launch,"+key+")")
            for k in ("pictures","videos"):
                self.assertIn(k,SECTIONS);self.assertNotIn(k,HOME_TILES)
                self.assertEqual(routes({k:{"url":"plugin://plugin.video.example/"}},lambda _:True)[k]["path"],"plugin://plugin.video.example/")
    def test_menu_first_run_and_profile(self):
        class D:
            def __init__(self,picks):self.picks=iter(picks)
            def select(self,*args):return next(self.picks)
            def input(self,*args):return "@king.test"
            def ok(self,*args):pass
        data={};calls=[]
        load=lambda name,default:data.get(name,default)
        save=lambda name,value:data.update({name:value.copy()})
        menu(D([0,1]),True,calls.append,load,save)
        self.assertEqual(calls,[store_command()]);self.assertEqual(data,{})
        menu(D([4,3,0]),True,calls.append,load,save)
        self.assertEqual(calls[-1],android_command("profile","king.test"))
        self.assertEqual(data["tiktok.json"],{"handle":"king.test","browser_confirmed":True})
        menu(D([2]),True,calls.append,load,save)
        self.assertEqual(calls[-1],android_command("live"))
        self.assertEqual(list(data),["tiktok.json"])
        # QR login must always use TikTok's HTTPS login endpoint, not a
        # Mobland-generated credential, cookie or session token.
        menu(D([0]),True,calls.append,load,save)
        self.assertEqual(calls[-1],android_command("qr"))
        menu(D([7,1]),True,calls.append,load,save)
        self.assertEqual(calls[-1],android_command("login"))
        self.assertEqual(data["tiktok.json"],{"handle":"king.test","browser_confirmed":True})

if __name__=="__main__":unittest.main()
