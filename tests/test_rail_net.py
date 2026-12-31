"""Task 0904a: the net of tracks – joints, ways through it, heights and lean, what does not fit (``core/rail_net.py``)."""

import math

import numpy as np
import pytest
import rail_nets as R
import steady

from fresing_render.core import rail_line as L
from fresing_render.core import rail_make as M
from fresing_render.core import rail_net as N
from fresing_render.core import rail_types as RT
from fresing_render.core.rail_net import Net, Place, Points, Track


def kinds(w):
    return {p.kind for p in w.problems}


@pytest.fixture(scope="module")
def big():
    return R.kept_big()


def test_settings_are_one_text_that_opens_the_same(big):
    text = N.to_text(big)
    again = N.from_text(text)
    assert again == big and N.to_text(again) == text
    with pytest.raises(L.RailError):
        N.from_text("{}")
    with pytest.raises(L.RailError):
        N.work(Net("NL", (Track("a", ((0, 0), (10, 0)), use="nothing"),)))
    with pytest.raises(L.RailError):
        N.work(Net("NL", (Track("a", ((0, 0), (10, float("nan")))),)))


def test_ten_kilometres_with_sixty_turnouts_within_two_seconds(big):
    assert len([p for p in big.points if p.row != "buffer"]) == 60

    def all_of_it():
        w = N.work(big)
        for p in big.points:
            w.gear(p.id)
        return w

    w = all_of_it()
    assert w.tracks["a"].length > 8800 and sum(t.length for t in w.tracks.values()) > 20000
    # task 1022: the work counted (1.66 million on 30 Dec 2026); 2 s was red for 2.2 s of the same work (1.1 s alone)
    assert steady.steps(all_of_it)[0] < 2_500_000
    assert steady.scaled(*steady.best(all_of_it, 2)) < 3.5


def test_both_rail_heads_slope_and_lean():
    net = Net("NL", (Track("a", ((0, 0), (600, 0), (1100, 300)), (500,), use="side", heights=((0, 1.0), (500, 4.0))),))
    t = N.work(net).tracks["a"]
    m = np.arange(0, t.length, 1.0)
    w = t.at(m)
    d = w.left_rail - w.right_rail
    assert np.allclose(np.linalg.norm(d, axis=1), t.apart, atol=1e-9)          # the gauge everywhere
    assert np.allclose(np.minimum(w.left_rail[:, 2], w.right_rail[:, 2]), t.height(m)[0], atol=1e-9)
    b = t.bends[0]
    mid = t.at(np.array([(b.a + b.b) / 2]))
    assert b.turn > 0 and float(mid.cant[0]) < 0          # a bend to the left: the right rail is the higher one
    assert mid.right_rail[0, 2] > mid.left_rail[0, 2]
    assert float(t.at(np.array([b.a - 1])).cant[0]) == 0  # nothing on the straight before it
    grow = np.abs(t.cant(np.linspace(b.a, b.a + b.into, 9)))
    assert np.allclose(np.diff(grow), grow[-1] / 8, atol=1e-6)                 # evenly along the transition
    assert abs(float(t.at(np.array([300.0])).slope[0]) - 3.0 / 500) < 1e-9
    z, g = t.height(m)
    assert np.abs(np.diff(g)).max() <= 1.0 / t.use.r_height * 1.01             # the changes of slope are rounded
    assert np.allclose(np.diff(z), 0.5 * (g[1:] + g[:-1]), atol=1e-6)          # and it is the slope of the height
    hand = N.work(Net("NL", (N.replace(net.tracks[0], cants=(60,)),))).tracks["a"]
    assert abs(float(hand.at(np.array([(b.a + b.b) / 2])).cant[0])) == 60


def test_the_same_place_whoever_asks_with_it(big):
    """A jump into the middle: one metre alone gives the bits it has among all the others."""
    t = N.work(big).tracks["a"]
    m = np.linspace(0, t.length, 500)
    full = t.at(m)
    for i in (0, 123, 317, 499):
        one = t.at(m[i:i + 1])
        assert (one.mid == full.mid[i:i + 1]).all() and (one.left_rail == full.left_rail[i:i + 1]).all()


