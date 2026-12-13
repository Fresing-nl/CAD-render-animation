"""Study 0636: checks of ``sun.py`` (the sun's place worked out on the PC) against three independent sources.

- NREL's published worked example of its Solar Position Algorithm (Reda and Andreas, NREL/TP-560-34302, appendix);
- the full SPA in ``pvlib`` (method ``nrel_numpy``): 2,000 random moments 1950–2100 at random places;
- ``astropy`` (``get_sun`` → ``AltAz``): another theory of the sun and of the Earth's turn altogether;
- SPA's sunrise, noon and sunset in ``pvlib``.

Run with ``-s`` to see the measured differences. pvlib / astropy tests are skipped where those are not installed.
"""

from __future__ import annotations

import ast
import math
import os
import random
import sys
import warnings
from datetime import date, datetime, timedelta, timezone

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import sun  # noqa: E402

TARGET = 0.01          # degrees: the study's target against NREL SPA, 1950–2100
GUARD = 0.003          # degrees: twice what was measured (0.0015), so a slip in a formula shows


def _random_cases(n: int, seed: int, lat_limit: float = 90.0, y0: int = 1950, y1: int = 2100):
    """n × (moment UTC, lat, lon, height m): moments even over the years, places even over the globe's surface."""
    rng = random.Random(seed)
    t0 = datetime(y0, 1, 1, tzinfo=timezone.utc)
    span = (datetime(y1, 12, 31, 23, 59, 59, tzinfo=timezone.utc) - t0).total_seconds()
    out = []
    while len(out) < n:
        lat = math.degrees(math.asin(rng.uniform(-1.0, 1.0)))
        if abs(lat) > lat_limit:
            continue
        out.append((t0 + timedelta(seconds=rng.uniform(0.0, span)), lat, rng.uniform(-180.0, 180.0),
                    rng.choice((0.0, 0.0, 10.0, 250.0, 1800.0, 4000.0))))
    # every latitude must be in, the poles and the equator too
    out[:6] = [(out[k][0], la, out[k][2], 0.0) for k, la in enumerate((90.0, -90.0, 89.9, -89.9, 0.0, 66.56))]
    return out


def _wrap(a):
    return (a + 180.0) % 360.0 - 180.0


def _on_sky(az1, el1, az2, el2) -> float:
    """The angle on the sky (degrees) between two directions given as azimuth, elevation."""
    a1, e1, a2, e2 = (math.radians(v) for v in (az1, el1, az2, el2))
    c = math.sin(e1) * math.sin(e2) + math.cos(e1) * math.cos(e2) * math.cos(a1 - a2)
    v1 = (math.cos(e1) * math.sin(a1), math.cos(e1) * math.cos(a1), math.sin(e1))
    v2 = (math.cos(e2) * math.sin(a2), math.cos(e2) * math.cos(a2), math.sin(e2))
    cross = (v1[1] * v2[2] - v1[2] * v2[1], v1[2] * v2[0] - v1[0] * v2[2], v1[0] * v2[1] - v1[1] * v2[0])
    return math.degrees(math.atan2(math.sqrt(sum(x * x for x in cross)), c))


def _percentile(values, q: float) -> float:
    s = sorted(values)
    return s[min(len(s) - 1, int(math.ceil(q / 100.0 * len(s))) - 1)]


# ---- the module itself ---------------------------------------------------------------------------------------------

def test_only_the_standard_library():
    """sun.py must run inside Blender with nothing installed: it imports math and datetime, nothing else."""
    tree = ast.parse(open(sun.__file__, encoding="utf-8").read())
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


# ---- (a) NREL's worked example -------------------------------------------------------------------------------------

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


# ---- (b) the full SPA of pvlib -------------------------------------------------------------------------------------

def test_delta_t_is_espenak_meeus():
    spa = pytest.importorskip("pvlib.spa")
    for year in range(1800, 2150, 7):
        for month in (1, 6, 12):
            want = float(spa.calculate_deltat(year, month))
            assert abs(sun.delta_t(year + (month - 0.5) / 12.0) - want) < 1e-6, (year, month)


