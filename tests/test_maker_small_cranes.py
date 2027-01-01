"""Task 0831b: the small workshop cranes in the Workshop tab, in the scene – *Add crane* by the room's size, each kind added,
dragged, changed, undone (the settings put back), saved and opened again; the room made larger and smaller; *Lift and move*; the
Simple page's tick. Blender as a Python module (real clicks: ``tools/ui_test_small_cranes.py``)."""

from __future__ import annotations

import json
import math

import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_crane as C  # noqa: E402
from fresing_render.core import workshop_runway as R  # noqa: E402
from fresing_render.core import workshop_small as SM  # noqa: E402

KINDS = ("LIGHT", "MONORAIL", "LIGHT_FRAME", "MONORAIL_POSTS", "GANTRY_CASTORS")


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
    from fresing_render.blender import maker_cranes, maker_workshop, ops_maker_crane_place, ops_maker_cranes, workshop_crane
    return maker_workshop, maker_cranes, workshop_crane, ops_maker_cranes, ops_maker_crane_place


def _scene(w=10.0, d=6.0, h=4.0, roof="pitched"):
    from fresing_render.blender import workspaces
    MW = _mods()[0]
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    MW.forget()
    _mods()[3]._ADD.update(room="", kind="BRIDGE")
    MW.put(sc, W.rectangle(w, d, h, roof))
    MW.build(sc)
    return sc


def _add(sc, kind):
    """As the page does it: the button, or the click in the view."""
    MW, MC, WC, K, P = _mods()
    if kind in P.BY_ROOM:
        assert bpy.ops.fresing.ws_crane_add(kind=kind) == {"FINISHED"}
        return MW.state(sc).pick.split(" ")[1]
    e, more = P.entry(MW.get(sc), kind, [(5.0, 3.5)])
    place = {k: v for k, v in e.items() if k not in ("id", "kind", "cranes")}
    cid = MC.add_stand(sc, e["kind"], place, more, **{k: v for k, v in e["cranes"][0].items() if k == "supports"})
    MW.state(sc).pick = f"crane {cid}"
    return cid


def _stands(sc, cid):
    """The model is the plan's: its choices and its place."""
    MW, MC, WC, *_ = _mods()
    bpy.context.view_layer.update()
    p = next(q for q in R.plan(MW.get(sc)) if q.id == cid)
    r = MC.roots(sc)[cid]
    assert MC._key(WC.crane_of(r)) == MC._key(p.crane)
    assert max(abs(a - b) for ra, rb in zip(r.matrix_world, p.matrix) for a, b in zip(ra, rb)) < 1e-5
    return p, r


def _hook(p):
    return C.sizes(C.fitted(p.crane)).hook_high


# ----------------------------------------------------------------------------------------------- Add crane by size

@pytest.mark.parametrize("w,d,h", ((6.0, 3.5, 2.6), (7.0, 6.0, 3.0), (10.0, 6.0, 4.0)))
def test_add_crane_in_a_small_room_makes_a_light_crane(w, d, h):
    MW, MC, WC, K, P = _mods()
    sc = _scene(w, d, h)
    assert bpy.ops.fresing.ws_crane_add() == {"FINISHED"}
    cid = MW.state(sc).pick.split(" ")[1]
    p, _r = _stands(sc, cid)
    assert p.crane.kind == "LIGHT" and p.carried == "roof" and not p.problems and _hook(p) >= 1.5
    assert K.problem_line(sc, cid) == "Fits." and "hangs" in K.row_state(sc, cid) and K.hung(sc)
    with pytest.raises(RuntimeError, match="leave no place"):                        # a second one: refused, said, nothing made
        bpy.ops.fresing.ws_crane_add()
    assert len(MC.roots(sc)) == 1


@pytest.mark.parametrize("w,d,h,t", ((12.0, 8.0, 4.5, 5.0), (20.0, 12.0, 6.0, 5.0), (30.0, 18.0, 9.0, 10.0)))
def test_a_bigger_hall_gets_the_overhead_crane_it_always_got(w, d, h, t):
    MW, MC, WC, K, P = _mods()
    sc = _scene(w, d, h)
    cid = K.add_by_size(sc, MW.get(sc).rooms[0].id)
    p, _r = _stands(sc, cid)
    assert p.crane.kind == "BRIDGE" and p.crane.capacity_t == t and p.crane.girders == (1 if t == 5.0 else 2)


def test_in_a_yard_it_stands_on_its_own_frame():
    MW, MC, WC, K, P = _mods()
    sc = _scene(9.0, 7.0, 4.0, "open")
    p, _r = _stands(sc, K.add_by_size(sc, MW.get(sc).rooms[0].id))
    assert p.crane.kind == "LIGHT" and p.crane.supports == "COLUMNS" and not K.hung(sc)


