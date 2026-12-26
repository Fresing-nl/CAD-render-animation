"""Task 0688: a multi-crane lift's Propose and Delete on a big project – seconds, scene updates and where they go.

    ~/venv/bin/python tasks/0688/propose_delete.py [parts=100000] [profile]

Blender as a Python module (no window, no draw). Two AT-100s and a 12 t beam (0669's multi-crane case) are placed on
an empty project first, then ``pccheck.lift_drag.make_beside`` adds the invented model of ``parts`` parts beside them
(so placing the cranes, 0687's work, is not timed), then Propose and Delete are timed: the call + one
``view_layer.update`` after it, as 0669's driver times them. "updates" = depsgraph evaluations seen by a
``depsgraph_update_post`` handler during the action.
"""
import cProfile
import io
import os
import pstats
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402

fresing_render.register()
from fresing_render.blender import lifting, lifting_multi as ML, lifting_rig as RG, workspaces  # noqa: E402
from fresing_render.core import lifting_multi as MM  # noqa: E402
from fresing_render.pccheck import lift_drag as D  # noqa: E402

n = int(sys.argv[1]) if len(sys.argv) > 1 else 100000
prof = "profile" in sys.argv
bpy.ops.wm.read_homefile(use_empty=True)
sc = bpy.context.scene
workspaces.use_all(sc)
lifting.forget()
bx, by = 0.0, -25.0
c1 = D.place_crane(bpy.context, "AT-100", at=(bx - 6.0, by - 10.0, 0.0))
c2 = D.place_crane(bpy.context, "AT-100", at=(bx + 6.0, by - 10.0, 0.0))
ld = lifting.new_box(sc, (9.0, 0.6, 1.0), 12.0, location=(bx, by, 0.0), name="Beam")
lifting._update()
for x in (-4.0, 4.0):
    RG.add_point(sc, ld, ld.box, np.array(ld.box.matrix_world @ Vector((x, 0.0, 1.0))))
for p in ld.points:
    p.length = 5.0
it = ML.add(sc, ld, [c1, c2], "Beam in tandem")
for r in it.cranes:
    r.limit, r.limit_by = 75.0, "0688"
ML.hold(it, ld.points[0].name, c1.name)
ML.hold(it, ld.points[1].name, c2.name)
t0 = time.perf_counter()
D.make_beside(sc, placed=n, unique=159, centre=(14.0, 0.0, 0.0))
lifting._update()
print(f"{len(sc.objects)} objects (model made in {time.perf_counter() - t0:.1f} s)")
name = it.name

seen = [0]


def _count(_s, _d):
    seen[0] += 1


bpy.app.handlers.depsgraph_update_post.append(_count)


def timed(label, fn):
    seen[0] = 0
    pr = cProfile.Profile() if prof else None
    t0 = time.perf_counter()
    if pr:
        pr.enable()
    fn()
    bpy.context.view_layer.update()
    if pr:
        pr.disable()
    s = time.perf_counter() - t0
    print(f"{label}: {s:.2f} s, {seen[0]} scene updates")
    if pr:
        out = io.StringIO()
        st = pstats.Stats(pr, stream=out)
        st.sort_stats("cumulative").print_stats(28)
        st.print_callers("_update")
        print(out.getvalue())
    return s


def propose():
    x = ML.find(sc, name)
    lift = ML.core_lift(sc, x, with_motions=False)
    p = ML.propose(sc, x, MM.tandem_poses(lift, lift_by=1.5, travel=(0.0, 3.0), set_down=0.5))
    assert not p.problems, p.problems


timed("Propose", propose)
if "exp" in sys.argv:
    from fresing_render.blender import lifting_multi_table as T
    x = ML.find(sc, name)
    def reattach():
        T.detach(sc, x); T.attach(sc, x)
    timed("exp: detach + attach again", reattach)
    lift = ML.core_lift(sc, x)
    tb = T.Table(lift).run()
    xs, Ms, bars = tb.result()
    timed("exp: drivers written again", lambda: T.write_drivers(sc, x, xs, Ms))
    def keys_only():
        for e in T.hang_empties(sc, x):
            for fc in e.animation_data.drivers:
                kp = fc.keyframe_points
                co = np.empty(2 * len(kp), dtype=np.float32)
                kp.foreach_get("co", co)
                co[1::2] += 1e-4
                kp.foreach_set("co", co)
                kp.foreach_set("handle_left", co)
                kp.foreach_set("handle_right", co)
                fc.update()
            e.update_tag()
    timed("exp: driver keys only", keys_only)
    timed("exp: nothing", lambda: None)
timed("Propose again", propose)
from fresing_render.blender import lead_motions as LMA  # noqa: E402
LMA.find(sc, ML.find(sc, name).master).position = 50.0      # the slider half way, as a user leaves it
bpy.context.view_layer.update()
timed("Delete the lift (slider at 50 %)", lambda: ML.remove(sc, ML.find(sc, name)))
