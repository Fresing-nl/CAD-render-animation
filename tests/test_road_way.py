"""A way along the roads (task 0847d): the lane, crossings, roundabouts, T-junctions, both sides of the road."""

SECS = 60      # until a run has recorded it (task 1022)

import math

import numpy as np
import pytest

from fresing_render.core import drive as D
from fresing_render.core import road_junctions as J
from fresing_render.core import road_way as W
from fresing_render.core import roads as R
from fresing_render.core import terrain as T


def town(side="right"):
    t = T.Terrain.new(192, 192)
    for rid, kind, pts in (("A", "street", ((-90., -31.), (-36., -33.), (29., -31.), (90., -33.))),
                           ("B", "street", ((-39., -90.), (-36., -33.), (-39., -4.), (-43., 80.))),
                           ("C", "road", ((28., -90.), (29., -31.), (34., 0.), (37., 80.)))):
        R.add(t, R.new(kind, pts, id=rid, drive=side), cross=True)
    J.move(t, J.over(t, 29, -31).id, kind="roundabout")
    R.add(t, R.new("street", ((-10., 40.), (-15., 0.), (-10., -32.)), id="S", drive=side))
    R.join(t, "S", -1, "A")
    return t


TOWN = {}


def the(side):
    if side not in TOWN:
        TOWN[side] = town(side)
    return TOWN[side]


def go(t, r, *roads):
    for q in roads:
        e = next(e for e in W.walk(t, r).exits if (e.road, e.dir) == q)
        r = dict(r, turns=r["turns"] + [[e.road, e.dir]])
    return r


@pytest.mark.parametrize("side", ["right", "left"])
def test_it_keeps_to_the_side_the_country_drives_on(side):
    t = the(side)
    r = W.start_at(t, -80.0, -33.0 if side == "right" else -29.5)
    assert r["dir"] == 1 and W.start_at(t, -80.0, -29.5 if side == "right" else -33.0)["dir"] == -1
    w = W.walk(t, r)
    _s, o, _a, _n = t.stamp("A").locate(w.xy[:, 0], w.xy[:, 1])
    assert np.allclose(o, R.lane_offset(t.stamp("A"), 1), atol=0.02) and (o[0] < 0) == (side == "right")


@pytest.mark.parametrize("side", ["right", "left"])
def test_every_way_out_is_smooth_and_on_the_road(side):
    t = the(side)
    r0 = W.start_at(t, -80.0, -33.0 if side == "right" else -29.5)
    seen = set()
    for a in W.walk(t, r0).exits:
        r1 = go(t, r0, (a.road, a.dir))
        for r in [r1] + [go(t, r1, (b.road, b.dir)) for b in W.walk(t, r1).exits]:
            w = W.walk(t, r)
            P, d0, d1 = W.points(w)
            cv = D.curve_of(D.drawn("car", P, start_dir=d0, end_dir=d1).pieces[0])
            xy = cv.point(np.arange(0.0, cv.length, 0.25))
            on = [W.road_at(t, x, y, 0.3) is not None or J.over(t, x, y) is not None for x, y in xy[::4]]
            assert np.mean(on) > 0.97, r["turns"]
            d = np.diff(xy, axis=0)
            turn = np.abs(np.diff(np.unwrap(np.arctan2(d[:, 1], d[:, 0]))))
            assert 0.25 / turn.max() > 4.5, r["turns"]                       # no kink, no bend a car cannot drive
            seen.add(tuple(map(tuple, r["turns"])))
    assert len(seen) >= 8


def test_round_a_roundabout_the_right_way():
    for side, sign in (("right", 1), ("left", -1)):
        t = the(side)
        r = go(t, W.start_at(t, -80.0, -33.0 if side == "right" else -29.5), ("A", 1), ("C", 1))
        w = W.walk(t, r)
        q = w.xy - (29.0, -31.0)
        near = np.hypot(*q.T) < 12.0
        a = np.unwrap(np.arctan2(q[near, 1], q[near, 0]))
        assert near.sum() > 10 and np.sign(a[-1] - a[0]) == sign
        assert np.hypot(*q.T).min() > 7.0                                  # never over the island


def test_words_say_which_way():
    t = the("right")
    said = {(e.road, e.dir): e.words for e in W.walk(t, W.start_at(t, -80.0, -33.0)).exits}
    assert said[("A", 1)].startswith("straight on") and said[("B", 1)].startswith("left") and said[("B", -1)].startswith("right")


def test_the_road_moves_and_a_road_that_is_gone_is_said():
    t = town()
    r = go(t, W.start_at(t, -80.0, -33.0), ("A", 1), ("S", -1))
    before = W.walk(t, r).xy
    R.move(t, "A", points=((-90., -25.), *t.stamp("A").points[1:]))
    after = W.walk(t, r).xy
    assert after[0, 1] - before[0, 1] > 2.0 and np.abs(after[-1] - before[-1]).max() < 0.5
    t.remove_stamp("S")
    with pytest.raises(ValueError, match="S"):
        W.walk(t, r)


