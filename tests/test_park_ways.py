"""Task 0895a: the way-finder (``core/park_ways.py``): shortest ways, what is in the way, ramps, bends drawn in."""

import math

import numpy as np
import pytest

from fresing_render.core import park_slots as P, park_ways as W


def test_every_form_of_the_shortest_ways_ends_where_it_should():
    rng = np.random.default_rng(895)
    dx, dy, dh = rng.uniform(-6, 6, 400), rng.uniform(-6, 6, 400), rng.uniform(-3.2, 3.2, 400)
    w = W.words(dx, dy, dh)
    ok = np.isfinite(w).all(-1)
    assert ok.any(0).all()                                        # there is one to everywhere
    for f, n in zip(*np.nonzero(ok)):
        e = W.end_of((0, 0, 0), [(float(W.TURN[f, j]), float(w[f, n, j])) for j in range(5)])
        assert math.hypot(e[0] - dx[n], e[1] - dy[n]) < 1e-6 and abs(W.m2pi(e[2] - dh[n])) < 1e-6
    assert ok.sum() > 1500


def test_the_shortest_known_ways():
    best = lambda *p: float(W.worth(W.words(*p), 1.0, (1.0, 1.0)).min())                           # noqa: E731
    assert best(5, 0, 0) == pytest.approx(5)
    assert best(-5, 0, 0) == pytest.approx(5)
    assert best(0, 2, math.pi) == pytest.approx(math.pi)          # half a circle
    assert best(1, 1, math.pi / 2) == pytest.approx(math.pi / 2)


def world(*blocks, v=None):
    t = W.Things()
    for b in blocks:
        t.add(b.outline, (b.z0, 0, 0), (b.z1, 0, 0), b.id)
    return W.World(v or P.vehicle("Car", "car", "Car"), [t])


def test_body_mirrors_and_wheels_are_looked_at_apart():
    v = P.vehicle("Car", "car", "Car")
    here = np.array([(0.0, 0.0, 0.0)])
    side = v.width / 2
    assert world(P.post("low", 1.0, side + 0.10, 0.06, 0.8), v=v).clear(here, 0.0)       # beside the door, under the mirror
    m = v.mirror_box()
    assert m[2] > side
    x = 0.5 * (m[0] + m[1])
    assert not world(P.post("high", x, side + 0.06, 0.06, 2.0), v=v).clear(here, 0.0)    # a post as high as the mirror
    inner = v.wheels[2] + 0.004
    assert inner < side
    kerb = P.Block("kerb", ((-9, inner), (9, inner), (9, side + 0.2), (-9, side + 0.2)), 0, 0.12)
    assert world(kerb, v=v).clear(here, 0.0)                                              # the body hangs over the kerb
    under = P.Block("kerb", ((-9, v.wheels[2] - 0.05), (9, v.wheels[2] - 0.05), (9, 2), (-9, 2)), 0, 0.12)
    assert not world(under, v=v).clear(here, 0.0)                                         # but no wheel on it


@pytest.mark.parametrize("last", [None, (1.0, 2.5), (-1.0, 2.5)])
def test_a_way_round_things_is_clear_ends_right_and_is_always_the_same(last):
    blocks = [P.post(f"p{k}", 6 + 3 * (k % 3), -4 + 4 * (k // 3), 0.4, 2) for k in range(9)]
    w, goal = world(*blocks), (14.0, 6.0, math.pi / 2)
    a = W.find(w, [(0, 0, 0)], goal, 4.8, 0.15, last=last)
    assert a and W.lands(a.segs, last)
    e = W.end_of((0, 0, 0), a.segs)
    assert np.allclose(e[:2], goal[:2], atol=1e-6) and abs(W.m2pi(e[2] - goal[2])) < 1e-6
    assert sum(-d for _k, d in a.segs if d < 0) < 12              # not 30 m backwards
    assert w.clear(W.trace((0, 0, 0), a.segs, 0.05)[:, :3], 0.14)
    assert max(abs(k) for k, _d in a.segs) <= 1 / 4.8 + 1e-9
    assert W.find(w, [(0, 0, 0)], goal, 4.8, 0.15, last=last).segs == a.segs


def test_a_room_without_a_door_is_shut():
    ring = P.wall("wall", [(8, -5), (18, -5), (18, 5), (8, 5), (8, -5)])
    f = W.find(world(*ring), [(0, 0, 0)], (13, 0, 0), 4.8, 0.15)
    assert not f and f.why == "shut"


def test_bends_are_drawn_in_and_still_end_there():
    segs = [(0.0, 5.0), (0.2, 6.0), (0.0, 3.0), (-0.2, 4.0), (0.0, 4.0)]
    q = W.ease((1, 2, 0.3), segs, 5.0)
    assert np.allclose(q[-1, :3], W.end_of((1, 2, 0.3), segs), atol=1e-4)
    assert np.abs(np.diff(q[:, 3])).max() < 0.05 * 0.21 + 1e-6    # never a jump in the bend


def ramp(rise, run, v):
    return W.Ramp([0, run, run + 8], [0, rise, rise], v)


def test_a_low_car_grounds_on_a_steep_ramp_and_not_on_a_flat_one():
    v = P.vehicle("Car", "car", "Car")
    s = np.arange(-4, 12, 0.1)
    assert ramp(1.0, 20, v).room(s)[0] > 0.05
    steep, what, _at = ramp(1.0, 2.5, v).room(s)
    assert steep < 0 and what in ("nose", "belly", "tail")
    high = P.vehicle("Car", "car", "Car", clear=0.45, nose=0.55, tail=0.6)
    assert ramp(1.0, 2.5, high).room(s)[0] > steep


def test_a_vehicle_lies_on_the_ramp():
    v = P.vehicle("Car", "car", "Car")
    z, p = ramp(2.0, 20, v).lie(np.array([-6.0, 10.0, 25.0]))
    assert np.allclose(z, (0, 1.0, 2.0), atol=0.01) and np.allclose(p, (0, math.atan(0.1), 0), atol=1e-3)
