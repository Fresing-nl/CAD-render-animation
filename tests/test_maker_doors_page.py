"""Task 0622b: the picked door's own rows on the Workshop tab (step 4 Doors and windows) – ``FRMaker.door_hand``,
``door_style``, ``door_swing``, ``door_hood`` (get / set into the opening's ``more``) and the Open slider that moves a
door's joint without rebuilding the workshop (DESIGN tasks/0622_prep §6, the owner's Q2 ★: the joint is the truth;
``Opening.open`` is written when the page changes what the door is). Blender as a Python module.
"""

from __future__ import annotations

import math
import time

import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _mods():
    from fresing_render.blender import joints, maker_doors, maker_workshop
    return maker_workshop, maker_doors, joints


def _example():
    from fresing_render.blender import workspaces
    MW, _, _ = _mods()
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    MW.forget()
    MW.new_from(sc, W.example())
    bpy.context.view_layer.update()
    return sc


@pytest.fixture
def rebuilds(monkeypatch):
    MW, _, _ = _mods()
    calls = []
    real = MW.rebuild

    def counted(*a, **kw):
        calls.append(1)
        return real(*a, **kw)
    monkeypatch.setattr(MW, "rebuild", counted)
    return calls


def test_each_door_choice_goes_into_the_text_and_comes_back():
    MW, MD, joints = _mods()
    sc = _example()
    mk = sc.fresing.maker
    mk.pick = "opening o2"
    assert (mk.door_hand, mk.door_swing) == ("LEFT", pytest.approx(math.radians(90.0)))
    mk.door_hand = "RIGHT"
    mk.door_swing = math.radians(120.0)
    more = MW.get(sc).opening("o2").more
    assert more["hand"] == "right" and more["swing"] == pytest.approx(120.0)
    assert (mk.door_hand, mk.door_swing) == ("RIGHT", pytest.approx(math.radians(120.0), abs=1e-5))
    assert joints.limits(MD.joint(sc, "o2"))[1] == pytest.approx(math.radians(120.0), abs=1e-5)
    mk.door_swing = math.radians(10.0)                                   # the field's own minimum: 30°
    assert MW.get(sc).opening("o2").more["swing"] == pytest.approx(30.0)
    mk.pick = "opening o1"
    assert mk.door_hood == "OPEN"
    mk.door_hood = "BOX"
    assert MW.get(sc).opening("o1").more["hood"] == "box" and mk.door_hood == "BOX"
    mk.pick = "opening o15"
    mk.opening_type = "GATE"
    assert mk.door_style == "SWING" and MD.objects(sc, "o15")["door"].name == "Gate o15"
    assert MD.joint(sc, "o15").name == "Double door o15"                 # task 0699: the joint keeps its name
    mk.door_style = "SLIDING"
    assert MW.get(sc).opening("o15").more["style"] == "sliding" and mk.door_style == "SLIDING"
    assert joints.find(sc, "Double door o15").kind == "SLIDE"
    mk.pick = "opening o5"                                               # a window: the defaults, nothing written
    assert (mk.door_hand, mk.door_style, mk.door_hood) == ("LEFT", "SWING", "OPEN")
    mk.door_hand = "RIGHT"
    assert not MW.get(sc).opening("o5").more


def test_the_open_slider_moves_the_joint_and_rebuilds_nothing(rebuilds):
    MW, MD, joints = _mods()
    sc = _example()
    mk = sc.fresing.maker
    text = mk.workshop
    for oid in ("o1", "o2", "o3", "o15"):
        mk.pick = f"opening {oid}"
        j = MD.joint(sc, oid)
        lo, hi = joints.limits(j)
        mk.opening_open = 0.5
        assert joints.get_value(MD.joint(sc, oid)) == pytest.approx(lo + 0.5 * (hi - lo), abs=1e-5), oid
        assert mk.opening_open == pytest.approx(0.5, abs=1e-5)
    assert not rebuilds and mk.workshop == text                          # no workshop change at all
    joints.set_value(MD.joint(sc, "o3"), joints.limits(MD.joint(sc, "o3"))[1] / 4)   # moved elsewhere: shown
    mk.pick = "opening o3"
    assert mk.opening_open == pytest.approx(0.25, abs=1e-5)
    leaf2 = joints.find(sc, "Double door o15 leaf 2")
    assert joints.get_value(leaf2) == pytest.approx(math.radians(45.0), abs=1e-5)   # a pair's second leaf follows


