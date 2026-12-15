"""Independent tests of task 0623a's cranes in the scene (blender/maker_cranes.py with maker_workshop.py) – written
from the brief and tasks/0623_prep/DESIGN.md §3, §4, §6 by a tester who did not write the code. Blender as a module."""

from __future__ import annotations

import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_crane as C  # noqa: E402
from fresing_render.core import workshop_runway as R  # noqa: E402

EPS = 3e-3


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def mods():
    from fresing_render.blender import joints, maker_cranes, maker_workshop, workshop_crane
    return maker_workshop, maker_cranes, workshop_crane, joints


def empty():
    from fresing_render.blender import workspaces
    MW, MC, _, _ = mods()
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    MW.forget()
    MC.HOLD[0] = 0
    return sc


def make_hall(w=30.0, d=18.0, eaves=8.0, roof="pitched", cols="walls", lamps="highbay", turn=0.0, at=(0.0, 0.0)):
    MW, _, _, _ = mods()
    sc = empty()
    ws = W.rectangle(w, d, eaves=eaves, roof=roof, doors=True)
    ws.rooms[0].columns = cols
    ws.rooms[0].lamps = lamps
    if turn or at != (0.0, 0.0):
        a = math.radians(turn)
        for k, (x, y) in list(ws.nodes.items()):
            ws.nodes[k] = (at[0] + x * math.cos(a) - y * math.sin(a), at[1] + x * math.sin(a) + y * math.cos(a))
    MW.new_from(sc, ws)
    return sc


def joint_items(sc):
    return sorted(j.name for j in sc.fresing.joints)


def jlimits(j):
    return j.slide_min, j.slide_max


