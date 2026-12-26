"""0667 lead – a lead motion that runs itself through a chain (A runs B runs A).

Add (``add_child_row`` / the window's Add) refuses it. The editor's row details still let you pick ANY lead motion in a
bar's "Lead motion" search field (``prop_search`` on ``FRLeadRow.child``): picked there, the loop is accepted, the row
is shown red ("left out") and skipped when played. This test makes it through the field and checks that nothing hangs
or raises: the slider, the step's Build, the warning line, the Delete question, Show every function, the 3D page's
twin.

Run: ~/venv/bin/python -m pytest -q -s tasks/0667/lead/proofs/test_loop_through_the_field.py
"""

import math
import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, lead_motions, lead_strip, tour  # noqa: E402
from fresing_render.blender.lessons import crane  # noqa: E402
from fresing_render.core import lead_motions as core  # noqa: E402
from fresing_render.core import web3d_lead as page  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
CRANE_A = os.path.join(ROOT, "tests", "data", "test_crane_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def test_a_loop_picked_in_the_field(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    tour._boom_joint(sc)
    crane._trolley(sc)
    a = lead_motions.add(sc, "A", [core.Row("Boom", 0.0, math.radians(30))])
    b = lead_motions.add(sc, "B", [core.Row("Trolley", 0.0, 1.0)])
    lead_motions.add_child_row(sc, a, "B", 0.0, 100.0)
    with pytest.raises(RuntimeError) as why:
        lead_motions.add_child_row(sc, b, "A")
    print("\nAdd refuses:", why.value)
    # the bar's "Lead motion" field: the user picks "A" for a bar of B that ran something else
    lead_motions.add(sc, "C", [core.Row("Boom", 0.0, 0.1)])
    b = sc.fresing.lead_motions["B"]
    lead_motions.add_child_row(sc, b, "C")
    b.rows[-1].child = "A"                       # what prop_search writes (its update runs)
    print("B's rows:", [(r.kind, r.child or r.joint) for r in b.rows])
    print("row problem shown:", lead_motions.row_problem(sc, b.rows[-1], b))
    a, b = sc.fresing.lead_motions["A"], sc.fresing.lead_motions["B"]
    a.position = 100.0
    b.position = 50.0
    from fresing_render.blender import joints
    boom = joints.get_value(joints.find(sc, "Boom"))
    print(f"B's slider at 50 %: Boom stands at {math.degrees(boom):.2f} deg; the app's own values of B:",
          {k: round(v, 4) for k, v in lead_motions.values_at(b, 50.0).items()})
    print("B's usable joints (the Build keys these):", [j.name for j in lead_motions.usable(sc, b)])
    print("strip warnings of B:", lead_strip.warnings(sc, b))
    print("delete question for A:", lead_motions.delete_question(sc, "A"))
    an = sc.fresing.animations.add()
    an.name, an.fps = "L", "25"
    st = an.blocks.add()
    st.kind, st.duration, st.lead, st.lead_use_from = "LEAD", 2.0, "B", False
    res = animation.bake(sc, an)
    print("build warnings:", res.get("warnings"))
    cores = [lead_motions.to_core(m) for m in sc.fresing.lead_motions]
    kids = {c.name: i for i, c in enumerate(cores)}
    ids = {"Boom": 0, "Trolley": 1}
    motions = [page.motion_entry(c, ids, 0.0, ("", ""), kids) for c in cores]
    print("page twin of B at 50 %:", page.motion_values(motions, kids["B"], 50.0))
    assert lead_motions.row_problem(sc, b.rows[-1], b)
