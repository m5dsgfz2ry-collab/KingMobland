"""Original, silent, D-pad/OK playable arcade-style games. No external assets.

Each game has independent local state. Pure game rules deliberately depend
only on Python's standard library, so there are no native binaries to install.
"""
import random
from collections import deque
N=8
DIRS={"left":(-1,0),"right":(1,0),"up":(0,-1),"down":(0,1)}
CELLS=[(x,y) for y in range(N) for x in range(N)]
def step(p,a):
    dx,dy=DIRS.get(a,(0,0));return (max(0,min(N-1,p[0]+dx)),max(0,min(N-1,p[1]+dy)))
def dist(a,b):return abs(a[0]-b[0])+abs(a[1]-b[1])
def grid():return [["empty"]*N for _ in range(N)]
def draw(b,p,t):b[p[1]][p[0]]=t

class Game:
    title="Game";instructions="";hint="";symbol="player"
    def __init__(self,rng=None):
        self.rng=rng or random.Random();self.score=0;self.done=False;self.won=False
        self.message="";self.p=(0,0)
    def finish(self,won,msg):
        self.done=True;self.won=won;self.message=msg
    def choose(self,exclude=()):
        return self.rng.choice([p for p in CELLS if p not in exclude])
    def board(self):return grid()
    def action(self,a):pass
    def update(self,a):
        if not self.done:self.action(a)

class CrownQuest(Game):
    title="Crown Quest";instructions="Find all five gems, then reach the gold exit. Arrows move.";symbol="gem"
    def __init__(self,rng=None):
        super().__init__(rng);self.p=(0,0);self.end=(7,7)
        # Connected maze: open every odd row and odd column, then place
        # a random opening on each remaining even row.
        self.walls={(x,y) for x,y in CELLS if x%2==1 and y%2==0}
        self.gems=set(self.rng.sample([p for p in CELLS if p not in self.walls|{self.p,self.end}],5))
    def action(self,a):
        if a not in DIRS:return
        q=step(self.p,a)
        if q in self.walls:return
        self.p=q
        if q in self.gems:self.gems.remove(q);self.score+=100
        if q==self.end and not self.gems:self.finish(True,"Crown recovered!")
    def board(self):
        b=grid()
        for p in self.walls:draw(b,p,"wall")
        for p in self.gems:draw(b,p,"gem")
        draw(b,self.end,"exit" if not self.gems else "locked");draw(b,self.p,"player")
        self.hint="Gems remaining: "+str(len(self.gems))
        return b

class RoyalRally(Game):
    title="Royal Rally";instructions="Steer left or right. Each move or OK drives forward. Avoid traffic for 30 turns.";symbol="car"
    def __init__(self,rng=None):
        super().__init__(rng);self.p=(3,7);self.traffic={(1,2),(5,4)};self.turns=0
    def action(self,a):
        if a not in ("left","right","ok","up"):return
        if a in ("left","right"):self.p=step(self.p,a)
        self.traffic={(x,y+1) for x,y in self.traffic if y<7}
        if self.p in self.traffic:self.finish(False,"Collision!");return
        self.turns+=1;self.score+=10
        if self.turns>=30:self.finish(True,"Finish line!")
        if self.turns%2==0:
            for x in self.rng.sample(range(N),2 if self.turns>14 else 1):self.traffic.add((x,0))
    def board(self):
        b=grid()
        for p in self.traffic:draw(b,p,"hazard")
        draw(b,self.p,"car");self.hint="Distance: %d / 30"%self.turns;return b

class MeteorPatrol(Game):
    title="Meteor Patrol";instructions="Left/right move your ship. OK fires up its column. Survive 26 turns.";symbol="ship"
    def __init__(self,rng=None):
        super().__init__(rng);self.p=(3,7);self.rocks={(1,1),(3,3),(6,0)};self.turns=0;self.shields=3
    def action(self,a):
        if a not in ("left","right","ok","up"):return
        if a in ("left","right"):self.p=step(self.p,a)
        if a=="ok":
            hits=[p for p in self.rocks if p[0]==self.p[0]]
            if hits:self.rocks.remove(max(hits,key=lambda p:p[1]));self.score+=50
        self.rocks={(x,y+1) for x,y in self.rocks if y<7}
        if self.p in self.rocks:self.rocks.remove(self.p);self.shields-=1
        self.turns+=1
        if self.shields<=0:self.finish(False,"Shields depleted")
        elif self.turns>=26:self.score+=100;self.finish(True,"Sector secured!")
        elif self.turns%2==0:self.rocks.add((self.rng.randrange(N),0))
    def board(self):
        b=grid()
        for p in self.rocks:draw(b,p,"meteor")
        draw(b,self.p,"ship");self.hint="Shields: %d  |  Wave: %d / 26"%(self.shields,self.turns);return b

