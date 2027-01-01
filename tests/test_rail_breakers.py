"""Railway tracks, tried by somebody who did not write them (task 0904a, the independent tester). No Blender.

What should come out is worked out here from circles, integrals and distances, never from the code under test. The random
nets leave out what has a test of its own below (cants by hand, a ring's heights and loops, a track that ends inside a
turnout's long sleepers, a turnout said to reach past the end), so that one fault is shown once.
"""

import itertools
import json
import math

import numpy as np
import pytest
import steady

from fresing_render.core import rail_bed as B
from fresing_render.core import rail_fit as F
from fresing_render.core import rail_line as L
from fresing_render.core import rail_make as M
from fresing_render.core import rail_net as N
from fresing_render.core import rail_types as RT
from fresing_render.core import terrain as TR

T, P, Net, Place = N.Track, N.Points, N.Net, N.Place
RING = ((0, 0), (600, 0), (600, 500), (0, 500))


def words(w, *kinds):
    return [p.words for p in w.problems if not kinds or p.kind in kinds]


def jumps(at, s, e=1e-6):
    """How far place (in plan), height, direction, cant and slope jump at the metres ``s``: (5, n)."""
    a, b = at(np.asarray(s) - e), at(np.asarray(s) + e)
    turn = np.arccos(np.clip((a.ahead * b.ahead).sum(-1), -1.0, 1.0))
    return np.array([np.hypot(*(a.mid - b.mid)[..., :2].T), abs(a.mid[..., 2] - b.mid[..., 2]), turn, abs(a.cant - b.cant),
                     abs(a.slope - b.slope)])


SMOOTH = np.array([1e-4, 1e-4, 1e-3, 0.5, 1e-3])


def assert_smooth(at, length, step=0.02, k_max=1.0):
    """Even steps, no jump in place, height, direction or cant on the whole way."""
    q = at(np.arange(0.0, length, step))
    d = np.linalg.norm(np.diff(q.mid, axis=0), axis=1)
    assert abs(d / step - 1.0).max() < 5e-3
    assert abs(np.diff(q.mid[:, 2])).max() < 0.05 * step
    assert np.linalg.norm(np.diff(q.ahead, axis=0), axis=1).max() < 1.05 * k_max * step
    assert abs(np.diff(q.cant)).max() < 4.0 * step + 1e-9          # no ramp steeper than 1 : 250
    return q


def corner_line(R, h, half=150.0, more=100.0):
    """Corners of a line that passes the origin with heading ``h`` in the middle of a bend of radius ``R`` (0: straight)."""
    if not R:
        return ((-(half + more) * math.cos(h), -(half + more) * math.sin(h)), ((half + more) * math.cos(h), (half + more) * math.sin(h)))
    A, g, ph = abs(R), math.copysign(1.0, R), half / abs(R)
    e = A / math.cos(ph) - A                                        # the corner lies this far outside the bend's middle
    c = (g * e * math.sin(h), -g * e * math.cos(h))
    t = A * math.tan(ph) + more
    return ((c[0] - t * math.cos(h - g * ph), c[1] - t * math.sin(h - g * ph)), c,
            (c[0] + t * math.cos(h + g * ph), c[1] + t * math.sin(h + g * ph)))


# --------------------------------------------------------------------------------------------------------------------
# the line
# --------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("use", ("main", "side", "yard", "metro", "tram"))
def test_an_s_bend_without_a_straight_between(use):
    """Two bends the other way round that touch: place = the integral of the direction, direction = that of the bend."""
    R, A = RT.USES[use].r_usual, 0.6
    t = 1.15 * R * math.tan(A / 2) + 40.0 * (use not in ("tram", "yard"))
    a, b = (3 * t, 0.0), (3 * t + 2 * t * math.cos(A), 2 * t * math.sin(A))
    w = N.work(Net("NL", (T("a", ((0, 0), a, b, (b[0] + 3 * t, b[1])), use=use),))).tracks["a"]
    s = np.arange(0.0, w.length, 0.02)
    q = w.at(s)
    h = np.concatenate([[0.0], np.cumsum(0.01 * (q.k[1:] + q.k[:-1]))])
    x, y = (np.concatenate([[0.0], np.cumsum(0.02 * f(0.5 * (h[1:] + h[:-1])))]) for f in (np.cos, np.sin))
    assert np.hypot(x - q.mid[:, 0], y - q.mid[:, 1]).max() < 0.02
    assert abs(np.arctan2(q.ahead[:, 1], q.ahead[:, 0]) - h).max() < 1e-3
    assert abs(h[-1]) < 1e-3 and h.max() == pytest.approx(A, abs=1e-3)
    assert (q.cant * q.k).max() <= 1e-9                             # never leans outwards
    assert_smooth(w.at, w.length, k_max=2.0 / R)


def test_an_s_bend_with_cants_by_hand_does_not_jump():
    """R 241, both cants 100 mm by hand, the bends touch: the lean may be cut down or said, but it cannot jump 200 mm."""
    c = 100.0 * math.sqrt(2.0)
    R = 100.0 / math.tan(math.pi / 8)
    net = Net("NL", (T("a", ((0, 0), (200, 0), (200 + c, c), (400 + c, c)), (R, R), (0, 0), (100, 100), use="side"),))
    w = N.work(net)
    s = np.arange(0.0, w.tracks["a"].length, 0.05)
    assert abs(np.diff(w.tracks["a"].cant(s))).max() < 1.0


