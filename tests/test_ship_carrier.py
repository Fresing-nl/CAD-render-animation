"""The car carrier (task 0890b): whole at every length, her ramps reach the quay and fold away, the cars on her deck stand apart, no rope hangs over a ramp."""
import math

import bpy  # noqa: F401  (mathutils)
import numpy as np
import pytest

from fresing_render.core import boats as B
from fresing_render.core.boats import mooring as MO, ship_frame as F, ship_space
from fresing_render.core.boats.ship_parts import car_hull as CH
from fresing_render.core.vehicles import kit

MINE = {"carrier", "car_bridge", "car_top", "car_casing"}
LENGTHS = (*range(100, 271, 7), 148, 200, 270)
DOWN = {"hull_ramp": "down", "hull_side_ramp": "down"}


def _lay(**kw):
    return F.FRAME.layout(B.new("carrier", design="car_carrier", **kw))


def _hull(level="close", **kw):
    L = _lay(**kw)
    with kit.at_level(level):
        return L, L.hull_put.module.make(L.hull_put.v.at(level, False))


def _turn(axis, degrees):
    a, t = np.array(axis, float), math.radians(degrees)
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * k + (1 - math.cos(t)) * k @ k


@pytest.mark.parametrize("part", [LENGTHS[i::3] for i in range(3)])
@pytest.mark.parametrize("own", ({}, DOWN))
def test_she_is_whole_at_every_length(own, part):
    for n in part:
        L = _lay(length=n, **own)
        assert not L.clashes, (n, [c.text for c in L.clashes])
        assert MINE | {"heavy_mast", "screws"} == {p.module.id for p in L.pieces()}, n


@pytest.mark.parametrize("length,beam,depth,draught", [(199.95, 37.0, 34.55, 8.35), (148, 25.0, 25.2, 7.9)])
def test_her_two_sizes_are_the_real_ones(length, beam, depth, draught):
    L = _lay(length=length)
    f = L.form
    assert f.beam == pytest.approx(beam, rel=.01) and f.n.depth == pytest.approx(depth, rel=.01) and f.draught == pytest.approx(draught, rel=.01)
    C, Q = CH.corner(L.hull_put.v), CH.slot(L.hull_put.v)
    assert C.long == pytest.approx(.1625 * length, rel=.01) and 3.4 <= Q.wide <= 6 and 6 < C.wide <= 10
    front = L.home.at[0] + L.home.v.long / 2
    assert .10 <= (f.bow - front) / f.length <= .20                         # the bridge's place on the real ones


@pytest.mark.parametrize("length", (100, 148, 200, 265))
@pytest.mark.parametrize("own", ({}, DOWN))
def test_every_piece_stays_in_its_room(length, own):
    for p in _lay(length=length, **own).puts:
        if p.module.id not in MINE - {"carrier"}:
            continue
        with kit.at_level("close"):
            parts = p.module.make(p.v.at("close", False)).parts
        for q in parts:
            V = q.V
            out = np.min([np.max([a - V[:, 0], V[:, 0] - b, c - V[:, 1], V[:, 1] - d, e - .12 - V[:, 2], V[:, 2] - f], 0) for a, b, c, d, e, f in ship_space.boxes_of(p.module, p.v)], 0)
            assert out.max() < .16, (p.module.id, q.name, round(float(out.max()), 2))


@pytest.mark.parametrize("length", (110, 148, 200, 265))
def test_the_ramps_reach_the_quay_and_can_be_driven_on(length):
    L, m = _hull(length=length, **DOWN)
    v = L.hull_put.v
    for node in ("ramp_1", "side_ramp"):
        V = np.concatenate([p.V for p in m.parts if p.node in ((node, "ramp_2", "ramp_3") if node == "ramp_1" else (node,))])
        assert v.quay - .12 < V[:, 2].min() < v.quay + .15, (node, V[:, 2].min(), v.quay)          # on the quay, not in it
        for n in ("ramp_1", "ramp_2", "ramp_3") if node == "ramp_1" else (node,):
            P = np.concatenate([p.V for p in m.parts if p.node == n and p.name == "RAMP PLATE"])
            way = m.moves[n].axis
            along = np.cross(way, (0, 0, 1.0))[:2]
            s = P[:, :2] @ along
            top, end = P[np.argmin(s)], P[np.argmax(s)]
            assert abs(math.degrees(math.atan2(top[2] - end[2], s.max() - s.min()))) <= 10.0, n


