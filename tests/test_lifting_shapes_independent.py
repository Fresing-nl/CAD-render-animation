"""Independent tests of core/lifting_shapes.py (task 0479), worked out by hand from the brief.

Chain link (EN 818-2 proportions): inside length 3 d, inside width 1.35 d, bar d -> outside 5 d x 3.35 d x d.
Pitch = inside length = 3 d; every other link turned 90° about the chain.
"""

from __future__ import annotations

import math
from collections import Counter

import numpy as np
import pytest

from fresing_render.core import lifting_shapes as SH
from fresing_render.core import lifting_snap as SN


def _closed_and_oriented(m) -> bool:
    """Every edge used by exactly two triangles, once each way (a closed, consistently turned surface)."""
    tris = np.asarray(m.tris)
    directed = Counter()
    for a, b, c in tris:
        for e in ((a, b), (b, c), (c, a)):
            directed[(int(e[0]), int(e[1]))] += 1
    if any(v != 1 for v in directed.values()):
        return False
    return all((b, a) in directed for (a, b) in directed)


def _volume(m) -> float:
    v = np.asarray(m.verts, float)
    t = np.asarray(m.tris)
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0)


@pytest.mark.parametrize("d", [0.006, 0.010, 0.022])
def test_shapes_ind_chain_link_outside_sizes(d):
    m = SH.chain_link(d)
    lo, hi = np.asarray(m.verts).min(0), np.asarray(m.verts).max(0)
    size = hi - lo
    # outside: across (x) 1.35 d + 2 d = 3.35 d; thickness (y) d; along (z) 3 d + 2 d = 5 d
    assert size[0] == pytest.approx(3.35 * d, rel=0.02)
    assert size[1] == pytest.approx(1.0 * d, rel=0.02)
    assert size[2] == pytest.approx(5.0 * d, rel=0.02)
    # middle at 0
    assert np.allclose((hi + lo) / 2, 0.0, atol=0.02 * d)


def test_shapes_ind_chain_link_inside_ends():
    # its points top / bottom (if given) = the inner ends, 1.5 d from the middle
    d = 0.01
    m = SH.chain_link(d)
    if "top" in m.points:
        assert np.allclose(m.points["top"], [0, 0, 1.5 * d], atol=1e-9)
        assert np.allclose(m.points["bottom"], [0, 0, -1.5 * d], atol=1e-9)


def test_shapes_ind_chain_link_closed_and_volume():
    # bar centreline: straights 4 d - 2.35 d = 1.65 d (x2), ends 2 pi x 1.175 d -> 10.683 d
    # volume = pi/4 d^2 x 10.683 d = 8.390 d^3 (a faceted bar a little less)
    d = 0.01
    m = SH.chain_link(d)
    assert _closed_and_oriented(m)
    vol = _volume(m)
    assert vol > 0, "the faces point inwards"
    assert 0.85 * 8.390 * d ** 3 <= vol <= 1.03 * 8.390 * d ** 3


def test_shapes_ind_chain_along_count_and_pitch():
    d = 0.01
    Ms = SH.chain_along([0, 0, 0], [0, 0, 0.3], d)
    # 0.3 m / pitch 0.03 = 10 links
    assert len(Ms) == 10
    orig = np.array([np.asarray(M)[:3, 3] for M in Ms])
    steps = np.linalg.norm(np.diff(orig, axis=0), axis=1)
    assert np.allclose(steps, 3 * d, atol=1e-9)
    # every link's z along the chain, every other turned 90 deg about it
    for i, M in enumerate(Ms):
        M = np.asarray(M)
        assert np.allclose(M[:3, 2], [0, 0, 1], atol=1e-9)
        assert np.linalg.det(M[:3, :3]) == pytest.approx(1.0, abs=1e-9)
        if i:
            prev = np.asarray(Ms[i - 1])
            assert abs(float(np.dot(prev[:3, 0], M[:3, 0]))) < 1e-9
    # all inside the line a -> b
    assert orig[:, 2].min() >= -1e-9 and orig[:, 2].max() <= 0.3 + 1e-9