def test_ways_with_the_position_of_every_turnout():
    net = Net("NL", (Track("a", ((0, 0), (300, 0)), use="side"),))
    net, p, t = M.branch(net, "a", 60.0, ((250, -20), (400, -20)), use="yard")
    w = N.work(net)
    way = w.route(Place("a", 0, 1), Place(t, 150, 0))
    assert way.sets[0][1] == p and way.sets[0][3] == 1
    share, turn = R.smooth(way)
    assert share < 1e-3 and turn < 0.15
    assert w.route(Place("a", 0, 1), Place("a", 290, 1)).sets[0][3] == 0
    assert w.route(Place(t, 100, -1), Place("a", 290, 1)) is None              # not without turning back
    back = w.route(Place(t, 100, -1), Place("a", 290, 1), turn_back=20.0)
    assert back is not None and len(back.turns) == 1
    # moved on by metres: straight on, to the branch, back in from the branch's rear
    assert w.move(Place("a", 0, 1), 200.0)[0].track == "a"
    q, left, _wrong = w.move(Place("a", 0, 1), 200.0, {(p, 0): 1})
    assert q.track == t and left == 0
    home, left, _wrong = w.move(q, -200.0, {(p, 0): 1})
    assert home.track == "a" and abs(home.m) < 1e-6 and home.way == 1
    _q, _left, wrong = w.move(Place(t, 100, -1), 150.0, {(p, 0): 0})
    assert wrong                                           # driven through from the rear while it stands the other way
    _q, left, _wrong = w.move(Place("a", 0, 1), 1000.0)
    assert left == pytest.approx(700.0)                    # the end of the track


@pytest.mark.parametrize("hand", ["left", "right"])
def test_a_double_slip_all_four_ways_and_back(hand):
    w = N.work(R.crossed("double slip 1:9", hand))
    for x, y in (("a", "a"), ("a", "b"), ("b", "a"), ("b", "b")):
        for d in (1, -1):
            a = Place(x, 0.0 if d > 0 else w.tracks[x].length, d)
            b = Place(y, w.tracks[y].length if d > 0 else 0.0, d)
            r = w.route(a, b)
            share, turn = R.smooth(r)
            assert share < 1e-3 and turn < 0.15
            q, left, wrong = w.move(a, r.length, {**w.stands(), **dict(r.stand())})
            assert q.track == y and abs(q.m - b.m) < 1e-6 and left < 1e-6 and not wrong


def test_other_crossings_go_only_where_they_can():
    for row, over in (("diamond 1:9", 0), ("single slip 1:9", 1)):
        w = N.work(R.crossed(row))
        ways = [w.route(Place(x, 0, 1), Place(y, w.tracks[y].length, 1)) for x, y in (("a", "b"), ("b", "a"))]
        assert sum(r is not None for r in ways) == over


def test_wye_and_three_way():
    left, right = Track("l", ((80, 20),), start="w1:left"), Track("r", ((80, -20),), start="w1:right")
    w = N.work(Net("NL", (Track("a", ((-100, 0), (0, 0))), left, right), (Points("w1", "wye 1:9", "a"),)))
    n3 = Net("NL", (Track("a", ((-100, 0), (100, 0))), left, right), (Points("w1", "three-way", "a", 100.0),))
    for w, ends in ((w, "lr"), (N.work(n3), "alr")):
        for t in ends:
            r = w.route(Place("a", 0, 1), Place(t, w.tracks[t].length, 1))
            assert r is not None and R.smooth(r)[1] < 0.15
            assert w.route(Place(t, w.tracks[t].length, -1), Place("a", 0, -1)) is not None
    assert w.route(Place("l", 50, -1), Place("r", 50, 1)) is None


def test_turntable_and_traverser():
    w = N.work(R.table("turntable", 5))
    r = w.route(Place("t0", 40, -1), Place("t4", 40, 0))   # straight across: no stop to turn it
    assert r is not None
    r = w.route(Place("t0", 40, -1), Place("t2", 40, 0))
    assert r.stops and r.stops[0][1] == "d1"
    w = N.work(R.table("traverser", 5))
    assert w.route(Place("t0", 40, -1), Place("t3", 40, 0)).stops
    assert w.route(Place("t0", 40, -1), Place("t2", 40, 0), turn_back=10.0) is not None


def test_a_ring_is_driven_round_and_round():
    w = N.work(Net("NL", (Track("a", ((0, 0), (200, 0), (200, 200), (0, 200)), closed=True, radii=(60,) * 4),)))
    n = w.tracks["a"].length
    assert w.move(Place("a", 10, 1), 3 * n + 5)[0].m == pytest.approx(15, abs=1e-6)
    assert w.move(Place("a", 10, 1), -3 * n - 15)[0].m == pytest.approx(n - 5, abs=1e-6)


