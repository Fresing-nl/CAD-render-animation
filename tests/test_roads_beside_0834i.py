"""Task 0834i: a building or yard beside, over or at the end of a road leaves the ground under the road, a road beside
a building keeps its own shape, and what cannot go together is said on both pages (finding B17 of ``tasks/0829``)."""

import bpy
import numpy as np
import pytest

import fresing_render
from fresing_render.core import road_junctions as J
from fresing_render.core import roads as R
from fresing_render.core import terrain as T
from fresing_render.core import workshop_site as S

UNDER = -2.8                     # mm: the drawn ground stays about 3 mm under every road (rays, float32)


@pytest.fixture(scope="module", autouse=True)
def app():
    if not hasattr(bpy.types.Scene, "fresing"):
        fresing_render.register()


@pytest.fixture
def sc():
    from fresing_render.blender import ground_drag, maker_site, maker_terrain, panel_cache, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    for m in (maker_terrain, maker_site, ground_drag):
        m.forget()
    panel_cache.drop()
    return bpy.context.scene


def hills(sc, flat=6.0):
    from fresing_render.blender import maker_terrain as MT
    t = MT.make(sc, 160.0, 160.0, 0.5)
    t.hills(amp=4.0, scale=45.0, seed=4, keep_flat=flat, centre=(0.0, 0.0))
    MT.update(sc)
    return t


def through(sc):
    from fresing_render.blender import maker_roads as MR
    return MR.ground_through(sc, 1500)


def said(sc, rid):
    from fresing_render.blender import maker_site as MS
    from fresing_render.blender import ops_maker_roads as OR
    t = MS.terrain(sc)
    return MS.problems(sc), OR.problems(sc, t.stamp(rid))


@pytest.mark.parametrize("x,side", [(-45, 10.0), (-30, 10.0), (45, 10.0), (-45, 8.5), (-30, 8.5), (45, 8.5)])
def test_a_store_beside_a_lane_on_a_slope(sc, x, side):
    from fresing_render.blender import maker_site as MS
    from fresing_render.blender import ops_maker_roads as OR
    t = hills(sc)
    rid = OR.draw(sc, "lane", [(x, -60), (x + 3, 0), (x, 60)])
    r = OR.road(sc, rid)
    p, tg, _k = r.line().at(np.linspace(40.0, 100.0, 121))
    P = np.concatenate([p + np.stack([-tg[:, 1], tg[:, 0]], 1) * o for o in (-1.7, 0.0, 1.7)])
    was = t.height_fine(P[:, 0], P[:, 1])
    at = r.line().at(np.array([75.0]))[0][0]
    MS.add(sc, "store", float(at[0]) + side, float(at[1]))
    assert through(sc) < UNDER
    if side == 10.0:                                 # room for a bank: the lane is not touched, and nothing to say
        assert np.abs(t.height_fine(P[:, 0], P[:, 1]) - was).max() < 1e-9
        assert said(sc, rid) == ([], [])


@pytest.mark.parametrize("kind,y,words", [
    ("lane", 39.0, "Lane 1 runs on under the Store: move the road or the building."),
    ("lane", 48.5, "The paved strip before a door of the Store lies on Lane 1: move the building further away, or put that "
                   "door in another wall."),
    ("street", 48.0, "Street 1 runs on under the Store: move the road or the building.")])
def test_a_store_on_a_road_is_said_on_both_pages(sc, kind, y, words):
    from fresing_render.blender import maker_site as MS
    from fresing_render.blender import ops_maker_roads as OR
    hills(sc, 18.0)
    rid = OR.draw(sc, kind, [(-60, 35), (-20, 40), (20, 38), (60, 42)])
    MS.add(sc, "store", 0.0, y)
    site, road = said(sc, rid)
    assert words in site and words in road
    assert through(sc) < UNDER


def test_a_yard_over_a_lane_and_a_lane_into_a_yard(sc):
    from fresing_render.blender import maker_site as MS
    from fresing_render.blender import ops_maker_roads as OR
    hills(sc, 18.0)
    yard = [(-10, 25), (10, 25), (10, 50), (-10, 50)]
    rid = OR.draw(sc, "lane", [(-60, 35), (60, 42)])
    MS.draw_yard(sc, yard, "asphalt")
    assert through(sc) < UNDER
    site, road = said(sc, rid)
    assert road == site and len(site) == 1 and site[0].startswith("Yard 1 lies over Lane 1: about 20 m of the road is hidden")
    OR.remove(sc, rid) if hasattr(OR, "remove") else R.remove(MS.terrain(sc), rid)
    rid = OR.draw(sc, "lane", [(-60, 35), (-9, 37)])               # ends 1 m inside the yard: as it should be
    assert through(sc) < UNDER
    assert said(sc, rid) == ([], [])


