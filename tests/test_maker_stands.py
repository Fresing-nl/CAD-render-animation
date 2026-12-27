"""Task 0626b: jib and gantry cranes in the Workshop tab, in the scene – each kind added, dragged, changed, undone (the
settings text put back), saved and opened again; *Lift and move*, the line that says it runs into another crane, moving and
removing a building with its cranes. Blender as a Python module (real clicks: ``tools/ui_test_maker_stands.py``)."""

from __future__ import annotations

import json
import math

import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_crane as C  # noqa: E402
from fresing_render.core import workshop_runway as R  # noqa: E402
from fresing_render.core import workshop_stands as S  # noqa: E402

KINDS = ("JIB_PILLAR", "JIB_WALL", "GANTRY", "SEMI_GANTRY")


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
    from fresing_render.blender import maker_cranes, maker_workshop, workshop_crane
    return maker_workshop, maker_cranes, workshop_crane


def _scene(w=30.0, d=18.0, **room):
    from fresing_render.blender import workspaces
    MW, _, _ = _mods()
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    MW.forget()
    ws = W.Workshop(name="Hall")
    n = [ws.add_node(x, y) for x, y in ((0, 0), (w, 0), (w, d), (0, d))]
    for a, b in zip(n, n[1:] + n[:1]):
        ws.add_wall(a, b)
    ws.sync_rooms()
    ws.rooms[0].eaves = 9.0
    for k, v in room.items():
        setattr(ws.rooms[0], k, v)
    ws.add_opening(ws.walls[3].id, 9.0, "roller", width=4.0, height=4.0)
    MW.put(sc, ws)
    MW.build(sc)
    return sc


def _add(sc, kind):
    MW, MC, _ = _mods()
    ws = MW.get(sc)
    if kind == "JIB_PILLAR":
        return MC.add_stand(sc, kind, {"x": 10.0, "y": 9.0, "turn": 0.0})
    if kind == "JIB_WALL":
        return MC.add_stand(sc, kind, S.on_wall(ws, 15.0, 0.4, 1.0))
    if kind == "GANTRY":
        pl, own = S.gantry_place((6.0, 4.0), (24.0, 4.0), (6.0, 13.0))
        return MC.add_stand(sc, kind, pl, ("span", "length"), **own)
    pl = S.on_wall(ws, 15.0, 17.6, 1.0)
    return MC.add_stand(sc, kind, {"room": pl["room"], "wall": pl["wall"], "rail_z": None}, span=8.0)


def _stands(sc, cid):
    """The model is the plan's: its choices and its place."""
    MW, MC, WC = _mods()
    bpy.context.view_layer.update()
    p = next(q for q in R.plan(MW.get(sc)) if q.id == cid)
    r = MC.roots(sc)[cid]
    assert MC._key(WC.crane_of(r)) == MC._key(p.crane)
    assert max(abs(a - b) for ra, rb in zip(r.matrix_world, p.matrix) for a, b in zip(ra, rb)) < 1e-5
    return p, r


