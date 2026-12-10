"""Study 0636: independent checks of ``geo.py`` (map maths: the scene's metres, web-map tiles, pasted places).

Written by an agent that did not write ``geo.py``, from the brief. The projection is compared with ``pyproj`` (PROJ's
exact transverse Mercator), the tiles with the standard "slippy map" formulas written out again here in another form,
``parse_place`` with the links and texts a user pastes.

What these checks found at first (six faults: letters with decimal degrees, decimal minutes, marker against view,
minutes of 60 and more, the date line twice) was fixed in geo.py afterwards; the tests that showed them now pass.
Run with ``-s`` to see the measured numbers.
"""

from __future__ import annotations

import math
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import geo  # noqa: E402

# the centres the brief names: the equator, 52° N, 70° N, 35° S, both sides of the date line
CENTRES = ((0.0, 10.0), (52.0, 4.5), (70.0, 25.0), (-35.0, -58.0), (10.0, 179.97), (-45.0, -179.98))
REACH = 60_000.0        # m


def _proj(lat0: float, lon0: float):
    pyproj = pytest.importorskip("pyproj")
    return pyproj.Proj(f"+proj=tmerc +lat_0={lat0} +lon_0={lon0} +k=1 +x_0=0 +y_0=0 +ellps=WGS84")


def _disc(n: int, seed: int):
    """n random points (x, y) in metres, even over a disc of REACH round the centre."""
    rng = np.random.default_rng(seed)
    r, a = REACH * np.sqrt(rng.uniform(0.0, 1.0, n)), rng.uniform(0.0, 2.0 * np.pi, n)
    return r * np.cos(a), r * np.sin(a)


def _lon_diff(a, b):
    return (np.asarray(a) - np.asarray(b) + 180.0) % 360.0 - 180.0


# ---- Local: latitude / longitude <-> the scene's metres ------------------------------------------------------------

@pytest.mark.parametrize("lat0, lon0", CENTRES)
def test_xy_against_pyproj(lat0, lon0):
    """1,000 random places within 60 km: ``Local.xy`` lands within 1 mm of PROJ's (measured: 0.003 mm at most)."""
    p = _proj(lat0, lon0)
    x, y = _disc(1000, seed=1)
    lon, lat = p(x, y, inverse=True)
    gx, gy = geo.Local(lat0, lon0).xy(lat, lon)
    err = float(np.hypot(gx - x, gy - y).max())
    print(f"\nxy at ({lat0}, {lon0}): largest difference from pyproj {err * 1000:.4f} mm")
    assert err < 0.001
    assert err < 0.00002          # the forward series is far better than the millimetre asked for


@pytest.mark.parametrize("lat0, lon0", CENTRES)
def test_ll_against_pyproj(lat0, lon0):
    """The way back, ``Local.ll``: within 1 mm on the ground of PROJ's (longitudes compared round the date line).

    Measured: up to 0.72 mm at 52° N (0.74 mm at 56°, the worst latitude) – almost all of it in the latitude and the
    same everywhere in the area (the centre itself comes back 0.71 mm south of where it was put in). The way there is
    400 times finer: the inverse series in ``geo.py`` stops one term (n⁴) early. Inside the millimetre, but only just.
    """
    p = _proj(lat0, lon0)
    x, y = _disc(1000, seed=2)
    lon, lat = p(x, y, inverse=True)
    la, lo = geo.Local(lat0, lon0).ll(x, y)
    m_lat, m_lon = geo.metres_per_degree(lat0)
    err = float(np.hypot((la - lat) * m_lat, _lon_diff(lo, lon) * m_lon).max())
    print(f"\nll at ({lat0}, {lon0}): largest difference from pyproj {err * 1000:.3f} mm")
    assert err < 0.001


@pytest.mark.parametrize("lat0, lon0", CENTRES + ((85.0, 0.0), (-85.0, 100.0)))
def test_round_trip(lat0, lon0):
    """There and back: metres → degrees → metres within 1 mm (the inverse's 0.7 mm again), and the centre is (0, 0)."""
    loc = geo.Local(lat0, lon0)
    x, y = _disc(500, seed=3)
    bx, by = loc.xy(*loc.ll(x, y))
    assert float(np.hypot(bx - x, by - y).max()) < 0.001
    cx, cy = loc.xy(lat0, lon0)
    assert abs(float(cx)) < 1e-9 and abs(float(cy)) < 1e-9
    la, lo = loc.ll(0.0, 0.0)
    assert abs(float(la) - lat0) * geo.metres_per_degree(lat0)[0] < 0.001 and abs(float(lo) - lon0) < 1e-12