def test_a_window_keeps_its_drawn_open(rebuilds):
    MW, _, _ = _mods()
    sc = _example()
    mk = sc.fresing.maker
    mk.pick = "opening o5"
    mk.opening_open = 0.3
    assert MW.get(sc).opening("o5").open == pytest.approx(0.3) and len(rebuilds) == 1
    assert mk.opening_open == pytest.approx(0.3)


def test_a_door_made_again_starts_where_the_old_one_stood():
    MW, MD, joints = _mods()
    sc = _example()
    mk = sc.fresing.maker
    mk.pick = "opening o2"
    mk.opening_open = 0.5                                                # 45°
    mk.door_hand = "RIGHT"                                               # made again on the other jamb
    assert MW.get(sc).opening("o2").open == pytest.approx(0.5)
    assert joints.get_value(MD.joint(sc, "o2")) == pytest.approx(math.radians(45.0), abs=1e-5)
    mk.opening_type = "DOUBLE"                                           # another kind: the same share
    assert MD.joint(sc, "o2").name == "Personnel door o2"                # task 0699: the name is kept
    assert joints.get_value(MD.joint(sc, "o2")) == pytest.approx(math.radians(45.0), abs=1e-5)
    mk.pick = "opening o1"
    mk.opening_open = 0.4
    mk.opening_type = "SECTIONAL"                                        # a slide: the share of its travel
    j = MD.joint(sc, "o1")
    assert joints.get_value(j) == pytest.approx(0.4 * joints.limits(j)[1], abs=1e-4)
    mk.opening_type = "WINDOW"                                           # no door any more: open not touched
    assert MD.objects(sc, "o1") == {} and MW.get(sc).opening("o1").open == pytest.approx(0.4, abs=1e-4)


def test_the_door_rows_are_always_there_and_greyed_when_not_used():
    from fresing_render.blender import ui_maker_workshop as U
    ws = W.example()
    rows = {o.kind: U.door_rows(o) for o in ws.openings}
    assert all(set(r) == {"door_hand", "door_hood", "door_style", "door_swing"} for r in rows.values())
    on = {k: {n for n, used in r.items() if used} for k, r in rows.items()}
    assert on == {"door": {"door_hand", "door_swing"}, "double": {"door_swing"}, "roller": {"door_hood"},
                  "sectional": set(), "window": set()}
    gate = ws.opening("o15")
    gate.kind = "gate"
    assert {n for n, u in U.door_rows(gate).items() if u} == {"door_style", "door_swing"}
    gate.more = {"style": "sliding"}
    assert {n for n, u in U.door_rows(gate).items() if u} == {"door_style", "door_hand"}


def test_tooltips_of_the_door_fields():
    for name in ("door_hand", "door_style", "door_swing", "door_hood", "opening_open", "opening_type"):
        p = bpy.context.scene.fresing.maker.bl_rna.properties[name]
        assert len(p.description) > 40 and "\n" not in p.description, name


def test_the_slider_on_a_big_scene():
    """Brief: the slider opens the door at ≤ 0.1 s a step with 25,000 objects (box: twice that)."""
    MW, MD, joints = _mods()
    sc = _example()
    me = bpy.data.meshes.new("tri")
    me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
    coll = bpy.data.collections.new("many")
    for i in range(25000):
        coll.objects.link(bpy.data.objects.new(f"x{i}", me))
    sc.collection.children.link(coll)
    bpy.context.view_layer.update()
    mk = sc.fresing.maker
    mk.pick = "opening o3"
    steps = []
    for k in range(3):
        t0 = time.perf_counter()
        for i in range(5):
            mk.opening_open = 0.1 * (i + 1) + 0.02 * k
            bpy.context.view_layer.update()
        steps.append((time.perf_counter() - t0) / 5)
    print("\nOpen slider step at 25,000 objects:", [round(t, 4) for t in steps])
    assert min(steps) < 0.2, steps
