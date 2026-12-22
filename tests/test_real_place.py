"""Task 0801: core/geo.py and core/sun.py – where on earth, and where the sun stands (no Blender, no network).

The first part is this task's own: stored values of pyproj and pvlib (tests/data/place, written by
tasks/0801/make_reference.py), the date line, the poles, the southern half, summer time, the leap day, what is asked
and what is refused. The second part is study 0636's tests that need no other library, on the app's modules.
"""

from __future__ import annotations

import ast
import json
import math
import warnings
import zoneinfo
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pytest

from fresing_render.core import geo, sun, weather

DATA = Path(__file__).parent / "data" / "place"
CENTRES = ((0.0, 10.0), (52.0, 4.5), (70.0, 25.0), (-35.0, -58.0), (10.0, 179.97), (-45.0, -179.98))
REACH = 60_000.0        # m
HAMBURG = (53.5373, 9.918)


def _wrap(a):
    return (a + 180.0) % 360.0 - 180.0


def _utc(*a):
    return datetime(*a, tzinfo=timezone.utc)


# ---- stored values of pyproj and pvlib -----------------------------------------------------------------------------

def _rows(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))["rows"]


def test_projection_against_the_stored_pyproj_values():
    """Nine centres (both poles, the date line, the southern half), places up to 60 km away: there and back within
    0.01 mm, convergence within 0.000001 degrees, scale within 0.0000005."""
    rows = _rows("geo_reference.json")
    assert len(rows) == 108
    for lat0, lon0, x, y, lat, lon, convergence, scale in rows:
        loc = geo.Local(lat0, lon0)
        gx, gy = loc.xy(lat, lon)
        assert math.hypot(gx - x, gy - y) < 1e-5, (lat0, lon0, x, y)
        la, lo = loc.ll(x, y)
        m_lat, m_lon = geo.metres_per_degree(lat)
        assert math.hypot((la - lat) * m_lat, _wrap(lo - lon) * m_lon) < 1e-5, (lat0, lon0, x, y)
        assert abs(_wrap(loc.convergence(lat, lon) - convergence)) < 1e-6
        assert abs(loc.scale(x) - scale) < 5e-7


def test_sun_against_the_stored_spa_values():
    """132 moments 1950-2100 (leap days, both poles, both names of the date line, Sydney) within 0.003 degrees."""
    rows = _rows("sun_reference.json")
    assert len(rows) == 132
    for utc, lat, lon, height, az, el, seen in rows:
        when = datetime.fromisoformat(utc)
        a, e = sun.position(when, lat, lon, height, refraction=False)
        assert abs(_wrap(a - az)) * math.cos(math.radians(el)) < 0.003 and abs(e - el) < 0.003, (utc, lat, lon)
        assert abs(sun.position(when, lat, lon, height)[1] - seen) < 0.003, (utc, lat, lon)


# ---- the date line, the poles, the southern half --------------------------------------------------------------------

def test_the_date_line_is_no_edge():
    loc = geo.Local(10.0, 179.99)
    x, y = loc.xy(10.0, np.array([179.98, -179.98]))                  # 1.1 km west, 3.3 km east
    assert -1100.0 < x[0] < -1090.0 and 3280.0 < x[1] < 3300.0 and abs(y).max() < 1.0
    west, south, east, north = geo.box_around(10.0, 180.0, 2000.0, 1000.0)
    assert west > 179.9 and east < -179.9 and south < 10.0 < north
    assert geo.box_size(west, south, east, north)[0] == pytest.approx(2000.0, abs=0.01)
    a = sun.position(datetime(2026, 3, 20), 10.0, 180.0)
    b = sun.position(datetime(2026, 3, 20), 10.0, -180.0)
    assert a == pytest.approx(b, abs=1e-9)


