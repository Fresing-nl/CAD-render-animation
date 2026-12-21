"""Task 0623a: the workshop's overhead cranes in the scene – ``blender/maker_cranes.py`` as 0620's ``AFTER`` hook (from
prep P0623's prototype: its 11 checks kept, F1's turned round). Blender as a Python module. The big-scene tests have
time boxes of a few times the web machine's numbers; ``FR_CRANES_NUMBERS=<file>`` writes the numbers.

    FR_CRANES_NUMBERS=/tmp/cranes.json ~/venv/bin/python -m pytest -q -s tests/test_maker_cranes.py
"""

from __future__ import annotations

import json
import os
import time

import numpy as np
import pytest

import steady  # noqa: E402  (tests/steady.py, tasks 0745 / 0745b)

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_crane as C  # noqa: E402
from fresing_render.core import workshop_runway as R  # noqa: E402

NUMBERS: dict = {}


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    from fresing_render.blender import maker_cranes, maker_workshop
    assert maker_cranes.sync in maker_workshop.AFTER                # the app's register() hangs the cranes in
    yield
    out = os.environ.get("FR_CRANES_NUMBERS")
    if out:
        with open(out, "w") as f:
            json.dump(NUMBERS, f, indent=1, sort_keys=True)
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _mods():
    from fresing_render.blender import maker_cranes, maker_workshop, workshop_crane
    return maker_workshop, maker_cranes, workshop_crane


def _empty():
    from fresing_render.blender import workspaces
    MW, _, _ = _mods()
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    MW.forget()
    return sc


def _hall(eaves=8.0, cols="walls", w=30.0, d=18.0, lamps="highbay", across=None, sc=None):
    MW, _, _ = _mods()
    sc = sc or _empty()
    ws = W.rectangle(w, d, eaves=eaves, roof="pitched", pitch=8)
    ws.rooms[0].columns = cols
    ws.rooms[0].lamps = lamps
    ws.rooms[0].column_across = across
    MW.new_from(sc, ws)
    return sc


def _joints():
    from fresing_render.blender import joints
    return joints


def _world_box(ob_list):
    lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    for ob in ob_list:
        if ob.type != "MESH" or not len(ob.data.vertices):
            continue
        co = np.empty(len(ob.data.vertices) * 3)
        ob.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        m = np.array(ob.matrix_world)
        w = co @ m[:3, :3].T + m[:3, 3]
        lo, hi = np.minimum(lo, w.min(0)), np.maximum(hi, w.max(0))
    return lo, hi


def _moving(WC, root):
    """The bridge's and trolley's objects (what sweeps under the roof)."""
    have = WC.objects(root)
    return [ob for k, ob in have.items() if k.split("/")[0] in ("bridge", "trolley") and "/" in k]


def _crane_state(sc, root):
    _, _, WC = _mods()
    joints = _joints()
    return {"root": root.name, "joints": sorted(j.name for j in sc.fresing.joints),
            "bridge": round(joints.get_value(WC.joint(sc, root, "bridge")), 4),
            "lead": [lm.name for lm in sc.fresing.lead_motions],
            "objects": sorted(ob.name for ob in WC.objects(root).values())}