def test_the_lean_goes_on_at_a_track_s_end():
    """A track laid on from another one's end begins as high and as much on its side as that one ends, or it is said."""
    a = T("a", ((0, 0), (700, 0), (1200, 500)), (600.0,), use="side")
    b = N.work(Net("NL", (a,))).tracks["a"].bends[0]
    net = Net("NL", (a,), (P("w1", "1:9", "a", 0.5 * (b.a + b.b), 1, "right"),))

    def onwards(net, tid, start, far):
        e = start
        return net.put(T(tid, ((e[0] + far * math.cos(e[2]), e[1] + far * math.sin(e[2])),),
                         start={"s": "w1", "t": "s.end"}[tid], use="yard"))

    net = onwards(net, "s", N.work(net)._branch(net.point("w1"), "").end, 20.0)     # 47 m of siding
    net = onwards(net, "t", N.work(net).tracks["s"].line.end, 100.0)
    w = N.work(net)
    s, t = w.tracks["s"], w.tracks["t"]
    said = words(w, "cant", "height")
    assert said or abs(float(s.cant(s.length)) - float(t.cant(0.0))) < 1.0


def test_beside_the_other_way_round_leans_and_climbs_the_right_way():
    """``beside`` from a higher to a lower metre runs the other way: its left is the base's right, its climb a fall."""
    a = T("a", ((0, 0), (300, 0), (600, 200)), (400,), use="side", heights=((0, 0), (700, 6)))
    w = N.work(Net("NL", (a, T("b", beside=("a", 4.0, 600.0, 100.0), use="side"))))
    a, b = w.tracks["a"], w.tracks["b"]
    m = np.linspace(5.0, b.length - 5.0, 40)
    q = b.at(m)
    base = a.at(a.line.locate(q.mid[:, 0], q.mid[:, 1])[0])
    assert (q.ahead * base.ahead).sum(1).max() < -0.99
    dz = (b.height(m + 0.5)[0] - b.height(m - 0.5)[0])
    assert np.allclose(dz, -base.slope, atol=2e-3)
    assert (q.up * base.up).sum(1).min() > 1.0 - 1e-5               # both lean to the same side of the world


def test_beside_keeps_its_distance_in_bends():
    a = T("a", ((0, 0), (400, 0), (800, 260), (1300, 260)), (450, 520), use="side", heights=((0, 0), (1000, 8)))
    w = N.work(Net("NL", (a, T("b", beside=("a", 4.5), use="side"), T("c", beside=("a", -4.5, 200.0, 900.0), use="side"))))
    assert not w.problems
    base = w.tracks["a"].at(np.arange(0.0, w.tracks["a"].length, 0.02)).mid
    for i in "bc":
        q = w.tracks[i].at(np.linspace(0.0, w.tracks[i].length, 300)).mid
        d2 = ((base[None, :, :2] - q[:, None, :2]) ** 2).sum(2)
        k = d2.argmin(1)
        assert abs(np.sqrt(d2[np.arange(300), k]) - 4.5).max() < 1e-3
        assert abs(base[k, 2] - q[:, 2]).max() < 1e-3


def test_the_app_s_own_choice_of_a_bend_needs_no_warning():
    """Nothing chosen but the use, a plain 60 degree bend with all the room it wants: nothing to say."""
    bad = {}
    for use in RT.USES:
        w = N.work(Net("NL", (T("a", ((-6000, 0), (0, 0), (3000, 5196)), use=use),)))
        if w.problems:
            bad[use] = words(w)
    assert not bad


# --------------------------------------------------------------------------------------------------------------------
# a ring
# --------------------------------------------------------------------------------------------------------------------

def ring_net():
    n = Net("NL", (T("r", RING, (200,) * 4, closed=True, use="yard"),))
    r = N.work(n).tracks["r"]
    m = 0.5 * (r.bends[0].b + r.bends[1].a)
    n, p, t = M.branch(n, "r", m, (tuple(r.line.side(m + 100.0, 12.0)),), way=1)
    return n, p, t, m


def test_round_a_ring_forwards_backwards_and_in_by_the_rear():
    n, p, t, m = ring_net()
    w = N.work(n)
    r = w.tracks["r"]
    s = np.arange(0.0, r.length, 0.05)
    q = r.at(s)
    assert np.linalg.norm(q.mid[0] - r.at(r.length).mid) < 1e-6
    assert r.length == pytest.approx(2 * (600 + 500) - 8 * 200 + 2 * math.pi * 200, abs=1e-3)
    for way, metres in ((1, r.length), (-1, r.length), (1, -r.length), (1, 2.5 * r.length)):
        e, left, wrong = w.move(Place("r", 10.0, way), metres)
        assert not left and not wrong and e.track == "r" and e.way == way
        assert e.m == pytest.approx((10.0 + way * metres) % r.length, abs=1e-6)
    a, b = Place(t, w.tracks[t].length - 1.0, -1), Place("r", (m - 50.0) % r.length, -1)
    way = w.route(a, b)
    assert_smooth(way.at, way.length, k_max=1 / 150)
    e, left, wrong = w.move(a, way.length, way.stand())
    assert (e.track, e.way, left, wrong) == ("r", -1, 0.0, []) and e.m == pytest.approx(b.m, abs=1e-6)
    e, left, wrong = w.move(a, way.length, {(p, 0): 0})             # it stands for straight on: driven through, named
    assert e.track == "r" and wrong == [p]
    back, left, wrong = w.move(Place("r", b.m, -1), -way.length, way.stand())
    assert back.track == t and back.m == pytest.approx(a.m, abs=1e-6) and not left and not wrong


def test_a_turnout_over_a_ring_s_seam_lies_on_the_ring():
    n = Net("NL", (T("r", RING, (200,) * 4, (0,) * 4, closed=True, use="yard"),))
    r = N.work(n).tracks["r"]
    for m, way in ((5.0, -1), (r.length - 5.0, 1), (r.length - 300.0, 1)):
        g = N.work(n.put(P("w1", "1:9", "r", m, way, "left"))).gear("w1").ways["main"][3]
        q = g.at(np.linspace(0.0, g.length, 30))[0]
        assert abs(r.line.locate(q[:, 0], q[:, 1])[1]).max() < 1e-3, (m, way)


