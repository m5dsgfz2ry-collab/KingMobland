import json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"source/script.mobland.setup"))
from private_hub import *
from skin_builder import new_home,parse
class Dialog:
    def __init__(self,picks=(),inputs=()):
        self.picks=iter(picks);self.inputs=iter(inputs);self.messages=[];self.options=[]
    def ok(self,*args):self.messages.append(args)
    def select(self,title,options):self.options.append(options);return next(self.picks)
    def input(self,*args):return next(self.inputs)
    def yesno(self,*args):return True
from section_shortcut import open_video_shortcut
from skin_builder import SECTIONS
from widgets import routes
class Private(unittest.TestCase):
    def test_unlocked_migration_keeps_bookmarks_and_removes_pin(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);saved=[{"label":"Example","url":"https://example.org/"}]
            self.assertEqual(read_state(p),{"bookmarks":[]})
            (p/FILE).write_text(json.dumps({"bookmarks":saved,"salt":"old","pin_hash":"old","failed":4,"locked_until":9999999999}))
            self.assertEqual(read_state(p),{"bookmarks":saved})
            self.assertEqual(json.loads((p/FILE).read_text()),{"bookmarks":saved})
            (p/FILE).write_text("broken")
            with self.assertRaises(ValueError):read_state(p)
            self.assertEqual((p/FILE).read_text(),"broken")
    def test_bookmarks_and_assignment_without_pin(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);calls=[];assignment={}
            def label():return assignment.get("name","")
            def assign():assignment["name"]="Example add-on";calls.append("assign")
            def open_assigned():calls.append("open");return True
            def run(picks,inputs=()):
                d=Dialog(picks,inputs)
                menu(d,p,lambda:"",calls.append,calls.append,label,assign,open_assigned,lambda:calls.append("widget"))
                return d
            d=run([1,0])
            self.assertEqual(calls,["assign","open"])
            self.assertIn("Example add-on",d.options[-1][0])
            self.assertTrue(all("PIN" not in item for options in d.options for item in options))
            run([4,8],["https://example.org/","Example"])
            self.assertEqual(read_state(p)["bookmarks"],[{"label":"Example","url":"https://example.org/"}])
            run([3,0]);self.assertEqual(calls[-1],"https://example.org/")
            run([5,0,8]);self.assertEqual(read_state(p)["bookmarks"],[])
    def test_open_assigned_plugin(self):
        d=Dialog();calls=[]
        route={"label":"Example","url":"plugin://plugin.video.example/"}
        rpc=lambda method,params:calls.append((method,params))
        self.assertFalse(open_video_shortcut(d,route,lambda _:{},rpc))
        self.assertFalse(open_video_shortcut(d,{"url":"https://example.org/"},lambda _:{"enabled":True},rpc))
        self.assertEqual(calls,[])
        self.assertTrue(open_video_shortcut(d,route,lambda _:{"enabled":True,"installed":True},rpc))
        self.assertEqual(calls,[("GUI.ActivateWindow",{"window":"videos","parameters":[route["url"],"return"]})])
        self.assertIn("xxx",SECTIONS)
        self.assertEqual(routes({"xxx":route},lambda _:True)["xxx"]["path"],route["url"])
    def test_video_and_url_safety(self):
        for v in ("http://example.org","plugin://a","javascript:alert(1)","https://user:pass@example.org","https://example.org:444","https://example.org/\nfoo","https://example.org,command()"):
            self.assertFalse(valid_url(v),v)
        self.assertTrue(valid_url("https://example.org/path?q=(x),y"))
        calls=[]
        open_user_bookmark(Dialog([0]),"https://example.org/path?q=(x),y",True,calls.append,lambda _: ([],["com.phlox.tvwebbrowser"]))
        self.assertEqual(calls,["StartAndroidActivity(com.phlox.tvwebbrowser,android.intent.action.VIEW,,https://example.org/path?q=%28x%29%2Cy)"])
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"own.mp4";p.touch();self.assertTrue(own_video(str(p)))
            self.assertFalse(own_video(str(p.parent)));self.assertFalse(own_video("https://example.org/a.mp4"))
            self.assertFalse(own_video("plugin://foo/a.mp4"))
    def test_home_xxx_widget(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"Home.xml";new_home(p)
            root=parse(p).getroot();tiles=root.findall(".//control[@id='9000']/content/item")
            item=next(i for i in tiles if i.findtext("label")=="XXX")
            self.assertEqual(item.findtext("onclick"),"RunScript(script.mobland.setup,xxx)")
            self.assertIn("Mobland.Widget.xxx.path",item.findtext("property[@name='widget']"))
            self.assertFalse(any(i.findtext("label")=="Phone" for i in tiles))
            self.assertNotIn("PIN required",p.read_text())
            for layout in root.findall(".//control[@id='9200']/itemlayout")+root.findall(".//control[@id='9200']/focusedlayout"):
                thumbs=[c for c in layout.findall("control") if c.findtext("texture")=="$INFO[ListItem.Art(thumb)]"]
                self.assertTrue(thumbs)
                self.assertIn("!String.IsEqual",thumbs[0].findtext("visible"))

if __name__=="__main__":unittest.main()
