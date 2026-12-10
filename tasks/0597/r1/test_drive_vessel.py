"""Tests of the vessel ``Model`` behind DRIVE-API (study 0597, piece R): ``~/venv/bin/python -m pytest -q
tasks/0597/r1/test_drive_vessel.py``. Tolerances are named in each test."""
from __future__ import annotations

import math
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import drive_standin as DS  # noqa: E402
from drive_vessel import KNOT, VesselModel  # noqa: E402
from vessels_proto import presets as P  # noqa: E402

C = {c: i for i, c in enumerate(DS.COLUMNS)}
TICKS = [0.013, 0.05, 0.021, 0.1, 0.017]          # an irregular timer, as a busy Blender gives


def press(t, key, held=0.08):
    return [(t, "press", key), (t + held, "release", key)]


def test_interface():
    m = VesselModel(P.BY_KEY["PSV"])
    assert m.kind == "vessel" and m.follows == "piloted" and m.speed_unit == "kn"
    assert m.axes["go"]["behaviour"] == "lever" and m.axes["steer"]["behaviour"] == "return"
    assert m.axes["side"]["behaviour"] == "hold" and m.axes["spin"]["behaviour"] == "hold"
    assert len(m.reference) == 3 and m.reference[0] == pytest.approx(0.25 * 85 / 2)
    lim = m.limits(3.0)
    assert lim.can_hold and lim.can_spin and lim.can_reverse and lim.v_side > 0
    y = VesselModel(P.BY_KEY["YACHT"])
    assert "side" not in y.axes and "spin" not in y.axes and not y.limits(1.0).can_hold


def test_deterministic():
    m = VesselModel(P.BY_KEY["CTV"])
    ev = sum((press(0.5 + 0.3 * i, "UP") for i in range(5)), []) + [(10, "press", "LEFT"), (13, "release", "LEFT")]
    a = DS.record(m, ev, 40.0, ticks=TICKS)
    b = DS.record(VesselModel(P.BY_KEY["CTV"]), ev, 40.0, ticks=TICKS)
    assert np.array_equal(a, b)


def test_sub_steps_do_not_change_the_way():
    """The same taps with a smooth and with a hitching timer (0.5 s ticks): the same place within 1 % of the way (the
    taps land up to a tick late)."""
    m = VesselModel(P.BY_KEY["TUG"])
    ev = sum((press(0.5 + 0.3 * i, "UP", 0.0) for i in range(6)), [])            # taps
    a = DS.record(m, ev, 60.0, ticks=[1 / 60])
    b = DS.record(m, ev, 60.0, ticks=[0.5, 0.013, 0.2])
    assert math.hypot(a[-1, 1] - b[-1, 1], a[-1, 2] - b[-1, 2]) < 0.01 * a[-1, 1] + 1.0


def test_lever_stays_and_helm_returns():
    m = VesselModel(P.BY_KEY["PSV"])
    ev = sum((press(0.5 + 0.3 * i, "UP", 0.05) for i in range(5)), []) + [(20.0, "press", "LEFT"),
                                                                           (22.0, "release", "LEFT")]
    rec = DS.record(m, ev, 60.0, ticks=TICKS)
    at = lambda t: rec[np.searchsorted(rec[:, 0], t)]                          # noqa: E731
    lever = at(10.0)[C["go"]]
    assert 0.5 - 1e-9 <= lever <= 0.5 + 5 * 0.05 * 0.4 + 1e-9                  # 5 notches + what holding added
    assert at(59.0)[C["go"]] == lever                                         # stays when let go
    assert at(21.5)[C["steer"]] == pytest.approx(1.0, abs=0.01)               # 2 per second -> full after 0.5 s
    assert abs(at(23.1)[C["steer"]]) < 0.01                                   # back to the middle at 1 per second
    assert at(40.0)[C["u"]] > 0.5 * at(40.0)[C["u"]]


def test_space_stops_and_holds():
    """PSV (DP2) from cruise: Space -> crash stop, then holds the place within 1.0 m and the heading within 1°
    for 120 s (no current)."""
    m = VesselModel(P.BY_KEY["PSV"])
    s0 = m.start(0.0, 0.0, 0.3, m.u_cruise)
    rec = DS.record(m, press(1.0, "SPACE"), 300.0, start=s0, ticks=TICKS)
    hold = rec[:, C["flags"]].astype(int) & DS.FLAG_HOLD > 0
    assert hold.any()
    i0 = int(np.argmax(hold))
    t0 = rec[i0, 0]
    assert t0 < 1.0 + 1.3 * 99.8 + 10                                        # the crash stop takes ~100 s
    tail = rec[rec[:, 0] >= t0]
    d = np.hypot(tail[:, 1] - tail[0, 1], tail[:, 2] - tail[0, 2])
    assert d.max() < 1.0
    assert np.degrees(np.abs(tail[:, 3] - tail[0, 3])).max() < 1.0
    assert rec[-1, C["go"]] == 0.0                                            # the lever went to 0