def test_a_slip_over_a_ring_s_seam_is_driven_all_ways():
    n = Net("NL", (T("r", RING, (200,) * 4, (0,) * 4, closed=True, use="yard"),))
    r = N.work(n).tracks["r"]
    for m in (r.bends[0].b + 3.0, 3.0):                             # 3 m after a bend: the first, and the last = the seam
        q = r.at(m)
        h = math.atan2(q.ahead[1], q.ahead[0]) + math.atan(1 / 9)
        o, d = q.mid[:2], np.array([math.cos(h), math.sin(h)])
        w = N.work(n.put(T("b", (tuple(o - 100 * d), tuple(o + 100 * d)), use="yard"), P("x1", "double slip 1:9", "r", m, other="b")))
        ways = [w.route(Place("r", (m - 60 * d) % r.length, d), Place("b", 100.0 + 60 * d, d)) for d in (1, -1)]
        assert not words(w, "turnout", "overlap") and all(ways), m


def test_a_loop_beside_a_ring_s_seam_joins_the_ring_again():
    """A turnout given at a metre past one round lies where a train comes by after that many metres."""
    n = Net("NL", (T("r", RING, (200,) * 4, (0,) * 4, closed=True, use="yard"),))
    r = N.work(n).tracks["r"]
    n, _p, q, t = M.passing(n, "r", r.length - 60.0, r.length + 150.0, "left")
    w = N.work(n)
    e = w.tracks[t].line.end
    assert abs(float(w.tracks["r"].line.locate(e[0], e[1])[1])) < 1e-3 or words(w, "turnout", "end")
    e, left, _wrong = w.move(Place(t, w.tracks[t].length - 5.0, 1), 25.0, {(q, 0): 1})
    assert e.track == "r" and not left and e.m == pytest.approx(170.0, abs=1.0)


@pytest.mark.parametrize("how", ("by hand", "over the ground"))
def test_a_ring_s_heights_meet_at_its_seam(how):
    n = Net("NL", (T("r", RING, (200,) * 4, closed=True, use="side", heights=((100, 0), (500, 3)) if how == "by hand" else ()),))
    if how != "by hand":
        n = M.fit_heights(n, lambda x, y: 6.0 * np.sin(np.asarray(x) / 60.0) + 4.0 * np.cos(np.asarray(y) / 45.0))
    w = N.work(n)
    r = w.tracks["r"]
    step = abs(float(r.at(0.0).mid[2]) - float(r.at(r.length).mid[2]))
    assert step < 0.01 or words(w, "height")


# --------------------------------------------------------------------------------------------------------------------
# turnouts and slips
# --------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("hand,way", list(itertools.product(("left", "right"), (1, -1))))
def test_a_turnout_in_a_canted_bend(hand, way):
    a = T("a", ((0, 0), (700, 0), (1200, 500)), (600.0,), use="side", heights=((0, 0), (400, 3), (1200, 9)))
    b = N.work(Net("NL", (a,))).tracks["a"].bends[0]
    m = 0.5 * (b.a + b.b) - 20.0 * way
    n = Net("NL", (a,), (P("w1", "1:9", "a", m, way, hand),))
    e = N.work(n)._branch(n.point("w1"), "").end
    n = n.put(T("s", ((e[0] + 150 * math.cos(e[2]), e[1] + 150 * math.sin(e[2])),), start="w1", use="side"))
    w = N.work(n)
    a, s = w.tracks["a"], w.tracks["s"]
    assert abs(float(a.cant(m))) > 50.0
    x = np.arange(0.0, 27.0, 0.5)
    q = s.at(x)
    f = a.at(a.line.locate(q.mid[:, 0], q.mid[:, 1])[0])           # the plane over both rails of the main track beside it
    for rail in (q.left_rail, q.right_rail):
        assert abs(((rail - f.mid) * f.up).sum(1)).max() < 5e-4    # half a millimetre
        assert abs(((rail - f.mid) * f.up).sum(1))[x <= 10.0].max() < 5e-5
    assert np.allclose(np.linalg.norm(q.left_rail - q.right_rail, axis=1), a.apart, atol=1e-9)
    # how far it is off the main track inside the blades: a circle of 1/600 -+ 1/190 against one of 1/600
    k0 = way / 600.0
    k = k0 + (1 if hand == "left" else -1) / RT.POINTS["1:9"].r
    px, py = math.sin(k * 15.0) / k, (1.0 - math.cos(k * 15.0)) / k
    own = 1.0 / k0 - math.copysign(math.hypot(px, py - 1.0 / k0), k0)
    p = s.line.at(15.0)[0]
    assert way * float(a.line.locate(p[0], p[1])[1]) == pytest.approx(own, abs=1e-3)
    assert_smooth(s.at, s.length, k_max=1 / 100)
    st = {("w1", 0): 1}
    at, left, wrong = w.move(Place("a", m - way * 30.0, way), 60.0, st)
    assert at.track == "s" and at.m == pytest.approx(30.0, abs=1e-6) and not left and not wrong


