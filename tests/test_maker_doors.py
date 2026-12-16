"""Task 0622a: doors that open in the workshop – blender/maker_doors.py as 0620's leaf hook (from prep P0622's
prototype; every check of it kept). Blender as a Python module. The 25,000-object test has time boxes of twice the web
machine's numbers (``tasks/0622_prep/numbers.json``).

    FR_DOORS_NUMBERS=/tmp/doors.json ~/venv/bin/python -m pytest -q -s tests/test_maker_doors.py
"""

from __future__ import annotations

import json
import math
import os
import time

import numpy as np
import pytest

import steady  # noqa: E402  (tests/steady.py, tasks 0745 / 0745b)

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_doors as D  # noqa: E402

NUMBERS: dict = {}
DOORS = {"o1": "roller", "o2": "door", "o3": "sectional", "o4": "door", "o10": "door", "o14": "roller", "o15": "double"}


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    from fresing_render.blender import maker_doors, maker_workshop
    assert maker_doors.HOOK in maker_workshop.LEAF_HOOKS                 # the app's register() hangs the doors in
    yield
    out = os.environ.get("FR_DOORS_NUMBERS")
    if out:
        with open(out, "w") as f:
            json.dump(NUMBERS, f, indent=1, sort_keys=True)
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _mods():
    from fresing_render.blender import joints, maker_doors, maker_workshop
    return maker_workshop, maker_doors, joints


def _scene():
    from fresing_render.blender import workspaces
    MW, _, _ = _mods()
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    MW.forget()
    return bpy.context.scene


def _example(sc=None):
    MW, _, _ = _mods()
    sc = sc or _scene()
    MW.new_from(sc, W.example())
    bpy.context.view_layer.update()
    return sc


def _evaluated(ob) -> np.ndarray:
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", v)
    ev.to_mesh_clear()
    return v.reshape(-1, 3)


def _values(sc) -> dict:
    _, _, joints = _mods()
    return {j.name: round(joints.get_value(j), 6) for j in sc.fresing.joints}


def _same_place(door, spec) -> bool:
    M = np.array(door.matrix_world)
    return np.allclose(M, np.array(D.frame(spec)), atol=1e-5)


# ----------------------------------------------------------------------------------------------------------------------

def test_every_door_hangs_in_its_opening_with_its_joint():
    MW, MD, joints = _mods()
    t0 = time.perf_counter()
    sc = _example()
    NUMBERS["example_build_with_doors_s"] = round(time.perf_counter() - t0, 3)
    ws = MW.get(sc)
    assert {d[MD.DOOR_TAG] for d in MD.doors(sc)} == set(DOORS)
    assert not any(n.endswith(" leaf") for n in MW.objects(sc))          # 0620 left every claimed still leaf out
    assert {"opening o1 frame", "opening o3 frame"} <= set(MW.objects(sc))  # the frames stay 0620's
    assert len(sc.fresing.joints) == 8                                   # one per door + the double door's leaf 2
    for oid in DOORS:
        assert _same_place(MD.objects(sc, oid)["door"], W.opening_spec(ws, oid))
        assert MD.joint(sc, oid) is not None
    r = MD.root(sc, make=False)
    from fresing_render.blender import clash
    assert r.get(clash.NO_CLASH) and r not in MW.machine_roots(sc)       # scenery; never moved as "the machine"
    drv = [fc.driver for ob in MD.collection(sc).objects if ob.animation_data and MD.MOD in ob.modifiers
           for fc in ob.animation_data.drivers]
    assert len(drv) == 3 and all(d.is_simple_expression for d in drv)    # 2 rollers + 1 sectional: no Python
    assert all(fc.driver.type == "AVERAGE" or fc.driver.is_simple_expression      # the joints' own drivers too
               for ob in MD.collection(sc).objects if ob.animation_data for fc in ob.animation_data.drivers)
    NUMBERS["objects_per_door"] = round(len(MD.collection(sc).objects) / len(DOORS), 2)
    NUMBERS["door_triangles"] = sum(len(ob.data.polygons) for ob in MD.collection(sc).objects if ob.type == "MESH")


