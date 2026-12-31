"""Task 0629e: the independent tester's tests of the motorway, bridges and interchanges (``core/road_interchange.py``,
``road_decks.py``, ``roads.bridges``, ``road_junctions.to_bridge`` …), written from the brief by someone who did not write
the code. Everything is checked from the outside: the ground's heights, the drawn faces, the roads' names and places, the
words of a refusal.

    ~/venv/bin/python -m pytest -q tests/test_road_interchange_tester.py
"""

from __future__ import annotations

import json
import math
import random
import sys
import time

import numpy as np
import pytest

from fresing_render.core import road_decks as D
from fresing_render.core import road_interchange as I
from fresing_render.core import road_junctions as J
from fresing_render.core import road_look as L
from fresing_render.core import roads as R
from fresing_render.core import terrain as T


# ---- helpers -----------------------------------------------------------------------------------------------------------

def site(w=700, d=700, step=2.0, hills=0.0, scale=200.0, seed=3, grade=0.0):
    t = T.Terrain.new(w, d, step)
    if hills:
        t.hills(hills, scale, seed)
    if grade:
        n = t.h.shape[1]
        t.base[:] = grade * (np.arange(n)[None, :] - n / 2) * t.step
        t.refresh_all()
    return t


def put(t, kind, pts, id, **kw):
    return R.add(t, R.new(kind, pts, id=id, **kw), cross=True)


def was(t):
    return R.state(t), list(R.state(t)), t.h.copy(), t.shares.copy()


def unchanged(t, w):
    return (R.state(t) == w[0] and list(R.state(t)) == w[1] and np.array_equal(t.h, w[2]) and np.array_equal(t.shares, w[3]))


def attempt(t, call):
    """Do it: None, or the words of a refusal that changed nothing. Any other exception fails the test."""
    w = was(t)
    try:
        call()
    except T.TerrainError as e:
        assert unchanged(t, w), f"refused ('{e}'), but something changed"
        return str(e)
    assert np.isfinite(t.h).all()
    return None


def off_road(t, r, f=(-0.95, 0.0, 0.95), a=1.0, b=1.0):
    """The most the ground lies off the road's own surface where it is on no bridge and no junction: (m, station)."""
    n = r.line().length
    s, worst = np.arange(a, n - b, 1.0), (0.0, 0.0)
    ok = ~r.on_deck(s) & ~r.in_node(s)
    for q in f:
        o = np.full(s.shape, q * r.half)
        P = r.place(s, o)
        d = np.where(ok, np.abs(t.height_fine(P[:, 0], P[:, 1]) - r.section(s, o)), 0.0)
        if d.max() > worst[0]:
            worst = float(d.max()), float(s[d.argmax()])
    return worst


def free_height(up, low):
    """The least height between ``low``'s surface and the underside of ``up``'s bridges."""
    s, least = np.arange(0.0, low.line().length, 0.5), math.inf
    for q in (-1.0, -0.5, 0.0, 0.5, 1.0):
        o = np.full(s.shape, q * low.half)
        P = low.place(s, o)
        su, ou, a, near = up.locate(P[:, 0], P[:, 1], far=up.edge + 1.0)
        m = near & (a <= 0) & (np.abs(ou) <= up.edge) & up.on_deck(su)
        if m.any():
            least = min(least, float((up.section(su, ou) - D.DECK - low.section(s, o))[m].min()))
    return least


def off_strips(t, iv, tol=0.05):
    """[(strip, m, x, y)] where the ground is off an interchange's pavement (not on its bridges, not by its roundabouts)."""
    out, lay = [], iv.layout()
    for s in lay.mains + lay.slips:
        q = np.arange(s.span[0] + 0.5, s.span[1] - 0.5, 2.0)
        for f in (-0.9, 0.0, 0.9):
            P = s.place(q, f * np.where(f >= 0, s.of("left", q), s.of("right", q)))
            d = np.abs(t.height_fine(P[:, 0], P[:, 1]) - iv.plane(P[:, 0], P[:, 1]) - s.of("h", q))
            ok = ~s.on_deck(q)
            for c in lay.rings:
                ok &= np.hypot(P[:, 0] - c[0], P[:, 1] - c[1]) > I.RR + 30.0
            d = np.where(ok, d, 0.0)
            if d.max() > tol:
                i = int(d.argmax())
                out.append((s.name, round(float(d[i]), 2), round(float(P[i, 0])), round(float(P[i, 1]))))
    return out