@pytest.mark.parametrize("Ra,Rb,use", ((0, 0, "yard"), (400, 400, "side"), (600, -900, "side"), (-700, 0, "side")))
def test_a_double_slip_driven_all_four_ways_both_directions(Ra, Rb, use):
    n = Net("NL", (T("a", corner_line(Ra, 0.0), (abs(Ra),) if Ra else (), use=use),
                   T("b", corner_line(Rb, math.atan(1 / 9)), (abs(Rb),) if Rb else (), use=use)))
    w = N.work(n)
    ma = float(w.tracks["a"].line.locate(0.0, 0.0)[0])
    w = N.work(n.put(P("x1", "double slip 1:9", "a", ma, other="b")))
    mid = dict(zip("ab", w.nodes["x1"].mid))
    for f, t, way in itertools.product("ab", "ab", (1, -1)):
        a, b = Place(f, mid[f] - 50 * way, way), Place(t, mid[t] + 50 * way, way)
        r = w.route(a, b)
        assert {(d, v) for _s, _x, d, v in r.sets} == {(0, int(f != t)), (1, int(f != t))}
        q = assert_smooth(r.at, r.length, k_max=1 / 100)
        assert np.allclose(np.linalg.norm(q.left_rail - q.right_rail, axis=1), w.tracks["a"].apart, atol=1e-9)
        assert abs(r.length - 100.0) < 0.5
        e, left, wrong = w.move(a, r.length, r.stand())
        assert (e.track, e.way, left, wrong) == (t, way, 0.0, []) and e.m == pytest.approx(b.m, abs=1e-6)
        e, left, wrong = w.move(a, r.length, {("x1", 0): int(f == t), ("x1", 1): int(f == t)})
        assert e.track != t or wrong                                # stood the other way: it goes elsewhere


# --------------------------------------------------------------------------------------------------------------------
# a line from a map's points
# --------------------------------------------------------------------------------------------------------------------

def off(line, p):
    m, o, past = line.locate(p[:, 0], p[:, 1])
    return float(np.hypot(o, past).max())


def test_a_noisy_map_far_from_the_origin():
    line = L.from_corners([(0, 0), (500, 0), (900, 350), (1500, 350)], (400, 350), [(60, 60), (50, 50)])
    r = np.random.default_rng(3)
    s = np.sort(np.r_[0.0, r.uniform(0, line.length, 70), line.length])
    p = np.round(line.at(s)[0] + r.uniform(-0.7, 0.7, (72, 2)), 3)
    f = F.fit(p)
    assert f.ok and len(f.radii) == 2 and off(f.line, p) <= 1.5 + 1e-6 and f.off == pytest.approx(off(f.line, p), abs=1e-3)
    assert [round(x) for x in f.radii] == pytest.approx([400, 350], rel=0.12)
    for more in ((155000.0, 463000.0), (-3e6, 6e6)):
        g = F.fit(p + more)
        assert g.radii == pytest.approx(f.radii, abs=0.5) and np.allclose(np.array(g.points) - more, f.points, atol=0.05)
        w = N.work(Net("NL", (T("a", g.points, g.radii, g.transitions, use="side"),)))
        assert off(w.tracks["a"].line, p + more) <= 1.5 + 1e-3
    twice = F.fit(np.repeat(p, 3, axis=0))
    assert twice.points == f.points and twice.radii == f.radii


def test_points_far_apart_and_tight_tram_bends():
    p = np.array([(0, 0), (5000, 0), (9000, 3000), (15000, 3000)], float)
    f = F.fit(p)
    assert f.ok and off(f.line, p) <= 1.5
    a = np.linspace(0.0, math.pi / 2, 8)
    p = np.r_[[(-60.0, 0.0), (-20.0, 0.0)], np.c_[20 * np.sin(a), 20 - 20 * np.cos(a)], [(20.0, 40.0), (20.0, 90.0)]]
    f = F.fit(p, 0.3, "tram")
    assert f.ok and len(f.radii) == 1 and f.radii[0] == pytest.approx(20.0, abs=1.0)
    for p in ([(0, 0), (100, 0), (0, 0)], [(5, 5)], [(5, 5), (5, 5)], [(0, 0), (1, float("nan"))]):
        with pytest.raises(L.RailError):
            F.fit(p)


@pytest.mark.parametrize("R,count,within,use", ((400, 61, 1.5, "side"), (2000, 61, 1.5, "main"), (20, 120, 1.5, "tram"),
                                               (25, 61, 0.5, "tram"), (300, 61, 1.5, "side"), (50, 61, 0.5, "tram")))
def test_an_exact_circle_is_fitted(R, count, within, use):
    """Points exactly on a circle the use allows: four corners with that radius lie on it to the millimetre."""
    a = np.linspace(0.0, 2 * math.pi, count)
    p = np.c_[R * np.cos(a), R * np.sin(a)]
    f = F.fit(p, within, use)
    assert f.closed and f.ok, (f.off, f.radii)
    assert off(f.line, p) <= within + 1e-6


@pytest.mark.parametrize("p", ([(0,), (1, 2)], 5, None))
def test_points_that_are_none_are_said_in_words(p):
    with pytest.raises(L.RailError):
        F.fit(p)


# --------------------------------------------------------------------------------------------------------------------
# random nets
# --------------------------------------------------------------------------------------------------------------------

SIMPLE = [k for k, v in RT.POINTS.items() if v.shape == "simple"]


def free_end(n, t):
    k = n.track(t)
    return not k.closed and not k.end and not k.start and not any(q.on == t and q.m is None for q in n.points) and \
        not any(t + ".end" in (u.start, u.end) for u in n.tracks)


