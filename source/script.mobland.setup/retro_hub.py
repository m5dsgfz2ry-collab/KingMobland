"""Mobland Gaming Centre for Kodi Omega (Android TV and desktop).

All arcade originals run directly in a Kodi Python dialog. Kodi's own native
Add-on Manager installs platform-specific standalone game clients/emulators.
No external ROMs, firmware, copyrighted games or accounts are downloaded.
"""
from pathlib import Path
import json,os
import xbmc
import xbmcgui
from retro_games import GAMES,N

RES=Path(__file__).resolve().parent/"resources"
ART=RES/"retro"
STANDALONE=[
    ("2048","game.libretro.2048","Number puzzle"),
    ("Mr. Boom","game.libretro.mrboom","Multiplayer arcade"),
    ("Dinothawr","game.libretro.dinothawr","Sliding puzzle"),
]
EMULATORS=[
    ("NES / Famicom","game.libretro.nestopia","Nestopia"),
    ("SNES","game.libretro.snes9x","Snes9x"),
    ("Game Boy / Color","game.libretro.sameboy","SameBoy"),
    ("Game Boy Advance","game.libretro.mgba","mGBA"),
    ("Mega Drive / Genesis / Master System","game.libretro.genplus","Genesis Plus GX"),
    ("PlayStation 1","game.libretro.pcsx-rearmed","PCSX ReARMed"),
    ("Dreamcast","game.libretro.flycast","Flycast"),
    ("Arcade","game.libretro.fbneo","FinalBurn Neo"),
]
ACTIONS={1:"left",2:"right",3:"up",4:"down",7:"ok"}
BACK={9,10,92}
def sprite(token):
    return str(ART/(token+".png"))

def read_scores(profile):
    try:
        p=Path(profile)/"retro_scores.json"
        if p.stat().st_size>65536:return {}
        data=json.loads(p.read_text())
        return {k:max(0,int(v)) for k,v in data.items() if k in GAMES} if isinstance(data,dict) else {}
    except (OSError,ValueError,TypeError):return {}

def save_score(profile,key,value):
    try:
        path=Path(profile)/"retro_scores.json";path.parent.mkdir(parents=True,exist_ok=True)
        scores=read_scores(profile);scores[key]=max(int(value),scores.get(key,0))
        tmp=path.with_suffix(".tmp");tmp.write_text(json.dumps(scores,indent=2));os.replace(tmp,path)
    except (OSError,ValueError):pass

class PlayWindow(xbmcgui.WindowDialog):
    def __init__(self,game,key,best):
        self.game=game;self.key=key;self.best=best;self.last=None
        w=self.getWidth() or 1280;h=self.getHeight() or 720
        # Use Kodi's own coordinate resolution to fit both 720p and 4K UIs.
        sx=w/1920;sy=h/1080
        def dims(x,y,ww,hh):return (int(x*sx),int(y*sy),max(1,int(ww*sx)),max(1,int(hh*sy)))
        self.addControl(xbmcgui.ControlImage(0,0,w,h,str(RES/"brand"/"platinum-background.jpg")))
        is_mobland=xbmc.getSkinDir()=="skin.mobland.media"
        titlefont="fontMoblandBrand" if is_mobland else "font30_title"
        bodyfont="fontMoblandWidget" if is_mobland else "font13"
        def lbl(x,y,ww,hh,text,font=bodyfont,color="FFF5EEE1"):
            c=xbmcgui.ControlLabel(*dims(x,y,ww,hh),text,font=font,textColor=color)
            self.addControl(c);return c
        def textbox(x,y,ww,hh,text):
            c=xbmcgui.ControlTextBox(*dims(x,y,ww,hh),font=bodyfont,textColor="FFF5EEE1")
            self.addControl(c);c.setText(text);return c
        lbl(100,50,1700,77,game.title.upper(),titlefont,"FFF2D18F")
        lbl(103,133,830,40,"MOBLAND RETRO ARCADE",bodyfont,"FFB8A681")
        # 8x8 game board; black/gold UI, colorful pixel tiles.
        self.cells=[]
        for y in range(N):
            row=[]
            for x in range(N):
                c=xbmcgui.ControlImage(*dims(100+x*100,190+y*100,96,96),sprite("empty"))
                self.addControl(c);row.append(c)
            self.cells.append(row)
        self.addControl(xbmcgui.ControlImage(*dims(960,190,850,800),str(RES/"brand"/"platinum-card.png")))
        lbl(1015,225,740,60,"HOW TO PLAY","fontMoblandNav" if is_mobland else bodyfont,"FFF2D18F")
        self.rules=textbox(1015,300,740,180,game.instructions)
        self.stats=lbl(1015,505,740,70,"Score: 0",bodyfont,"FFF2D18F")
        self.info=textbox(1015,590,740,135,"")
        self.result=textbox(1015,745,740,145,"")
        lbl(1015,910,740,50,"D-pad / OK     |     BACK: Exit",bodyfont,"FFB8A681")
        self.render()
    def render(self):
        b=self.game.board()
        for y in range(N):
            for x in range(N):
                if self.last is None or self.last[y][x]!=b[y][x]:self.cells[y][x].setImage(sprite(b[y][x]))
        self.last=[r[:] for r in b]
        self.stats.setLabel("Score: %d     Best: %d"%(self.game.score,max(self.best,self.game.score)))
        self.info.setText(self.game.hint)
        self.result.setText(self.game.message+"\nOK: Play again  |  Back: Exit" if self.game.done else "")
    def onAction(self,action):
        ident=action.getId()
        if ident in BACK:self.close();return
        key=ACTIONS.get(ident)
        if not key:return
        if self.game.done:
            if key=="ok":
                self.best=max(self.best,self.game.score);self.game=GAMES[self.key]();self.last=None
        else:self.game.update(key)
        self.render()

