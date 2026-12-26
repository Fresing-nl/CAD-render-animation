"""Use this set-up on…: a target that already has the hose is not 'already set up': pressed again it gets a second one."""
from models import *
from fresing_render.blender import flex
sc = fresh(hoses())
u1 = named(sc,"UNIT.ASM","UNIT 1")[0]; tree=logic.cached_tree(sc)
h = next(o for o in tree.descendants(u1) if o.get(build.PROP_NAME)=="HYDRAULIC HOSE")
it,_=flex.add_hose(sc,h); print("made", it.name)
for k in (1,2):
    f=same_setup.find(sc,u1); print("look",k,"same:",[d["label"] for d in f["same"]],"busy:",f["busy"])
    if f["same"]:
        assert bpy.ops.fresing.use_setup_on(source=u1.name, targets="\n".join(d["name"] for d in f["same"]))=={"FINISHED"}
    print("  hoses now:", [(i.name, i.part.name if i.part else None) for i in sc.fresing.flex])
