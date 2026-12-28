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
def pins(*values):
    it=iter(values);return lambda _:next(it)
class Private(unittest.TestCase):
    def test_first_use_hash_and_lock(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);d=Dialog()
            self.assertIsNone(unlock(d,p,pins("123456","123457")))
            self.assertFalse((p/FILE).exists())
            self.assertIsNotNone(unlock(d,p,pins("123456","123456")))
            raw=(p/FILE).read_text();self.assertNotIn("123456",raw)
            self.assertIsNone(unlock(d,p,pins("123457")))
            self.assertIsNotNone(unlock(d,p,pins("123456")))
            self.assertIsNone(unlock(d,p,pins("")))
    def test_throttle_and_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);d=Dialog()
            unlock(d,p,pins("654321","654321"),now=lambda:100)
            for i in range(MAX_ATTEMPTS):
                self.assertIsNone(unlock(d,p,pins("000000"),now=lambda:100))
            self.assertIsNone(unlock(d,p,pins(),now=lambda:101))
            self.assertIsNotNone(unlock(d,p,pins("654321"),now=lambda:161))
            (p/FILE).write_text("broken")
            self.assertIsNone(unlock(d,p,pins()))
    def test_bookmarks_require_pin_and_are_locally_managed(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);calls=[]
            menu(Dialog([2,6],["https://example.org/","Example"]),p,pins("123456","123456"),lambda:"",calls.append,calls.append)
            self.assertEqual(read_state(p)["bookmarks"],[{"label":"Example","url":"https://example.org/"}])
            menu(Dialog(),p,pins("111111"),lambda:"",calls.append,calls.append)
            self.assertEqual(calls,[])
            menu(Dialog([1,0]),p,pins("123456"),lambda:"",calls.append,calls.append)
            self.assertEqual(calls,["https://example.org/"])
            menu(Dialog([3,0,6]),p,pins("123456"),lambda:"",calls.append,calls.append)
            self.assertEqual(read_state(p)["bookmarks"],[])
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
    def test_home_no_private_widget(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"Home.xml";new_home(p)
            root=parse(p).getroot();tiles=root.findall(".//control[@id='9000']/content/item")
            item=next(i for i in tiles if i.findtext("label")=="XXX")
            self.assertEqual(item.findtext("onclick"),"RunScript(script.mobland.setup,xxx)")
            self.assertIsNone(item.find("property[@name='widget']"))
            self.assertFalse(any(i.findtext("label")=="Phone" for i in tiles))
if __name__=="__main__":unittest.main()
