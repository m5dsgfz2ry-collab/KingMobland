import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"source/script.mobland.setup"))
from phone_hub import CAST_TV,AIRSCREEN,PLAY_STORE,ANDROID_APPS,installed_packages,launch_command,menu
class Dialog:
    def __init__(self,picks):self.picks=iter(picks);self.messages=[];self.options=[]
    def select(self,title,options):self.options.append(options);return next(self.picks)
    def ok(self,*args):self.messages.append(args)
class Phone(unittest.TestCase):
    def test_detect_only_known_packages(self):
        self.assertEqual(installed_packages(lambda _: ([],[CAST_TV,AIRSCREEN,PLAY_STORE,"private.app"])),{CAST_TV,AIRSCREEN,PLAY_STORE})
        self.assertEqual(installed_packages(lambda _: ([],["other.app"])),set())
        self.assertIsNone(installed_packages(lambda _: ([],[])))
        self.assertEqual(launch_command("evil,command"),"")
    def test_launch_receivers_normally(self):
        for index,package in ((0,CAST_TV),(1,AIRSCREEN)):
            calls=[];d=Dialog([index])
            menu(d,True,calls.append,lambda _: ([],[package]))
            self.assertEqual(calls,["StartAndroidActivity("+package+")"])
            self.assertTrue(all("TikTok" not in s for opts in d.options for s in opts))
    def test_missing_receiver_prompts_store(self):
        calls=[];d=Dialog([0,0])
        menu(d,True,calls.append,lambda _: ([],[PLAY_STORE]))
        self.assertEqual(calls,[launch_command(PLAY_STORE)])
        self.assertIn("AirDroid Cast TV",d.messages[0][1])
    def test_unknown_apps_explicit_confirmation(self):
        calls=[];d=Dialog([0,0])
        menu(d,True,calls.append,lambda _: ([],[]))
        self.assertEqual(calls,[launch_command(CAST_TV)])
        self.assertIn("already installed",d.options[1][0])
        calls=[];menu(Dialog([0,1]),True,calls.append,lambda _: ([],[]))
        self.assertEqual(calls,["ActivateWindow(Programs,"+ANDROID_APPS+",return)"])
    def test_help_and_non_android(self):
        calls=[];d=Dialog([2,3,5,-1])
        menu(d,True,calls.append,lambda _: ([],[CAST_TV]))
        self.assertEqual(calls,[])
        self.assertIn("Start Broadcast",d.messages[0][1])
        self.assertIn("Screen Mirroring",d.messages[1][1])
        self.assertIn("black screen",d.messages[2][1])
        d=Dialog([]);menu(d,False,calls.append)
        self.assertEqual(calls,[]);self.assertIn("Android TV",d.messages[0][1])
if __name__=="__main__":unittest.main()