def _expected_world(m, F, piece) -> np.ndarray:
    """A closed door's piece in the world as the core model puts it: the door's frame, its empties' offsets, the
    piece's own points."""
    at = {e.key: e for e in m.empties}
    M = np.array(F, float)
    chain, on = [], piece.on
    while on:
        chain.append(at[on].at)
        on = at[on].on
    off = np.sum(np.array(chain, float), axis=0) if chain else np.zeros(3)
    pts = np.asarray(piece.part.arrays()["co"], float) + off
    return pts @ M[:3, :3].T + M[:3, 3]


def test_every_door_part_stands_in_its_opening_within_a_millimetre():
    """Each closed door's parts where the core model puts them in the opening's frame (``opening_spec``) – the
    moving leaves and bars too, which their joints took over in one batch (a fault the prototype's tests missed:
    they hung at the world's origin)."""
    MW, MD, joints = _mods()
    sc = _example()
    ws = MW.get(sc)
    for j in sc.fresing.joints:
        joints.set_value(j, 0.0)
    bpy.context.view_layer.update()
    for oid in DOORS:
        spec = W.opening_spec(ws, oid)
        o = ws.opening(oid)
        m = D.model(spec, D.door_of(o))
        have = MD.objects(sc, oid)
        for p in m.pieces:
            if p.travel:
                continue                                                 # (curtain / panels: the nodes' tests)
            ob = have[p.key]
            v = np.empty(len(ob.data.vertices) * 3, np.float32)
            ob.data.vertices.foreach_get("co", v)
            W4 = np.array(ob.matrix_world)
            got = v.reshape(-1, 3) @ W4[:3, :3].T + W4[:3, 3]
            want = _expected_world(m, D.frame(spec), p)
            assert got.shape == want.shape, (oid, p.key)
            assert np.abs(got - want).max() < 1e-3, (oid, p.key, np.abs(got - want).max())


def test_the_sectional_panels_follow_the_track_as_the_core_says():
    MW, MD, joints = _mods()
    sc = _example()
    ws = MW.get(sc)
    m = D.model(W.opening_spec(ws, "o3"))
    pan = MD.objects(sc, "o3")["panels"]
    rest = np.empty(len(pan.data.vertices) * 3, np.float32)
    pan.data.vertices.foreach_get("co", rest)
    rest = rest.reshape(-1, 3)
    s0 = np.empty(len(pan.data.vertices), np.float32)
    pan.data.attributes["fr_s0"].data.foreach_get("value", s0)
    worst = 0.0
    times = []
    for lift in (0.0, 0.7, 2.1, 3.5, 4.25):
        joints.set_value(MD.joint(sc, "o3"), lift)
        t0 = time.perf_counter()
        bpy.context.view_layer.update()
        v = _evaluated(pan)
        times.append(time.perf_counter() - t0)
        for i in range(len(v)):
            (yb, zb), (dy, dz) = D.panel_place(float(s0[i]), lift, m.nodes["pitch"], m.nodes["rise"],
                                               m.nodes["radius"])
            u, w = rest[i, 2] - s0[i], rest[i, 1]
            worst = max(worst, math.hypot(v[i, 1] - (yb + u * dy + w * dz), v[i, 2] - (zb + u * dz - w * dy)))
        assert v[:, 0] == pytest.approx(rest[:, 0])                     # across the door: unchanged
    assert worst < 1e-5, worst                                             # the brief: nodes within 1e-5 m of the core
    assert joints.limits(MD.joint(sc, "o3"))[1] == pytest.approx(4.25, abs=1e-6)
    assert v[:, 2].min() >= 4.2 - 1e-3                                    # open: the opening is clear
    NUMBERS["sectional_nodes_vs_core_m"] = float(worst)
    NUMBERS["sectional_update_and_read_s"] = round(min(times), 4)


