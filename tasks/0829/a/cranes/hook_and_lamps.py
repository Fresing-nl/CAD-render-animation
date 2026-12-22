"""The overhead crane by its real shapes: (1) hook at its highest: gap between block and trolley/girders; at its lowest: the
lowest point over the floor; seat height as said. (2) lamps: a typed rail so high that lamps cannot get out of the way."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 4)))
from fresing_render.core import workshop as W, workshop_crane as C, workshop_runway as R
worst = []
for cap in (1, 3.2, 5, 10, 20, 32, 50):
    for g in (1, 2):
        ws = W.rectangle(40.0, 20.0, eaves=12.0, doors=False)
        ws.cranes.append(R.new_entry(ws, "r1", capacity_t=cap, girders=g)); p = R.plan(ws)[0]
        if not p.made: print(cap, g, "not made", [x.sentence() for x in p.problems]); continue
        P = C.parts(p.crane); s = C.sizes(p.crane)
        hook = np.concatenate([q.mesh.v for q in P["hook"]]); up = np.concatenate([q.mesh.v for k in ("trolley", "bridge") for q in P[k]])
        over = up[(np.abs(up[:, 0] - hook[:, 0].mean()) < 5)]
        lo0, hi0 = s.limits["hoist"]
        print(f"{cap:g} t, {g} girder: at its highest the hook's lowest point {hook[:,2].min():.3f} (said {s.hook_high - s.hook_under:.3f}), top of block {hook[:,2].max():.2f}; "
              f"lowered fully: lowest point {hook[:,2].min() - max(abs(lo0), abs(hi0)):.3f} m over the floor")
print("lamps")
for eaves, rz in ((7.0, None), (7.0, 5.2), (7.0, 5.4), (7.0, 6.0), (8.0, 6.3)):
    ws = W.rectangle(30.0, 18.0, eaves=eaves, doors=False)
    e = R.new_entry(ws, "r1", capacity_t=10, girders=2); e["rail_z"] = rz; ws.cranes.append(e); p = R.plan(ws)[0]
    if p.lamp_drop: ws.rooms[0].lamp_drop = p.lamp_drop; p = R.plan(ws)[0]
    if not p.made: print(eaves, rz, "not made", [x.sentence() for x in p.problems]); continue
    top = max(q.mesh.v[:, 2].max() for g in ("bridge", "trolley") for q in C.parts(p.crane)[g])
    import types
    def pts(o):
        for q in (o.values() if isinstance(o, dict) else o):
            if hasattr(q, "V"): yield q
            elif isinstance(q, (list, tuple, dict)): yield from pts(q)
    L = [q for q in pts(W.parts(ws, detail="full")) if "lamp" in (str(getattr(q, "id", "")) + str(getattr(q, "name", "")) + str(getattr(q, "group", "")) + str(getattr(q, "kind", ""))).lower()]
    low = min((round(float(min(v[2] for v in q.V)), 2) for q in L if len(q.V)), default=None)
    print(f"eaves {eaves}, rail typed {rz}: rail {p.crane.rail_z:.2f}, crane's top {top:.2f}, lamp drop {ws.rooms[0].lamp_drop}, lamps' lowest {low}; says {[x.sentence() for x in W.check(ws)] or 'Fits.'}")
