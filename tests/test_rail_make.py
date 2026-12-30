"""Task 0904a: making branches, crossovers, loops and yards (``core/rail_make.py``)."""

import numpy as np
import pytest

from fresing_render.core import rail_line as L
from fresing_render.core import rail_make as M
from fresing_render.core import rail_net as N
from fresing_render.core import rail_types as RT
from fresing_render.core.rail_net import Net, Place, Track


def two(use="side"):
    return Net("NL", (Track("a", ((0, 0), (900, 0)), use=use), Track("b", ((0, 4), (900, 4)), use=use)))


@pytest.mark.parametrize("row", ["1:9", "1:9 300", "1:12", "NL 1:15"])
def test_a_crossover_joins_two_tracks(row):
    n, _p, _q, t = M.crossover(two(), "a", "b", 100.0, 1, row)
    w = N.work(n)
    assert not w.problems
    r = w.route(Place("a", 0, 1), Place("b", 890, 1))
    assert [s[3] for s in r.sets] == [1, 1] and w.tracks[t].length < 260
    p = r.at(np.arange(0, r.length, 0.5)).mid
    assert np.linalg.norm(np.diff(p, axis=0), axis=1).max() < 0.501


def test_a_crossover_in_a_bend():
    n = Net("NL", (Track("a", ((0, 0), (300, 0), (700, 250)), (400,), use="yard"), Track("b", beside=("a", 4.0))))
    n, *_ = M.crossover(n, "a", "b", 200.0, 1)
    w = N.work(n)
    assert w.route(Place("a", 0, 1), Place("b", w.tracks["b"].length - 1, 1)) is not None
    assert not {p.kind for p in w.problems} & {"room", "turnout", "overlap"}


def test_a_scissors_crossing_goes_both_ways():
    n, ids, x, _ts = M.scissors(two(), "a", "b", 100.0)
    w = N.work(n)
    assert len(ids) == 4 and w.gear(x) is not None
    assert w.route(Place("a", 0, 1), Place("b", 890, 1)) and w.route(Place("b", 0, 1), Place("a", 890, 1))


def test_a_loop_keeps_its_distance_also_in_a_bend():
    n = Net("NL", (Track("a", ((0, 0), (300, 0), (700, 250)), (400,), use="yard"),))
    n, _p, _q, t = M.passing(n, "a", 60, 400, "right")
    w = N.work(n)
    ln = w.tracks[t].line
    p = ln.at(np.linspace(0.35 * ln.length, 0.65 * ln.length, 30))[0]
    off = w.tracks["a"].line.locate(p[:, 0], p[:, 1])[1]
    assert np.ptp(off) < 5e-3 and off.max() < -3.5
    r = w.route(Place("a", 0, 1), Place("a", w.tracks["a"].length, 1), avoid=())
    assert r is not None


@pytest.mark.parametrize("both", [False, True])
def test_a_yard_of_ten_tracks(both):
    n = Net("NL", (Track("a", ((0, 0), (1900, 0)), use="side"),))
    n, ids, _turnouts = M.yard(n, "a", 50.0, 10, 200.0, "right", both=both)
    w = N.work(n)
    assert len(ids) == 10 and not w.problems
    for t in ids:
        r = w.route(Place("a", 0, 1), Place(t, w.tracks[t].length / 2, 0))
        assert r is not None and r.sets
        assert w.tracks[t].length > 200
    y = sorted(float(w.tracks[t].line.at(w.tracks[t].length * 0.5 if both else w.tracks[t].length - 60.0)[0][1]) for t in ids)
    assert np.diff(y).min() > 4.4


def test_editing_a_track_keeps_the_turnouts_on_it():
    n = Net("NL", (Track("a", ((0, 0), (600, 0)), use="side"),))
    n, p, _t = M.branch(n, "a", 300.0, ((480, -25), (600, -25)), use="yard")
    was = N.work(n).nodes[p]
    n2 = M.edit(n, "a", points=((-100, 0), (600, 0)))
    now = N.work(n2)
    assert now.nodes[p].m == pytest.approx(was.m + 100, abs=1e-6)
    a, b = N.work(n).gear(p).frogs[0], now.gear(p).frogs[0]
    assert (a.x, a.y) == pytest.approx((b.x, b.y), abs=1e-6)


