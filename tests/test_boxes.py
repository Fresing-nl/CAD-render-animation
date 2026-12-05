"""World boxes and the boxes a ray crosses (task 0475, ``core/boxes.py``): plain NumPy, checked against a slow loop."""

import math

import numpy as np

from fresing_render.core import boxes


def slow_crossing(lo, hi, o, d):
    """One box at a time, the textbook way (the ray's points sampled finely would also do, but this is exact)."""
    d = np.asarray(d, float) / np.linalg.norm(d)
    out = []
    for i in range(len(lo)):
        t0, t1 = 0.0, math.inf
        ok = True
        for a in range(3):
            if abs(d[a]) < 1e-15:
                if not lo[i, a] <= o[a] <= hi[i, a]:
                    ok = False
                continue
            ta, tb = (lo[i, a] - o[a]) / d[a], (hi[i, a] - o[a]) / d[a]
            t0, t1 = max(t0, min(ta, tb)), min(t1, max(ta, tb))
        if ok and t1 >= t0:
            out.append((t0, i))
    return [i for _t, i in sorted(out)], [t for t, _i in sorted(out)]


def random_boxes(rng, n):
    c = rng.uniform(-10, 10, (n, 3))
    h = rng.uniform(0.05, 1.5, (n, 3))
    return c - h, c + h


def test_crossing_finds_the_same_boxes_as_one_at_a_time_nearest_first():
    rng = np.random.default_rng(4)
    lo, hi = random_boxes(rng, 400)
    for _k in range(60):
        o = rng.uniform(-15, 15, 3)
        d = rng.normal(size=3)
        idx, t = boxes.crossing(lo, hi, o, d)
        want, wt = slow_crossing(lo, hi, o, d)
        assert sorted(idx.tolist()) == sorted(want)
        assert np.all(np.diff(t) >= 0)                      # nearest entry first
        assert np.allclose(sorted(t), sorted(wt))


def test_axis_parallel_rays_and_an_origin_inside_a_box():
    lo = np.array([[0, 0, 0], [0, 0, 5], [3, 0, 0]], float)
    hi = np.array([[1, 1, 1], [1, 1, 6], [4, 1, 1]], float)
    idx, t = boxes.crossing(lo, hi, (0.5, 0.5, 10), (0, 0, -1))      # straight down: x and y parallel to the slabs
    assert idx.tolist() == [1, 0] and np.allclose(t, [4, 9])
    idx, t = boxes.crossing(lo, hi, (0.5, 0.5, 5.5), (0, 0, -2))     # starts inside box 1: entry 0, direction scaled
    assert idx.tolist() == [1, 0] and np.allclose(t, [0, 4.5])
    idx, _t = boxes.crossing(lo, hi, (1.5, 0.5, 10), (0, 0, -1))     # between the boxes: none
    assert idx.tolist() == []
    idx, _t = boxes.crossing(lo, hi, (0.5, 0.5, -1), (0, 0, -1))     # boxes behind the origin do not count
    assert idx.tolist() == []
    idx, _t = boxes.crossing(lo, hi, (0.5, 0.5, 10), (0, 0, -1), far=5.0)
    assert idx.tolist() == [1]


def test_no_boxes_and_a_bad_direction_give_nothing():
    lo = np.zeros((0, 3))
    assert boxes.crossing(lo, lo, (0, 0, 0), (0, 0, 1))[0].tolist() == []
    one = np.array([[0.0, 0, 0]])
    assert boxes.crossing(one - 1, one + 1, (0, 0, 0), (0, 0, 0))[0].tolist() == []
    assert boxes.crossing(one - 1, one + 1, (np.nan, 0, 0), (0, 0, 1))[0].tolist() == []
    assert math.isinf(boxes.Boxes(lo, lo).first_entry((0, 0, 0), (1, 0, 0)))


def test_world_boxes_hold_every_turned_and_scaled_corner():
    rng = np.random.default_rng(7)
    n = 50
    lo, hi = random_boxes(rng, n)
    mats = np.zeros((n, 4, 4))
    for i in range(n):
        q = rng.normal(size=4)
        q /= np.linalg.norm(q)
        w, x, y, z = q
        r = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                      [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                      [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        mats[i, :3, :3] = r * rng.uniform(0.001, 3.0, 3)         # turned, scaled per axis (mm parts in a m scene)
        mats[i, :3, 3] = rng.uniform(-100, 100, 3)
        mats[i, 3, 3] = 1.0
    wlo, whi = boxes.world_boxes(lo, hi, mats)
    for i in range(n):
        c = boxes.corners(lo[i], hi[i]) @ mats[i, :3, :3].T + mats[i, :3, 3]
        assert np.all(c >= wlo[i]) and np.all(c <= whi[i])
        # and no bigger than the corners' own box plus the padding
        assert np.all(c.min(0) - wlo[i] < 1e-3) and np.all(whi[i] - c.max(0) < 1e-3)


def test_flat_box_is_still_entered_by_a_ray_along_its_face():
    """A flat face (box of zero height) seen exactly edge on: the padding keeps it a candidate."""
    lo, hi = np.array([[0.0, 0, 0]]), np.array([[1.0, 1, 0]])
    wlo, whi = boxes.world_boxes(lo, hi, np.eye(4)[None])
    idx, _t = boxes.crossing(wlo, whi, (-1, 0.5, 0), (1, 0, 0))
    assert idx.tolist() == [0]


def test_one_hundred_thousand_boxes_in_a_few_milliseconds():
    import time
    rng = np.random.default_rng(1)
    lo, hi = random_boxes(rng, 100_000)
    b = boxes.Boxes(lo, hi)
    b.crossing((0, 0, 30), (0.1, 0.2, -1))
    t0 = time.perf_counter()
    for _k in range(20):
        b.crossing((0, 0, 30), (0.1, 0.2, -1))
    ms = (time.perf_counter() - t0) / 20 * 1000
    assert ms < 40, ms                                          # ~5 ms on the 4-core web machine