def test_axes_are_east_and_north():
    loc = geo.Local(52.0, 4.5)
    x, y = loc.xy(52.0, 4.51)
    assert float(x) > 600.0 and abs(float(y)) < 1.0              # a step east is +x
    x, y = loc.xy(52.01, 4.5)
    assert abs(float(x)) < 1e-6 and 1100.0 < float(y) < 1120.0   # a step north is +y, 1,112.7 m per 0.01°


def test_xy_takes_arrays_and_numbers():
    loc = geo.Local(52.0, 4.5)
    x, y = loc.xy(np.array([52.0, 52.1]), np.array([4.5, 4.6]))
    assert x.shape == (2,) and y.shape == (2,)
    x1, y1 = loc.xy(52.1, 4.6)
    assert abs(float(x1) - x[1]) < 1e-9 and abs(float(y1) - y[1]) < 1e-9


def test_ll_keeps_longitude_inside_180():
    _la, lo = geo.Local(10.0, 179.97).ll(20_000.0, 0.0)
    assert -180.0 <= float(lo) <= 180.0


# ---- convergence and scale -----------------------------------------------------------------------------------------

@pytest.mark.parametrize("lat0, lon0", CENTRES)
def test_convergence_against_pyproj(lat0, lon0):
    """``Local.convergence`` equals PROJ's ``meridian_convergence`` – **same sign**, within 0.000001° inside 60 km.

    The sign, in words: positive east of the centre's meridian in the northern hemisphere (west of it in the
    southern). The next test shows what that means in the scene.
    """
    p = _proj(lat0, lon0)
    x, y = _disc(1000, seed=4)
    lon, lat = p(x, y, inverse=True)
    loc = geo.Local(lat0, lon0)
    mine = np.array([loc.convergence(float(a), float(b)) for a, b in zip(lat, lon)])
    theirs = np.asarray(p.get_factors(lon, lat).meridian_convergence)
    print(f"\nconvergence at ({lat0}, {lon0}): up to {np.abs(theirs).max():.3f} deg in the area, largest difference "
          f"from pyproj {np.abs(mine - theirs).max():.2e} deg")
    assert float(np.abs(mine - theirs).max()) < 1e-6
    assert loc.convergence(lat0, lon0) == 0.0


@pytest.mark.parametrize("lat0, lon0, east_m", [(52.0, 4.5, 10_000.0), (52.0, 4.5, -30_000.0), (-35.0, -58.0, 40_000.0),
                                                (70.0, 25.0, 50_000.0), (0.0, 10.0, 50_000.0)])
def test_convergence_is_how_far_plus_y_is_turned_clockwise_from_true_north(lat0, lon0, east_m):
    """Walk 10 m to true north (the latitude grows, the longitude stays): in the scene that step points along
    (−sin c, cos c) with c the convergence. So the scene's +y points to compass bearing c – turned **clockwise** from
    true north seen from above – and c is the number ``sun.blender_sun(..., north_offset_deg=c)`` and the app's
    Weather & time ``north = 90 + c`` want."""
    loc = geo.Local(lat0, lon0)
    la, lo = (float(v) for v in loc.ll(east_m, 5_000.0))
    step = 10.0 / geo.metres_per_degree(la)[0]
    x0, y0 = loc.xy(la, lo)
    x1, y1 = loc.xy(la + step, lo)
    seen = math.degrees(math.atan2(-(float(x1) - float(x0)), float(y1) - float(y0)))
    c = loc.convergence(la, lo)
    assert abs(seen - c) < 2e-5, (seen, c)
    if lat0 > 0:
        assert (c > 0) == (east_m > 0)
    import sun
    vx, vy, _vz = sun.blender_sun(0.0, 0.0, north_offset_deg=c)          # the direction of true north in the scene
    assert abs(math.degrees(math.atan2(-vx, vy)) - seen) < 2e-5