@pytest.mark.parametrize("pole", [90.0, -90.0])
def test_the_poles(pole):
    with warnings.catch_warnings():
        warnings.simplefilter("error")                                # no "divide by zero" on the way
        loc = geo.Local(pole, 0.0)
        near = math.copysign(90.0 - 1000.0 / geo.metres_per_degree(pole)[0], pole)
        for lon, want in ((0.0, (0.0, -1.0)), (90.0, (1.0, 0.0)), (180.0, (0.0, 1.0)), (-90.0, (-1.0, 0.0))):
            x, y = loc.xy(near, lon)                                  # 1 km from the pole, all the way round it
            want = (want[0], math.copysign(1.0, pole) * want[1])
            assert (x / 1000.0, y / 1000.0) == pytest.approx(want, abs=1e-5)
            la, lo = loc.ll(x, y)
            assert la == pytest.approx(near, abs=1e-10) and abs(_wrap(lo - lon)) < 1e-6
        assert loc.xy(pole, 123.0) == pytest.approx((0.0, 0.0), abs=1e-6)
    with pytest.raises(ValueError, match="reaches a pole"):
        geo.box_around(math.copysign(89.999, pole), 0.0, 2000.0, 2000.0)
    geo.box_around(math.copysign(89.9, pole), 0.0, 2000.0, 2000.0)
    # half a year of day, half a year of night; the sun goes round level
    summer, winter = (6, 12) if pole > 0 else (12, 6)
    heights = [sun.position(datetime(2026, summer, 21, h), pole, 0.0, refraction=False)[1] for h in range(0, 24, 3)]
    assert min(heights) > 23.4 and max(heights) - min(heights) < 0.01
    assert sun.position(datetime(2026, winter, 21, 12), pole, 0.0)[1] < -23.4
    for month in (6, 12):
        rise, _noon, down = sun.rise_set(date(2026, month, 21), pole, 0.0)
        assert rise is None and down is None


def test_the_southern_half():
    noon_june = sun.rise_set(date(2026, 6, 21), -33.8568, 151.2153)[1]
    noon_dec = sun.rise_set(date(2026, 12, 21), -33.8568, 151.2153)[1]
    az, low = sun.position(noon_june, -33.8568, 151.2153)
    assert abs(_wrap(az)) < 0.01 and low == pytest.approx(90.0 - 33.857 - 23.44, abs=0.1)     # midwinter, in the north
    assert sun.position(noon_dec, -33.8568, 151.2153)[1] == pytest.approx(90.0 - 33.857 + 23.44, abs=0.1)
    x, y = geo.Local(-33.8568, 151.2153).xy(-33.85, 151.22)
    assert x > 0.0 and y > 0.0                                        # +y is north there too


@pytest.mark.parametrize("lat, lon", [(90.1, 0.0), (0.0, 180.5), (float("nan"), 0.0), (0.0, float("inf"))])
def test_no_place_on_earth_is_refused(lat, lon):
    for call in (lambda: geo.Local(lat, lon), lambda: geo.box_around(lat, lon, 100.0, 100.0),
                 lambda: sun.position(datetime(2026, 1, 1), lat, lon), lambda: sun.rise_set(date(2026, 1, 1), lat, lon)):
        with pytest.raises(ValueError, match="Not a place on earth"):
            call()


def test_an_area_needs_a_size():
    with pytest.raises(ValueError, match="width and a height"):
        geo.box_around(52.0, 4.5, 0.0, 100.0)


# ---- leap day, the clock -------------------------------------------------------------------------------------------

def test_leap_day():
    days = [sun.rise_set(d, 52.0, 4.5) for d in (date(2028, 2, 28), date(2028, 2, 29), date(2028, 3, 1))]
    assert days[1][1].date() == date(2028, 2, 29)
    lengths = [(down - rise).total_seconds() for rise, _noon, down in days]
    assert 180.0 < lengths[1] - lengths[0] < 300.0 and 180.0 < lengths[2] - lengths[1] < 300.0      # no jump
    assert sun.to_utc(datetime(2028, 2, 29, 0, 30), 1.0, "eu") == _utc(2028, 2, 28, 23, 30)