def test_2000_random_moments_against_spa():
    """Azimuth (as an angle on the sky: x cos elevation), true elevation and apparent elevation against pvlib's SPA.

    Both use their own ΔT (the same Espenak–Meeus polynomial). Apparent elevation: a point within 0.01° of the
    elevation where SPA switches refraction off (the sun's upper edge on the horizon) would be left out – a hair's
    difference there flips a 0.5° step in both programs, which says nothing about either. (About 1 point in 10,000;
    none of these 2,000, the test checks that at most 5 are left out.)
    """
    pd = pytest.importorskip("pandas")
    pvlib = pytest.importorskip("pvlib")
    cases = _random_cases(2000, seed=636)
    d_az, d_el, d_app = [], [], []
    for when, lat, lon, height in cases:
        ref = pvlib.solarposition.get_solarposition(pd.DatetimeIndex([when]), lat, lon, altitude=height,
                                                    method="nrel_numpy", temperature=12.0, delta_t=None).iloc[0]
        az, el = sun.position(when, lat, lon, height, refraction=False)
        _az, app = sun.position(when, lat, lon, height, refraction=True)
        d_az.append(abs(_wrap(az - ref["azimuth"])) * math.cos(math.radians(ref["elevation"])))
        d_el.append(abs(el - ref["elevation"]))
        if abs(ref["elevation"] + 0.26667 + 0.5667) > 0.01:
            d_app.append(abs(app - ref["apparent_elevation"]))
    line = (f"\nagainst NREL SPA (pvlib {pvlib.__version__}), {len(cases)} moments 1950-2100: "
            f"azimuth x cos(el) max {max(d_az):.5f} p99 {_percentile(d_az, 99):.5f} deg; "
            f"true elevation max {max(d_el):.5f} p99 {_percentile(d_el, 99):.5f} deg; "
            f"apparent elevation ({len(d_app)} points) max {max(d_app):.5f} p99 {_percentile(d_app, 99):.5f} deg")
    print(line)
    assert max(d_az) < TARGET and max(d_el) < TARGET and max(d_app) < TARGET, line
    assert max(d_az) < GUARD and max(d_el) < GUARD and max(d_app) < GUARD, line
    assert len(d_app) >= len(cases) - 5


@pytest.mark.parametrize("y0, y1", [(1800, 1949), (2101, 2149)])
def test_outside_the_target_years_still_inside_the_target(y0, y1):
    pd = pytest.importorskip("pandas")
    pvlib = pytest.importorskip("pvlib")
    worst = 0.0
    for when, lat, lon, height in _random_cases(300, seed=y0, y0=y0, y1=y1):
        ref = pvlib.solarposition.get_solarposition(pd.DatetimeIndex([when]), lat, lon, altitude=height,
                                                    method="nrel_numpy", delta_t=None).iloc[0]
        az, el = sun.position(when, lat, lon, height, refraction=False)
        worst = max(worst, _on_sky(az, el, ref["azimuth"], ref["elevation"]))
    print(f"\n{y0}-{y1}: largest angle on the sky from SPA {worst:.5f} deg")
    assert worst < GUARD


# ---- (c) astropy ---------------------------------------------------------------------------------------------------

def test_200_points_against_astropy():
    """astropy works the sun out from its own built-in ephemeris and turns the Earth with the IAU's models – nothing
    in common with SPA or with this file. Compared without refraction, as an angle on the sky.

    To compare like with like both get the same two clocks: the moment is taken as UT1 = UTC (``delta_ut1_utc = 0``;
    the real difference is below 0.9 s, which is 0.004° of the Earth's turn and the same question for any program),
    and this file is handed astropy's own TT − UT1 for that moment. No table is downloaded.
    """
    pytest.importorskip("astropy")
    from astropy.utils import iers
    iers.conf.auto_download = False
    iers.conf.iers_degraded_accuracy = "ignore"
    import astropy.units as u
    from astropy.coordinates import AltAz, EarthLocation, get_sun
    from astropy.time import Time

    worst, diffs = None, []
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")                    # "dubious year" for UTC before 1960 and after the tables
        for when, lat, lon, height in _random_cases(200, seed=8):
            t = Time(when.replace(tzinfo=None), scale="utc")
            t.delta_ut1_utc = 0.0
            dt = ((t.tt.jd1 - t.ut1.jd1) + (t.tt.jd2 - t.ut1.jd2)) * 86400.0
            place = EarthLocation(lat=lat * u.deg, lon=lon * u.deg, height=height * u.m)
            ref = get_sun(t).transform_to(AltAz(obstime=t, location=place, pressure=0.0 * u.hPa))
            az, el = sun.position(when, lat, lon, height, refraction=False, delta_t=dt)
            d = _on_sky(az, el, ref.az.deg, ref.alt.deg)
            diffs.append(d)
            if worst is None or d > worst[0]:
                worst = (d, when.isoformat(), round(lat, 2), round(lon, 2))
    import astropy
    print(f"\nagainst astropy {astropy.__version__}, 200 points: angle on the sky max {max(diffs):.5f} "
          f"p99 {_percentile(diffs, 99):.5f} deg (worst at {worst[1:]})")
    assert max(diffs) < TARGET
    assert max(diffs) < GUARD


# ---- (d) sunrise, noon, sunset -------------------------------------------------------------------------------------

