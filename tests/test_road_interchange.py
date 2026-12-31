"""Task 0629e: the motorway, bridges and interchanges without Blender (core/road_course.py, road_decks.py, road_interchange.py
and what roads.py / road_junctions.py know of them): the shapes in numbers, heights on decks and slip roads, the ground
under and beside them, roads on their ends, a motorway cut and put together again, refusals that change nothing, saving.

    ~/venv/bin/python -m pytest -q tests/test_road_interchange.py
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from fresing_render.core import path_c2 as C
from fresing_render.core import road_course as K
from fresing_render.core import road_decks as D
from fresing_render.core import road_interchange as I
from fresing_render.core import road_junctions as J
from fresing_render.core import roads as R
from fresing_render.core import terrain as T

BOTH = [(f, d) for f in I.SHAPES for d in R.DRIVES]


def site(w=640, d=640, step=2.0, hills=2.0):
    t = T.Terrain.new(w, d, step)
    if hills:
        t.hills(hills, 200.0)
    return t


def same(t, h, was) -> bool:
    return np.array_equal(t.h, h) and {k: v for k, v in R.state(t).items()} == was


# ---- lines ---------------------------------------------------------------------------------------------------------

def test_a_course_is_exact():
    """A quarter bend with easing ends where Fresnel's integrals say, its tightest radius is the asked one; ``shift`` lands
    exactly beside its start, in the same direction; ``back`` of a course drawn from its end lies on it."""
    ln = K.Course(K.data(K.bend(0.5 * math.pi, 80.0, 40.0), 0.0, 0.0, 1.0, 0.0, 1.0))
    s = np.linspace(0, ln.length, 200001)
    c, t, k = ln.at(s)
    a = np.concatenate([[0.0], np.cumsum(0.5 * (k[1:] + k[:-1]) * np.diff(s))])
    x = np.concatenate([[0.0], np.cumsum(0.5 * (np.cos(a)[1:] + np.cos(a)[:-1]) * np.diff(s))])
    assert abs(x[-1] - c[-1, 0]) < 1e-5 and abs(t[-1, 1] - 1.0) < 1e-6
    assert abs(1.0 / np.abs(k).max() - 80.0) < 1e-6
    ln = K.Course(K.data(K.shift(3.5, 90.0), 0.0, 0.0, 1.0, 0.0, 1.0))
    c, t, _k = ln.at(np.array([ln.length]))
    assert abs(c[0, 1] - 3.5) < 1e-3 and abs(t[0, 1]) < 1e-6


@pytest.mark.parametrize("form", I.SHAPES)
@pytest.mark.parametrize("speed", I.SPEEDS)
def test_shapes_in_numbers(form, speed):
    """No slip road is steeper than 6 % or tighter than its loop (75 m), every road below has 5.5 m free, no two pavements
    lie on each other at other heights, and it is as large as said."""
    iv = I.Interchange(form=form, speed=speed, up=D.UP)
    lay = iv.layout()
    for s in lay.mains + lay.slips:
        assert np.abs(np.gradient(s.h, s.s)).max() <= I.GRADE_MAX + 1e-3, s.name
        if s.kind != "ring" and s.name not in lay.short:     # (a large roundabout and its mouths)
            assert np.abs(s.k).max() <= 1.0 / (I.R_LOOP - 0.1), s.name
    for i, s in enumerate(lay.strips):
        q = np.arange(s.span[0] + 0.5, s.span[1], 2.0)
        for f in (-0.98, 0.0, 0.98):
            P = s.place(q, f * np.where(f >= 0, s.of("left", q), s.of("right", q)))
            for r in lay.strips:
                if r is s:
                    continue
                n, sc, o, a = r.locate(P[:, 0], P[:, 1], r.wide)
                on = (np.abs(o) < r.edge(sc, o) - 0.1) & (a <= 1e-6)
                gap = np.abs(r.of("h", sc) - s.of("h", q[n]))[on]
                assert ((gap < 0.02) | (gap >= D.HEAD + D.DECK)).all(), (s.name, r.name)
    b = lay.box
    assert max(b[2] - b[0], b[3] - b[1]) < (2600 if form in ("stack", "turbine", "flyovers") else 1900)


def steepest(iv) -> list:
    """[(road, its steepest grade as it lies, what its kind allows)], the plane's own slope counted."""
    out = []
    for s in iv.layout().mains + iv.layout().slips:
        z = iv.plane(s.xy[:, 0], s.xy[:, 1]) + s.h
        out.append((s.name, float(np.abs(np.diff(z) / np.diff(s.s)).max()), I.grade_max(s)))
    return out


