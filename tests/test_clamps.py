"""Task 0558 (0550 row 12, owner's pick P6 (b)): a step's value cut by its joint's limit is said in words.

On the test crane (tests/data), Blender as a Python module: the boom with Limits on (Max 10°) and a step to 30° →
Build keeps one line for the step's box and the joint's row ("Clamped by the joint's limit at 10° – the step takes
'Boom' to 30°") and adds it to the Build's warnings; a step within its limits gives none; a pose and a Lead motion
step that ask too much say it too; another animation built shows nothing of it. (G-code: tests/test_gcode.py.)
"""

import math
import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, clamps, joints, lead_motions, states, tour  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")
DEG = math.radians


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
    j = joints.find(sc, "Boom")
    j.use_limits = True
    j.rot_min, j.rot_max = DEG(-5), DEG(10)
    return sc


def anim(sc, to_deg, name="Boom up"):
    a = sc.fresing.animations.add()
    a.name, a.fps, a.tail = name, "25", 0.0
    tour._joint_step(a, "Boom", 0.0, 2.0, DEG(to_deg))
    return a


def test_a_step_beyond_the_limit_says_so(scene):
    sc = scene
    a = anim(sc, 30)
    r = animation.bake(sc, a)
    b = a.blocks[0]
    lines = clamps.for_step(sc, b)
    assert len(lines) == 1, lines
    assert lines[0].startswith("Clamped by the joint's limit at 10") and "'Boom' to 30" in lines[0], lines
    assert "CNC machine" not in lines[0]                           # not a program
    assert clamps.for_joint(sc, "Boom").startswith("Clamped at 10"), clamps.for_joint(sc, "Boom")
    assert any("Clamped by the joint's limit" in w for w in r["warnings"]), r["warnings"]
    sc.frame_set(51)
    assert joints.get_value(joints.find(sc, "Boom")) == pytest.approx(DEG(10), abs=1e-4)   # it really stops there
    animation.clear_keys(sc, forget=True)
    assert clamps.for_joint(sc, "Boom") == "" and clamps.for_step(sc, b) == []    # nothing built: nothing said


def test_within_the_limits_nothing_is_said(scene):
    sc = scene
    a = anim(sc, 8)
    r = animation.bake(sc, a)
    assert clamps.for_step(sc, a.blocks[0]) == []
    assert clamps.for_joint(sc, "Boom") == ""
    assert not any("Clamped" in w for w in r["warnings"])


def test_a_pose_beyond_the_limit_says_so(scene):
    sc = scene
    j = joints.find(sc, "Boom")
    j.use_limits = False
    joints.set_value(j, DEG(40))
    pose = states.save_pose(sc, "High")
    joints.set_value(j, 0.0)
    j.use_limits = True
    a = sc.fresing.animations.add()
    a.name, a.fps, a.tail = "Pose", "25", 0.0
    b = a.blocks.add()
    b.kind, b.pose, b.start, b.duration = "POSE", pose.name, 0.0, 1.0
    animation.bake(sc, a)
    lines = clamps.for_step(sc, b)
    assert len(lines) == 1 and "'Boom' to 40" in lines[0], lines


def test_a_lead_motion_beyond_the_limit_says_so(scene):
    sc = scene
    j = joints.find(sc, "Boom")
    lm = lead_motions.add(sc, "Lift")
    r = lead_motions.add_row(sc, lm, "Boom")
    r["v0"], r["v1"] = 0.0, DEG(25)
    a = sc.fresing.animations.add()
    a.name, a.fps, a.tail = "Lead", "25", 0.0
    b = lead_motions.add_step(sc, a, lm, 0.0, 100.0, start=0.0, seconds=2.0)
    animation.bake(sc, a)
    lines = clamps.for_step(sc, b)
    assert len(lines) == 1 and "at 10" in lines[0] and "'Boom' to 25" in lines[0], lines
    assert j.name == "Boom"


def test_another_animation_built_shows_none_of_it(scene):
    sc = scene
    a = anim(sc, 30)
    animation.bake(sc, a)
    assert clamps.for_joint(sc, "Boom")
    other = anim(sc, 5, name="Small")
    animation.bake(sc, other)
    assert clamps.for_joint(sc, "Boom") == ""


# ---------------------------------------------------------------------------
# task 0558 (0550 row 14): the trolley rests on the boom – "Sits on" offered after a new joint
# ---------------------------------------------------------------------------

def _trolley_joint(sc, base=None):
    from mathutils import Vector
    t = tour._ob(sc, "TROLLEY.ASM")
    return joints.create(sc, "SLIDE", [t], t.matrix_world.translation.copy(), Vector((1, 0, 0)), base=base,
                         name="Trolley")


def test_a_trolley_joint_on_its_own_is_offered_to_sit_on_the_boom(scene):
    sc = scene                                   # the fixture made the boom joint
    j = _trolley_joint(sc)
    hints = joints.note_rests(sc, j)
    assert len(hints) == 1, hints
    h = hints[0]
    boom_asm = tour._ob(sc, "BOOM.ASM")
    assert h["sitter"] == "Trolley" and h["onto"] == boom_asm.name, h
    assert "TROLLEY" in h["text"] and "rests on" in h["text"], h["text"]
    assert joints.rest_hints_for(sc, j) and joints.rest_hints_for(sc, joints.find(sc, "Boom"))
    assert bpy.ops.fresing.joint_sits_on(joint="Trolley", onto=h["onto"]) == {"FINISHED"}
    assert j.base == boom_asm
    assert joints.rest_hints_for(sc, j) == []                      # done: the line goes
    b = joints.find(sc, "Boom")                                     # …and the trolley rides the boom up now
    p0 = tour._ob(sc, "TROLLEY").matrix_world.translation.copy()
    joints.set_value(b, DEG(10))
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()
    assert (tour._ob(sc, "TROLLEY").matrix_world.translation - p0).length > 0.05
    assert joints.rest_hints(sc, j) == []


def test_a_boom_joint_made_after_the_trolley_offers_the_same(scene):
    sc = scene
    joints.remove(sc, joints.find(sc, "Boom"))
    assert joints.find(sc, "Boom") is None
    t = _trolley_joint(sc)
    b = tour._boom_joint(sc)
    hints = joints.note_rests(sc, b)
    assert [h["sitter"] for h in hints] == ["Trolley"], hints
    assert joints.rest_hints_for(sc, t)


def test_a_trolley_that_sits_on_the_boom_gets_no_line(scene):
    sc = scene
    j = _trolley_joint(sc, base=tour._ob(sc, "BOOM.ASM"))
    assert joints.note_rests(sc, j) == []