def off_ports(t):
    """[words] of every road on an interchange's end that does not meet it: place, direction, height, kind."""
    out = []
    for r in R.roads(t):
        for k in (0, 1):
            if not r.dirs[k]:
                continue
            iv = t.stamp(r.joins[k])
            p = iv.ports()[int(r.dirs[k][2])]
            s = np.array([0.0 if k == 0 else r.line().length])
            c, tg, _k = r.line().at(s)
            sg = 1.0 if k == 0 else -1.0
            if (math.dist(c[0], p.at) > 1e-3 or sg * float(tg[0] @ np.array(p.out)) < 1 - 1e-6
                    or abs(float(r.z_centre(s)[0]) - iv.port_z(p)) > 2e-3 or p.motorway != (r.kind == R.MOTORWAY)):
                out.append(f"{r.id} end {k} on {p.name}")
    return out


def sound(t):
    """What must always hold: names once, nothing named that is gone, ends on their ports, no NaN."""
    ids = [s.id for s in t.stamps]
    assert len(set(ids)) == len(ids), ids
    for r in R.roads(t):
        assert all(isinstance(t.stamp(n), R.Road) for n in r.over), (r.id, r.over)
        assert all(not n or t.stamp(n) is not None for n in r.joins), (r.id, r.joins)
    assert np.isfinite(t.h).all()
    assert off_ports(t) == []


def ends_of(t, iv):
    return {(r.id, k): iv.ports()[int(r.dirs[k][2])].name for r in R.roads(t) for k in (0, 1) if r.joins[k] == iv.id}


# ---- an interchange in a motorway --------------------------------------------------------------------------------------

def test_a_cloverleaf_on_a_motorway_lets_it_go_on_straight():
    """The motorway goes on from the two ends in its own line – not from an end of the second motorway."""
    t = site(1900, 1500)
    put(t, "motorway", [(-900, 0), (900, 0)], "A1")
    assert attempt(t, lambda: I.add(t, "cloverleaf", (0, 0), speed=80)) is None
    iv, = I.interchanges(t)
    assert sorted(ends_of(t, iv).values()) == ["east", "west"]
    for r in R.roads(t):
        assert np.abs(r.line().xy[:, 1]).max() < 0.5, f"'{r.id}' leaves the motorway's line"


def test_an_interchange_on_a_motorway_with_a_bridge_further_on(x=790):
    """A road over the motorway 60 m past the interchange's end stays over it, also on the second half."""
    t = site(1800, 900)
    put(t, "motorway", [(-890, 0), (890, 0)], "A1")
    put(t, "road", [(x, -400), (x, 400)], "Lane")
    assert attempt(t, lambda: I.add(t, "diamond", (0, 0), speed=80)) is None
    assert len(t.stamp("Lane").over) == 1 and len(t.stamp("Lane").decks) == 1
    sound(t)


def test_a_motorway_with_pinned_heights_comes_back_as_it_was():
    """Two heights pinned far from the interchange; put on and taken off again: the same road at the same heights."""
    t = site(2200, 760, hills=10.0, scale=300.0)
    put(t, "motorway", [(-1080, 0), (-900, 0), (900, 0), (1080, 0)], "A1")
    a = t.stamp("A1")
    for i, s in ((1, 180.0), (2, 1980.0)):
        R.pin(t, "A1", i, float(a.z_centre(s)) + 1.0)
    q = np.linspace(0.0, 2160.0, 200)
    z, pins = a.z_centre(q), a.pins
    iv = I.add(t, "diamond", (0, 0), speed=80)
    I.remove(t, iv.id)
    one, = R.roads(t)
    assert one.id == "A1" and one.pins == pins and abs(one.line().length - 2160.0) < 0.01
    assert np.abs(one.z_centre(q) - z).max() < 1.0


def test_a_motorway_that_ends_inside_the_interchange_comes_back(x0=-950, x1=700):
    """The interchange (725 m each way) reaches past the motorway's end; taken off again: the motorway as long as it was."""
    t = site(1960, 760)
    put(t, "motorway", [(x0, 0), (x1, 0)], "A1")
    iv = I.add(t, "diamond", (0, 0), speed=80)
    I.remove(t, iv.id)
    assert [r.id for r in R.roads(t)] == ["A1"]
    assert abs(t.stamp("A1").line().length - (x1 - x0)) < 1.0