class VaultMemory(Game):
    title="Vault Memory";instructions="Arrows select a tile. OK reveals it. Find all eight matching pairs.";symbol="card"
    def __init__(self,rng=None):
        super().__init__(rng);self.p=(2,2);self.pos=[(x,y) for y in range(2,6) for x in range(2,6)]
        values=list(range(8))*2;self.rng.shuffle(values);self.cards=dict(zip(self.pos,values))
        self.matched=set();self.revealed=[];self.tries=0
    def action(self,a):
        if len(self.revealed)==2:self.revealed=[]
        if a in DIRS:
            q=step(self.p,a)
            if q in self.cards:self.p=q
        elif a=="ok" and self.p not in self.matched and self.p not in self.revealed:
            self.revealed.append(self.p)
            if len(self.revealed)==2:
                self.tries+=1;a,b=self.revealed
                if self.cards[a]==self.cards[b]:
                    self.matched.update(self.revealed);self.revealed=[];self.score+=100
                    if len(self.matched)==16:self.finish(True,"Vault unlocked!")
    def board(self):
        b=grid()
        for p in self.pos:
            t="color"+str(self.cards[p]) if p in self.matched or p in self.revealed else "card"
            draw(b,p,t+"_sel" if p==self.p else t)
        self.hint="Pairs: %d / 8  |  Attempts: %d"%(len(self.matched)//2,self.tries);return b

class CrystalCircuit(Game):
    title="Crystal Circuit";instructions="Move the cursor. OK switches that crystal and its four neighbours. Turn every crystal off.";symbol="crystal"
    def __init__(self,rng=None):
        super().__init__(rng);self.p=(2,2);self.area={(x,y) for x in range(2,6) for y in range(2,6)}
        self.lit=set();self.moves=0
        for p in self.rng.sample(sorted(self.area),6):self.toggle(p)
        if not self.lit:self.toggle(self.p)
    def toggle(self,p):
        for q in self.area:
            if dist(p,q)<=1:
                if q in self.lit:self.lit.remove(q)
                else:self.lit.add(q)
    def action(self,a):
        if a in DIRS:
            q=step(self.p,a)
            if q in self.area:self.p=q
        elif a=="ok":
            self.toggle(self.p);self.moves+=1;self.score=max(0,500-10*self.moves)
            if not self.lit:self.finish(True,"Circuit complete!")
    def board(self):
        b=grid()
        for p in self.area:
            t="crystal" if p in self.lit else "dim"
            draw(b,p,t+"_sel" if p==self.p else t)
        self.hint="Lit: %d  |  Moves: %d"%(len(self.lit),self.moves);return b

class LostRelics(Game):
    title="Lost Relics";instructions="Your scanner reports distance to the closest hidden relic. Arrows move. OK digs. Find 4 within 12 digs.";symbol="relic"
    def __init__(self,rng=None):
        super().__init__(rng);self.p=(3,3);self.relics=set(self.rng.sample([p for p in CELLS if p!=self.p],4));self.dug=set();self.digs=12
    def action(self,a):
        if a in DIRS:self.p=step(self.p,a)
        elif a=="ok" and self.p not in self.dug:
            self.dug.add(self.p);self.digs-=1
            if self.p in self.relics:self.relics.remove(self.p);self.score+=100
            if not self.relics:self.finish(True,"All relics found!")
            elif not self.digs:self.finish(False,"Dig budget exhausted")
    def board(self):
        b=grid()
        for p in self.dug:draw(b,p,"dim")
        draw(b,self.p,"player")
        d=min((dist(self.p,p) for p in self.relics),default=0)
        self.hint="Scanner distance: %d  |  Digs: %d | Remaining: %d"%(d,self.digs,len(self.relics));return b

class NeonCourier(Game):
    title="Neon Courier";instructions="Collect the blue parcel and deliver it to the gold depot. Make four deliveries with 65 movement steps.";symbol="parcel"
    def __init__(self,rng=None):
        super().__init__(rng);self.p=(0,0);self.fuel=65;self.deliveries=0;self.carry=False;self.new_order()
    def new_order(self):
        self.pickup=self.rng.choice([q for q in CELLS if 0<dist(self.p,q)<=7]);self.depot=self.rng.choice([q for q in CELLS if 0<dist(self.pickup,q)<=7 and q!=self.p])
    def action(self,a):
        if a not in DIRS:return
        q=step(self.p,a)
        if q==self.p:return
        self.p=q;self.fuel-=1
        if not self.carry and q==self.pickup:self.carry=True
        if self.carry and q==self.depot:
            self.deliveries+=1;self.score+=100;self.carry=False
            if self.deliveries==4:self.finish(True,"All deliveries made!")
            else:self.new_order()
        if self.fuel==0 and not self.done:self.finish(False,"Out of energy")
    def board(self):
        b=grid()
        if not self.carry:draw(b,self.pickup,"parcel")
        draw(b,self.depot,"exit");draw(b,self.p,"car")
        self.hint="Energy: %d  |  Deliveries: %d / 4 | %s"%(self.fuel,self.deliveries,"Carrying parcel" if self.carry else "Find parcel");return b

class GoldCoastFishing(Game):
    title="Gold Coast Fishing";instructions="Move to a fish or next to it and press OK to cast. Fish scatter after every cast. Catch 6 in 16 casts.";symbol="fish"
    def __init__(self,rng=None):
        super().__init__(rng);self.p=(3,3);self.catches=0;self.casts=16;self.fish=set(self.rng.sample(CELLS,4))
    def action(self,a):
        if a in DIRS:self.p=step(self.p,a)
        elif a=="ok":
            self.casts-=1
            if any(dist(self.p,q)<=1 for q in self.fish):self.catches+=1;self.score+=60
            if self.catches>=6:self.finish(True,"Full fishing basket!")
            elif self.casts<=0:self.finish(False,"No casts left")
            else:self.fish=set(self.rng.sample(CELLS,4))
    def board(self):
        b=grid()
        for p in self.fish:draw(b,p,"fish")
        draw(b,self.p,"boat");self.hint="Catches: %d / 6  |  Casts: %d"%(self.catches,self.casts);return b

class OrbitRescue(Game):
    title="Orbit Rescue";instructions="Rescue three stranded pilots and return to base. Avoid marked asteroid cells. Arrows move. Fuel is limited.";symbol="pilot"
    def __init__(self,rng=None):
        super().__init__(rng);self.p=(0,0);self.base=self.p;self.fuel=55
        self.obstacles=set(self.rng.sample([(3,y) for y in range(1,7)]+[(5,y) for y in range(1,7)],6))
        self.pilots=set(self.rng.sample([q for q in CELLS if q not in self.obstacles|{self.base}],3))
    def action(self,a):
        if a not in DIRS:return
        q=step(self.p,a)
        if q==self.p:return
        if q in self.obstacles:self.fuel-=3
        else:
            self.p=q;self.fuel-=1
            if q in self.pilots:self.pilots.remove(q);self.score+=150
        if not self.pilots and self.p==self.base:self.finish(True,"Rescue complete!")
        elif self.fuel<=0:self.finish(False,"Fuel exhausted")
    def board(self):
        b=grid()
        for p in self.obstacles:draw(b,p,"meteor")
        for p in self.pilots:draw(b,p,"pilot")
        draw(b,self.base,"exit");draw(b,self.p,"ship")
        self.hint="Fuel: %d  |  Pilots: %d / 3"%(max(0,self.fuel),3-len(self.pilots));return b

class TowerTactics(Game):
    title="Tower Tactics";instructions="Collect four gold beacons without crossing a patrol. Each move or OK advances the patrols.";symbol="beacon"
    def __init__(self,rng=None):
        super().__init__(rng);self.p=(0,0);self.turn=0
        self.beacons={(7,0),(0,7),(7,7),(4,3)}
    def enemies(self):
        t=self.turn;return {(2,t%8),(5,(7-t)%8),(t%8,5)}
    def action(self,a):
        if a not in DIRS and a!="ok":return
        q=step(self.p,a)
        if q in self.enemies():self.finish(False,"Caught by patrol");return
        self.p=q;self.turn+=1
        if self.p in self.enemies():self.finish(False,"Caught by patrol");return
        if self.p in self.beacons:self.beacons.remove(self.p);self.score+=150
        if not self.beacons:self.finish(True,"Tower captured!")
    def board(self):
        b=grid()
        for p in self.beacons:draw(b,p,"beacon")
        for p in self.enemies():draw(b,p,"hazard")
        draw(b,self.p,"player");self.hint="Beacons secured: %d / 4 | Turn: %d"%(4-len(self.beacons),self.turn);return b

class CrownCode(Game):
    title="Crown Code";instructions="Left/right chooses a slot; up/down cycles six colors. OK submits four colors. Find the secret in eight guesses.";symbol="color4"
    def __init__(self,rng=None):
        super().__init__(rng);self.secret=[self.rng.randrange(6) for _ in range(4)];self.guess=[0]*4;self.slot=0;self.history=[]
    def action(self,a):
        if a=="left":self.slot=(self.slot-1)%4
        elif a=="right":self.slot=(self.slot+1)%4
        elif a=="up":self.guess[self.slot]=(self.guess[self.slot]+1)%6
        elif a=="down":self.guess[self.slot]=(self.guess[self.slot]-1)%6
        elif a=="ok":
            exact=sum(x==y for x,y in zip(self.guess,self.secret))
            total=sum(min(self.guess.count(i),self.secret.count(i)) for i in range(6))
            self.history.append((list(self.guess),exact,total-exact))
            if exact==4:self.score=900-len(self.history)*100;self.finish(True,"Code cracked!")
            elif len(self.history)>=8:self.finish(False,"Vault remains locked")
    def board(self):
        b=grid()
        for y,(g,exact,near) in enumerate(self.history[-6:]):
            for x,c in enumerate(g):draw(b,(x,y),"color"+str(c))
            for i in range(exact):draw(b,(i+4,y),"gem")
            for i in range(near):draw(b,(i+4+exact,y),"parcel")
        for x,c in enumerate(self.guess):draw(b,(x,7),"color"+str(c)+("_sel" if x==self.slot else ""))
        self.hint="Gold = correct slot; blue = correct color. Guesses: %d / 8"%len(self.history);return b

class RoyalLanterns(Game):
    title="Royal Lanterns";instructions="Memorise the displayed arrow sequence, press OK to hide it, then repeat it with the D-pad.";symbol="beacon"
    def __init__(self,rng=None):
        super().__init__(rng);self.seq=[self.rng.choice(list(DIRS)) for _ in range(3)];self.phase="memorise";self.entered=0
    def action(self,a):
        if self.phase=="memorise":
            if a=="ok":self.phase="repeat";self.entered=0
        elif a in DIRS:
            if a!=self.seq[self.entered]:self.finish(False,"Wrong direction");return
            self.entered+=1
            if self.entered==len(self.seq):
                self.score+=100
                if len(self.seq)>=8:self.finish(True,"Lantern master!")
                else:self.seq.append(self.rng.choice(list(DIRS)));self.phase="memorise";self.entered=0
    def board(self):
        b=grid()
        for i,a in enumerate(self.seq):
            if self.phase=="memorise":draw(b,(i,3),"arrow_"+a)
            else:draw(b,(i,3),"gem" if i<self.entered else "card")
        self.hint=("Memorise, then OK" if self.phase=="memorise" else "Repeat the sequence")+" | Length: "+str(len(self.seq));return b

GAMES={cls.__name__:cls for cls in (CrownQuest,RoyalRally,MeteorPatrol,VaultMemory,CrystalCircuit,LostRelics,NeonCourier,GoldCoastFishing,OrbitRescue,TowerTactics,CrownCode,RoyalLanterns)}