def test_tracks_beside_each_other_and_going_on():
    net = Net("NL", (Track("a", ((0, 0), (400, 0), (800, 250)), (500,), use="side"), Track("b", beside=("a", 4.0)),
                     Track("c", ((1000, 330),), start="a.end")))
    w = N.work(net)
    a, b = w.tracks["a"], w.tracks["b"]
    p = a.at(np.linspace(0, a.length, 200)).mid
    assert abs(b.line.locate(p[:, 0], p[:, 1])[1] + 4.0).max() < 2e-3
    q, left, _wrong = w.move(Place("a", 0, 1), a.length + 50)
    assert q.track == "c" and left == 0
    assert "close" not in kinds(w)


def test_what_does_not_fit_is_said_with_place_and_number():
    def said(*tracks, points=()):
        return N.work(Net("NL", tracks, points)).problems

    line = ((0, 0), (300, 0), (400, 200))
    (p, *_more) = [p for p in said(Track("a", line, (120,), use="side")) if p.kind == "bend"]
    assert p.value == pytest.approx(120) and p.limit == RT.USES["side"].r_min and "120 m" in p.words
    assert math.hypot(p.x - 300, p.y) < 150
    assert "slope" in {p.kind for p in said(Track("a", ((0, 0), (500, 0)), use="side", heights=((0, 0), (500, 25))))}
    two = Track("a", ((0, 0), (300, 0)), use="side"), Track("b", ((0, 2.5), (300, 2.5)), use="side")
    assert {"close", "overlap"} & {p.kind for p in said(*two)}
    # over each other: with room, too low, and at the same height without a crossing
    a = Track("a", ((-200, 0), (200, 0)), use="side")
    for z, kind in ((8.0, None), (3.0, "under"), (0.0, "cross")):
        got = {p.kind for p in said(a, Track("b", ((0, -200), (0, 200)), use="side", heights=((0, z), (400, z))))}
        assert (kind in got) if kind else not got & {"under", "cross"}
    # a turnout at the very end of its track has no room
    net = Net("NL", (Track("a", ((0, 0), (30, 0)), use="side"),), (Points("w1", "1:9", "a", 20.0),))
    assert "turnout" in kinds(N.work(net))


def test_a_changed_net_is_a_new_one():
    net = Net("NL", (Track("a", ((0, 0), (300, 0)), use="side"),))
    more = net.put(Track("b", ((0, 10), (300, 10)), use="side"))
    assert len(net.tracks) == 1 and len(more.tracks) == 2 and more.without("b") == net


def _random_net(r):
    """Tracks from random clicks with random turnouts, crossovers and loops on them."""
    n = Net(r.choice(["NL", "DE", "GB", "US", ""]), ())
    use = str(r.choice(["side", "yard", "industry", "main"]))
    for i in range(int(r.integers(1, 4))):
        n = n.put(Track(f"m{i}", tuple(tuple(map(float, p)) for p in np.cumsum(
            r.uniform((80, -150), (300, 150), (int(r.integers(2, 6)), 2)), 0) + (0, 60 * i)), use=use,
            heights=((0.0, float(r.uniform(0, 2))), (300.0, float(r.uniform(0, 2)))) if r.random() < 0.5 else ()))
    for _ in range(int(r.integers(0, 4))):
        t = n.tracks[int(r.integers(len(n.tracks)))]
        length = N.work(n).tracks[t.id].length
        m, side = float(r.uniform(0, length)), float(r.choice([-1, 1]))
        try:
            if r.random() < 0.6:
                p = N.work(n).tracks[t.id].line.side(min(m + 90, length), side * 12.0)
                n = M.branch(n, t.id, m, [tuple(map(float, p))])[0]
            else:
                n = M.passing(n, t.id, m, m + 200.0, "left" if side > 0 else "right")[0]
        except L.RailError:
            pass
    return n