@pytest.mark.parametrize("kind", KINDS)
def test_added_dragged_changed_undone_saved_and_opened_again(kind, tmp_path):
    MW, MC, WC = _mods()
    from fresing_render.blender import joints, ops_maker_crane_place as P
    sc = _scene()
    empty = MW.state(sc).workshop
    cid = _add(sc, kind)
    p, r = _stands(sc, cid)
    assert p.made and p.crane.kind == kind and not p.problems, [x.sentence() for x in p.problems]
    js = {k: WC.joint(sc, r, k).name for k in ("bridge", "trolley", "hoist")}
    joints.set_value(WC.joint(sc, r, "trolley"), 0.5)

    # dragged: what the Pick tool does at the release
    before = MW.state(sc).workshop
    way = {"JIB_PILLAR": (3.0, 1.0), "JIB_WALL": (3.0, 0.2), "GANTRY": (0.5, -0.5), "SEMI_GANTRY": (0.0, 1.0)}[kind]
    grab = {"JIB_PILLAR": (10.0, 9.0), "JIB_WALL": (15.0, 0.3), "GANTRY": (12.0, 4.0), "SEMI_GANTRY": (15.0, 9.0)}[kind]
    d = P.Move(sc, cid, grab)
    d.to((grab[0] + way[0], grab[1] + way[1]), 0.3)
    assert d.outlines and MW.state(sc).workshop == before                     # nothing is written while it moves
    assert d.put()
    q, r2 = _stands(sc, cid)
    assert r2 == r and {k: WC.joint(sc, r, k).name for k in js} == js         # the same model, its joints kept
    assert joints.get_value(WC.joint(sc, r, "trolley")) == pytest.approx(0.5, abs=1e-5)
    if kind == "SEMI_GANTRY":
        assert q.crane.span == pytest.approx(p.crane.span - 1.0, abs=0.051)
    else:
        assert q.matrix[0][3] - p.matrix[0][3] == pytest.approx(way[0], abs=0.051)

    # changed on the page
    MW.state(sc).pick = f"crane {cid}"
    mk = sc.fresing.maker
    mk.crane_capacity = 2.0 if kind.startswith("JIB") else 8.0
    if kind.startswith("JIB"):
        mk.crane_reach = 3.0
        mk.crane_slew_to = math.radians(70.0)
    q, r2 = _stands(sc, cid)
    assert r2 == r and q.crane.capacity_t == mk.crane_capacity
    if kind.startswith("JIB"):
        assert (q.crane.reach, q.crane.slew_to) == (3.0, pytest.approx(70.0))

    # saved, opened again
    path = str(tmp_path / "hall.blend")
    text = MW.state(sc).workshop
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert MW.state(sc).workshop == text
    q2, r = _stands(sc, cid)
    assert q2.matrix == q.matrix and {k: WC.joint(sc, r, k).name for k in js} == js

    # Ctrl+Z puts the settings back; the models follow the settings
    MW.rebuild(sc, W.from_data(json.loads(before)), set())
    _stands(sc, cid)
    MW.rebuild(sc, W.from_data(json.loads(empty)), set())
    assert not MC.roots(sc) and not [j for j in sc.fresing.joints if j.name in js.values()]


@pytest.mark.parametrize("kind", KINDS)
def test_lift_and_move_for_every_kind(kind):
    MW, MC, WC = _mods()
    sc = _scene()
    cid = _add(sc, kind)
    lm, words = MC.lift_and_move(sc, cid)
    root = MC.roots(sc)[cid]
    assert len(lm.rows) == 4 and words
    seen = []
    for pos in (0.0, 50.0, 100.0):
        lm.position = pos
        bpy.context.view_layer.update()
        seen.append(WC.hook_point(sc, root).copy())
    assert (seen[0].xy - seen[2].xy).length > 2.0 and seen[1].z > seen[0].z + 1.0      # up, across, down
    lm.position = 0.0
    # it follows its crane
    was = [r.v1 for r in lm.rows]
    if kind.startswith("JIB"):
        MC.set_crane(sc, cid, reach=3.0)
        MC.set_place(sc, cid, **({"at": 12.0} if kind == "JIB_WALL" else {"x": 12.0}))
    else:
        MC.set_crane(sc, cid, span=7.0, **({"length": 14.0} if kind == "GANTRY" else {}))
    i, now = MC.motion_of(sc, cid)
    assert now is not None and not MC.stale(sc, now) and len(sc.fresing.lead_motions) == 1
    assert [r.v1 for r in now.rows] != was