@pytest.mark.parametrize("rule, offset, zone, year", [
    ("eu", 1.0, "Europe/Amsterdam", 2026), ("eu", 0.0, "Europe/London", 2027), ("eu", 2.0, "Europe/Helsinki", 1996),
    ("us", -5.0, "America/New_York", 2026), ("us", -8.0, "America/Los_Angeles", 2007),
    ("us", -3.5, "America/St_Johns", 2028), ("au", 10.0, "Australia/Sydney", 2026), ("au", 9.5, "Australia/Adelaide", 2008),
])
def test_summer_time_against_the_time_zone_tables(rule, offset, zone, year):
    """Every half hour of a year against Python's zone tables (which Blender on Windows does not have). The same
    changes, the hour that is skipped refused, the hour that comes twice both ways."""
    try:
        tz = zoneinfo.ZoneInfo(zone)
    except zoneinfo.ZoneInfoNotFoundError:                            # a Python without the tables: the fixed days below
        return
    skipped = twice = 0
    clock = datetime(year, 1, 1)
    while clock.year == year:
        first, second = (clock.replace(tzinfo=tz, fold=f).astimezone(timezone.utc) for f in (0, 1))
        if first.astimezone(tz).replace(tzinfo=None) != clock:
            skipped += 1
            with pytest.raises(ValueError, match="does not exist"):
                sun.to_utc(clock, offset, rule)
        else:
            twice += first != second
            assert sun.to_utc(clock, offset, rule) == first, clock
            assert sun.to_utc(clock, offset, rule, second=True) == second, clock
        clock += timedelta(minutes=30)
    assert skipped == 2 and twice == 2


def test_summer_time_change_on_known_days():
    ams = lambda *a, **k: sun.to_utc(datetime(*a), 1.0, "eu", **k)                               # noqa: E731
    assert ams(2026, 3, 29, 1, 59) == _utc(2026, 3, 29, 0, 59) and ams(2026, 3, 29, 3, 0) == _utc(2026, 3, 29, 1, 0)
    with pytest.raises(ValueError, match="02:30 on 29 March 2026 does not exist"):
        ams(2026, 3, 29, 2, 30)
    assert ams(2026, 10, 25, 2, 30) == _utc(2026, 10, 25, 0, 30)
    assert ams(2026, 10, 25, 2, 30, second=True) == _utc(2026, 10, 25, 1, 30)
    assert sun.to_utc(datetime(2026, 11, 1, 12), -5.0, "us") == _utc(2026, 11, 1, 17)            # New York, standard again
    assert sun.to_utc(datetime(2026, 1, 1, 12), 10.0, "au") == _utc(2026, 1, 1, 1)               # Sydney, summer
    # the sun does not jump with the clock: an hour on the clock later is the same light
    before, after = ams(2026, 3, 28, 12), ams(2026, 3, 29, 13)
    a, b = sun.position(before, 52.0, 4.5), sun.position(after, 52.0, 4.5)
    assert a == pytest.approx(b, abs=0.5)


def test_a_clock_without_summer_time_and_what_is_refused():
    assert sun.to_utc(datetime(2026, 7, 1, 12), 5.5) == _utc(2026, 7, 1, 6, 30)                  # India
    assert sun.to_utc(datetime(2026, 1, 1, 0, 30), 1.0) == _utc(2025, 12, 31, 23, 30)
    for args, why in (((datetime(1980, 7, 1), 1.0, "eu"), "holds from 1996"), ((datetime(2026, 7, 1), 15.0), "no time zone"),
                      ((datetime(2026, 7, 1), 1.0, "mars"), "Unknown"), ((_utc(2026, 7, 1), 1.0), "time zone of its own")):
        with pytest.raises(ValueError, match=why):
            sun.to_utc(*args)


# ---- reading a place: never a guess ---------------------------------------------------------------------------------

@pytest.mark.parametrize("text", ["53.5373, 9.9180", "53.5373 9.9180", "53.5373°, 9.9180°", "53,5373; 9,9180",
                                  "53,5373 9,9180"])
def test_two_bare_numbers_are_asked_about(text):
    got = geo.read_place(text)
    assert got.status == "ask" and got.lat is None and got.lon is None
    assert got.choices == ((53.5373, 9.918), (9.918, 53.5373))
    assert "53.5373 N 9.918 E, or 9.918 N 53.5373 E" in got.message


