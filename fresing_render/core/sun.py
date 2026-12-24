"""Where the sun stands at a real place and moment, worked out on the PC (task 0801, from study 0636).

Only ``math`` and ``datetime``: no Blender, no network, no extra package. (``core/weather.py`` has the app's simple
sun by solar time; this one is for a real date, clock time, latitude and longitude.)

- :func:`to_utc`: a clock time at the place, with or without summer time -> the moment in UTC;
- :func:`position`: a moment and a place -> (azimuth, elevation) in degrees;
- :func:`rise_set`: a day and a place -> (sunrise, noon, sunset) in UTC;
- :func:`blender_sun`: azimuth, elevation -> the vector towards the sun in the scene (x east, y north, z up).

**How it is worked out.** Meeus' "low accuracy" sun (*Astronomical Algorithms*, chapter 25), made finer by the twelve
largest pulls of the planets and the Moon (``_PULLS``), the four largest terms of the nutation, the aberration, the
Earth's turn, the observer's place on the ellipsoid and, when asked, the bending of light in the air (NREL SPA's
formula). The clock's difference from the Earth's turn (delta T) is Espenak and Meeus' polynomial.

**Accuracy** (study 0636, against the full NREL SPA of pvlib, 2,000 random moments 1950-2100, every latitude): at
most 0.0015 degrees on the sky, 0.0017 for 1800-1949; sunrise and sunset within a second between 60 S and 60 N. The
sun's disc is 0.53 degrees wide. ``tests/test_real_place.py`` holds it to stored values of pvlib.

How the next tasks use it: ``tasks/0801/PLACE-API.md``.
"""

from __future__ import annotations

import math
from datetime import date as _date
from datetime import datetime, timedelta, timezone