def test_convergence_size_at_10_km():
    """What "up the picture is north" is worth 10 km east of the centre: 0.11° at 52° N, 0.13° at 55°, 0.25° at 70°
    (``geo.Local``'s docstring says "to 0.1 degrees" – a little more in our latitudes), nothing on the equator."""
    got = {}
    for lat in (0.0, 52.0, 55.0, 70.0):
        loc = geo.Local(lat, 5.0)
        la, lo = loc.ll(10_000.0, 0.0)
        got[lat] = loc.convergence(float(la), float(lo))
    assert abs(got[0.0]) < 1e-9
    assert 0.110 < got[52.0] < 0.120 and 0.123 < got[55.0] < 0.133 and 0.24 < got[70.0] < 0.25


@pytest.mark.parametrize("lat0, lon0", CENTRES)
def test_scale_against_pyproj(lat0, lon0):
    """``Local.scale(x)`` against PROJ's point scale: within 0.0000005 inside 60 km (the stretch itself is 0.000044
    at 60 km; ``geo.py`` takes one radius of the Earth where the exact formula has two – 0.7 % of the stretch)."""
    p = _proj(lat0, lon0)
    loc = geo.Local(lat0, lon0)
    x = np.linspace(-REACH, REACH, 41)
    lon, lat = p(x, np.zeros_like(x), inverse=True)
    theirs = np.asarray(p.get_factors(lon, lat).meridional_scale)
    mine = np.array([loc.scale(float(v)) for v in x])
    assert float(np.abs(mine - theirs).max()) < 5e-7
    assert loc.scale(0.0) == 1.0
    assert loc.scale(10_000.0) == loc.scale(-10_000.0)
    assert 1.1e-6 < loc.scale(10_000.0) - 1.0 < 1.3e-6           # "2 parts in a million inside 10 km" holds


def test_scale_is_what_a_length_really_does():
    """No pyproj: two places 100 m apart on the ellipsoid, 50 km east of the centre, are drawn scale(50 km) x 100 m."""
    loc = geo.Local(52.0, 4.5)
    la, lo = (float(v) for v in loc.ll(50_000.0, 0.0))
    m_lat, _m_lon = geo.metres_per_degree(la)
    x0, y0 = loc.xy(la - 50.0 / m_lat, lo)
    x1, y1 = loc.xy(la + 50.0 / m_lat, lo)
    drawn = math.hypot(float(x1) - float(x0), float(y1) - float(y0))
    assert abs(drawn / 100.0 - loc.scale(50_000.0)) < 5e-7


# ---- metres per degree, the quick formula --------------------------------------------------------------------------

def test_metres_per_degree_known_values():
    """Textbook numbers of WGS 84: a degree of latitude is 110,574 m at the equator and 111,694 m at the poles, a
    degree of longitude 111,319 m at the equator."""
    lat_m, lon_m = geo.metres_per_degree(0.0)
    assert abs(lat_m - 110_574.3) < 0.1 and abs(lon_m - 111_319.5) < 0.1
    lat_m, lon_m = geo.metres_per_degree(90.0)
    assert abs(lat_m - 111_694.0) < 0.1 and abs(lon_m) < 1e-6
    pyproj = pytest.importorskip("pyproj")
    g = pyproj.Geod(ellps="WGS84")
    for lat in (0.0, 35.0, 52.0, 70.0):
        lat_m, lon_m = geo.metres_per_degree(lat)
        _a, _b, north = g.inv(5.0, lat - 0.0005, 5.0, lat + 0.0005)
        _a, _b, east = g.inv(5.0 - 0.0005, lat, 5.0 + 0.0005, lat)
        assert abs(north * 1000.0 - lat_m) < 0.01 and abs(east * 1000.0 - lon_m) < 0.01


def test_flat_is_fine_for_1_km_and_metres_off_at_10_km():
    """The quick formula against the projection at 55° N: 0.11 m off 1 km east of the centre, 11 m off at 10 km east
    and 12.5 m on the diagonals (its docstring says 13 m), 0.08 m due north."""
    loc = geo.Local(55.0, 5.0)

    def off(x, y):
        la, lo = loc.ll(x, y)
        fx, fy = geo.flat(55.0, 5.0, la, lo)
        return math.hypot(float(fx) - x, float(fy) - y)
    assert off(1_000.0, 0.0) < 0.2
    assert 10.0 < off(10_000.0, 0.0) < 12.0
    assert 11.5 < off(7_071.0, 7_071.0) < 13.5
    assert off(0.0, 10_000.0) < 0.2