@pytest.mark.parametrize("text, lat, lon", [
    ("53.5373 N 9.9180 E", 53.5373, 9.918), ("9.9180 E, 53.5373 N", 53.5373, 9.918),
    ("53,5373° N, 9,9180° E", 53.5373, 9.918), ("lat 53.5373 lon 9.9180", 53.5373, 9.918),
    ("Longitude: 9.9180, Latitude: 53.5373", 53.5373, 9.918), ("N53 32 E9 55", 53.0 + 32 / 60, 9.0 + 55 / 60),
    ("53 32 14 N 9 55 4 E", 53.0 + 32 / 60 + 14 / 3600, 9.0 + 55 / 60 + 4 / 3600),
    ("\N{MINUS SIGN}33.8568, 151.2153", -33.8568, 151.2153),          # only one of the two can be the latitude
    ("7.5, 7.5", 7.5, 7.5),                                           # the same both ways round
    ("https://www.google.com/maps/place/X/@53.5,9.8,15z/data=!3m1!4b1!8m2!3d53.5373!4d9.918", 53.5373, 9.918),  # the pin
    ("https://www.google.com/maps?q=53.5373,+9.9180", 53.5373, 9.918),
    ("www.openstreetmap.org/#map=15/53.5373/9.9180", 53.5373, 9.918),
])
def test_a_sure_place(text, lat, lon):
    got = geo.read_place(text)
    assert got.status == "ok" and got.message == "" and got.choices == ()
    assert (got.lat, got.lon) == pytest.approx((lat, lon), abs=1e-9)


@pytest.mark.parametrize("text, why", [
    ("151.2153, -33.8568", "Were the two numbers swapped"), ("95 N 10 E", "no latitude"), ("53 N 200 E", "no longitude"),
    ("53,53", "one number or two"), ("53 N 9 S", "one north or south"), ("53°75'N 9°E", "up to 59"),
    ("53.5°32'N 9°E", "may have decimals"), ("https://maps.app.goo.gl/AbC", "short link"), ("", "Nothing was typed"),
    ("https://maps.apple.com/?q=12,5+Main+Street", "no coordinates"), ("Hamburg", "not a place"),
    ("1234 N 5 E", "not a place"), ("53 N 1234 E", "not a place"),    # never 123 degrees 4 minutes
])
def test_a_refusal_says_why_and_what_to_do(text, why):
    got = geo.read_place(text)
    assert got.status == "no" and got.lat is None and why in got.message and "53.5373 N 9.9180 E" in got.message


def test_in_words_reads_back_without_a_question():
    for lat, lon in ((53.5373, 9.918), (-33.8568, 151.2153), (0.0, -0.0000012), (90.0, 180.0)):
        got = geo.read_place(geo.in_words(lat, lon))
        assert got.status == "ok" and (got.lat, got.lon) == pytest.approx((lat, lon), abs=1e-7)


def test_north_for_the_apps_weather():
    """``weather.py`` with north = 90 + the convergence puts the sun where ``blender_sun`` does."""
    for bearing, c in ((0.0, 0.0), (155.0, 0.1), (270.0, -2.5)):
        az = math.radians(weather.to_scene_az(bearing, 90.0 + c))
        assert (math.cos(az), math.sin(az)) == pytest.approx(sun.blender_sun(bearing, 0.0, c)[:2], abs=1e-12)


# ==== study 0636's own tests, on the app's modules ====================================================================

def _disc(n: int, seed: int):
    """n random points (x, y) in metres, even over a disc of REACH round the centre."""
    rng = np.random.default_rng(seed)
    r, a = REACH * np.sqrt(rng.uniform(0.0, 1.0, n)), rng.uniform(0.0, 2.0 * np.pi, n)
    return r * np.cos(a), r * np.sin(a)


def _tile_standard(lat: float, lon: float, zoom: int) -> tuple[int, int]:
    """The slippy-map formula as the OpenStreetMap wiki writes it (ln(tan + sec), not asinh)."""
    n = 2 ** zoom
    phi = math.radians(lat)
    return (int(math.floor((lon + 180.0) / 360.0 * n)),
            int(math.floor((1.0 - math.log(math.tan(phi) + 1.0 / math.cos(phi)) / math.pi) / 2.0 * n)))


def _is(got, lat, lon, zoom="any", tol=1e-9):
    assert got is not None, "not understood"
    assert len(got) == 3
    assert abs(got[0] - lat) < tol and abs(got[1] - lon) < tol, got
    if zoom != "any":
        assert got[2] == zoom, got


def test_metres_per_degree_known_values():
    """WGS 84: a degree of latitude is 110,574 m at the equator and 111,694 m at the poles, one of longitude 111,319 m."""
    assert geo.metres_per_degree(0.0) == pytest.approx((110_574.3, 111_319.5), abs=0.1)
    assert geo.metres_per_degree(90.0) == pytest.approx((111_694.0, 0.0), abs=0.1)


