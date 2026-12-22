"""Add to it where the two share a wall, through the app's own use(): which way do the added hall's doors stand?"""
from _c import *
sc=app()
from fresing_render.core import workshop as W, workshop_presets as P
from fresing_render.blender import maker_workshop as MW, maker_presets as MS
def pos(ws,o): w=ws.wall(o.wall); a,b=ws.nodes[w.a],ws.nodes[w.b]; L=math.dist(a,b); return tuple(round(a[i]+(b[i]-a[i])*o.at/L,2)+0.0 for i in (0,1))
for b in P.BY_ID:
    MS.use(sc,P.builtin("ASSEMBLY",size=(30,20,9))); n=len(MW.get(sc).openings)
    add=P.builtin(b,size=(24,20,9)); alone=P.placed(add,to=P.beside(MW.get(sc),add),about=(0,0)); want=[(o.kind,pos(alone,o)) for o in alone.openings if o.wall=="wDA"]
    print(b,MS.use(sc,add,how="add",where="beside")); ws=MW.get(sc)
    print("   should stand",want,"\n   stands      ",[(o.kind,pos(ws,o)) for o in ws.openings[n:] if o.kind!="window"])
