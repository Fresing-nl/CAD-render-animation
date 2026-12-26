"""s8's one stale case made small: a building whose walls are partly removed, moved"""
from _c import *
import random
from fresing_render.core import workshop as W, workshop_site as S
def sig(p):
    a=p.arrays(); return {k:np.asarray(a[k]) for k in a}
for q in ("wall away, then its building moved","wall split off, then moved"):
    ws=W.example(); 
    for wid in [w.id for w in ws.walls]:
        w2=W.example(); w2.remove_wall(wid)
        bs=S.buildings(w2)
        if not bs: continue
        was=W.topology(w2); names0=W.parts(w2); b=bs[0]
        out=[w.id for w in w2.walls if w.id not in b.walls]
        S.move_building(w2,b,3,30,10); ch=set(W.changes(w2,was=was,level=b.rooms[0])); new=W.parts(w2)
        st=[n for n in new if n not in ch and n in names0 and (names0[n].arrays()["co"].shape!=new[n].arrays()["co"].shape or np.abs(names0[n].arrays()["co"]-new[n].arrays()["co"]).max()>1e-3)]
        if st: print("removed",wid,"| loose walls",out,"| rooms",len(w2.rooms),"| not made again after the move:",st)
    break
print("-- in the scene: the example workshop, wall wDE removed, its building moved 30 m")
sc=app()
from fresing_render.blender import maker_workshop as MW, maker_site as ST
MW.new_from(sc,W.example()); MW._change(sc,lambda ws:(ws.remove_wall("wDE"),{"node":"D"}))
b=ST.buildings(sc)[0]; ST.move(sc,b.id,0,30); ws=MW.get(sc); fresh=W.parts(ws)
for n in ("wall wBC","wall wCD","opening o3 frame"):
    o=MW.objects(sc)[n]; y=np.array([(o.matrix_world@v.co).y for v in o.data.vertices]); a=np.asarray(fresh[n].arrays()["co"]).reshape(-1,3)[:,1]
    print(n,"drawn y %.1f..%.1f"%(y.min(),y.max()),"settings say %.1f..%.1f"%(a.min(),a.max()))