@pytest.mark.parametrize("lat0, lon0", CENTRES + ((85.0, 0.0), (-85.0, 100.0)))
def test_round_trip(lat0, lon0):
    """There and back: metres → degrees → metres within 1 mm, and the centre is (0, 0)."""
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


def test_scale_is_what_a_length_really_does():
    """No pyproj: two places 100 m apart on the ellipsoid, 50 km east of the centre, are drawn scale(50 km) x 100 m."""
    loc = geo.Local(52.0, 4.5)
    la, lo = (float(v) for v in loc.ll(50_000.0, 0.0))
    m_lat, _m_lon = geo.metres_per_degree(la)
    x0, y0 = loc.xy(la - 50.0 / m_lat, lo)
    x1, y1 = loc.xy(la + 50.0 / m_lat, lo)
    drawn = math.hypot(float(x1) - float(x0), float(y1) - float(y0))
    assert abs(drawn / 100.0 - loc.scale(50_000.0)) < 5e-7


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


def test_box_size_across_the_date_line():
    w, h, _km2 = geo.box_size(179.9, 10.0, -179.9, 10.1)
    assert 21_000.0 < w < 23_000.0 and 11_000.0 < h < 11_200.0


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
    src = Path(geo.__file__).read_text(encoding="utf-8")
    assert "urllib" not in src and "requests" not in src and "socket" not in src
    assert geo.parse_place("https://maps.app.goo.gl/AbCdEf123") is None
    assert geo.parse_place("Hamburg, Germany") is None


def test_only_the_standard_library():
    """sun.py must run inside Blender with nothing installed: it imports math and datetime, nothing else."""
    tree = ast.parse(Path(sun.__file__).read_text(encoding="utf-8"))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            names.add((node.module or "").split(".")[0])
    assert names <= {"__future__", "math", "datetime"}, names


def test_naive_and_aware_moments_agree():
    aware = datetime(2026, 12, 10, 13, 0, tzinfo=timezone(timedelta(hours=1)))       # 13:00 in Amsterdam
    naive_utc = datetime(2026, 12, 10, 12, 0)
    assert sun.position(aware, 52.37, 4.90) == sun.position(naive_utc, 52.37, 4.90)


def test_nrel_spa_worked_example():
    """17 Oct 2003 12:30:30 local time, zone −7 h, Golden (Colorado): longitude −105.1786, latitude 39.742476,
    1830.14 m, 820 mbar, 11 °C, ΔT 67 s. The paper gives topocentric zenith 50.11162° (with its refraction) and
    azimuth 194.34024° eastward from north.

    Tolerance 0.003°: this file's own measured accuracy against the full algorithm is 0.0015° (it carries 12 of the
    planets' terms, SPA some 2,000), so the published digits cannot be met exactly; 0.003° is what the sun moves
    across the sky in 0.7 s. The refraction is NOT a reason for slack here: the example's pressure and
    temperature are handed over and the formula is the paper's own (at 40° up it adds 0.016°). Measured: zenith
    0.0002° and azimuth 0.0004° from the paper.
    """
    when = datetime(2003, 10, 17, 12, 30, 30, tzinfo=timezone(timedelta(hours=-7)))
    az, el = sun.position(when, 39.742476, -105.1786, 1830.14, refraction=True, delta_t=67.0,
                          pressure_mbar=820.0, temperature_c=11.0)
    az0, el0 = sun.position(when, 39.742476, -105.1786, 1830.14, refraction=False, delta_t=67.0)
    print(f"\nNREL example: zenith {90.0 - el:.5f} (paper 50.11162), azimuth {az:.5f} (paper 194.34024), "
          f"true elevation {el0:.5f} (paper 39.87205)")
    assert abs((90.0 - el) - 50.11162) < 0.003
    assert abs(az - 194.34024) < 0.003
    assert az0 == az                                           # the air lifts the sun, it does not turn it
    assert abs(el0 - 39.87205) < 0.003                         # the paper's elevation before refraction
    assert abs((el - el0) - 0.01633) < 0.0001                  # … and its refraction