@pytest.mark.parametrize("form", I.SHAPES)
@pytest.mark.parametrize("up", (D.UP, 9.0))
def test_grades_count_the_grounds_own_slope(form, up):
    """0976/h: a road climbs its own way and with the plane; the two together stay within its kind, whichever way the ground
    slopes, and a slope every road carries is kept as it is. (Before: 7.0 % on the side road, 6.4 % on the loop.)"""
    for drive in R.DRIVES:
        for deg in range(0, 360, 30):
            a = math.radians(deg)
            iv = I.Interchange(form=form, up=up, drive=drive, turn=20.0, gx=0.02 * math.cos(a), gy=0.02 * math.sin(a))
            iv.check()
            for name, got, most in steepest(iv):
                assert got <= most + 1e-9, (form, up, drive, deg, name, got)
    if form not in ("diamond", "trumpet", "cloverleaf", "service"):
        return
    a = math.radians(20.0)                                   # along the motorway the whole slope stays
    iv = I.Interchange(form=form, turn=20.0, gx=0.02 * math.cos(a), gy=0.02 * math.sin(a))
    iv.check()
    assert math.hypot(iv.gx - 0.02 * math.cos(a), iv.gy - 0.02 * math.sin(a)) < 2e-6


@pytest.mark.parametrize("form", I.SHAPES)
def test_put_down_on_a_slope(form):
    """On ground that falls 4 % across the motorway: laid as flat as its roads need, read back from the ground itself."""
    b = I.needs(form)
    t = T.Terrain.new(*(64.0 * math.ceil((b[k + 2] - b[k] + 200.0) / 64.0) for k in (0, 1)), 2.0)
    _X, Y = np.meshgrid(*(t.rect[k] + t.step * np.arange(n) for k, n in ((0, t.h.shape[1]), (1, t.h.shape[0]))))
    t.base[:] = 0.04 * Y
    t.refresh_all()
    iv = I.add(t, form, (-0.5 * (b[0] + b[2]), -0.5 * (b[1] + b[3])))
    assert iv.gy > (0.005 if iv.layout().steep() < 0.05 else 0.0)            # (a tall one has less to give)
    for name, got, most in steepest(iv):
        assert got <= most + 1e-9, (name, got)
    for s in iv.layout().mains + iv.layout().slips:
        q = np.arange(s.span[0] + 5.0, s.span[1] - 5.0, 10.0)
        P = s.place(q, 0.0)
        z = np.array([t.height(*p) for p in P])
        near = [np.hypot(*(P - c).T) < iv.layout().rr + 40.0 for c in iv.layout().rings]
        ok = s.of("right", q) >= 0                           # (a fork starts beside its own line)
        for a, b_, *_e in s.decks:                           # (a 2 m grid: not at the very end of a bridge)
            ok &= (q < a - 3.0) | (q > b_ + 3.0)
        ok &= ~np.logical_or.reduce(near + [np.zeros(len(q), bool)])
        assert np.abs(z - iv.plane(P[:, 0], P[:, 1]) - s.of("h", q))[ok].max() < 0.1, s.name


@pytest.mark.parametrize("form,drive", BOTH)
def test_the_ground_carries_every_road(form, drive):
    """Under every pavement that is not on a bridge the ground lies on the road; under a bridge it stays 1.2 m under the
    deck and more; the ground has no step but at the bridges' ends (a 1 m grid, tilted)."""
    iv = I.Interchange(form=form, drive=drive, turn=33.0, z=4.0, gx=0.01, gy=-0.015, speed=80)
    iv.check()
    lay = iv.layout()
    ground = lambda P: iv.shape(P[:, 0], P[:, 1], np.full(len(P), 2.0))      # noqa: E731
    for s in lay.mains + lay.slips:
        q = np.arange(s.span[0] + 0.5, s.span[1] - 0.5, 1.7)
        for f in (-0.9, 0.0, 0.9):
            o = f * np.where(f >= 0, s.of("left", q), s.of("right", q))
            P = s.place(q, o)
            z = iv.plane(P[:, 0], P[:, 1]) + s.of("h", q)
            g = ground(P)
            deck = s.on_deck(q)
            on = (o <= s.of("left", q)) & (-o <= s.of("right", q))        # (a fork starts beside its own line)
            ring = np.zeros(len(q), bool)
            isle = np.zeros(len(q), bool)                    # (a roundabout's island is a mound)
            for c in lay.rings:
                d = np.hypot(P[:, 0] - c[0], P[:, 1] - c[1])
                ring |= d < I.RR + 30.0
                isle |= d < I.RR - I.RING + 0.5
            deck &= on & s.on_deck(q - 1e-6) & s.on_deck(q + 1e-6)    # (exactly at a bridge's end the last digit decides: both are right)
            far = ~deck & ~ring & on & ~s.on_deck(q)
            ring &= ~isle
            assert np.abs(g - z)[far].max() < 0.03, s.name
            if deck.any():
                assert (z - g)[deck].min() > D.DECK - 0.02, s.name
            if ring.any():
                assert np.abs(g - z)[ring & ~deck].max() < 0.25, s.name


