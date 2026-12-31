"""Task 0620e: the Workshop tab's visible bits that are plain code – the tour's / PC check's workshop round the test
mill (``maker_workshop.set_up_test`` / ``check_test`` / ``test_cameras``), the clash check never sees it (owner's Q5),
the travel check lists it as a kept info line (owner's Q1). Blender as a Python module.

    ~/venv/bin/python -m pytest -q tests/test_maker_workshop_visible.py
"""

from __future__ import annotations

import os

import pytest
import steady

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import travel_check as core_tc  # noqa: E402

MILL = os.path.join(os.path.dirname(fresing_render.__file__), "data", "test_mill.step")


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _MW():
    from fresing_render.blender import maker_workshop
    return maker_workshop


@pytest.fixture(scope="module")
def mill_scene(tmp_path_factory):
    from fresing_render.blender import workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    _MW().forget()
    assert bpy.ops.fresing.import_step(filepath=MILL, quality="draft") == {"FINISHED"}
    sc = bpy.context.scene
    folder = str(tmp_path_factory.mktemp("ws"))
    # Count the same two operations as set_up_test, excluding the floor plan and machine placement.
    steps = {"walls": 0, "doors": 0}

    def counted(fn, part):
        def run(*args, **kwargs):
            count, result = steady.steps(lambda: fn(*args, **kwargs))
            steps[part] += count
            return result
        return run

    mw = _MW()
    with pytest.MonkeyPatch.context() as patch:
        for name, part in (("from_layer", "walls"), ("doors_from_layer", "doors"), ("set_opening", "doors")):
            patch.setattr(mw, name, counted(getattr(mw, name), part))
        mw.set_up_test(sc, folder)
    return sc, steps


def test_the_tours_workshop_round_the_mill(mill_scene):
    sc, steps = mill_scene
    MW = _MW()
    note = MW.check_test(sc)
    assert note.startswith("1 room 40.0 x 22.0 m, 4 walls, 1 roller door") and "the model in the room" in note
    assert 0 < steps["walls"] < 260_000, steps  # 177,015 steps (1032)
    assert 0 < steps["doors"] < 92_000, steps   # 63,393 steps
    ws = MW.get(sc)
    assert ws.rooms[0].lamps == "highbay" and ws.rooms[0].roof == "pitched"
    assert abs(ws.rooms[0].eaves - MW.TEST_EAVES) < 1e-6
    mx, my = MW.room_middle(sc)
    for root in MW.machine_roots(sc):
        t = root.matrix_world.translation
        assert abs(t.x - mx) < 1e-4 and abs(t.y - my) < 1e-4


def test_the_clash_check_never_sees_the_workshop(mill_scene):
    from fresing_render.blender import build, clash
    sc, _r = mill_scene
    names = {o.name for o in clash.objects(sc)}
    parts = {o.name for o in build.iter_parts(sc)}
    ws = {o.name for o in _MW().objects(sc).values()}
    lamp = _MW().lamp_object(sc)
    assert ws and not (ws & names) and not (ws & parts)
    assert lamp is not None and lamp.name not in names


def test_the_travel_check_lists_the_workshop_and_keeps_it(mill_scene):
    from fresing_render.blender import travel_check as TC
    sc, _r = mill_scene
    for target in core_tc.TARGETS:
        r = TC.check(sc, target)
        rows = [x for x in r.info if x.item.kind == "workshop"]
        assert len(rows) == 1 and "goes along" in rows[0].why, target
        assert not [x for x in r.listed if x.item.kind == "workshop"]
        assert [x for x in r.listed if x.item.kind == "floor_plan"]          # the plan under it: listed, as before
    n = len(_MW().objects(sc))
    a = TC.apply(sc, "page", "leave")
    assert len(_MW().objects(sc)) == n and not _MW().collection(sc).hide_render     # kept
    a.restore()
    assert core_tc.verdict(core_tc.Item("Workshop", "workshop", "own"), "page")[0] == "info"


def test_the_cameras_outside_and_inside(mill_scene):
    sc, _r = mill_scene
    keep = sc.camera
    out, inside = _MW().test_cameras(sc)
    assert sc.camera is keep
    bpy.context.view_layer.update()
    t = inside.matrix_world.translation
    assert abs(t.z - 1.7) < 1e-4
    room = _MW().W.layout(_MW().get(sc))[0]
    assert _MW()._inside((t.x, t.y), room.outline)                      # the inside camera stands in the room
    assert out.matrix_world.translation.z > _MW().TEST_EAVES                # the outside one sees the roof


def test_check_test_says_what_is_wrong(mill_scene):
    sc, _r = mill_scene
    MW = _MW()
    oid = MW.get(sc).openings[0].id
    was = MW.get(sc)
    MW.remove_opening(sc, oid)
    with pytest.raises(RuntimeError, match="openings"):
        MW.check_test(sc)
    MW.new_from(sc, was)
    MW.check_test(sc)