def test_space_without_dp_stops():
    m = VesselModel(P.BY_KEY["CTV"])
    rec = DS.record(m, press(1.0, "SPACE"), 60.0, start=m.start(0, 0, 0, m.u_cruise), ticks=TICKS)
    assert abs(rec[-1, C["u"]]) < 0.2
    assert not (rec[:, C["flags"]].astype(int) & DS.FLAG_HOLD).any()


def _steady_turn(m, helm, spin, t=600.0, dt=0.02):
    s = m.start(0.0, 0.0, 0.0, m.u_cruise)
    c = DS.Controls(go=(m.u_cruise / m.u_top) ** 2, steer=helm, spin=spin)
    xy = []
    for i in range(int(t / dt)):
        s = m.step(s, c, dt)
        if i * dt > t - 200:
            xy.append((s.x, s.y))
    xy = np.array(xy)
    A = np.column_stack([2 * xy, np.ones(len(xy))])
    cx, cy, k = np.linalg.lstsq(A, (xy ** 2).sum(1), rcond=None)[0]
    return math.sqrt(k + cx * cx + cy * cy), s


@pytest.mark.parametrize("key", ["TUG", "CTV", "PSV", "YACHT"])
def test_steady_turn_radius_is_r_min(key):
    """Full helm (+ full spin where it has it) at cruise: the reference point's circle = limits(u).r_min within 2 %;
    helm alone = half the preset's tactical diameter within 2 %."""
    m = VesselModel(P.BY_KEY[key])
    R, s = _steady_turn(m, 1.0, 1.0 if m.w_spin > 0 else 0.0)
    assert R == pytest.approx(m.limits(s.u).r_min, rel=0.02)
    R2, _ = _steady_turn(m, 1.0, 0.0)
    assert R2 == pytest.approx(P.BY_KEY[key].turn_diameter * P.BY_KEY[key].length / 2, rel=0.02)


@pytest.mark.parametrize("key", ["TUG", "CTV", "PSV", "CLV", "YACHT"])
def test_stopping_distance_is_the_presets(key):
    """Crash stop (go = -1 at once) from cruise: the distance = stop_lengths x L within 2 %."""
    m = VesselModel(P.BY_KEY[key])
    s = m.start(0.0, 0.0, 0.0, m.u_cruise)
    while s.u > 0:
        s = m.step(s, DS.Controls(go=-1.0), 0.01)
    assert s.x == pytest.approx(P.BY_KEY[key].stop_lengths * m.length, rel=0.02)
    assert m.stop_distance(m.u_cruise) == pytest.approx(P.BY_KEY[key].stop_lengths * m.length, rel=1e-4)


@pytest.mark.parametrize("key,kn", [("CTV", 10.0), ("PSV", 8.0), ("TUG", 6.0)])
def test_cross_current_crab(key, kn):
    """A straight 1.5 km path, 0.6 m/s current across it: on the middle stretch the track stays on the path within
    0.5 m and the heading is off the path by the crab angle atan(0.6 / u) within 0.5°."""
    m = VesselModel(P.BY_KEY[key])
    tr = DS.plan(np.array([(0.0, 0.0), (1500.0, 0.0)]), m, cruise=kn * KNOT, surface=DS.Surface((0.0, 0.6)))
    mid = (tr.s > 400) & (tr.s < 1100)
    crab = np.degrees(tr.heading[mid] - 0.0)
    expect = -math.degrees(math.atan2(0.6, kn * KNOT))
    assert np.abs(tr.off[mid]).max() < 0.5
    assert crab.mean() == pytest.approx(expect, abs=0.5)


def test_piloted_follows_the_s_bend():
    drawn = np.array([(0, 0), (120, 0), (200, 40), (230, 120), (200, 190), (120, 210), (60, 260)], float)
    for key, kn, mean_max in (("TUG", 9, 5.0), ("CTV", 20, 3.0)):
        tr = DS.plan(drawn, VesselModel(P.BY_KEY[key]), cruise=kn * KNOT)
        assert np.abs(tr.off).mean() < mean_max
        assert math.hypot(tr.x[-1] - 60, tr.y[-1] - 260) < 0.15 * VesselModel(P.BY_KEY[key]).length + 5
