"""How a laid cable is packed for drawing (task 0870b, ``core/ground_cable.py``). No Blender."""

import numpy as np
import pytest

from fresing_render.core import ground_cable as G
from fresing_render.core import land_lay as L
from tests.test_land_lay import cables, guide, poses, turned_way


def _film(**kw):
    x, y, a = turned_way(500, 0.12, 15.0)
    depth = np.interp(np.arange(500), [100, 250], [1.0, 2.2])
    return L.lay(poses(x, y, a), cables(**{k: v for k, v in kw.items() if k != "lay"}), guide(), depth=depth, **kw.get("lay", {}))


@pytest.mark.parametrize("kw", [{}, {"ahead": 30.0}, {"lay": {"behind": 0.0}}, {"ahead": 12.0, "lay": {"behind": 1.0}}])
def test_every_picture_is_the_core_s_cable(kw):
    lay = _film(**kw)
    for c in lay.cables[:3]:
        k = G.pack(c)
        for f in range(0, 500, 37):
            p, m = k.at(f)
            q, w = c.at(f)
            assert (np.diff(m) > 0.0).all() and abs(m[0] - w[0]) < 2e-4 and abs(m[-1] - c.length) < 2e-4
            at = np.stack([np.interp(w, m, p[:, j]) for j in range(3)], axis=1)
            assert np.linalg.norm(at - q, axis=1).max() < 0.002, (c.name, f)
            assert np.linalg.norm(np.diff(p, axis=0), axis=1).min() > 5e-5


def test_it_is_short_and_its_stripes_lie_still():
    lay = _film()
    c = lay.cables[0]
    k = G.pack(c)
    assert len(k.co) < 500 * 95 + 400
    i, _ = k.index(400)
    n, p = k.n[i], k.co[i]
    t = np.diff(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    assert np.abs(np.linalg.norm(n, axis=1) - 1.0).max() < 1e-6
    assert np.abs((n[1:-1] * (t[1:] + t[:-1])).sum(axis=1)).max() < 0.05
    side = G.across(c.middle, c.middle_s)                   # over the machine: no jump along it, none in time
    assert np.degrees(np.arccos(np.clip((side[:, 1:] * side[:, :-1]).sum(-1), -1, 1))).max() < 25.0
    assert np.degrees(np.arccos(np.clip((side[1:] * side[:-1]).sum(-1), -1, 1))).max() < 6.0


def test_a_picture_number_becomes_a_frame():
    text = "Cable 1 bends to 1.88 m (picture 12)."
    assert G.frames_in(text, 25) == "Cable 1 bends to 1.88 m (frame 36)."
    assert G.frames_in(text, None) == "Cable 1 bends to 1.88 m."


# ---- a clicked guide ------------------------------------------------------------------------------------------------

def _plate(a, b, c, d):
    return np.array([a, b, c, d], float), np.array([[0, 1, 2], [0, 2, 3]])


def _box(lo, hi):
    """(points, triangles) of a closed box."""
    x = np.array([[(lo, hi)[(k >> a) & 1][a] for a in range(3)] for k in range(8)], float)
    q = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    return x, np.array([t for a, b, c, d in q for t in ((a, b, c), (a, c, d))])


def _guide(turn=0.0, shift=(0.0, 0.0, 0.0)):
    """Two side plates 0.6 m apart, open at the front and the back, 2 m high: a guide."""
    parts = [_box((-1.0, s * 0.31 - 0.01, 0.0), (0.0, s * 0.31 + 0.01, 2.0)) for s in (1, -1)]
    v = np.concatenate([p[0] for p in parts])
    t = np.concatenate([parts[0][1], parts[1][1] + 8])
    c, s = np.cos(turn), np.sin(turn)
    R = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])
    return v @ R.T + shift, t, R


@pytest.mark.parametrize("turn", [0.0, 0.7, 2.5])
def test_a_guide_is_read_from_a_click_at_its_top_and_its_foot(turn):
    at = np.array([40.0, -7.0, 1.0])
    v, t, R = _guide(turn, at)
    top, foot = R @ [-0.2, 0.32, 1.95] + at, R @ [-0.8, 0.32, 0.1] + at
    entry, mouth, width = G.inside(v, t, top, foot, R @ [1.0, 0.0, 0.0])
    assert width == pytest.approx(0.6, abs=2e-3)
    for p in (entry, mouth):
        assert abs(float((p - at) @ (R @ [0.0, 1.0, 0.0]))) < 2e-3       # in the middle between the plates
    assert entry[2] - mouth[2] > 1.5
    assert G.inside(v, t, foot, top, R @ [1.0, 0.0, 0.0]) is None or \
        G.inside(v, t, foot, top, R @ [1.0, 0.0, 0.0])[0][2] < 1.5       # (upside down: no guide, or said by the app)


def test_a_cut_through_a_box_is_its_outline():
    v, t = _box((0.0, 0.0, 0.0), (1.0, 2.0, 3.0))
    s = G.section(v, t, np.array([0.5, 0.0, 0.0]), np.array([1.0, 0.0, 0.0]))
    assert np.linalg.norm(s[:, 1] - s[:, 0], axis=1).sum() == pytest.approx(10.0) and np.abs(s[..., 0] - 0.5).max() < 1e-12
