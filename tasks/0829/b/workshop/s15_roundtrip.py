"""A saved workshop with everything in it: file and scene come back the same? And Save as environment's contents"""
from _c import *
sc=app()
from fresing_render.core import workshop as W, workshop_presets as P
from fresing_render.blender import maker_workshop as MW, maker_presets as MS, maker_simple, maker_doors as MD, maker_site as ST
MS.use(sc,P.builtin("ASSEMBLY",size=(30,20,9))); maker_simple._crane(sc); MW.add_mezzanine(sc); MW.add_marking(sc,"walkway",[[-10,0],[5,0]])
try:
    w=MW.get(sc); o=next(x for x in w.openings if x.kind=="door"); o.more.update({"hand":"right","style":"glazed"}); MW.new_from(sc,w)
except Exception as e: print("doors",e)
MW.set_room(sc,"r1",roof="sawtooth",pitch=20.0,steel="rafters")
from fresing_render.blender import maker_terrain as MT
t=MT.make(sc,120.,120.,.5); MT.update(sc); ST.set_level(sc,ST.buildings(sc)[0].id,1.5)
ST.draw_yard(sc,[(20,-10),(30,-10),(30,10),(20,10)])
d=tempfile.mkdtemp(); f=MS.save(sc,"All of it",d); a=W.to_data(MW.get(sc)); s=P.read(f); b=W.to_data(s.workshop)
print("file == scene:",{k for k in set(a)|set(b) if a.get(k)!=b.get(k)} or "the same")
names=sorted(MW.objects(sc)); MS.use(sc,s); c=W.to_data(MW.get(sc)); print("used again: parts the same",names==sorted(MW.objects(sc)),"| settings differ in",{k for k in set(a)|set(c) if a.get(k)!=c.get(k)} or "nothing")
r=MS.environment_copy(sc,"e"); col=next(x for x in r if hasattr(x,"all_objects")); on=[o.name.split(".")[0] for o in col.all_objects]
print("environment:",len(on),"objects; yard",any("yard" in n.lower() for n in on),"mezzanine",any("mezz" in n.lower() for n in on),"marking",any("mark" in n.lower() for n in on),"apron",any("apron" in n.lower() for n in on))
for bad in ("CON","a/b","x. ","aux.txt","a:b",""," "):
    try: print(repr(bad),"->",os.path.basename(MS.save(sc,bad,d)))
    except Exception as e: print(repr(bad),"refused:",type(e).__name__,str(e)[:80])
