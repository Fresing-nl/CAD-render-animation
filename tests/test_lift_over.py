"""Cables lifted from a rack over the quadrants of a machine (task 0870d), without Blender: how a cable lies before, the crane's plan,
the slings, the hand-over to the machine's own cable. The film of one cable: tests/test_cable_lift.py; in the app: test_cable_lift_app.py.

The machine here is made up: a quadrant of 2 m radius at (3.6, y, 2.7), a guide's top at (-1.4, 0, 2.5)."""

import json
import math
import os

import numpy as np
import pytest

from fresing_render.core import cable_lift as CL
from fresing_render.core import ground_cable as G
from fresing_render.core import lift_over as LO
from fresing_render.core import lifting_reach as LR

DATA = os.path.join(os.path.dirname(__file__), "..", "fresing_render", "data", "lifting")
WHEEL, R = np.array([3.6, 0.0, 2.7]), 2.0
FPS = 25.0


def flat(x, y):
    return np.zeros(np.broadcast(x, y).shape)


def path(y: float = 0.0, r: float = 0.06, ahead: float = 30.0):
    """A cable over the quadrant: along the ground, up in a tangent, over the wheel, down to the guide's top."""
    rr = R + r
    a = math.radians(50.0)                                  # leaves the wheel at the front under 50 degrees
    t = np.linspace(a, -math.radians(25.0), 60)
    arc = np.stack([WHEEL[0] + rr * np.sin(t), np.full(60, y), WHEEL[2] + rr * np.cos(t)], axis=1)
    d = np.array([math.cos(a), 0.0, -math.sin(a)])
    sag = 6.0                                               # a wide bend onto the ground
    drop = arc[0][2] - r - sag * (1 - math.cos(a))
    run = arc[0] + drop / math.sin(a) * d
    b = np.linspace(a, 0.0, 40)
    foot = run + np.stack([sag * (math.sin(a) - np.sin(b)), 0 * b, -(sag * (1 - math.cos(a)) - sag * (1 - np.cos(b)))], axis=1)
    lead = foot[-1] + np.linspace(ahead, 0.2, 200)[:, None] * (1.0, 0.0, 0.0)
    e = np.array([-math.cos(math.radians(25.0)), 0.0, -math.sin(math.radians(25.0))])
    tail = arc[-1] + np.linspace(0.1, 3.0, 30)[:, None] * e
    p = np.concatenate([lead, foot[::-1], arc, tail])
    p[:, 1] = y
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    m = np.linspace(0.0, s[-1], int(s[-1] / 0.1))
    p = LO.at(p, s, m)
    return p, np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])


def begin(y=0.0, r=0.06, bend=1.4, rack_y=-4.0, z=1.0, soft=0.0, rack=None, end=None, stout=0.0):
    p, s = path(y, r)
    grid = LO.Grid(flat, [p])
    rack = np.array([[0.0, rack_y, z + r], [7.0, rack_y, z + r]]) if rack is None else np.asarray(rack, float)
    return LO.start(p, s, s[-1] if end is None else end, LO.top_metre(p, s, WHEEL + (0.0, y, 0.0), R + r), rack, r, bend, grid, "Cable 1", soft, stout)


def rig(item="KB-100"):
    return LR.Rig(json.load(open(os.path.join(DATA, item, item + ".json"), encoding="utf-8")))


def crane(item="KB-100", at=(3.0, -11.0, 0.0)):
    q, M = rig(item), np.eye(4)
    M[:3, 3] = at
    inv = np.linalg.inv(M)
    return q, M, dict(q._base_values({})), lambda p, v: LR.hook_to(q, (inv @ np.r_[p, 1.0])[:3] * 1000.0, v)