@pytest.mark.parametrize("form,drive", BOTH)
def test_the_mesh_is_whole(form, drive):
    """Finite, faces of the road looking up, bridges above the road below, every look known."""
    iv = I.Interchange(form=form, drive=drive, z=1.0, speed=80, country="GB" if drive == "left" else "NL")
    iv.check()
    m = D.drawn(None, iv)
    co, F = m["co"], m["faces"]
    assert np.isfinite(co).all() and F.min() >= 0 and F.max() < len(co) and len(m["wear"]) == len(co)
    assert m["mat"].max() <= D.MAT_CONCRETE
    n = np.cross(co[F[:, 2]] - co[F[:, 0]], co[F[:, 3]] - co[F[:, 1]])
    flat = np.isin(m["mat"], (R.MAT_ASPHALT, D.MAT_WHITE))
    size = np.linalg.norm(n, axis=1)
    assert (n[flat & (size > 1e-6), 2] > 0).all()
    assert (size > 1e-9).mean() > 0.995


# ---- on a terrain --------------------------------------------------------------------------------------------------

def test_a_road_over_a_motorway_is_a_bridge():
    """Drawn over it: a deck ``UP`` over the motorway, level; the ground under it is the motorway's; its approaches carry it;
    the motorway's own ground is as it was."""
    t = site()
    R.add(t, R.new("motorway", [(-310, 0), (310, 20)], id="A1"), cross=True)
    h = t.h.copy()
    R.add(t, R.new("road", [(0, -310), (10, 310)], id="Lane"), cross=True)
    r, m = t.stamp("Lane"), t.stamp("A1")
    assert r.over == ("A1",) and len(r.decks) == 1 and not J.junctions(t)
    a, b, z = r.decks[0]
    mid = r.line().at(np.array([0.5 * (a + b)]))[0]
    s, _o, _a, _n = m.locate(mid[:, 0], mid[:, 1])
    below = float(m.z_centre(s)[0])
    assert z >= below + D.UP - 0.02 and np.allclose(r.z_centre(np.linspace(a, b, 9)), z, atol=0.03)
    under = t.height(mid[:, 0], mid[:, 1])[0]
    assert abs(under - below) < 0.15
    q = np.linspace(20.0, a - 1.0, 50)
    P = r.line().at(q)[0]
    assert np.abs(t.height_fine(P[:, 0], P[:, 1]) - r.z_centre(q)).max() < 0.03
    s = np.linspace(30.0, m.line().length - 30.0, 200)
    P = m.line().at(s)[0]
    ny, nx = t.shape
    g = T.Terrain._bilinear(t, h, P[:, 0], P[:, 1])
    assert np.abs(g - t.height(P[:, 0], P[:, 1])).max() < 0.02
    assert not any("cross" in w or "runs on top" in w for w in R.problems(t, r) + R.problems(t, m))
    assert D.drawn(t, r)["co"][:, 2].max() > z + 1.0                          # (railings)


def test_the_motorway_moved_takes_its_bridges_along():
    t = site()
    R.add(t, R.new("motorway", [(-310, 0), (310, 0)], id="A1"), cross=True)
    R.add(t, R.new("road", [(0, -310), (0, 310)], id="Lane"), cross=True)
    was = t.stamp("Lane").decks[0]
    R.move(t, "A1", refit=True, points=((-310, 60), (310, 60)))
    now = t.stamp("Lane").decks[0]
    assert abs((now[0] - was[0]) - 60) < 1.0
    R.remove(t, "A1")
    assert t.stamp("Lane").over == () and t.stamp("Lane").decks == ()


def test_what_a_motorway_refuses():
    """A road ending on it, a bridge without room, a sharp angle: in words, nothing changed."""
    t = site()
    R.add(t, R.new("motorway", [(-310, 0), (310, 0)], id="A1"), cross=True)
    h, was = t.h.copy(), R.state(t)
    for road, word in ((R.new("road", [(0, 200), (0, 5)], id="x", joins=("", "A1")), "motorway"),
                       (R.new("road", [(0, -25), (0, 30)], id="x"), "bridge"),
                       (R.new("road", [(-300, -30), (300, 40)], id="x"), "angle")):
        with pytest.raises(T.TerrainError, match=word):
            R.add(t, road, cross=True)
        assert same(t, h, was)


