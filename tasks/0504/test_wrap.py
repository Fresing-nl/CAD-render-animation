"""Task 0504: checks of the prototype against hand cases (run: ~/venv/bin/python -m pytest -q tasks/0504/test_wrap.py).
Not part of the app's suite (findings only)."""

from __future__ import annotations

import math
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import models as M          # noqa: E402
import rig as R             # noqa: E402
import wrap as W            # noqa: E402

G = 9.80665


def circle(r, n=96):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    return np.c_[np.cos(a), np.sin(a)] * r


def test_natural_choke_is_120_degrees_whatever_the_friction():
    cur = W.Curve(circle(0.3), 0.01)
    for mu in (0.0, 0.15, 0.3):
        w = W.choke(cur, np.array([0.0, 2.5]), None, mu=mu)
        assert w.choke_angle == pytest.approx(120.0, abs=0.5)
        assert w.k == pytest.approx(1.0, abs=0.01)
        # the three pulls 120° apart: the eye's two strands open 120° -> it wraps 300° round
        assert w.wrap_angle == pytest.approx(300.0, abs=3.0)


def test_choke_put_off_to_the_side_closes_its_angle_or_slides():
    cur = W.Curve(circle(0.3), 0.01)
    held = W.choke(cur, np.array([0.0, 2.5]), 45.0, mu=0.25)
    assert held.slid == 0.0 and held.choke_angle < 90.0          # friction holds it there: derated
    free = W.choke(cur, np.array([0.0, 2.5]), 45.0, mu=0.0)
    assert free.slid == pytest.approx(45.0, abs=1.0) and free.choke_angle == pytest.approx(120.0, abs=0.5)


def test_basket_legs_are_tangent_and_symmetric():
    R0, D = 0.3, 2.0
    cur = W.Curve(circle(R0), 0.0)
    w = W.basket(cur, np.array([0.0, D]))
    a, b = w.legs
    # tangent: the radius is square to the leg at each tangent point
    for t in (a, b):
        assert abs(float(t @ (np.array([0.0, D]) - t))) < 0.02 * R0 * D
    assert a[1] == pytest.approx(b[1], abs=1e-3) and a[0] == pytest.approx(-b[0], abs=1e-3)
    assert w.wrap_angle == pytest.approx(180.0 + 2 * math.degrees(math.asin(R0 / D)), abs=4.0)


def test_corners_round_and_sharp():
    V, T, _ = M.pipe()
    sec = W.section(V, T, np.array([0.0, 0.0, 0.61]))
    cs = W.corners(sec.hull)
    assert len(cs) == 1 and cs[0].radius == pytest.approx(0.305, rel=0.05)
    V, T, _ = M.box_beam()
    sec = W.section(V, T, np.array([0.0, 0.0, 0.30]))
    cs = W.corners(sec.hull)
    assert len(cs) == 4 and all(c.radius < 0.002 for c in cs)
    V, T, _ = M.box_beam(chamfer=0.02)
    sec = W.section(V, T, np.array([0.0, 0.0, 0.30]))
    assert all(c.radius < 0.005 for c in W.corners(sec.hull))   # a chamfer is no round (makers say so)


def test_axis_follows_the_bend_of_a_spool():
    V, T, _ = M.spool()
    for spot, want in (((-1.7, 0.0, 0.503), (1, 0, 0)), ((2.5, 1.55, 0.503), (0, 1, 0))):
        sec = W.section(V, T, np.array(spot))
        assert abs(float(sec.n @ np.array(want))) > 0.995
        assert np.ptp(sec.hull, axis=0).max() == pytest.approx(0.406, abs=0.01)


def test_section_only_round_the_spot():
    # two pipes side by side in ONE mesh (a merged object): the section keeps the one clicked
    V1, T1, _ = M.pipe(length=3.0)
    V2, T2, _ = M.pipe(length=3.0)
    V2 = V2 + np.array([0.0, 1.0, 0.0])
    V = np.vstack([V1, V2])
    T = np.vstack([T1, T2 + len(V1)])
    sec = W.section(V, T, np.array([0.0, 0.0, 0.61]))
    assert np.ptp(sec.hull, axis=0).max() == pytest.approx(0.61, abs=0.01)


def test_hang_forces_add_up():
    V, T, info = M.pipe(length=2.6)
    mass = 186.0 * 2.6
    e = R.End("A", V, T, np.array([0.0, 0.0, 0.61]), "basket", R.round_sling(3.0, 2.6))
    res = R.solve([e], mass, info["cog"], np.array([0.0, 0.0, 3.2]))
    up = sum(lg.force * (lg.top - lg.bottom)[2] / np.linalg.norm(lg.top - lg.bottom) for lg in res.hang.legs)
    assert up / G == pytest.approx(mass, rel=1e-3)
    assert abs(res.hang.tilts[0]) < 0.5


def test_ratings():
    assert W.choke_share(130) == 1.0 and W.choke_share(100) == 0.87 and W.choke_share(70) == 0.74
    assert W.choke_share(45) == 0.62 and W.choke_share(10) == 0.49
    assert W.chain_edge_share(0.030, 0.010) == 1.0 and W.chain_edge_share(0.015, 0.010) == 0.7
    assert W.chain_edge_share(0.005, 0.010) == 0.5
    r = W.rate_wrap("round_sling", 3000.0, "basket", [3.0, 3.0])
    assert r.wll == pytest.approx(6000.0)
    r = W.rate_wrap("round_sling", 3000.0, "basket", [20.0, 20.0], round_load=True)
    assert r.wll == pytest.approx(4200.0) and any(s == "amber" for s, _ in r.checks)
    r = W.rate_wrap("round_sling", 3000.0, "basket", [20.0, 20.0], round_load=True, double=True)
    assert not any(s == "amber" for s, _ in r.checks)
    r = W.rate_wrap("round_sling", 2000.0, "choke", [0.0], 100.0)
    assert r.wll == pytest.approx(2000.0 * 0.8 * 0.87)
    r = W.rate_wrap("chain", 3150.0, "basket", [0.0, 0.0])
    assert any(s == "red" for s, _ in r.checks)
    for _, words in r.checks:
        assert "safe" not in words.lower()
