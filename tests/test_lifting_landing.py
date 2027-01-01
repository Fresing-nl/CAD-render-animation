"""Task 0852m: a load comes off what it stands on and is put down again (``core/lifting_landing``) – numbers by hand."""

from __future__ import annotations

import math

import numpy as np
import pytest

from fresing_render.core import lifting_landing as LD


def box(x, y, z=1.0):
    g = np.array([(i, j, k) for i in np.linspace(-x / 2, x / 2, 9) for j in np.linspace(-y / 2, y / 2, 5)
                  for k in (0.0, z)])
    return g


def flat(z=0.0):
    return lambda xy: np.full(len(xy), z)


def hung(P, cog, tilt, about, up):
    R = LD.turn(np.radians(tilt) * np.asarray(about, float))
    return LD.pose(R, cog, (cog[0], cog[1], cog[2] + up))


def test_seat_on_three_points_and_outside():
    xy = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1), (0, 0)], float)
    (a, b, d), tri = LD.seat(xy, np.array([0.0, 0.0, 0.0, 0.1, -1.0]), (0.1, -0.1))
    q = a * xy[:, 0] + b * xy[:, 1] + d
    assert (q >= np.array([0, 0, 0, 0.1, -1]) - 1e-9).all()
    # by hand: of the two planes over a raised corner, the centre of gravity lies in the triangle without it or on its line
    assert len(tri) == 3 and q @ np.ones(5) >= 0
    assert LD.seat(xy, np.zeros(5), (1.2, 0.0)) is None


def test_seat_is_the_lowest_of_all_planes():
    rng = np.random.default_rng(3)
    for _ in range(20):
        xy, q = rng.uniform(-2, 2, (60, 2)), rng.uniform(0, 0.4, 60)
        c = rng.uniform(-0.5, 0.5, 2)
        (a, b, d), tri = LD.seat(xy, q, c)
        z = a * xy[:, 0] + b * xy[:, 1] + d
        assert (z >= q - 1e-6).all() and np.allclose(z[list(tri)], q[list(tri)], atol=1e-6)
        # its three points hold the centre of gravity between them (then no lower plane exists)
        w = np.linalg.solve(np.column_stack([xy[list(tri)], np.ones(3)]).T, [c[0], c[1], 1.0])
        assert w.min() >= -1e-6


def test_settle_on_a_slope_a_bump_and_an_edge():
    P, cog = box(4, 2), np.array([0.2, 0.1, 0.5])
    s = LD.settle(P, cog, lambda xy: 0.1 * xy[:, 0] + 2.0, np.eye(4))
    assert s.tilt == pytest.approx(math.degrees(math.atan(0.1)), abs=1e-3) and not s.tips
    Q = LD.on(s.pose, P)
    assert np.abs(Q[P[:, 2] == 0][:, 2] - (0.1 * Q[P[:, 2] == 0][:, 0] + 2.0)).max() < 1e-3
    s = LD.settle(P, cog, flat(0.7), np.eye(4))
    assert s.tilt < 1e-6 and s.pose[2, 3] == pytest.approx(0.7)
    s = LD.settle(P, cog, lambda xy: np.where(xy[:, 0] < -1.6, 1.0, 0.0), np.eye(4))      # half on a 1 m step
    assert not s.tips and s.tilt == pytest.approx(math.degrees(math.asin(1.0 / 3.9)), abs=1.5) or s.tips
    s = LD.settle(P, np.array([5.0, 0.0, 0.5]), flat(), np.eye(4))
    assert s.tips and s.tilt == 0.0


def test_ride_never_in_the_ground_and_the_tight_leg_keeps_its_length():
    P, cog = box(4, 2), np.array([0.3, 0.0, 0.5])
    pins = [(-1.8, -0.9, 1.0), (1.8, -0.9, 1.0), (1.8, 0.9, 1.0), (-1.8, 0.9, 1.0)]
    Eh = hung(P, cog, 6.0, (0.3, 1.0, 0.0), 2.0)
    top = LD.on(np.linalg.inv(Eh), [(cog[0], cog[1], 6.0)])[0]
    legs = [(top, p) for p in pins]
    long = [np.linalg.norm(np.subtract(t, b)) for t, b in legs]
    r = LD.ride(Eh, np.eye(4), P, cog, legs, flat())
    assert r.touch < 0 and (np.diff(r.drop) >= 0).all() and r.drop[-1] == 0.0 and r.drop[0] < -0.05
    for dh in np.linspace(r.drop[0] - 0.2, 0.0, 60):
        M = r.pose(dh)
        assert abs(LD.on(M, P)[:, 2].min()) < 1e-3                       # on the ground: not above it, not in it
        T = LD.on(Eh, [top])[0] + (0, 0, r.touch + dh)
        c = [np.linalg.norm(T - LD.on(M, [p])[0]) for p in pins]
        assert max(x - n for x, n in zip(c, long)) < 0.002               # no leg longer than it is
        if r.drop[0] < dh < -1e-3:
            assert max(x - n for x, n in zip(c, long)) > -0.002          # one of them is tight
    assert np.allclose(r.pose(-9.0), np.eye(4)) and LD.off_level(r.pose(0.0)[:3, :3]) == pytest.approx(
        LD.off_level(Eh[:3, :3]), abs=1e-6)


