"""Task 0694 (user tests 0664 row 15): the joint's value row says which way + is ("+ = up"). Before, nothing said it:
a boom joint picked on its pin face went DOWN at +30°. The words (``ui_motion.plus_words``, plain maths) and the
crane's boom both ways round, a slide, and the panel drawing it. Test crane, Blender as a Python module."""

import math
import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import joints, tour, ui_motion  # noqa: E402

CRANE_A = os.path.join(os.path.dirname(__file__), "data", "test_crane_a.step")
W = ui_motion.plus_words


def test_the_words():
    assert W("ROTATE", (0, -1, 0), (0, 0, 0), (5, 0, 0)) == "up"          # an arm along +X about -Y: tip goes up
    assert W("ROTATE", (0, 1, 0), (0, 0, 0), (5, 0, 0)) == "down"
    assert W("ROTATE", (0, 0, 1), (0, 0, 0), (5, 0, 0)) == "left seen from above"
    assert W("ROTATE", (0, 0, -1), (0, 0, 0), (5, 0, 0)) == "right seen from above"
    assert W("ROTATE", (0, 0, 1), (0, 0, 0), (0, 0, 0)) == "left seen from above"   # turning about its own middle
    assert W("ROTATE", (1, 0, 0), (0, 0, 0), (1, 0, 0)) == ""                  # on its axis, axis lying: nothing
    assert W("SLIDE", (0, 0, 1)) == "up" and W("SLIDE", (0, 0, -1)) == "down"
    assert W("SLIDE", (1, 0, 0)) == "to +X" and W("SLIDE", (0, -1, 0.2)) == "to -Y"
    assert W("ROTATE", (1, 0, 0), (0, 0, 0), (0, 3, 0)) == "up"             # a cover hinged along X, lying along +Y


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    return sc


def tip_z(sc):
    """The height of the boom's far end (its origin is at the pin)."""
    bpy.context.view_layer.update()
    ob = tour._ob(sc, "BOOM")
    return max((ob.matrix_world @ Vector(c) for c in ob.bound_box), key=lambda p: p.x).z


def test_the_boom_says_up_and_does_go_up(scene):
    sc = scene
    j = tour._boom_joint(sc)                       # the tour flips its axis so + turns the boom up
    assert ui_motion.plus_way(sc, j) == "+ = up"
    z0 = tip_z(sc)
    joints.set_value(j, math.radians(10))
    assert tip_z(sc) > z0 + 0.01
    assert ui_motion.plus_way(sc, j) == "+ = up"   # (also when it stands at 10°: read again from where it is now)
    joints.set_value(j, 0.0)


def test_a_boom_picked_the_other_way_says_down(scene):
    """The user tests' case: the pin face gave the axis along +Y, and +30° turned the boom down – now it says so."""
    sc = scene
    pin = tour._ob(sc, "BOOM.PIN")
    origin, direction, _d = joints.axis_from_hit(pin, 0, Vector(tour.CRANE_PIVOT) + Vector((0, 0, tour.CRANE_PIN_R)),
                                                 Vector((0, 0, 1)))
    if direction.y < 0:
        direction = -direction
    j = joints.create(sc, "ROTATE", [tour._ob(sc, "BOOM.ASM")], origin, direction, ref=pin, name="Boom")
    assert ui_motion.plus_way(sc, j) == "+ = down"
    z0 = tip_z(sc)
    joints.set_value(j, math.radians(10))
    assert tip_z(sc) < z0 - 0.01
    joints.set_value(j, 0.0)


def test_a_slide_and_the_panel(scene):
    sc = scene
    tour._boom_joint(sc)
    t = tour._ob(sc, "TROLLEY.ASM")
    j = joints.create(sc, "SLIDE", [t], t.matrix_world.translation.copy(), Vector((1, 0, 0)),
                      base=tour._ob(sc, "BOOM.ASM"), name="Trolley")
    assert ui_motion.plus_way(sc, j) == "+ = to +X"
    ops = bpy.ops.fresing.joint_plus_way.get_rna_type()
    assert "positive value" in ops.description