def test_the_start_lies_on_the_ground_and_the_rack():
    st = begin()
    p = st.line
    assert np.linalg.norm(np.diff(p, axis=0), axis=1).sum() == pytest.approx(np.linalg.norm(np.diff(st.over, axis=0), axis=1).sum(), abs=0.02)
    assert p[:, 2].min() > 0.06 - 0.005                                       # nowhere under the ground
    on = (p[:, 0] > 0.1) & (p[:, 0] < 6.9)
    assert np.abs(p[on] - np.c_[p[on, 0], np.full(on.sum(), -4.0), np.full(on.sum(), 1.06)]).max() < 0.01     # on the rack
    assert np.abs(p[0] - st.over[0]).max() < 0.01                             # it goes on in its lane on the ground
    assert CL.bend_radii(p).min() > 1.4 * 0.97


@pytest.mark.parametrize("r", [0.03, 0.06])
def test_what_sticks_out_goes_on_straight_and_only_sags(r):
    """Owner, 26 Dec 2026: "the ends on the left hang a bit strange". A beam clamped at the last support: level there, bending down only."""
    soft = (40.0 * r) ** 3
    x = np.linspace(0.0, 0.5, 51)
    d = LO.sag(x, 1.0, 0.5, soft)
    assert d[-1] == pytest.approx(0.5 ** 4 / (8.0 * soft), rel=1e-6) and d[-1] < 0.006       # a short end: next to nothing
    for long_ in (0.5, 1.9, 2.6, 3.2, 8.0, math.inf):
        x = np.linspace(0.0, min(long_, 12.0), 400)
        d = LO.sag(x, 1.0, long_, soft)
        slope = np.diff(d) / np.diff(x)
        assert d[0] == 0.0 and slope[0] < 0.03 and (slope > -1e-9).all() and d.max() <= 1.0 + 1e-9
        turns = np.diff(slope)
        if long_ < 2.0:                                                                   # free: never curls back up
            assert (turns > -1e-9).all()
    assert LO.sag(np.array([LO.touch(1.0, soft)]), 1.0, math.inf, soft)[0] == pytest.approx(1.0)
    assert (LO.sag(np.array([0.0, 1.0]), 0.0, 2.0, soft) == 0.0).all()                     # nothing to hang down to


def test_the_ends_beside_each_other_are_in_line_and_level():
    got = [begin(y=y, r=r, rack_y=ry, soft=2.0, stout=0.06, rack=[[-0.4, ry, 1.0 + r], [6.6, ry, 1.0 + r]])
           for y, r, ry in ((0.5, 0.06, -4.1), (0.0, 0.03, -4.6), (-0.5, 0.06, -5.1))]
    ends = np.array([st.line[-1] for st in got])
    assert np.ptp(ends[:, 0]) < 0.15 and LO.crossings(got, [0.06, 0.03, 0.06], ["a", "b", "c"]) == []
    for st, ry in zip(got, (-4.1, -4.6, -5.1)):
        behind = st.line[CL.metres(st.line) > st.rack[1]]
        assert np.abs(behind[:, 1] - ry).max() < 1e-6 and (np.diff(behind[:, 2]) < 1e-9).all()     # in its lane, never up
        assert st.rack[0] - 7.0 < st.drawn < st.rack[0]                                     # past the S only its weight bends it


def test_the_hook_goes_straight_up_first():
    a, b = (0.0, 0.0, 1.0), (4.0, 0.0, 5.0)
    for first in (0.0, 2.0, 4.0, 9.0):
        w = CL.way(a, b, 6.5, 400, first)
        assert np.allclose(w[0], a) and np.allclose(w[-1], b)
        over = np.flatnonzero(w[:, 0] > 1e-3)[0]
        assert w[over, 2] - 1.0 > min(first, 5.0) - 0.05 and np.abs(np.diff(w, axis=0)).max() < 0.08


def test_the_rack_may_be_drawn_the_other_way_round():
    a, b = begin(), begin(rack=[[7.0, -4.0, 1.06], [0.0, -4.0, 1.06]])
    assert np.allclose(a.line, b.line) and a.hold == b.hold