def test_rise_set_against_spa():
    """200 days / places between 60° S and 60° N against pvlib's ``sun_rise_set_transit_spa``: within 2 minutes.

    Two things are compared.

    1. The clock time of each event with pvlib's, **whole days apart allowed**. SPA works per UTC day and
       ``sun.rise_set`` per day by the sun at the place; far from Greenwich these differ, so each SPA moment is set
       against this file's same event of the day before, the day itself and the day after. And where an event falls
       past midnight UTC pvlib 0.16 works out the event of the evening *before* and adds 24 hours – its "sunset" is
       then up to 3 minutes from the real one at 56° S in March (SPA's own position puts the sun 1.2° below the
       horizon at that moment; found here, see ``test_pvlib_adds_a_day``). Comparing the time of day meets both.
    2. Stricter, and free of any day convention: at every moment this file returns, the full SPA puts the sun's
       centre 0.8333° below the horizon (within 0.004°: 0.0024° is the parallax SPA's rise / set also leave out).
    """
    pd = pytest.importorskip("pandas")
    pvlib = pytest.importorskip("pvlib")
    worst = {"sunrise": 0.0, "transit": 0.0, "sunset": 0.0}
    worst_el, n = 0.0, 0
    for when, lat, lon, _h in _random_cases(230, seed=77, lat_limit=60.0)[6:206]:
        day = when.date()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")                 # pandas: "discarding nonzero nanoseconds"
            ref = pvlib.solarposition.sun_rise_set_transit_spa(
                pd.DatetimeIndex([datetime(day.year, day.month, day.day, 12, tzinfo=timezone.utc)]), lat, lon,
                delta_t=None).iloc[0]
            want = {key: ref[key].to_pydatetime() for key in worst}
        mine = [sun.rise_set(day + timedelta(days=k), lat, lon) for k in (-1, 0, 1)]
        for col, key in ((0, "sunrise"), (1, "transit"), (2, "sunset")):
            got = [m[col] for m in mine]
            assert all(g is not None for g in got), (day, lat, lon, key)
            diff = min(abs(((g - want[key]).total_seconds() + 43200.0) % 86400.0 - 43200.0) for g in got)
            worst[key] = max(worst[key], diff)
            assert diff < 120.0, (day, lat, lon, key, want[key], got)
        for moment in (mine[1][0], mine[1][2]):
            el = pvlib.solarposition.get_solarposition(pd.DatetimeIndex([moment]), lat, lon, delta_t=None,
                                                       method="nrel_numpy").iloc[0]["elevation"]
            worst_el = max(worst_el, abs(el - sun.SUN_RISE_ELEVATION))
        n += 1
    print(f"\nsunrise / noon / sunset against SPA, {n} days and places up to 60 deg: largest difference "
          f"{worst['sunrise']:.1f} / {worst['transit']:.1f} / {worst['sunset']:.1f} s; SPA's true elevation at this "
          f"file's rise and set moments is within {worst_el:.4f} deg of -0.8333")
    assert n == 200
    assert worst_el < 0.004


def test_pvlib_adds_a_day():
    """The case that showed pvlib's whole-day shift (not a fault of ``sun.py``): 14 March 2014, 56.5° S 140.9° W.

    pvlib's sunset is 15 March 03:54:47 UTC; the sun really sets there that evening at 03:52:06 (the evening before
    at 03:54:47 – sunset moves 2.7 minutes a day at that latitude in March). SPA's own position decides it.
    """
    pd = pytest.importorskip("pandas")
    pvlib = pytest.importorskip("pvlib")
    lat, lon = -56.49426464153719, -140.94474626716573

    def spa_elevation(moment):
        return pvlib.solarposition.get_solarposition(pd.DatetimeIndex([moment]), lat, lon,
                                                     delta_t=None).iloc[0]["elevation"]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        theirs = pvlib.solarposition.sun_rise_set_transit_spa(
            pd.DatetimeIndex([datetime(2014, 3, 14, 12, tzinfo=timezone.utc)]), lat, lon,
            delta_t=None).iloc[0]["sunset"].to_pydatetime()
    ours = sun.rise_set(date(2014, 3, 14), lat, lon)[2]
    before = sun.rise_set(date(2014, 3, 13), lat, lon)[2]
    assert abs(spa_elevation(ours) - sun.SUN_RISE_ELEVATION) < 0.004
    if abs((theirs - ours).total_seconds()) > 60.0:           # pvlib as it is today (0.16.1); a fixed pvlib passes too
        assert abs((theirs - timedelta(days=1) - before).total_seconds()) < 5.0
        assert abs(spa_elevation(theirs) - sun.SUN_RISE_ELEVATION) > 0.3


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


# ---- (e) the scene's vector ----------------------------------------------------------------------------------------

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


def test_proto_0571_sun_puts_the_prototype_lamp_in_the_compass_direction():
    """tasks/0571/outdoor_proto/scene.py ``setup_render`` aims its lamp along
    d = (cos el · sin r, −cos el · cos r, sin el) for ``sun=(el, r)``: with ``proto_0571_sun`` that is the true
    direction."""
    for az, el, off in ((194.34, 39.9, 0.0), (90.0, 10.0, 0.0), (275.0, 5.0, 0.0), (0.0, 20.0, 0.0), (40.0, 30.0, 2.5)):
        e, r = sun.proto_0571_sun(az, el, off)
        e_r, r_r = math.radians(e), math.radians(r)
        d = (math.cos(e_r) * math.sin(r_r), -math.cos(e_r) * math.cos(r_r), math.sin(e_r))
        want = sun.blender_sun(az, el, off)
        assert all(abs(a - b) < 1e-12 for a, b in zip(d, want)), (az, el, off)
        assert -180.0 <= r <= 180.0
    assert sun.proto_0571_sun(180.0, 35.0) == (35.0, 0.0)                # the sun due south: rotation 0
    assert sun.proto_0571_sun(155.0, 35.0) == (35.0, 25.0)               # the prototype's default (35, 25)
