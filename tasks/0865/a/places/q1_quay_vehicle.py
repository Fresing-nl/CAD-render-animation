"""A vehicle on the Quayside (0815) driven with Forward (0847a): where the quay's things stand before / after a refresh, and what the car runs into."""
from common import *
from fresing_render.blender import world
from mathutils.bvhtree import BVHTree
sc = fresh("test_car.step"); s = sc.fresing; s.background = "QUAY"; s.env_look = "REAL"; world.apply(sc, s); up()
rig = car(sc); print("things", s.env_things, "look", s.env_look, "objects", len([o for o in bpy.data.objects if o.name.startswith("FR ") and o.type == "MESH"]))
def quay():
    r = SU.root_object(); return np.round(r.location, 2).tolist(), json.loads(r.get("fr_size", "[]")) if isinstance(r.get("fr_size"), str) else {k: str(r[k])[:120] for k in r.keys()}
print("root", quay())
def trees():
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for o in SU.root_object().children_recursive:
        if o.type != "MESH" or o.hide_render or any(w in o.name for w in ("sea", "Sea", "water")): continue
        me = o.data; co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); w = co.reshape(-1, 3) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3]
        out.append((o.name, BVHTree.FromPolygons(w.tolist(), [p.vertices[:] for p in me.polygons])))
    return out
def hit(T, lift=.12):
    vs, fs = [], []
    for o in VR.parts_below(rig.top):
        n = len(vs); vs += [o.matrix_world @ v.co for v in o.data.vertices]; fs += [[i + n for i in p.vertices] for p in o.data.polygons]
    c = BVHTree.FromPolygons(vs, fs); return [(n, len(t.overlap(c))) for n, t in T if t.overlap(c)]
T = trees(); print("standing:", hit(T))
for d in (5, 10, 15, 20, 30, 40, -5, -10, -15, -20, -30):
    rig.forward = float(d); up(); print("forward", d, "top", np.round(rig.top.matrix_world.translation, 2), "runs into", hit(T)[:6])
rig.forward = 20.0; up(); a = SU.root_object().location.copy(); t = time.time(); s.env_things = 61; up(); print("things 61 %: the quay moved by", np.round(SU.root_object().location - a, 2), f"{time.time()-t:.1f} s"); 