def world_pts(ob):
    if ob.type != "MESH" or not len(ob.data.vertices):
        return np.zeros((0, 3))
    co = np.empty(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    m = np.array(ob.matrix_world)
    return co @ m[:3, :3].T + m[:3, 3]


def moving_objects(WC, root):
    have = WC.objects(root)
    return [ob for k, ob in have.items() if "/" in k and k.split("/")[0] in ("bridge", "trolley", "hook")]


def all_crane_objects(WC, root):
    return [ob for k, ob in WC.objects(root).items()]


def clear_at_limits(sc, root, ws=None, rid="r1"):
    """The smallest (side to walls, side to columns, top to roof) of the real meshes over the bridge and trolley
    limits (hook up)."""
    MW, MC, WC, J = mods()
    ws = ws or MW.get(sc)
    rf = W.room_frame(ws, rid)
    jb, jt, jh = WC.joint(sc, root, "bridge"), WC.joint(sc, root, "trolley"), WC.joint(sc, root, "hoist")
    J.set_value(jh, 0.0)
    out = [math.inf, math.inf, math.inf]
    dep, fl = rf.section[0], rf.section[1]
    cols = [(rf.uv(x, y), t) for x, y, t in rf.columns]
    for b in jlimits(WC.joint(sc, root, "bridge")):
        for t in jlimits(WC.joint(sc, root, "trolley")):
            J.set_value(WC.joint(sc, root, "bridge"), b)
            J.set_value(WC.joint(sc, root, "trolley"), t)
            bpy.context.view_layer.update()
            bpy.context.view_layer.update()
            for ob in moving_objects(WC, root):
                P = world_pts(ob)
                if not len(P):
                    continue
                uv = np.array([rf.uv(x, y) for x, y in P[:, :2]])
                v0, v1 = uv[:, 1].min(), uv[:, 1].max()
                u0, u1 = uv[:, 0].min(), uv[:, 0].max()
                out[0] = min(out[0], v0 - (rf.vmin + rf.wall_gap), (rf.vmax - rf.wall_gap) - v1)
                under = np.array([rf.under(v) for v in uv[:, 1]])
                out[2] = min(out[2], float((under - P[:, 2]).min()))
                for (cu, cv), top in cols:
                    du = max(cu - fl / 2 - u1, u0 - (cu + fl / 2), 0.0)
                    dv = max(cv - dep / 2 - v1, v0 - (cv + dep / 2), 0.0)
                    out[1] = min(out[1], max(du, dv) if not (du > 0 and dv > 0) else math.hypot(du, dv))
    J.set_value(jb, 0.0)
    J.set_value(jt, 0.0)
    return out


def top_of(sc, root):
    _, _, WC, _ = mods()
    bpy.context.view_layer.update()
    return max(world_pts(ob)[:, 2].max() for ob in moving_objects(WC, root) if ob.type == "MESH"
               and len(ob.data.vertices))


# ----------------------------------------------------------------------------------------------- a crane that can no
# longer stand: DESIGN §4.8 "no model, the entry stays with a sentence". Task 0623a's worker took this as: a crane made
# before is HIDDEN (its collection, view + render), so its joints and lead motions come back with it; this tester's
# first version wanted it removed (finding F1) and found it standing through the roof – now it must not be seen.


def hidden(root) -> bool:
    return all(c.hide_viewport and c.hide_render for c in root.users_collection)

def test_eaves_lowered_until_the_crane_cannot_stand():
    MW, MC, WC, J = mods()
    sc = make_hall(eaves=8.0, cols="none", roof="flat")
    MC.add(sc, "r1")
    assert "k1" in MC.roots(sc)
    MW.set_room(sc, "r1", eaves=3.3)                     # too low for any crane
    said = MW.problems(sc)
    assert any("crane" in s.lower() for s in said), said
    roots = MC.roots(sc)
    if "k1" in roots:
        top = top_of(sc, roots["k1"])
        rf = W.room_frame(MW.get(sc), "r1")
        assert top <= rf.under(rf.vm) or hidden(roots["k1"]), \
            f"the old crane is shown and stands {top - rf.under(rf.vm):.2f} m through the roof"
    MW.set_room(sc, "r1", eaves=8.0)                     # back up: shown again, as it stands
    assert "k1" in MC.roots(sc) and not hidden(MC.roots(sc)["k1"])


def test_roof_taken_off_the_crane_goes():
    MW, MC, WC, J = mods()
    sc = make_hall(eaves=8.0)
    MC.add(sc, "r1")
    MW.set_room(sc, "r1", roof="open")
    said = MW.problems(sc)
    assert any("hall" in s.lower() or "roof" in s.lower() for s in said if "crane" in s.lower()), said
    assert "k1" not in MC.roots(sc) or hidden(MC.roots(sc)["k1"]), "a room without a roof shows no crane"


def test_hall_narrowed_until_the_crane_cannot_stand():
    MW, MC, WC, J = mods()
    sc = make_hall(eaves=8.0, cols="none")
    MC.add(sc, "r1")
    ws = MW.get(sc)
    # C and D (y = 18) to y = 5.4: 5.4 m wide, below a crane's 5 m span + its reach + gaps
    MW.move_corner(sc, "C", 30.0, 5.4)
    MW.move_corner(sc, "D", 0.0, 5.4)
    said = MW.problems(sc)
    assert any("crane" in s.lower() for s in said), said
    roots = MC.roots(sc)
    if "k1" in roots and not hidden(roots["k1"]):
        side, _col, _top = clear_at_limits(sc, roots["k1"])
        assert side >= 0.0, f"the old crane is shown and reaches {-side:.2f} m through the walls"


def test_crane_comes_back_when_the_room_comes_back():
    MW, MC, WC, J = mods()
    sc = make_hall()
    MC.add(sc, "r1", name="Back")
    ws = MW.get(sc)
    w = ws.wall("wBC")
    keep = (w.a, w.b, w.thickness)
    MW.remove_wall(sc, "wBC")
    assert "k1" not in MC.roots(sc)
    assert MW.get(sc).cranes, "the entry stays"
    ws = MW.copy(sc)
    ws.add_wall(keep[0], keep[1], keep[2]) if keep[0] in ws.nodes and keep[1] in ws.nodes else None
    if keep[0] not in ws.nodes or keep[1] not in ws.nodes:
        pytest.skip("remove_wall took the corners with it")
    ws.sync_rooms()
    rid = ws.rooms[0].id
    for e in ws.cranes:
        e["room"] = rid
    MW.new_from(sc, ws)
    assert "k1" in MC.roots(sc)
    assert WC.crane_of(MC.roots(sc)["k1"]).name == "Back"


# ------------------------------------------------------------------------------------------- 0617's own cranes

def test_a_free_standing_0617_crane_is_left_alone_by_the_workshop():
    MW, MC, WC, J = mods()
    sc = make_hall()
    own = WC.make(sc, C.Crane(span=8.0, length=10.0, rail_z=5.0, supports="COLUMNS"), at=(50.0, 50.0, 0.0))
    name = own.name
    n_joints = len(sc.fresing.joints)
    MC.add(sc, "r1")
    MW.set_room(sc, "r1", eaves=9.0)
    MW.move_corner(sc, "B", 32.0, 0.0)
    assert name in bpy.data.objects, "a crane the user made outside the workshop was removed by a workshop change"
    assert len([j for j in sc.fresing.joints]) >= n_joints + 3
    assert "k1" in MC.roots(sc)
    assert own not in MC.roots(sc).values()
    # F1: Place the machine leaves 0617's own crane too
    assert bpy.data.objects[name] not in MW.machine_roots(sc)
    MW.remove(sc)
    assert name in bpy.data.objects, "removing the workshop removed a crane that is not the workshop's"


# ------------------------------------------------------------------------------------------- remake in place

def _state(sc, root):
    _, _, WC, J = mods()
    return {"root": root.as_pointer(), "objs": sorted((k, ob.as_pointer()) for k, ob in WC.objects(root).items()),
            "joints": joint_items(sc),
            "bridge": round(J.get_value(WC.joint(sc, root, "bridge")), 4),
            "trolley": round(J.get_value(WC.joint(sc, root, "trolley")), 4),
            "lead": [(lm.name, len(lm.rows)) for lm in sc.fresing.lead_motions]}


CHANGES = {
    "corner": lambda MW, sc: (MW.move_corner(sc, "B", 32.0, 0.0), MW.move_corner(sc, "C", 32.0, 18.0)),
    "corner_across": lambda MW, sc: (MW.move_corner(sc, "C", 30.0, 19.0), MW.move_corner(sc, "D", 0.0, 19.0)),
    "plan_moved": lambda MW, sc: [MW.move_corner(sc, k, x + 3.0, y - 2.0)
                                  for k, (x, y) in sorted(MW.get(sc).nodes.items())],
    "eaves": lambda MW, sc: MW.set_room(sc, "r1", eaves=9.5),
    "pitch": lambda MW, sc: MW.set_room(sc, "r1", pitch=14.0),
    "roof_mono": lambda MW, sc: MW.set_room(sc, "r1", roof="mono"),
    "columns_none": lambda MW, sc: MW.set_room(sc, "r1", columns="none"),
    "section": lambda MW, sc: MW.set_room(sc, "r1", column_section="HEA 300"),
    "wall": lambda MW, sc: MW.set_wall(sc, "wDA", thickness=0.45),
    "opening": lambda MW, sc: MW.set_opening(sc, MW.get(sc).openings[0].id, width=3.0),
    "detail": lambda MW, sc: MW.set_detail(sc, "SHELL"),
    "lamps_none": lambda MW, sc: MW.set_room(sc, "r1", lamps="none"),
}


@pytest.mark.parametrize("kind", list(CHANGES))
def test_change_keeps_the_same_objects_joints_and_values(kind):
    MW, MC, WC, J = mods()
    sc = make_hall()
    MC.add(sc, "r1")
    root = MC.roots(sc)["k1"]
    J.set_value(WC.joint(sc, root, "bridge"), 6.0)
    J.set_value(WC.joint(sc, root, "trolley"), 1.5)
    WC.lift_and_move(sc, root, (8.0, 9.0, 1.0), (20.0, 6.0, 1.0))
    before = _state(sc, root)
    CHANGES[kind](MW, sc)
    roots = MC.roots(sc)
    assert "k1" in roots
    root = roots["k1"]
    after = _state(sc, root)
    assert after == before, (kind, {k: (before[k], after[k]) for k in before if before[k] != after[k]})
    # the model agrees with the plan
    p = next(x for x in R.plan(MW.get(sc)) if x.id == "k1")
    bpy.context.view_layer.update()
    M = np.array(root.matrix_world)
    assert np.allclose(M, np.array(p.matrix), atol=1e-4), (kind, M, p.matrix)
    c = WC.crane_of(root)
    assert c.span == pytest.approx(p.crane.span, abs=1e-4)
    assert c.length == pytest.approx(p.crane.length, abs=1e-4)
    assert c.rail_z == pytest.approx(p.crane.rail_z, abs=1e-4)
    # and it still clears the hall
    side, col, top = clear_at_limits(sc, root)
    assert side >= R.SIDE_GAP - EPS and col >= R.SIDE_GAP - EPS and top >= R.TOP_GAP - EPS, (kind, side, col, top)


def test_nothing_remade_when_nothing_changed():
    MW, MC, WC, J = mods()
    sc = make_hall()
    MC.add(sc, "r1")
    ws = MW.get(sc)
    done = MC.sync(sc, ws)
    assert not any(done.get(k) for k in ("made", "remade", "moved", "removed")), done
    MW.add_column(sc, 60.0, 60.0)                       # far outside: the crane does not change
    done = MC.sync(sc, MW.get(sc))
    assert not any(done.get(k) for k in ("made", "remade", "moved", "removed")), done


def test_bridge_value_brought_inside_a_shorter_runway():
    MW, MC, WC, J = mods()
    sc = make_hall()
    MC.add(sc, "r1")
    root = MC.roots(sc)["k1"]
    jb = WC.joint(sc, root, "bridge")
    J.set_value(jb, jlimits(jb)[1])
    MW.move_corner(sc, "B", 15.0, 0.0)
    MW.move_corner(sc, "C", 15.0, 18.0)
    root = MC.roots(sc)["k1"]
    jb = WC.joint(sc, root, "bridge")
    lo, hi = jlimits(jb)
    v = J.get_value(jb)
    assert lo - 1e-4 <= v <= hi + 1e-4, (v, lo, hi)
    side, col, top = clear_at_limits(sc, root)
    bpy.context.view_layer.update()
    # the bridge at its value lies inside the hall's end walls
    rf = W.room_frame(MW.get(sc), "r1")
    J.set_value(jb, v)
    bpy.context.view_layer.update()
    us = np.concatenate([[rf.uv(x, y)[0] for x, y in world_pts(ob)[:, :2]] for ob in moving_objects(WC, root)])
    assert us.max() <= rf.umax - rf.wall_gap + EPS, us.max()


@pytest.mark.parametrize("turn", [30.0, 90.0, -135.0])
def test_turned_hall_clear_on_the_real_meshes(turn):
    MW, MC, WC, J = mods()
    sc = make_hall(turn=turn, at=(20.0, -7.0))
    MC.add(sc, "r1", capacity_t=32, girders=2)
    root = MC.roots(sc)["k1"]
    side, col, top = clear_at_limits(sc, root)
    assert side >= R.SIDE_GAP - EPS and col >= R.SIDE_GAP - EPS and top >= R.TOP_GAP - EPS, (side, col, top)


@pytest.mark.parametrize("rid,cap,g", [("hall", 50.0, 2), ("hall", 5.0, 1), ("shop", 10.0, 2), ("shop", 1.0, 1)])
def test_example_rooms_clear_on_the_real_meshes(rid, cap, g):
    MW, MC, WC, J = mods()
    sc = empty()
    MW.new_from(sc, W.example())
    kid = MC.add(sc, rid, capacity_t=cap, girders=g)
    roots = MC.roots(sc)
    assert kid in roots, MW.problems(sc)
    side, col, top = clear_at_limits(sc, roots[kid], rid=rid)
    assert side >= R.SIDE_GAP - EPS and col >= R.SIDE_GAP - EPS and top >= R.TOP_GAP - EPS, (side, col, top)


def test_lamps_hang_above_the_crane_after_add():
    MW, MC, WC, J = mods()
    sc = make_hall(roof="pitched", lamps="highbay")
    MC.add(sc, "r1")
    root = MC.roots(sc)["k1"]
    top = top_of(sc, root)
    ws = MW.get(sc)
    p = next(x for x in R.plan(ws) if x.id == "k1")
    xs = [a for a, b in p.area]
    ys = [b for a, b in p.area]
    low = min(z for x, y, z in W.lamp_points(ws, "r1") if min(xs) <= x <= max(xs) and min(ys) <= y <= max(ys))
    assert low - top >= R.LAMP_CLEAR - EPS, f"lamps {low - top:.3f} m above the crane"
    assert not [s for s in MW.problems(sc) if "lamp" in s.lower()]


def test_lamps_set_lower_after_add_are_said():
    MW, MC, WC, J = mods()
    sc = make_hall(lamps="highbay")
    MC.add(sc, "r1")
    MW.set_room(sc, "r1", lamp_drop=2.0)
    assert any("lamp" in s.lower() for s in MW.problems(sc))


# ------------------------------------------------------------------------------------------- HOLD and release

def test_hold_nested():
    MW, MC, WC, J = mods()
    sc = make_hall()
    MC.add(sc, "r1")
    z0 = WC.crane_of(MC.roots(sc)["k1"]).rail_z
    MC.HOLD[0] += 1
    MC.HOLD[0] += 1
    try:
        MW.set_room(sc, "r1", eaves=10.0)
        assert WC.crane_of(MC.roots(sc)["k1"]).rail_z == pytest.approx(z0)
        MC.release(sc)
        assert MC.HOLD[0] == 1
        assert WC.crane_of(MC.roots(sc)["k1"]).rail_z == pytest.approx(z0)
    finally:
        done = MC.release(sc)
    assert MC.HOLD[0] == 0
    assert WC.crane_of(MC.roots(sc)["k1"]).rail_z > z0 + 1.9
    MC.release(sc)                                        # one too many: never below 0
    assert MC.HOLD[0] == 0


def test_hold_left_up_does_not_survive_opening_another_project(tmp_path):
    MW, MC, WC, J = mods()
    sc = make_hall()
    MC.add(sc, "r1")
    path = str(tmp_path / "held.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    MC.HOLD[0] = 1                                         # a drag that never let go (an error in the drag)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    MW.forget()
    z0 = WC.crane_of(MC.roots(sc)["k1"]).rail_z
    MW.set_room(sc, "r1", eaves=10.0)
    z1 = WC.crane_of(MC.roots(sc)["k1"]).rail_z
    MC.HOLD[0] = 0
    assert z1 > z0 + 1.9, "a hold left up from before the project opened keeps the cranes from following"


# -------------------------------------------------------------------------------------------- two cranes, remove

def test_remove_the_second_crane_keeps_the_first():
    MW, MC, WC, J = mods()
    sc = make_hall(w=40.0)
    kid = MC.add(sc, "r1", name="A")
    MC.add_second(sc, kid, name="B")
    a = MC.roots(sc)["k1"]
    J.set_value(WC.joint(sc, a, "bridge"), 4.0)
    a_ptr, a_joints = a.as_pointer(), sorted(j.name for j in sc.fresing.joints if j.name.startswith("A "))
    MC.remove(sc, kid, index=1)
    rs = MC.roots(sc)
    assert list(rs) == ["k1"]
    assert rs["k1"].as_pointer() == a_ptr
    assert sorted(j.name for j in sc.fresing.joints if j.name.startswith("A ")) == a_joints
    assert not [j for j in sc.fresing.joints if j.name.startswith("B ")]
    c = WC.crane_of(rs["k1"])
    assert c.keep_free == 0.0, "with the second crane gone, the first may run the whole runway"
    assert J.get_value(WC.joint(sc, rs["k1"], "bridge")) == pytest.approx(4.0, abs=1e-4)


def test_remove_index_0_the_second_becomes_first_and_draws_the_runway():
    MW, MC, WC, J = mods()
    sc = make_hall(w=40.0)
    kid = MC.add(sc, "r1", name="A")
    MC.add_second(sc, kid, name="B", capacity_t=5)
    MC.remove(sc, kid, index=0)
    rs = MC.roots(sc)
    assert list(rs) == ["k1"]
    root = rs["k1"]
    c = WC.crane_of(root)
    assert c.name == "B" and c.runway and c.keep_free == 0.0
    have = WC.objects(root)
    assert any(k.startswith("runway/") for k in have), "no runway beams after the first crane went"
    # it is now at the near end, not turned
    p = next(x for x in R.plan(MW.get(sc)) if x.id == "k1")
    bpy.context.view_layer.update()
    assert np.allclose(np.array(root.matrix_world), np.array(p.matrix), atol=1e-4)
    assert np.array(root.matrix_world)[0, 0] > 0.99
    side, col, top = clear_at_limits(sc, root)
    assert side >= R.SIDE_GAP - EPS and col >= R.SIDE_GAP - EPS and top >= R.TOP_GAP - EPS


def test_remove_wrong_index_or_runway_said_in_words():
    MW, MC, WC, J = mods()
    sc = make_hall()
    kid = MC.add(sc, "r1")
    for call in (lambda: MC.remove(sc, kid, index=5), lambda: MC.remove(sc, "k9"),
                 lambda: MC.set_crane(sc, kid, 3, capacity_t=5), lambda: MC.add_second(sc, "k9"),
                 lambda: MC.set_runway(sc, kid, on="sideways"), lambda: MC.set_runway(sc, "k9", bay=1),
                 lambda: MC.add(sc, "nope")):
        with pytest.raises(MW.WorkshopError):
            call()
    assert "k1" in MC.roots(sc)


@pytest.mark.parametrize("bad", [dict(capacity_t="lots"), dict(capacity_t=float("nan")), dict(girders=7),
                                 dict(capacity_t=1e300), dict(span=3.0), dict(hook_low=-5.0)])
def test_set_crane_with_odd_values(bad):
    MW, MC, WC, J = mods()
    sc = make_hall()
    kid = MC.add(sc, "r1")
    try:
        MC.set_crane(sc, kid, 0, **bad)
    except MW.WorkshopError as e:
        assert str(e)
    said = MW.problems(sc)                               # never raises
    roots = MC.roots(sc)
    if "k1" in roots:
        c = WC.crane_of(roots["k1"])
        assert not C.problems(c)
        assert math.isfinite(c.capacity_t)
        if "span" in bad:
            p = next(x for x in R.plan(MW.get(sc)) if x.id == "k1")
            assert c.span == pytest.approx(p.crane.span), "span is worked out, never the user's"
    assert isinstance(said, list)


@pytest.mark.parametrize("rail", [None, 4.0, 7.6, 1.0, float("nan"), "high", -3.0])
def test_set_runway_rail_z(rail):
    MW, MC, WC, J = mods()
    sc = make_hall()
    kid = MC.add(sc, "r1")
    try:
        MC.set_runway(sc, kid, rail_z=rail)
    except MW.WorkshopError as e:
        assert str(e)
        return
    said = MW.problems(sc)
    roots = MC.roots(sc)
    if isinstance(rail, float) and math.isfinite(rail) and rail > 7.0:
        assert any("crane" in s.lower() for s in said), said
    if rail == 1.0:
        assert any("rail" in s.lower() for s in said), said
    if "k1" in roots:
        side, col, top = clear_at_limits(sc, roots["k1"])
        assert top >= 0.0 or any("roof" in s.lower() for s in said), (top, said)


def test_hand_broken_crane_list_in_the_text():
    MW, MC, WC, J = mods()
    sc = make_hall()
    MC.add(sc, "r1")
    ws = MW.copy(sc)
    ws.cranes.append({"id": "k2", "room": "r1", "on": 7, "bay": "x", "rail_z": "high",
                      "cranes": [{"capacity_t": float("nan"), "unknown": 1}]})
    ws.cranes.append("garbage")
    ws.cranes.append({"cranes": None})
    MW.new_from(sc, ws)
    said = MW.problems(sc)
    assert said and all(isinstance(s, str) and "{" not in s for s in said)
    # the good crane is still there
    assert "k1" in MC.roots(sc)
    # unknown keys stay in the text
    text = sc.fresing.maker.workshop
    assert '"unknown"' in text and "garbage" in text


def test_workshop_text_not_json():
    MW, MC, WC, J = mods()
    sc = make_hall()
    MC.add(sc, "r1")
    sc.fresing.maker.workshop = "{ not json"
    MW.forget()
    said = MW.problems(sc)
    assert said
    MC.sync(sc, MW.get(sc)) if MW.get(sc) is not None else None


# ------------------------------------------------------------------------------------------- the workshop removed

def test_workshop_removed_leaves_no_crane_behind():
    MW, MC, WC, J = mods()
    sc = make_hall(w=40.0)
    kid = MC.add(sc, "r1", name="A")
    MC.add_second(sc, kid, name="B")
    WC.lift_and_move(sc, MC.roots(sc)["k1"], (8.0, 9.0, 1.0), (20.0, 6.0, 1.0))
    n_coll = len(bpy.data.collections)
    MW.remove(sc)
    left = [ob.name for ob in bpy.data.objects if WC.TAG in ob or MC.TAG in ob or WC.PART in ob]
    assert not left, left
    assert not [j.name for j in sc.fresing.joints], [j.name for j in sc.fresing.joints]
    names = {j.name for j in sc.fresing.joints}
    for lm in sc.fresing.lead_motions:
        for row in lm.rows:
            jn = getattr(row, "joint", "")
            assert not jn or jn in names, f"lead motion {lm.name} names a joint that is gone: {jn}"
    assert not [c.name for c in bpy.data.collections if "crane" in c.name.lower()], \
        [c.name for c in bpy.data.collections]


# ------------------------------------------------------------------------------------------- undo, save + reopen

def test_undo_remove_brings_both_cranes_back():
    MW, MC, WC, J = mods()
    sc = make_hall(w=40.0)
    kid = MC.add(sc, "r1", name="A")
    MC.add_second(sc, kid, name="B")
    bpy.ops.ed.undo_push(message="two")
    MC.remove(sc, kid)
    bpy.ops.ed.undo_push(message="removed")
    assert MC.roots(sc) == {}
    bpy.ops.ed.undo()
    sc = bpy.context.scene
    MW.forget()
    assert sorted(MC.roots(sc)) == ["k1", "k1.2"]
    assert len([j for j in sc.fresing.joints if j.name.startswith(("A ", "B "))]) == 6
    MW.set_room(sc, "r1", eaves=9.0)                         # and it goes on from there
    assert sorted(MC.roots(sc)) == ["k1", "k1.2"]


def test_undo_of_a_wall_removed_brings_the_crane_back():
    MW, MC, WC, J = mods()
    sc = make_hall()
    MC.add(sc, "r1")
    bpy.ops.ed.undo_push(message="crane")
    MW.remove_wall(sc, "wBC")
    bpy.ops.ed.undo_push(message="wall gone")
    assert "k1" not in MC.roots(sc)
    bpy.ops.ed.undo()
    sc = bpy.context.scene
    MW.forget()
    assert "k1" in MC.roots(sc)
    MW.move_corner(sc, "B", 31.0, 0.0)
    assert "k1" in MC.roots(sc)
    bpy.ops.ed.redo()
    sc = bpy.context.scene
    MW.forget()


def test_save_reopen_two_cranes_nothing_remade(tmp_path):
    MW, MC, WC, J = mods()
    sc = make_hall(w=40.0)
    kid = MC.add(sc, "r1", name="A")
    MC.add_second(sc, kid, name="B")
    path = str(tmp_path / "two.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    MW.forget()
    assert sorted(MC.roots(sc)) == ["k1", "k1.2"]
    done = MC.sync(sc, MW.get(sc))
    assert not any(done.get(k) for k in ("made", "remade", "moved", "removed")), done
    # a change goes on: both follow
    MW.move_corner(sc, "B", 45.0, 0.0)
    MW.move_corner(sc, "C", 45.0, 18.0)
    rs = MC.roots(sc)
    b = WC.crane_of(rs["k1.2"])
    assert b.length == pytest.approx(WC.crane_of(rs["k1"]).length)
    p = next(x for x in R.plan(MW.get(sc)) if x.id == "k1.2")
    bpy.context.view_layer.update()
    assert np.allclose(np.array(rs["k1.2"].matrix_world), np.array(p.matrix), atol=1e-4)


def test_place_the_machine_with_a_machine_and_two_cranes():
    MW, MC, WC, J = mods()
    sc = make_hall(w=40.0)
    kid = MC.add(sc, "r1")
    MC.add_second(sc, kid)
    from fresing_render.blender import panel_cache
    bpy.context.view_layer.update()
    was = {k: r.matrix_world.copy() for k, r in MC.roots(sc).items()}
    roots = MW.machine_roots(sc)
    assert not [r for r in roots if MC.TAG in r or WC.TAG in r]
    MW.place_machine(sc, 10.0, 10.0, 45.0)
    bpy.context.view_layer.update()
    panel_cache.drop() if hasattr(panel_cache, "drop") else None
    for k, r in MC.roots(sc).items():
        assert r.matrix_world == was[k], k


def test_remove_a_crane_leaves_no_lead_motion_on_gone_joints():
    MW, MC, WC, J = mods()
    sc = make_hall()
    kid = MC.add(sc, "r1", name="A")
    WC.lift_and_move(sc, MC.roots(sc)["k1"], (8.0, 9.0, 1.0), (20.0, 6.0, 1.0))
    MC.remove(sc, kid)
    names = {j.name for j in sc.fresing.joints}
    dangling = [(lm.name, getattr(row, "joint", "")) for lm in sc.fresing.lead_motions for row in lm.rows
                if getattr(row, "joint", "") and getattr(row, "joint", "") not in names]
    assert not dangling, dangling