def test_a_rack_across_the_way_is_refused_in_words():
    with pytest.raises(LO.LiftError, match="turn the rack along the machine"):
        begin(rack=[[3.0, -8.0, 1.06], [3.0, -3.0, 1.06]])
    with pytest.raises(LO.LiftError, match="0.2 m on the rack"):
        begin(rack=[[3.0, -4.0, 1.06], [3.05, -4.0, 1.06]])


def test_crossing_cables_are_said():
    a, b = begin(0.5, rack_y=-4.0), begin(0.0, rack_y=-4.5)
    assert LO.crossings([a, b], [0.06, 0.06], ["Cable 1", "Cable 2"]) == []
    c, d = begin(0.5, rack_y=-4.5), begin(0.0, rack_y=-4.0)
    assert LO.crossings([c, d], [0.06, 0.06], ["Cable 1", "Cable 2"])


@pytest.mark.parametrize("item,two", [("KB-100", True), ("AT-40", False)])
def test_the_hook_goes_where_the_cable_is(item, two):
    q, M, now, solve = crane(item)
    starts = [begin(0.5, rack_y=-4.0), begin(0.0, rack_y=-4.5)]
    turns = [LO.turn_of(st, two, 1.5, f"Cable {i + 1}") for i, st in enumerate(starts)]
    p = LO.plan(q, M, now, turns, FPS, 2.5, solve)
    assert not p.notes and p.take[0] < p.let_go[0] < p.take[1] < p.let_go[1] < p.pictures - 1
    for i, t in enumerate(turns):
        assert np.linalg.norm(p.mid[p.take[i]] - t.pick) < 1e-3 and np.linalg.norm(p.mid[p.let_go[i]] - t.lay) < 1e-3
        k = slice(p.take[i], p.let_go[i])
        assert p.mid[k, 2].max() > t.lay[2] + 1.4                              # over the quadrant before it goes down
    # the joints do what the hook says, at every picture; nothing jumps
    inv = np.linalg.inv(M)
    for k in range(0, p.pictures, 97):
        hook = q.hook({n: float(v[k]) for n, v in p.values.items()} | {n: v for n, v in now.items() if n not in p.values}) / 1000.0
        assert np.linalg.norm(hook - (inv @ np.r_[p.hook[k], 1.0])[:3]) < 0.02
    assert np.linalg.norm(np.diff(p.hook, axis=0), axis=1).max() * FPS < 9.0
    for n, v in p.values.items():
        assert v[0] == pytest.approx(v[-1], abs=1e-6)                          # it ends where it began


def test_own_times_are_kept_and_a_far_cable_is_refused():
    q, M, now, solve = crane()
    st = begin()
    p = LO.plan(q, M, now, [LO.turn_of(st, True, 1.5, "Cable 1", 8.0, 12.0)], FPS, 2.5, solve)
    assert p.seconds == [(8.0, 12.0)]
    assert p.take[0] / FPS == pytest.approx(8.0 + LO.TAKE, abs=1.0)
    q, M, now, solve = crane(at=(3.0, -90.0, 0.0))
    try:
        p = LO.plan(q, M, now, [LO.turn_of(st, True, 1.5, "Cable 1")], FPS, 2.5, solve)
    except LO.LiftError as exc:
        assert "Cable 1" in str(exc)
    else:
        assert p.notes


@pytest.fixture(scope="module")
def lifted():
    q, M, now, solve = crane()
    st = begin()
    t = LO.turn_of(st, True, 1.5, "Cable 1", 4.0, 5.0)
    p = LO.plan(q, M, now, [t], 10.0, 2.5, solve)
    one = LO.film(p, 0, t, st, 0.06, 1.4, [CL.Support(LO.Grid(flat, [st.line]).body(), name="the ground")], 10.0)
    one.film.run()
    return p, t, st, one


