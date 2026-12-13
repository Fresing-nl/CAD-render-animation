"""0667 lead – a lead motion (and one that runs it) whose joint's part is REMOVED by a real model update.

Crane A -> B: revision B removes one of the four ISO 4017 bolts. A slide joint on each bolt, a lead motion "Bolts"
with the four rows, a composite "All" that runs "Bolts" and "Boom up". After the update: which joints are left, what
the lead motion's rows say, the slider, a Build, the 3D page's data (web3d_lead).
Run: ~/venv/bin/python -m pytest -q -s tasks/0667/lead/proofs/test_lead_joint_gone_by_update.py
"""

import math
import os
import traceback

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, joints, lead_motions, tour  # noqa: E402
from fresing_render.core import lead_motions as core  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
CRANE_A = os.path.join(ROOT, "tests", "data", "test_crane_a.step")
CRANE_B = os.path.join(ROOT, "tests", "data", "test_crane_b.step")
DEG = math.radians


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def test_lead_motion_whose_joint_went_with_the_update(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    tour._boom_joint(sc)
    bolts = sorted((o for o in sc.objects if str(o.get(build.PROP_NAME, "")).startswith("ISO 4017")),
                   key=lambda o: o.name)
    print("\nbolts:", [o.name for o in bolts])
    names = []
    for k, o in enumerate(bolts):
        j = joints.create(sc, "SLIDE", [o], o.matrix_world.translation.copy(), Vector((0, 0, 1)), name=f"Bolt {k + 1}")
        names.append(j.name)
    lead_motions.add(sc, "Bolts", [core.Row(n, 0.0, 0.2, easing="LINEAR") for n in names])
    lead_motions.add(sc, "Boom up", [core.Row("Boom", 0.0, DEG(30))])
    comp = lead_motions.add(sc, "All")
    lead_motions.add_child_row(sc, comp, "Bolts", 0.0, 50.0)
    lead_motions.add_child_row(sc, comp, "Boom up", 50.0, 100.0)
    a = sc.fresing.animations.add()
    a.name, a.fps = "A", "25"
    for i, lm in enumerate(("Bolts", "All")):
        b = a.blocks.add()
        b.kind, b.start, b.duration, b.lead, b.lead_use_from = "LEAD", 2.0 * i, 2.0, lm, False
    animation.bake(sc, a)
    animation.clear_keys(sc)

    root = build.model_roots(sc)[0]
    res = bpy.ops.fresing.import_step(filepath=CRANE_B, quality="draft", update_root=root.name)
    print("update:", res, "|", sc.fresing.last_message)
    print("joints now:", [j.name for j in sc.fresing.joints])
    lm = sc.fresing.lead_motions["Bolts"]
    print("rows of Bolts:", [(r.joint, lead_motions.row_problem(sc, r, lm)) for r in lm.rows])
    comp = sc.fresing.lead_motions["All"]
    print("left out of All:", lead_motions.left_out(sc, comp))
    err = None
    try:
        comp.position = 100.0
        lm.position = 100.0
        res = animation.bake(sc, sc.fresing.animations["A"])
        print("build warnings:", res.get("warnings"))
    except Exception:  # noqa: BLE001
        err = traceback.format_exc()
    print("error:", err)
    assert err is None
