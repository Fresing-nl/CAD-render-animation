"""Task 0768, items 5, 7 and 8 (0758's and 0764's gaps, general words):

5 – "Only when the cable reaches it" kept the row's side: a wheel the route was drawn round on its underside (the only
    side it can be drawn round in the CAD pose) stayed under when the tick found the cable clear of it on both sides,
    and the wire ran through the arm until Flip side was pressed. The tick now takes the side that faces the straight
    run (``paths.approach_side``) – on ``tests/data/test_later.step`` the pulley's top.
7 – a drawn cable's notes named "the CAD cable" (it does not lie exactly on …, off the cable as drawn in CAD) although a
    drawn cable has none.
8 – a drum wire read from its far end: its sheaves' ratios follow the path, not the end it was read from; a ratio typed
    at a pose other than 0 is that ratio at every pose.
"""

import math
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
import fresing_render  # noqa: E402
import make_test_later as L  # noqa: E402
from fresing_render.blender import build, drawn, flex, hover, joints, paths  # noqa: E402

MM = 0.001
R = 0.012
LATER_STEP = os.path.join(HERE, "data", "test_later.step")
PULLEY_R = L.PULLEY_R * MM


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def load(folder, step):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    flex.forget()
    paths.forget()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(folder)
    assert bpy.ops.fresing.import_step(filepath=step, quality="draft") == {"FINISHED"}
    update()
    return sc


def named(sc, name):
    return next(o for o in sc.objects if o.get(build.PROP_NAME) == name)


def _cast_at(sc, o, d):
    dg = bpy.context.evaluated_depsgraph_get()
    return hover.cast(sc, dg, Vector(np.asarray(o, float) * MM), Vector(d).normalized())


@pytest.fixture()
def later(tmp_path):
    """The cable drawn from the START POST round the pulley's underside to the END POST (as test_paths_free_end)."""
    sc = load(tmp_path, LATER_STEP)
    ob, i, loc, n = _cast_at(sc, (L.START_X + 600.0, 0.0, L.LINE_Z), (-1, 0, 0))
    a = drawn.spot(ob, i, loc, n)
    ob, i, loc, n = _cast_at(sc, (L.END_X - 600.0, 0.0, L.LINE_Z), (1, 0, 0))
    b = drawn.spot(ob, i, loc, n)
    centre = np.array(L.NUMBERS["pulley_centre"]) * MM
    hit = centre + np.array((0.0, 0.0, PULLEY_R - R))
    item, notes = paths.draw_cable(sc, a, [(named(sc, "PULLEY"), hit, True)], b, name="Wire", diameter=2 * R)
    item.mbr = 0.1
    sc["notes_0768"] = list(notes)
    update()
    paths.refresh(sc, force=True)
    return sc


def wire(sc):
    return paths.find(sc, "Wire")


def pulley_index(sc):
    return next(k for k, c in enumerate(wire(sc).contacts) if c.name == "PULLEY")


# ---------------------------------------------------------------------------------------------------------------------
# 5 – the tick takes the side facing the straight run
# ---------------------------------------------------------------------------------------------------------------------

def test_the_tick_takes_the_side_facing_the_run_when_both_sides_are_clear(later, monkeypatch):
    k = pulley_index(later)
    under = int(wire(later).contacts[k].side)
    # the case of 0758: in the CAD pose the cable is clear of the wheel on both sides – the row's own side was kept
    monkeypatch.setattr(paths, "_lifted_in_cad", lambda scene, item, index: (True, True, 0.0))
    paths.set_reaches_later(later, wire(later), k, True)
    c = wire(later).contacts[k]
    assert paths.reaches_later(c)
    assert int(c.side) == -under, "the cable must go over the pulley's top, the side the straight run meets it"


def test_the_approach_side_is_the_pulleys_top(later):
    k = pulley_index(later)
    under = int(wire(later).contacts[k].side)
    paths.set_reaches_later(later, wire(later), k, True)
    assert paths.approach_side(later, wire(later), k) == -under
    assert int(wire(later).contacts[k].side) == -under


# ---------------------------------------------------------------------------------------------------------------------
# 7 – a drawn cable has no CAD cable
# ---------------------------------------------------------------------------------------------------------------------

def test_a_drawn_cables_notes_name_no_cad_cable(later):
    item = wire(later)
    assert item.drawn
    c = item.contacts[pulley_index(later)]
    with paths._quiet(c):
        c.gap = 0.05                            # 50 mm: a CAD cable this far off would be said
    paths._notes_of_joints(later, wire(later), {})
    c = wire(later).contacts[pulley_index(later)]
    assert "CAD cable" not in c.note, c.note
    words = paths._summary(later, wire(later), {"length": 9.0, "deviation": 0.001})
    assert not any("CAD" in w for w in words), words
    assert not any("CAD" in w for w in later["notes_0768"]), list(later["notes_0768"])
