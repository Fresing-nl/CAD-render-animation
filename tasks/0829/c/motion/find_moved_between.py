"""Find joints: the model is moved (its top, as 2 Structure > Place / G does) between Look and Make."""
from common import *
sc = fresh("test_mill.step")
auto_joints.look(sc)
root = build.model_roots(sc)[0]
root.location.x += 2.0
up()
for r in auto_joints.rows(): print("row", r.id, r.name, r.ticked, "arrow now at", r3(auto_joints.place(r.id) @ Vector(auto_joints._S["finding"].get(r.id).origin.tolist())))
print(auto_joints.says(auto_joints.make(sc)))
for j in sc.fresing.joints:
    o, d = axis(j); m = joints.members(j)[0]; 
    print("made", j.name, "axis at", r3(o), r3(d))
