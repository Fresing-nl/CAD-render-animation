"""Task 0868b: the tracks and digging chains the app makes, without Blender: whole links, closed shapes, the boom."""

import math

import numpy as np
import pytest

from fresing_render.core import chain_make as C

CHAIN = C.Spec(what=C.CHAIN)


def _edges_twice(tri) -> bool:
    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    n = int(tri.max()) + 1
    fwd = np.unique(e[:, 0] * n + e[:, 1], return_counts=True)
    back = np.unique(e[:, 1] * n + e[:, 0])
    return bool((fwd[1] == 1).all()) and np.array_equal(fwd[0], back)


def _volume(v, t) -> float:
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0)


@pytest.mark.parametrize("kind", C.KINDS)
def test_a_block_becomes_a_track_with_whole_links_and_teeth_in_its_place(kind):
    m = C.solve_block(C.Spec(kind=kind), 4.0, 0.8, 0.45)
    assert m.loop.length / m.pitch == pytest.approx(m.links, abs=1e-6)
    assert 2.0 * m.teeth * math.asin(m.pitch / (2.0 * m.radii[0])) == pytest.approx(2.0 * math.pi, abs=1e-9)
    v, t, _k = C.solid(m, C.stations(m), 0.123)
    assert v[:, 1].min() == pytest.approx(-0.4, abs=1e-6)              # on the ground the block stood on
    assert abs(v[:, 1].max() - 0.4) < 0.02
    assert abs(np.ptp(v[:, 0]) - 4.0) < 0.03 and np.ptp(v[:, 2]) == pytest.approx(0.45, abs=1e-6)


@pytest.mark.parametrize("spec", [C.Spec(kind=k) for k in C.KINDS] +
                         [C.Spec(what=C.CHAIN, pattern=p, lean=k) for p in C.PATTERNS for k in (1, -1)])
def test_every_shape_is_closed_and_turned_outwards(spec):
    """For the 3D print and the soil: each body of a shape is closed, each edge used once each way."""
    m = C.solve_block(spec, 4.0, 0.8, 0.45) if spec.what == C.TRACK else C.solve(spec, [(0, 0), (4, 0)], [0.35, 0.25], 0.2)
    for s in C.shapes(m):
        if s.v:
            v, t, _m = s.triangles()
            assert _edges_twice(t), s.name
            assert _volume(v, t) > 0.0, s.name


def test_links_hinge_on_each_other_all_the_way_round():
    m = C.solve(CHAIN, [(0, 0), (4.5, 0)], [0.35, 0.25], 0.2)
    st = C.stations(m)
    for travel in (0.0, 0.07, -3.21, 55.5):
        which, M = C.frames(m, st, travel)
        M = M[:m.links]
        ends = M[:, :3, 3] + M[:, :3, 0] * m.pitch
        d = np.linalg.norm(ends[:, None] - M[None, :, :3, 3], axis=2).min(axis=1)
        assert d.max() < 0.004 * m.pitch                               # (rigid links on arcs of the other wheel)
        assert np.allclose(np.linalg.det(M[:, :3, :3]), 1.0)


def test_a_link_keeps_its_place_and_its_teeth_as_a_closed_chain_runs():
    m = C.solve(CHAIN, [(0, 0), (4.5, 0)], [0.35, 0.25], 0.2)
    st = C.stations(m)
    a, A = C.frames(m, st, 0.999 * m.pitch)
    b, B = C.frames(m, st, 1.001 * m.pitch)
    assert (a == b).all()
    assert np.abs(A[:, :3, 3] - B[:, :3, 3]).max() < 0.01 * m.pitch      # (no jump: motion blur stays right)


