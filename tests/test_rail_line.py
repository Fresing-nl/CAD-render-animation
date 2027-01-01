"""Task 0904a: a track line of straights, true arcs and transitions (``core/rail_line.py``)."""

import math

import numpy as np
import pytest
import rail_nets as R

from fresing_render.core import rail_line as L


def fixed(r0=500.0, a=60.0):
    return lambda turn, room, r: (r or r0, a, a)


def test_own_sine_and_arctangent_are_exact():
    a = np.linspace(-50, 50, 20001)
    s, c = L.sincos(a)
    assert abs(s - np.sin(a)).max() < 1e-14 and abs(c - np.cos(a)).max() < 1e-14
    x, y = np.random.default_rng(1).normal(size=(2, 20000))
    assert abs(L.atan2(y, x) - np.arctan2(y, x)).max() < 1e-14


def test_corners_become_true_arcs_with_transitions():
    ln = L.from_corners([(0, 0), (500, 0), (900, 300), (1600, 300)], rule=fixed())
    assert np.allclose(ln.end[:2], (1600, 300), atol=1e-9) and abs(ln.end[2]) < 1e-12
    assert [round(b.r) for b in ln.bends] == [500, 500] and all(b.share == 1.0 for b in ln.bends)
    b = ln.bends[0]
    m = np.linspace(b.a + 60, b.b - 60, 50)
    p, _t, k = ln.at(m)
    assert np.allclose(k, 1 / 500)
    # a circle: the same distance from one middle
    mid = L.unit(ln.heading(m[0]) + math.pi / 2) * 500 + p[0]
    assert np.allclose(np.linalg.norm(p - mid, axis=1), 500, atol=1e-9)
    # the bend grows evenly along the transition, and the line has no corner anywhere
    k = ln.k(np.linspace(b.a, b.a + 60, 13))
    assert np.allclose(np.diff(k), 1 / 500 / 12)
    m = np.arange(0, ln.length, 0.5)
    h = ln.heading(m)
    assert abs(np.diff(h)).max() < 0.5 / 500 + 1e-9


def test_a_closed_ring_comes_back_to_its_beginning():
    ln = L.from_corners([(0, 0), (500, 0), (560, 300), (20, 300)], rule=fixed(120.0, 20.0), closed=True)
    assert np.allclose(ln.start[:2], ln.end[:2], atol=1e-9)
    assert abs(L.wrap(ln.start[2] - ln.end[2])) < 1e-12


def test_a_bend_without_room_is_made_smaller_not_refused():
    ln = L.from_corners([(0, 0), (100, 0), (100, 100)], [400], rule=fixed())
    assert ln.bends[0].share < 1.0 and np.allclose(ln.end[:2], (100, 100), atol=1e-9)


def test_finding_a_place_is_the_inverse_and_does_not_depend_on_the_others():
    r = np.random.default_rng(1)
    for _ in range(8):
        pts = np.cumsum(r.uniform((60, -150), (300, 150), (6, 2)), 0)
        ln = L.from_corners([tuple(v) for v in pts], [0] * 4, [(30, 30)] * 4,
                            lambda t, room, w: (min(w or 200.0, 300.0), 30.0, 30.0))
        s, o = r.uniform(0, ln.length, 300), r.uniform(-15, 15, 300)
        p = ln.side(s, o)
        m, off, past = ln.locate(p[:, 0], p[:, 1])
        assert np.abs(ln.side(m, off) - p)[past == 0].max() < 1e-9
        assert (np.abs(off) <= np.abs(o) + 1e-9)[past == 0].all()
        for i in range(0, 300, 60):                        # bit for bit the same in any window
            q = ln.locate(p[i:i + 60, 0], p[i:i + 60, 1], far=20.0)
            assert all((u[i:i + 60] == v).all() for u, v in zip((m, off, past), q))


def test_a_line_beside_keeps_its_distance_in_a_bend():
    ln = L.from_corners([(0, 0), (500, 0), (900, 300), (1600, 300)], rule=fixed())
    for o in (4.0, -4.0, 12.0):
        b = ln.beside(o)
        p, _t, _k = ln.at(np.linspace(0, ln.length, 400))
        assert abs(b.locate(p[:, 0], p[:, 1])[1] + o).max() < 2e-3
        assert np.allclose(b.end[:2], ln.side(ln.length, o), atol=2e-3)


@pytest.mark.parametrize("end", [(100, 4, 0.0), (100, 40, 0.0), (200, 200, math.pi / 2), (300, -50, 1.0),
                                 (100, 60, math.pi)])
def test_two_given_ends_are_met(end):
    ln = L.connect((0, 0, 0), end, lambda t, room, r: (r or 190.0, 0, 0))
    assert np.allclose(ln.end[:2], end[:2], atol=1e-6) and abs(L.wrap(ln.end[2] - end[2])) < 1e-9
    assert abs(ln.start[2]) < 1e-12


def test_parts_and_turned_lines_lie_on_the_line():
    ln = R.zigzag(np.random.default_rng(3), 5)
    part = ln.part(200.0, 700.0)
    m = np.linspace(0, 500, 60)
    assert np.allclose(part.at(m)[0], ln.at(m + 200.0)[0], atol=1e-9)
    back = ln.turned()
    m = np.linspace(0, ln.length, 60)
    assert np.allclose(back.at(m)[0], ln.at(ln.length - m)[0], atol=1e-8)


def test_crossings_are_found():
    a, b = L.Line(0, 0, 0, [(200, 0, 0)]), L.Line(100, -100, math.pi / 2, [(200, 0, 0)])
    got = L.cross(a, b)
    assert len(got) == 1 and np.allclose(got[0][:2], (100, 100), atol=1e-6)


def test_a_few_places_on_a_long_line_are_found_the_same():
    """``locate`` leaves out the chords that cannot be the nearest (task 0904d): the numbers stay the same to the last bit."""
    r = np.random.default_rng(3)
    p, h = [(0.0, 0.0)], 0.0
    for i in range(12):
        h += (0.5 if i % 3 else -0.8)
        p.append((p[-1][0] + 300 * np.cos(h), p[-1][1] + 300 * np.sin(h)))
    ln = L.from_corners([tuple(map(float, q)) for q in p], [0] * 11, None, lambda _t, room, _r: (250.0, 0.0, 0.0))
    P, S = ln.chords()
    for far in (1.0, 20.0, 400.0):
        for m in r.uniform(0, ln.length, 6):
            q = ln.at(float(m))[0] + r.normal(0, far, (40, 2))
            want = ln._refine(L.nearest(P, S, q[:, 0], q[:, 1])[0], q[:, 0], q[:, 1])
            for a, b in zip(ln.locate(q[:, 0], q[:, 1]), want):
                assert (a == b).all()
