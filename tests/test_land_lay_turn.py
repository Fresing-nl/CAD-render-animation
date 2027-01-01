"""Cables that lie open behind a machine that turns on the spot, and the last ends in their pit (task 0879b, ``core/land_lay.py``)."""

import math

import numpy as np
import pytest

from fresing_render.core import land_lay as L
from tests.test_land_lay import FIVE, cables, guide, poses, steps, whole

BEND, BACK = 2.0, 4.0                                        # (the guide's mouth lies 4 m behind the point it turns about)


def film(turn, open_before=7.0, deep=1.8, lifts=0.3, back_at=None):
    """20 m in the slot, up while it drives, ``open_before`` m with the tool up, a turn on the spot, 6 m on, down again while it drives:
    (poses, depth, the first and last picture of the turn)."""
    ramp = deep / lifts
    a = np.arange(0.0, 20.0 + ramp + open_before, 0.2)
    h = math.radians(turn) * np.linspace(0.0, 1.0, max(int(abs(turn) / 2.0), 3) + 1)[1:]
    b = np.arange(0.2, 6.0 + ramp + 12.0, 0.2)
    x = np.r_[a, np.full(len(h), a[-1]), a[-1] + b * math.cos(h[-1])]
    y = np.r_[0.0 * a, 0.0 * h, b * math.sin(h[-1])]
    depth = np.r_[np.interp(a, [20.0, 20.0 + ramp], [deep, 0.0]), 0.0 * h, np.interp(b, [6.0, 6.0 + ramp], [0.0, deep])]
    return poses(x, y, np.r_[0.0 * a, h, np.full(len(b), h[-1])]), depth, len(a), len(a) + len(h) - 1


