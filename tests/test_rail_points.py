"""Task 0904a: what lies in a turnout or crossing, for every row of the table (``core/rail_points.py``, ``rail_types.py``)."""

import math
import re
from pathlib import Path

import numpy as np
import pytest
import rail_nets as R

from fresing_render.core import rail_net as N
from fresing_render.core import rail_points as RP
from fresing_render.core import rail_types as RT
from fresing_render.core.rail_net import Net, Points, Track

SIMPLE = [r.id for r in RT.POINTS.values() if r.shape == "simple"]


def lying(row, bent=False, hand="left", way=1, type="nl_main"):
    pts = ((0, 0), (250, 0), (500, 60)) if bent else ((0, 0), (500, 0))
    net = Net("NL", (Track("a", pts, (600,) if bent else (), use="side", type=type),),
              (Points("w1", row, "a", 200.0, way, hand),))
    return N.work(net)


def test_the_tables_hold_together():
    for c, row in RT.COUNTRIES.items():
        for u in RT.USES:
            assert row.type_of(u) in RT.TYPES and RT.usual_points(u, c) in RT.POINTS
    for t in RT.TYPES.values():
        assert t.rail in RT.RAILS and t.sleeper in RT.SLEEPERS
    for table in (RT.RAILS, RT.SLEEPERS, RT.TYPES, RT.USES, RT.COUNTRIES, RT.POINTS):
        assert all(k == v.id and v.source in (RT.OPENED, RT.SEARCH, RT.ESTIMATE) for k, v in table.items())
    assert {"simple", "wye", "three_way", "diamond", "single_slip", "double_slip", "table", "traverser", "derailer",
            "buffer"} <= {r.shape for r in RT.POINTS.values()} and RT.LATER
    assert RT.cant_for(500, 80) == 90 and RT.cant_for(20000, 80) == 0 and RT.cant_for(500, 200) == RT.CANT_MAX
    assert RT.ramp_for(100, 100) == 100


@pytest.mark.parametrize("row", SIMPLE)
def test_every_turnout_straight_and_on_a_bend(row):
    for bent in (False, True):
        w = lying(row, bent)
        g = w.gear("w1")
        street = row.startswith("tram")                    # (grooved rails in the road: no check rails, no sleepers)
        assert len(g.blades) == 2 and len(g.frogs) == 1
        assert (not g.checks and not g.sleepers) if street else len(g.sleepers) > 10
        assert street or (not g.checks if RT.POINTS[row].nose else len(g.checks) >= 2)      # (a frog that moves needs none)
        main, branch = g.ways["main"][3], next(v[3] for k, v in g.ways.items() if k != "main")
        f = g.frogs[0]
        # at the frog the running edges of the two ways meet
        p = np.array([[f.x, f.y]])
        gauge = w.tracks["a"].gauge
        off = [float(ln.locate(p[:, 0], p[:, 1])[1][0]) for ln in (main, branch)]
        assert sorted(abs(o) for o in off) == pytest.approx([gauge / 2] * 2, abs=2e-3) and off[0] * off[1] < 0
        if street:
            continue
        # sleepers square to the track, longer behind the blades, close enough to each other
        long = [s.long for s in g.sleepers]
        assert max(long) > min(long) and max(long) < 7.5
        xy = np.array([(s.x, s.y) for s in g.sleepers])
        assert np.linalg.norm(np.diff(xy, axis=0), axis=1).max() < 1.2


def test_the_dutch_frogs_lie_where_they_do():
    """Metres from the blades to the frog, ProRail's own numbers (REF-track.md 2.2)."""
    for row, metres in (("NL 1:9", 23.7), ("NL 1:12", 36.6), ("NL 1:15", 45.7), ("NL 1:18.5", 47.0), ("NL 1:34.7", 83.0)):
        assert lying(row).gear("w1").frogs[0].ma == pytest.approx(metres, abs=0.15)


@pytest.mark.parametrize("row", ["1:9", "UK 1:8", "US 10", "tram 50"])
def test_blades_at_any_position(row):
    w = lying(row)
    g = w.gear("w1")
    gauge = w.tracks["a"].gauge
    for b in g.blades:
        at = np.linspace(b.tip, b.heel, 30)
        shut, wide = (0.0, 1.0) if b.closed == 0 else (1.0, 0.0)
        assert float(RP.blade_open(b, at[:1], shut)[0]) == pytest.approx(0, abs=1e-9)
        assert 0.03 < float(RP.blade_open(b, at[:1], wide)[0]) < 0.2
        half = RP.blade_open(b, at, 0.5)
        assert (half <= RP.blade_open(b, at, wide) + 1e-12).all() and half[-1] == pytest.approx(0, abs=1e-9)
        assert len(RP.blade_line(g, b, 0.5, gauge)) >= 2
    assert {b.closed for b in g.blades} == {0, 1}          # one lies on when the other stands off


