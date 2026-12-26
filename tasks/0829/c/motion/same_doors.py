"""Use this set-up on…: a left-hand door's set-up offered for its mirrored right-hand door."""
from models import *
sc = fresh(doors())
lh = named(sc, "DOOR LH.ASM")[0]
j = joints.create(sc, "ROTATE", [lh], Vector((-0.85,-0.02,0)), Vector((0,0,1)), name="Door")
f = same_setup.find(sc, lh); print("same:", [d["label"] for d in f["same"]], "not same:", f["not_same"])
r = same_setup.apply(sc, lh, [d["name"] for d in f["same"]]); print(same_setup.summary(r))
for j in sc.fresing.joints: print(j.name, "axis x", r3(axis(j)[0]), "members", [m.name for m in joints.members(j)])
print("the right-hand door's hinge eyes stand at x = +0.85, y = -0.02")
