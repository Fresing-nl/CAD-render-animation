"""Task 0904a: a line fitted to a map's points (``core/rail_fit.py``)."""

import math

import numpy as np
import pytest
import rail_nets as R

from fresing_render.core import rail_fit as F
from fresing_render.core import rail_line as L
from fresing_render.core import rail_net as N


def mapped(seed, noise, step):
    """A made-up line and the points a map would have of it."""
    r = np.random.default_rng(seed)
    ln = R.zigzag(r, 6)
    s = np.sort(np.concatenate([[0, ln.length], r.uniform(0, ln.length, int(ln.length / step))]))
    return ln, ln.at(s)[0] + r.normal(0, noise, (len(s), 2))


@pytest.mark.parametrize("noise,step,within", [(0.4, 25, 1.5), (0.5, 60, 2.0), (0.8, 10, 3.5)])
@pytest.mark.parametrize("seed", [20, 21, 25, 30])
def test_a_noisy_map_gives_a_simple_line_near_every_point(seed, noise, step, within):
    ln, p = mapped(seed, noise, step)
    f = F.fit(p, within)
    assert f.ok and f.off <= within + 0.01 and f.mean < 0.4 * within
    assert len(f.radii) <= len(ln.bends) + 2               # hardly more bends than there are
    assert abs(f.line.length - ln.length) < 0.02 * ln.length
    # as a track it is the very line that was measured
    w = N.work(N.Net("NL", (N.Track("a", f.points, f.radii, f.transitions, closed=f.closed, use="side"),)))
    m = np.linspace(0, f.line.length, 80)
    assert np.abs(w.tracks["a"].line.locate(*f.line.at(m)[0].T)[1]).max() < 1e-6


def test_the_same_points_give_the_same_line_anywhere():
    p = [(12.3 * i, 0.0002 * (12.3 * i) ** 2) for i in range(60)]
    a, b = F.fit(p), F.fit([(x + 155000.0, y + 463000.0) for x, y in p])
    assert a == F.fit(p) and a.radii == b.radii
    assert np.allclose(np.subtract(b.points, (155000.0, 463000.0)), a.points, atol=2e-3)


def test_rings_come_back_closed():
    r = np.random.default_rng(1)
    ring = L.from_corners([(0, 0), (900, 0), (900, 600), (0, 600)], [250] * 4, None, R.rule(), True)
    q = ring.at(np.arange(0, ring.length, 22.0))[0] + r.normal(0, 0.3, (int(ring.length // 22) + 1, 2))
    f = F.fit(np.concatenate([q, q[:1]]))
    assert f.closed and f.ok and len(f.radii) == 4
    t = np.linspace(0, 2 * math.pi, 60)
    f = F.fit([(200 * math.cos(a), 200 * math.sin(a)) for a in t])
    assert f.closed and f.ok and all(abs(v - 200) < 5 for v in f.radii)


def test_short_and_odd_maps():
    assert F.fit([(0, 0), (10, 0)]).radii == ()
    assert F.fit([(i * 9.0, i * 3.0) for i in range(40)]).points == ((0, 0), (351, 117))
    assert F.fit([(0, 0), (0, 0), (100, 0), (100, 0), (200, 30)]).ok
    assert F.fit([(0, 0), (80, 0), (95, 4), (103, 16), (105, 90)], 0.5, "tram").ok
    for bad in ([], [(0, 0)], [(0, 0), (0, 0)], [(0, 0), (float("nan"), 1)]):
        with pytest.raises(L.RailError):
            F.fit(bad)


def test_it_can_be_stopped():
    asked = []

    def stop():
        asked.append(1)
        return len(asked) > 5
    with pytest.raises(F.Stopped):
        F.fit(mapped(1, 0.5, 20.0)[1], stop=stop)
    assert len(asked) == 6
