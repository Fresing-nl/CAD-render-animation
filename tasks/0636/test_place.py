"""Study 0636: tests of the converter's own maths (``place.py``) – no network, no Blender.

    <python with numpy, shapely, scipy, pytest> -m pytest -q tasks/0636/test_place.py
"""

import math

import numpy as np
import pytest

shapely = pytest.importorskip("shapely")
pytest.importorskip("scipy")
import place  # noqa: E402


def grid(half, step):
    n = int(round(2 * half / step)) + 1
    xs = np.linspace(-half, half, n)
    return n, *np.meshgrid(xs, xs)


@pytest.mark.parametrize("seed", range(6))
def test_fill_agrees_with_shapely_on_random_polygons_with_a_hole(seed):
    rng = np.random.default_rng(seed)
    half, step = 50.0, 1.0
    n, X, Y = grid(half, step)
    a = np.sort(rng.uniform(0, 2 * math.pi, 9))
    outer = np.column_stack([np.cos(a), np.sin(a)]) * rng.uniform(18, 44, 9)[:, None] + rng.uniform(-8, 8, 2)
    hole = np.column_stack([np.cos(a), np.sin(a)]) * 6.0 + outer.mean(0)
    poly = shapely.Polygon(outer, [hole])
    if not poly.is_valid:
        pytest.skip("the random hole left the polygon")
    rs, cs, m = place.fill(place.rings_of(poly)[0], half, step, n)
    mine = np.zeros((n, n), bool)
    mine[rs, cs] = m
    ref = shapely.contains_xy(poly, X, Y)
    edge = shapely.distance(shapely.points(X, Y), poly.boundary) < 1e-6        # points exactly on an edge: either way
    assert (mine != ref)[~edge].sum() == 0
    assert abs(mine.sum() * step * step - poly.area) < 0.05 * poly.area


def test_fill_clips_a_polygon_that_leaves_the_grid():
    half, step = 20.0, 0.5
    n, X, Y = grid(half, step)
    ring = np.array([(-100.0, -5.0), (100.0, -5.0), (100.0, 5.0), (-100.0, 5.0)])
    rs, cs, m = place.fill([ring], half, step, n)
    full = np.zeros((n, n), bool)
    full[rs, cs] = m
    assert full[np.abs(Y) < 4.99].all() and not full[np.abs(Y) > 5.01].any()


def test_smallest_rectangle_of_a_turned_l_shape():
    c, s = math.cos(0.5), math.sin(0.5)
    L = np.array([(0, 0), (30, 0), (30, 8), (10, 8), (10, 20), (0, 20), (0, 0)], float)
    ring = L @ np.array([[c, s], [-s, c]]) + (100, -40)
    cen, axis, length, width = place.box_of(ring)
    assert length == pytest.approx(30.0, abs=1e-6) and width == pytest.approx(20.0, abs=1e-6)
    assert abs(abs(axis @ np.array([c, s])) - 1.0) < 1e-6                     # the long side's own direction


def test_height_comes_from_the_data_then_the_floors_then_a_guess():
    r = place.building_rule(dict(height=11.5, num_floors=2), 200.0, 20.0, 10.0)
    assert (r["height"], r["height_from"]) == (11.5, "data")
    r = place.building_rule(dict(num_floors=3), 120.0, 12.0, 10.0)
    assert r["height_from"] == "floors" and r["height"] == pytest.approx(3 * place.FLOOR + 1.5)
    r = place.building_rule(dict(), 90.0, 10.0, 9.0)
    assert r["height_from"] == "guess" and 6.0 < r["height"] < 10.0 and r["roof"] == "GABLED" and r["kind"] == "HOUSE"
    r = place.building_rule(dict(subtype="industrial"), 6000.0, 100.0, 60.0)
    assert r["kind"] == "HALL" and r["roof"] == "FLAT" and 6.0 <= r["height"] <= 14.0
    r = place.building_rule(dict(), 18.0, 6.0, 3.0)
    assert r["kind"] == "SHED" and r["height"] == pytest.approx(2.8)
    r = place.building_rule(dict(roof_shape="hipped"), 90.0, 10.0, 9.0)
    assert r["roof"] == "GABLED" and r["roof_from"].startswith("data (hipped")


def test_a_gabled_roof_is_two_flat_slopes_that_meet_on_the_ridge():
    ring = np.array([(0, 0), (12, 0), (12, 8), (0, 8), (0, 0)], float)
    cen, axis, length, width = place.box_of(ring)
    b = dict(ring=ring, centre=cen, axis=axis, length=length, width=width, base=2.0, height=7.0, roof="GABLED", rise=2.5)
    roofs = place.roof_shapes(b)
    assert len(roofs) == 2
    for pts, z in roofs:
        assert z.max() == pytest.approx(9.0) and z.min() == pytest.approx(6.5)     # ridge at base + height, eaves below
        A = np.column_stack([pts, np.ones(len(pts))])
        assert np.abs(A @ np.linalg.lstsq(A, z, rcond=None)[0] - z).max() < 1e-9   # one plane
    assert sum(shapely.Polygon(p).area for p, _ in roofs) == pytest.approx(96.0)


def test_bare_earth_takes_a_roof_out_of_a_surface_model():
    n, X, Y = grid(40.0, 1.0)
    ground = 0.05 * X + 3.0
    roof = (np.abs(X) < 10) & (np.abs(Y) < 6)
    out = place.bare_earth(np.where(roof, ground + 9.0, ground), roof)
    assert np.abs(out - ground)[roof].max() < 0.25
    assert np.array_equal(out[~roof], ground[~roof])


def test_densify_keeps_the_ends_and_the_length():
    line = np.array([(0.0, 0.0), (10.0, 0.0), (10.0, 7.0)])
    d = place.densify(line, 2.0)
    assert np.allclose(d[0], line[0]) and np.allclose(d[-1], line[-1])
    assert np.hypot(*np.diff(d, axis=0).T).max() <= 2.0 + 1e-9
    assert any(np.allclose(q, (10.0, 0.0)) for q in d)                          # the corner is still there
