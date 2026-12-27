import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"source"/"script.mobland.setup"))
from debrid_hub import classify, RESOLVER
from debrid_watch import scan, set_enabled, enabled, STATE

def item(ident, deps=(), on=True, path=""):
    return {"addonid":ident,"name":ident,"enabled":on,"installed":True,
            "path":path,"dependencies":[{"addonid":d} for d in deps]}

class Discovery(unittest.TestCase):
    def test_scan(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            own=p/"plugin.video.own"
            (own/"resources").mkdir(parents=True)
            (own/"addon.xml").write_text("<addon/>")
            (own/"resources"/"settings.xml").write_text('<settings><setting id="real_debrid"/></settings>')
            rows=[item(RESOLVER), item("script.module.middle",[RESOLVER])]
            notices=[]
            rpc=lambda method, params: {"addons":rows}
            self.assertEqual(scan(p,rpc,str,notices.append),"baseline")
            self.assertFalse(notices)
            rows += [item("plugin.video.shared",["script.module.middle"]),item("plugin.video.own",path=str(own)),item("plugin.video.other"),item("plugin.video.disabled",[RESOLVER],False)]
            self.assertEqual(scan(p,rpc,str,notices.append),"notified")
            self.assertIn("1 shared-resolver",notices[0]);self.assertIn("1 possible own-account",notices[0])
            self.assertEqual(scan(p,rpc,str,notices.append),"current")
            self.assertEqual(len(notices),1)
            self.assertNotIn("plugin.video.other",(p/STATE).read_text())
            set_enabled(p,False)
            self.assertFalse(enabled(p))
            self.assertEqual(scan(p,rpc,str,notices.append),"disabled")
            set_enabled(p,True)
            self.assertEqual(scan(p,rpc,str,notices.append),"baseline")
            self.assertEqual(len(notices),1)
    def test_failed_catalogue_no_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                scan(tmp,lambda *args:None,str,lambda msg:None)
            self.assertFalse((Path(tmp)/STATE).exists())
    def test_no_profile_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"userdata"/"addon_data"/"plugin.video.fake"
            (p/"resources").mkdir(parents=True)
            (p/"addon.xml").write_text("<addon/>")
            (p/"resources"/"settings.xml").write_text('<settings><setting id="real_debrid_token"/></settings>')
            row=classify({"plugin.video.fake":item("plugin.video.fake",path=str(p))},str)[0]
            self.assertFalse(row["own"])

if __name__=="__main__":
    unittest.main()
