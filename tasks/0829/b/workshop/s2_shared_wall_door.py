"""Add to it / merge: the doors of a wall that both halls share"""
from _c import *
from fresing_render.core import workshop as W, workshop_presets as P
def doors(ws):
    out=[]
    for o in ws.openings:
        if o.kind=="window": continue
        w=ws.wall(o.wall); (ax,ay),(bx,by)=ws.nodes[w.a],ws.nodes[w.b]; L=math.hypot(bx-ax,by-ay)
        out.append((o.id,o.kind,o.wall,round(ax+(bx-ax)*o.at/L,2),round(ay+(by-ay)*o.at/L,2)))
    return out
a = P.builtin("FACTORY", size=(20,14,6)); b = P.builtin("WAREHOUSE", size=(20,14,6))
off = P.beside(a,b); pb = P.placed(b,to=off,about=(0,0))
print("offset", off); print("doors of the added hall where they belong:", doors(pb))
m,ren = P.merge(a,pb,tag="b")
print("doors after Add to it:", doors(m)[2:]); print("walls", len(m.walls), "stops", [p.code for p in W.check(m) if p.stops])