def test_the_roller_curtain_winds_onto_its_roll_as_the_core_says():
    MW, MD, joints = _mods()
    sc = _example()
    ws = MW.get(sc)
    spec = W.opening_spec(ws, "o1")
    c = D.coil(spec)
    have = MD.objects(sc, "o1")
    cur = have["curtain"]
    rest = np.empty(len(cur.data.vertices) * 3, np.float32)
    cur.data.vertices.foreach_get("co", rest)
    rest = rest.reshape(-1, 3)
    j = MD.joint(sc, "o1")
    lo, hi = joints.limits(j)
    assert (lo, round(hi, 4)) == (0.0, round(D.roll_travel(spec), 4))
    worst, times = 0.0, []
    for lift in (0.0, 1.3, 2.9, hi):
        joints.set_value(j, lift)
        t0 = time.perf_counter()
        bpy.context.view_layer.update()
        v = _evaluated(cur)
        times.append(time.perf_counter() - t0)
        assert have["bar"].matrix_world.translation.z == pytest.approx(lift, abs=1e-5)
        for i in range(len(v)):
            y, z = D.curtain_point(float(rest[i, 2]), float(rest[i, 1]), lift, c)
            worst = max(worst, math.hypot(v[i, 1] - y, v[i, 2] - z))
        assert v[:, 0] == pytest.approx(rest[:, 0])
        assert v[:, 2].min() == pytest.approx(0.08 + lift, abs=1e-3)      # the curtain's foot rides on the bar
    assert worst < 1e-4, worst                                            # float32 nodes vs float64 core
    NUMBERS["roller_nodes_vs_core_m"] = float(worst)
    NUMBERS["roller_update_and_read_s"] = round(min(times), 4)
    NUMBERS["roller_curtain_triangles"] = sum(len(p.vertices) - 2 for p in cur.data.polygons)


def test_a_double_door_opens_both_leaves_from_one_joint():
    MW, MD, joints = _mods()
    sc = _example()
    have = MD.objects(sc, "o15")
    j = MD.joint(sc, "o15")
    before = {k: have[k].matrix_world.copy() for k in ("leaf 1", "leaf 2")}
    joints.set_value(j, math.radians(70))
    bpy.context.view_layer.update()
    turn = {k: (before[k].inverted() @ have[k].matrix_world).to_euler().z for k in before}
    assert turn["leaf 1"] == pytest.approx(-turn["leaf 2"], abs=1e-4)
    assert abs(turn["leaf 1"]) == pytest.approx(math.radians(70), abs=1e-4)
    # both leaves swing to the gear's side (+y of the door's frame)
    F = np.linalg.inv(np.array(have["door"].matrix_world))
    for k in before:
        c = F @ np.array([*have[k].matrix_world.translation, 1.0])
        tip = F @ np.array([*(have[k].matrix_world @ have[k].data.vertices[0].co), 1.0])
        assert tip[1] > c[1] - 0.05


def test_changes_of_the_workshop_move_the_doors_and_keep_their_joints():
    MW, MD, joints = _mods()
    sc = _example()
    for oid, v in (("o3", 2.0), ("o2", 1.0), ("o15", 0.8), ("o1", 3.0)):
        joints.set_value(MD.joint(sc, oid), v)
    names_before, values = [j.name for j in sc.fresing.joints], _values(sc)
    ids = {oid: MD.objects(sc, oid)["door"].as_pointer() for oid in DOORS}
    t0 = time.perf_counter()
    MW.move_corner(sc, "B", 27.5, 1.0)                                  # walls AB, BC, BE all move
    NUMBERS["corner_move_with_doors_s"] = round(time.perf_counter() - t0, 4)
    MW.set_opening(sc, "o2", at=22.0, width=1.2)                         # a door moved and wider
    MW.set_opening(sc, "o3", height=3.8)                                 # the sectional door lower: limit 3.8
    bpy.context.view_layer.update()
    ws = MW.get(sc)
    assert [j.name for j in sc.fresing.joints] == names_before
    after = _values(sc)
    assert after == values | {"Sectional door o3": 2.0}
    assert joints.limits(MD.joint(sc, "o3"))[1] == pytest.approx(3.85, abs=1e-6)
    for oid in DOORS:
        door = MD.objects(sc, oid)["door"]
        assert door.as_pointer() == ids[oid]                             # the same objects
        bpy.context.view_layer.update()
        assert _same_place(door, W.opening_spec(ws, oid)), oid
    hinge = MD.objects(sc, "o2")["hinge 1"]
    assert hinge.matrix_basis.translation.x == pytest.approx(D.model(W.opening_spec(ws, "o2")).empties[0].at[0])


