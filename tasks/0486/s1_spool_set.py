"""The tour's spool set as a user gets it: numbers of the drum and the carousel."""
from h import *
from fresing_render.blender import spool, paths, joints, animation, cameras
from fresing_render.core import spool as S
t=time.time(); sc = fresh("test_spool.step"); print("import", round(time.time()-t,2))
t=time.time(); made = spool.set_up_test_model(sc); print("setup", round(time.time()-t,2), made)
for n in made["spools"]:
    sp = spool.find(sc, n)
    print(n, sp.kind, sp.groove, "r1", round(sp.r1,4), "pitch", sp.pitch, "wound", round(sp.wound,3), "layers", sp.layers,
          "layer", sp.layer, "cap", round(sp.capacity,2), "on", round(sp.on_spool,2), "fleet", round(math.degrees(sp.fleet_lo),2), round(math.degrees(sp.fleet_hi),2), "prob", sp.problem)
    print("  status:", spool.status(sc, sp)[0])
    path = spool.path_of(sc, sp)
    print("  path type", type(path).__name__, [a for a in dir(path) if not a.startswith('_')][:40])
for it in paths.items(sc):
    print("cable", it.name, it.diameter, it.a_kind, [c.kind for c in it.contacts], paths.status(sc, it))
print([a for a in dir(S) if not a.startswith('_')])
print([a for a in dir(spool) if not a.startswith('_')])