def test_a_crane_follows_the_room():
    MW, MC, WC = _mods()
    sc = _hall()
    t0 = time.perf_counter()
    MC.add(sc, "r1", capacity_t=10, girders=2)
    NUMBERS["add_s"] = round(time.perf_counter() - t0, 3)
    roots = MC.roots(sc)
    assert list(roots) == ["k1"]
    root = roots["k1"]
    c = WC.crane_of(root)
    NUMBERS["first"] = {"span": round(c.span, 3), "length": round(c.length, 3), "rail_z": round(c.rail_z, 3),
                        "brackets": len(c.brackets), "triangles": C.triangles(c)}
    assert 16.0 < c.span < 17.0 and abs(c.length - 29.6) < 1e-3
    # the lamps were raised above the crane (the room's lamp drop set): no line about them on the page
    assert MW.get(sc).rooms[0].lamp_drop is not None
    assert not [p for p in MW.problems(sc) if "lamps" in p]
    joints = _joints()
    joints.set_value(WC.joint(sc, root, "bridge"), 5.0)
    WC.lift_and_move(sc, root, (8.0, 9.0, 1.0), (20.0, 6.0, 1.0))
    # the eaves 8 -> 10 m: the crane goes up 2 m, remade in place, its joint and lead motion kept
    names_before = sorted(x.name for x in sc.fresing.joints)
    t0 = time.perf_counter()
    MW.set_room(sc, "r1", eaves=10.0)
    NUMBERS["eaves_change_s"] = round(time.perf_counter() - t0, 3)
    NUMBERS["eaves_change_sync"] = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in MC.TIMES.items()}
    assert MC.TIMES["remade"] == 1
    root = MC.roots(sc)["k1"]
    c2 = WC.crane_of(root)
    assert abs(c2.rail_z - c.rail_z - 2.0) < 0.05, (c.rail_z, c2.rail_z)
    assert sorted(x.name for x in sc.fresing.joints) == names_before
    assert abs(joints.get_value(WC.joint(sc, root, "bridge")) - 5.0) < 1e-4
    assert len(sc.fresing.lead_motions) == 1
    # the hall 6 m longer (two corners moved, one after the other): the runway grows, the bridge travels further
    ws = MW.get(sc)
    xs = sorted({p[0] for p in ws.nodes.values()})
    far = [k for k, p in ws.nodes.items() if abs(p[0] - xs[-1]) < 1e-6]
    lim0 = C.sizes(c2).limits["bridge"][1]
    t0 = time.perf_counter()
    for k in far:
        x, y = MW.get(sc).nodes[k]
        MW.move_corner(sc, k, x + 6.0, y)
        assert "k1" in MC.roots(sc)                    # (between the two, no rectangle: the crane stays as it was)
    NUMBERS["two_corner_moves_s"] = round(time.perf_counter() - t0, 3)
    c3 = WC.crane_of(MC.roots(sc)["k1"])
    assert abs(c3.length - c2.length - 6.0) < 1e-3
    assert abs(C.sizes(c3).limits["bridge"][1] - lim0 - 6.0) < 1e-3
    assert sorted(x.name for x in sc.fresing.joints) == names_before and len(sc.fresing.lead_motions) == 1


@pytest.mark.parametrize("cols,eaves,cap,g", [("walls", 8.0, 10, 2), ("none", 6.0, 5, 1), ("grid", 12.0, 32, 2),
                                               ("walls", 7.0, 50, 2)])
def test_clear_of_columns_walls_roof_and_lamps(cols, eaves, cap, g):
    """In the scene, as built: the moving objects at the joints' limits (``tests/test_workshop_runway.py`` sweeps 90
    cranes the same way without Blender)."""
    MW, MC, WC = _mods()
    sc = _hall(eaves=eaves, cols=cols, across=9.0 if cols == "grid" else None)
    MC.add(sc, "r1", capacity_t=cap, girders=g)
    assert not [p for p in R.check(MW.get(sc)) if p.stops], R.check(MW.get(sc))
    root = MC.roots(sc)["k1"]
    c = WC.crane_of(root)
    s = C.sizes(c)
    joints = _joints()
    ws = MW.get(sc)
    h, b = W._section(ws.rooms[0].column_section, eaves)[:2]
    cols_box = [(np.array((x - b / 2, y - h / 2, 0.0)), np.array((x + b / 2, y + h / 2, top)))
                for x, y, top in W.column_points(ws, "r1")]
    lamps = W.lamp_points(ws, "r1")
    rf = W.room_frame(ws, "r1")
    worst = {"side": 9.0, "top": 9.0, "lamp": 9.0}
    for bv in np.linspace(0.0, s.limits["bridge"][1], 31):          # beside every column on its way
        for t in s.limits["trolley"]:
            joints.set_value(WC.joint(sc, root, "bridge"), bv)
            joints.set_value(WC.joint(sc, root, "trolley"), t)
            bpy.context.view_layer.update()
            lo, hi = _world_box(_moving(WC, root))
            worst["side"] = min(worst["side"], lo[1] - rf.wall_gap, 18.0 - rf.wall_gap - hi[1])
            for clo, chi in cols_box:      # no column box meets the moving box
                if clo[0] < hi[0] and chi[0] > lo[0] and lo[2] < chi[2]:
                    gap = max(lo[1] - chi[1], clo[1] - hi[1])
                    worst["side"] = min(worst["side"], gap)
            under = min(rf.under(lo[1]), rf.under(hi[1]), rf.under(min(max(rf.vm, lo[1]), hi[1])))
            worst["top"] = min(worst["top"], under - hi[2])
            for x, y, z in lamps:
                if lo[0] - 0.2 < x < hi[0] + 0.2 and lo[1] - 0.2 < y < hi[1] + 0.2:
                    worst["lamp"] = min(worst["lamp"], z - hi[2])
    NUMBERS[f"clear_{cols}_{eaves:g}m_{cap}t"] = {k: round(v, 3) for k, v in worst.items()} | {
        "span": round(c.span, 2), "rail_z": round(c.rail_z, 2), "hook_high": round(s.hook_high, 2),
        "hook_low": round(c.hook_low, 2)}
    assert worst["side"] >= R.SIDE_GAP - 0.01, worst
    assert worst["top"] >= R.TOP_GAP - 0.01, worst
    assert worst["lamp"] >= 0.0, worst