# ---- boxes ---------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("lat0, lon0, w, h", [(52.0, 4.5, 2_000.0, 1_000.0), (0.0, 10.0, 500.0, 500.0),
                                              (70.0, 25.0, 20_000.0, 12_000.0), (-35.0, -58.0, 5_000.0, 8_000.0),
                                              (10.0, 179.99, 5_000.0, 5_000.0)])
def test_box_around_and_box_size(lat0, lon0, w, h):
    """``box_around`` against PROJ (its sides go through the points w/2 east and west, h/2 north and south of the
    centre on the scene's axes) and ``box_size`` against PROJ (it measures along the parallel and the meridian
    through the box's middle), each within a millimetre.

    The two are not exact opposites, and need not be: a box in degrees is not a rectangle in metres. Going there and
    back the width comes out w³ tan²(lat) / (8 R²) smaller – 0.03 mm for 2 km at 52° N, 184 mm for 20 km at 70° N
    (where the box's top side is 103 m shorter than its bottom side anyway). The test checks that this, and nothing
    more, is the difference.
    """
    west, south, east, north = geo.box_around(lat0, lon0, w, h)
    east_on = east + 360.0 if east < west else east          # a box across the date line: east is past 180
    assert west < lon0 < east_on and south < lat0 < north
    assert abs((west + east_on) / 2.0 - lon0) < 1e-9                 # the box is centred on the point
    got_w, got_h, got_km2 = geo.box_size(west, south, east, north)
    r = geo.A / math.sqrt(1.0 - geo.E2 * math.sin(math.radians(lat0)) ** 2)
    narrower = w ** 3 * math.tan(math.radians(lat0)) ** 2 / (8.0 * r * r)
    assert abs(got_w - (w - narrower)) < 0.002 and abs(got_h - h) < 0.002
    assert abs(got_km2 - got_w * got_h / 1e6) < 1e-9
    # independent: the same four sides and the same two lengths from PROJ
    p = _proj(lat0, lon0)
    m_lat, m_lon = geo.metres_per_degree(lat0)
    assert abs(_lon_diff(p(-w / 2.0, 0.0, inverse=True)[0], west)) * m_lon < 0.001
    assert abs(_lon_diff(p(w / 2.0, 0.0, inverse=True)[0], east)) * m_lon < 0.001
    assert abs(p(0.0, -h / 2.0, inverse=True)[1] - south) * m_lat < 0.001
    assert abs(p(0.0, h / 2.0, inverse=True)[1] - north) * m_lat < 0.001
    mid_lat, mid_lon = (south + north) / 2.0, (west + east_on) / 2.0
    q = _proj(mid_lat, mid_lon)
    assert abs((q(east, mid_lat)[0] - q(west, mid_lat)[0]) - got_w) < 0.001
    assert abs((q(mid_lon, north)[1] - q(mid_lon, south)[1]) - got_h) < 0.001


def test_box_size_across_the_date_line():
    w, h, _km2 = geo.box_size(179.9, 10.0, -179.9, 10.1)
    assert 21_000.0 < w < 23_000.0 and 11_000.0 < h < 11_200.0


# ---- web-map tiles -------------------------------------------------------------------------------------------------

def _tile_standard(lat: float, lon: float, zoom: int) -> tuple[int, int]:
    """The slippy-map formula as the OpenStreetMap wiki writes it (ln(tan + sec), not asinh)."""
    n = 2 ** zoom
    phi = math.radians(lat)
    return (int(math.floor((lon + 180.0) / 360.0 * n)),
            int(math.floor((1.0 - math.log(math.tan(phi) + 1.0 / math.cos(phi)) / math.pi) / 2.0 * n)))


def test_tile_of_known_tiles():
    assert geo.tile_of(0.0, 0.0, 0) == (0, 0)                     # zoom 0: the whole world is one tile
    assert geo.tile_of(52.0, 4.5, 0) == (0, 0) and geo.tile_of(-80.0, -179.0, 0) == (0, 0)
    assert geo.tile_of(0.0001, -0.0001, 1) == (0, 0) and geo.tile_of(-0.0001, 0.0001, 1) == (1, 1)
    assert geo.tile_of(51.5074, -0.1278, 10) == (511, 340)        # central London: tile 10/511/340
    assert geo.tile_of(53.5373, 9.9180, 15) == _tile_standard(53.5373, 9.9180, 15) == (17286, 10592)