def test_folded_the_ramps_stand_close_to_her_and_no_leaf_is_under_water():
    for length in (110, 148, 200, 265):
        L, m = _hull("near", length=length)
        V = np.concatenate([p.V for p in m.parts if p.node.startswith(("ramp", "side_ramp"))])
        assert np.abs(V[:, 1]).max() < L.beam / 2 + .0035 * length + .1 and V[:, 2].min() > .5, (length, np.abs(V[:, 1]).max(), V[:, 2].min())
        assert V[:, 0].min() > L.form.stern - .013 * length - .1, (length, V[:, 0].min(), L.form.stern)


def test_turned_on_its_hinges_the_folded_ramp_lies_where_the_lowered_one_does():
    _L, up = _hull("near", hull_wires="no")
    _L, down = _hull("near", hull_wires="no", **DOWN)

    def plates(m, node):
        return np.concatenate([p.V for p in m.parts if p.node == node and p.name == "RAMP PLATE"])
    for chain in (("ramp_1", "ramp_2"), ("side_ramp",)):
        for n, node in enumerate(chain):
            V = plates(up, node)
            for k in reversed(chain[:n + 1]):                               # the outer hinge first, as it lies folded
                q = up.moves[k]
                a = q.lo if abs(q.lo) > abs(q.hi) else q.hi
                V = (V - q.at) @ _turn(q.axis, a).T + q.at
            W = plates(down, node)
            assert np.abs(np.sort(V, 0) - np.sort(W, 0)).max() < .02, node


@pytest.mark.parametrize("length", (148, 200))
def test_the_cars_stand_apart_and_clear_of_the_pillars(length):
    L, m = _hull(length=length, **DOWN)
    unit = F.module("unit", "parked_car")
    boxes = []
    for i, own, P in m.many:
        if i != "parked_car":
            continue
        from fresing_render.core.car_park_cars import shape
        V = np.concatenate([np.asarray(q) for q in shape(own["kind"], True).co])
        for x, y, z, t in P:
            c, s = math.cos(t), math.sin(t)
            boxes.append(((x, y), np.stack([V[:, 0] * c - V[:, 1] * s + x, V[:, 0] * s + V[:, 1] * c + y], 1), z, t))
    assert len(boxes) > (40 if length > 180 else 25) and unit is not None
    rows = [b for b in boxes if b[3] == 0.0]
    R = np.array([[*b[1].min(0), *b[1].max(0)] for b in rows])
    for i in range(len(R)):
        o = (np.minimum(R[i, 2:], R[i + 1:, 2:]) - np.maximum(R[i, :2], R[i + 1:, :2])).min(1) if i + 1 < len(R) else np.array([-1])
        assert o.max() < -.03, (rows[i][0], o.max())
    pillars = np.concatenate([p.V for p in m.parts if p.name == "PILLAR"])[:, :2]
    for r in R:
        assert not ((pillars > r[:2] - .05) & (pillars < r[2:] + .05)).all(1).any(), r
    assert abs(R).max(0)[1] < L.beam / 2 - .8
    C, Q = CH.corner(L.hull_put.v), CH.slot(L.hull_put.v)                    # nothing stands behind the two doorways
    for x, y, _z in np.concatenate([p.V for p in m.parts if p.name in ("PILLAR", "WALL FRAME")]):
        a, d = (np.array([x, y, 0]) - C.mid) @ C.across, (np.array([x, y, 0]) - C.mid) @ -C.out
        assert not (d < 16 and abs(a) < C.wide / 2) and not (abs(x - Q.x) < Q.wide / 2 and y < Q.y + 13), (x, y)