@pytest.mark.parametrize("turn", [12, 38, -38, 75, -120, 150])
def test_the_bow_is_no_tighter_than_they_take_and_stays(turn):
    M, depth, f0, f1 = film(turn)
    lay = L.lay(M, cables(bend=BEND), guide(), 0.0, depth, behind=5.0)
    for c in lay.cables:
        behind = L.radii(np.stack([c.middle[f, -L.BOW - 1:] for f in range(f0, f1 + 1)]))
        assert behind.min() > 0.99 * BEND, (c.name, behind.min())
        # behind the machine nothing bends tighter in any picture, and what lay in the bow lies there to the end
        got = [np.inf]
        for f in range(0, len(M), 7):
            v = c.versions[c.version[f]]
            got.append(v.radius[(v.s > c.laid_from[f]) & (v.s < c.laid_to[f])].min(initial=np.inf))
        assert min(got) > (0.96 if abs(turn) < 80 else 0.8) * BEND, (c.name, min(got))
        whole(c, [f0 - 1, f0, (f0 + f1) // 2, f1, f1 + 1, f1 + 10, len(M) - 1])
        lies = c.length - c.lies[f1 + 1]
        for m in np.linspace(lies, lies + 9.0, 12):
            p = c.mark(m)
            assert np.linalg.norm(p[f1 + 1:] - p[-1], axis=1).max() < 1e-6, (c.name, m)
        if abs(turn) < 45:                                  # before the machine and over it neither (past that Build says it; the
            assert c.tightest[0] > 0.88 * BEND, c.tightest  # top of this invented machine's guide bends them to 1.8 m as it goes down)
            assert steps(c, 3.0)[0] < 0.75
    if abs(turn) < 45:
        assert min(g[0] for g in lay.gaps(5)) > -1e-3
    assert not [n for n in lay.notes if "beside the cables' line" in n]


def test_nothing_goes_into_the_ground_where_the_tool_is_up():
    M, depth, f0, f1 = film(38)
    lay = L.lay(M, cables(bend=BEND), guide(), 0.0, depth, behind=5.0)
    for c in lay.cables:
        for f in range(f0, f1 + 25, 3):                     # 6 m on it is still up
            p = c.middle[f, -L.BOW - 1:]
            assert p[:, 2].min() > 0.4 * c.thickness


def test_the_bow_goes_over_the_ruts_of_a_road():
    """Two wheel ruts, 6 cm deep, across the open bow: it followed their edges, a bend to 1.5 m (task 0879b)."""
    def ruts(x, y):
        d = np.minimum(np.abs(np.asarray(x) - 28.0), np.abs(np.asarray(x) - 29.8))
        return 0.0 * np.asarray(y) - 0.06 * np.clip(3.0 - d / 0.12, 0.0, 1.0)
    M, depth, f0, f1 = film(38)
    lay = L.lay(M, cables(bend=BEND), guide(), ruts, depth, behind=5.0)
    for c in lay.cables:
        p = np.stack([c.middle[f, -L.BOW - 1:] for f in range(f0, f1 + 1)])
        assert L.radii(p).min() > 0.98 * BEND, (c.name, L.radii(p).min())
        assert (p[..., 2] - ruts(p[..., 0], p[..., 1])).min() > 0.4 * c.thickness


def test_with_too_little_open_cable_the_bow_is_as_wide_as_it_can_be():
    M, depth, f0, f1 = film(60, open_before=1.5)
    lay = L.lay(M, cables(bend=BEND), guide(), 0.0, depth, behind=5.0)
    tight = min(c.tightest[0] for c in lay.cables)
    assert tight > 0.3
    assert any("tighter than" in n for n in lay.notes) == (tight < 0.98 * BEND)


def test_the_room_a_bow_needs():
    for turn in (5, 38, 90, 150, 175):
        need = L.bow_room(math.radians(turn), BACK, 2.3)
        h = np.radians(np.linspace(0.0, turn, 90))
        to = np.stack([BACK - BACK * np.cos(h), -BACK * np.sin(h)], axis=1)
        p, _head, ok = L._bow(np.array([-need - 0.01, 0.0]), 0.0, to, h, 2.3, 1.0, 120)
        assert ok.all() and np.abs(p[:, -1] - to).max() < 1e-9
        q = np.concatenate([p, np.zeros((*p.shape[:2], 1))], axis=2)
        assert L.radii(q).min() > 2.29
        if turn > 20:
            assert not L._bow(np.array([-need + 0.1, 0.0]), 0.0, to, h, 2.3, 1.0, 9)[2].all()


def test_the_ends_lie_on_the_bottom_whatever_the_tool_does_then():
    x = np.r_[np.arange(0.0, 30.0, 0.2), np.full(10, 29.8), np.arange(30.0, 40.0, 0.2)]
    out = 145
    depth = np.interp(np.arange(len(x)), [155, 159], [2.0, 0.0])         # the tool comes up on the spot 1 m after the ends ran out of it
    long = L.lay(poses(x), cables(bend=BEND), guide(), 0.0, depth, behind=5.0, runs_out=out)
    made = cables(bend=BEND)
    for c, q in zip(made, long.cables):
        c.ahead = float(q.lies[out] - q.lies[0] - q.middle_s[0, -1])
    lay = L.lay(poses(x), made, guide(), 0.0, depth, behind=5.0, runs_out=out)
    for d, c in zip(FIVE, lay.cables):
        assert c.lies[-1] >= c.length - 1e-6
        p, m = c.at(len(x) - 1)
        assert np.abs(p[m < 6.0][:, 2] - (-2.0 + 0.5 * d)).max() < 0.01
        p = c.mark(0.02)
        assert np.linalg.norm(p[out + 12:] - p[-1], axis=1).max() < 1e-3


def test_a_loose_end_hangs_down_and_never_into_the_ground():
    x = np.arange(0.0, 40.0, 0.1)
    made = cables(bend=BEND)
    for c in made:
        c.ahead = 12.0
    lay = L.lay(poses(x), made, guide(), 0.0, 1.8, behind=5.0)
    low = {}
    for c in lay.cables:
        end = c.mark(0.0)
        assert c.lies[-1] >= c.length - 1e-6
        assert c.tightest[0] > 0.8 * BEND, c.tightest        # (no tighter than the whole cable at the top of the guide)
        assert np.linalg.norm(np.diff(end, axis=0), axis=1).max() < 0.45
        top = next(k for k, words in c.where if words == "at the top of the guide")
        out = c.middle_s[:, top] - (c.middle_s[:, -1] - (c.length - c.lies))       # metres of it before the guide
        for f in range(1, len(x)):
            p, m = c.at(f)
            assert np.abs(np.linalg.norm(np.diff(p, axis=0), axis=1).sum() - c.length) < 0.03
            before = (m < c.length - c.lies[f]) & (p[:, 0] > x[f] - 1.0)
            assert p[before][:, 2].min(initial=1.0) > 0.2 * c.thickness
        f = int(np.argmin(np.abs(out - 2.0)))
        low[c.name] = float(end[f][2] - c.middle[f, top][2])
        # a metre up it hangs under the wheel: down, not along the ground
        up = np.flatnonzero((end[:, 2] > 1.0) & (end[:, 2] < 1.6) & (end[:, 0] > x + 5.0))
        for f in up:
            p, m = c.at(f)
            q = p[np.searchsorted(m, 0.3)] - p[0]
            assert q[2] > 0.8 * np.linalg.norm(q)
        assert len(up)
    assert low["Cable 3"] < low["Cable 2"] - 0.05, low       # the thin one hangs lower than the thick one