def test_bridge_and_crossing_and_back():
    t = site()
    R.add(t, R.new("road", [(-300, 0), (300, 10)], id="Low"), cross=True)
    R.add(t, R.new("street", [(0, -300), (20, 300)], id="High"), cross=True)
    h, was = t.h.copy(), R.state(t)
    j = J.junctions(t)[0]
    assert J.to_bridge(t, j.id) == ("High", "Low")
    assert t.stamp("High").over == ("Low",) and not J.junctions(t)
    J.swap_bridge(t, "High", "Low")
    assert t.stamp("Low").over == ("High",) and t.stamp("High").decks == ()
    J.to_crossing(t, "Low", "High")
    assert np.abs(t.h - h).max() < 1e-4 and set(R.state(t)) == set(was)
    with pytest.raises(T.TerrainError, match="no bridge"):
        J.swap_bridge(t, "High", "Low")


def big(step=2.0, hills=3.0, w=1800, d=900):
    return site(w, d, step, hills)


def test_an_interchange_in_a_motorway_and_out_again():
    """Put on a motorway it stands in its line, the motorway goes on from both ends (two roads); moved, they follow; taken
    away the motorway is one road again and the ground as it was."""
    t = big()
    R.add(t, R.new("motorway", [(-880, 0), (0, 0), (880, 0)], id="A1"), cross=True)
    h = t.h.copy()
    iv = I.add(t, "diamond", (10, 4), speed=80, turn=170.0)
    assert abs(iv.at[1]) < 1e-6 and iv.turn % 180 < 1e-6
    a = [r for r in R.roads(t)]
    assert [r.kind for r in a] == ["motorway"] * 2 and all(iv.id in r.joins for r in a)
    lay = iv.layout()
    for r in a:                                              # the seam: same place, same height, same direction
        k = r.joins.index(iv.id)
        s = np.array([0.0 if k == 0 else r.line().length])
        p, tg, _k = r.line().at(s)
        port = min(lay.ports, key=lambda q: math.dist(q.at, p[0]))
        assert math.dist(port.at, p[0]) < 1e-3
        assert abs(abs(float(tg[0] @ np.array(port.out))) - 1.0) < 1e-6
        assert abs(float(r.z_centre(s)[0]) - iv.port_z(port)) < 1e-3
    I.move(t, iv.id, at=(20, 6))
    assert not [w for r in R.roads(t) for w in R.problems(t, r) if "gone" in w or "cross" in w]
    I.move(t, iv.id, at=(10, 0))
    I.remove(t, iv.id)
    one = R.roads(t)
    assert len(one) == 1 and one[0].id == "A1" and one[0].joins == ("", "")
    assert np.abs(t.h - h).max() < 0.6                       # (fitted again: the same ground within its own fit)


def test_a_bend_a_pin_and_a_bridge_keep_an_interchange_out():
    t = big()
    R.add(t, R.new("motorway", [(-880, -60), (0, 60), (880, -60)], id="A1"), cross=True)
    h, was = t.h.copy(), R.state(t)
    with pytest.raises(T.TerrainError, match="bends"):
        I.add(t, "diamond", (0, 60), speed=80)
    assert same(t, h, was)
    R.move(t, "A1", refit=True, points=((-880, 0), (880, 0)))
    R.add(t, R.new("road", [(0, -400), (0, 400)], id="Lane"), cross=True)
    h, was = t.h.copy(), R.state(t)
    with pytest.raises(T.TerrainError, match="Lane"):        # (nearer than 60 m it stands on both: below)
        I.add(t, "diamond", (90, 0), speed=80)
    assert same(t, h, was)
    R.remove(t, "Lane")
    h, was = t.h.copy(), R.state(t)
    with pytest.raises(T.TerrainError, match="make the ground larger"):
        I.add(t, "cloverleaf", (0, 0), speed=80)
    assert same(t, h, was)