@pytest.mark.parametrize("part", range(4))
def test_random_nets_never_fail_and_are_driven_there_and_back(part):
    r = np.random.default_rng(900 + part)
    for _ in range(15):
        n = _random_net(r)
        assert N.from_text(N.to_text(n)) == n
        w = N.work(n)
        for p in n.points:
            w.gear(p.id)
        for t in w.tracks.values():
            q = t.at(np.linspace(0, t.length, 40))
            assert np.isfinite(q.left_rail).all() and np.isfinite(q.right_rail).all()
            assert np.allclose(np.linalg.norm(q.left_rail - q.right_rail, axis=1), t.apart, atol=1e-6)
        stand = {k: int(r.integers(0, 2)) for k in w.stands()}
        a = Place(n.tracks[0].id, float(r.uniform(0, w.tracks[n.tracks[0].id].length)), 1)
        far = float(r.uniform(-500, 500))
        b, left, wrong = w.move(a, far, stand)
        if not wrong and left == 0:
            c, left, _w = w.move(b, -far, stand)
            if not _w:
                assert c.track == a.track and abs(c.m - a.m) < 1e-5 and left == 0


@pytest.mark.parametrize("seed", range(24))
def test_no_jumps_wherever_a_net_bends_leans_and_climbs(seed):
    """Rings and lines with heights, leans and transitions by hand, a parallel of a stretch either way round, branches, a
    loop over a ring's beginning: height, slope and lean go on without a jump, also from track to track, and a train goes
    round a ring as far as it should."""
    r = np.random.default_rng(1000 + seed)
    use, ring = ("main", "side", "yard", "metro", "tram", "side")[seed % 6], seed % 2 == 0
    k = RT.USES[use].r_usual / 300.0
    pts = [(600 * k * math.cos(a) * r.uniform(.8, 1.3), 600 * k * math.sin(a) * r.uniform(.8, 1.3))
           for a in np.linspace(0, 2 * math.pi, 7)[:-1]] if ring else [(400 * k * i, float(r.uniform(-120, 120) * k)) for i in range(6)]
    heights = tuple(sorted((float(m), float(r.uniform(0, 6 * k))) for m in r.uniform(0, 3000 * k, int(r.integers(0, 6)))))
    cants = tuple(float(v) for v in r.choice([0, 40, 100, -60], 6)) if seed % 3 else ()
    ramps = tuple(float(v) for v in r.choice([0, 20, 60], 6)) if seed % 4 == 1 else ()
    n = Net("NL", (Track("a", tuple(pts[:: 1 if seed % 5 else -1]), (), ramps, cants, closed=ring, use=use, heights=heights),))
    long = N.work(n).tracks["a"].length
    n = n.put(Track("b", beside=("a", 5.0 if seed % 4 < 2 else -5.0, *map(float, r.uniform(0, long, 2))), use=use))
    for way in (1, -1):
        m, ln = float(r.uniform(0, long)), N.work(n).tracks["a"].line
        q = ln.side(m + way * r.uniform(60, 150) * max(k, .4), float(r.choice([-1, 1]) * r.uniform(5, 30) * max(k, .3)))
        n = M.branch(n, "a", m, (tuple(map(float, q)),), way=way)[0]
    if ring:
        try:
            n = M.passing(n, "a", long - 40 * k, long + 460 * k, "left")[0]
        except L.RailError as e:
            assert "no room" in str(e)
    if seed % 2:
        n = M.fit_heights(n, lambda x, y: 3 * np.sin(np.asarray(x) / 150) + np.cos(np.asarray(y) / 90))
    w = N.work(n)
    for i, t in w.tracks.items():
        s = np.append(np.arange(0.0, t.length, 0.05), t.length + (0.02 if t.closed else 0.0))
        (z, g), c = t.height(s), t.cant(s)
        assert abs(np.diff(z) - 0.5 * (g[1:] + g[:-1]) * np.diff(s)).max() < 1e-4, i
        assert abs(np.diff(c)).max() < 0.3 or any(p.track == i and p.kind == "cant" for p in w.problems), i
    for (tid, d), rows in w.exits.items():
        for e in rows:
            if e.to and not e.turn:
                a, b = w.tracks[tid].at(e.m), w.tracks[e.to[0]].at(e.to[1])
                assert np.linalg.norm(a.mid - b.mid) < 5e-3 and float(a.ahead @ b.ahead) * d * e.to[2] > 1 - 1e-5
                assert abs(float(a.cant) - float(b.cant) * d * e.to[2]) < 1.0
    if ring:
        m = float(r.uniform(0, long))
        to, left, _wrong = w.move(Place("a", m, 1), 1.3 * long, {q: 0 for q in w.stands()})
        assert not left and to.m == pytest.approx((m + 1.3 * long) % long, abs=1e-6)