def test_shapes_ind_chain_along_slanted_line():
    d = 0.008
    a, b = np.array([1.0, 2.0, 3.0]), np.array([1.3, 2.4, 3.0])     # 0.5 m, horizontal, (0.6, 0.8, 0)
    Ms = SH.chain_along(a, b, d)
    u = (b - a) / 0.5
    # 0.5 / 0.024 = 20.8 -> 20 or 21 links
    assert len(Ms) in (20, 21)
    for M in Ms:
        M = np.asarray(M)
        assert np.allclose(M[:3, 2], u, atol=1e-9)
        off = M[:3, 3] - a
        assert np.linalg.norm(off - np.dot(off, u) * u) < 1e-9       # on the line


def test_shapes_ind_chain_along_phase_moves_links():
    d = 0.01
    m0 = [np.asarray(M)[:3, 3] for M in SH.chain_along([0, 0, 0], [0, 0, 0.3], d)]
    m1 = [np.asarray(M)[:3, 3] for M in SH.chain_along([0, 0, 0], [0, 0, 0.3], d, phase=0.01)]
    z0 = sorted(p[2] for p in m0)
    z1 = sorted(p[2] for p in m1)
    # every link 10 mm further on (mod the pitch): the sets of positions differ by 0.01 mod 0.03
    frac0 = {round(z % 0.03, 6) for z in z0}
    frac1 = {round(z % 0.03, 6) for z in z1}
    assert len(frac0) == 1 and len(frac1) == 1
    assert (next(iter(frac1)) - next(iter(frac0))) % 0.03 == pytest.approx(0.01, abs=1e-6)


def test_shapes_ind_chain_tube():
    d, L = 0.01, 1.0
    t = SH.chain_tube(L, d)
    v = np.asarray(t.verts)
    assert v[:, 2].min() == pytest.approx(0.0, abs=1e-9) and v[:, 2].max() == pytest.approx(L, abs=1e-9)
    # cross-section 3.35 d x d turning 90 deg every pitch: never wider than 3.35 d / 2 from the axis
    r = np.hypot(v[:, 0], v[:, 1])
    assert r.max() <= math.hypot(3.35 * d / 2, d / 2) + 1e-9
    assert np.abs(v[:, 0]).max() == pytest.approx(3.35 * d / 2, rel=0.02)
    along = np.asarray(t.attrs["along"])
    assert along.shape == (len(v),)
    assert np.allclose(along, v[:, 2], atol=1e-6)


def test_shapes_ind_moved():
    m = SH.chain_link(0.01)
    M = np.eye(4)
    M[:3, 3] = [1.0, 2.0, 3.0]
    c, s = math.cos(0.3), math.sin(0.3)
    M[:3, :3] = [[c, -s, 0], [s, c, 0], [0, 0, 1]]
    mm = m.moved(M)
    want = np.asarray(m.verts) @ M[:3, :3].T + M[:3, 3]
    assert np.allclose(mm.verts, want, atol=1e-12)
    for k, p in m.points.items():
        assert np.allclose(mm.points[k], M[:3, :3] @ np.asarray(p) + M[:3, 3], atol=1e-12)
    assert np.array_equal(np.asarray(mm.tris), np.asarray(m.tris))
    assert np.allclose(m.verts, SH.chain_link(0.01).verts)        # the original untouched


def test_shapes_ind_items_are_clean_meshes():
    items = SH.items()
    assert len(items) >= 10
    for name, m in items.items():
        v = np.asarray(m.verts, float)
        t = np.asarray(m.tris)
        assert v.ndim == 2 and v.shape[1] == 3 and np.isfinite(v).all(), name
        assert t.ndim == 2 and t.shape[1] == 3 and np.issubdtype(t.dtype, np.integer), name
        assert t.min() >= 0 and t.max() < len(v), name
        a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
        area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
        assert (area > 1e-12).all(), f"{name}: {int((area <= 1e-12).sum())} triangles of no area"
        # sizes of lifting gear: nothing bigger than 2 m
        assert (v.max(0) - v.min(0)).max() < 2.0, name