def test_rise_set_is_where_the_sun_touches_the_horizon():
    """At the returned moments the sun's centre stands 0.8333° below the horizon (no pvlib needed)."""
    for day, lat, lon in ((date(2026, 6, 21), 52.0, 4.5), (date(2026, 12, 21), 52.0, 4.5),
                          (date(2030, 3, 20), 0.0, 100.0),
                          (date(1999, 9, 1), -35.0, -58.0), (date(2026, 4, 1), 60.0, 179.5)):
        rise, noon, down = sun.rise_set(day, lat, lon)
        assert rise < noon < down
        for moment in (rise, down):
            _az, el = sun.position(moment, lat, lon, refraction=False)
            assert abs(el - sun.SUN_RISE_ELEVATION) < 0.01, (day, lat, el)    # 0.0024° of it is the parallax
        az_noon, el_noon = sun.position(noon, lat, lon, refraction=False)
        assert min(abs(_wrap(az_noon - 180.0)), abs(_wrap(az_noon))) < 0.01
        for other in (noon - timedelta(minutes=20), noon + timedelta(minutes=20)):
            assert sun.position(other, lat, lon, refraction=False)[1] < el_noon
        local_noon = noon + timedelta(hours=lon / 15.0)                       # the day asked for, by the sun
        assert local_noon.date() == day and abs(local_noon.hour + local_noon.minute / 60.0 - 12.0) < 0.3


def test_polar_day_and_night_have_no_rise_or_set():
    rise, noon, down = sun.rise_set(date(2026, 6, 21), 78.2, 15.6)            # Longyearbyen, midsummer
    assert rise is None and down is None and noon is not None
    assert sun.position(noon - timedelta(hours=12), 78.2, 15.6)[1] > 0.0      # the midnight sun
    rise, noon, down = sun.rise_set(date(2026, 12, 21), 78.2, 15.6)           # … and the polar night
    assert rise is None and down is None
    assert sun.position(noon, 78.2, 15.6)[1] < 0.0


def test_a_known_day():
    """Amsterdam, 21 June 2026: almanacs give sunrise 05:18, sunset 22:06 local summer time (UTC + 2) – to the minute
    these depend on the exact spot, so 3 minutes of slack against those round numbers."""
    rise, noon, down = sun.rise_set(date(2026, 6, 21), 52.3676, 4.9041)
    assert abs((rise - datetime(2026, 6, 21, 3, 18, tzinfo=timezone.utc)).total_seconds()) < 180
    assert abs((down - datetime(2026, 6, 21, 20, 6, tzinfo=timezone.utc)).total_seconds()) < 180
    assert rise.tzinfo is not None


def test_blender_sun_points_south_and_up_at_noon_in_the_north():
    _rise, noon, _set = sun.rise_set(date(2026, 3, 20), 52.0, 4.5)
    x, y, z = sun.blender_sun(*sun.position(noon, 52.0, 4.5))
    assert abs(math.sqrt(x * x + y * y + z * z) - 1.0) < 1e-12
    assert y < -0.5 and z > 0.5 and abs(x) < 0.001            # south (−y) and up; neither east nor west
    xs, ys, zs = sun.blender_sun(*sun.position(noon, -35.0, 4.5))
    assert ys > 0.5 and zs > 0.5                              # south of the tropics the noon sun stands in the north


def test_blender_sun_is_in_the_east_in_the_morning_and_west_in_the_evening():
    rise, noon, down = sun.rise_set(date(2026, 3, 20), 52.0, 4.5)
    x, y, z = sun.blender_sun(*sun.position(rise + timedelta(hours=1), 52.0, 4.5))
    assert x > 0.8 and z > 0.0                                # at the equinox the sun rises due east (+x)
    x, y, z = sun.blender_sun(*sun.position(down - timedelta(hours=1), 52.0, 4.5))
    assert x < -0.8 and z > 0.0


def test_blender_sun_compass_points_and_north_offset():
    def close(v, w):
        return all(abs(a - b) < 1e-12 for a, b in zip(v, w))
    assert close(sun.blender_sun(0.0, 0.0), (0.0, 1.0, 0.0))             # north = +y
    assert close(sun.blender_sun(90.0, 0.0), (1.0, 0.0, 0.0))            # east = +x
    assert close(sun.blender_sun(180.0, 0.0), (0.0, -1.0, 0.0))
    assert close(sun.blender_sun(270.0, 0.0), (-1.0, 0.0, 0.0))
    assert close(sun.blender_sun(123.0, 90.0), (0.0, 0.0, 1.0))
    # +y points to compass bearing 10 (the scene is turned 10° clockwise): a sun at bearing 10 lies along +y
    assert close(sun.blender_sun(10.0, 0.0, north_offset_deg=10.0), (0.0, 1.0, 0.0))
    assert close(sun.blender_sun(100.0, 0.0, north_offset_deg=10.0), (1.0, 0.0, 0.0))