# ------------------------------------------------------------------------------------------------ each kind's life

@pytest.mark.parametrize("kind", KINDS)
def test_added_dragged_changed_undone_saved_and_opened_again(kind, tmp_path):
    MW, MC, WC, K, P = _mods()
    from fresing_render.blender import joints
    sc = _scene()
    mk = sc.fresing.maker
    empty = MW.state(sc).workshop
    cid = _add(sc, kind)
    p, r = _stands(sc, cid)
    assert p.made and not p.problems, [x.sentence() for x in p.problems]
    keys = [k for k in WC.KEYS if WC.joint(sc, r, k) is not None]
    assert len(keys) == {"MONORAIL": 2, "GANTRY_CASTORS": 4}.get(p.crane.kind, 3)
    js = {k: WC.joint(sc, r, k).name for k in keys}
    assert _mods()[1]._joint_keys(sc, r).keys() == {v for k, v in js.items() if k != "side"}
    joints.set_value(WC.joint(sc, r, "trolley"), 0.3)

    # changed on the page
    if kind == "LIGHT":
        assert mk.crane_fills and mk.crane_small_span == pytest.approx(p.crane.span)
        mk.crane_fills = False
        assert not mk.crane_fills and K.typed(sc, "span")
        mk.crane_small_span, mk.crane_small_track = 2.5, 5.0
    elif kind == "MONORAIL":
        mk.crane_small_track = 5.0
    elif kind == "LIGHT_FRAME":
        mk.crane_small_span, mk.crane_small_track = 2.0, 3.0
    elif kind == "MONORAIL_POSTS":
        mk.crane_small_track = 3.0
    else:
        mk.crane_small_span, mk.crane_small_track, mk.crane_aside = 2.2, 2.5, 0.3
    mk.crane_capacity, mk.crane_chain = 0.25, "HAND"
    p, r2 = _stands(sc, cid)
    assert r2 == r and (p.crane.capacity_t, p.crane.hoist) == (0.25, "HAND") and not p.problems, \
        [x.sentence() for x in p.problems]
    assert joints.get_value(WC.joint(sc, r, "trolley")) == pytest.approx(0.3, abs=1e-5)

    # dragged: what the Pick tool does at the release
    before = MW.state(sc).workshop
    at = SM.middle_of(p)
    assert MC.at_point(sc, _grip(sc, MC, p, r)) == cid
    d = P.Move(sc, cid, at)
    d.to((at[0] + 0.2, at[1] + 0.3), 0.05, False)
    assert d.outlines and MW.state(sc).workshop == before                            # nothing is written while it moves
    assert d.put(), d.words
    q, r2 = _stands(sc, cid)
    assert r2 == r and SM.middle_of(q) == pytest.approx((at[0] + 0.2, at[1] + 0.3), abs=1e-3)
    assert {k: WC.joint(sc, r, k).name for k in js} == js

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


def _grip(sc, MC, p, r):
    g = MC.grips(sc, p, r)[0]
    return sum(x for x, _y in g) / len(g), sum(y for _x, y in g) / len(g)


@pytest.mark.parametrize("kind", ("LIGHT", "MONORAIL"))
def test_the_room_made_larger_and_smaller_keeps_the_kind_and_the_choices(kind):
    MW, MC, WC, K, P = _mods()
    sc = _scene()
    cid = _add(sc, kind)
    mk = sc.fresing.maker
    mk.crane_chain, mk.crane_name = "HAND", "Mine"
    a, r = _stands(sc, cid)
    for fx, fy, h in ((1.6, 1.4, 4.5), (0.8, 0.8, 3.0), (3.0, 3.0, 5.0)):
        ws = MW.copy(sc)
        rm = ws.rooms[0]
        for n, (x, y) in W.rectangle(10.0, 6.0, 4.0).nodes.items():
            ws.nodes[n] = (x * fx, y * fy)
        rm.eaves = h
        MW.rebuild(sc, ws, set(W.parts(ws)))
        b, r2 = _stands(sc, cid)
        assert r2 == r and (b.crane.kind, b.crane.hoist, b.crane.name) == (kind, "HAND", "Mine")
        assert (b.crane.length > a.crane.length) == (fx > 1.0)


