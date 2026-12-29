"""Task 0532g: the panel rows and buttons of the second end (4 Motion > Cables and paths), pressed the way a script
presses them, on the invented lay line (tools/make_test_lay.py). What the cable then does: tests/test_second_end.py."""

import math
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))

import fresing_render  # noqa: E402
from fresing_render.blender import build, hover, joints, ops_paths, paths, second_end  # noqa: E402
from test_paths_panel import draw_panel  # noqa: E402

PIVOT = Vector((1.2, 2.0, 3.7))
OFF = 5.0


def part(sc, name):
    return next(o for o in sc.objects if o.get(build.PROP_NAME) == name)


def pose(sc, values):
    for name, x in values.items():
        joints.set_value(joints.find(sc, name), x)
    bpy.context.view_layer.update()


@pytest.fixture(scope="module")
def lay(tmp_path_factory):
    """The lay line, the quadrant with its joints; the place clicked in its groove."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path_factory.mktemp("second_end_panel"))
    assert bpy.ops.fresing.import_step(filepath=os.path.join(HERE, "data", "test_lay.step"),
                                       quality="draft") == {"FINISHED"}
    made = paths.set_up_lay_line(sc)
    q = part(sc, "QUADRANT.ASM")
    for n, ax in (("across", (0, -1, 0)), ("aft", (-1, 0, 0)), ("up", (0, 0, 1))):
        joints.create(sc, "SLIDE", [q], PIVOT, Vector(ax), name=n)
    bpy.context.view_layer.update()
    a = math.radians(60.0)
    o = PIVOT + Vector((-2.7 * math.sin(a), 0, 2.7 * math.cos(a)))
    ob, _i, loc, _n = hover.cast(sc, bpy.context.evaluated_depsgraph_get(), o, Vector((math.sin(a), 0, -math.cos(a))))
    yield {"sc": sc, "cable": made["cable"], "joint": made["joint"], "ob": ob, "point": tuple(loc)}
    fresing_render.unregister()


def cable(lay):
    return paths.find(lay["sc"], lay["cable"])


def holder_row(lay) -> list:
    """Choose the last wheel and draw the panel."""
    it = cable(lay)
    it.contacts_index = paths._wheel_indices(it)[-1]
    return draw_panel()[0]


def refused(op, match, **kw):
    with pytest.raises(RuntimeError, match=match):
        op(**kw)


# (the tests run in this order and build on each other: one scene)

def test_nothing_typed(lay):
    texts = draw_panel()[0]
    assert "Second end: stays on board" in texts and "Set…" in texts
    assert "Add a wheel it reaches later" not in texts and "Hold the end here" not in holder_row(lay)


def test_comes_off_and_stays(lay):
    refused(bpy.ops.fresing.cable_end_off, "are wound on", metres=1.0e4)
    assert cable(lay).a_off_at < 0.0
    assert bpy.ops.fresing.cable_end_off(metres=OFF) == {"FINISHED"}
    assert cable(lay).a_off_at == pytest.approx(OFF)
    texts = draw_panel()[0]
    assert "The end comes off after" in texts and "5.0 m" in texts and "Add a wheel it reaches later" in texts
    assert bpy.ops.fresing.cable_end_off(stays=True) == {"FINISHED"}
    assert cable(lay).a_off_at < 0.0 and "Second end: stays on board" in draw_panel()[0]
    assert bpy.ops.fresing.cable_end_off(metres=OFF) == {"FINISHED"}


def test_a_wheel_it_reaches_later(lay):
    n = len(cable(lay).contacts)
    away = tuple(2.0 * np.array(PIVOT) - np.array(lay["point"]))      # (through the pivot: no groove there)
    refused(bpy.ops.fresing.cable_wheel_later, "is not round where it was clicked", part=lay["ob"].name, point=away)
    assert bpy.ops.fresing.cable_wheel_later() == {"CANCELLED"} and "click" in lay["sc"].fresing.last_message
    assert len(cable(lay).contacts) == n
    assert bpy.ops.fresing.cable_wheel_later(part=lay["ob"].name, point=lay["point"]) == {"FINISHED"}
    assert len(cable(lay).contacts) == n + 1 and paths.reaches_later(cable(lay).contacts[n])
    op = ops_paths.FRESING_OT_cable_wheel_later
    assert op.refuse(None, bpy.context, cable(lay).part).startswith("is the cable itself")
    assert op.refuse(None, bpy.context, lay["ob"]) == ""


def test_hold_and_hold_no_more(lay):
    sc = lay["sc"]
    pose(sc, {"across": 2.0, "aft": 4.2, "up": -3.2})
    assert "Hold the end here" in holder_row(lay)
    refused(bpy.ops.fresing.cable_hold_end, "still on the drum or carousel")
    it = cable(lay)                                                  # where the end lies on the quadrant
    res = paths._solve_item(sc, it, paths._rel_now(it, paths._inputs_of(it)[1])[None])
    k = paths._wheel_indices(it).index(it.contacts_index)
    s = res["s"][0] * res["scale"]
    lo, n = int(res["first"][k]), int(res["counts"][k])
    pay = OFF + float(s[lo] + 0.12 * (s[lo + n - 1] - s[lo]))
    pose(sc, {lay["joint"]: pay})
    assert bpy.ops.fresing.cable_hold_end() == {"FINISHED"}
    assert second_end.state(sc, cable(lay)) == "HELD"
    texts = holder_row(lay)
    assert any(t.startswith("Holds the end from ") for t in texts) and "Hold the end here" not in texts
    assert any(t.startswith("Vessel goes on: ") and t.endswith(" m") for t in texts)
    pose(sc, {lay["joint"]: 0.0})                                    # not held in the pose shown: the row stays
    back = holder_row(lay)                                           # (the bend at the roller it runs over again has words too)
    assert "Vessel goes on: –" in back and any(t.startswith("Holds the end from ") for t in back)
    pose(sc, {lay["joint"]: pay})


def test_the_vessels_tick_is_grey_when_weather_sails(lay):
    """0865a finding 13: with the vessel speed of Weather & time the tick did nothing and said nothing."""
    sc = lay["sc"]
    f, it = sc.fresing, cable(lay)
    before = (it.sea_speed, f.vessel_work.mode, f.weather.vessel_speed)
    assert it.b_kind == "SEA" and second_end.idle_tick(sc, it) == ""
    rows = len(holder_row(lay))
    try:
        f.vessel_work.mode, f.weather.vessel_speed = "AHEAD", 2.0
        cable(lay).sea_speed = "WEATHER"
        assert second_end.idle_tick(sc, cable(lay)) == "Weather & time"
        texts = holder_row(lay)
        assert "Weather & time" in texts and "Goes on by itself" in texts
        f.weather.vessel_speed = 0.0                                  # it does not sail: the tick works
        assert second_end.idle_tick(sc, cable(lay)) == "" and "Weather & time" not in holder_row(lay)
    finally:
        cable(lay).sea_speed, f.vessel_work.mode, f.weather.vessel_speed = before
    assert len(holder_row(lay)) == rows


def test_a_cable_short_by_millimetres_is_not_warned(lay):
    """0865a finding 13: "is 0.00 m too short"."""
    from fresing_render.blender import paths_sea
    from fresing_render.core import catenary as C

    def said(short):
        sea = {"kind": np.array([C.STRETCHED]), "excess": np.array([-short]), "steep": np.array([False]),
               "kink": np.array([0.0]),
               "short": np.array([False]), "a": np.array([0.0]), "h": np.array([20.0]), "suspended": np.array([30.0])}
        return [t for _f, t in paths_sea._notes(cable(lay), sea, np.array([True]))]

    assert said(0.001) == [] and said(0.0099) == []
    assert said(0.012)[0].startswith("is 0.012 m too short") and said(1.5)[0].startswith("is 1.50 m too short")
    assert not paths_sea.stretched({"kind": C.STRETCHED, "excess": -0.004})
    assert paths_sea.stretched({"kind": C.STRETCHED, "excess": -0.02}) and paths_sea.stretched({"kind": C.STRETCHED})


def test_let_go_of_the_held_end_from_the_start(lay):
    it = cable(lay)
    assert bpy.ops.fresing.cable_let_go(which="A") == {"FINISHED"}
    it = cable(lay)
    holder = second_end.holder_index(it)
    assert paths.let_go_frame(it, "a") >= 0 and paths.let_go_frame(it, str(holder)) >= 0
    assert "The start stays where it was from frame" in " ".join(draw_panel()[0])
    assert bpy.ops.fresing.cable_let_go(which="A", hold=True) == {"FINISHED"}
    assert paths.let_go_frame(cable(lay), "a") < 0


def test_unhold(lay):
    holder_row(lay)
    assert bpy.ops.fresing.cable_hold_end(release=True) == {"FINISHED"}
    assert second_end.holder_index(cable(lay)) < 0 and "Hold the end here" in holder_row(lay)