def test_no_hole_in_the_motorway_between_two_interchanges():
    """The second one put 25 m past the first one's end: the motorway between them stays (or it is refused)."""
    t = site(2900, 800)
    put(t, "motorway", [(-1440, 0), (1440, 0)], "A1")
    iv = I.add(t, "diamond", (-700, 0), speed=80)
    half = iv.ports()[1].at[0] + 700.0
    if attempt(t, lambda: I.add(t, "diamond", (-700.0 + 2 * half + 25.0, 0), speed=80)) is not None:
        return
    between = [r for r in R.roads(t) if set(r.joins) == {v.id for v in I.interchanges(t)}]
    assert len(between) == 1, "25 m of motorway are gone between the two"


def _trumpet_with_motorways():
    t = site(1700, 1100)
    iv = I.add(t, "trumpet", (0, -200), speed=80)
    for p in iv.ports():
        put(t, "motorway", [p.at, (p.at[0] + 60 * p.out[0], p.at[1] + 60 * p.out[1])], p.name, joins=(iv.id, ""))
    return t, iv


def test_great_britain_with_a_motorway_on_each_end_of_a_trumpet():
    """The Country row works there as it does for a diamond with roads on every end."""
    t, iv = _trumpet_with_motorways()
    assert attempt(t, lambda: J.dress(t, "GB")) is None
    assert iv.drive == "left" and len(ends_of(t, iv)) == 3
    sound(t)


def test_the_side_driven_on_changes_or_is_refused_in_words():
    """``move(drive=…)`` of that trumpet: no other exception than a refusal."""
    t, iv = _trumpet_with_motorways()
    attempt(t, lambda: I.move(t, iv.id, drive="left"))
    sound(t)


def test_roads_on_every_end_follow_whatever_changes():
    """Moved, turned, faster, higher, another country: same place, direction and height at every seam."""
    t = site(1800, 1060, hills=8.0, scale=250.0)
    iv = I.add(t, "diamond", (0, 0), speed=80, turn=10.0)
    for i, p in enumerate(iv.ports()):
        e = (p.at[0] + 90 * p.out[0] - 20 * p.out[1], p.at[1] + 90 * p.out[1] + 20 * p.out[0])
        put(t, "motorway" if p.motorway else "road", [p.at, e], f"r{i}", joins=(iv.id, ""))
    for kw in ({"at": (15, 10), "turn": 14.0, "z": iv.z + 3.0, "up": 8.5},):
        assert attempt(t, lambda kw=kw: I.move(t, iv.id, **kw)) is None
        sound(t)
    J.dress(t, "GB")
    sound(t)
    assert len(ends_of(t, iv)) == 4 and iv.drive == "left"
    assert off_strips(t, iv) == []


def test_a_crossing_near_an_end_leaves_no_step_there():
    """A road crosses the side road 25 m past the diamond's end; the interchange 3 m higher: the end still meets – or words."""
    t = site(1600, 1200)
    iv = I.add(t, "diamond", (0, 0), speed=80)
    p = next(q for q in iv.ports() if not q.motorway)
    y = [p.at[1] + p.out[1] * d for d in (25, 200)]
    put(t, "road", [p.at, (p.at[0], y[1])], "S", joins=(iv.id, ""))
    attempt(t, lambda: put(t, "road", [(-300, y[0]), (300, y[0])], "X"))
    attempt(t, lambda: I.move(t, iv.id, z=iv.z + 3.0))
    sound(t)


def test_no_roundabout_on_top_of_an_interchange(at=(0, -200)):
    """A roundabout dropped on the side road where it climbs: refused, as it is on a plain motorway."""
    t = site(1600, 800)
    iv = I.add(t, "diamond", (0, 0), speed=80)
    assert attempt(t, lambda: J.add(t, "roundabout", at)) is not None or off_strips(t, iv) == [], off_strips(t, iv)


# ---- bridges ------------------------------------------------------------------------------------------------------------

def test_no_side_road_ends_on_a_bridge():
    """A road's end dropped on a bridge over the motorway is refused – or at least heaps no earth on the motorway."""
    t = site()
    put(t, "motorway", [(-340, 0), (340, 0)], "A1")
    put(t, "road", [(0, -340), (0, 340)], "Lane")
    why = attempt(t, lambda: put(t, "street", [(200, 120), (3.4, 5)], "S", joins=("", "Lane")))
    assert why is not None or off_road(t, t.stamp("A1"))[0] < 0.1


