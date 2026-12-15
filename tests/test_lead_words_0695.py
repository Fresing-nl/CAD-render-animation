"""Task 0695: lead motions from a joint in sight, and the words (0664 rows 6, 19; 0667 lead 3, 5, 7, 8) – on the test
crane, Blender as a Python module. The three clicks in the real window: ``tools/ui_test_lead_first.py``.
"""

import math
import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, joints, lead_motions, lead_strip, tour, ui_lead_motions  # noqa: E402
from fresing_render.blender.lessons import crane  # noqa: E402
from fresing_render.core import lead_motions as core  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def scene(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    tour._boom_joint(sc)
    crane._trolley(sc)
    lead_strip.STATE.update(refused="", warn_key=None, busy=None)
    lead_strip.REC.update(on="", events=[], at={})
    return sc


def test_the_first_one_is_called_lead_motion(scene):
    assert bpy.ops.fresing.lead_new() == {"FINISHED"}
    assert [m.name for m in scene.fresing.lead_motions] == ["Lead motion"]          # was "Lead motion 2"
    assert bpy.ops.fresing.lead_new() == {"FINISHED"}
    assert [m.name for m in scene.fresing.lead_motions] == ["Lead motion", "Lead motion 2"]


def test_the_plus_by_the_rows_lists_the_joints_and_adds_one(scene):
    assert bpy.ops.fresing.lead_new() == {"FINISHED"}
    names = [j.name for j in lead_motions.free_joints(scene)]
    assert "Boom" in names and "Trolley" in names
    assert ui_lead_motions.FRESING_MT_lead_pick_joint.bl_idname in dir(bpy.types)
    assert "SEARCH_ON_KEY_PRESS" in ui_lead_motions.FRESING_MT_lead_pick_joint.bl_options
    assert bpy.ops.fresing.lead_row_pick(joint="Boom") == {"FINISHED"}
    lm = lead_motions.active(scene)
    assert [r.joint for r in lm.rows] == ["Boom"] and lm.rows_index == 0
    assert bpy.ops.fresing.lead_row_pick(joint="No such joint") == {"CANCELLED"}
    assert len(lm.rows) == 1


def test_the_plus_makes_a_lead_motion_when_there_is_none(scene):
    assert bpy.ops.fresing.lead_row_pick(joint="Trolley") == {"FINISHED"}
    assert [m.name for m in scene.fresing.lead_motions] == ["Lead motion"]
    assert [r.joint for r in scene.fresing.lead_motions[0].rows] == ["Trolley"]


def test_a_loop_picked_in_the_bars_field_is_left_out_as_it_says(scene):
    """0667 lead 3, the proof's own case: A runs B; B's bar field set to A (what the search field writes)."""
    a = lead_motions.add(scene, "A", [core.Row("Boom", 0.0, math.radians(30))])
    b = lead_motions.add(scene, "B", [core.Row("Trolley", 0.0, 1.0)])
    lead_motions.add_child_row(scene, a, "B", 0.0, 100.0)
    lead_motions.add(scene, "C", [core.Row("Boom", 0.0, 0.1)])
    b = scene.fresing.lead_motions["B"]
    lead_motions.add_child_row(scene, b, "C")
    b.rows[-1].child = "A"
    assert lead_motions.row_problem(scene, b.rows[-1], b)           # the row says "left out" …
    a, b = scene.fresing.lead_motions["A"], scene.fresing.lead_motions["B"]
    a.position = 100.0
    boom = joints.get_value(joints.find(scene, "Boom"))
    b.position = 50.0
    assert joints.get_value(joints.find(scene, "Boom")) == pytest.approx(boom)      # … and is: Boom stays (was 15°)
    assert set(lead_motions.values_at(b, 50.0)) == {"Trolley"}
    assert [j.name for j in lead_motions.usable(scene, b)] == ["Trolley"]


def test_the_build_names_the_lead_motion_the_row_is_in(scene):
    """0667 lead 5: a child's joint gone – the Build said "the row 'Bolt 1' of 'All'", the row is in 'Bolts'."""
    kid = lead_motions.add(scene, "Bolts", [core.Row("Boom", 0.0, 0.2)])
    lead_motions.add_row(scene, kid, "Trolley")
    top = lead_motions.add(scene, "All", [core.Row("Boom", 0.0, 0.1)])
    lead_motions.add_child_row(scene, top, "Bolts", 0.0, 100.0)
    kid = scene.fresing.lead_motions["Bolts"]
    kid.rows[1].joint = "Bolt 1"                    # a joint a model update took away
    an = scene.fresing.animations.add()
    an.name, an.fps = "L", "25"
    st = an.blocks.add()
    st.kind, st.duration, st.lead, st.lead_use_from = "LEAD", 1.0, "All", False
    res = animation.bake(scene, an)
    said = [w for w in res.get("warnings", []) if "Bolt 1" in w]
    assert said and all("of 'Bolts'" in w for w in said), res.get("warnings")


def test_starting_record_bars_pushes_no_undo_step_and_the_count_says_slider(scene):
    lead_motions.add(scene, "Boom up", [core.Row("Boom", 0.0, 0.3)])
    comp = lead_motions.add(scene, "Set up")
    scene.fresing.lead_index = len(scene.fresing.lead_motions) - 1
    assert bpy.ops.fresing.lead_record_bars() == {"CANCELLED"}       # 0667 lead 7: was FINISHED = an empty step
    assert lead_strip.recording() == comp.name
    lead_strip.record_stop()
    assert ui_lead_motions.stop_recording_text(1) == "Stop recording (1 slider)"
    assert ui_lead_motions.stop_recording_text(3) == "Stop recording (3 sliders)"
