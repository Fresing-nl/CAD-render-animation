"""Task 0768 (0757 gap 10, 0758, 0764): Add drum on the invented winch of tests/data/test_carried.step – WINCH.ASM
holds the barrel, its flanges and shaft, the frame and the motor side by side (the drum is no sub-assembly of its own);
the CAD wire WINCH WIRE lies half a turn round the barrel and runs over the LEAD SHEAVE down to the WIRE POST.

* the drum's joint turns only barrel, flanges and shaft – never the winch's frame and motor (before: the whole winch);
* a click on a flange or on the wound wire finds the barrel (before: a wrong drum, quietly);
* after "From CAD cable" the wire keeps its path and its end on the post with no second read (before: its end was
  lost and the fleet angle read 90°)."""
import math
import os
import sys

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
import fresing_render  # noqa: E402
import make_test_carried as M  # noqa: E402
from fresing_render.blender import build, flex, joints, paths, spool  # noqa: E402

STEP = os.path.join(HERE, "data", "test_carried.step")
AXIS = (Vector((M.WINCH_O[0], M.WINCH_O[1], M.AXIS_Z)) * 0.001, Vector((0.0, 1.0, 0.0)))


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def load(folder):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    flex.forget()
    paths.forget()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(folder)
    assert bpy.ops.fresing.import_step(filepath=STEP, quality="draft") == {"FINISHED"}
    bpy.context.view_layer.update()
    return sc


def named(sc, name, k=0):
    return [o for o in sc.objects if o.get(build.PROP_NAME) == name][k]


def wire(sc):
    it = paths.add_cable(sc, "Winch wire")
    paths.read_cad(sc, it, named(sc, "WINCH WIRE"))
    return paths.find(sc, "Winch wire")


def names(objs):
    return sorted(o.get(build.PROP_NAME) or o.name for o in objs)


@pytest.mark.parametrize("click", ["WINCH BARREL", "DRUM FLANGE", "WINCH WIRE"])
def test_add_drum_turns_only_the_drum_and_keeps_the_wire(tmp_path, click):
    sc = load(tmp_path)
    it = wire(sc)
    # read from the drum's end although the CAD tube starts at the post (item 8): paying out leaves the drum
    assert it.a_kind == "WHEEL" and it.contacts[0].name == "WINCH BARREL" and it.b_part.get(build.PROP_NAME) == "WIRE POST"
    frame, motor = named(sc, "WINCH FRAME"), named(sc, "WINCH MOTOR")
    frame_at, motor_at = frame.matrix_world.copy(), motor.matrix_world.copy()
    sp = spool.add(sc, "DRUM", named(sc, click), "Winch wire", axis=AXIS)
    assert sp.part.get(build.PROP_NAME) == "WINCH BARREL"
    j = joints.find(sc, sp.joint)
    assert names(joints.members(j)) == ["DRUM FLANGE", "DRUM FLANGE", "DRUM SHAFT", "WINCH BARREL"]
    # (the cable's own barrel joint gave way; the other is the lead sheave's)
    assert sorted(x.name for x in sc.fresing.joints if x.kind == "ROTATE") == sorted([j.name, "LEAD SHEAVE rotate"])
    joints.set_value(j, math.radians(90.0))
    bpy.context.view_layer.update()
    assert (frame.matrix_world.translation - frame_at.translation).length < 1e-6
    assert (motor.matrix_world.translation - motor_at.translation).length < 1e-6
    # the wire: off the drum, its end still on the post, a path, the fleet angle of a wire 2 m from a 1 m drum
    it = paths.find(sc, "Winch wire")
    assert it.a_kind == "SPOOL" and it.b_kind == "FIXED" and it.b_part.get(build.PROP_NAME) == "WIRE POST"
    assert paths._usable(sc, it)
    lo, hi = spool.fleet(sc, sp)
    want = math.atan2(0.5 * M.BARREL_L * 0.001, (M.WINCH_O[0] - M.SHEAVE_X) * 0.001)
    assert max(lo, hi) == pytest.approx(want, abs=math.radians(0.5))


def test_remove_leaves_the_winch_as_it_was(tmp_path):
    sc = load(tmp_path)
    wire(sc)
    winch = named(sc, "WINCH.ASM")
    before = names(o for o in sc.objects if o.parent == winch)
    sp = spool.add(sc, "DRUM", named(sc, "WINCH BARREL"), "Winch wire", axis=AXIS)
    jname = sp.joint
    spool.remove(sc, spool.index_of(sc, sp))
    bpy.context.view_layer.update()
    assert joints.find(sc, jname) is None
    assert names(o for o in sc.objects if o.parent == winch) == before
    it = paths.find(sc, "Winch wire")
    assert paths._usable(sc, it) and [c.name for c in it.contacts] == ["WINCH BARREL", "LEAD SHEAVE"]
    assert it.a_kind == "WHEEL" and it.b_part.get(build.PROP_NAME) == "WIRE POST"