def test_three_bridges_in_a_ring():
    """A over B, B over C, C over A: the heights fit, or it is refused in words – no other error, no endless climb."""
    t = site(800, 800)
    put(t, "road", [(-350, -40), (350, -40)], "A")
    put(t, "road", [(-254, -350), (194, 350)], "B")
    put(t, "road", [(254, -350), (-194, 350)], "C")
    top = {frozenset("AB"): "A", frozenset("BC"): "B", frozenset("AC"): "C"}
    old = sys.getrecursionlimit()
    sys.setrecursionlimit(150)       # at Python's own limit the same error takes 17 s; three bridges 490 m apart need < 140
    try:
        for j in list(J.junctions(t)):
            attempt(t, lambda j=j: J.to_bridge(t, j.id, top[frozenset(j.roads)]))
    finally:
        sys.setrecursionlimit(old)
    sound(t)


def test_a_bridge_before_a_joined_end_comes_down_in_time(d=45):
    """A road over the motorway that ends on a road ``d`` m behind it meets that road at its height – or is refused."""
    t = site()
    put(t, "road", [(-300, -200), (300, -200)], "Main")
    put(t, "motorway", [(-340, d - 200), (340, d - 200)], "A1")
    if attempt(t, lambda: put(t, "road", [(0, 300), (0, -196)], "S", joins=("", "Main"))) is None:
        r = t.stamp("S")
        z = float(r.z_centre(np.array([r.line().length]))[0])
        assert abs(z - R.surface_z(t.stamp("Main"), 0.0, -196.5)) < 0.1


def test_a_bridge_at_a_slant_on_a_slope(ang=35):
    """Ground that rises 4 % along the motorway: 5.5 m free under the whole width of the bridge, no earth on the motorway."""
    t = site(1000, 900, grade=0.04)
    put(t, "motorway", [(-480, 0), (480, 0)], "Low")
    a = math.radians(ang)
    u = 420.0 * math.cos(a), 420.0 * math.sin(a)
    put(t, "road", [(-u[0], -u[1]), u], "High")
    got = off_road(t, t.stamp("Low")), free_height(t.stamp("High"), t.stamp("Low"))
    assert got[0][0] < 0.05 and got[1] > 5.5 - 0.01, got


def test_three_levels_keep_the_lowest_road_clear():
    """Two motorways and a road over one place: no approach of the upper two lies on the lowest."""
    t = site(900, 900)
    put(t, "motorway", [(-440, 0), (440, 0)], "A1")
    put(t, "motorway", [(-300, -440), (300, 440)], "A2")
    if attempt(t, lambda: put(t, "road", [(300, -440), (-300, 440)], "Top")) is None:
        assert off_road(t, t.stamp("A1"))[0] < 0.05


def test_one_of_two_crossings_of_the_same_roads_becomes_a_bridge():
    """A bent road crosses another twice, 490 m apart: each crossing can be a bridge."""
    t = site(900, 900)
    put(t, "road", [(-440, 0), (440, 0)], "Low")
    put(t, "road", [(-250, -300), (-200, 100), (0, 220), (200, 100), (250, -300)], "Loop")
    j = J.junctions(t)
    assert len(j) == 2
    assert attempt(t, lambda: J.to_bridge(t, j[0].id, "Loop")) is None


def test_a_height_pinned_on_a_bridge_is_kept_or_said():
    t = site()
    put(t, "motorway", [(-340, 0), (340, 0)], "A1")
    put(t, "road", [(0, -340), (0, 5), (0, 340)], "Lane")
    if attempt(t, lambda: R.pin(t, "Lane", 1, 12.0)) is None:
        r = t.stamp("Lane")
        z = float(r.z_centre(np.array([345.0]))[0])
        assert abs(z - 12.0) < 0.05 or R.problems(t, r), f"the bridge stays at {z:.1f} m and nothing says so"