@pytest.mark.parametrize("what", ["crossing", "roundabout"])
@pytest.mark.parametrize("off", [6.0, 9.0, 16.0])
def test_a_store_at_a_junction(sc, what, off):
    from fresing_render.blender import maker_roads as MR
    from fresing_render.blender import maker_site as MS
    from fresing_render.blender import maker_terrain as MT
    from fresing_render.blender import ops_maker_roads as OR
    t = hills(sc)
    OR.draw(sc, "street", [(-60, 30), (0, 34), (60, 30)])
    if what == "crossing":
        OR.draw(sc, "street", [(2, -20), (0, 34), (-3, 75)])
    else:
        J.add(t, "roundabout", (0, 34))
        MT.update(sc)
        MR.write(sc)
    MS.add(sc, "store", off + 6.15, 34 + off + 4.15)
    assert through(sc) < UNDER
    words = MS.road_words(sc)
    assert bool(words) == (off < 16.0)
    assert not words or any(r == J.junctions(t)[0].id for _s, r, _w in words)


def _flat_with(step=0.5):
    t = T.Terrain.new(80.0, 80.0, step)
    t.base += 0.02 * t.grid(t._all())[0]
    t.refresh_all()
    return t


def test_the_ground_is_the_same_whatever_was_put_down_first():
    """A yard first or the road first, the road moved there, or the terrain read again: the same heights."""
    yard = S.YardStamp(poly=((-10, 6), (10, 6), (10, 20), (-10, 20)), plane=(1.0, 0.0, 0.0), id="yard y1")
    pts = ((-30.0, 0.0), (30.0, 0.0))
    a = _flat_with()
    R.add(a, R.new("lane", pts))
    a.add_stamp(T.stamp_from_data(yard.to_data()))
    b = _flat_with()
    b.add_stamp(T.stamp_from_data(yard.to_data()))
    R.add(b, R.new("lane", ((-30.0, -20.0), (30.0, -20.0))))
    R.move(b, "road 1", points=pts)
    b.move_stamp("road 1", levels=a.stamp("road 1").levels)
    c = T.Terrain(tiles=a.tiles, step=a.step, base=a.base.copy(), stamps=[T.stamp_from_data(s.to_data()) for s in a.stamps])
    assert np.array_equal(a.h, c.h)
    assert np.allclose(a.h, b.h, atol=1e-6)
    X = np.linspace(-20, 20, 81)
    r = a.stamp("road 1")
    for o in (-1.7, 0.0, 1.7):                       # 1 m of yard above it, 4 m away: the lane keeps its shape
        assert np.allclose(a.height_fine(X, X * 0 + o), r.section(X + 30.0, X * 0 + o), atol=1e-6)
    assert abs(float(a.height_fine(np.array([0.0]), np.array([10.0]))[0]) - 0.99) < 1e-9


def test_a_yard_away_from_roads_makes_the_ground_it_always_made():
    yard = S.YardStamp(poly=((-10, 6), (10, 6), (10, 20), (-10, 20)), plane=(1.0, 0.0, 0.0), id="yard y1")
    a, b = _flat_with(), _flat_with()
    a.add_stamp(T.stamp_from_data(yard.to_data()))
    R.add(b, R.new("lane", ((-30.0, -30.0), (30.0, -30.0))))
    b.add_stamp(T.stamp_from_data(yard.to_data()))
    k = a.window(-20, 0, 20, 30)
    assert np.array_equal(a.h[k], b.h[k])


def test_many_places_are_counted_not_listed(sc, monkeypatch):
    from fresing_render.blender import maker_site as MS
    hills(sc)
    MS.add(sc, "store", 0.0, 40.0)
    monkeypatch.setattr(MS, "road_words", lambda scene: [("b", f"r{i}", f"line {i}") for i in range(9)])
    MS._KEPT["problems_key"] = None
    got = MS.problems(sc)
    assert got[:4] == [f"line {i}" for i in range(4)] and len(got) == 5 and got[4].startswith("5 more places where a road")