def random_net(r):
    n = Net(str(r.choice(list(RT.COUNTRIES))), ())
    use = str(r.choice(list(RT.USES)))

    def grow(make):
        nonlocal n
        try:
            new = make()
            new = new[0] if isinstance(new, tuple) else new
            N.work(new)
            n = new
        except L.RailError as e:
            assert len(str(e)) > 10 and "Error" not in str(e)

    for i in range(int(r.integers(1, 4))):
        c, kw = int(r.integers(2, 7)), {}
        p = np.cumsum(r.uniform((60, -160), (320, 160), (c, 2)), 0) + (0, 70 * i)
        if r.random() < 0.15:
            a, R = np.sort(r.uniform(0, 2 * math.pi, int(r.integers(3, 7)))), r.uniform(150, 500)
            p, kw = np.stack([R * np.cos(a), R * np.sin(a)], 1) + p[0], {"closed": True}
        else:
            if r.random() < 0.35:
                m = np.sort(r.uniform(0, 900, int(r.integers(1, 5))))
                kw["heights"] = tuple((float(v), float(z)) for v, z in zip(m, r.uniform(0, 3, len(m))) if v == m[0] or
                                      np.diff(m).min(initial=99.0) > 20.0)
            if r.random() < 0.3:
                kw["radii"] = tuple(map(float, r.choice([0, 80, 200, 500, 1500], c - 2)))
            if r.random() < 0.2:
                kw["transitions"] = tuple([None, 0, 30.0, (10.0, 60.0)][int(x)] for x in r.integers(0, 4, c - 2))
        grow(lambda: n.put(T(f"m{i}", tuple(tuple(map(float, q)) for q in p), use=use, **kw)))
    if not n.tracks:
        n = n.put(T("m0", ((0, 0), (400, 30)), use=use))
    for _ in range(int(r.integers(1, 7))):
        t = n.tracks[int(r.integers(len(n.tracks)))].id
        w = N.work(n)
        ln = w.tracks[t].line
        m, sd, k, way = float(r.uniform(0, ln.length)), float(r.choice([-1, 1])), r.random(), int(r.choice([-1, 1]))
        x, y, h = ln.end

        def ahead(far, side, at=(x, y, h)):
            c, s = math.cos(at[2]), math.sin(at[2])
            return (float(at[0] + far * c - side * s), float(at[1] + far * s + side * c))
        if k < 0.35:
            q = [tuple(map(float, ln.side(np.clip(m + way * d, 0, ln.length), sd * o))) for d, o in ((90, 10), (200, 25))]
            row = str(r.choice(SIMPLE)) if r.random() < 0.5 else ""
            grow(lambda: M.branch(n, t, m, q[:int(r.integers(1, 3))], row=row))
        elif k < 0.45 and not n.track(t).closed:                    # (over a ring's seam: a test of its own)
            grow(lambda: M.passing(n, t, m, m + float(r.uniform(100, 300)), "left" if sd > 0 else "right"))
        elif k < 0.55:
            grow(lambda: n.put(T(n.free_id("t"), beside=(t, sd * 4.5), use=use)))
        elif k < 0.65:
            for u in n.tracks:
                hit = L.cross(ln, w.tracks[u.id].line) if u.id != t else []
                if hit:
                    row = str(r.choice(["diamond", "double slip 1:9", "single slip 1:9"]))
                    grow(lambda: n.put(P(n.free_id("x"), row, t, float(hit[0][0]), other=u.id)))
                    break
        elif k < 0.75:
            a, i = n.free_id("w"), n.free_id("t")
            q = [tuple(map(float, ln.side(min(m + 100, ln.length + 100), v))) for v in (14.0, -14.0)]
            grow(lambda: n.put(P(a, "three-way", t, m), T(i, (q[0],), start=a + ":left", use=use),
                               T(i + "b", (q[1],), start=a + ":right", use=use)))
        elif k < 0.83 and free_end(n, t):
            a, i = n.free_id("w"), n.free_id("t")
            grow(lambda: n.put(P(a, "wye 1:9", t), T(i, (ahead(100, 9),), start=a + ":left", use=use),
                               T(i + "b", (ahead(100, -9),), start=a + ":right", use=use)))
        elif k < 0.9 and free_end(n, t):
            grow(lambda: n.put(T(n.free_id("t"), (ahead(100, 20 * sd),), start=t + ".end", use=use)))
        else:
            a, i, c = n.free_id("d"), n.free_id("t"), ahead(60, 0)
            grow(lambda: n.put(P(a, str(r.choice(["turntable", "traverser"])), at=(*c, h)), *(
                T(f"{i}_{j}", ((c[0] + 70 * math.cos(v), c[1] + 70 * math.sin(v)),), start=a, use=use)
                for j, v in enumerate(map(float, r.uniform(0, 6.28, 3))))))
    return n


def check_net(seed):
    r = np.random.default_rng(seed)
    n = random_net(r)
    text = N.to_text(n)
    assert N.from_text(text) == n and N.to_text(N.from_text(text)) == text
    w = N.work(n)
    said = any(p.kind in ("turnout", "overlap", "height", "cant") for p in w.problems)
    for p in w.problems:
        assert all(map(math.isfinite, (p.m, p.x, p.y, p.value, p.limit))) and "nan" not in p.words, p
    for i in w.nodes:
        for f in w.gear(i).sleepers:
            assert all(math.isfinite(v) for v in vars(f).values() if isinstance(v, float))
    for t in w.tracks.values():
        q = t.at(np.linspace(-20.0, t.length + 20.0, 100))
        assert all(np.isfinite(v).all() for v in vars(q).values()), t.id
        s = np.unique(np.concatenate([t.rise[0], t.cant_at[0], t.line.s]))
        s = s[(s > 1e-5) & (s < t.length - 1e-5)]
        if len(s):
            assert (jumps(t.at, s).max(1) < SMOOTH).all(), (t.id, jumps(t.at, s).max(1))
    ids = [i for i in w.tracks if "/" not in i]

    def place(ways):
        i = str(r.choice(ids))
        return Place(i, float(r.uniform(0, w.tracks[i].length)), int(r.choice(ways)))
    for _ in range(5):
        a, b = place((-1, 1)), place((-1, 0, 1))
        way = w.route(a, b, turn_back=(None, 60.0)[int(r.integers(2))])
        if way is not None and way.length > 1.0:
            skip = [*way.turns, *(v[0] for v in way.stops)]
            s = np.array([v for v in [0.0, *way.starts[1:-1], way.length] if not any(abs(v - u) < 1e-6 for u in skip)])
            if len(s) and not said:
                assert (jumps(way.at, s).max(1) < SMOOTH).all(), (a, b, jumps(way.at, s).max(1))
            need = {}
            for _s, i, d, v in way.sets:
                need.setdefault((i, d), set()).add(v)
            if not skip and all(len(v) == 1 for v in need.values()):
                e, left, wrong = w.move(a, way.length, {**w.stands(), **way.stand()})
                assert (e.track, left, wrong) == (b.track, 0.0, []) and abs(e.m - b.m) < 1e-6 and b.way in (0, e.way)
            s = np.concatenate([r.uniform(-60, way.length + 60, 4), np.linspace(-100, way.length + 100, 30)])
            every, again = way.at(s), w.route(a, b, turn_back=None if not way.turns else 60.0)
            for i in range(3):                                     # one metre alone: the same to the last bit
                if again is not None and again.length == way.length:
                    alone = again.at(s[i])
                    assert all((getattr(alone, f)[0] == getattr(every, f)[i]).all() for f in vars(every)), (a, b, s[i])
        stand = {k: int(r.integers(0, 2)) for k in w.stands()}
        d = float(r.uniform(-900, 900))
        c, left, wrong = w.move(a, d, stand)
        half, l1, _ = w.move(a, 0.5 * d, stand)
        if not l1:
            two, _l, _w = w.move(half, 0.5 * d, stand)
            assert (two.track, two.way) == (c.track, c.way) and abs(two.m - c.m) < 1e-5
        if not left and not wrong and not said:
            back, left, wrong = w.move(c, -d, stand)
            u, v = (w.tracks[i.track].at(i.m).mid for i in (a, back))
            assert back.way == a.way and not left and np.linalg.norm(u - v) < 1e-4, (a, d, c)
            # (the first 6 m of a three-way's right branch lie on the main track: there the same place has two names)
            assert back.track != a.track or not wrong and abs(back.m - a.m) < 1e-5, (a, d, c)


