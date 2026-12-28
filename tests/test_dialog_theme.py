import sys,tempfile,unittest
from pathlib import Path
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"source"/"script.mobland.setup"))
from skin_builder import SKIN_ID, MARKER, patch_fonts, parse
from dialog_theme import patch_dialog, FRAME, PANEL, THEME_MARKER, apply_existing

SHARED='<includes><include name="DialogBackgroundCommons"><control type="group"><width>$PARAM[width]</width><height>$PARAM[height]</height><control type="image"><texture>mobland/dialog.png</texture></control><control type="label" id="$PARAM[header_id]"><font>font32_title</font></control><control type="button" id="42"><onclick>noop</onclick></control></control></include></includes>'
FONT='<fonts><fontset id="Default"><font><name>font25_title</name><filename>MoblandSansBold.ttf</filename><size>25</size></font><font><name>font13</name><filename>MoblandSans.ttf</filename><size>30</size></font></fontset><fontset id="Arial"><font><name>font13</name><filename>arial.ttf</filename><size>27</size></font></fontset></fonts>'
CONTEXT='<window><controls><control type="image" id="999"><height>780</height><width>450</width><texture>mobland/dialog.png</texture></control><control type="grouplist" id="996"/></controls></window>'

class DialogTheme(unittest.TestCase):
    def test_shared(self):
        root=ET.fromstring(SHARED)
        self.assertTrue(patch_dialog(root,"Includes.xml"))
        frame=next(c for c in root.iter("control") if c.findtext("texture")==FRAME)
        a=frame.find("animation")
        self.assertEqual(a.get("pulse"),"true")
        self.assertEqual(a.get("time"),"1100")
        self.assertIn("MoblandStaticGold",a.get("condition"))
        self.assertEqual(frame.find("texture").get("border"),"24")
        self.assertEqual(root.find(".//control[@id='42']/onclick").text,"noop")
        self.assertEqual(root.find(".//control[@id='$PARAM[header_id]']/font").text,"fontMoblandDialogTitle")
        self.assertFalse(patch_dialog(root,"Includes.xml"))
    def test_dynamic_context(self):
        root=ET.fromstring(CONTEXT)
        self.assertTrue(patch_dialog(root,"DialogContextMenu.xml"))
        c=root.find(".//control[@id='999']")
        self.assertEqual(c.findtext("texture"),PANEL)
        self.assertEqual(c.find("animation").get("effect"),"fadediffuse")
        self.assertFalse(patch_dialog(root,"DialogContextMenu.xml"))
    def test_idle_migration(self):
        with tempfile.TemporaryDirectory() as t:
            addons=Path(t)
            skin=addons/SKIN_ID
            xml=skin/"xml";xml.mkdir(parents=True)
            (skin/MARKER).write_text("Mobland Media Center 1.9.0")
            (skin/"addon.xml").write_text('<addon id="skin.mobland.media"/>')
            (xml/"Includes.xml").write_text(SHARED)
            (xml/"Font.xml").write_text(FONT)
            (xml/"DialogContextMenu.xml").write_text(CONTEXT)
            (xml/"Home.xml").write_text('<window><controls/></window>')
            home=(xml/"Home.xml").read_bytes()
            self.assertEqual(apply_existing(addons,ROOT/"source"/"script.mobland.setup"/"resources"),"updated")
            self.assertTrue((skin/THEME_MARKER).is_file())
            self.assertEqual((xml/"Home.xml").read_bytes(),home)
            self.assertEqual((skin/"mobland-dialog-theme-backup-1.10.0"/"xml"/"Includes.xml").read_text(),SHARED)
            self.assertTrue((skin/"media/mobland/dialog-gold-frame.png").is_file())
            font=parse(xml/"Font.xml").getroot()
            self.assertEqual(font.find(".//fontset[@id='Default']/font[name='font25_title']/filename").text,"MoblandRoyal.ttf")
            self.assertEqual(font.find(".//fontset[@id='Arial']/font[name='fontMoblandDialogTitle']/filename").text,"MoblandRoyal.ttf")
            self.assertEqual(apply_existing(addons,ROOT/"source"/"script.mobland.setup"/"resources"),"current")
    def test_ignore_unrelated_skin(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/SKIN_ID;p.mkdir()
            self.assertEqual(apply_existing(Path(t),ROOT/"source"/"script.mobland.setup"/"resources"),"modified")

if __name__=="__main__":unittest.main()

