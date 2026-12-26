"""Task 0869b: the sums behind the look into the ground (``core/ground_cut.py``), no Blender."""

import math

import numpy as np
import pytest

from fresing_render.core import ground_cut as G


def test_su_and_back_on_a_bend():
    a = np.linspace(0, math.pi / 2, 40)
    line = G.Line(np.stack([10 * np.sin(a), 10 - 10 * np.cos(a)], 1))
    rng = np.random.default_rng(3)
    s, u = rng.uniform(0.5, line.length - 0.5, 300), rng.uniform(-2, 2, 300)
    q = line.at(s, u)
    back = line.at(*line.to_su(q).T)
    assert np.abs(back - q).max() < 1e-9
    assert np.abs(line.to_su(q)[:, 1] - u).max() < 0.05                      # (a bend of straight pieces)
    assert line.length == pytest.approx(10 * math.pi / 2, rel=1e-3) and line.turned() == pytest.approx(10, rel=0.02)
    assert np.allclose(line.facing(True).to_su(q)[:, 1], -line.to_su(q)[:, 1])


def test_way_leaves_no_kink():
    """It stands still, lowers its tool (the foot goes to and fro), drives, and goes back a little."""
    x = np.concatenate([np.zeros(20), np.linspace(0, -1.2, 20), np.linspace(-1.2, 12, 100), np.linspace(12, 11, 10)])
    line = G.way(np.stack([x, 1e-3 * np.sin(np.arange(len(x)))], 1))
    assert abs(line.dir[-1][0]) > 0.999 and line.points[-1][0] > 11
    one = G.way([(3.0, 4.0)] * 5, facing=(0.0, 2.0))
    assert np.allclose(one.dir[0], (0, 1)) and np.allclose(one.points[0], (3, 4))
    with pytest.raises(ValueError):
        G.straight(1, 1, 1, 1)
    with pytest.raises(ValueError):
        G.Line([(0, 0), (math.nan, 1)])


def machine():
    """A boom 3.2 m long goes down at x = 5, is pulled 10 m and comes up again."""
    def M(x, a):
        c, s = math.cos(a), math.sin(a)
        m = np.eye(4)
        m[:3, :3] = [[c, 0, s], [0, 1, 0], [-s, 0, c]]
        m[:3, 3] = (x, 0, 1)
        return m
    hull = np.array([(x, y, z) for x in (-3.2, 0) for y in (-.2, .2) for z in (-.25, .25)])
    return hull, [M(5, -a) for a in np.linspace(0, .8, 20)] + [M(5 + .1 * k, -.8) for k in range(100)] \
        + [M(15, -a) for a in np.linspace(.8, 0, 20)]


def test_digging_reads_the_slot():
    hull, places = machine()
    line = G.straight(0, 0, 20, 0)
    at = G.stations(line)
    top = np.zeros(len(at))
    low, reached = G.digging(line, at, top, hull, places)
    foot = 1 - 3.2 * math.sin(.8) - .25 * math.cos(.8)
    assert low.min() == pytest.approx(foot, abs=0.02)
    assert reached[0] == G.NOWHERE and (np.diff(reached) >= -1e-9).all()
    b = G.bench(low, top)
    assert np.ptp(b) < 0.03 and b.min() == pytest.approx(foot, abs=0.02)      # as deep at its ends as between them
    # a quicker machine leaves no hole between two pictures
    low2, _ = G.digging(line, at, top, hull, places[:20] + places[20:120:12] + places[119:])
    inner = (at > 5) & (at < 11)
    assert np.abs(low2 - low)[inner].max() < 0.05
    up = [m.copy() for m in places]
    for m in up:
        m[2, 3] += 10
    low, reached = G.digging(line, at, top, hull, up)
    assert (low == top).all() and (reached == G.NOWHERE).all()


def test_under_leaves_out_what_only_presses_in():
    line = G.straight(0, 0, 10, 0)
    p = np.array([(1, 0.5, -0.1), (2, -0.4, -1.0), (3, 0.2, -2.0)])
    assert G.under(p, line, 0.0) == pytest.approx((-0.4, 0.2, -2.0))
    assert G.under(p[:1], line, 0.0) is None


def test_layers():
    thick = [t for _k, t in G.LAYERS]
    b = G.borders(thick)
    assert len(b) == len(thick) - 1 and (np.diff(b) > 0).all()
    assert 1 <= len(G.LAND) <= G.MOST_LAYERS and {k for k, _t in (*G.LAYERS, *G.LAND)} <= set(G.BY_ID)
    for layers in (thick, [0.05, 3.0, 0.05, 1.0, 1.0], [1.0]):                # the borders wander, but never cross
        for wave in (-1.0, 0.0, 1.0):
            for how in G.BORDERS:
                n = G.layer_at(np.linspace(0, 50, 5000), layers, wave, how)
                assert n[0] == 0 and n[-1] == len(layers) - 1 and set(np.diff(n)) <= {0, 1}
    assert max(G.wander(thick, "STRAIGHT")) == 0.0 < min(G.wander(thick, "WAVY")) < min(G.wander(thick, "UNEVEN"))


def test_the_ready_made_grounds():
    assert [g.name for g in G.GROUNDS] == ["Beach", "Sand on clay", "Clay coast", "Peat on sand", "Gravel, rock", "Seabed"]
    for g in G.GROUNDS:
        assert 2 <= len(g.layers) <= G.MOST_LAYERS and g.borders in G.BORDERS and g.about
        assert all(k in G.BY_ID and 0.1 < t < 3.0 and (c is None or all(0 < v < 1 for v in c)) for k, t, _n, c in g.layers)
        shown = [n or G.BY_ID[k].name for k, _t, n, _c in g.layers]
        looks = [c or G.BY_ID[k].colour for k, _t, _n, c in g.layers]
        assert all(max(abs(a - b) for a, b in zip(p, q)) > 0.03 for p, q in zip(looks, looks[1:])), shown  # (seen apart)


@pytest.mark.parametrize("deep, unit", [(0.4, 1.0), (1.8, 1.0), (3.0, 1.0), (7.5, 1.0), (40.0, 1.0), (1.8, 0.3048)])
def test_the_scale_has_round_numbers(deep, unit):
    step, places = G.ticks(deep, unit)
    v = np.array(places)
    assert v[0] == 0 and v[-1] <= deep + 1e-9 and 4 <= len(v) <= 11
    assert np.allclose(np.diff(v), step)
    lead = f"{step / unit:e}"[0]
    assert lead in "125" and G.decimals(step, unit) <= 2


def test_opened_goes_smoothly():
    f = np.array([G.opened(x, 11.0, 2.0) for x in np.linspace(0, 1, 50)])
    assert tuple(f[0]) == (0, 0) and tuple(f[-1]) == (11, 2) and (np.diff(f, axis=0) >= 0).all()