def test_it_stops_where_it_is_told_and_a_click_beside_a_road_is_refused():
    t = the("right")
    r = dict(W.start_at(t, -80.0, -33.0), to=[-60.0, -32.0])
    assert abs(W.walk(t, r).xy[-1][0] + 60.0) < 0.5 and math.isclose(W.walk(t, r).length, 20.0, abs_tol=0.5)
    with pytest.raises(ValueError, match="no road"):
        W.start_at(t, 60.0, 60.0)


def test_a_turn_keeps_clear_of_a_crossings_islands_and_kerbs():
    t = T.Terrain.new(128, 128)
    for rid, pts in (("A", ((-58.0, -30.0), (0.0, -32.0), (58.0, -30.0))), ("B", ((16.0, -58.0), (17.0, -31.0), (13.0, 50.0)))):
        R.add(t, R.new("street", pts, id=rid), cross=True)
    J.dress(t, "NL")
    decks = J.junctions(t)[0].geo().look.decks
    assert decks
    r = W.start_at(t, -52.0, -31.5)
    for e in W.walk(t, r).exits:
        xy = W.walk(t, dict(r, turns=[[e.road, e.dir]])).xy
        assert min(W._off(P, xy) for P, _h, _m in decks) > 0.5, e.words


# ------------------------------------------------------------------ cycle lanes (the owner's clip, 28 Dec 2026: it drove on the red)

@pytest.mark.parametrize("drive", ["right", "left"])
@pytest.mark.parametrize("strips", [(0.0, 0.0), (1.75, 0.0), (0.0, 1.75), (1.75, 1.75)])
@pytest.mark.parametrize("width", [6.0, 6.5, 7.5, 9.0])
def test_the_lane_lies_between_the_cycle_strips(drive, strips, width):
    lo, hi = -0.5 * width + strips[1], 0.5 * width - strips[0]                       # the grey part
    a, b = (R.lane_middle(width, 2, lane, drive, strips, wide=1.9) for lane in (1, -1))
    for o in (a, b):
        assert lo - 1e-9 <= o - 0.95 and o + 0.95 <= hi + 1e-9
    assert (a < b) == (drive == "right") and a + b == pytest.approx(lo + hi)
    if strips == (0.0, 0.0):
        assert abs(a) == pytest.approx(width / 4)


@pytest.mark.parametrize("side", ["right", "left"])
@pytest.mark.parametrize("cycle", [True, False])
def test_the_whole_way_keeps_off_the_red(side, cycle):
    t = T.Terrain.new(192, 192)
    for rid, pts in (("A", ((-90., -31.), (-36., -33.), (90., -33.))), ("B", ((-39., -90.), (-36., -33.), (-39., -4.), (-43., 80.)))):
        R.add(t, R.new("street", pts, id=rid, drive=side, cycle=cycle), cross=True)
    roads = {r: t.stamp(r) for r in "AB"}
    for d in (1, -1):
        r0 = dict(W.start_at(t, -80.0 if d > 0 else 80.0, -33.0), wide=1.8)
        r0["dir"] = d
        for e in W.walk(t, r0).exits:
            P, d0, d1 = W.points(W.walk(t, dict(r0, turns=[[e.road, e.dir]])))
            cv = D.curve_of(D.drawn("car", P, start_dir=d0, end_dir=d1).pieces[0])
            xy = cv.point(np.arange(0.0, cv.length, 0.25))
            for rid, at in (("A", np.abs(xy[:, 0] + 37.0) > 16.0), ("B", np.abs(xy[:, 1] + 33.0) > 16.0)):      # beside the crossing
                q, r = xy[at], roads[rid]
                _s, o, _a, near = r.locate(q[:, 0], q[:, 1])
                o = o[near & (np.abs(o) < r.half)]
                if len(o):
                    red = R.cycle_strips(r)[0]
                    assert np.abs(o).max() + 0.9 <= r.half - red + W.TOL + 0.01, (rid, e.words)
                    assert np.abs(o).min() > 0.3                                     # … and in its own half


def test_a_wide_truck_beside_cycle_lanes_drives_near_the_middle():
    r = R.new("street", ((-40., 0.), (40., 0.)), id="a", cycle=True)
    assert 0.0 < abs(R.lane_offset(r, 1, 2.5)) < abs(R.lane_offset(r, 1, 1.8))
    assert R.lane_offset(r, 1, 4.0) == 0.0 and W.start_at(_one(r), 0.0, -1.0)["dir"] == 1


def _one(r):
    t = T.Terrain.new(96, 96)
    R.add(t, r)
    return t
