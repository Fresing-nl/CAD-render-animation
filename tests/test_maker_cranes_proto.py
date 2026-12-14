"""PROTOTYPE tests (prep P0623, branch ``prep/0623-runway-cranes`` – never merged): cranes on a runway in a workshop.
Writes the numbers to tasks/0623_prep/numbers.json when FR_P0623_NUMBERS is set.

    FR_P0623_NUMBERS=tasks/0623_prep/numbers.json ~/venv/bin/python -m pytest -q -s tests/test_maker_cranes_proto.py
"""

from __future__ import annotations

import json
import os
import time

import numpy as np
import pytest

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
    from fresing_render.blender import maker_cranes
    maker_cranes.register()
    yield
    maker_cranes.unregister()
    out = os.environ.get("FR_P0623_NUMBERS")
    if out:
        with open(out, "w") as f:
            json.dump(NUMBERS, f, indent=1, sort_keys=True)
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _mods():
    from fresing_render.blender import maker_cranes, maker_workshop, workshop_crane
    return maker_workshop, maker_cranes, workshop_crane


def _hall(eaves=8.0, cols="walls", w=30.0, d=18.0, lamps="highbay", across=None):
    from fresing_render.blender import workspaces
    MW, MC, WC = _mods()
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    MW.forget()
    ws = W.rectangle(w, d, eaves=eaves, roof="pitched", pitch=8)
    ws.rooms[0].columns = cols
    ws.rooms[0].lamps = lamps
    ws.rooms[0].column_across = across
    MW.new_from(sc, ws)
    return sc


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
    # the lamps were raised above the crane (the room's lamp drop set)
    assert MW.get(sc).rooms[0].lamp_drop is not None
    j = WC.joint(sc, root, "bridge")
    from fresing_render.blender import joints
    joints.set_value(j, 5.0)
    WC.lift_and_move(sc, root, (8.0, 9.0, 1.0), (20.0, 6.0, 1.0))
    # the eaves 8 -> 10 m: the crane goes up 2 m, remade in place, its joint and lead motion kept
    names_before = sorted(x.name for x in sc.fresing.joints)
    t0 = time.perf_counter()
    MW.set_room(sc, "r1", eaves=10.0)
    NUMBERS["eaves_change_s"] = round(time.perf_counter() - t0, 3)
    NUMBERS["eaves_change_sync"] = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in MC.TIMES.items()}
    root = MC.roots(sc)["k1"]
    c2 = WC.crane_of(root)
    assert abs(c2.rail_z - c.rail_z - 2.0) < 0.05, (c.rail_z, c2.rail_z)
    assert sorted(x.name for x in sc.fresing.joints) == names_before
    assert abs(joints.get_value(WC.joint(sc, root, "bridge")) - 5.0) < 1e-4
    assert len(sc.fresing.lead_motions) == 1
    # the hall 6 m longer (two corners moved): the runway grows, the bridge travels further
    ws = MW.get(sc)
    xs = sorted({p[0] for p in ws.nodes.values()})
    far = [k for k, p in ws.nodes.items() if abs(p[0] - xs[-1]) < 1e-6]
    lim0 = C.sizes(c2).limits["bridge"][1]
    t0 = time.perf_counter()
    for k in far:
        x, y = MW.get(sc).nodes[k]
        MW.move_corner(sc, k, x + 6.0, y)
    NUMBERS["two_corner_moves_s"] = round(time.perf_counter() - t0, 3)
    c3 = WC.crane_of(MC.roots(sc)["k1"])
    assert abs(c3.length - c2.length - 6.0) < 1e-3
    assert abs(C.sizes(c3).limits["bridge"][1] - lim0 - 6.0) < 1e-3


@pytest.mark.parametrize("cols,eaves,cap,g", [("walls", 8.0, 10, 2), ("none", 6.0, 5, 1), ("grid", 12.0, 32, 2),
                                               ("walls", 7.0, 50, 2)])