def test_one_bridge_over_two_motorways_and_over_one():
    """Two motorways 60 m apart: one long bridge; one of them gone: the bridge is short again, nothing left behind."""
    t = site(900, 900, hills=3.0)
    put(t, "motorway", [(-440, 0), (440, 0)], "A1")
    put(t, "road", [(0, -440), (10, 440)], "Lane")
    st, h = R.state(t), t.h.copy()
    put(t, "motorway", [(-440, 60), (440, 60)], "A2")
    r = t.stamp("Lane")
    assert sorted(r.over) == ["A1", "A2"] and len(r.decks) == 1
    for n in ("A1", "A2"):
        assert free_height(r, t.stamp(n)) > 5.49 and off_road(t, t.stamp(n))[0] < 0.05
    R.remove(t, "A2")
    assert r.over == ("A1",) and R.state(t)["A1"] == st["A1"]
    assert np.abs(t.h - h).max() < 1e-3


# ---- the ground beside them -------------------------------------------------------------------------------------------

def test_a_road_beside_an_interchange_leaves_its_bank_alone(gap=3):
    """A road ``gap`` m beside the diamond's side road, which lies 7 m up there: refused, said, or the side road stays."""
    t = site(1600, 800)
    iv = I.add(t, "diamond", (0, 0), speed=80)
    x = I.SIDE_HALF + 3.5 + gap
    if attempt(t, lambda: put(t, "road", [(x, -380), (x, -150)], "P")) is None:
        said = R.problems(t, t.stamp("P")) + [w for w in I.problems(t, iv) if "detail" not in w]
        assert off_strips(t, iv) == [] or said, off_strips(t, iv)


def test_a_bank_reaches_the_ground_or_it_is_said():
    """On 25 m hills: no step over 1.2 m in 1 m beside the diamond's exit (away from its bridges), or a word about it."""
    g = site(1700, 1500, hills=25.0, scale=300.0, seed=2)
    iv = I.add(g, "diamond", (0, -100), speed=80, turn=200.0)
    x, y = np.meshgrid(np.arange(100.0, 200.0), np.arange(-60.0, 60.0))
    h = g.height_fine(x, y)
    step = max(np.abs(np.diff(h, axis=1)).max(), np.abs(np.diff(h, axis=0)).max())
    said = [w for w in I.problems(g, iv) if "detail" not in w]
    assert step < 1.2 or said, f"a step of {step:.1f} m where the bank stops {iv.reach} m out"


# ---- shapes and drawing ----------------------------------------------------------------------------------------------

def _heights_over(m, x, y):
    """(point, height) of every drawn road face over the points (no steel, no concrete)."""
    q, mat = m["faces"], m["mat"]
    F, ok = np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]), np.tile(~np.isin(mat, (D.MAT_CONCRETE, L.MAT_PAINT)), 2)
    P, F = m["co"], F[ok]
    a, b, c = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]
    d = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    a, b, c, d = (v[np.abs(d) > 1e-7] for v in (a, b, c, d))
    lo, hi = np.minimum(np.minimum(a, b), c), np.maximum(np.maximum(a, b), c)
    who, z = [], []
    for i0 in range(0, len(x), 400):
        X, Y = x[i0:i0 + 400, None], y[i0:i0 + 400, None]
        i, k = np.nonzero((X >= lo[:, 0]) & (X <= hi[:, 0]) & (Y >= lo[:, 1]) & (Y <= hi[:, 1]))
        px, py = X[i, 0] - a[k, 0], Y[i, 0] - a[k, 1]
        e, f = b[k] - a[k], c[k] - a[k]
        u, v = (px * f[:, 1] - py * f[:, 0]) / d[k], (e[:, 0] * py - e[:, 1] * px) / d[k]
        m2 = (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9)
        who.append(i0 + i[m2])
        z.append((a[k, 2] + u * e[:, 2] + v * f[:, 2])[m2])
    return np.concatenate(who), np.concatenate(z)


@pytest.mark.parametrize("form,drive,speed", (("trumpet", "right", 120), ("cloverleaf", "left", 100)))
def test_no_hole_and_no_second_pavement(form, drive, speed):
    """Every place on a pavement has a face at its height, and none between 5 cm and 5 m over or under it."""
    iv = I.Interchange(form=form, drive=drive, speed=speed, turn=20.0, z=3.0, gx=0.01, gy=-0.015)
    iv.check()
    lay, m, rnd = iv.layout(), D.drawn(None, iv), np.random.default_rng(1)
    for s in lay.strips:
        q, f = rnd.uniform(s.span[0] + 0.02, s.span[1] - 0.02, 120), rnd.uniform(-1.0, 1.0, 120)
        P = s.place(q, f * (np.where(f >= 0, s.of("left", q), s.of("right", q)) - 0.05))
        z = iv.plane(P[:, 0], P[:, 1]) + s.of("h", q)
        ok = np.ones(len(q), bool)
        for c in lay.rings:
            ok &= np.hypot(P[:, 0] - c[0], P[:, 1] - c[1]) > I.RR + 40.0
        i, h = _heights_over(m, P[:, 0], P[:, 1])
        off = np.abs(h - z[i])
        assert (np.bincount(i[off < 0.05], minlength=len(q)) > 0)[ok].all(), f"a hole in {s.name}"
        assert not ((off > 0.05) & (off < 5.0) & ok[i]).any(), f"two pavements in {s.name}"


