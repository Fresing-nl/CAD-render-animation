"""Task 0491: a hang-off beside the lay line lays its cable onto the seabed in an arc of the cable's smallest bend
radius (``core.catenary.hang(turn_r=)``), not at a corner where the touch-down meets the lay line (0408's open point 2:
18.9° there), and a hang-off with more cable than it can hang (PILED) lays the extra in its bight after that arc. No
Blender.

What is checked on the drawn line (sampled densely): its length, both ends, it lies on the seabed from the touch-down,
no corner anywhere (≤ 1° between pieces of ~1 cm), never tighter than the bend radius on the seabed, the arc ends on the
lay line, no piled points (equal steps of arc length are equal steps along the line); without ``turn_r`` everything as
before; the arc grows smoothly from nothing as the hang-off moves off the line.
"""

import math

import numpy as np
import pytest

from fresing_render.core import catenary as C

U = np.array([-1.0, 0.0, 0.0])          # laid aft (−x)
ZB = -20.0                              # the cable's middle on the seabed
S = np.array([-30.0, 0.0, ZB])


def solve(T, L, R, **extra):
    res = C.hang(np.array([T], dtype=float), S, U, ZB, np.array([L], dtype=float), turn_r=R)
    for key, v in extra.items():
        res[key] = np.array([v], dtype=float)
    return res


def dense(res, n=20001):
    lam = np.linspace(0.0, float(res["L"][0]), n)
    return lam, C.points(res, lam[None])[0]


def turns(p):
    """(turn between successive pieces (rad), radius there) of a polyline."""
    v = np.diff(p, axis=0)
    ln = np.linalg.norm(v, axis=1)
    k = ln > 1e-9
    u, ln = v[k] / ln[k, None], ln[k]
    ang = np.arccos(np.clip((u[1:] * u[:-1]).sum(1), -1.0, 1.0))
    return ang, 0.5 * (ln[1:] + ln[:-1]) / np.maximum(ang, 1e-300)


BESIDE = [
    # T (beside the lay line), L, R: hanging and touching down; nearly over the line; far off it; a short hang
    ((10.0, 5.0, ZB + 30.0), 62.0, 1.2),
    ((10.0, 0.3, ZB + 30.0), 62.0, 1.2),
    ((10.0, 12.0, ZB + 10.0), 55.0, 3.0),
    ((10.0, 2.0, ZB + 2.0), 41.0, 1.2),
]


@pytest.mark.parametrize("T, L, R", BESIDE)
def test_beside_the_line_it_lies_down_in_an_arc(T, L, R):
    res = solve(T, L, R)
    assert int(res["kind"][0]) == C.NORMAL
    lam, p = dense(res)
    assert np.linalg.norm(p[0] - np.array(T)) < 1e-6 and np.linalg.norm(p[-1] - S) < 1e-6
    assert float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum()) == pytest.approx(L, abs=2e-3)
    ang, rad = turns(p)
    assert math.degrees(float(ang.max())) < 1.0                     # no corner (before: 18.9–76°)
    on = lam >= float(res["suspended"][0]) + 1e-9                   # the seabed part, from the touch-down on
    assert np.abs(p[on, 2] - ZB).max() < 1e-9
    _a, r_bed = turns(p[on])
    assert float(r_bed.min()) >= R * 0.99, float(r_bed.min())
    # the arc turns by turn_phi onto the line and ends on it; from there straight to S
    phi, Rr = float(res["turn_phi"][0]), float(res["turn_R"][0])
    assert 0.0 < phi <= math.pi / 2 + 1e-9 and Rr == pytest.approx(R)
    beyond = lam - float(res["suspended"][0])
    after = beyond > float(res["turn_len"][0]) + 1e-6
    assert np.abs(p[after, 1]).max() < 1e-6
    # no piled points: equal steps of arc length are equal steps along the line on the seabed
    step = np.linalg.norm(np.diff(p[on], axis=0), axis=1)
    assert step.min() > 0.99 * (lam[1] - lam[0])