def test_heights_follow_the_ground_within_the_steepest():
    def ground(x, y):
        return 0.004 * np.asarray(x) + 0.8 * np.sin(np.asarray(x) / 60.0)

    n = Net("NL", (Track("a", ((0, 0), (900, 0)), use="side"),))
    n = M.fit_heights(n, ground)
    w = N.work(n)
    t = w.tracks["a"]
    m = np.arange(0, t.length, 5.0)
    z, g = t.height(m)
    assert n.track("a").heights and "slope" not in {p.kind for p in w.problems}
    assert np.abs(g).max() <= t.use.slope + 1e-9
    assert np.abs(z - ground(m, 0) - M.lift(t)).max() < 2.5


def test_what_cannot_be_made_is_said_in_words():
    with pytest.raises(L.RailError):
        M.branch(two(), "zz", 10.0, ((50, 10),))
    with pytest.raises(L.RailError):
        M.crossover(two(), "a", "a", 10.0)
    with pytest.raises(L.RailError):
        M.yard(two(), "a", 50.0, 0, 200.0)


@pytest.mark.parametrize("use", sorted(RT.USES))
def test_everything_made_with_the_usual_numbers_is_right(use):
    """At the distance and with the turnout a use usually has: nothing to say, also laid over hills with the bent ways."""
    def ground(x, y):
        return 2.0 * np.sin(np.asarray(x) / 100.0) + np.cos(np.asarray(y) / 60.0 + np.asarray(x) / 200.0)

    one = Net("NL", (Track("a", ((0, 0), (5000, 0), (9000, 500)), use=use),))
    apart = RT.USES[use].apart
    both = one.put(Track("b", ((0, apart), (1500, apart)), use=use))
    for net in (M.passing(one, "a", 100.0, 1000.0)[0], M.crossover(both, "a", "b", 400.0)[0],
                M.branch(one, "a", 100.0, ((900, 60), (1400, 150)))[0]):
        before = {p.words for p in N.work(net).problems if p.kind != "cant"}
        w = N.work(M.fit_heights(net, ground))
        assert not before
        assert not [p.words for p in w.problems if p.kind in ("slope", "rounding", "height")]
    a, b = (N.work(M.fit_heights(both, ground)).tracks[i].height(np.arange(0.0, 1200.0, 20.0))[0] for i in "ab")
    assert np.abs(a - b).max() < 0.1                                # side by side: as high as each other


def test_two_bends_of_another_radius_that_touch_stay_two():
    """(Task 0906a: they came back as one bend with the smaller radius, metres beside the line it was made from.)"""
    ln = L.Line(0.0, 0.0, 0.0, [(100.0, 0.0, 0.0), (200.0, 1 / 600, 1 / 600), (150.0, 1 / 400, 1 / 400), (80.0, 0.0, 0.0)])
    P, R, T = M._corners_of(ln)
    assert [round(r) for r in R] == [600, 400]
    back = L.from_corners([ln.start[:2], *P, ln.end[:2]], R, T)
    s = np.linspace(0.0, ln.length, 60)
    assert abs(back.length - ln.length) < 1e-6 and np.abs(back.at(s)[0] - ln.at(s)[0]).max() < 1e-6


def test_the_corners_of_a_line_beside_two_bends_whose_transitions_touch():
    ln = L.Line(0.0, 0.0, 0.0, [(100.0, 0.0, 0.0), (40.0, 0.0, 1 / 600), (100.0, 1 / 600, 1 / 600), (40.0, 1 / 600, 0.0),
                                (40.0, 0.0, 1 / 700), (100.0, 1 / 700, 1 / 700), (40.0, 1 / 700, 0.0), (80.0, 0.0, 0.0)]).beside(4.0)
    P, R, _T = M._corners_of(ln)
    assert [round(r) for r in R] == [596, 696] and len(P) == 2
