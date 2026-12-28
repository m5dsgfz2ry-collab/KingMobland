import sys,random,tempfile,unittest,types
from collections import deque
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];SRC=ROOT/"source/script.mobland.setup"
sys.path.insert(0,str(SRC))
from retro_games import GAMES,DIRS,N,step,CrownQuest,CrystalCircuit,CrownCode,NeonCourier,RoyalLanterns
from skin_builder import new_home,parse

class Retro(unittest.TestCase):
    def test_all_games_and_art(self):
        self.assertEqual(len(GAMES),12)
        for name,cls in GAMES.items():
            self.assertTrue((SRC/"resources/retro"/("cover-"+name+".png")).is_file())
            for seed in range(10):
                r=random.Random(seed);g=cls(r)
                for _ in range(150):
                    b=g.board()
                    self.assertEqual(len(b),N)
                    self.assertTrue(all(len(row)==N for row in b))
                    for row in b:
                        for sprite in row:self.assertTrue((SRC/"resources/retro"/(sprite+".png")).is_file(),sprite)
                    if g.done:break
                    g.update(r.choice(["up","down","left","right","ok"]))
                self.assertGreaterEqual(g.score,0)
    def test_quest_solvable(self):
        def go_to(g,dest):
            work=deque([(g.p,[])]);seen={g.p}
            while work:
                p,actions=work.popleft()
                if p==dest:
                    for a in actions:g.update(a)
                    return
                for a in DIRS:
                    q=step(p,a)
                    if q not in seen and q not in g.walls:seen.add(q);work.append((q,actions+[a]))
            self.fail("unreachable gem")
        for seed in range(5):
            g=CrownQuest(random.Random(seed))
            for p in list(g.gems):go_to(g,p)
            go_to(g,g.end);self.assertTrue(g.done and g.won)
    def test_memory_sequence_can_win(self):
        g=RoyalLanterns(random.Random(5))
        while not g.done:
            g.update("ok")
            for direction in g.seq[:]:g.update(direction)
        self.assertTrue(g.won)
    def test_switch_can_win(self):
        g=CrystalCircuit(random.Random(1));g.lit=set();g.toggle(g.p);g.update("ok");self.assertTrue(g.won)
    def test_code_can_win(self):
        g=CrownCode(random.Random(0));g.guess=g.secret[:];g.update("ok");self.assertTrue(g.won)
    def test_courier_can_win(self):
        def path_to(g,d):
            while g.p!=d:
                a="right" if g.p[0]<d[0] else "left" if g.p[0]>d[0] else "down" if g.p[1]<d[1] else "up"
                g.update(a)
        for seed in range(30):
            g=NeonCourier(random.Random(seed))
            while not g.done:
                path_to(g,g.pickup);path_to(g,g.depot)
            self.assertTrue(g.won)
    def test_home_action(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"Home.xml";new_home(p);root=parse(p).getroot();control=next(x for x in root.findall(".//control[@id='9000']/content/item") if x.findtext("label")=="Games")
            self.assertEqual(control.findtext("onclick"),"RunScript(script.mobland.setup,games)")
            self.assertIn("ActivateWindow(Games)",[x.text for x in control.findall("onclick")])
    def test_hub_scores_and_catalog(self):
        sys.modules.setdefault("xbmc",types.SimpleNamespace())
        sys.modules.setdefault("xbmcgui",types.SimpleNamespace(WindowDialog=object))
        from retro_hub import read_scores,save_score,STANDALONE,EMULATORS,install_client
        self.assertEqual(len(STANDALONE),3);self.assertEqual(len(EMULATORS),8)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);other=p/"sections.json";other.write_text("preserve")
            save_score(p,"CrownQuest",200);save_score(p,"CrownQuest",50)
            self.assertEqual(read_scores(p),{"CrownQuest":200});self.assertEqual(other.read_text(),"preserve")
        calls=[];state={};d=types.SimpleNamespace(yesno=lambda *x:True,ok=lambda *x:None)
        def builtin(cmd,wait):
            calls.append(cmd);state.update(enabled=True,installed=True)
        self.assertTrue(install_client(d,"game.libretro.2048",lambda _:state,builtin,"2048"))
        self.assertEqual(calls,["InstallAddon(game.libretro.2048)"])

if __name__=="__main__":unittest.main()