def test_every_height_and_speed_keeps_the_numbers():
    """Every shape, bridges 6.9 and 9 m up, slowest and fastest: at most 6 %, at least 5.5 m free over every road below."""
    for form in I.SHAPES:
        for speed, up in ((min(I.SPEEDS), D.UP), (max(I.SPEEDS), 9.0)):
            iv = I.Interchange(form=form, speed=speed, up=up)
            iv.check()
            lay = iv.layout()
            for s in lay.mains + lay.slips:
                assert np.abs(np.diff(s.h) / np.diff(s.s)).max() <= 0.0601, (form, speed, up, s.name)
            for s in lay.strips:
                q = np.arange(s.span[0] + 0.3, s.span[1], 2.0)
                q = q[s.on_deck(q)]
                for f in (-1.0, 0.0, 1.0):
                    P = s.place(q, f * np.where(f >= 0, s.of("left", q), s.of("right", q)))
                    for r in lay.strips:
                        n, sc, o, a = r.locate(P[:, 0], P[:, 1], r.wide)
                        on = (np.abs(o) < r.edge(sc, o)) & (a <= 1e-6) & ~r.on_deck(sc)
                        on &= s.of("h", q[n]) - r.of("h", sc) > 0.5       # (beside each other on one bridge)
                        assert (s.of("h", q[n]) - s.depth - r.of("h", sc) > 5.5 - 1e-3)[on].all(), (form, speed, up)


# ---- refusals, long sequences, speed --------------------------------------------------------------------------------

def test_wrong_values_are_refused_and_change_nothing():
    t = site(1600, 800)
    put(t, "motorway", [(-790, 0), (790, 0)], "A1")
    for form, at, kw in (("diamond", (math.nan, 0), {}), ("diamond", ("a", 0), {}), ("diamond", None, {}), ("star", (0, 0), {}),
                         (["diamond"], (0, 0), {}), ("diamond", (0, 0), {"speed": "80"}), ("diamond", (0, 0), {"speed": [80]}),
                         ("diamond", (0, 0), {"up": 12}), ("diamond", (0, 0), {"turn": math.inf}),
                         ("diamond", (0, 0), {"country": ["NL"]}), ("diamond", (0, 0), {"z": "high"}),
                         ("diamond", (0, 0), {"id": "A1"}), ("diamond", (0, 0), {"id": 5}), ("diamond", (5000, 0), {}),
                         ("diamond", (0, 0), {"reach": 5}), ("cloverleaf", (0, 0), {})):
        assert attempt(t, lambda: I.add(t, form, at, **{"speed": 80, **kw})), (form, at, kw)