def test_the_slings_hang_from_the_hook_and_hold_the_cable(lifted):
    p, t, _st, one = lifted
    L = LO.legs(p, [t], [one], 2.5, 10.0)
    assert L.top.shape == (p.pictures, 2, 4, 4) and set(L.holds) == {-1, 0}
    assert np.abs(L.top[:, :, :3, 3] - p.hook[:, None]).max() < 1e-9
    R3 = L.top[:, :, :3, :3]
    assert np.abs(np.swapaxes(R3, -1, -2) @ R3 - np.eye(3)).max() < 1e-9 and np.linalg.det(R3).min() > 0.999
    for k in np.flatnonzero(L.holds == 0):
        for j, m in enumerate(one.held):
            low = (L.top[k, j] @ np.array([0.0, 0.0, -2.5, 1.0]))[:3]
            assert np.linalg.norm(low - LO.at(one.points(k), one.film.s, m)) < 0.06
    turn = np.degrees(np.arccos(np.clip((R3[1:, :, :, 2] * R3[:-1, :, :, 2]).sum(axis=-1), -1, 1)))
    assert turn.max() < 9.0                                                    # no sling flicks from one picture to the next


def test_empty_slings_fall_and_do_not_snap(lifted):
    """Owner, 28 Dec 2026: from the wide V on the cable to hanging straight in one picture of the clip (0.32 s) – now over 4 to 6 of them."""
    p, t, _st, one = lifted
    L = LO.legs(p, [t], [one], 2.5, 10.0)
    ends = L.end[:, :, :3, 3]
    way = LO._unit_rows((ends - p.hook[:, None]).reshape(-1, 3)).reshape(-1, 2, 3)
    wide = np.degrees(np.arccos(np.clip((way[:, 0] * way[:, 1]).sum(axis=1), -1.0, 1.0)))
    g = p.let_go[0]
    full, none = wide[g], wide[g:].min()
    assert full > 45.0 and none < 7.0
    share = np.interp(np.arange(0.0, 6.4, 0.32) * 10.0, np.arange(p.pictures - g), (wide[g:] - none) / (full - none))
    fall = -np.diff(share)
    assert fall.max() < 0.35 and 4 <= (fall > 0.04).sum() <= 7, fall.round(2)
    near = np.linalg.norm((p.hook[g:] - p.hook[g])[:, :2], axis=1) < 1.0
    low = (ends[g:, :, 2] - ends[g, :, 2])[near]
    assert near.sum() > 10 and low.min() > -0.03                                                   # and never down through the cable they let go of


def test_a_loose_end_slides_on_what_it_lay_on():
    line = np.array([[0.0, 1.0, 1.06], [3.0, 1.0, 1.06], [6.0, 1.0, 1.06], [6.5, 1.0, 1.03]])
    b = LO.Plank(line, 0.06)
    d, n = b.distance(np.array([[1.5, 1.0, 1.06], [1.5, 1.1, 0.95], [6.25, 1.0, 1.045], [1.5, 1.5, 0.9], [-0.1, 1.0, 0.9], [6.6, 1.0, 0.9],
                                [1.5, 1.0, 0.2]]))
    assert np.allclose(d[:3], [0.06, -0.05, 0.06]) and np.allclose(n, (0.0, 0.0, 1.0))
    assert np.isinf(d[3:]).all()                                               # beside it, before it, behind it, far under it: nothing there
    back = LO.Plank(line[::-1], 0.06)                                          # the rack the other way round is the same rack
    assert np.allclose(back.distance(np.array([[1.5, 1.1, 0.95], [6.25, 1.0, 1.045]]))[0], [-0.05, 0.06])


def made_pack(shift=0.0, F=140, extra=0.0):
    """A cable that lies still over the wheel, as ``ground_cable`` stores it: its own points a picture, nothing still."""
    p, s = path()
    if shift:
        q = p[0] + np.array([shift, 0.0, 0.0])
        p, s = np.concatenate([[q], p]), np.concatenate([[0.0], s + shift])
    p = p + (0.0, 0.0, extra)
    table = np.zeros((F, 9))
    table[:, 1] = len(p)
    return G.Pack(table, p, s, G.across(p[None], s[None])[0])


