"""Regression cases for fitting large places (1020l)."""

SECS = 13      # until a run has recorded it (task 1022)
import numpy as np
import pytest

from fresing_render.core import terrain as T


def test_fine_surface_reuses_one_state_and_skips_distant_stamps():
    t = T.Terrain.new(512, 512, 1.)
    calls = []

    class Local(T.Stamp):
        tight = True

        def bounds(self):
            return (-2., -2., 2., 2.)

        def shape(self, X, Y, H):
            calls.append(X.size)
            return H + (np.abs(X) <= 2) * (np.abs(Y) <= 2)

    t.stamps.append(Local())
    q = np.array([0., 1.])
    with t.still():
        z = t.height_fine(q, q)
        assert np.all(z == 1.)
        z[:] = 99
        with t.still():
            assert np.all(t.height_fine(q.copy(), q) == 1.)
        assert np.all(t.height_fine(q + 50, q) == 0.)
    assert calls == [2]
    t.base[:] = 2.
    with t.still():
        assert np.all(t.height_fine(q, q) == 3.)


def test_garden_only_paints_its_window_and_keeps_shared_tile_edges(monkeypatch):
    from fresing_render.core import extra_pieces, place_extras

    t = T.Terrain.new(512, 512, 1.)
    t.paint[1] = .25
    t.paint[0] = .75
    t.refresh_all()
    t.dirty.clear()
    garden = extra_pieces.Garden(outline=((-4., -2.), (4., -2.), (4., 2.), (-4., 2.)), slot=3)
    garden.on_ground(t)
    t.stamps.append(garden)
    with monkeypatch.context() as mp:
        mp.setattr(t, '_refresh', lambda *args, **kw: pytest.fail("whole tile refreshed"))
        place_extras._refresh_new(t, [garden])
    assert t.dirty == {(-1, -1), (-1, 0), (0, -1), (0, 0)}
    painted = t.shares.copy()
    assert painted[3].sum() == 32
    t.refresh_all()
    np.testing.assert_array_equal(t.shares, painted)


def test_make_for_fit_grows_only_after_exclusions_and_keeps_standalone_maps(monkeypatch):
    import test_nasty_maps as samples
    from fresing_render.core import place_fit, scatter

    def draw(m):
        m.area(samples.sq(0, 0, 49), landuse='forest')
        m.street([(-60, 0), (0, 0), (60, 0)], 'residential')
        m.street([(0, 55), (0, 0)], 'residential')

    def make():
        return samples.make(draw, size=120, step=1.)

    made = make()
    assert made.counts["trees"] > 0
    expected = place_fit.work_out(lambda: made, "NL", "")
    calls = []
    original = scatter.points

    def counted(t, layer, rect, *args):
        calls.append((layer.id, rect))
        return original(t, layer, rect, *args)

    monkeypatch.setattr(scatter, "points", counted)
    got = place_fit.work_out(make, "NL", "")
    assert calls and len(calls) == len(set(calls))
    assert got.place.counts["trees"] == sum(got.scatter.count(k) for k in ("woods", "conifers", "trees"))
    for ly in expected.scatter.layers:
        for key, a in expected.scatter.layer_points(ly.id).items():
            np.testing.assert_array_equal(a, got.scatter.layer_points(ly.id)[key])
    assert make().counts == made.counts


def test_angled_port_joins_extend_beyond_the_bank():
    import quicker_place as bench

    side, raw, z = bench.inputs("port")
    data = bench.mapdata.read(raw)

    def make():
        return bench.real_place.make(data, bench.maps.LAT, bench.maps.LON, side, step=1., ground=z,
                                     grass=True, rails=True, country="NL")

    t = bench.place_fit.work_out(make, "NL").place.terrain
    # The end of East Quay reaches four points just beyond its bank on Harbour Road.
    x = np.linspace(291., 295., 81)
    y = np.full_like(x, 224.54)
    assert x[6] < t.stamp("East Quay").bounds()[0]
    expected = t.height_fine(x, y)
    with t.still():
        np.testing.assert_array_equal(t.height_fine(x, y), expected)


def test_refresh_reuses_exact_grid_points_only(monkeypatch):
    from test_road_junctions import crossed

    t, j = crossed(T.Terrain.new(192, 192, 1.))
    g = j.geo()
    x = np.array([0., 1., -2., 1.])
    y = np.array([0., 3., 1., 3.])
    exact = g.field(x, y)
    between = g.field(x + 1.e-8, y)
    calls = []
    original = g._field

    def counted(x, y, far):
        calls.append(x.size)
        return original(x, y, far)

    monkeypatch.setattr(g, "_field", counted)
    with t.still():
        t._grid_fields = {}
        for _ in range(2):
            np.testing.assert_equal(g.field(x, y), exact)
        np.testing.assert_equal(g.field(x + 1.e-8, y), between)
        assert len(calls) == 2 and calls[-1] == x.size
    assert t._grid_fields is None