def test_from_the_roof_to_its_own_frame_and_the_line_under_it():
    MW, MC, WC, K, P = _mods()
    sc = _scene()
    cid = _add(sc, "LIGHT")
    mk = sc.fresing.maker
    assert mk.crane_supports == "ROOF"
    mk.crane_supports = "FRAME"
    p, _r = _stands(sc, cid)
    assert mk.crane_supports == "FRAME" and p.crane.supports == "COLUMNS" and not K.hung(sc) and not p.problems
    mk.crane_x = mk.crane_x + 0.1
    mk.crane_supports = "ROOF"
    assert K.hung(sc) and mk.crane_fills and _stands(sc, cid)[0].carried == "roof"
    mk.crane_along = "ACROSS"
    assert _stands(sc, cid)[0].made and mk.crane_along == "ACROSS"
    ws = MW.copy(sc)
    ws.rooms[0].roof = "open"
    MW.rebuild(sc, ws, set(W.parts(ws)))
    assert K.problem_stops(sc, cid) and "own frame" in K.problem_line(sc, cid)
    mk.crane_supports = "FRAME"
    assert _stands(sc, cid)[0].made


@pytest.mark.parametrize("kind", KINDS)
def test_lift_and_move_carries_the_hook_there(kind):
    MW, MC, WC, K, P = _mods()
    from fresing_render.blender import lead_motions
    sc = _scene(10.0, 7.0, 4.5)
    ws = MW.copy(sc)
    ws.openings.clear()
    MW.rebuild(sc, ws, set(W.parts(ws)))
    cid = _add(sc, kind)
    p, r = _stands(sc, cid)
    lm, words = MC.lift_and_move(sc, cid)
    assert len(lm.rows) == (3 if p.crane.kind == "MONORAIL" else 4) and words
    hook = []
    for at in (0.0, 50.0, 100.0):
        lead_motions.set_position(lm, at)
        bpy.context.view_layer.update()
        hook.append(WC.hook_point(sc, r).copy())
    assert (hook[2] - hook[0]).xy.length > 0.8 and hook[1].z > hook[0].z + 0.5
    lm2, _w = MC.lift_and_move(sc, cid)                                              # pressed again: made again, not a second
    assert lm2 == lm and len(sc.fresing.lead_motions) == 1 and MC.crash_line(sc, cid) == ""
    if kind == "LIGHT":                                                              # another crane in its way
        MC.add_stand(sc, "JIB_PILLAR", {"x": (hook[0].x + hook[2].x) / 2, "y": (hook[0].y + hook[2].y) / 2, "turn": 0.0},
                     ("height",), height=4.0)
        assert "runs into" in MC.crash_line(sc, cid)
    MC.remove(sc, cid)
    assert not sc.fresing.lead_motions and cid not in MC.roots(sc)


@pytest.mark.parametrize("w,d,h,typed", ((6.0, 3.5, 2.6, True), (7.0, 6.0, 3.0, True), (12.0, 8.0, 4.5, True),
                                         (16.0, 10.0, 5.0, True)))
def test_the_simple_page_s_tick(w, d, h, typed):
    from fresing_render.blender import maker_simple
    MW, MC, *_ = _mods()
    sc = _scene()
    line = maker_simple.make(sc, w, d, h, doors=1, crane=True, own_eaves=typed)
    p, = [q for q in R.plan(MW.get(sc)) if q.made]
    assert "No crane" not in line and "cannot stand" not in line
    if w < 12.0:
        assert p.crane.kind == "LIGHT" and "light crane" in line and SM.HANGS in line and _hook(p) >= 1.4
    else:                                        # (with its roof steel no overhead crane fits there, as before)
        assert p.crane.kind == ("BRIDGE" if w > 12.0 else "LIGHT") and ("5 t single-girder" in line or w == 12.0)
    assert len(MC.roots(sc)) == 1


def test_a_dragged_crane_that_fills_its_room_says_what_to_do():
    MW, MC, WC, K, P = _mods()
    sc = _scene()
    cid = _add(sc, "LIGHT")
    p, _r = _stands(sc, cid)
    at = SM.middle_of(p)
    d = P.Move(sc, cid, at)
    d.to((at[0] + 2.0, at[1]), 0.05)
    assert "fills its room" in d.words and not d.put()
    assert math.isclose(SM.middle_of(_stands(sc, cid)[0])[0], at[0])


def test_the_review_asks_a_made_crane_only_where_the_film_uses_it():
    """Its 0 is one end of the track, not where a CAD file drew it: with the hook low, the bridge alone all the way there runs
    through the machine – the Review list said so in red (task 0831b, found by the garage's tour set)."""
    from fresing_render.blender import joints, review_motions
    MW, MC, WC, K, P = _mods()
    sc = _scene()
    cid = _add(sc, "LIGHT")
    j = WC.joint(sc, MC.roots(sc)[cid], "bridge")
    assert review_motions.asked_range(sc, j)[0] == 0.0
    joints.set_value(j, 5.0)
    asks = [("film", 4.0, 0)]
    assert review_motions.asked_range(sc, j, asks, drawn=False) == pytest.approx((4.0, 5.0))
    assert review_motions.asked_range(sc, j, asks) == pytest.approx((0.0, 5.0))       # (the other checks as they were)