def test_the_page_says_when_a_motion_runs_into_another_crane():
    MW, MC, WC = _mods()
    from fresing_render.blender import joints
    sc = _scene()
    a = _add(sc, "JIB_PILLAR")
    MC.lift_and_move(sc, a)
    assert MC.crash_line(sc, a) == ""
    b = MC.add_stand(sc, "JIB_PILLAR", {"x": 16.0, "y": 9.0, "turn": 180.0}, ("reach", "slew_from", "slew_to"), reach=4.0)
    line = MC.crash_line(sc, a)
    name = WC.crane_of(MC.roots(sc)[b]).name
    assert name in line, line
    j = WC.joint(sc, MC.roots(sc)[b], "bridge")
    joints.set_value(j, math.pi)                                                    # its arm turned away
    assert MC.crash_line(sc, a) == ""


def test_an_overhead_crane_beside_them_stays_as_it_is():
    MW, MC, WC = _mods()
    sc = _scene()
    k1 = MC.add(sc, MW.get(sc).rooms[0].id, capacity_t=5.0, girders=1)
    root = MC.roots(sc)[k1]
    key, at = MC._key(WC.crane_of(root)), [list(r) for r in root.matrix_basis]
    obs = {o.name: len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(root.name)}
    cid = _add(sc, "JIB_PILLAR")
    done = MC.sync(sc, MW.get(sc))
    assert not (done["made"] or done["remade"] or done["moved"])
    assert MC._key(WC.crane_of(root)) == key and [list(r) for r in root.matrix_basis] == at
    assert {o.name: len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH" and
            o.name.startswith(root.name)} == obs
    with pytest.raises(W.WorkshopError):
        MC.add_second(sc, cid)
    MW.state(sc).pick = ""
    assert MC.at_point(sc, (10.0, 9.0)) == cid and MC.at_point(sc, (25.0, 5.0)) == k1


def test_a_building_takes_its_cranes_along_and_away():
    MW, MC, WC = _mods()
    from fresing_render.blender import maker_site
    sc = _scene()
    ids = [_add(sc, k) for k in ("JIB_PILLAR", "JIB_WALL", "SEMI_GANTRY")]
    out = MC.add_stand(sc, "JIB_PILLAR", {"x": 45.0, "y": 9.0, "turn": 0.0})
    b = maker_site.buildings(sc)[0]
    was = {c: MC.roots(sc)[c].matrix_basis.copy() for c in ids + [out]}
    maker_site.move(sc, b.id, 0.0, 30.0, 0.0)
    for c in ids:
        _stands(sc, c)
        assert (MC.roots(sc)[c].matrix_basis.translation - was[c].translation).y == pytest.approx(30.0, abs=1e-4)
    assert MC.roots(sc)[out].matrix_basis == was[out]
    maker_site.remove(sc, maker_site.buildings(sc)[0].id)
    assert set(MC.roots(sc)) == {out}
    _stands(sc, out)


def test_a_wall_taken_out_hides_its_jib_and_a_new_place_shows_it():
    MW, MC, WC = _mods()
    sc = _scene()
    cid = _add(sc, "JIB_WALL")
    root = MC.roots(sc)[cid]
    n = len(sc.fresing.joints)
    MW.remove_wall(sc, MW.get(sc).cranes[0]["wall"])
    assert MC.roots(sc)[cid] == root and all(c.hide_viewport for c in root.users_collection)
    assert len(sc.fresing.joints) == n
    assert any("no wall any more" in t for t in MW.problems(sc))
    MC.set_place(sc, cid, **S.on_wall(MW.get(sc), 0.4, 3.0, 1.0))
    assert not any(c.hide_viewport for c in root.users_collection)
    _stands(sc, cid)


def test_a_jib_changes_its_hoist_with_its_load():
    from fresing_render.blender import ops_maker_cranes as K
    assert K.chain_hoist("JIB_PILLAR", {"capacity_t": 1.0}) and K.chain_hoist("JIB_WALL", {"capacity_t": 0.25})
    assert not K.chain_hoist("JIB_PILLAR", {"capacity_t": 1.5}) and not K.chain_hoist("GANTRY", {"capacity_t": 1.0})
    assert not K.chain_hoist("JIB_PILLAR", {})