def test_tile_of_against_the_standard_formula():
    rng = np.random.default_rng(5)
    for _ in range(2000):
        lat, lon, zoom = float(rng.uniform(-85.0, 85.0)), float(rng.uniform(-180.0, 179.999)), int(rng.integers(0, 20))
        assert geo.tile_of(lat, lon, zoom) == _tile_standard(lat, lon, zoom), (lat, lon, zoom)


def test_tile_of_stays_on_the_map():
    """Past the map's edge (latitudes beyond 85.05°, longitude 180) the nearest tile is given, never a number
    outside 0 … 2^zoom − 1."""
    assert geo.tile_of(89.9, 0.0, 3) == (4, 0) and geo.tile_of(-89.9, 0.0, 3) == (4, 7)
    assert geo.tile_of(52.0, 180.0, 3)[0] == 7 and geo.tile_of(52.0, -180.0, 3)[0] == 0


def test_tile_pixel_ll():
    lat, lon = geo.tile_pixel_ll(0, 0, 0, 127.5, 127.5)           # the middle of the world tile
    assert abs(float(lat)) < 1e-12 and abs(float(lon)) < 1e-12
    lat, lon = geo.tile_pixel_ll(0, 0, 0, -0.5, -0.5)             # its top-left corner: the map's edge
    assert abs(float(lat) - 85.0511287798066) < 1e-9 and float(lon) == -180.0
    # pixel centres against the inverse formula in its other form (the Gudermannian: 2 atan(exp(y)) − 90°)
    x0, y0, zoom = 17286, 10592, 15
    px, py = np.array([0.0, 100.0, 255.0]), np.array([0.0, 37.0, 255.0])
    lat, lon = geo.tile_pixel_ll(x0, y0, zoom, px, py)
    n = 2 ** zoom
    for k in range(3):
        fx, fy = x0 + (px[k] + 0.5) / 256.0, y0 + (py[k] + 0.5) / 256.0
        want_lat = math.degrees(2.0 * math.atan(math.exp(math.pi * (1.0 - 2.0 * fy / n))) - math.pi / 2.0)
        assert abs(lat[k] - want_lat) < 1e-10 and abs(lon[k] - (fx / n * 360.0 - 180.0)) < 1e-10
        assert geo.tile_of(float(lat[k]), float(lon[k]), zoom) == (x0, y0)       # … and they lie in their own tile
    lat, lon = geo.tile_pixel_ll(x0, y0, zoom, 256.0, 256.0)      # one pixel further: the tile down to the right
    assert geo.tile_of(float(lat), float(lon), zoom) == (x0 + 1, y0 + 1)
    lat512, lon512 = geo.tile_pixel_ll(x0, y0, zoom, 511.0, 511.0, size=512)     # 512-pixel tiles: the same ground
    assert geo.tile_of(float(lat512), float(lon512), zoom) == (x0, y0)


def test_tile_metres_per_pixel():
    assert abs(geo.tile_metres_per_pixel(0.0, 0) - 156_543.03392804097) < 1e-6      # the well-known number
    assert abs(geo.tile_metres_per_pixel(60.0, 0) - 156_543.03392804097 / 2.0) < 1e-6
    assert abs(geo.tile_metres_per_pixel(0.0, 17) - 156_543.03392804097 / 2 ** 17) < 1e-9
    assert abs(geo.tile_metres_per_pixel(52.0, 15, size=512) - geo.tile_metres_per_pixel(52.0, 15) / 2.0) < 1e-12


def test_tile_metres_per_pixel_is_the_ground_size_within_one_percent():
    """The size on the real (ellipsoid) ground of one pixel, from two neighbouring pixel centres. The formula is the
    sphere's, so on the ground a pixel is up to 0.67 % smaller north–south (at the equator) and up to 0.3 % larger
    east–west (towards the poles; 0.2 % at 52° N) than the number says. Fine for "how sharp is this map"; a picture is
    placed by ``tile_pixel_ll`` and ``Local.xy``, which are exact."""
    seen = []
    for lat0, lon0, zoom in ((52.0, 4.5, 17), (0.0, 10.0, 15), (70.0, 25.0, 16), (-35.0, -58.0, 18)):
        x0, y0 = geo.tile_of(lat0, lon0, zoom)
        lat, lon = geo.tile_pixel_ll(x0, y0, zoom, np.array([100.0, 101.0, 100.0]), np.array([100.0, 100.0, 101.0]))
        x, y = geo.Local(float(lat[0]), float(lon[0])).xy(lat, lon)
        nominal = geo.tile_metres_per_pixel(float(lat[0]), zoom)
        east_west = math.hypot(x[1] - x[0], y[1] - y[0]) / nominal - 1.0
        north_south = math.hypot(x[2] - x[0], y[2] - y[0]) / nominal - 1.0
        seen.append(f"{lat0:g}: {east_west * 100:+.2f} % / {north_south * 100:+.2f} %")
        assert 0.0 <= east_west < 0.0035 and -0.007 < north_south < 0.003
    print("\na pixel on the ground against tile_metres_per_pixel, east-west / north-south, by latitude: "
          + "; ".join(seen))


