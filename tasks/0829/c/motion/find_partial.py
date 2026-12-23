"""Find joints: the user has a joint on ONE part of what moves (the big one); Look + Make again."""
import numpy as np
from common import *
for model in ("test_mill.step", "test_crane.step", "test_4axis.step", "test_gantry.step"):
    if not os.path.exists(data(model)): continue
    sc = fresh(model); auto_joints.look(sc); f = auto_joints._S["finding"]
    rows = [(r.id, f.get(r.id)) for r in auto_joints.rows() if f.get(r.id).kind in ("slide","turn") and len(f.get(r.id).moving) > 3]
    rows = [(i, p.kind, p.origin.copy(), Vector(auto_joints._S["dirs"][i].tolist()), [x.name for x in auto_joints._objects(p.moving)]) for i, p in rows]
    for rid, kind, o, d, objs in rows[:3]:
        sc = fresh(model); 
        names = objs; big = max((bpy.data.objects[n] for n in names), key=auto_joints._size)
        joints.create(sc, "ROTATE" if kind=="turn" else "SLIDE", [big], Vector(o.tolist()), d, name="Mine")
        auto_joints.look(sc)
        again = [r for r in auto_joints.rows() if f and abs(auto_joints._S["finding"].get(r.id).origin @ np.array(d[:]) - o @ np.array(d[:]))<9 and r.kind==kind and r.id==rid]
        t = [(r.id, r.name, r.ticked) for r in again]
        res = auto_joints.make(sc) if any(r.ticked for r in auto_joints.rows()) else None
        up()
        mv = {j.name:[m.name for m in joints.members(j)] for j in sc.fresing.joints}
        # +0.1 on every joint with this axis: does the big part move twice?
        M0 = big.matrix_world.copy()
        on = [j.name for j in sc.fresing.joints if big.name in {x.name for x in joints.moved_objects(sc, j)}]
        print(model, rid, kind, "| mine moves", big.name, "| proposed again:", t, "| not made:", res and res["failed"], "| joints that move it:", on)