def test_two_cranes_on_one_runway():
    MW, MC, WC = _mods()
    sc = _hall(w=40.0)
    kid = MC.add(sc, "r1", capacity_t=10, girders=2)
    assert MC.add_second(sc, kid, capacity_t=5, girders=1, name="Crane B", colour="RAL 5015") == "k1.2"
    rs = MC.roots(sc)
    assert sorted(rs) == ["k1", "k1.2"]
    a, b = WC.crane_of(rs["k1"]), WC.crane_of(rs["k1.2"])
    assert a.runway and not b.runway
    sa, sb = C.sizes(a), C.sizes(b)
    # A's bridge at its far limit never passes B's parked place
    a_far = sa.park + sa.limits["bridge"][1] + sa.ec_len / 2
    b_park = a.length - sb.park - sb.ec_len / 2              # B parks at the runway's far end
    NUMBERS["two_cranes"] = {"a_travel": round(sa.limits["bridge"][1], 2), "b_travel": round(sb.limits["bridge"][1], 2),
                             "a_reach_end": round(a_far, 2), "b_parked_from": round(b_park, 2)}
    assert a_far <= b_park + 1e-3
    hp = WC.hook_point(sc, rs["k1.2"])                   # B's hook at its park: near the far end wall
    assert hp.x > 30.0
    with pytest.raises(MW.WorkshopError):                # a third: refused in words
        MC.add_second(sc, kid)
    # the first taken away: B keeps its model and joints, now the first (at the near end, it carries the runway)
    joints = _joints()
    joints.set_value(WC.joint(sc, rs["k1.2"], "bridge"), 3.0)
    b_root, b_joints = rs["k1.2"].name, sorted(j.name for j in sc.fresing.joints if "Crane B" in j.name)
    MC.remove(sc, kid, index=0)
    rs = MC.roots(sc)
    assert list(rs) == ["k1"] and rs["k1"].name == b_root
    assert sorted(j.name for j in sc.fresing.joints if "rane" in j.name) == b_joints
    assert WC.crane_of(rs["k1"]).runway
    assert abs(joints.get_value(WC.joint(sc, rs["k1"], "bridge")) - 3.0) < 1e-4
    MC.remove(sc, kid)
    assert MC.roots(sc) == {} and not [j for j in sc.fresing.joints if "rane" in j.name]


def test_place_the_machine_leaves_the_crane_where_it_is():
    """F1 (0620d): Place the machine moves every model root but the workshop's own – its cranes stay with the hall."""
    MW, MC, WC = _mods()
    sc = _hall()
    MC.add(sc, "r1")
    root = MC.roots(sc)["k1"]
    assert root not in MW.machine_roots(sc)
    was = root.matrix_world.copy()
    MW.place_machine(sc, 5.0, 5.0, 30.0)
    assert root.matrix_world == was


def test_a_room_that_goes_takes_its_crane():
    MW, MC, WC = _mods()
    sc = _hall()
    MC.add(sc, "r1")
    ws = MW.get(sc)
    MW.remove_wall(sc, ws.walls[0].id)
    assert MC.roots(sc) == {}
    assert not any("Overhead crane" in j.name for j in sc.fresing.joints)
    assert any("no room" in p for p in MW.problems(sc))       # the entry stays, said
    MW.remove(sc)                                             # the workshop removed: nothing of a crane is left
    assert not [ob for ob in bpy.data.objects if WC.TAG in ob]