def test_without_a_bend_radius_nothing_changes():
    """``turn_r`` 0 (every caller before 0491, and a cable with no sea bend) gives exactly what it gave: the corner."""
    for T, L, _R in BESIDE:
        old = C.hang(np.array([T], dtype=float), S, U, ZB, np.array([L], dtype=float))
        new = solve(T, L, 0.0)
        for key, v in old.items():
            assert np.array_equal(np.asarray(v), np.asarray(new[key])), key
        assert new["turn_len"][0] == 0.0
        ang, _r = turns(dense(new)[1])
        if T[1] >= 2.0:                                              # (0408's open point 2: the corner at the TDP)
            assert math.degrees(float(ang.max())) > 5.0


def test_over_the_line_no_arc():
    res = solve((10.0, 0.0, ZB + 30.0), 62.0, 1.2)
    assert res["turn_len"][0] == 0.0 and res["turn_phi"][0] == 0.0


def test_the_arc_grows_smoothly_as_the_hang_off_moves_off_the_line():
    """The hang-off moved sideways in 1 mm steps: the drawn line moves by about that (no jump between "over the line"
    and "beside it")."""
    lam = np.linspace(0.0, 62.0, 3001)[None]
    prev = None
    worst = 0.0
    for y in np.arange(0.0, 0.6, 0.001):
        p = C.points(solve((10.0, y, ZB + 30.0), 62.0, 1.2), lam)[0]
        if prev is not None:
            worst = max(worst, float(np.linalg.norm(p - prev, axis=1).max()))
        prev = p
    assert worst < 0.01, worst


def test_piled_beside_the_line_lays_its_extra_after_the_arc():
    """More cable than the hang-off can hang (PILED): the arc onto the line, then the bight of task 0248 – one smooth
    line, no tighter than its bend radius, its length kept, no piled points (before: the touch-down met the line at a
    61° corner, 1.2 cm tight)."""
    R = 1.2
    res = solve((10.0, 3.0, ZB + 10.0), 60.0, R, r_min=R)
    assert int(res["kind"][0]) == C.PILED
    lam, p = dense(res, 60001)
    assert np.linalg.norm(p[0] - np.array([10.0, 3.0, ZB + 10.0])) < 1e-6 and np.linalg.norm(p[-1] - S) < 1e-6
    assert float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum()) == pytest.approx(60.0, abs=2e-3)
    ang, _r = turns(p)
    assert math.degrees(float(ang.max())) < 2.0
    on = lam >= float(res["suspended"][0]) + 1e-9
    assert np.abs(p[on, 2] - ZB).max() < 1e-9
    _a, r_bed = turns(p[on])
    assert float(r_bed.min()) >= R * 0.99, float(r_bed.min())
    step = np.linalg.norm(np.diff(p[on], axis=0), axis=1)
    assert step.min() > 0.99 * (lam[1] - lam[0])
    assert res["turn_len"][0] > 0.0 and C.bight(res)["length"][0] > 0.0
    # without the radius: the corner of before
    old = solve((10.0, 3.0, ZB + 10.0), 60.0, 0.0, r_min=R)
    ang, _r = turns(dense(old, 60001)[1])
    assert math.degrees(float(ang.max())) > 30.0


def test_many_moments_are_the_one_moment_answers():
    T = np.array([t for t, _L, _R in BESIDE[:2]] + [(10.0, 3.0, ZB + 10.0)], dtype=float)
    L = np.array([62.0, 62.0, 60.0])
    many = C.hang(T, S, U, ZB, L, turn_r=1.2)
    for i in range(3):
        one = C.hang(T[i:i + 1], S, U, ZB, L[i:i + 1], turn_r=1.2)
        for key in ("kind", "a", "suspended", "laid", "turn_phi", "turn_R", "turn_len", "tdp"):
            assert np.allclose(np.asarray(many[key])[i], np.asarray(one[key])[0], rtol=1e-9, atol=1e-9), key
