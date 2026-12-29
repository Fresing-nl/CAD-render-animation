"""0865b: the same lift, 30 t from the start (nothing stale): the use in the table along the slider against the check's sentences."""
import os, sys, json
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)); sys.path[:0] = [R, R + "/tests"]
import numpy as np, bpy
import fresing_render; bpy.ops.wm.read_factory_settings(use_empty=True); fresing_render.register()
import test_lifting_multi_app as A
from fresing_render.core import lifting_multi as MM
from fresing_render.blender import lifting_multi_table as T
BL, RG, ML, LMA, joints = A._mods()
sc, c1, c2, ld, it = A._two_cranes_and_a_beam(); ld.mass_t = 30.0; bpy.context.view_layer.update()
pr = ML.propose(sc, it, MM.tandem_poses(ML.core_lift(sc, it, with_motions=False), lift_by=1.5, travel=(0.0, 3.0), set_down=0.5))
ck = ML.check(sc, it); T.refresh_if_stale(sc, it); xs, cur = T.curves(it)
for k, a in cur.items():
    i = int(np.nanargmax(a[:, 1])); print(k, "table: most", round(a[i, 1], 3), "at", round(xs[i], 1), "% ; every 10 %:", [(int(xs[n]), round(a[n, 1], 2)) for n in range(0, len(xs), max(1, len(xs)//10))])
print("check says:"); [print("  ", p) for p in json.loads(it.found)["problems"] + json.loads(it.found)["notes"]]
lift = ML.core_lift(sc, it)
for p in (0., 50., 85., 97., 100.):
    m = lift.moment(p); print("moment at", p, {k: v for k, v in vars(m).items() if "use" in k or "share" in k})
print("worst fields:", [x for x in dir(ck) if not x.startswith("_")], str(getattr(ck, "worst", ""))[:900])