@pytest.mark.parametrize("shift", [0.0, 7.3])
def test_the_machines_cable_takes_over_in_the_same_picture(lifted, shift):
    _p, _t, st, one = lifted
    pack = made_pack(shift, extra=0.004)
    got, off = LO.fit(pack, one, one.until)
    assert got == pytest.approx(shift, abs=0.01) and off < 0.01
    out = LO.splice(pack, one, 0, got)
    a, sa = out.at(one.until - 1)
    b, sb = out.at(one.until)
    m = np.linspace(sb[0], sb[-1], 500)
    assert np.abs(LO.at(a, sa, m) - LO.at(b, sb, m)).max() < 0.004             # no jump, though it lies 4 mm elsewhere
    assert np.allclose(b, pack.at(one.until)[0])
    p, s = out.at(one.first)                                                  # before it: on the rack, as long as after
    assert np.abs(LO.at(p, s, st.first + shift + CL.metres(st.line)) - st.line).max() < 0.02
    assert (np.diff(s) > 0).all() and s[-1] == pytest.approx(sb[-1], abs=0.02)


def test_the_lifted_pictures_are_kept_when_only_the_cable_is_worked_out_again(lifted):
    one = lifted[3]
    pack = made_pack()
    old = LO.splice(pack, one, 0, 0.0)
    got = LO.keep(made_pack(), old, one.until)
    for f in (0, one.first, one.until - 1, one.until, 139):
        assert np.allclose(got.at(f)[0], old.at(f)[0]) and np.allclose(got.at(f)[1], old.at(f)[1])
    assert LO.keep(made_pack(extra=0.05), old, one.until) is None              # it lies elsewhere now
    assert LO.keep(made_pack(F=90), old, one.until) is None                    # another film


def test_uneven_ground_is_read_once():
    calls = []

    def hills(x, y):
        calls.append(1)
        return 0.3 * np.sin(0.4 * np.asarray(x)) + 0.02 * np.asarray(y)
    g = LO.Grid(hills, [np.array([[0.0, 0.0], [20.0, 5.0]])])
    x, y = np.random.default_rng(3).uniform((0, 0), (20, 5), (300, 2)).T
    assert np.abs(g(x, y) - (0.3 * np.sin(0.4 * x) + 0.02 * y)).max() < 0.01 and len(calls) == 1
    assert isinstance(g.body(), CL.Ground)
    assert not np.isnan(LO.Grid(lambda x, y: np.where(np.asarray(x) > 5, np.nan, 1.0), [np.array([[0.0, 0.0], [9.0, 5.0]])])(9.0, 1.0))


def test_the_cable_on_the_ground_slides_along(lifted):
    """Lifted high it needs more length: what lies before the S is pulled along its lane, without a kink and without getting longer."""
    one = lifted[3]
    pack = made_pack(4.0)
    out = LO.splice(pack, one, 0, LO.fit(pack, one, one.until)[0])
    long_, slid = [], []
    for f in range(0, one.until, 3):
        p, s = out.at(f)
        assert (np.diff(s) > 0).all() and np.isfinite(p).all()
        d = np.diff(p, axis=0)
        long_.append(np.linalg.norm(d, axis=1).sum())
        slid.append(p[0, 0])
        d = d[np.linalg.norm(d, axis=1) > 1e-6]
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        k = np.flatnonzero(np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))[:len(d)] < 24.0)          # up to the S
        turn = np.degrees(np.arccos(np.clip((d[k[1:]] * d[k[:-1]]).sum(axis=1), -1, 1)))
        assert turn.max() < 9.0, f
    assert np.ptp(long_) < 0.05
    assert max(slid) - min(slid) > 0.5                                         # (the far end goes with it)