def test_a_kind_change_makes_the_door_again_and_removing_takes_it_away():
    MW, MD, joints = _mods()
    sc = _example()
    MW.set_opening(sc, "o2", kind="double", width=2.0)
    assert MD.objects(sc, "o2")["door"].name == "Double door o2"
    assert MD.joint(sc, "o2").name == "Personnel door o2"               # task 0699: its joint keeps its name
    assert "Double door o2 leaf 2" in [j.name for j in sc.fresing.joints]
    MW.remove_opening(sc, "o2")
    assert not any(j.name.endswith(" o2") or " o2 " in j.name for j in sc.fresing.joints)
    assert MD.objects(sc, "o2") == {}
    MW.set_opening(sc, "o5", kind="door", width=1.0, height=1.2)         # a window becomes a door (sill 1.0)
    assert MD.joint(sc, "o5") is not None
    MW.set_opening(sc, "o5", kind="window")
    assert MD.objects(sc, "o5") == {}
    for oid in [o for o in DOORS if o != "o2"]:
        MW.remove_opening(sc, oid)
    assert MD.collection(sc, make=False) is None and len(sc.fresing.joints) == 0


def test_the_doors_choices_hand_style_swing_and_their_refusals():
    """0622a's API for 0622b's page: ``set_choices`` writes the opening's ``more``; another hinge side or gate style
    makes the door again (its joint turns / runs the other way), a swing angle moves only the limit."""
    MW, MD, joints = _mods()
    sc = _example()
    j = MD.joint(sc, "o2")
    name, axis = j.name, MD.objects(sc, "o2")["hinge 1"].matrix_basis.translation.x
    MD.set_choices(sc, "o2", swing=120.0)
    assert MW.get(sc).opening("o2").more["swing"] == 120.0
    assert joints.limits(MD.joint(sc, "o2"))[1] == pytest.approx(math.radians(120.0), abs=1e-5)
    door = MD.objects(sc, "o2")["door"]
    MD.set_choices(sc, "o2", hand="right")                               # the other jamb: made again, same name
    assert MD.objects(sc, "o2")["hinge 1"].matrix_basis.translation.x == pytest.approx(-axis, abs=1e-6)
    assert MD.joint(sc, "o2").name == name
    assert joints.limits(MD.joint(sc, "o2"))[1] == pytest.approx(math.radians(120.0), abs=1e-5)
    joints.set_value(MD.joint(sc, "o2"), math.radians(80.0))             # it still opens into the room (+y)
    bpy.context.view_layer.update()
    have = MD.objects(sc, "o2")
    F = np.linalg.inv(np.array(have["door"].matrix_world))
    leaf = have["leaf"] if "leaf" in have else have["leaf 1"]
    ys = [(F @ np.array([*(leaf.matrix_world @ v.co), 1.0]))[1] for v in leaf.data.vertices]
    assert max(ys) > 0.5
    MW.set_opening(sc, "o2", kind="gate", width=4.0)                     # a gate: swings (Q3)
    assert len(set(MD.joint_names(sc, "o2").values())) == 2
    MD.set_choices(sc, "o2", style="sliding")
    j = MD.joint(sc, "o2")
    assert j.kind == "SLIDE" and joints.limits(j)[1] == pytest.approx(4.1, abs=1e-5)
    assert len(sc.fresing.joints) == 8 - 1 + 1                           # 7 doors: o2's pair became one slide
    for bad, why in (({"hand": "up"}, "hand"), ({"swing": 200}, "30"), ({"colour": "red"}, "no choice"),
                     ({"swing": True}, "30")):
        with pytest.raises(W.WorkshopError, match=why):
            MD.set_choices(sc, "o2", **bad)
    with pytest.raises(W.WorkshopError, match="does not open"):
        MD.set_choices(sc, "o5", hand="left")                            # a window
    plates = len(MW.objects(sc)["opening o1 frame"].data.polygons)
    MD.set_choices(sc, "o1", hood="box")                                 # the roller's hood: its frame, same door
    assert MW.get(sc).opening("o1").more["hood"] == "box" and MD.joint(sc, "o1") is not None
    assert len(MW.objects(sc)["opening o1 frame"].data.polygons) < plates  # one box, no end plates and barrel