@pytest.mark.parametrize("part", range(4))
def test_random_nets(part):
    """72 here; seeds 0 … 1,001 were run once by hand."""
    for seed in range(18 * part, 18 * part + 18):
        try:
            check_net(seed)
        except Exception as e:
            raise AssertionError(f"net {seed}: {type(e).__name__}: {e}") from e


# --------------------------------------------------------------------------------------------------------------------
# what is said, and what is not
# --------------------------------------------------------------------------------------------------------------------

def test_said_with_the_right_place_and_number():
    w = N.work(Net("NL", (T("a", ((0, 0), (1000, 0)), use="side", heights=((0, 0), (400, 0), (600, 6), (1000, 6))),
                          T("b", ((500, -100), (500, 100)), use="side"), T("c", ((0, 40), (1000, 42)), use="side"))))
    by = {p.kind: p for p in w.problems}
    assert set(by) == {"slope", "under", "cross"}
    assert by["slope"].value == pytest.approx(30.0, rel=1e-3) and 400 < by["slope"].m < 600
    assert by["under"].value == pytest.approx(3.0, abs=0.2) and (by["under"].x, by["under"].y) == pytest.approx((500, 0), abs=2.5)
    assert (by["cross"].x, by["cross"].y) == pytest.approx((500, 41), abs=0.1)
    w = N.work(Net("NL", (T("a", ((0, 0), (1000, 0), (1000, 1000)), (250,), use="side", speed=40),)))
    p, = w.problems
    assert p.kind == "bend" and p.value == pytest.approx(250) and p.limit == 300
    assert abs(float(w.tracks["a"].line.k(p.m))) == pytest.approx(1 / 250)          # there the radius IS 250 m
    n = Net("NL", (T("a", ((0, 0), (900, 0)), use="yard"), T("b", ((0, 3.2), (900, 3.2)), use="yard")))
    p, = N.work(n).problems
    assert p.kind == "close" and p.value == pytest.approx(3.2) and "3.20 m" in p.words


@pytest.mark.parametrize("apart", (1.8, 3.0))
def test_a_loop_too_near_its_main_track_is_said(apart):
    """300 m of loop 1.8 or 3.0 m beside the main track: two trains need 3.5 m (two plain tracks like that are told)."""
    n, _p, _q, t = M.passing(Net("NL", (T("a", ((0, 0), (900, 0)), use="yard"),)), "a", 100.0, 500.0, "left", apart=apart)
    w = N.work(n)
    assert w.tracks[t].at(200.0).mid[1] == pytest.approx(apart, abs=1e-6)
    assert words(w, "close")


def test_yards_crossovers_and_scissors_say_nothing():
    for use, side in itertools.product(("main", "side", "yard", "port", "industry", "tram"), ("left", "right")):
        n = Net("NL", (T("a", ((0, 0), (900, 0)), use=use),))
        assert not N.work(M.yard(n, "a", 60.0, 6, 250.0, side)[0]).problems, use
        n = n.put(T("b", beside=("a", 5.0 if side == "left" else -5.0), use=use))
        assert not N.work(M.crossover(n, "a", "b", 100.0)[0]).problems, use
        assert not N.work(M.scissors(n, "a", "b", 200.0)[0]).problems, use


def test_a_turntable_s_tracks_at_two_heights_are_said():
    n = Net("NL", (T("a", ((0, 0), (200, 0)), end="d1", use="yard"), T("b", ((430, 0),), start="d1", use="yard", heights=((0, 2.0),))),
            (P("d1", "turntable", at=(215, 0, 0)),))
    w = N.work(n)
    r = w.route(Place("a", 10, 1), Place("b", 30, 0))
    dz = abs(np.diff(r.at(np.arange(0.0, r.length, 0.05)).mid[:, 2])).max()
    assert dz < 0.01 or words(w, "height")


def test_a_crossing_that_is_not_there_can_still_be_drawn_round():
    """Said as a problem, not blocked: whoever draws the net asks ``gear`` for every turnout it holds."""
    n = Net("NL", (T("a", ((0, 0), (300, 0)), use="yard"), T("b", ((0, 50), (300, 50)), use="yard")),
            (P("x1", "diamond", "a", 100.0, other="b"),))
    w = N.work(n)
    assert words(w, "cross")
    try:
        w.gear("x1")
    except L.RailError as e:
        assert "There is no turnout" not in str(e)                  # there is one: it has no place


