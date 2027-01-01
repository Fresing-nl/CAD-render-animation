"""The tight line of a sling round a hull (task 0889e), measured on shapes it did not see before: it never cuts the hull, bends only where it touches, and no
shorter line exists. (``bpy`` only brings ``mathutils`` for the package.)"""
from __future__ import annotations

SECS = 8      # until a run has recorded it (task 1022)

import math

import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core.vehicles import slings                                                 # noqa: E402


def tube(n, long, f):
    """A closed skin along x: ``f(s)`` = the ring's points (y, z), s 0 … 1."""
    R = np.array([[(s * long, *p) for p in f(s)] for s in np.linspace(0, 1, n)])
    k = R.shape[1]
    T = [t for i in range(n - 1) for j in range(k) for t in ((i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k), (i * k + j, (i + 1) * k + (j + 1) % k, (i + 1) * k + j))]
    return R.reshape(-1, 3), np.array(T)


def ring(w, d, z=0.0, n=24, p=2.0):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    return [(w / 2 * np.sign(math.cos(t)) * abs(math.cos(t)) ** (2 / p), z + d / 2 * np.sign(math.sin(t)) * abs(math.sin(t)) ** (2 / p)) for t in a]


def outside(line, P):
    """The deepest a point of ``P`` lies on the wrong side (above the line's loop is free): metres the line cuts into the shape."""
    L, deep = np.asarray(line), 0.0
    for a, b in zip(L, L[1:]):
        d = (b - a) / max(np.linalg.norm(b - a), 1e-12)
        n = np.array([-d[1], d[0]])                                 # from left to right, the hull on its other side
        deep = max(deep, float(((P - a) @ n).max()))
    return deep


def test_round_a_circle_it_is_as_long_as_geometry_says():
    r, h = 1.5, 4.0
    P = np.array(ring(2 * r, 2 * r, n=4000))
    L = slings.taut(P, (3.0, h), (-3.0, h))
    D = math.hypot(3.0, h)
    turn = math.pi + 2 * (math.atan2(4.0, 3.0) - math.acos(r / D))  # the arc under the circle, between the two points where it leaves it
    assert slings.length(L) == pytest.approx(2 * math.sqrt(D * D - r * r) + r * turn, rel=1e-3)
    assert outside(L, P) < 1e-6 and L[:, 1].min() == pytest.approx(-r, abs=1e-3)
    assert tuple(L[0]) == (3.0, h) and tuple(L[-1]) == (-3.0, h)


@pytest.mark.parametrize("seed", range(40))
def test_no_hull_is_cut(seed):
    g = np.random.default_rng(seed)
    w, d, p, long = g.uniform(1, 12), g.uniform(.6, 6), g.uniform(1.2, 6), g.uniform(6, 40)
    keel, rise = g.uniform(0, .5 * d), g.uniform(0, .6)

    def f(s):
        k = .15 + .85 * math.sin(math.pi * min(1, s * 1.4 + .15) / 1) ** 2 if s * 1.4 + .15 < .5 else .35 + .65 * (1 - max(0, s - .6) ** 2 * 3)
        q = ring(w * k, d, d / 2 + rise * s, p=p)
        i = int(np.argmin([z for _y, z in q]))
        q[i] = (q[i][0], q[i][1] - keel)
        return q
    V, T = tube(30, long, f)
    hang = V[:, 2].max() + g.uniform(.2, 3)
    yb = w / 2 + g.uniform(.1, 1.5)
    n = int(g.integers(1, 9))
    lo, hi = .1 * long, .9 * long
    xs = slings.places(V, T, n, lo, hi)
    assert len(xs) == n and all(lo - 1e-3 <= x <= hi + 1e-3 for x in xs) and xs == sorted(xs, reverse=True)
    for q in slings.fit(V, T, xs, (yb, hang), (-yb, hang), .2, .014):
        L, P = np.array(q["line"]), slings.section(V, T, q["x"] - .1, q["x"] + .1)
        assert q["touches"] and len(L) <= 24
        assert outside(L, P) < .012                                  # as much as thinning may take off
        assert abs(q["length"] - slings.length(L)) < .004
        near = [np.linalg.norm(P - c, axis=1).min() for c in L[1:-1]]
        H = slings._hull(P)
        assert all(m < .05 or min(_off(c, H)) < .03 for m, c in zip(near, L[1:-1]))     # it bends only on the hull
        d1 = np.diff(L, axis=0)
        turn = np.cross(np.c_[d1[:-1], np.zeros(len(d1) - 1)], np.c_[d1[1:], np.zeros(len(d1) - 1)])[:, 2]
        assert (turn < 1e-6).all()                                 # always round the same way: nothing shorter


def _off(c, H):
    for a, b in zip(H, np.roll(H, -1, 0)):
        d = b - a
        yield np.linalg.norm(c - a - d * np.clip((c - a) @ d / max(d @ d, 1e-12), 0, 1))


def test_what_stands_on_deck_is_not_in_the_way():
    P = np.array(ring(4, 2) + [(0, 9.0), (1.0, 8.0)])               # a mast
    assert slings.length(slings.taut(P, (3, 3), (-3, 3))) == pytest.approx(slings.length(slings.taut(np.array(ring(4, 2)), (3, 3), (-3, 3))))


def test_with_nothing_under_it_the_line_is_straight():
    assert slings.taut(np.zeros((0, 2)), (2, 3), (-2, 3)).tolist() == [[2, 3], [-2, 3]]
    assert not len(slings.section(np.zeros((3, 3)), np.zeros((0, 3), int), 0, 1))


def test_corners_for_drawing_stay_close():
    L = [(3, 3), (2.4, 0), (-2.4, 0), (-3, 3)]
    R = slings.round_corners(L, .12)
    assert len(R) > 8 and all(min(_off(np.array(c), np.array(L))) < .12 for c in R)
    assert tuple(R[0]) == (3, 3) and tuple(R[-1]) == (-3, 3)
