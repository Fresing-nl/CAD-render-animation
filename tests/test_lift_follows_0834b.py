"""Task 0834b: *Lift and move* follows the hall, the crane and the machine, says where the hook ends, and never ends inside
the machine; the crane's plate never says more than the crane lifts. Blender as a Python module.

    ~/venv/bin/python -m pytest -q tests/test_lift_follows_0834b.py
"""

from __future__ import annotations

import random

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from mathutils import Matrix  # noqa: E402
from test_maker_cranes_page import _draw, _hall, _mods, registered  # noqa: E402,F401

from fresing_render.core import crane_lift as CL  # noqa: E402
from fresing_render.core import workshop_crane as C  # noqa: E402


def _machine(sc, size=(3.0, 2.0, 2.5), at=(15.0, 9.0)):
    """A model of one box, standing on the floor."""
    from fresing_render.blender import build, panel_cache
    x, y, z = (v / 2.0 for v in size)
    me = bpy.data.meshes.new("Box")
    me.from_pydata([(a, b, c) for a in (-x, x) for b in (-y, y) for c in (0.0, 2 * z)], [],
                   [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    root = bpy.data.objects.new("Machine", None)
    ob = bpy.data.objects.new("Box", me)
    root[build.PROP_ROOT] = True
    for o in (root, ob):
        sc.collection.objects.link(o)
    ob.parent = root
    root.location = (*at, 0.0)
    bpy.context.view_layer.update()
    panel_cache.drop()
    MW, _, _, _ = _mods()
    assert MW.machine_roots(sc) == [root]
    return root


def _set(eaves=8.0, **machine):
    MW, MC, _, _ = _mods()
    sc = _hall(30.0, 18.0, eaves)
    root = _machine(sc, **machine)
    MC.add(sc, "r1", capacity_t=10.0, girders=2)
    bpy.context.view_layer.update()
    lm, words = MC.lift_and_move(sc, "k1")
    return sc, root, lm, words


def _end(sc, cid="k1", pct=100.0):
    _, MC, _, _ = _mods()
    lm = sc.fresing.lead_motions[-1]
    was = lm.position
    lm.position = pct
    bpy.context.view_layer.update()
    h = MC.WC.hook_point(sc, MC.roots(sc)[cid])
    lm.position = was
    bpy.context.view_layer.update()
    return h


def _values(lm):
    return [round(v, 4) for r in lm.rows for v in (r.v0, r.v1)]


def _page(sc):
    sc.fresing.maker.pick = "crane k1"
    seen = _draw(sc)
    return "".join("".join(seen["labels"]).split()), [t for _i, t, _e in seen["ops"]]


def _wall_out(sc):
    MW, _, _, _ = _mods()
    for n, (x, y) in list(MW.get(sc).nodes.items()):
        if abs(x) < 1e-6:
            MW.move_corner(sc, n, -6.0, y)


@pytest.mark.parametrize("change", ["wall", "higher", "lower"])
def test_the_hall_changes_and_the_motion_is_made_again(change):
    """Finding A10: 3.00 m over a 2.50 m machine; eaves 8 -> 6 m ended 1.5 m inside it, a wall moved 6 m beside it."""
    MW, MC, _, _ = _mods()
    sc, _root, lm, words = _set()
    assert words.endswith("to over the machine") and tuple(_end(sc)) == pytest.approx((15.0, 9.0, 3.0), abs=0.01)
    if change == "wall":
        _wall_out(sc)
    else:
        MW.set_room(sc, "r1", eaves=11.0 if change == "higher" else 6.0)
    assert len(sc.fresing.lead_motions) == 1
    assert tuple(_end(sc)) == pytest.approx((15.0, 9.0, 3.0), abs=0.01)
    lm = sc.fresing.lead_motions[0]
    assert not MC.stale(sc, lm) and not MC.says(lm)
    assert "Make again" not in _page(sc)[1]


def test_one_the_user_changed_stays_and_is_marked():
    from fresing_render.blender import lead_motions as LM
    MW, MC, _, _ = _mods()
    sc, _root, lm, _w = _set()
    lm.seconds = 20.0
    mine = _values(lm)
    assert not MC.stale(sc, lm)                                    # the hall is still the one it was made for
    MW.set_room(sc, "r1", eaves=6.0)
    lm = sc.fresing.lead_motions[0]
    assert _values(lm) == mine and lm.seconds == 20.0 and MC.stale(sc, lm)
    said, ops = _page(sc)
    assert "madeforthehallasitwas" in said and "Youchangedit" in said and "Make again" in ops and "Lift and move" not in ops
    assert "hall as it was" in LM.status(sc, lm)
    MW.set_room(sc, "r1", eaves=8.0)                               # the hall as it was: nothing to say
    assert not MC.stale(sc, sc.fresing.lead_motions[0])
    MW.set_room(sc, "r1", eaves=6.0)
    assert bpy.ops.fresing.ws_crane_lead(crane="k1") == {"FINISHED"}
    assert len(sc.fresing.lead_motions) == 2 and _values(sc.fresing.lead_motions[0]) == mine
    said, ops = _page(sc)
    assert "hallasitwas" not in said and "Lift and move" in ops
    assert _end(sc).z == pytest.approx(3.0, abs=0.01)


def test_the_machine_moves_and_the_motion_with_it():
    from fresing_render.blender import place
    _, MC, _, _ = _mods()
    sc, root, lm, _w = _set()
    place.move(sc, [root], Matrix.Translation((4.0, -2.0, 0.0)))
    assert tuple(_end(sc)) == pytest.approx((19.0, 7.0, 3.0), abs=0.01) and not MC.stale(sc, lm)
    root.location.x -= 3.0                                         # moved without the app: said at the next drawing
    bpy.context.view_layer.update()
    assert MC.stale(sc, sc.fresing.lead_motions[0]) and "Make again" in _page(sc)[1]
    bpy.ops.fresing.ws_crane_lead(crane="k1")
    assert len(sc.fresing.lead_motions) == 1 and _end(sc).x == pytest.approx(16.0, abs=0.01)
    assert "hallasitwas" not in _page(sc)[0]


def test_the_crane_changes_and_the_slider_stays_where_it_is():
    from fresing_render.blender import joints
    _, MC, _, _ = _mods()
    sc, _root, lm, _w = _set()
    lm.position = 100.0
    MC.set_crane(sc, "k1", 0, capacity_t=40.0)
    bpy.context.view_layer.update()
    lm = sc.fresing.lead_motions[0]
    h = MC.WC.hook_point(sc, MC.roots(sc)["k1"])                   # the crane went along with its slider
    assert lm.position == pytest.approx(100.0) and tuple(h) == pytest.approx((15.0, 9.0, 3.0), abs=0.02)
    j = MC.WC.joint(sc, MC.roots(sc)["k1"], "bridge")
    joints.set_value(j, 1.25)                                      # moved by hand since: left where it is
    bpy.context.view_layer.update()
    MC.set_crane(sc, "k1", 0, capacity_t=5.0)
    assert joints.get_value(MC.WC.joint(sc, MC.roots(sc)["k1"], "bridge")) == pytest.approx(1.25, abs=1e-4)


def test_a_built_film_that_plays_it_is_taken_off():
    from fresing_render.blender import animation, lead_motions as LM
    MW, _MC, _, _ = _mods()
    sc, _root, lm, _w = _set()
    s = sc.fresing
    a = s.animations[0] if len(s.animations) else s.animations.add()
    a.name = "Lift"
    LM.add_step(sc, a, lm, 0.0, 100.0, start=0.0, seconds=1.0)
    animation.bake(sc, a)
    assert animation.has_keys(sc)
    MW.set_room(sc, "r1", eaves=6.0)
    assert not animation.has_keys(sc) and "Build" in s.last_message
    assert _end(sc).z == pytest.approx(3.0, abs=0.01)


def test_saved_and_opened_it_still_follows(tmp_path):
    MW, MC, _, _ = _mods()
    _set()
    path = str(tmp_path / "hall.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert not MC.stale(sc, sc.fresing.lead_motions[0])
    MW.set_room(sc, "r1", eaves=6.0)
    assert len(sc.fresing.lead_motions) == 1 and _end(sc).z == pytest.approx(3.0, abs=0.01)


def test_one_from_before_this_task_is_never_written_over():
    MW, MC, _, _ = _mods()
    sc, _root, lm, _w = _set()
    del lm[MC.LIFT]
    lm.rows[1].v1 *= 0.5
    mine = _values(lm)
    assert not MC.stale(sc, lm)
    MW.set_room(sc, "r1", eaves=6.0)
    assert _values(sc.fresing.lead_motions[0]) == mine and MC.stale(sc, sc.fresing.lead_motions[0])


def test_too_high_a_machine_says_how_much_and_stops_beside_it():
    """Finding A11: a 5 m machine under 6 m eaves; the hook ended 0.59 m below its top and the app said "over"."""
    _, MC, _, _ = _mods()
    sc, _root, lm, words = _set(eaves=6.0, size=(3.0, 2.0, 5.0))
    assert "over the machine" not in words and "0.59 m below the machine's top" in words
    h = _end(sc)
    assert not (13.5 < h.x < 16.5 and 8.0 < h.y < 10.0)
    assert "0.59mbelowthemachine'stop" in _page(sc)[0]             # also on the page, as long as it is so
    MW = _mods()[0]
    MW.set_room(sc, "r1", eaves=8.0)
    assert not MC.says(sc.fresing.lead_motions[0]) and tuple(_end(sc)) == pytest.approx((15.0, 9.0, 5.5), abs=0.01)


def test_a_machine_outside_the_hall_says_how_far():
    sc, _root, _lm, words = _set(at=(42.0, 9.0), size=(3.0, 2.0, 2.0))
    h = _end(sc)
    assert "over the machine" not in words and f"{42.0 - h.x:.2f} m short" in words and "outside the crane's reach" in words


def test_no_place_beside_the_machine_is_said_and_the_hall_can_still_change():
    MW, MC, _, _ = _mods()
    sc, root, lm, _w = _set(eaves=6.0)
    was = _values(lm)
    root.scale = (12.0, 12.0, 2.2)
    bpy.context.view_layer.update()
    with pytest.raises(MW.WorkshopError, match="no place beside it"):
        MC.lift_and_move(sc, "k1")
    MW.set_room(sc, "r1", eaves=6.2)
    assert _values(sc.fresing.lead_motions[0]) == was and MC.stale(sc, sc.fresing.lead_motions[0])


def test_a_background_whose_crane_has_no_place_for_the_hook_is_still_made():
    from fresing_render.blender import bg_workshop as BG
    MW, MC, _, _ = _mods()
    sc = _hall(30.0, 18.0, 6.0)
    root = _machine(sc, size=(29.0, 17.0, 5.0))
    lo, hi = (0.5, 0.5, 0.0), (29.5, 17.5, 5.0)
    ws = BG._crane_in(sc, MW.get(sc), lo, hi)
    assert root and ws is not None and "k1" in MC.roots(sc) and not len(sc.fresing.lead_motions)


# ------------------------------------------------------------------------------------------------ the core by itself

def _solids(m):
    """[(low, high)] of each separate body of a drawn piece (both end carriages are one piece)."""
    _u, name = np.unique(np.round(m.v, 5), axis=0, return_inverse=True)
    t = name.reshape(-1)[m.t]
    lab = np.arange(t.max() + 1)
    while True:
        low = lab[t].min(axis=1)
        new = lab.copy()
        for k in range(3):
            np.minimum.at(new, t[:, k], low)
        new = new[new]
        if (new == lab).all():
            break
        lab = new
    of = lab[t[:, 0]]
    p = m.v[m.t]
    out = []
    for k in np.unique(of):
        q = p[of == k].reshape(-1, 3)
        out.append((q.min(axis=0), q.max(axis=0)))
    return out


def _shapes(c):
    """(goes with, low corners, high corners) of the drawn bodies that move, not the boxes the app judges by."""
    by, lo, hi, names = [], [], [], []
    for key, pieces in C.parts(c).items():
        if key not in ("bridge", "trolley", "hook"):
            continue
        for p in pieces:
            if "endant" in p.name:                                 # (the pendant hangs to 1.25 m: 0834a's subject)
                continue
            for a, b in _solids(p.mesh):
                by.append(("bridge", "trolley", "hook").index(key))
                lo.append(a)
                hi.append(b)
                names.append(p.name)
    return np.array(by), np.array(lo), np.array(hi), names


def check_random(seed: int, count: int) -> dict:
    """``count`` random cranes and machines: {kind of end: how many}; raises on a part in the machine's box."""
    from fresing_render.core.lead_motions import ease
    rnd = random.Random(seed)
    kinds = {}
    for _ in range(count):
        c = C.fitted(C.Crane(span=rnd.uniform(6, 24), length=rnd.uniform(10, 40), rail_z=rnd.uniform(3.5, 9),
                             capacity_t=rnd.choice((2.0, 5.0, 10.0, 25.0, 50.0)), girders=rnd.choice((1, 2))))
        s = C.sizes(c)
        w, d, h = rnd.uniform(0.5, 8), rnd.uniform(0.5, 6), rnd.uniform(0.5, s.hook_high + 1.0)
        x, y = rnd.uniform(-5, c.length + 5), rnd.uniform(-c.span / 2, c.span / 2)
        box = np.array(((x - w / 2, y - d / 2, 0.0), (x + w / 2, y + d / 2, h)))
        pick = (rnd.uniform(0, c.length), rnd.uniform(-c.span / 2, c.span / 2), 0.0)
        got = CL.ends(c, pick, (x, y, h + 0.5), box)
        kind = got.kind if got is not None else "none"
        kinds[kind] = kinds.get(kind, 0) + 1
        if got is None:
            continue
        by, lo, hi, names = _shapes(c)

        def at(key, v0, v1, u):
            a, b = CL.WINDOWS[key]
            return v0 + (v1 - v0) * ease("SMOOTH", (u - a) / (b - a))
        for u in range(0, 101, 4):
            b, t = at("bridge", got.start[0], got.end[0], u), at("trolley", got.start[1], got.end[1], u)
            z = at("up", got.start[2], 0.0, u) if u < 72 else at("down", 0.0, got.end[2], u)
            off = np.array(((b, 0, 0), (b, t, 0), (b, t, -z)))[by]
            bad = ((lo + off < box[1] - 1e-6) & (hi + off > box[0] + 1e-6)).all(axis=1)
            assert not bad.any(), (kind, u, [names[i] for i in np.flatnonzero(bad)], c, box, pick)
        px, py, _pz = C.hook_point(c, *got.end)
        assert (kind == "over") == bool(box[0][0] <= px <= box[1][0] and box[0][1] <= py <= box[1][1])
    return kinds


def test_never_inside_the_machine_random_halls():
    """Whatever the crane and the machine: at the end, and on the way, no drawn part of the moving crane is in the
    machine's box; and "over" is said when, and only when, the hook is over it."""
    kinds = check_random(834, 80)
    assert min(kinds.get(k, 0) for k in ("over", "outside", "low")) >= 5, kinds


def test_a_hall_generated_again_leaves_no_motion_of_the_old_one():
    """Beside 0860b's Generate…, which puts another hall round the machine and throws the old one away in one call: what
    is left of *Lift and move* plays a crane that stands, and no hook ends inside the machine."""
    from fresing_render.blender import ops_maker_generate as OG
    MW, MC, _, _ = _mods()
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    OG.forget()
    _machine(sc, at=(0.0, 0.0))
    OG.FORM["kind"] = "machine"
    seen = 0
    for number in ("1001", "1002", "1003", "1004", "1005", "1006"):
        OG.generate(sc, number)
        bpy.context.view_layer.update()
        there = MC.roots(sc)
        for _pass in range(2):
            for cid in there:
                for lm in MC.motions_of(sc, cid):
                    assert all(sc.fresing.joints.get(r.joint) for r in lm.rows) and not MC.stale(sc, lm)
                    was, lm.position = lm.position, 100.0
                    bpy.context.view_layer.update()
                    x, y, z = MC.WC.hook_point(sc, there[cid])
                    lm.position = was
                    assert not (abs(x) < 1.5 and abs(y) < 1.0 and z < 2.5), (number, cid, x, y, z)
                    seen += 1
            for cid in there:
                try:
                    MC.lift_and_move(sc, cid)
                except MW.W.WorkshopError:                         # (the hook has no place in this one)
                    pass
        assert not [o.name for o in sc.objects if o.name.startswith("FR gone")]
    assert seen >= 6


def test_the_plate_never_says_more_than_the_crane_lifts():
    assert C.capacity_text(4.996) == "4.99 t"                      # finding A22: it said "5 t"
    assert [C.capacity_text(v) for v in (10, 3.2, 12.5, 6.3, 0.25)] == ["10 t", "3.2 t", "12.5 t", "6.3 t", "0.25 t"]
    import struct
    for i in range(1, 10001):
        v = i / 100.0
        for x in (v, struct.unpack("f", struct.pack("f", v))[0]):  # as Blender stores it
            assert C.capacity_text(x) == f"{v:.2f}".rstrip("0").rstrip(".") + " t"