def test_on_a_ground_that_is_not_level_the_slings_keep_the_cable():
    """The lane bends a little with such a ground: that is no quadrant (the cable was lifted off it and pulled out of its slings)."""
    def ground(x, y):
        x = np.asarray(x, float)
        return np.broadcast_to(0.06 * (1.0 - np.cos(np.clip(x - 14.0, 0.0, None) / 2.0)), np.broadcast(x, y).shape)
    p, _s = path()
    p[:, 2] += np.where(p[:, 2] < 0.2, ground(p[:, 0], p[:, 1]), 0.0)
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    grid = LO.Grid(ground, [p])
    rack = np.array([[0.0, -4.0, 1.06], [7.0, -4.0, 1.06]])
    st = LO.start(p, s, s[-1], LO.top_metre(p, s, WHEEL, R + 0.06), rack, 0.06, 1.4, grid, "Cable 1", 0.0)
    q, M, now, solve = crane()
    t = LO.turn_of(st, True, 1.5, "Cable 1", 4.0, 8.0)
    plan = LO.plan(q, M, now, [t], 25.0, 2.5, solve)
    one = LO.film(plan, 0, t, st, 0.06, 1.4, [CL.Support(grid.body(), name="the ground")], 25.0)
    one.film.run()
    assert max(max(o or 0.0 for o in one.film.off(k)) for k in range(one.film.pictures)) < 0.03
    assert LO.said(one, 1.4, "Cable 1") == []


def test_the_hook_goes_home_as_calmly_as_it_came():
    q, M, now, solve = crane()
    first, last = begin(y=1.0), begin(y=0.0, rack_y=-4.5)
    turns = [LO.turn_of(first, True, 1.5, "Cable 1", 9.0, 9.0), LO.turn_of(last, True, 1.5, "Cable 2", 5.0, 9.0)]
    p = LO.plan(q, M, now, turns, FPS, 2.5, solve)
    assert p.pictures / FPS == pytest.approx(9 + 9 + 5 + 9 + 2 * (LO.TAKE + LO.LET_GO) + LO.home_time(9.0, 5.0), abs=0.3)
    speed = np.linalg.norm(np.diff(p.hook, axis=0), axis=1) * FPS
    assert speed[p.let_go[-1]:].max() < 1.2 * speed[:p.take[0]].max() + 0.5
    free = LO.plan(q, M, now, [LO.turn_of(first, True, 1.5, "Cable 1")], FPS, 2.5, solve)      # and the times the app proposes
    slew = np.abs(np.diff(free.values[q.role["slew"]])) * FPS
    assert slew.max() < 1.1 * LO.SLEW


def test_a_loose_end_does_not_jerk(lifted):
    one = lifted[3]
    raw, calm = one.film.all(), one.all()
    assert np.abs(calm[0] - raw[0]).max() < 1e-3 and np.abs(calm[-1] - raw[-1]).max() < 1e-3
    jerk = lambda x: np.linalg.norm(np.diff(x, 2, axis=0), axis=2).max()                # noqa: E731
    assert jerk(calm) <= jerk(raw)


def test_a_softened_end_goes_round_a_corner_as_the_film_does():
    """The film goes up beside a post and then over it: spreading the jerk must not lead the cable through its corner."""
    class Post:
        s, radius, supports, lifts = np.linspace(0.0, 2.0, 5), 0.05, [None], []

        def _ask(self, _i, pts, within=None):               # a wall that fills y > 0 below z = 1
            over = pts[:, 2] - 1.0 > -pts[:, 1]
            return np.where(over, pts[:, 2] - 1.0, -pts[:, 1]), np.where(over[:, None], (0.0, 0.0, 1.0), (0.0, -1.0, 0.0))

        def all(self):
            way = [(-0.05, 0.4)] * 4 + [(-0.05, 1.06), (0.4, 1.06)] + [(0.8, 1.06)] * 4
            return np.array([[(x, y, z) for x in self.s] for y, z in way])
    f = Post()
    calm = LO.Lifted(f, 0, 10, None, 5, 1.5).all()
    d = f._ask(0, calm.reshape(-1, 3))[0]
    assert (d > f.radius - 0.002).all()


