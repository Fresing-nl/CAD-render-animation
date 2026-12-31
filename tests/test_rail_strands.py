"""Task 0904d: the rails of turnouts and crossings (``core/rail_strands.py``): a wheel sent through every kind in the table, along every way it has,
with the blades as that way needs them – nothing stands in its flange's way, something carries its tread.

    ~/venv/bin/python -m pytest -q tests/test_rail_strands.py
"""

from __future__ import annotations

import numpy as np
import pytest

import rail_nets as R
import rail_wheel as W
from fresing_render.core import rail_make as M
from fresing_render.core import rail_net as N
from fresing_render.core import rail_strands as ST
from fresing_render.core import rail_types as RT


def simple(row, bent=False, hand="left"):
    pts = ((0, 0), (250, 0), (500, 60)) if bent else ((0, 0), (500, 0))
    street = RT.POINTS[row].street
    return N.work(N.Net("NL", (N.Track("a", pts, (600,) if bent else (), use="side", type="tram_street" if street else "nl_main"),),
                        (N.Points("w1", row, "a", 200.0, 1, hand),)))


def scissors():
    n = N.Net("NL", (N.Track("a", ((0, 0), (200, 0)), use="side"), N.Track("b", beside=("a", 4.0))))
    return N.work(M.scissors(n, "a", "b", 60.0)[0])


def wye(row):
    T = N.Track
    return N.work(N.Net("NL", (T("a", ((-100, 0), (0, 0)), use="side"), T("b", ((120, 20),), start="w1:left"), T("c", ((120, -20),), start="w1:right")),
                        (N.Points("w1", row, "a"),)))


def three_way(row):
    return N.work(N.Net("NL", (N.Track("a", ((0, 0), (300, 0)), use="side"),), (N.Points("w1", row, "a", 100.0),)))


def faults(w) -> list:
    s, out = ST.strands(w), []
    for i in s.ways:
        for way, need in W.needs(w.gear(i)).items():
            stand = {(n, d): v for n in w.nodes for d, v in enumerate(w.net.point(n).set)}
            stand.update({(i, d): v for d, v in need.items()})
            out += [(i, way, *b) for b in W.run(w, s, i, way, stand)]
    return out


@pytest.mark.parametrize("row", [r for r, p in RT.POINTS.items() if p.shape == "simple"])
def test_a_wheel_goes_through_every_turnout(row):
    assert not faults(simple(row))


@pytest.mark.parametrize("row", ("NL 1:9", "NL 1:15", "1:4.5"))
@pytest.mark.parametrize("hand", ("left", "right"))
def test_a_wheel_goes_through_a_bent_one(row, hand):
    assert not faults(simple(row, True, hand))


@pytest.mark.parametrize("row", [r for r, p in RT.POINTS.items() if p.shape in ("diamond", "single_slip", "double_slip")])
def test_a_wheel_goes_over_a_crossing(row):
    n = RT.POINTS[row].n
    for ratio in ((n,) if n else (9.0, 4.5, 3.0, 2.0, 1.0, 0.3)):
        assert not faults(N.work(R.crossed(row, ratio=ratio))), ratio


@pytest.mark.parametrize("make", (scissors, lambda: wye("wye 1:9"), lambda: wye("wye 1:15"), lambda: three_way("three-way")))
def test_a_wheel_goes_through_more_ways_in_one(make):
    assert not faults(make())


def test_a_wheel_the_other_way_is_stopped_by_an_open_blade():
    """The test's own test: blades that stand wrong do stand in its way."""
    w = simple("NL 1:9")
    s = ST.strands(w)
    way, need = next((k, v) for k, v in W.needs(w.gear("w1")).items() if v)
    assert W.run(w, s, "w1", way, {("w1", d): 1 - v for d, v in need.items()})


def test_an_open_blade_leaves_room_and_a_closed_one_none():
    w = simple("NL 1:9")
    for q in ST.strands(w).moving["w1", 0]:
        go = np.linalg.norm(q.go, axis=1)
        assert go[0] == pytest.approx(go.max(), abs=1e-6) and go[-1] < 0.002          # the tip goes, the heel stays
        assert 0.05 < go[0] < 0.2


def gauntlet():
    T = N.Track
    return N.work(N.Net("NL", (T("a", ((-70, 0), (70, 0)), use="side"),
                               T("b", ((-70, -3.6), (-48, -3.6), (-12, -0.35), (12, -0.35), (48, -3.6), (70, -3.6)), use="side", speed=40.0)),
                        (N.Points("g", "gauntlet", "a", 70.0, other="b"),)))


def test_two_tracks_slid_into_each_other():
    w = gauntlet()
    n, g = w.nodes["g"], w.gear("g")
    assert len(g.frogs) == 2 and not g.blades and n.m2 - n.m > 60
    assert not faults(w)
    lone = N.work(N.Net("NL", (w.net.tracks[0], N.Track("b", ((-70, -9), (70, -9)))), w.net.points))
    assert "g" not in lone.nodes and any(p.kind == "cross" for p in lone.problems)


@pytest.mark.parametrize("way", (1, -1))
def test_an_expansion_joint(way):
    w = N.work(N.Net("NL", (N.Track("a", ((0, 0), (60, 0)), use="side"),), (N.Points("e", "expansion", "a", 30.0, way),)))
    s = ST.strands(w)
    assert not faults(w) and sum(q.kind == "stock" for q in s.pieces) == 2 and not s.moving
    assert len(w.gear("e").sleepers) == 12


@pytest.mark.parametrize("row", [r for r, p in RT.POINTS.items() if p.nose])
def test_a_moving_frog_leaves_no_gap(row):
    """The gap a wheel jumps in an ordinary frog is closed: there its tread is carried by nearly nothing for a hand's width, here always by more."""
    w = simple(row)
    s = ST.strands(w)
    nose = [q for q in s.moving["w1", 0] if q.kind == "nose"]
    assert len(nose) == 2 and not w.gear("w1").checks and not [q for q in s.pieces if q.kind == "check"]
    for way, need in W.needs(w.gear("w1")).items():
        q = next(q for q in nose if q.closed == need[0])
        at = q.p + q.go * need[0]
        assert np.abs(s.hosts[q.host[0]].off(q.host[1], at)[0]).max() < 1e-6            # the half it runs on lies in its rail's line