def test_every_kind_of_change_keeps_the_crane_in_place():
    """0620a's changes (a corner, a wall, a room, an opening, a column, the detail, the plan moved): the crane is the
    same objects with the same joints, values and lead motion – remade in place only where its sizes change, moved
    (its root only) where its place does, untouched otherwise."""
    MW, MC, WC = _mods()
    sc = _empty()
    MW.new_from(sc, W.example())
    MC.add(sc, "hall", capacity_t=10)
    root = MC.roots(sc)["k1"]
    joints = _joints()
    joints.set_value(WC.joint(sc, root, "bridge"), 5.0)
    WC.lift_and_move(sc, root, (6.0, 8.0, 1.0), (18.0, 14.0, 1.0))
    st = _crane_state(sc, root)

    class Plan:                                          # maker_plan's two places of the plan (0620b's R4)
        def __init__(self, dx):
            self.dx = dx

        def to_floor(self, x, y):
            return x + self.dx, y + 2.0 * self.dx

        def from_floor(self, x, y):
            return x - self.dx, y - 2.0 * self.dx

    steps = [
        ("corner", lambda: (MW.move_corner(sc, "A", 0.0, -1.0), MW.move_corner(sc, "B", 26.0, -1.0)), "remade"),
        ("wall", lambda: MW.set_wall(sc, "wFA", thickness=0.45), "remade"),
        ("room", lambda: MW.set_room(sc, "hall", eaves=10.0), "remade"),
        ("opening", lambda: MW.set_opening(sc, "o2", at=19.0), None),
        ("column", lambda: MW.set_room(sc, "hall", column_bay=5.0), "remade"),
        ("detail", lambda: MW.set_detail(sc, "FULL" if MW.detail(sc) != "FULL" else "SHELL"), None),
        ("plan moved", lambda: MW.follow_plan(sc, Plan(0.0), Plan(3.0)), "moved"),
    ]
    for kind, do, what in steps:
        was = root.matrix_basis.copy()
        do()
        root = MC.roots(sc)["k1"]
        assert _crane_state(sc, root) == st, kind
        done = {k: MC.TIMES.get(k, 0) for k in ("made", "remade", "moved", "removed")}
        assert done["made"] == done["removed"] == 0, (kind, done)
        if what is None:
            assert done == {"made": 0, "remade": 0, "moved": 0, "removed": 0}, (kind, done)
            assert root.matrix_basis == was, kind
        else:
            assert done[what] == 1, (kind, done)
        want = R.plan(MW.get(sc))[0]
        assert want.made and np.allclose(np.array(root.matrix_basis), np.array(want.matrix), atol=1e-5), kind
        if kind == "plan moved":                         # the plan 3 m along x, 6 m along y: the crane with it
            assert np.allclose(np.array(root.matrix_basis.translation - was.translation), (3.0, 6.0, 0.0), atol=1e-4)


def test_set_crane_and_set_runway():
    MW, MC, WC = _mods()
    sc = _hall(cols="none")
    kid = MC.add(sc, "r1", capacity_t=5)
    root = MC.roots(sc)["k1"]
    MC.set_crane(sc, kid, 0, capacity_t=20, colour="RAL 2004")
    assert MC.roots(sc)["k1"] == root and WC.crane_of(root).capacity_t == 20
    fit = R.plan(MW.get(sc))[0].rail_fit
    MC.set_runway(sc, kid, rail_z=round(fit - 1.0, 3))
    assert abs(WC.crane_of(root).rail_z - (fit - 1.0)) < 1e-3
    MC.set_runway(sc, kid, rail_z=None)
    assert abs(WC.crane_of(root).rail_z - fit) < 1e-3
    for bad in (lambda: MC.set_crane(sc, kid, 0, span=12.0), lambda: MC.set_runway(sc, kid, on="air"),
                lambda: MC.set_runway(sc, kid, colour="x"), lambda: MC.set_crane(sc, "k9", 0, capacity_t=1),
                lambda: MC.add(sc, "nowhere"), lambda: MC.set_crane(sc, kid, 3, capacity_t=1)):
        with pytest.raises(MW.WorkshopError):
            bad()


def test_hold_puts_off_the_cranes_until_released():
    MW, MC, WC = _mods()
    sc = _hall()
    MC.add(sc, "r1")
    root = MC.roots(sc)["k1"]
    z0 = WC.crane_of(root).rail_z
    MC.HOLD[0] += 1
    try:
        MW.set_room(sc, "r1", eaves=9.0)
        assert WC.crane_of(root).rail_z == z0 and MC.PENDING[0]
    finally:
        done = MC.release(sc)
    assert MC.HOLD[0] == 0 and done["remade"] == 1 and WC.crane_of(root).rail_z > z0 + 0.9