def test_a_place_past_a_track_s_end_is_no_way():
    w = N.work(Net("NL", (T("a", ((0, 0), (500, 0)), use="side"),)))
    try:
        r = w.route(Place("a", 0.0, 1), Place("a", 9999.0))
    except L.RailError:
        return
    assert r is None or r.length <= 500.0 + 1e-6


# --------------------------------------------------------------------------------------------------------------------
# heights
# --------------------------------------------------------------------------------------------------------------------

def test_a_slope_is_rounded_with_its_radius():
    w = N.work(Net("NL", (T("a", ((0, 0), (1000, 0)), use="side", heights=((0, 0), (500, 5), (1000, 0))),))).tracks["a"]
    s = np.arange(400.0, 600.0, 0.5)
    z = w.at(s).mid[:, 2]
    R = RT.USES["side"].r_height
    bend = np.gradient(np.gradient(z, 0.5), 0.5)[2:-2]
    assert bend.min() == pytest.approx(-1.0 / R, rel=0.02) and bend.max() < 1e-6
    assert 5.0 - z.max() == pytest.approx((0.01 * R) ** 2 / (2 * R), rel=0.02)   # the rounding's middle under the corner
    assert np.allclose(w.at(s).slope, np.gradient(z, 0.5), atol=1e-4)


def test_heights_over_rough_ground_need_no_warning():
    """The app's own heights: nowhere steeper or rounded shorter than the use takes."""
    bad = {}
    for use, seed in itertools.product(("main", "side", "tram"), range(3)):
        r = np.random.default_rng(seed)
        a, b, f = r.uniform(2, 5), r.uniform(1, 4), r.uniform(25, 60, 2)
        n = Net("NL", (T("a", ((-250, -20), (0, 30), (250, 10)), use=use),))
        before = {p.kind for p in N.work(n).problems}
        n = M.fit_heights(n, lambda x, y: a * np.sin(np.asarray(x) / f[0]) + b * np.cos(np.asarray(x) / f[1] + np.asarray(y) / 40))
        new = [p.words for p in N.work(n).problems if p.kind not in before]
        if new:
            bad[use, seed] = len(new), new[0]
    assert not bad


def test_two_heights_at_one_metre():
    n = Net("NL", (T("a", ((0, 0), (500, 0)), use="side", heights=((0, 0), (100, 0), (100, 1), (300, 1))),))
    with np.errstate(all="ignore"):
        try:
            z = N.work(n).tracks["a"].at([50.0, 99.0, 101.0, 200.0]).mid[:, 2]
        except L.RailError:
            return
    assert np.isfinite(z).all()


# --------------------------------------------------------------------------------------------------------------------
# the text
# --------------------------------------------------------------------------------------------------------------------

GOOD = {"format": 1, "country": "NL", "tracks": [{"id": "a", "points": [[0, 0], [300, 0], [600, 120]], "use": "side"},
        {"id": "b", "points": [[0, 50], [300, 50]]}], "points": [{"id": "w1", "row": "1:9", "on": "a", "m": 60.0}]}

ODD = (None, True, 5, -3, 0.5, "", "x", "80", [], [5], ["a"], [[]], [[1, 2, 3]], {}, {"a": 1}, 10 ** 400, 1e9,
       "w1:up", [None], [[0, "1"], [5, 2]])


def use_text(text):
    n = N.from_text(text)
    w = N.work(n)
    for i in w.nodes:
        w.gear(i)
    for t in w.tracks.values():
        t.at(np.linspace(0.0, t.length, 5))
    w.move(Place(n.tracks[0].id, 0.0), 50.0) if n.tracks else None
    assert N.from_text(N.to_text(n)) == n


def test_settings_broken_in_many_ways_are_said_in_words():
    fields = ("id", "points", "radii", "transitions", "cants", "use", "type", "speed", "start", "end", "closed", "beside",
              "heights", "follow", "name"), ("id", "row", "on", "m", "way", "hand", "other", "set", "at", "name")
    bad = {}
    for part, names in zip(("tracks", "points"), fields):
        for f, v in itertools.product(names, ODD):
            d = json.loads(json.dumps(GOOD))
            d[part][0][f] = v
            try:
                with np.errstate(all="ignore"):
                    use_text(json.dumps(d))
            except L.RailError as e:
                assert str(e).strip()
            except Exception as e:                                  # noqa: BLE001 (that is what is looked for)
                bad.setdefault(f"{part}.{f}: {type(e).__name__}", []).append(str(v)[:12])
    assert not bad


@pytest.mark.parametrize("text", ("", "5", "null", "[]", "{}", '{"format":1}', '{"format":99,"tracks":[],"points":[]}', None,
                                  json.dumps(GOOD)[:-20], json.dumps(GOOD).replace("300", "NaN"), "[" * 100000))
def test_a_damaged_text_is_said_in_words(text):
    with pytest.raises(L.RailError):
        N.from_text(text)


@pytest.mark.parametrize("points", ([], [(50.0, float("nan"))]))
def test_a_branch_to_nowhere_is_said_in_words(points):
    with pytest.raises(L.RailError):
        M.branch(Net("NL", (T("a", ((0, 0), (500, 0)), use="side"),)), "a", 50.0, points)


# --------------------------------------------------------------------------------------------------------------------
# in the ground
# --------------------------------------------------------------------------------------------------------------------

def opened(t):
    """How far the ground lies from the same project saved and opened."""
    f = TR.Terrain.from_data(*t.to_data())
    return max(float(abs(t.h - f.h).max()), float(abs(t.shares - f.shares).max()))