def test_the_doors_problems_reach_the_workshops_problem_line():
    MW, MD, _ = _mods()
    sc = _example()
    assert D.problems in MW.PROBLEMS
    assert not [p for p in MW.checked(sc) if p.code in ("headroom", "slide_room")]
    MW.set_opening(sc, "o3", height=5.9)                                 # the sectional's bend: no room under the eaves
    found = [p for p in MW.checked(sc) if p.code == "headroom"]
    assert found and not found[0].stops and "bend" in found[0].sentence()
    assert any("bend" in t for t in MW.problems(sc))


def test_rebuild_all_and_detail_keep_the_doors():
    MW, MD, joints = _mods()
    sc = _example()
    joints.set_value(MD.joint(sc, "o3"), 1.5)
    names, values = [j.name for j in sc.fresing.joints], _values(sc)
    MW.build(sc)                                                         # Rebuild all
    MW.set_detail(sc, "SHELL")                                           # the frames go, the doors stay
    assert not any(n.endswith(" frame") for n in MW.objects(sc))
    MW.set_detail(sc, "FULL")
    assert [j.name for j in sc.fresing.joints] == names and _values(sc) == values


def test_a_lead_motion_opens_every_door():
    MW, MD, joints = _mods()
    sc = _example()
    lm = MD.open_all(sc)
    assert len(lm.rows) == len(DOORS)
    lm.position = 100.0
    bpy.context.view_layer.update()
    for oid in DOORS:
        j = MD.joint(sc, oid)
        assert joints.get_value(j) == pytest.approx(joints.limits(j)[1] if j.kind == "SLIDE" else math.radians(90),
                                                    abs=1e-4), oid