def test_a_broken_or_newer_crane_entry_is_said_in_words():
    MW, MC, WC = _mods()
    sc = _hall()
    MC.add(sc, "r1")
    ws = MW.copy(sc)
    ws.cranes[0]["cranes"][0]["capacity_t"] = "lots"           # a hand-edited text
    ws.cranes[0]["cranes"][0]["anti_sway"] = {"on": True}      # a newer app's choice
    ws.cranes.append({"id": 7, "room": None})
    MW.rebuild(sc, ws, set())
    said = MW.problems(sc)
    assert said and all(isinstance(s, str) and "Traceback" not in s for s in said)
    assert "k1" in MC.roots(sc)
    assert MW.get(sc).cranes[0]["cranes"][0]["anti_sway"] == {"on": True}   # kept as it was


def test_save_reopen_and_undo(tmp_path):
    MW, MC, WC = _mods()
    sc = _hall()
    MC.add(sc, "r1")
    root = MC.roots(sc)["k1"]
    _joints().set_value(WC.joint(sc, root, "bridge"), 4.0)
    st = _crane_state(sc, root)
    path = str(tmp_path / "cranes.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    MW.forget()
    assert _crane_state(sc, MC.roots(sc)["k1"]) == st
    MW.set_room(sc, "r1", eaves=9.0)                        # it goes on from there
    assert _crane_state(sc, MC.roots(sc)["k1"]) == st
    # undo: a crane added and Ctrl+Z – the crane and its entry go together
    sc = _hall()
    bpy.ops.ed.undo_push(message="hall")
    MC.add(sc, "r1")
    bpy.ops.ed.undo_push(message="crane")
    MW.set_room(sc, "r1", eaves=9.0)
    bpy.ops.ed.undo_push(message="eaves")
    bpy.ops.ed.undo()
    sc = bpy.context.scene
    MW.forget()
    assert MW.get(sc).rooms[0].eaves == 8.0 and "k1" in MC.roots(sc)
    rz = WC.crane_of(MC.roots(sc)["k1"]).rail_z
    bpy.ops.ed.undo()
    sc = bpy.context.scene
    MW.forget()
    assert MC.roots(sc) == {} and not MW.get(sc).cranes
    bpy.ops.ed.redo()
    sc = bpy.context.scene
    MW.forget()
    assert abs(WC.crane_of(MC.roots(sc)["k1"]).rail_z - rz) < 1e-6
    MW.set_room(sc, "r1", eaves=10.0)                       # and it goes on from there
    assert WC.crane_of(MC.roots(sc)["k1"]).rail_z > rz + 1.9


def test_crowded_scene_costs():
    """25,000 other objects: what a crane costs (0498's floors – a new object rebuilds Blender's relations)."""
    MW, MC, WC = _mods()
    sc = _hall()
    me = bpy.data.meshes.new("dot")
    coll = bpy.data.collections.new("crowd")
    for i in range(25000):
        coll.objects.link(bpy.data.objects.new(f"o{i}", me))
    sc.collection.children.link(coll)
    bpy.context.view_layer.update()
    t0 = steady.start(steady.own_cpu)                     # task 0745b: this thread's processor time, on the yardstick (the three that are checked)
    MC.add(sc, "r1")
    NUMBERS["crowd_add_s"] = round(steady.since(t0), 3)
    bpy.context.view_layer.update()
    t0 = steady.start(steady.own_cpu)
    MW.set_room(sc, "r1", eaves=9.0)
    NUMBERS["crowd_eaves_s"] = round(steady.since(t0), 3)
    NUMBERS["crowd_eaves_sync"] = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in MC.TIMES.items()}
    t0 = steady.start(steady.own_cpu)
    MW.set_room(sc, "r1", roof_lights=2)               # a change that does not touch the crane
    NUMBERS["crowd_untouched_s"] = round(steady.since(t0), 3)
    NUMBERS["crowd_untouched_sync"] = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in MC.TIMES.items()}
    assert MC.TIMES["remade"] == MC.TIMES["moved"] == 0
    t0 = time.perf_counter()
    MW.set_room(sc, "r1", roof_lights=0)
    MC.HOLD[0] += 1
    MW.set_room(sc, "r1", roof_lights=2)
    MC.release(sc)
    NUMBERS["crowd_two_changes_one_held_s"] = round(time.perf_counter() - t0, 3)
    assert NUMBERS["crowd_add_s"] < 20.0 and NUMBERS["crowd_eaves_s"] < 3.0 and NUMBERS["crowd_untouched_s"] < 2.0