def test_changed_undone_saved_and_taken_out_bit_for_bit():
    r = np.random.default_rng(7)
    for seed in range(5):
        t = TR.Terrain.new(256, 256)
        t.hills(5.0, 70.0, seed, 0.0)
        h, sh = t.h.copy(), t.shares.copy()
        n = Net("NL", (T("a", tuple(tuple(map(float, q)) for q in np.c_[np.linspace(-190, 190, 4), r.uniform(-70, 70, 4)]),
                         use="industry"),))                        # (runs off the terrain at both ends)
        n = M.fit_heights(M.branch(n, "a", 150.0, (tuple(N.work(n).tracks["a"].line.side(260.0, 14.0)),))[0], t.height)
        B.put(t, n)
        first = t.h.copy(), t.shares.copy()
        assert opened(t) == 0.0 and (t.h != h).any()
        w = N.work(n)
        for tr in w.tracks.values():
            q = tr.at(np.linspace(0, tr.length, 60)).mid
            q = q[(abs(q[:, :2]) < 126).all(1)]
            assert not t.keep(q[:, 0], q[:, 1]).any()
            assert np.all(q[:, 2] - t.height(q[:, 0], q[:, 1]) > 0.0)                # the rails lie on it, not in it
        other = M.edit(n, "a", points=tuple((x, y + 15.0) for x, y in n.track("a").points))
        B.put(t, other)
        assert opened(t) == 0.0
        B.put(t, n)
        assert (t.h == first[0]).all() and (t.shares == first[1]).all()
        B.take_out(t)
        assert (t.h == h).all() and (t.shares == sh).all()
    B.put(t, Net("NL", (T("a", ((500, 500), (900, 500)), use="side"),)))             # all of it off the terrain
    assert (t.h == h).all() and opened(t) == 0.0


def test_a_ridge_raised_beside_a_dam_is_the_same_after_opening():
    """The banks' reach shrinks when the ground beside them comes up: what lay beyond must be worked out again too."""
    t = TR.Terrain.new(128, 128)
    B.put(t, Net("NL", (T("a", ((-10, 0), (10, 0)), use="side", heights=((0, 8.0),)),)))
    for x, y in itertools.product(range(-14, 15, 2), (7.0, -7.0)):
        t.dab("raise", float(x), y, 3.0, 9.0)
    assert opened(t) == 0.0


def steepest(t, x, y):
    return float(abs(np.diff(t.height(x, y))).max() / np.hypot(np.diff(x), np.diff(y)).max())


def test_a_dam_and_a_cutting_have_banks_and_no_walls():
    for z in (6.0, -6.0):
        t = TR.Terrain.new(128, 128)
        B.put(t, Net("NL", (T("a", ((-50, 0), (50, 0)), use="side", heights=((0, z),)),)))
        o = np.arange(3.0, 40.0, 0.5)
        for s in (1, -1):
            assert steepest(t, o * 0.0, s * o) < 1.0                # 1 : 1.5 = 0.67, and the ballast's own side
        x = np.arange(50.6, 63.0, 0.5)
        assert steepest(t, x, x * 0.0) < 1.0


@pytest.mark.parametrize("track,ground", ((8.0, 0.0), (0.0, 8.0)))
def test_no_wall_where_the_ground_changes_ahead_of_a_track_s_end(track, ground):
    """A track ends 2 m before the ground drops (or rises) 8 m: a bank of 1 : 1.5, as beside the track."""
    t = TR.Terrain.new(128, 128)
    X, _Y = t.grid(t.whole())
    t.base[:] = np.where(X < 20.0, track, ground).astype(np.float32)
    t.refresh_all()
    B.put(t, Net("NL", (T("a", ((-60, 0), (18, 0)), use="side", heights=((0, track + 0.9),)),)))
    # from the edge on; of the edge itself (one cell wide, 8 m high) only what lies between the two banks may stay: ground
    # that is higher than a dam's bank and lower than a cutting's is the user's
    x = np.arange(20.1, 45.0, 0.5)
    assert steepest(t, x, x * 0.0) < 1.0
    assert abs(float(t.height(20.0, 0.0)) - float(t.height(19.5, 0.0))) < 2 * 2.0 / 1.5
    side = np.arange(5.1, 45.0, 0.5)                                # and the same beside the track
    t2 = TR.Terrain.new(128, 128)
    _X, Y = t2.grid(t2.whole())
    t2.base[:] = np.where(Y < 5.0, track, ground).astype(np.float32)
    t2.refresh_all()
    B.put(t2, Net("NL", (T("a", ((-60, 0), (60, 0)), use="side", heights=((0, track + 0.9),)),)))
    assert steepest(t2, side * 0.0, side) < 1.0


@pytest.mark.parametrize("open_", (((1, 2),), 5, (("a", 0, 1, 2),), (("a", "x", 1),)))
def test_open_stretches_that_are_none_are_said_in_words(open_):
    with pytest.raises((TR.TerrainError, L.RailError)):
        B.put(TR.Terrain.new(64, 64), Net("NL", (T("a", ((-20, 0), (20, 0)), use="side"),)), open=open_)


# --------------------------------------------------------------------------------------------------------------------
# speed
# --------------------------------------------------------------------------------------------------------------------

def test_large_nets_are_worked_out_quickly():
    """100 km with 499 bends: 0.06 s here; a yard of 40 tracks: 0.4 s; the bed of 4 km in a terrain of 2 x 2 km: 0.1 s."""
    far = Net("NL", (T("a", tuple((i * 200.0, 60.0 * math.sin(i * 1.3)) for i in range(501)), use="side"),))
    assert steady.scaled(*steady.best(lambda: N.work(far), 3)) < 0.6
    yard = M.yard(Net("NL", (T("a", ((0, 0), (3000, 0)), use="yard"),)), "a", 60.0, 40, 800.0)[0]
    assert steady.scaled(*steady.best(lambda: N.work(yard), 2)) < 2.0
