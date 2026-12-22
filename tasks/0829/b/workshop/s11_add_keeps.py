"""Add to it / environment: joint values, what the environment holds of an outdoor project, loose wall after a move"""
from _c import *
import importlib
sc=app()
from fresing_render.core import workshop as W, workshop_presets as P, workshop_site as S
from fresing_render.blender import maker_workshop as MW, maker_presets as MS, maker_simple, joints, maker_site as ST
MS.use(sc,P.builtin("ASSEMBLY",size=(30,20,9))); maker_simple._crane(sc)
J=sc.fresing.joints; print([ (j.name,round(joints.get_value(j),3)) for j in J])
for j in list(J):
    try: joints.set_value(j,0.5)
    except Exception as e: print(j.name,e)
v0={j.name:round(joints.get_value(j),3) for j in J}
MS.use(sc,P.builtin("WAREHOUSE",size=(20,16,7)),how="add",where="beside")
v1={j.name:round(joints.get_value(j),3) for j in sc.fresing.joints}
print("values kept after Add to it:",{k:(v0[k],v1.get(k)) for k in v0 if v0[k]!=v1.get(k)} or "all", "| shared source:",MS.source_of(sc))
# loose wall
tm=importlib.import_module("tests.test_maker_site")
sc=tm._scene(); ws=W.rectangle(12,8,name="Hall"); ws.add_wall("A" if "A" in ws.nodes else sorted(ws.nodes)[0], ws.add_node(-6,0),0.2)
MW.new_from(sc,ws); w=MW.get(sc).walls[-1]; b=ST.buildings(sc)[0]
print("rooms",len(MW.get(sc).rooms),"loose wall",w.id,"in the building's walls:",w.id in b.walls)
ST.move(sc,b.id,0,10)
fresh=W.parts(MW.get(sc)); 
for n,o in MW.objects(sc).items():
    if n in fresh:
        a=np.asarray(fresh[n].arrays()["co"]).reshape(-1,3); c=np.array([v.co[:] for v in o.data.vertices])
        if a.shape!=c.shape or abs(a-c).max()>1e-3: print("  stale part:",n,"drawn y",c[:,1].min().round(2),c[:,1].max().round(2),"should be",a[:,1].min().round(2),a[:,1].max().round(2))