# ---- a pasted place ------------------------------------------------------------------------------------------------

HAMBURG = (53.5373, 9.918)


def _is(got, lat, lon, zoom="any", tol=1e-9):
    assert got is not None, "not understood"
    assert len(got) == 3
    assert abs(got[0] - lat) < tol and abs(got[1] - lon) < tol, got
    if zoom != "any":
        assert got[2] == zoom, got


@pytest.mark.parametrize("text, zoom", [
    ("https://www.openstreetmap.org/#map=15/53.5373/9.9180", 15.0),
    ("https://www.openstreetmap.org/#map=15/53.5373/9.9180&layers=N", 15.0),
    ("https://www.openstreetmap.org/?mlat=53.5373&mlon=9.9180", None),
    ("https://www.openstreetmap.org/search?query=53.5373%2C9.9180#map=15/53.5373/9.9180", 15.0),
    ("https://www.google.com/maps/@53.5373,9.918,15z", 15.0),
    ("https://www.google.com/maps/@53.5373,9.918,15z?entry=ttu", 15.0),
    ("https://www.google.com/maps/place/Hamburg/@53.5373,9.918,15z/data=!3m1!4b1", 15.0),
    ("https://www.google.com/maps/@53.5373,9.918,1234m/data=!3m1!1e3", None),       # satellite view: metres, no zoom
    ("https://www.google.com/maps?q=53.5373,9.918", None),
    ("https://www.google.com/maps?q=53.5373%2C9.918", None),
    ("https://www.google.com/maps/search/?api=1&query=53.5373,9.918", None),
    ("https://www.bing.com/maps?cp=53.5373~9.918&lvl=15", None),
    ("https://maps.apple.com/?ll=53.5373,9.918&z=15", None),
    ("geo:53.5373,9.918", None),
    ("geo:53.5373,9.918?z=15", None),
    ("53.5373, 9.9180", None),
    ("53.5373,9.9180", None),
    ("  53.5373 ,  9.9180  ", None),
    ("53.5373 9.9180", None),
    ("53.5373;9.9180", None),
])
def test_parse_place_links_and_plain_numbers(text, zoom):
    _is(geo.parse_place(text), *HAMBURG, zoom=zoom)


@pytest.mark.parametrize("text, lat, lon, zoom", [
    ("https://www.openstreetmap.org/#map=17/-33.8568/151.2153", -33.8568, 151.2153, 17.0),      # Sydney
    ("https://www.google.com/maps/@-33.8568,151.2153,17.5z", -33.8568, 151.2153, 17.5),
    ("https://www.google.com/maps/@40.7128,-74.006,12z", 40.7128, -74.006, 12.0),               # New York
    ("https://www.bing.com/maps?cp=-34.6037~-58.3816", -34.6037, -58.3816, None),               # Buenos Aires
    ("geo:-34.6037,-58.3816", -34.6037, -58.3816, None),
    ("-33.8568, 151.2153", -33.8568, 151.2153, None),
    ("40.7128, -74.0060", 40.7128, -74.006, None),
    ("0, 0", 0.0, 0.0, None),
    ("90, 180", 90.0, 180.0, None),
    ("-90, -180", -90.0, -180.0, None),
])
def test_parse_place_south_and_west(text, lat, lon, zoom):
    _is(geo.parse_place(text), lat, lon, zoom=zoom)


