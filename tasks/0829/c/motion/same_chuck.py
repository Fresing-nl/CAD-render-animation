"""Use this set-up on…: jaws that slide with a turning scroll – the jaw at the other side of the chuck."""
from models import *
sc = fresh(chuck())
jaw = named(sc, "JAW.ASM", "JAW 1")[0]; root = build.model_roots(sc)[0]
joints.create(sc, "ROTATE", named(sc, "SCROLL"), Vector((0,0,0)), Vector((0,0,1)), name="Scroll")
joints.create(sc, "SLIDE", [jaw], Vector((0.2,0,0.1)), Vector((-1,0,0)), name="Jaw")
joints.set_follows(sc, joints.find(sc,"Jaw"), "Scroll", ratio=10.0)   # mm per rad or so
f = same_setup.find(sc, jaw); print("same:", [d["label"] for d in f["same"]])
r = same_setup.apply(sc, jaw, [d["name"] for d in f["same"]]); print(same_setup.summary(r), r["unsure"], r["notes"])
def dist():
    up(); return {k: round(1000*Vector(named(sc,"JAW.ASM",f"JAW {k}")[0].matrix_world.translation).to_2d().length*(1),2) for k in range(1,5)}, {k: r3(1000*named(sc,"JAW.ASM",f"JAW {k}")[0].matrix_world.translation) for k in range(1,5)}
joints.set_value(joints.find(sc,"Scroll"), math.radians(90)); 
for j in sc.fresing.joints: print(j.name, "ratio", round(j.couple_ratio,3), "axis", r3(axis(j)[1]))
print("jaw moves (mm), scroll +90 deg:", dist()[1])
for k in range(1,5):
    a = math.radians(90*(k-1)); t = named(sc,"JAW.ASM",f"JAW {k}")[0].matrix_world.translation*1000
    print(f"JAW {k}: towards the middle {-(t.x*math.cos(a)+t.y*math.sin(a)):.2f} mm")