def test_the_teeth_go_left_middle_right_with_a_scraper_every_sixth():
    m = C.solve(CHAIN, [(0, 0), (4.5, 0)], [0.35, 0.25], 0.2)
    seq, rows = C.sequence(m.spec, m.pitch)
    assert len(rows) == 3 and [k for k in seq if k < 3][:6] == [0, 1, 2, 0, 1, 2]
    assert [i for i, k in enumerate(seq) if k == 3] == list(range(5, len(seq), 6))
    cols = C.columns(m.spec, m.pitch)
    assert cols[list(rows[0])].max() < cols[list(rows[1])].min() <= cols[list(rows[1])].max() < cols[list(rows[2])].min()
    assert C.sequence(C.replace(m.spec, scraper=0), m.pitch)[0] == [0, 1, 2]


def test_a_longer_boom_keeps_the_pitch_and_gets_links():
    m = C.solve(CHAIN, [(0, 0), (4.5, 0)], [0.35, 0.25], 0.2)
    st = C.stations(m, [(0, 0), (1, 0)], -1.0, 2.0)
    assert st.count(0.0) == m.links
    for e in (-0.7, 0.33, 1.71):
        exact = C._loop(m.centres + np.array([(0, 0), (e, 0)]), m.radii, m.pitch)
        assert st.now(e)[2] == pytest.approx(exact.length, abs=2e-4)
        c = np.linspace(0.0, exact.length * 0.999, 400)
        assert np.linalg.norm(C.points(st, c, e) - exact.point2(c), axis=1).max() < 3e-4
        assert st.count(e) == math.ceil(exact.length / m.pitch - C.SEAM)
        lo, hi = C.fits(st, e)
        assert lo < e < hi
        for x in (lo, hi):
            assert st.now(x)[2] / m.pitch == pytest.approx(round(st.now(x)[2] / m.pitch), abs=1e-6)


def test_the_hull_for_the_soil_is_closed_convex_and_holds_every_tooth():
    m = C.solve(CHAIN, [(0, 0), (4.5, 0)], [0.35, 0.25], 0.2)
    st = C.stations(m, [(0, 0), (1, 0)], 0.0, 2.0)
    for e in (0.0, 1.3):
        v, t = C.hull(m, st, e, teeth=True)
        assert _edges_twice(t) and _volume(v, t) > 0.0
        n = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        at = np.einsum("ij,ij->i", n, v[t[:, 0]])
        p = np.concatenate([C.solid(m, st, x, e)[0] for x in (0.0, 0.05, 0.11)])
        assert (p @ n.T - at).max() < 0.012                         # (a tooth's tip between two corners)


@pytest.mark.parametrize("centres, radii, word", [
    ([(0, 0)], [0.3], "at least 2 wheels"), ([(0, 0), (0.4, 0)], [0.3, 0.3], "touch or overlap"),
    ([(0, 0), (2, 0), (4, 0)], [0.3, 0.1, 0.3], "inside the loop"), ([(0, 0), (3, 0)], [0.3, 0.0], "without a size")])
def test_what_cannot_be_made_is_said_in_words(centres, radii, word):
    with pytest.raises(C.ChainError, match=word):
        C.solve(C.Spec(), centres, radii, 0.2)


def test_a_cube_is_no_track():
    with pytest.raises(C.ChainError, match="1.6 times as long"):
        C.solve_block(C.Spec(), 1.0, 0.8, 0.4)


def test_a_wanted_size_is_met_as_near_as_whole_links_go():
    for want in (0.09, 0.14, 0.21):
        m = C.solve(C.Spec(pitch=want, width=0.5), [(0, 0), (3, 0)], [0.4, 0.35], 0.2)
        assert abs(m.pitch / want - 1.0) < 0.06 and m.spec.width == 0.5


def test_a_speed_that_falls_on_the_links():
    """Task 0920: at one link a picture a chain seems to stand still; the speed that is offered does not."""
    import numpy as np
    frames = np.arange(50) / 25.0
    p = 0.21
    assert C.strobes(frames * p * 25.0, p) and C.strobes(-frames * p * 25.0 * 1.95, p)
    assert not C.strobes(frames * 1.5, p) and not C.strobes(frames * 0.05, p) and not C.strobes(frames * 0.0, p)
    for v in (5.25, 2.0, 0.3):
        good = C.clear_speed(v, p, 25.0)
        assert 0.0 < good <= v and not C.strobes(frames * good, p)