@pytest.mark.parametrize("length", (110, 148, 200, 265))
def test_one_can_look_through_every_mooring_opening(length):
    """A plate stood behind the openings in her flare: no rope could pass, and from outside they were red pockets."""
    L, m = _hull("near", length=length)
    tris = np.concatenate([p.V[p.T] for p in m.parts if p.name.startswith("HULL")])
    for q in CH.fairleads(L.hull_put.v):
        o, n = np.array(q.at), np.array(q.out)
        P = o - n * np.linspace(-.2, 1.0, 25)[:, None]
        assert MO.distance(P, tris).min() > .25, q.at

def test_the_deck_is_hollow_and_lit_only_when_one_can_look_in():
    _L, shut = _hull("near")
    _L, open_ = _hull("near", **DOWN)

    def has(m, i):
        return sum(len(P) for q, _o, P in m.many if q == i)
    assert not has(shut, "parked_car") and not has(shut, "deck_tube") and has(open_, "deck_tube") > 60
    assert not has(_hull("near", hull_cars="none", **DOWN)[1], "parked_car")


@pytest.mark.parametrize("length", (110, 148, 200, 265))
def test_the_mooring_places_do_not_come_out_of_her_flare(length):
    L, m = _hull(length=length)
    f = L.form
    for p in m.parts:
        if p.name != "MOORING POST":
            continue
        for x, y, z in p.V:
            assert abs(y) < f.side(x, z) - .05 and f.stern < x < float(f.front(z + f.draught)) - .05, (x, y, z)


@pytest.mark.parametrize("length", (128, 148, 200, 265))
@pytest.mark.parametrize("own", ({}, DOWN))
@pytest.mark.parametrize("side", (1, -1))
def test_no_rope_touches_her_or_hangs_over_a_ramp(length, own, side):
    L = _lay(length=length, **own)
    m, v = F.joined(L, "near"), L.hull_put.v
    X = [L.form.stern - 24 + 24 * i for i in range(int(L.length / 24) + 6)]
    got = MO.lines(L, m, (L.beam / 2 + 4.1, v.quay + .4), X, side)
    assert len(got) >= 4
    ends = [r.lead.at[0] for r in got]
    assert max(ends) > .2 * L.length and min(ends) < -.15 * L.length
    C, Q = CH.corner(v), CH.slot(v)
    for r in got:
        o, d, n = (np.array(q, float) for q in (r.lead.at, r.lead.along, r.lead.out))
        P = MO._along(r.path, .1)
        w = P - o
        inside = (np.abs(w @ n) < .45) & (np.abs(w @ d) < max(r.lead.free, r.lead.wide / 2) + .25)
        fast = np.hypot(P[:, 0] - r.post[0], P[:, 1] - r.post[1]) < r.post[4] + MO.R + .30
        P = P[~inside & ~fast]
        hull = MO.near([p for p in m.parts if not p.name.startswith("LAMP")], P.min(0) - .5, P.max(0) + .5)
        assert MO.distance(P, hull).min() > 2 * MO.R, r.lead.at
        if own and side < 0:
            q = (P - C.mid) @ C.frame
            assert not ((q[:, 0] > 0) & (q[:, 0] < C.long + 4) & (np.abs(q[:, 1]) < C.wide / 2)).any(), "over the big ramp"
            assert not ((np.abs(P[:, 0] - Q.x) < Q.wide / 2 - .3) & (P[:, 1] < Q.y) & (P[:, 1] > Q.y - Q.long - 3)).any(), "over the side ramp"


@pytest.mark.parametrize("own", ({}, {"length": 148}, DOWN, {"length": 148, **DOWN}, {"length": 265, **DOWN}))
def test_she_keeps_her_limits_and_nothing_large_is_thinned(own):
    """Folded together by the thinning, the stripes on the pillars came out as triangles."""
    sp = B.new("carrier", design="car_carrier", **own)
    L = F.FRAME.layout(sp)
    for level, whole in (("close", F.WHOLE[0]), ("near", F.WHOLE[1])):
        drawn = 0
        for p in L.pieces():
            if level == "close" and not p.module.close:
                continue
            with kit.at_level(level):
                n = kit.triangles(p.module.make(p.v.at(level, False)).parts)
            drawn += n
            assert n <= 1.01 * F.may(p, level), (level, p.module.id, n, F.may(p, level))
        assert drawn <= whole
    assert kit.triangles(F.make(sp, "light").parts) <= F.WHOLE[2] * 1.01
