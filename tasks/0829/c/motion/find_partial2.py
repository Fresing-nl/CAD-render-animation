"""0754: the user already has a joint on the biggest moving part only: the second joint Make puts beside it, set to 100 mm - does the assembly stay together?"""
from common import *
sc = fresh("test_mill.step"); auto_joints.look(sc)
f = auto_joints._S["finding"]
row = next(r for r in auto_joints.rows() if r.name == "Z.ASM") if any(r.name == "Z.ASM" for r in auto_joints.rows()) else auto_joints.rows()[0]
print([(r.id, r.kind, r.name, r.count) for r in auto_joints.rows()])
p = f.get(row.id); names = [o.name for o in auto_joints._objects(p.moving)]; o = Vector(p.origin.tolist()); d = Vector(auto_joints._S["dirs"][row.id].tolist()); kind = p.kind
sc = fresh("test_mill.step"); big = max((bpy.data.objects[n] for n in names), key=auto_joints._size)
joints.create(sc, "SLIDE", [big], o, d, name="Mine"); up(); auto_joints.look(sc)
print("Look again:", [(r.name, r.kind, r.count, "ticked" if r.ticked else "", getattr(r, "status", "")) for r in auto_joints.rows()])
print("Make:", auto_joints.make(sc)); up(); W0 = {n: bpy.data.objects[n].matrix_world.translation.copy() for n in names}
new = [j for j in sc.fresing.joints if j.kind == "SLIDE" and j.name != "Mine" and names[0] in {x.name for x in joints.moved_objects(sc, j)} | {None} or False]
z = next(j for j in sc.fresing.joints if j.name.startswith("Z.ASM"))
joints.set_value(z, z.slide_min / 2 if z.slide_min < 0 else 0.1); up()
mv = {n: round((bpy.data.objects[n].matrix_world.translation - W0[n]).length * 1000, 1) for n in names}
print("new joint", z.name, "set to", round(joints.get_value(z) * 1000, 1), "mm; 'Mine' holds", big.name); print("moved mm:", mv)
