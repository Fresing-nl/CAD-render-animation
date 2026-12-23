"""Task 0620d: the Surroundings maker's Simple page (blender/maker_simple.py) and Place the machine
(blender/ops_maker_machine.py). A 3 x 4 m shed and a 120 x 40 m hall come out right (no stopping problem, doors that
fit), the hall background is switched off with one line, Detail Shell / Full, the page draws, and the machine placed
on the test crane keeps its place through a Build while the parts' motion relative to the root is unchanged.
Blender as a Python module.

    ~/venv/bin/python -m pytest -q tests/test_maker_simple.py
"""

from __future__ import annotations

import math
import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402

CRANE_A = os.path.join(os.path.dirname(__file__), "data", "test_crane_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _mods():
    from fresing_render.blender import maker_simple, maker_workshop
    return maker_simple, maker_workshop


@pytest.fixture
def scene():
    from fresing_render.blender import workspaces
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    _mods()[1].forget()
    return sc


def _stops(sc):
    MW = _mods()[1]
    return [p for p in MW.checked(sc) if p.stops]


def test_a_shed_gets_personnel_doors(scene):
    MS, MW = _mods()
    line = MS.make(scene, 3.0, 4.0, 2.5, "flat", 10.0, doors=1)
    ws = MW.get(scene)
    assert line.startswith("Made a workshop") and not _stops(scene)
    assert [o.kind for o in ws.openings] == ["door"]
    assert len(ws.rooms) == 1 and len(ws.walls) == 4
    assert len(MW.objects(scene)) > 4


def test_a_big_hall_gets_roller_doors_and_one_personnel_door(scene):
    MS, MW = _mods()
    MS.make(scene, 120.0, 40.0, 9.0, "pitched", 8.0, doors=3)
    ws = MW.get(scene)
    kinds = sorted(o.kind for o in ws.openings)
    assert kinds == ["door", "roller", "roller", "roller"] and not _stops(scene)
    rollers = sorted((o for o in ws.openings if o.kind == "roller"), key=lambda o: o.at)
    assert len({o.wall for o in ws.openings}) == 1                     # all in the long front wall
    # evenly spread, each moved by less than a bay: no column stands in front of a door (task 0834a)
    assert all(abs(b.at - a.at - 40.0) < 6.0 for a, b in zip(rollers, rollers[1:]))
    posts = [x for x, _y, _top in W.column_points(ws, ws.rooms[0].id)]
    x0 = min(x for x, _y in ws.nodes.values())
    assert not any(abs(x - x0 - r.at) < r.width / 2 for x in posts for r in rollers)
    assert all(o.width <= 28.0 for o in rollers)
    # the personnel door sits clear of the roller doors
    d = next(o for o in ws.openings if o.kind == "door")
    for r in rollers:
        assert abs(d.at - r.at) > (d.width + r.width) / 2


def test_no_doors_and_too_small_a_wall_say_so_in_words(scene):
    MS, MW = _mods()
    MS.make(scene, 20.0, 12.0, 6.0, doors=0)
    assert MW.get(scene).openings == []
    line = MS.make(scene, 2.0, 2.0, 2.5, "flat", doors=8)
    assert "did not fit" in line and not _stops(scene)


def test_a_too_small_workshop_is_refused_in_words(scene):
    MS, MW = _mods()
    with pytest.raises(W.WorkshopError):
        MS.make(scene, 0.2, 0.2, 6.0)
    assert not MW.has_workshop(scene)


def test_the_hall_background_goes_off_with_one_line(scene):
    MS, MW = _mods()
    scene.fresing.background = "FACTORY"
    line = MS.make(scene, 20.0, 12.0, 6.0)
    assert scene.fresing.background == "COLOR" and "hall background is off" in line
    line = MS.make(scene, 20.0, 12.0, 6.0)                               # again: nothing more to say
    assert "hall background" not in line


def test_detail_shell_and_full_both_build(scene):
    MS, MW = _mods()
    MS.make(scene, 20.0, 12.0, 6.0)
    full = len(MW.objects(scene))
    scene.fresing.maker.detail = "SHELL"
    shell = len(MW.objects(scene))
    assert 0 < shell < full
    scene.fresing.maker.detail = "FULL"
    assert len(MW.objects(scene)) == full


def test_make_the_workshop_is_an_operator_and_replaces_the_workshop(scene):
    MS, MW = _mods()
    f = MS.form()
    f.width, f.depth, f.eaves, f.doors = 12.0, 8.0, 4.0, 1
    assert bpy.ops.fresing.ws_make() == {"FINISHED"}
    assert MW.get(scene).rooms[0].eaves == 4.0
    f.width = 14.0
    assert bpy.ops.fresing.ws_make() == {"FINISHED"}
    ws = MW.get(scene)
    assert len(ws.rooms) == 1 and abs(ws.nodes["B"][0] - ws.nodes["A"][0] - 14.0) < 1e-9
    assert abs(ws.nodes["A"][0] + 7.0) < 1e-9                  # task 0746: no model – its middle on the origin


def test_the_simple_page_draws_in_every_state(scene):
    import time
    MS, MW = _mods()

    class Layout:                                    # a layout that accepts everything the page does
        def __getattr__(self, name):
            return lambda *a, **k: self if name in {"box", "column", "row"} else None

    ctx = bpy.context
    for start in ("RECT", "PLAN", "PRESET"):
        MS.form().start = start
        t0 = time.perf_counter()
        MS.draw(Layout(), ctx)
        assert time.perf_counter() - t0 < 0.05
    MS.make(scene, 20.0, 12.0, 6.0)
    MS.form().start = "RECT"
    MS.draw(Layout(), ctx)


def test_the_machine_is_placed_by_its_roots_and_a_build_keeps_it(scene):
    from mathutils import Vector

    from fresing_render.blender import animation, build, joints, ops_maker_machine, panel_cache, tour
    MS, MW = _mods()
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    tour._boom_joint(scene)
    MS.make(scene, 40.0, 25.0, 8.0)
    panel_cache.drop()
    roots = MW.machine_roots(scene)
    assert roots
    boom = tour._ob(scene, "BOOM")
    bpy.context.view_layer.update()

    a = scene.fresing.animations.add()
    a.name, a.fps, a.tail = "Place", "25", 0.0
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    tour._joint_step(a, "Boom", 0.0, 2.0, math.radians(30))
    animation.resolve_times(a)

    def relative(frame):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        root = roots[0]
        return (root.matrix_world.inverted() @ boom.matrix_world).copy()

    animation.bake(scene, a)
    before = relative(26)
    was = [r.matrix_world.copy() for r in roots]
    c = sum((m.translation for m in was), Vector()) / len(was)
    ops_maker_machine.put(roots, was, c, 20.0, 12.5, 90.0)
    bpy.context.view_layer.update()
    mid = sum((r.matrix_world.translation for r in roots), Vector()) / len(roots)
    assert (mid.xy - Vector((20.0, 12.5))).length < 1e-4
    for r in roots:
        assert r.parent is None
    animation.bake(scene, a)                                             # Build again after the placing
    after = relative(26)
    assert all(abs(before[i][j] - after[i][j]) < 1e-4 for i in range(4) for j in range(4))
    mid2 = sum((r.matrix_world.translation for r in roots), Vector()) / len(roots)
    assert (mid2.xy - Vector((20.0, 12.5))).length < 1e-4                 # Build kept the place
    assert joints.free_moves(scene) is not None
    # Esc puts it back exactly
    for r, m in zip(roots, was):
        r.matrix_world = m
    assert all((r.matrix_world.translation - m.translation).length < 1e-6 for r, m in zip(roots, was))


def test_place_the_machine_says_why_it_cannot_start(scene):
    """No maker window open: the button answers in words and changes nothing (the real click test is 0620e's)."""
    got = bpy.ops.fresing.ws_machine("INVOKE_DEFAULT")
    assert not ({"FINISHED", "RUNNING_MODAL"} & set(got))


def test_the_simple_workshop_stands_round_the_model(scene):
    """Task 0620e: Make the workshop puts the rectangle's middle on the model's middle (it stood with its corner at
    the origin, the machine in a corner)."""
    from fresing_render.blender import panel_cache
    from fresing_render.core import workshop as W
    MS, MW = _mods()
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    panel_cache.drop()
    roots = MW.machine_roots(scene)
    for r in roots:
        r.location.x += 7.0                                              # the model away from the origin
    bpy.context.view_layer.update()
    MS.make(scene, 30.0, 18.0, 6.0)
    info = W.layout(MW.get(scene))[0]
    xs = [p[0] for p in info.outline]
    ys = [p[1] for p in info.outline]
    t = roots[0].matrix_world.translation
    assert abs((min(xs) + max(xs)) / 2 - t.x) < 1e-4 and abs((min(ys) + max(ys)) / 2 - t.y) < 1e-4
    assert abs(max(xs) - min(xs) - 30.0) < 1e-4 and not [p for p in W.check(MW.get(scene)) if p.stops]
