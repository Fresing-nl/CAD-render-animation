"""0667 cranes (0610): a REAL model update (Import STEP with update_root, the same file) of the load's model while a
multi-crane lift is proposed and its slider stands at 50 %. The break tests only call the two hooks by hand
(before_model_update before the change); in the app ``lifting_multi.before_model_update`` is called from
``lifting.after_model_update`` – after the update has read and replaced the parts."""
from __future__ import annotations

import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tests"))
import test_lifting_rigging as T  # noqa: E402
from fresing_render.core import lifting_multi as MM  # noqa: E402

registered = T.registered


def _rest_places(ld):
    from fresing_render.blender import lifting_multi as ML, lifting_rig as RG
    return {o.name: np.array(ML._rest_world(o)) for o in RG.top_objects(ld)}


def test_real_model_update_with_the_slider_at_50():
    from fresing_render.blender import build, lead_motions as LMA, lifting as BL, lifting_multi as ML
    sc = T._new()
    ld = T._skid(sc)
    T._update()
    cog = np.array(BL.cog_world(ld))
    print(f"\nskid CoG {np.round(cog, 3)}")
    c1 = BL.place(bpy.context, os.path.join(T.DATA, "lifting", "AT-100"), (cog[0] - 6.0, cog[1] - 10.0, 0.0), 0.0, "West")
    c2 = BL.place(bpy.context, os.path.join(T.DATA, "lifting", "AT-100"), (cog[0] + 6.0, cog[1] - 10.0, 0.0), 0.0, "East")
    for c in (c1, c2):
        BL.apply_pose(sc, c, "Set up")
    ld = sc.fresing.lifting.loads[0]
    it = ML.add(sc, ld, [c1, c2], "Skid in tandem")
    from fresing_render.blender import lifting_rig as RG
    for p in ld.points:
        w = RG.point_world(p)
        ML.hold(it, p.name, "West" if w[0] < cog[0] else "East")
    for r in it.cranes:
        r.limit, r.limit_by = 75.0, "Proof"
    lift = ML.core_lift(sc, it, with_motions=False)
    pr = ML.propose(sc, it, MM.tandem_poses(lift, lift_by=1.5, travel=(0.0, 2.0), set_down=0.5))
    assert not pr.problems, pr.problems
    rest0 = _rest_places(ld)
    master = LMA.find(sc, it.master)
    master.position = 50.0
    T._update()
    root = next(r for r in build.model_roots(sc) if BL.crane_of_root(sc, r) is None)
    assert bpy.ops.fresing.import_step(filepath=T.LOADS, quality="draft", update_root=root.name) == {"FINISHED"}
    T._update()
    ld = sc.fresing.lifting.loads[0]
    it = ML.lifts(sc)[0]
    print("problems after the update:", ML.problems(sc, it))
    rest1 = _rest_places(ld)
    worst = 0.0
    for k, M in rest1.items():
        if k in rest0:
            worst = max(worst, float(np.abs(M[:3, 3] - rest0[k][:3, 3]).max()))
    print(f"the load's parts at rest after the update: {worst * 1000:.1f} mm from before (same file)")
    cog1 = np.array(BL.cog_world(ld)) if ML._hang_empty_of_load(ld) is None else ML._rest_cog(ld)
    print(f"CoG at rest after the update {np.round(cog1, 3)} (before {np.round(cog, 3)})")
    master = LMA.find(sc, it.master)
    master.position = 50.0
    T._update()
    lift = ML.core_lift(sc, it)
    want = lift.moment(50.0).poses[0]
    have = ML.load_matrix(sc, it)
    off = float(np.linalg.norm(have[:3, 3] - want[:3, 3]))
    print(f"at 50 % after the update the load is {off * 1000:.1f} mm from the played hang")
    assert worst < 1e-3, f"a real model update moved the load's rest place by {worst * 1000:.0f} mm"
    assert np.allclose(cog1, cog, atol=2e-3), "the CoG at rest moved"
    assert off < 2e-3