def test_save_and_reopen_keep_doors_joints_and_drivers(tmp_path):
    MW, MD, joints = _mods()
    sc = _example()
    joints.set_value(MD.joint(sc, "o3"), 2.5)
    joints.set_value(MD.joint(sc, "o1"), 1.5)
    bpy.context.view_layer.update()
    before = _evaluated(MD.objects(sc, "o3")["panels"])
    values = _values(sc)
    path = str(tmp_path / "doors.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    bpy.context.view_layer.update()
    assert _values(sc) == values
    assert np.allclose(_evaluated(MD.objects(sc, "o3")["panels"]), before, atol=1e-5)
    MW.move_corner(sc, "C", 41.0, 0.0)                                   # and it goes on from there
    assert _values(sc) == values


def test_place_the_machine_leaves_the_doors():
    MW, MD, _ = _mods()
    sc = _example()
    r = MD.root(sc, make=False)
    m = r.matrix_world.copy()
    assert MW.place_machine(sc, 5.0, 5.0) == 0                          # no machine in the project: nothing moves
    assert r.matrix_world == m


def test_sorting_and_looks_leave_the_doors_alone():
    """R2: the doors are model parts under a model root; Sort parts into groups and a group's look must not repaint
    them (their looks are the workshop maker's, as its walls' are)."""
    MW, MD, _ = _mods()
    from fresing_render.blender import build, logic
    sc = _example()
    logic.ensure_default_rules(sc.fresing)
    parts = [ob for ob in MD.collection(sc).objects if ob.type == "MESH"]
    looks = {ob.name: [sl.material for sl in ob.material_slots] for ob in parts}
    assert parts and not set(ob.name for ob in parts) & {ob.name for ob in logic.sortable_parts(sc)}
    logic.apply_rules(sc)
    logic.refresh_group_materials(sc)                                    # every group's look again: no door
    assert all(build.PROP_GROUP not in ob for ob in parts)
    assert {ob.name: [sl.material for sl in ob.material_slots] for ob in parts} == looks


def test_undo_of_a_change_with_doors():
    MW, MD, joints = _mods()
    sc = _example()
    bpy.ops.ed.undo_push(message="made")
    MW.set_opening(sc, "o2", at=21.0)
    bpy.ops.ed.undo_push(message="moved")
    MW.set_opening(sc, "o2", kind="double", width=2.0)
    bpy.ops.ed.undo_push(message="double")
    bpy.ops.ed.undo()
    sc = bpy.context.scene
    assert "Personnel door o2" in [j.name for j in sc.fresing.joints]
    bpy.ops.ed.undo()
    sc = bpy.context.scene
    MW.forget()
    assert MW.get(sc).opening("o2").at == 20.5
    MW.set_opening(sc, "o2", at=19.0)                                    # and it goes on from there
    bpy.context.view_layer.update()
    assert _same_place(MD.objects(sc, "o2")["door"], W.opening_spec(MW.get(sc), "o2"))


def test_doors_on_a_big_scene():
    """What a door costs with 25,000 other objects in the scene (0498's floors)."""
    MW, MD, joints = _mods()
    sc = _scene()
    me = bpy.data.meshes.new("tri")
    me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
    coll = bpy.data.collections.new("many")
    for i in range(25000):
        coll.objects.link(bpy.data.objects.new(f"o{i}", me))
    sc.collection.children.link(coll)
    bpy.context.view_layer.update()
    # task 0745b: this thread's processor time, scaled by the yardstick (the clock swung on a busy runner)
    now = steady.own_cpu
    t0 = now()
    MW.new_from(sc, W.example())
    bpy.context.view_layer.update()
    t_make = now() - t0
    corner, add, drag = [], [], []
    for k in range(3):
        t0 = now()
        MW.move_corner(sc, "B", 26.0 + 0.5 * (k + 1), 0.0)
        bpy.context.view_layer.update()
        corner.append(now() - t0)
        t0 = now()
        oid = MW.add_opening(sc, "wFA", 6.0 + 1.5 * k, "door")
        bpy.context.view_layer.update()
        add.append(now() - t0)
        j = MD.joint(sc, "o3")
        t0 = now()
        for i in range(5):                                               # the slider dragged: 5 steps
            joints.set_value(j, 0.5 * i)
            bpy.context.view_layer.update()
        drag.append((now() - t0) / 5)
        assert oid
    k = steady.Y_REF / steady.yard()
    t_make, corner, add, drag = t_make * k, [t * k for t in corner], [t * k for t in add], [t * k for t in drag]
    NUMBERS["big_scene_25k"] = dict(make_workshop_with_7_doors_s=round(t_make, 3),
                                    move_corner_with_update_s=[round(t, 4) for t in corner],
                                    add_a_door_with_update_s=[round(t, 4) for t in add],
                                    sectional_slider_step_s=[round(t, 4) for t in drag])
    print("\nbig scene (25,000 objects):", NUMBERS["big_scene_25k"])
    # time boxes: twice the web machine's numbers (4.3 s, 0.37 s, 1.6 s, 0.07 s – tasks/0622_prep/numbers.json)
    assert t_make < 8.6, t_make
    assert min(corner) < 0.74, corner
    assert min(add) < 3.3, add
    assert min(drag) < 0.15, drag
