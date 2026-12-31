"""Task 0869b: the sums behind the look into the ground (``core/ground_cut.py``), no Blender."""

import math
import time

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


@pytest.mark.parametrize("pictures", [40, 251, 2000])
def test_a_tool_that_goes_down_slowly_is_only_as_deep_as_it_is(pictures):
    """The cut had its final depth from the first picture when the tool went down less than 4 mm a picture: whatever the speed and the
    frame rate, no place counts as finished before the tool was (nearly) as deep there as it ever gets."""
    hull = np.array([(x, y, z) for x in (-.5, .5) for y in (-.2, .2) for z in (0.0, 2.0)])
    down = np.linspace(-1.0, -2.0, pictures)
    M = np.broadcast_to(np.eye(4), (pictures + 100, 4, 4)).copy()
    M[:pictures, 2, 3], M[pictures:, 2, 3], M[:pictures, 0, 3] = down, -2.0, 5.0             # down, then along
    M[pictures:, 0, 3] = 5.0 + 0.05 * np.arange(1, 101)
    line = G.straight(0, 0, 20, 0)
    at = G.stations(line)
    low, reached = G.digging(line, at, np.zeros(len(at)), hull, M)
    assert low.min() == pytest.approx(-2.0)
    for k in range(0, len(M), max(pictures // 20, 1)):
        done = (at <= reached[k]) & (low < -0.02)
        assert not done.any() or M[k, 2, 3] - low[done].min() < 0.005 + 1.0 / pictures, (k, reached[k])
    assert reached[pictures // 2] == G.NOWHERE and reached[-1] > 9.5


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


def _old_digging(line, s_at, tops, hull, places):
    """``digging`` as it was before task 0925: every point of the part asked at every piece of the line."""
    low, when = tops.copy(), np.full(len(s_at), -1)
    step, was = float(s_at[1] - s_at[0]), None
    for k, M in enumerate(places):
        w = hull @ M[:3, :3].T + M[:3, 3]
        if w[:, 2].min() > tops.max():
            was = None
            continue
        x, z = G.underside(line.to_su(w[:, :2])[:, 0], w[:, 2])
        now = np.interp(s_at, x, z, left=np.inf, right=np.inf)
        if was is not None and x[0] - was[0] > step / 8.0:
            n = int(min(math.ceil((x[0] - was[0]) / (step / 8.0)), 400))
            for f in (np.arange(1, n) / n):
                now = np.minimum(now, np.interp(s_at - (1 - f) * (was[0] - x[0]), x, z + (1 - f) * (was[1] - z.min()),
                                                left=np.inf, right=np.inf))
        was = (x[0], z.min())
        when[now < low - 0.004] = k
        low = np.minimum(low, now)
    return low


def _boom(n_round=400, pictures=120, radius=60.0):
    """A long boom with a round, finely toothed nose on a bending way."""
    t = np.linspace(0, 2 * math.pi, n_round, endpoint=False)
    end = np.stack([0.5 * np.cos(t), 0.5 * np.sin(t)], 1)
    hull = np.array([(x + d, y, z) for d in (0.0, -9.0) for y in (-0.3, 0.3) for x, z in end])
    a = np.linspace(0.0, 0.5, pictures)
    way = np.stack([radius * np.sin(a), radius * (1 - np.cos(a))], 1)
    M = np.tile(np.eye(4), (pictures, 1, 1))
    lean = np.linspace(0.0, 0.6, pictures)
    for k in range(pictures):
        c, s = math.cos(a[k]), math.sin(a[k])
        turn = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
        q, r = math.cos(-lean[k]), math.sin(-lean[k])
        M[k, :3, :3] = turn @ np.array([[q, 0, r], [0, 1, 0], [-r, 0, q]])
        M[k, :3, 3] = (*way[k], 1.5)
    return hull, M, G.way(way).stretched(15.0, 15.0)


def test_digging_is_quick_and_the_same():
    """Task 0925: 127 s for a film of 60 s, most of it for points that are never the lowest and pieces far away."""
    hull, M, line = _boom()
    at = G.stations(line)
    tops = np.zeros(len(at))
    want, slow = _best(lambda: _old_digging(line, at, tops, hull, M))
    (low, _reached), quick = _best(lambda: G.digging(line, at, tops, hull, M))
    assert want.min() < -3.0 and np.abs(low - want).max() < 1e-3             # (at a corner two pieces are as near)
    assert quick < 0.5 * slow
    many, _r = G.digging(line, at, tops, np.repeat(hull[None], len(M), 0), M)                  # (a part told anew in every picture)
    assert np.array_equal(many, low)


def _best(fn, tries=3):
    out, t = None, math.inf
    for _ in range(tries):
        t0 = time.process_time()
        out = fn()
        t = min(t, time.process_time() - t0)
    return out, t


def test_the_opening_inside_a_bend_does_not_fold():
    """Task 0925: "everything in front" (400 m) inside a bend of 60 m: the strip that cuts the ground crossed itself."""
    a = np.linspace(0.0, 1.0, 121)
    line = G.way(np.stack([60 * np.sin(a), 60 * (1 - np.cos(a))], 1)).stretched(20.0, 20.0)
    at = G.stations(line)
    for right in (False, True):
        side, far = G.fan(line.facing(right), at, 400.0)
        assert np.allclose(np.hypot(*side.T), 1.0)
        if right:
            assert far.min() == 400.0                                            # (outside it there is room for all of it)
            continue
        mid = (at > 25.0) & (at < 75.0)
        assert 35.0 < far[mid].min() and far[mid].max() < 62.0
        q = line.at(at) + side * far[:, None]
        assert ((q[1:] - q[:-1])[mid[1:]] * (line.at(at)[1:] - line.at(at)[:-1])[mid[1:]]).sum(1).min() > -1e-6
    side, far = G.fan(G.straight(0, 0, 30, 0), np.linspace(0, 30, 9), 400.0)
    assert (far == 400.0).all() and np.allclose(side, (0.0, 1.0))


def test_where_the_tool_leaves_the_ground():
    """Task 0941: how far a tool's front stands out, in the ground, half out of it, over it; never a division by zero."""
    x, z = np.array([0.0, 1.0, 2.0]), np.array([0.0, -1.0, 1.0])
    assert G.nose(x, z, 0.0, 0.5) == pytest.approx(1.0)                 # (half way up from -1 to 1)
    assert G.nose(x, z, 5.0, 0.5) == pytest.approx(1.5)
    assert G.nose(x, z, -3.0, 0.5) == pytest.approx(0.5)                # over the ground: its lowest place
    assert G.nose([0.0, 2.0], [1.0, 1.0], 0.0, 1.0) == pytest.approx(1.0)      # a flat underside: its front
    p = G.along_edges([[0, 0, 0], [0, 0, 0]], [[1, 0, 0], [0, 0.05, 0]], 0.25)
    assert p[:, 0].tolist() == pytest.approx([0.25, 0.5, 0.75]) and not p[:, 1].any()
    assert len(G.along_edges(np.zeros((0, 3)), np.zeros((0, 3)), 0.1)) == 0