def play(key,profile):
    d=xbmcgui.Dialog()
    if xbmc.Player().isPlaying():
        d.ok("MOBLAND Gaming","Stop playback before opening a game.");return
    best=read_scores(profile).get(key,0)
    window=PlayWindow(GAMES[key](),key,best)
    try:window.doModal()
    finally:
        save_score(profile,key,max(window.best,window.game.score))
        del window

def select(d,title,entries):
    items=[]
    for name,desc,art in entries:
        item=xbmcgui.ListItem(label=name,label2=desc)
        if art:item.setArt({"thumb":art,"icon":art})
        items.append(item)
    return d.select(title,items,useDetails=True)

def install_client(d,ident,details,builtin,title):
    info=details(ident) or {}
    if info.get("enabled") and info.get("installed",True):return True
    if info.get("installed"):
        if not d.yesno(title,"Enable this installed game client?"):return False
        builtin("EnableAddon("+ident+")",True)
    else:
        if not d.yesno(title,"Install the compatible game client using Kodi's Add-on Manager?"):return False
        builtin("InstallAddon("+ident+")",True)
    info=details(ident) or {}
    if info.get("enabled") and info.get("installed",True):return True
    d.ok(title,"Accept Kodi's installation prompts. When the client is enabled, return here and choose the game again. No other add-ons are removed.")
    return False

def menu(profile,details,builtin):
    d=xbmcgui.Dialog()
    while True:
        choices=[("Mobland Arcade","12 original playable games",sprite("player")),
                 ("Classic standalone games","3 free games from Kodi's repository",sprite("gem")),
                 ("Retro consoles","8 compatible emulator shortcuts",sprite("ship")),
                 ("My game library","Browse local or network game files",sprite("folder")),
                 ("Controller help","Pair and map your Shield controller",sprite("controller"))]
        i=select(d,"MOBLAND | GAMING CENTRE",choices)
        if i<0:return
        if i==0:
            while True:
                scores=read_scores(profile);keys=list(GAMES)
                entries=[(GAMES[k].title,"Best: "+str(scores.get(k,0))+"  •  D-pad & OK",str(ART/("cover-"+k+".png"))) for k in keys]
                j=select(d,"MOBLAND | RETRO ARCADE",entries)
                if j<0:break
                try:play(keys[j],profile)
                except Exception:
                    xbmc.log("Mobland Retro: game display unavailable",xbmc.LOGWARNING)
                    d.ok("MOBLAND Gaming","Couldn't start the game on this skin. Return to Mobland Home and try again.")
        elif i==1:
            entries=[(name,desc+("  •  Installed" if (details(ident) or {}).get("enabled") else "  •  Install"),sprite("gem")) for name,ident,desc in STANDALONE]
            j=select(d,"MOBLAND | CLASSIC STANDALONE GAMES",entries)
            if j>=0:
                name,ident,_=STANDALONE[j]
                if install_client(d,ident,details,builtin,name):
                    if xbmc.Player().isPlaying():d.ok(name,"Stop playback first.");continue
                    builtin("RunAddon("+ident+")")
                    return
        elif i==2:
            entries=[(name,desc+("  •  Installed" if (details(ident) or {}).get("enabled") else "  •  Install"),sprite("controller")) for name,ident,desc in EMULATORS]
            j=select(d,"MOBLAND | RETRO CONSOLES",entries)
            if j>=0:
                name,ident,_=EMULATORS[j]
                if install_client(d,ident,details,builtin,name):
                    d.ok(name,"Emulator installed or enabled. Add your authorised game folder to Kodi Games, then choose a compatible game file. Some consoles require your own firmware. No ROMs are included.")
                    builtin("ActivateWindow(Games)");return
        elif i==3:
            builtin("ActivateWindow(Games)");return
        elif i==4:
            d.ok("Controller setup","The 12 Mobland games use Kodi's D-pad arrows and OK/Select. You can play with the Shield remote, a mapped Bluetooth controller, or a keyboard. For native retro games, pair your controller in Shield Settings > Remotes & Accessories, then configure it in Kodi Settings > System > Input. Back exits Mobland games.")