def test_roads_on_its_ends():
    """A road drawn on from an end takes its height and direction; the wrong kind and a road through it are refused; the
    interchange gone, it stays where it is."""
    t = big()
    iv = I.add(t, "diamond", (0, 0), speed=80)
    side = [p for p in iv.ports() if not p.motorway][0]
    end = (side.at[0] + 40, side.at[1] + 55 * np.sign(side.out[1]))
    R.add(t, R.new("road", [side.at, end], id="Side", joins=(iv.id, "")), cross=True)
    r = t.stamp("Side")
    assert r.joins[0] == iv.id and abs(float(r.z_centre(np.zeros(1))[0]) - iv.port_z(side)) < 1e-3
    h, was = t.h.copy(), R.state(t)
    other = [p for p in iv.ports() if not p.motorway][1]
    for road, word in ((R.new("motorway", [other.at, (other.at[0], other.at[1] * 1.2)], id="x", joins=(iv.id, "")), "ordinary road"),
                       (R.new("road", [(-300, -400), (-300, 400)], id="x"), "runs through")):
        with pytest.raises(T.TerrainError, match=word):
            R.add(t, road, cross=True)
        assert same(t, h, was)
    I.remove(t, iv.id)
    assert t.stamp("Side").joins == ("", "") and t.stamp("Side").dirs == ((), ())


def test_another_shape_and_the_other_side():
    """Diamond to trumpet and back, right to left: roads on its ends stay or let go in words; the heights are finite."""
    t = site(1800, 1500, 2.0)
    iv = I.add(t, "diamond", (0, 0), speed=80)
    side = [p for p in iv.ports() if not p.motorway][0]
    R.add(t, R.new("road", [side.at, (side.at[0] + 30, side.at[1] + 80 * np.sign(side.out[1]))], id="Side", joins=(iv.id, "")),
          cross=True)
    J.dress(t, "GB")
    assert iv.drive == "left" and t.stamp("Side").joins[0] == iv.id
    assert math.dist(t.stamp("Side").points[0], side.at) < 8.0         # (5.3 m free there: a shorter ramp)
    h, was = t.h.copy(), R.state(t)
    with pytest.raises(T.TerrainError, match="runs through"):        # (its new shape lies over the side road)
        I.move(t, iv.id, form="cloverleaf")
    assert same(t, h, was)
    R.remove(t, "Side")
    I.move(t, iv.id, form="cloverleaf")
    I.move(t, iv.id, form="trumpet")
    assert np.isfinite(t.h).all() and len(iv.ports()) == 3


def test_saved_and_read_back():
    """The settings through JSON give the same ground, bit for bit."""
    import json
    t = big(d=1500)
    R.add(t, R.new("motorway", [(-880, 0), (880, 0)], id="A1"), cross=True)
    I.add(t, "trumpet", (0, 0), speed=80)
    R.add(t, R.new("road", [(-800, -300), (-790, 300)], id="Lane"), cross=True)
    meta, arrays = t.to_data()
    back = T.Terrain.from_data(json.loads(json.dumps(meta)), arrays)
    assert np.array_equal(back.h, t.h) and np.array_equal(back.shares, t.shares)
    assert R.state(back) == R.state(t)


def test_the_ground_with_less_detail():
    """``coarser``: every point it keeps has its height and paint; more detail is refused."""
    t = T.Terrain.new(200, 130, 0.5)
    t.hills(3.0, 60.0)
    c = t.coarser(1.0)
    X, Y = np.meshgrid(np.arange(-90, 90, 2.0), np.arange(-60, 60, 2.0))
    assert np.abs(c.height(X, Y) - t.height(X, Y)).max() < 1e-6
    assert c.rect[0] <= t.rect[0] and c.rect[3] >= t.rect[3]
    with pytest.raises(T.TerrainError):
        c.coarser(0.5)


def test_a_lane_of_the_motorway():
    """Lane 1 is the one beside the hard shoulder, 2 the fast one; the lines are where the drive tool looks for them."""
    r = R.new("motorway", [(0, 0), (400, 0)])
    assert abs(R.lane_offset(r, 1) + 8.0) < 1e-9 and abs(R.lane_offset(r, 2) + 4.4) < 1e-9
    assert C.Line(((0, 0), (10, 0)), 1.0).length == 10.0


@pytest.mark.parametrize("a,b", [(-300, 250), (-880, 250), (-300, 880)])
def test_a_motorway_that_ended_inside_comes_back(a, b):
    """Shorter than the interchange, on one side or both: taken away, the motorway ends where it did, with its name."""
    t = big()
    R.add(t, R.new("motorway", [(a, 0), (b, 0)], id="A1"), cross=True)
    iv = I.add(t, "diamond", (0, 3), speed=80, turn=180.0)
    assert len(R.roads(t)) == (a == -880) + (b == 880)
    I.move(t, iv.id, at=(12, 0))
    I.remove(t, iv.id)
    r, = R.roads(t)
    assert r.id == "A1" and r.joins == ("", "")
    want = [a if a == -880 else a + 12, b if b == 880 else b + 12]
    assert sorted(p[0] for p in (r.points[0], r.points[-1])) == pytest.approx(want, abs=1e-6)
