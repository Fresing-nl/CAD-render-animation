"""How a laid cable is packed for drawing (task 0870b, ``core/ground_cable.py``). No Blender."""

import numpy as np
import pytest

from fresing_render.core import ground_cable as G
from fresing_render.core import land_lay as L
from fresing_render.core import paths as P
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


def _rim(marks, turn=24):
    """A round part about y from its profile [(y, r)]."""
    a = np.arange(turn) * 2 * np.pi / turn
    v = np.array([(r * np.cos(q), y, r * np.sin(q)) for y, r in marks for q in a])
    t = []
    for k in range(len(marks) - 1):
        for i in range(turn):
            j = (i + 1) % turn
            t += [(k * turn + i, k * turn + j, (k + 1) * turn + i), (k * turn + j, (k + 1) * turn + j, (k + 1) * turn + i)]
    return v, np.array(t)


def test_the_groove_beside_a_click():
    two = [(-0.2, 1.06), (-0.16, 1.06), (-0.15, 1.0), (-0.05, 1.0), (-0.04, 1.06), (0.04, 1.06), (0.05, 1.0), (0.15, 1.0), (0.16, 1.06),
           (0.2, 1.06)]
    v, t = _rim(two)
    for at, want in ((-0.19, -0.1), (-0.1, -0.1), (-0.06, -0.1), (0.02, 0.1), (0.13, 0.1), (0.19, 0.1)):
        place, radius = G.groove(v, t, np.zeros(3), np.array([0.0, 1.0, 0.0]), at, 0.04)
        assert place == pytest.approx(want, abs=5e-3) and radius == pytest.approx(1.04, abs=2e-3)
    v, t = _rim([(-0.5, 1.0), (0.5, 1.0)])                  # a plain roller has none
    assert G.groove(v, t, np.zeros(3), np.array([0.0, 1.0, 0.0]), 0.1, 0.04) is None


def _guide_box(radius=2.8, high=0.3, wide=0.8):
    """A bent hollow box as a mesh: foot level at x 0, an arc of ``radius``, then straight up at 50 degrees; its floor's middle line
    too (k, 2)."""
    a = np.radians(50.0)
    t = np.linspace(0.0, a, 19)
    line = np.concatenate([np.stack([radius * np.sin(t), radius * (1.0 - np.cos(t))], axis=1),
                           np.array([radius * np.sin(a), radius * (1.0 - np.cos(a))]) + np.linspace(0.1, 1.5, 8)[:, None] * [np.cos(a), np.sin(a)]])
    d = np.gradient(line, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], axis=1) / np.linalg.norm(d, axis=1)[:, None]
    k = len(line)
    v = np.concatenate([np.stack([q[:, 0], np.full(k, y), q[:, 1]], axis=1) for q, y in
                        ((line, 0.5 * wide), (line, -0.5 * wide), (line + high * n, -0.5 * wide), (line + high * n, 0.5 * wide))])
    f = []
    for side in range(4):
        for i in range(k - 1):
            p, q = side * k + i, (side + 1) % 4 * k + i
            f += [(p, p + 1, q), (p + 1, q + 1, q)]
    return v, np.array(f), line


def _beside(points, line):
    """How far each point (x, z) lies from the line."""
    out = []
    for p in points:
        a, e = line[:-1], np.diff(line, axis=0)
        w = np.clip(((p - a) * e).sum(axis=1) / (e * e).sum(axis=1), 0.0, 1.0)
        out.append(np.linalg.norm(a + w[:, None] * e - p, axis=1).min())
    return np.array(out)


def test_the_line_of_a_guide_is_read_from_its_shape():
    v, t, line = _guide_box()
    top = np.array([line[-1, 0], 0.0, line[-1, 1]])
    fwd = np.array([1.0, 0.0, 0.0])
    got = G.floor_line(v, t, top, (0.1, 0.0, 0.0), fwd, need=0.3)       # no room to rise: it is the floor itself
    assert got[0][0] > got[-1][0] and np.linalg.norm(got[0] - top) < 0.1 and np.linalg.norm(got[-1] - (0.1, 0.0, 0.0)) < 0.02
    assert _beside(got[:, [0, 2]], line).max() < 0.012
    thin = G.floor_line(v, t, top, (0.1, 0.0, 0.0), fwd, need=0.1)      # room: towards the middle at the top, on the floor below
    off = _beside(thin[:, [0, 2]], line)
    assert 0.07 < off[0] < 0.13 and off[-15:].max() < 0.02
    plates = t[(t < len(v) // 4).sum(axis=1) == 0]                       # without its floor plate: nothing to follow
    plates = plates[~((plates < len(v) // 2).sum(axis=1) > 0)]
    assert G.floor_line(v, plates, top, (0.1, 0.0, 0.0), fwd) is None
    arc = G.arc_line(top, (0.0, 0.0, 0.0), fwd, 2.8)
    assert _beside(arc[:, [0, 2]], line).max() < 0.01


@pytest.mark.parametrize("fall", [0.0, 0.06, -0.06, 0.12])
def test_cables_stay_in_the_guide_when_the_slot_goes_down(fall):
    """The guide goes down (or up) by ``fall`` metres per metre driven: no cable goes through its bottom, none bends tighter than it
    may, and what lies in the slot stays still."""
    v, t, line = _guide_box()
    mouth = np.array([0.1, 0.0, 0.0])
    top = np.array([line[-1, 0], 0.0, line[-1, 1]])
    own = G.floor_line(v, t, top, mouth, np.array([1.0, 0.0, 0.0]), need=0.1)
    F, step = 160, 0.08
    M = np.tile(np.eye(4), (F, 1, 1))
    M[:, 0, 3] = step * np.arange(F)
    x = np.clip((M[:, 0, 3] - 2.0) / 8.0, 0.0, 1.0)
    down = 0.8 + 8.0 * fall * (x * x * (3 - 2 * x)) / 1.5              # (its steepest = fall)
    move = np.zeros((F, 1, 3))
    move[:, 0, 2] = -down
    lay = L.lay(M, [L.Cable(d, [P.Wheel((8.0, y, 2.6), (0.0, 1.0, 0.0), 2.05, -1)], bend=1.8) for d, y in ((0.12, 0.3), (0.06, -0.3))],
                L.Guide(own[-1] + move[:, 0], 0.7, line=own[None] + move))
    for c in lay.cables:
        for f in range(0, F, 10):
            q = c.at(f)[0] - M[f, :3, 3] - move[f, 0]
            q = q[(q[:, 0] > 0.15) & (q[:, 0] < 2.6)]                  # in the guide
            d = np.gradient(line, axis=0)
            for a in q[::2, [0, 2]]:
                k = int(np.argmin(np.linalg.norm(line - a, axis=1)))
                n = np.array([-d[k, 1], d[k, 0]]) / np.linalg.norm(d[k])
                over = float((a - line[k]) @ n)
                assert over > 0.5 * c.thickness - 0.012, (f, a, over)
        assert c.tightest[0] > (0.95 if fall > 0.1 else 0.97) * 1.8