def test_hands_and_directions_are_mirrors():
    for way in (1, -1):
        left, right = (lying("1:9", hand=h, way=way).gear("w1").frogs[0] for h in ("left", "right"))
        assert left.x == pytest.approx(right.x) and left.y == pytest.approx(-right.y)
        assert (left.y > 0) == (way > 0)
        assert (left.x > 200) == (way > 0)


def test_crossings_slips_and_the_rest():
    for row, blades in (("diamond 1:9", 0), ("single slip 1:9", 4), ("double slip 1:9", 8)):
        for hand in ("left", "right"):
            g = N.work(R.crossed(row, hand)).gear("x1")
            assert len(g.blades) == blades and len(g.frogs) == 4 and sum(f.obtuse for f in g.frogs) == 2
            assert len(g.sleepers) > 20
    any_angle = N.work(R.crossed("diamond", ratio=2.0)).gear("x1")
    assert all(f.angle == pytest.approx(math.atan(0.5), abs=1e-3) or f.obtuse for f in any_angle.frogs)
    n3 = Net("NL", (Track("a", ((-100, 0), (100, 0))), Track("l", ((80, 20),), start="w1:left"),
                    Track("r", ((80, -20),), start="w1:right")), (Points("w1", "three-way", "a", 100.0),))
    g = N.work(n3).gear("w1")
    assert len(g.blades) == 4 and len(g.frogs) == 3
    net = Net("NL", (Track("a", ((0, 0), (100, 0))),), (Points("b1", "buffer", "a"), Points("d1", "derailer", "a", 50.0)))
    w = N.work(net)
    assert w.gear("b1") is not None and w.gear("d1") is not None


def test_no_make_in_the_tables():
    text = (Path(RT.__file__)).read_text().lower()
    assert not re.search(r"vossloh|pandrol|voestalpine|rail\.one|strail", text)


@pytest.mark.parametrize("row", ["NL 1:9", "NL 1:15", "UK 1:8", "three-way", "wye 1:9"])
def test_long_sleepers_until_the_ways_have_parted_then_each_its_own(row):
    n = float(RT.POINTS[row].n)
    far = 100.0 / n
    main = Track("a", ((-100, 0), (0, 0) if row.startswith("wye") else (100, 0)))
    joined = (Track("l", ((90, far),), start="w1:left"), Track("r", ((90, -far),), start="w1:right"))
    if RT.POINTS[row].shape == "simple":
        joined = (Track("l", ((90, far),), start="w1"),)
    w = N.work(Net("NL", (main, *joined), (Points("w1", row, "a", **({} if row.startswith("wye") else {"m": 100.0})),)))
    long, gap = w.tracks["a"].sleeper.long, w.tracks["a"].type.spacing
    ties = [(s.x, s.y, s.h, s.long) for s in w.gear("w1").sleepers]
    for t in w.tracks.values():
        m = w.own_sleepers(t.id)
        assert len(m) and (np.diff(m) > 0.8 * gap).all()
        p, _d, _k = t.line.at(m)
        ties += [(x, y, h, long) for (x, y), h in zip(p, t.line.heading(m) + math.pi / 2)]
    # every track has a sleeper under it everywhere, and no two lie in one place
    q = np.array(ties)
    u = np.stack([np.cos(q[:, 2]), np.sin(q[:, 2])], 1)
    for t in w.tracks.values():
        p = t.line.at(np.arange(1.0, t.length - 1.0, 0.2))[0]
        v = p[:, None] - q[None, :, :2]
        along, across = (v * u).sum(2), v[..., 0] * u[:, 1] - v[..., 1] * u[:, 0]
        under = np.where(np.abs(along) < 0.5 * q[:, 3] - 0.7, np.abs(across), np.inf).min(1)
        assert under.max() < 0.75 * gap + 0.05
    v = q[None, :, :2] - q[:, None, :2]
    along, across = np.abs((v * u[:, None]).sum(2)), np.abs(v[..., 0] * u[:, None, 1] - v[..., 1] * u[:, None, 0])
    over = (across < 0.2) & (along < 0.5 * (q[:, 3] + q[:, None, 3]) - 0.35)
    np.fill_diagonal(over, False)
    assert not over.any()