@pytest.mark.parametrize("text, lat, lon", [
    ("53°32'14.3\"N 9°55'04.8\"E", 53.0 + 32.0 / 60.0 + 14.3 / 3600.0, 9.0 + 55.0 / 60.0 + 4.8 / 3600.0),
    ("53° 32' 14.3\" N, 9° 55' 4.8\" E", 53.0 + 32.0 / 60.0 + 14.3 / 3600.0, 9.0 + 55.0 / 60.0 + 4.8 / 3600.0),
    ("53°32′14.3″N 9°55′04.8″E", 53.0 + 32.0 / 60.0 + 14.3 / 3600.0, 9.0 + 55.0 / 60.0 + 4.8 / 3600.0),   # ′ ″
    ("9°55'04.8\"E 53°32'14.3\"N", 53.0 + 32.0 / 60.0 + 14.3 / 3600.0, 9.0 + 55.0 / 60.0 + 4.8 / 3600.0),  # lon first
    ("33°51'24.5\"S 151°12'55.1\"E", -(33.0 + 51.0 / 60.0 + 24.5 / 3600.0), 151.0 + 12.0 / 60.0 + 55.1 / 3600.0),
    ("40°42'46\"N 74°00'22\"W", 40.0 + 42.0 / 60.0 + 46.0 / 3600.0, -(74.0 + 22.0 / 3600.0)),
    ("34°36'13\"s 58°22'54\"w", -(34.0 + 36.0 / 60.0 + 13.0 / 3600.0), -(58.0 + 22.0 / 60.0 + 54.0 / 3600.0)),
])
def test_parse_place_degrees_minutes_seconds(text, lat, lon):
    _is(geo.parse_place(text), lat, lon, zoom=None)
    assert abs(geo.parse_place("53°32'14.3\"N 9°55'04.8\"E")[0] - 53.5373) < 2e-5      # the same spot as the links


@pytest.mark.parametrize("text", [
    "hello world", "", "   ", "12", "1.5.2", "version 3.14, 2.71", "5 kg, 3 m", "2026-12-10 21:44",
    "tel:+31 20 1234567", "https://example.com/page?id=5", "https://goo.gl/maps/abc123",
    "53,5373, 9,9180",                      # decimal commas: two readings possible, so none is taken
    "53.5373",                              # one number is no place
    "53°32'14.3\"N 54°32'14.3\"N",          # two latitudes
])
def test_parse_place_garbage_is_none(text):
    assert geo.parse_place(text) is None


@pytest.mark.parametrize("text", [
    "95.0, 10.0", "-90.5, 10.0", "53.5, 190.0", "53.5, -180.5",
    "https://www.openstreetmap.org/#map=15/95.0/9.9180", "https://www.google.com/maps/@91,9.918,15z",
    "geo:95,10", "95°00'00\"N 9°55'04.8\"E",
])
def test_parse_place_out_of_range_is_none(text):
    assert geo.parse_place(text) is None


@pytest.mark.parametrize("text, lat, lon", [
    ("53.5373 N 9.9180 E", 53.5373, 9.918),
    ("53.5373° N, 9.9180° E", 53.5373, 9.918),
    ("53.5373N 9.9180E", 53.5373, 9.918),
    ("N 53.5373 E 9.9180", 53.5373, 9.918),
    ("33.8568 S 151.2153 E", -33.8568, 151.2153),
    ("40.7128 N 74.0060 W", 40.7128, -74.006),
])
def test_parse_place_decimal_degrees_with_letters(text, lat, lon):
    _is(geo.parse_place(text), lat, lon, zoom=None)


def test_parse_place_degrees_and_decimal_minutes():
    _is(geo.parse_place("53°32.238'N 9°55.080'E"), 53.0 + 32.238 / 60.0, 9.0 + 55.08 / 60.0, zoom=None)


def test_parse_place_osm_marker_wins_over_the_view():
    got = geo.parse_place("https://www.openstreetmap.org/?mlat=53.5373&mlon=9.9180#map=15/53.5400/9.9200")
    _is(got, 53.5373, 9.918, zoom=15.0)


def test_parse_place_refuses_75_minutes():
    assert geo.parse_place("53°75'14\"N 9°55'04\"E") is None


def test_parse_place_looks_nothing_up():
    """A short link or a name holds no numbers: None, and no network is touched (the function has no way to)."""
    src = open(geo.__file__, encoding="utf-8").read()
    assert "urllib" not in src and "requests" not in src and "socket" not in src
    assert geo.parse_place("https://maps.app.goo.gl/AbCdEf123") is None
    assert geo.parse_place("Hamburg, Germany") is None