def test_shapes_ind_shackle_pin_and_crown():
    s = SN.Shackle.of_wll(4.75)
    m = SH.shackle_of(4.75)
    assert np.allclose(m.points["pin"], 0.0, atol=1e-9)
    crown = np.asarray(m.points["crown"])
    # crown along +z, one inside length (83.3 mm) from the pin's axis, as the snap puts it
    assert abs(crown[0]) < 1e-9 and abs(crown[1]) < 1e-9
    assert crown[2] == pytest.approx(s.inside, rel=0.02)
    v = np.asarray(m.verts)
    # the pin along x reaches past the jaw on both sides; the bow beyond the crown by its bar
    assert v[:, 0].max() >= s.jaw / 2 and v[:, 0].min() <= -s.jaw / 2
    assert v[:, 2].max() >= s.inside


def test_shapes_ind_shackle_grows_with_wll():
    sizes = [np.ptp(np.asarray(SH.shackle_of(t).verts), axis=0).max() for t in (2.0, 4.75, 12.0, 35.0)]
    assert sizes == sorted(sizes) and sizes[0] < sizes[-1]


def test_shapes_ind_master_link_points():
    bar, Lin, Win = 0.016, 0.110, 0.060
    m = SH.master_link(bar, Lin, Win)
    top, bot = np.asarray(m.points["top"]), np.asarray(m.points["bottom"])
    assert np.linalg.norm(top - bot) == pytest.approx(Lin, rel=1e-6)
    assert top[2] > bot[2]
    v = np.asarray(m.verts)
    assert np.ptp(v[:, 2]) == pytest.approx(Lin + 2 * bar, rel=0.02)
    assert np.ptp(v[:, 0]) == pytest.approx(Win + 2 * bar, rel=0.02)
    assert _closed_and_oriented(m)


def test_shapes_ind_hoist_body_below_seat():
    m = SH.hoist(0.60, 5.0)
    v = np.asarray(m.verts)
    out = np.asarray(m.points["out"])
    # the top hook's seat at 0, the body below; the load chain leaves above the bottom hook (headroom 0.60 m)
    assert -0.60 < out[2] < 0.0
    assert v[:, 2].min() > -0.60
    assert v[:, 2].max() > 0.0          # the top hook reaches above its seat
    assert "hand" in m.points
    lv = SH.hoist(0.38, 3.0, kind="lever_hoist")
    assert "lever" in lv.points


def test_shapes_ind_beam_clamp_round_the_flange():
    b, tf = 0.150, 0.015
    m = SH.beam_clamp(b, tf)
    v = np.asarray(m.verts)
    eye = np.asarray(m.points["eye"])
    assert eye[2] < 0.0
    # its jaws reach over both flange edges (beam along x: edges at y = +-0.075) and above the flange's top
    assert v[:, 1].max() >= b / 2 and v[:, 1].min() <= -b / 2
    assert v[:, 2].max() >= tf


def test_shapes_ind_eye_bolt():
    m = SH.eye_bolt(0.020)
    v = np.asarray(m.verts)
    assert np.asarray(m.points["eye"])[2] > 0.0
    assert v[:, 2].min() < 0.0          # the shank below the collar
    # the eye in the y-z plane: thin along x compared with y
    above = v[v[:, 2] > 0.02]
    assert np.ptp(above[:, 0]) < np.ptp(above[:, 1])


def test_shapes_ind_hook_seat_at_zero():
    m = SH.hook(0.010)
    v = np.asarray(m.verts)
    top = np.asarray(m.points["top"])
    assert top[2] > 0.0
    if "seat" in m.points:
        assert np.allclose(m.points["seat"], 0.0, atol=1e-9)
    assert v[:, 2].min() < 0.0          # the hook's bowl below its seat