def test_long_random_sequences_stay_sound(seed=303):
    """Roads, bridges, interchanges added, moved, dragged, swapped, removed in any order: words or a sound terrain, the
    same ground after saving, and ``roads.restore`` brings an earlier state back bit for bit."""
    rnd = random.Random(seed)
    t = site(1700, 900, hills=3.0, seed=seed)
    kept = None
    for i in range(12):
        rs, js, ivs = R.roads(t), J.junctions(t), I.interchanges(t)
        r = rnd.choice(rs) if rs else None
        up = [q for q in rs if q.over]
        iv = rnd.choice(ivs) if ivs else None
        do = rnd.choice(["add"] * 3 + ["iv"] * 2 + (["drag", "remove", "pin"] if rs else []) + (["bridge"] * 2 if js else [])
                        + (["swap"] * 2 if up else []) + (["port"] * 3 + ["turn", "at", "off"] if ivs else []))
        if do == "add":
            kind = rnd.choice(["motorway", "road", "street", "lane"])
            y = rnd.uniform(-300, 300)
            a = (rnd.uniform(-820, 820), rnd.uniform(-430, 430))
            b = (rnd.uniform(-820, 820), rnd.uniform(-430, 430))
            pts = [(-845, y), (845, y + rnd.uniform(-40, 40))] if kind == "motorway" else [a, b]
            call = lambda: put(t, kind, pts, f"r{i}")                                                         # noqa: E731
        elif do == "iv":
            big = [q for q in rs if q.kind == R.MOTORWAY and q.line().length > 1000]
            at = tuple(big[0].line().at(np.array([0.5 * big[0].line().length]))[0][0]) if big else (0.0, rnd.uniform(-60, 60))
            call = lambda: I.add(t, "diamond", at, speed=80)                                                  # noqa: E731
        elif do == "drag":
            k = rnd.randrange(len(r.points))
            xy = (r.points[k][0] + rnd.uniform(-60, 60), r.points[k][1] + rnd.uniform(-60, 60))
            call = lambda: R.drag_point(t, r.id, k, xy, cross=True)                                           # noqa: E731
        elif do == "remove":
            call = lambda: R.remove(t, r.id)                                                                  # noqa: E731
        elif do == "pin":
            call = lambda: R.pin(t, r.id, rnd.randrange(len(r.points)), rnd.uniform(-3, 6))                   # noqa: E731
        elif do == "bridge":
            j = rnd.choice(js)
            call = lambda: J.to_bridge(t, j.id, rnd.choice(j.roads))                                          # noqa: E731
        elif do == "swap":
            u = rnd.choice(up)
            call = lambda: J.swap_bridge(t, u.id, rnd.choice(u.over))                                         # noqa: E731
        elif do == "port":
            p = rnd.choice(iv.ports())
            e = (p.at[0] + 80 * p.out[0], p.at[1] + 80 * p.out[1] + rnd.uniform(-15, 15))
            call = lambda: put(t, "motorway" if p.motorway else "road", [p.at, e], f"p{i}", joins=(iv.id, ""))  # noqa: E731
        elif do == "off":
            call = lambda: I.remove(t, iv.id)                                                                 # noqa: E731
        else:
            kw = {"turn": iv.turn + rnd.uniform(-4, 4)} if do == "turn" else {"at": (iv.at[0] + rnd.uniform(-20, 20), iv.at[1])}
            call = lambda: I.move(t, iv.id, **kw)                                                             # noqa: E731
        attempt(t, call)
        sound(t)
        if i == 6:
            kept = was(t)
    meta, arrays = t.to_data()
    back = T.Terrain.from_data(json.loads(json.dumps(meta)), arrays)
    assert np.array_equal(back.h, t.h) and np.array_equal(back.shares, t.shares) and R.state(back) == R.state(t)
    R.restore(t, kept[0])
    assert unchanged(t, kept)


def test_twenty_roads_and_two_interchanges_change_in_seconds():
    """2.6 x 1 km at 2 m: an interchange raised, a road added and one moved – together (this program's own time) under 6 s
    (about 1 s on the web machine)."""
    t = site(2600, 1000, hills=3.0)
    put(t, "motorway", [(-1290, -230), (1290, -230)], "A1")
    for x in (-620, 560):
        I.add(t, "trumpet", (x, -230), speed=80)
    rnd, n = random.Random(1), 0
    for k in range(400):
        a = (rnd.uniform(-1250, 1250), rnd.uniform(-480, 480))
        u = rnd.uniform(0, 2 * math.pi)
        b = (a[0] + 150 * math.cos(u), a[1] + 150 * math.sin(u))
        if n >= 18 or abs(b[0]) > 1290 or abs(b[1]) > 490:
            continue
        n += attempt(t, lambda: put(t, "road", [a, b], f"r{k}")) is None
    assert len(R.roads(t)) >= 20 and len(I.interchanges(t)) == 2
    t0 = time.thread_time()
    attempt(t, lambda: I.move(t, "Interchange 1", up=7.5))
    attempt(t, lambda: put(t, "road", [(1200, 100), (1210, 480)], "last"))
    r = R.roads(t)[-1]
    attempt(t, lambda: R.drag_point(t, r.id, 0, (r.points[0][0] + 5, r.points[0][1])))
    assert time.thread_time() - t0 < 6.0                     # (its own thread: numpy's helpers count while they wait)