# ---- task 0834g: a link with a view and a pin gives the pin; readable coordinates are read ------------------------

PIN = (52.3702, 4.8952)


@pytest.mark.parametrize("link", [
    # Google: the pin in data=, the search (q=, query=), a searched or marked place in the path, the view only
    "https://www.google.com/maps/place/Dam/@52.0,4.0,15z/data=!4m6!3m5!8m2!3d52.3702!4d4.8952",
    "https://maps.google.com/maps?ll=52.0,4.0&z=14&q=52.3702,4.8952",
    "https://www.google.com/maps/search/?api=1&query=52.3702%2C4.8952",
    "https://www.google.com/maps/search/52.3702,+4.8952?entry=tts",
    "https://www.google.com/maps/place/52%C2%B022'12.7%22N+4%C2%B053'42.7%22E/@52.0,4.0,17z",
    "https://www.google.com/maps?q=52%C2%B022'12.7%22N+4%C2%B053'42.7%22E&z=17",
    "https://www.google.com/maps/@52.3702,4.8952,15z",
    "https://www.google.com/maps/@?api=1&map_action=map&center=52.3702%2C4.8952",
    # Apple
    "https://maps.apple.com/?ll=52.0,4.0&q=52.3702,4.8952",
    "https://maps.apple.com/?q=52.3702,4.8952&ll=52.0,4.0",
    "https://maps.apple.com/?ll=52.3702,4.8952&q=Dam",
    "https://maps.apple.com/place?coordinate=52.3702,4.8952&name=x",
    "https://maps.apple.com/frame?center=52.3702,4.8952",
    # Bing
    "https://www.bing.com/maps?cp=52.0~4.0&lvl=11&sp=point.52.3702_4.8952_Dam",
    "https://www.bing.com/maps?cp=52.0~4.0&where1=52.3702,4.8952",
    "https://www.bing.com/maps?cp=52.3702~4.8952&lvl=11",
    "https://www.bing.com/maps?cp=52.3702%7E4.8952",
    # OpenStreetMap
    "https://www.openstreetmap.org/?mlat=52.3702&mlon=4.8952#map=12/52.0/4.0",
    "https://www.openstreetmap.org/?mlon=4.8952&mlat=52.3702#map=12/52.0/4.0",
    "https://www.openstreetmap.org/search?query=52.3702%2C4.8952#map=12/52.0/4.0",
    "https://www.openstreetmap.org/?lat=52.3702&lon=4.8952&zoom=12",
    "https://www.openstreetmap.org/#map=15/52.3702/4.8952",
])
def test_a_link_gives_the_pin_not_the_view(link):
    got = geo.read_place(link)
    assert got.status == "ok", got.message
    assert (got.lat, got.lon) == pytest.approx(PIN, abs=1e-3)


@pytest.mark.parametrize("text, lat, lon", [
    ("53.5373 N, 9,9180 E", 53.5373, 9.918),
    ("52 Z 4 W", -52.0, -4.0),
    ("-33.8568 S 18 E", -33.8568, 18.0),
])
def test_readable_coordinates_are_read(text, lat, lon):
    got = geo.read_place(text)
    assert got.status == "ok", got.message
    assert (got.lat, got.lon) == pytest.approx((lat, lon))


@pytest.mark.parametrize("text, choices", [
    ("(52.3702, 4.8952)", (PIN, PIN[::-1])),
    ("52.3702/4.8952", (PIN, PIN[::-1])),
    ("53.5 N 9.9 O", ((53.5, 9.9), (53.5, -9.9))),            # O is east in German, west in French: asked
])
def test_what_stays_unclear_is_asked(text, choices):
    got = geo.read_place(text)
    assert got.status == "ask" and got.lat is None
    assert [v for c in got.choices for v in c] == pytest.approx([v for c in choices for v in c])
    for lat, lon in got.choices:
        assert geo.read_place(geo.in_words(lat, lon)).status == "ok"


def test_a_minus_that_contradicts_the_letter_is_refused():
    assert geo.read_place("-33.8568 N 18 E").status == "no"