def test_a_click_on_a_wire_with_no_drum_under_it_is_refused(tmp_path):
    sc = load(tmp_path)
    it = paths.add_cable(sc, "Carried")
    paths.read_cad(sc, it, named(sc, "WINCH WIRE"))
    # (task 0845b: the click's axis may be a bad one – the drum its start lies on is found all the same)
    assert spool.add(sc, "DRUM", named(sc, "WINCH WIRE"), "Carried", axis=(Vector((0, 0, 0)), Vector((0, 0, 1)))).part \
        == named(sc, "WINCH BARREL")
    spool.remove(sc, 0)
    named(sc, "WINCH BARREL")[build.PROP_NAME] = "WOUND WIRE"   # … and only a coil, no drum in it
    with pytest.raises(spool.SpoolError, match="is the wire, not the drum"):
        spool.add(sc, "DRUM", named(sc, "WINCH WIRE"), "Carried", axis=(Vector((0, 0, 0)), Vector((0, 0, 1))))


# ---------------------------------------------------------------------------------------------------------------------
# item 8 (0764): a drum wire whose CAD tube starts at its far end. Read post -> drum, paying out moved the wire towards
# the drum, and after Add drum turned the reading round, the lead sheave's own joint (coupled by the app) was said to
# "turn the other way … left as it is".
# ---------------------------------------------------------------------------------------------------------------------

def _sheave_turn_per_metre(sc):
    """Degrees the lead sheave turns about +Y for 1 m paid out."""
    it = paths.find(sc, "Winch wire")
    lead = joints.find(sc, it.joint)
    c = next(c for c in it.contacts if c.name == "LEAD SHEAVE")
    j = joints.find(sc, c.joint)
    joints.set_value(lead, 0.0)
    bpy.context.view_layer.update()
    v0 = joints.get_value(j)
    joints.set_value(lead, 1.0)
    bpy.context.view_layer.update()
    turn = math.degrees(joints.get_value(j) - v0) * float(j.frame.matrix_world.col[2][1])
    joints.set_value(lead, 0.0)
    bpy.context.view_layer.update()
    return turn


def _own_sheave_joint(sc):
    sh = named(sc, "LEAD SHEAVE")
    with joints._batch(sc, objs=[sh]):
        joints.create(sc, "ROTATE", [sh], Vector((M.SHEAVE_X, M.WINCH_O[1], M.SHEAVE_Z)) * 0.001,
                      Vector((0.0, 1.0, 0.0)), name="Sheave own")
    bpy.context.view_layer.update()


def test_a_drum_wire_read_from_its_far_end_pays_out_off_the_drum(tmp_path):
    sc = load(tmp_path)
    _own_sheave_joint(sc)
    it = wire(sc)
    assert it.a_kind == "WHEEL" and it.contacts[0].name == "WINCH BARREL"
    # paid out, the wire leaves the drum: on the sheave's top it runs -x, so the sheave turns about -Y
    want = -360.0 / (2.0 * math.pi * (M.SHEAVE_R + 0.5 * M.WIRE_D) * 0.001)
    assert _sheave_turn_per_metre(sc) == pytest.approx(want, rel=0.02)
    c = next(c for c in paths.find(sc, "Winch wire").contacts if c.name == "LEAD SHEAVE")
    assert c.joint == "Sheave own" and c.coupled and not c.made_joint and c.note == ""
    spool.add(sc, "DRUM", named(sc, "WINCH BARREL"), "Winch wire", axis=AXIS)
    assert _sheave_turn_per_metre(sc) == pytest.approx(want, rel=0.02)
    c = next(c for c in paths.find(sc, "Winch wire").contacts if c.name == "LEAD SHEAVE")
    assert "other way" not in c.note and c.coupled


def test_a_ratio_typed_at_a_pose_other_than_0_is_that_ratio_at_every_pose(tmp_path):
    sc = load(tmp_path)
    _own_sheave_joint(sc)
    it = wire(sc)
    lead = joints.find(sc, it.joint)
    j = joints.find(sc, "Sheave own")
    joints.set_value(lead, 2.0)
    bpy.context.view_layer.update()
    j.couple_ratio = 0.25                       # typed in 4 Motion > Joints with 2 m paid out
    bpy.context.view_layer.update()
    j = joints.find(sc, "Sheave own")
    assert joints.offset(j) == 0.0
    for metres in (2.0, 0.0, -1.0):
        joints.set_value(lead, metres)
        bpy.context.view_layer.update()
        assert math.degrees(joints.get_value(joints.find(sc, "Sheave own"))) == pytest.approx(250.0 * metres, abs=0.01)