def test_clear_of_columns_walls_roof_and_lamps(cols, eaves, cap, g):
    MW, MC, WC = _mods()
    sc = _hall(eaves=eaves, cols=cols, across=9.0 if cols == "grid" else None)
    MC.add(sc, "r1", capacity_t=cap, girders=g)
    assert not [p for p in R.plan(MW.get(sc)) if p.problems and "lamps" not in p.problems[0]]
    root = MC.roots(sc)["k1"]
    c = WC.crane_of(root)
    s = C.sizes(c)
    from fresing_render.blender import joints
    ws_objs = MW.objects(sc)
    ws = MW.get(sc)
    h, b = W._section(ws.rooms[0].column_section, eaves)[:2]
    cols_box = [(np.array((x - b / 2, y - h / 2, 0.0)), np.array((x + b / 2, y + h / 2, top)))
                for x, y, top in W.column_points(ws, "r1")]
    lamps = W.lamp_points(ws, "r1")
    worst = {"side": 9.0, "top": 9.0, "lamp": 9.0}
    for b in (0.0, s.limits["bridge"][1]):
        for t in s.limits["trolley"]:
            joints.set_value(WC.joint(sc, root, "bridge"), b)
            joints.set_value(WC.joint(sc, root, "trolley"), t)
            bpy.context.view_layer.update()
            lo, hi = _world_box(_moving(WC, root))
            # the sides: inside the walls' inner faces / the columns' inner faces (y across this hall)
            worst["side"] = min(worst["side"], lo[1] - 0.15, 18.0 - 0.15 - hi[1])
            for clo, chi in cols_box:      # no column box meets the moving box
                if clo[0] < hi[0] and chi[0] > lo[0] and lo[2] < chi[2]:
                    gap = max(lo[1] - chi[1], clo[1] - hi[1])
                    worst["side"] = min(worst["side"], gap)
            under = min(8.0 * 0 + ws.rooms[0].eaves - W.SINK + np.tan(np.radians(8)) * min(lo[1], 18 - hi[1]), 99)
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
    MC.add_second(sc, kid, capacity_t=5, girders=1, name="Crane B", colour="RAL 5015")
    rs = MC.roots(sc)
    assert sorted(rs) == ["k1", "k1.2"]
    a, b = WC.crane_of(rs["k1"]), WC.crane_of(rs["k1.2"])
    assert a.runway and not b.runway
    sa, sb = C.sizes(a), C.sizes(b)
    # A's bridge at its far limit and B's at its far limit never pass each other's parked place
    a_far = sa.park + sa.limits["bridge"][1] + sa.ec_len / 2
    b_park = a.length - sb.park - sb.ec_len / 2              # B parks at the runway's far end
    NUMBERS["two_cranes"] = {"a_travel": round(sa.limits["bridge"][1], 2), "b_travel": round(sb.limits["bridge"][1], 2),
                             "a_reach_end": round(a_far, 2), "b_parked_from": round(b_park, 2)}
    assert a_far <= b_park + 1e-3
    # B's hook in world: at its park it is near the far end wall
    hp = WC.hook_point(sc, rs["k1.2"])
    assert hp.x > 30.0


@pytest.mark.xfail(reason="prep P0639: 0623's F1 is fixed on main (maker_workshop.NOT_MACHINE) - 0623a turns this test round", strict=True)
def test_place_the_machine_moves_the_crane_too():
    """Finding: 0620d's Place the machine moves every model root – the workshop's cranes are model roots."""
    MW, MC, WC = _mods()
    sc = _hall()
    MC.add(sc, "r1")
    root = MC.roots(sc)["k1"]
    NUMBERS["crane_is_a_machine_root"] = root in MW.machine_roots(sc)
    assert root in MW.machine_roots(sc)


def test_a_room_that_goes_takes_its_crane():
    MW, MC, WC = _mods()
    sc = _hall()
    MC.add(sc, "r1")
    ws = MW.get(sc)
    MW.remove_wall(sc, ws.walls[0].id)
    assert MC.roots(sc) == {}
    assert not any("Overhead crane" in j.name for j in sc.fresing.joints)


def test_crowded_scene_costs():
    """25,000 other objects: what a room change costs with a crane in it."""
    MW, MC, WC = _mods()
    sc = _hall()
    me = bpy.data.meshes.new("dot")
    coll = bpy.data.collections.new("crowd")
    for i in range(25000):
        coll.objects.link(bpy.data.objects.new(f"o{i}", me))
    sc.collection.children.link(coll)
    bpy.context.view_layer.update()
    t0 = time.perf_counter()
    MC.add(sc, "r1")
    NUMBERS["crowd_add_s"] = round(time.perf_counter() - t0, 3)
    bpy.context.view_layer.update()
    t0 = time.perf_counter()
    MW.set_room(sc, "r1", eaves=9.0)
    NUMBERS["crowd_eaves_s"] = round(time.perf_counter() - t0, 3)
    NUMBERS["crowd_eaves_sync"] = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in MC.TIMES.items()}
    t0 = time.perf_counter()
    MW.set_room(sc, "r1", roof_lights=2)               # a change that does not touch the crane
    NUMBERS["crowd_untouched_s"] = round(time.perf_counter() - t0, 3)
    NUMBERS["crowd_untouched_sync"] = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in MC.TIMES.items()}
    t0 = time.perf_counter()
    MW.set_room(sc, "r1", roof_lights=0)
    MC.HOLD[0] = 1
    MW.set_room(sc, "r1", roof_lights=2)
    MC.HOLD[0] = 0
    NUMBERS["crowd_two_changes_one_held_s"] = round(time.perf_counter() - t0, 3)


def test_a_bay_too_narrow_is_said():
    ws = W.rectangle(30, 18, eaves=8.0, roof="pitched", pitch=8)
    ws.rooms[0].columns = "grid"
    ws.cranes.append(R.new_entry(ws, "r1"))
    p = R.plan(ws)[0]
    NUMBERS["narrow_bay_problem"] = p.problems
    assert any("does not fit between" in t for t in p.problems)


def test_plan_speed():
    ws = W.rectangle(60, 30, eaves=12.0, roof="pitched", pitch=6)
    ws.rooms[0].columns = "walls"
    ws.cranes.append(R.new_entry(ws, "r1", capacity_t=20))
    ws.cranes[0]["cranes"].append({"capacity_t": 10})
    t0 = time.perf_counter()
    for _ in range(5):
        R.plan(ws)
    NUMBERS["plan_two_cranes_s"] = round((time.perf_counter() - t0) / 5, 4)