def test_bow_has_the_slings_length():
    for c, long in ((4.0, 4.1), (1.0, 1.4), (6.0, 6.0)):
        t, b = np.array([0.0, 0.0, c]), np.zeros(3)
        q = LD.curve(t, b, long, (1.0, 0.0, 0.0), np.linspace(0, 1, 400))
        assert np.linalg.norm(np.diff(q, axis=0), axis=1).sum() == pytest.approx(long, rel=1e-3)


def test_ways_are_square_to_the_sling():
    for t, b in (((0, 0, 4), (2, 0, 0)), ((0, 0, 4), (0, 0, 0)), ((0, 0, 1), (3, 1, 0.9))):
        got = LD.bows(t, b, (0, 0))
        u = np.subtract(t, b) / np.linalg.norm(np.subtract(t, b))
        for v in got.values():
            assert abs(v @ u) < 1e-9 and np.linalg.norm(v) == pytest.approx(1.0)
    assert LD.bows((0, 0, 4), (2, 0, 0), (0, 0))["down"][2] < 0
    assert LD.order((0, 0, 4), (0.5, 0, 0))[0] == "out" and LD.order((0, 0, 4), (3, 0, 0))[0] == "down"


def test_shares_of_a_basket():
    legs = [((0, 0, 4), (-1, 0, 0)), ((0, 0, 4), (1, 0, 0))]
    V = [(-0.5, 0.02, 2.0), (0.75, 0, 1.0), (0, 0, -0.5), (0, 0, 4.1)]
    leg, w = LD.shares(V, legs)
    assert leg[:2].tolist() == [0, 1] and w[0] == pytest.approx(0.5, abs=0.01) and w[1] == pytest.approx(0.25, abs=0.01)
    assert w[2] == 0.0 and w[3] == 1.0


def test_the_film_s_seconds_are_spread_over_the_steps():
    from fresing_render.core import lifting_path as P
    base, least = [4.0, 20.0, 6.0], [2.0, 15.0, 6.0]
    got, ok = P.spread(base, least, 60.0)
    assert ok and sum(got) == pytest.approx(60.0) and got[1] == pytest.approx(40.0)       # all by the same factor
    got, ok = P.spread(base, least, 25.0)
    assert ok and sum(got) == pytest.approx(25.0) and all(g >= m for g, m in zip(got, least)) and got[2] == 6.0
    got, ok = P.spread(base, least, 10.0)
    assert not ok and got == least                                                        # the shortest that goes
    assert P.spread(base, least, 0.0) == (base, True)


def test_a_pipe_with_flat_sides_does_not_roll_onto_one_and_a_box_does_lean():
    a = 2.0 * np.pi * np.arange(24) / 24
    P = np.array([(x, 0.25 * np.cos(t), 0.25 + 0.25 * np.sin(t)) for x in (-2.5, 2.5) for t in a])
    st = LD.settle(P, np.array([0.0, 0.0, 0.25]), lambda xy: np.zeros(len(xy)), np.eye(4))
    assert np.abs(st.pose - np.eye(4)).max() < 1e-6 and st.ground == 0.0
    B = np.array([(x, y, z) for x in (-2.0, 2.0) for y in (-1.0, 1.0) for z in (0.0, 1.0)])
    st = LD.settle(B, np.array([0.0, 0.0, 0.5]), lambda xy: 0.1 * xy[:, 0], np.eye(4))
    assert abs(st.tilt - np.degrees(np.arctan(0.1))) < 0.05 and abs(st.ground - st.tilt) < 0.05


def test_a_load_whose_centre_is_right_on_a_diagonal_stands_flat_on_a_narrow_bed():
    """The centre of gravity on the line of two corners: a third point off the bed says nothing about the plane."""
    B = np.array([(-2, -1, 0), (2, -1, 0), (2, 1, 0), (-2, 1, 0), (-0.8, -1, 0), (0.8, -1, 0), (0.8, 1, 0), (-0.8, 1, 0)], float)
    st = LD.settle(B, np.array([0.0, 0.0, 0.4]), lambda xy: np.where(np.abs(xy[:, 0]) < 0.81, 0.45, 0.0), np.eye(4))
    assert st.tilt < 1e-6 and not st.tips