_J2000 = datetime(2000, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
_RAD, _DEG = math.radians, math.degrees
SUN_RISE_ELEVATION = -0.8333        # degrees: the sun's upper edge on the horizon (0.5667 refraction + 0.2667 radius)
EARTH_A = 6378140.0                 # m, the equatorial radius the parallax formulas of Meeus / SPA use
EARTH_B_OVER_A = 0.99664719
STANDARD_PRESSURE = 1013.25         # mbar at sea level
STANDARD_TEMPERATURE = 12.0         # °C


# The pulls of the planets and the Moon on the Earth, as seen in the sun's longitude: (arc seconds, phase °, ° per
# Julian century from J2000). The arguments are the classic ones (E, V, Ma, J = mean longitudes of the Earth, Venus,
# Mars, Jupiter; D = the Moon's mean elongation – the Earth circles the centre of the Earth–Moon pair); amplitudes and
# phases were fitted by least squares for this study to the sun's longitude of NREL SPA (VSOP87) over 1900–2150. The
# first four are Meeus' (1982, chapter 18) own terms, found again within 0.1 arc second. What is left after these
# twelve: 6.4 arc seconds at most, 1.8 rms – measured over 1700–2300, so the table does not wear out.
_PULLS = (
    (7.19, 247.26, 32964.4672),     # E − J
    (6.46, 297.95, 445267.1115),    # D (the Moon)
    (5.53, 343.19, 45036.8854),     # 2E − 2V
    (4.83, 81.47, 22518.4427),      # E − V
    (2.71, 132.49, 65928.9344),     # 2E − 2J
    (2.66, 206.97, 3034.9057),      # J
    (2.46, 153.62, 9037.5125),      # 3E − 2V
    (2.06, 29.58, 33718.1472),      # 2E − 2Ma
    (1.76, 291.96, 2281.2257),      # 2Ma − E
    (1.63, 157.09, 29929.5615),     # E − 2J
    (1.47, 235.71, 31555.9552),     # 4E − 3V
    (1.00, 325.60, 4443.4177),      # 5E − 3V
)
_OFFSET = -1.16                     # arc seconds: what the fit leaves as a constant


def _utc(when: datetime) -> datetime:
    """A moment as timezone-aware UTC (a naive one is taken as UTC)."""
    if when.tzinfo is None:
        return when.replace(tzinfo=timezone.utc)
    return when.astimezone(timezone.utc)


def _check(lat: float, lon: float) -> None:
    if not (abs(lat) <= 90.0 and abs(lon) <= 180.0):                  # also refuses "not a number"
        raise ValueError(f"Not a place on earth: latitude {lat:g} (-90 to 90), longitude {lon:g} (-180 to 180).")


# ---- the clock on the wall ------------------------------------------------------------------------------------------

# rule: (first year it holds, spring month, which Sunday, autumn month, which Sunday). -1 = the month's last one.
SUMMER_TIME = {
    "eu": (1996, 3, -1, 10, -1),       # the EU, the UK, Norway, Switzerland: at 01:00 UTC everywhere
    "us": (2007, 3, 2, 11, 1),         # the USA and Canada: at 02:00 on the wall
    "au": (2008, 10, 1, 4, 1),         # south-east Australia: at 02:00 standard time, summer over the new year
}


def _sunday(year: int, month: int, which: int) -> datetime:
    if which < 0:
        last = datetime(year + month // 12, month % 12 + 1, 1, tzinfo=timezone.utc) - timedelta(days=1)
        return last - timedelta(days=(last.weekday() + 1) % 7)
    first = datetime(year, month, 1, tzinfo=timezone.utc)
    return first + timedelta(days=(6 - first.weekday()) % 7 + 7 * (which - 1))


def _is_summer(utc: datetime, offset_hours: float, rule: str) -> bool:
    _since, m1, w1, m2, w2 = SUMMER_TIME[rule]
    standard = utc + timedelta(hours=offset_hours)                    # the wall clock without summer time
    year = utc.year if rule == "eu" else standard.year
    start, end = _sunday(year, m1, w1), _sunday(year, m2, w2)
    if rule == "eu":
        return start + timedelta(hours=1) <= utc < end + timedelta(hours=1)
    if rule == "us":
        return start + timedelta(hours=2) <= standard < end + timedelta(hours=1)
    return not end + timedelta(hours=2) <= standard < start + timedelta(hours=2)


def is_summer(when_utc: datetime, offset_hours: float, summer: str) -> bool:
    """Does the clock at the place show summer time at this moment? ``offset_hours``, ``summer``: as in :func:`to_utc`."""
    if not summer:
        return False
    when = _utc(when_utc)
    return when.year >= SUMMER_TIME[summer][0] and _is_summer(when, offset_hours, summer)


def to_utc(clock: datetime, offset_hours: float, summer: str = "", second: bool = False) -> datetime:
    """The UTC moment of a time read off the clock at the place.

    ``clock``: a plain ``datetime``. ``offset_hours``: the zone's **standard** (winter) time minus UTC – Amsterdam 1,
    New York -5, India 5.5. ``summer``: "" = no summer time, or a rule of ``SUMMER_TIME``; the hour is then added by
    the date. The hour the clock skips in spring does not exist: ValueError. The hour it shows twice in autumn is the
    first one (still summer time), or the later one with ``second``.
    """
    if clock.tzinfo is not None:
        raise ValueError("The clock time must not carry a time zone of its own.")
    if not -12.0 <= offset_hours <= 14.0:
        raise ValueError(f"{offset_hours:g} hours is no time zone: they go from -12 to +14.")
    if summer and summer not in SUMMER_TIME:
        raise ValueError(f"Unknown summer time rule: {summer}.")
    standard = clock.replace(tzinfo=timezone.utc) - timedelta(hours=offset_hours)
    if not summer:
        return standard
    since = SUMMER_TIME[summer][0]
    if clock.year < since:
        raise ValueError(f"This summer time rule holds from {since}; for an earlier year give the clock's own "
                         f"difference from UTC and no rule.")
    fits = [u for u, is_on in ((standard - timedelta(hours=1), True), (standard, False))
            if _is_summer(u, offset_hours, summer) == is_on]
    if not fits:
        raise ValueError(f"{clock:%H:%M} on {clock.day} {clock:%B %Y} does not exist: the clock goes forward an hour "
                         f"for summer time.")
    return fits[-1] if second else fits[0]


# ---- the sun --------------------------------------------------------------------------------------------------------

def delta_t(year: float) -> float:
    """TT − UT in seconds for a (fractional) year: Espenak and Meeus' polynomials (NASA eclipse pages), 1800–2150.

    Measured values exist only for the past; for the future this is a guess that is some seconds off (2026: 75 s here,
    69 s measured). A second of ΔT moves the sun by 0.00001°, so it does not matter for a picture.
    """
    y = float(year)
    if y < 1800.0:
        return -20.0 + 32.0 * ((y - 1820.0) / 100.0) ** 2         # the long-term parabola: rough, and so is the past
    if y < 1860.0:
        t = y - 1800.0
        return (13.72 - 0.332447 * t + 0.0068612 * t ** 2 + 0.0041116 * t ** 3 - 0.00037436 * t ** 4
                + 0.0000121272 * t ** 5 - 0.0000001699 * t ** 6 + 0.000000000875 * t ** 7)
    if y < 1900.0:
        t = y - 1860.0
        return (7.62 + 0.5737 * t - 0.251754 * t ** 2 + 0.01680668 * t ** 3 - 0.0004473624 * t ** 4
                + t ** 5 / 233174.0)
    if y < 1920.0:
        t = y - 1900.0
        return -2.79 + 1.494119 * t - 0.0598939 * t ** 2 + 0.0061966 * t ** 3 - 0.000197 * t ** 4
    if y < 1941.0:
        t = y - 1920.0
        return 21.20 + 0.84493 * t - 0.076100 * t ** 2 + 0.0020936 * t ** 3
    if y < 1961.0:
        t = y - 1950.0
        return 29.07 + 0.407 * t - t ** 2 / 233.0 + t ** 3 / 2547.0
    if y < 1986.0:
        t = y - 1975.0
        return 45.45 + 1.067 * t - t ** 2 / 260.0 - t ** 3 / 718.0
    if y < 2005.0:
        t = y - 2000.0
        return (63.86 + 0.3345 * t - 0.060374 * t ** 2 + 0.0017275 * t ** 3 + 0.000651814 * t ** 4
                + 0.00002373599 * t ** 5)
    if y < 2050.0:
        t = y - 2000.0
        return 62.92 + 0.32217 * t + 0.005589 * t ** 2
    if y < 2150.0:
        return -20.0 + 32.0 * ((y - 1820.0) / 100.0) ** 2 - 0.5628 * (2150.0 - y)
    return -20.0 + 32.0 * ((y - 1820.0) / 100.0) ** 2


def _sun(days_ut: float, dt_s: float):
    """The sun seen from the Earth's centre at ``days_ut`` days (UT) after 1 Jan 2000 12:00.

    Returns (right ascension °, declination °, distance in AU, Greenwich apparent sidereal time °).
    """
    t = (days_ut + dt_s / 86400.0) / 36525.0            # Julian centuries of uniform time (TT) from J2000
    l0 = 280.46646 + 36000.76983 * t + 0.0003032 * t * t                  # mean longitude
    m = _RAD(357.52911 + 35999.05029 * t - 0.0001537 * t * t)             # mean anomaly
    ecc = 0.016708634 - 0.000042037 * t - 0.0000001267 * t * t
    centre = ((1.914602 - 0.004817 * t - 0.000014 * t * t) * math.sin(m)
              + (0.019993 - 0.000101 * t) * math.sin(2.0 * m) + 0.000289 * math.sin(3.0 * m))
    pulls = _OFFSET + 6.408 * math.sin(_RAD(231.19 + 20.20 * (t + 1.0)))      # … and a slow one of 1,800 years
    for amp, phase, rate in _PULLS:
        pulls += amp * math.sin(_RAD(phase + rate * t))
    pulls /= 3600.0
    true_lon = l0 + centre + pulls
    dist = 1.000001018 * (1.0 - ecc * ecc) / (1.0 + ecc * math.cos(m + _RAD(centre)))
    # nutation: the four largest terms (arc seconds), Meeus chapter 22
    node = _RAD(125.04452 - 1934.136261 * t)
    lsun, lmoon = _RAD(280.4665 + 36000.7698 * t), _RAD(218.3165 + 481267.8813 * t)
    dpsi = (-17.20 * math.sin(node) - 1.32 * math.sin(2.0 * lsun) - 0.23 * math.sin(2.0 * lmoon)
            + 0.21 * math.sin(2.0 * node)) / 3600.0
    deps = (9.20 * math.cos(node) + 0.57 * math.cos(2.0 * lsun) + 0.10 * math.cos(2.0 * lmoon)
            - 0.09 * math.cos(2.0 * node)) / 3600.0
    eps = _RAD(23.0 + 26.0 / 60.0 + (21.448 - 46.8150 * t - 0.00059 * t * t + 0.001813 * t ** 3) / 3600.0 + deps)
    lam = _RAD(true_lon + dpsi - 20.4898 / 3600.0 / dist)                 # apparent: nutation and aberration
    ra = _DEG(math.atan2(math.cos(eps) * math.sin(lam), math.cos(lam))) % 360.0
    dec = _DEG(math.asin(math.sin(eps) * math.sin(lam)))
    tu = days_ut / 36525.0
    gmst = 280.46061837 + 360.98564736629 * days_ut + 0.000387933 * tu * tu - tu ** 3 / 38710000.0
    gast = (gmst + dpsi * math.cos(eps)) % 360.0
    return ra, dec, dist, gast


def _days(when_utc: datetime) -> float:
    return (_utc(when_utc) - _J2000).total_seconds() / 86400.0


def _dt_of(when_utc: datetime, given) -> float:
    if given is not None:
        return float(given)
    w = _utc(when_utc)
    return delta_t(w.year + (w.month - 0.5) / 12.0)


def _wrap180(a: float) -> float:
    return (a + 180.0) % 360.0 - 180.0


def refraction_deg(true_elevation: float, pressure_mbar: float = STANDARD_PRESSURE,
                   temperature_c: float = STANDARD_TEMPERATURE) -> float:
    """How much the air lifts the sun (degrees) at a true elevation: NREL SPA's formula (0 once the sun's upper edge
    is below the horizon)."""
    if true_elevation < -(0.26667 + 0.5667):
        return 0.0
    return (pressure_mbar / 1010.0) * (283.0 / (273.0 + temperature_c)) * 1.02 / (
        60.0 * math.tan(_RAD(true_elevation + 10.3 / (true_elevation + 5.11))))


def pressure_at(height_m: float) -> float:
    """The usual air pressure (mbar) at a height above the sea (the standard atmosphere)."""
    return ((44331.514 - float(height_m)) / 11880.516) ** (1.0 / 0.1902632)


def position(when_utc: datetime, lat: float, lon: float, height_m: float = 0.0, refraction: bool = True, *,
             delta_t: float | None = None, pressure_mbar: float | None = None,
             temperature_c: float = STANDARD_TEMPERATURE) -> tuple[float, float]:
    """Where the sun stands: (azimuth, elevation) in degrees.

    ``when_utc``: the moment, timezone-aware or naive UTC. ``lat`` north positive, ``lon`` east positive, ``height_m``
    above the ellipsoid (the sea, near enough). Azimuth is a compass bearing: clockwise from **true** north (east 90,
    south 180, west 270). Elevation is above the level horizon; with ``refraction`` it is where the sun is *seen*
    (the air lifts it by 0.5° at the horizon, 0.01° at 60° up), without it where the sun really is – use that one to
    aim a lamp when the sun is below the horizon. ``delta_t`` (s), ``pressure_mbar`` (default: the usual pressure at
    ``height_m``) and ``temperature_c`` are for checks against other programs.
    """
    _check(lat, lon)
    days = _days(when_utc)
    ra, dec, dist, gast = _sun(days, _dt_of(when_utc, delta_t))
    hour = _RAD(_wrap180(gast + lon - ra))
    phi, dec_r = _RAD(lat), _RAD(dec)
    # the observer stands on the Earth's surface, not at its centre (parallax, up to 0.0024°)
    par = _RAD(8.794 / 3600.0 / dist)
    u = math.atan(EARTH_B_OVER_A * math.tan(phi))
    x = math.cos(u) + height_m / EARTH_A * math.cos(phi)
    y = EARTH_B_OVER_A * math.sin(u) + height_m / EARTH_A * math.sin(phi)
    d_ra = math.atan2(-x * math.sin(par) * math.sin(hour), math.cos(dec_r) - x * math.sin(par) * math.cos(hour))
    dec_t = math.atan2((math.sin(dec_r) - y * math.sin(par)) * math.cos(d_ra),
                       math.cos(dec_r) - x * math.sin(par) * math.cos(hour))
    hour_t = hour - d_ra
    sin_el = math.sin(phi) * math.sin(dec_t) + math.cos(phi) * math.cos(dec_t) * math.cos(hour_t)
    el = _DEG(math.asin(max(-1.0, min(1.0, sin_el))))
    az = (_DEG(math.atan2(math.sin(hour_t), math.cos(hour_t) * math.sin(phi) - math.tan(dec_t) * math.cos(phi)))
          + 180.0) % 360.0
    if refraction:
        el += refraction_deg(el, pressure_at(height_m) if pressure_mbar is None else pressure_mbar, temperature_c)
    return az, el


def _hour_angle(when: datetime, lon: float) -> tuple[float, float]:
    """(the sun's hour angle at a longitude in degrees, −180 … 180; its declination) seen from the Earth's centre."""
    ra, dec, _dist, gast = _sun(_days(when), _dt_of(when, None))
    return _wrap180(gast + lon - ra), dec


def rise_set(date: _date, lat: float, lon: float):
    """(sunrise, noon, sunset) of one day at a place, as UTC moments; sunrise / sunset are None in polar day or night
    (one of them alone on the day the midnight sun or the polar night begins or ends).

    ``date`` is the place's own calendar day by the sun (local mean time: UTC + longitude / 15 hours), so "noon" is
    the moment the sun stands highest (due south or north) nearest 12:00 there, sunrise is the one before it and sunset
    the one after it. Rise and set are the moments the sun's upper edge touches a level sea horizon with the usual
    bending of light (the sun's centre 0.8333° below it) – as in almanacs. Measured against the full SPA: within a
    second up to 60° latitude. The real moment is another matter: the day's air, hills and the observer's height move
    it by a minute or more, and where the sun only grazes the horizon (beyond the polar circles) by many minutes.
    """
    if isinstance(date, datetime):
        date = date.date()
    _check(lat, lon)
    noon = datetime(date.year, date.month, date.day, 12, tzinfo=timezone.utc) - timedelta(hours=lon / 15.0)
    for _ in range(4):
        h, dec = _hour_angle(noon, lon)
        noon -= timedelta(hours=h / 15.0 * 0.99727)
    phi = _RAD(lat)

    def cross(sign: float):
        when = noon
        for k in range(8):
            h, dec = _hour_angle(when, lon)
            if k == 0:
                h = 0.0
            c = ((math.sin(_RAD(SUN_RISE_ELEVATION)) - math.sin(phi) * math.sin(_RAD(dec)))
                 / (math.cos(phi) * math.cos(_RAD(dec))))
            if abs(c) > 1.0:
                return None                   # the sun stays up (c < -1) or down (c > 1) all day
            step = _wrap180(sign * _DEG(math.acos(c)) - h) / 15.0 * 0.99727
            when += timedelta(hours=step)
            if abs(step) < 1e-5:
                break
        return when

    return cross(-1.0), noon, cross(1.0)


def blender_sun(azimuth_deg: float, elevation_deg: float, north_offset_deg: float = 0.0) -> tuple[float, float, float]:
    """The unit vector that points **towards the sun** in a scene with x east, y north, z up.

    ``azimuth_deg`` / ``elevation_deg``: from :func:`position`. ``north_offset_deg``: the compass bearing the scene's
    +y points to – how far +y is turned away from true north, clockwise seen from above (0 = +y is true north). For a
    scene laid out with ``geo.Local`` this is the map's grid convergence at the place, ``Local.convergence(lat, lon)``
    (0 at the picked centre, 0.1° at 10 km east or west of it in our latitudes: leave it 0 for one site).

    A Sun lamp shines along its own −Z: ``lamp.rotation_quaternion = (-Vector(v)).to_track_quat("-Z", "Y")``.

    **The app's Weather & time** (``core/weather.py``) wants no vector: give it ``north = 90 + north_offset_deg``
    (the scene azimuth of true north, counted anticlockwise from +x).
    """
    el, az = _RAD(elevation_deg), _RAD(azimuth_deg - north_offset_deg)
    return math.cos(el) * math.sin(az), math.cos(el) * math.cos(az), math.sin(el)