def test_only_what_lasts_is_said():
    """A kink of a picture or two in a loose end is no warning; the same kink for 0.2 s is one."""
    assert LO._lasting([3.0, 0.5, 3.0, 3.0], 2, max) == [3.0, 3.0, 3.0]
    assert min(LO._lasting([3.0, 0.5, 0.5, 3.0], 2, max)) == 0.5
    assert max(LO._lasting([0.0, 0.05, 0.0], 2, min)) == 0.0 and LO._lasting([0.4], 5, min) == [0.4]


def test_a_loose_end_goes_over_an_edge():
    """A rack's upright side leads up, its top and its underside stay as they are."""
    from fresing_render.core.flex_avoid import Box
    b = LO.Chamfered(Box((-1.0, -1.0, -1.0), (1.0, 1.0, 1.0)), np.eye(4))
    d, n = b.distance(np.array([[1.1, 0.0, 0.0], [0.0, 0.0, 1.1], [0.0, 0.0, -1.1]]))
    assert np.allclose(d, 0.1) and n[0, 2] > 0.8 and n[0, 0] > 0.4 and np.allclose(n[1], (0, 0, 1)) and np.allclose(n[2], (0, 0, -1))
    turned = np.array([[1.0, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]])              # (a part that lies on its side)
    assert LO.Chamfered(Box((-1.0, -1.0, -1.0), (1.0, 1.0, 1.0)), turned).distance(np.array([[1.1, 0.0, 0.0]]))[1][0, 1] > 0.8


def _corner(x):
    """Same metres. Beyond x the cable lies along Y instead of X."""
    pack = made_pack()
    p = pack.co
    p[:, 1] = np.maximum(0, p[:, 0] - x)
    p[:, 0] = np.minimum(x, p[:, 0])
    return pack


def test_a_corner_in_the_spare_lane_stays_in_the_ground(lifted):
    one = lifted[-1]
    x = one.start.over[0, 0] - 2
    pack = _corner(x)
    match = LO.handover(pack, one, one.until)
    assert match.off < 0.01 and match.trim > 0
    out = LO.splice(pack, one, 0, match.shift, match.trim)
    for f in (0, one.first, one.until // 2, one.until - 1):
        p, s = out.at(f)
        assert np.diff(s).min() > 0
        # The corner stays where it was, even as the cable slides round it.
        assert np.abs(p[p[:, 1] > 0.2, 0] - x).max() < 0.01
        assert np.linalg.norm(np.diff(p, axis=0), axis=1).max() < 0.25
    a, sa = out.at(one.until - 1)
    b, sb = pack.at(one.until)
    assert np.abs(LO.at(a, sa, sb) - b).max() < 0.05


def test_the_reason_for_a_refused_lift(lifted):
    one = lifted[-1]
    still = np.zeros(3)
    drive = np.array([[0, 0], [8, 0], [16, 0], [16, 7], [16, 9]])
    pack = _corner(16)
    assert LO.fit(pack, one, one.until)[1] > 1
    why = LO.mismatch(LO.handover(pack, one, one.until), still, drive)
    assert "bends" in why and "16.0 m" in why and "straight" in why and "stands" not in why
    why = LO.mismatch(LO.handover(made_pack(extra=0.44), one, one.until), still, drive)
    assert "height" in why and "0.44 m" in why and "bends" not in why
    why = LO.mismatch(LO.handover(pack, one, one.until), np.array([3, 4, 0]), drive)
    assert "5.00 m" in why and "Start the drive" in why and "before" not in why
    why = LO.mismatch(LO.handover(pack, one, one.until), np.array([3, 4, 0]), drive, drove=True)
    assert "5.00 m" in why and "put this step before" in why


def test_a_slow_drive_also_names_the_bend():
    drive = np.vstack([np.zeros((20, 2)), np.linspace((0, 0), (16, 0), 801), np.linspace((16, 0), (16, 5), 251)])
    assert LO._first_turn(drive) == pytest.approx(16)
    assert LO._first_turn(drive[:810]) is None