def test_a_roads_line_follows_its_points():
    """The line is kept while the points are the very same ones (a town asks for it 20,000 times)."""
    r = R.Road(points=((0.0, 0.0), (50.0, 0.0)))
    assert r.line() is r.line()
    r.points = ((0.0, 0.0), (60.0, 0.0))
    assert abs(r.line().length - 60.0) < 1e-6
    r.points = [[0.0, 0.0], [70.0, 0.0]]
    r.line()
    r.points[1][0] = 80.0                                              # a list changed in place
    assert abs(r.line().length - 80.0) < 1e-6


def test_few_points_and_many_give_the_same_distance():
    polys = (((0.0, 0.0), (8.0, 0.0), (8.0, 5.0), (3.0, 5.0), (3.0, 9.0), (0.0, 9.0)), ((10.0, 1.0), (14.0, 2.0), (12.0, 6.0)))
    X, Y = np.meshgrid(np.linspace(-5.0, 18.0, 93), np.linspace(-5.0, 13.0, 93))
    whole = S.poly_dist(X, Y, polys)                                   # (over the limit: edge by edge)
    parts = np.concatenate([S.poly_dist(X[i:i + 5], Y[i:i + 5], polys) for i in range(0, 93, 5)])
    assert X.size * 9 > 20000 and np.array_equal(whole, parts)


def test_a_house_far_away_answers_at_once_and_the_same(monkeypatch):
    """Task 1031b: the early way out (0863c) and the measured ground beside roads (0834i, 0905g) in one: a round house with an
    apron beside a road gives every point the same height with and without it – near, on its box and far away."""
    a = np.linspace(0.0, 2.0 * np.pi, 48, endpoint=False)
    round_ = tuple((float(x), float(y)) for x, y in zip(20.0 + 6.0 * np.cos(a), 6.0 * np.sin(a)))
    t = T.Terrain.new(120, 80, 0.5)
    t.hills(amp=4.0, scale=30.0, seed=4, keep_flat=0.0)
    t.add_stamp(R.Road(id="road1", points=((-55.0, 11.0), (0.0, 11.0), (55.0, 12.0))))
    b = S.BuildingStamp(polys=(round_,), z=2.0, aprons=(("d", 14.0, 0.0, -1.0, 0.0, 1.5, 2.0, 2.1, 1.9),), id="bld x")
    t.add_stamp(b)
    x0, y0, x1, y1 = b.bounds()
    H = lambda X, Y: 0.03 * X - 0.02 * Y
    measured, asked = [], S._shape_dist
    monkeypatch.setattr(S, "_shape_dist", lambda *p: measured.append(1) or asked(*p))
    quick = 0
    for i in range(-12, 13):
        for j in range(-8, 9):
            X, Y = np.meshgrid(np.linspace(i * 5.0, i * 5.0 + 5.0, 11), np.linspace(j * 5.0, j * 5.0 + 5.0, 11))
            n = len(measured)
            got = b.shape(X, Y, H(X, Y))
            quick += len(measured) == n
            assert (len(measured) == n) == (X.max() < x0 or X.min() > x1 or Y.max() < y0 or Y.min() > y1)
            with monkeypatch.context() as m:
                m.setattr(S.BuildingStamp, "_away", lambda *p: False)
                assert np.array_equal(got, b.shape(X, Y, H(X, Y))), (i, j)
    assert quick > 300


def test_a_copied_terrain_keeps_its_own_roads_free():
    """Task 1031b: a building in a copied terrain kept the roads of the terrain it was copied from."""
    import copy
    t = T.Terrain.new(120, 80, 0.5)
    t.hills(amp=4.0, scale=30.0, seed=4, keep_flat=0.0)
    t.add_stamp(R.Road(id="road1", points=((-55.0, 11.0), (0.0, 11.0), (55.0, 12.0))))
    t.add_stamp(S.BuildingStamp(polys=(((14.0, -6.0), (26.0, -6.0), (26.0, 6.0), (14.0, 6.0)),), z=2.0, id="bld x"))
    was = t.h.copy()
    t2 = copy.deepcopy(t)
    assert t2.stamp("bld x")._on() is t2 and t.stamp("bld x")._on() is t
    t2.remove_stamp("road1")
    t2.refresh_all()
    t3 = T.from_store(T.store_text(t2))
    assert np.array_equal(t2.h, t3.h) and np.array_equal(t.h, was) and not np.array_equal(t2.h, t.h)
    alone = copy.deepcopy(t.stamp("bld x"))
    assert alone.to_data() == t.stamp("bld x").to_data()
