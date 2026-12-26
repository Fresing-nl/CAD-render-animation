"""The real sun for a place and a date (task 0863e): what the tick "Real sun for this place" needs besides ``core/sun.py``
(where the sun stands) and ``core/geo.py`` (reading a place). No Blender, no network, nothing stored.

* ``ZONES`` / :func:`zone_for` – the clocks to choose from, and the one a place most likely has. The app has no map of time
  zones: a zone it proposes is shown and can be changed.
* :class:`RealSun` – a place, a date and a clock. ``core/weather.State.real`` holds one: ``State.hour`` is then the clock
  time **there**, not sun time. ``at`` = one exact moment (a film whose clock runs across midnight or a change of the clocks).
* :func:`read_clock`, :func:`words`, :func:`day_words`, :func:`clock_words` – typed times and the panel's lines.
"""

from __future__ import annotations

import calendar
import functools
import math
import re
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta, timezone

from . import sun
from . import units_text as ut

# id: (number in project files, name, winter time minus UTC in hours, summer-time rule of core/sun.py, what it is).
# Never change a number; a new zone gets the next free one.
ZONES = {
    "CET": (1, "Central Europe", 1.0, "eu", "UTC+1: Netherlands, Belgium, Germany, France, Spain, Italy, Norway, "
                                                    "Denmark, Poland …; summer time by itself"),
    "WET": (2, "UK, Portugal", 0.0, "eu", "UTC: The United Kingdom, Ireland and Portugal; summer time by itself"),
    "EET": (3, "Eastern Europe", 2.0, "eu", "UTC+2: Finland, the Baltic states, Romania, Bulgaria, Greece …; summer time "
                                                    "by itself"),
    "US_ATLANTIC": (4, "Atlantic Canada", -4.0, "us", "UTC-4: Nova Scotia, New Brunswick; summer time by itself"),
    "US_EAST": (5, "US East", -5.0, "us", "UTC-5: New York, Miami, Toronto; summer time by itself"),
    "US_CENTRAL": (6, "US Central", -6.0, "us", "UTC-6: Chicago, Houston, Winnipeg; summer time by itself"),
    "US_MOUNTAIN": (7, "US Mountain", -7.0, "us", "UTC-7: Denver, Calgary; summer time by itself (Arizona has "
                                                                   "none: pick Another clock)"),
    "US_PACIFIC": (8, "US Pacific", -8.0, "us", "UTC-8: Los Angeles, Seattle, Vancouver; summer time by itself"),
    "ALASKA": (9, "Alaska", -9.0, "us", "UTC-9: Anchorage, Juneau; summer time by itself"),
    "AU_EAST": (10, "Australia East", 10.0, "au", "UTC+10: Sydney, Melbourne, Hobart; summer time by itself"),
    "AU_SOUTH": (11, "Australia South", 9.5, "au", "UTC+9:30: Adelaide; summer time by itself"),
    "OTHER": (0, "Another clock", 0.0, "", "Type how many hours the clock there is ahead of UTC on that date, summer time "
                                           "included"),
}
# rough outlines, the first that fits: (south, north, west, east, zone or hours ahead of UTC)
_BOXES = (
    (36.8, 41.9, -9.6, -7.0, "WET"), (49.8, 61.5, -11.0, 1.75, "WET"), (51.3, 55.5, -11.0, 1.75, "WET"),
    (35.9, 42.1, 28.6, 45.0, 3.0),                                              # Turkey
    (59.6, 65.3, 21.0, 31.6, "EET"), (65.3, 69.0, 24.2, 30.0, "EET"),           # Finland
    (53.9, 59.7, 21.0, 28.3, "EET"),                                            # the Baltic states
    (34.8, 39.7, 19.6, 28.6, "EET"), (39.7, 48.3, 22.7, 30.0, "EET"), (44.3, 52.4, 24.1, 40.0, "EET"),
    (37.35, 71.5, -9.6, 24.2, "CET"), (36.0, 37.4, -7.0, -1.5, "CET"), (35.7, 37.4, 11.8, 16.0, "CET"),
    (69.0, 71.5, 24.2, 31.2, "CET"),                                            # the north of Norway
    (31.3, 37.0, -114.8, -109.0, -7.0),                                         # Arizona
    (54.5, 71.5, -169.0, -130.0, "ALASKA"),
    (43.3, 48.1, -67.0, -59.5, "US_ATLANTIC"),
    (24.4, 55.0, -85.0, -67.0, "US_EAST"), (25.8, 55.0, -101.5, -85.0, "US_CENTRAL"),
    (31.3, 55.0, -114.0, -101.5, "US_MOUNTAIN"), (32.5, 55.0, -125.0, -114.0, "US_PACIFIC"),
    (-44.0, -28.2, 141.0, 154.0, "AU_EAST"), (-38.5, -26.0, 129.0, 141.0, "AU_SOUTH"),
    (6.0, 35.0, 68.0, 89.0, 5.5), (18.0, 50.0, 89.0, 125.0, 8.0), (30.0, 46.0, 125.0, 146.0, 9.0),
)
COMPASS = ("north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west")
MONTHS = tuple(calendar.month_name)[1:] if calendar.month_name[1] == "January" else (
    "January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
YEARS = (1900, 2150)                # where core/sun.py is as good as it says
NO_REFRACTION = -4.0                # degrees: below it the air no longer lifts the sun here


def zone_for(lat: float, lon: float) -> tuple[str, float, bool]:
    """(zone id, hours ahead of UTC for "OTHER", sure): the clock a place most likely has. Not ``sure``: only its
    longitude says so – the open sea, a country not in the list."""
    for south, north, west, east, z in _BOXES:
        if south <= lat <= north and west <= lon <= east:
            return (z, 0.0, True) if isinstance(z, str) else ("OTHER", float(z), True)
    return "OTHER", float(math.floor(lon / 15.0 + 0.5)), False


@dataclass(frozen=True)
class RealSun:
    """A place, a date and its clock. Hashable, so the clock's table of a Weather & time step can be kept by it."""
    lat: float
    lon: float
    year: int
    month: int
    day: int
    zone: str = "CET"
    offset: float = 0.0                 # only for "OTHER": hours ahead of UTC
    at: datetime | None = None          # one exact moment (UTC) instead of a clock time of the day

    @property
    def date(self) -> date:
        """The day, a date that does not exist (31 June) as the month's last one."""
        return date(self.year, self.month, min(self.day, calendar.monthrange(self.year, self.month)[1]))

    def clock_rule(self) -> tuple[float, str]:
        """(winter time minus UTC, summer-time rule). A year before the rule began has no summer time here."""
        if self.zone == "OTHER":
            return float(self.offset), ""
        _n, _name, off, rule, _tip = ZONES[self.zone]
        return off, rule if self.year >= sun.SUMMER_TIME[rule][0] else ""

    def moment(self, hour: float) -> datetime:
        """The UTC moment of a clock time of that day (24 = midnight at its end; more = the next day). The hour the clock
        skips in spring is read as the one after it."""
        if self.at is not None:
            return self.at
        off, rule = self.clock_rule()
        clock = datetime(*self.date.timetuple()[:3]) + timedelta(seconds=round(float(hour) * 3600.0))
        try:
            return sun.to_utc(clock, off, rule)
        except ValueError:
            return sun.to_utc(clock, off)

    def ahead(self, when: datetime) -> float:
        """How many hours the clock there is ahead of UTC at a moment, summer time included."""
        off, rule = self.clock_rule()
        return off + (1.0 if rule and sun.is_summer(when, off, rule) else 0.0)

    def hour_of(self, when: datetime) -> float:
        """What the clock there shows at a moment, 0 … 24."""
        t = when + timedelta(hours=self.ahead(when))
        return t.hour + t.minute / 60.0 + (t.second + t.microsecond * 1e-6) / 3600.0

    def sun(self, hour: float) -> tuple[float, float]:
        """(elevation, compass bearing) in degrees at a clock time, as ``weather.sun_position`` gives them."""
        return _seen(self.moment(hour), self.lat, self.lon)

    def sinking(self, hour: float) -> bool:
        """The sun goes down (afternoon, dusk) and does not come up."""
        t = self.moment(hour)
        return _seen(t + timedelta(minutes=2), self.lat, self.lon)[0] < _seen(t, self.lat, self.lon)[0]

    def low_sun(self, elevation: float, evening: bool) -> float | None:
        """The clock time the sun stands ``elevation`` degrees high that morning or evening; None: it does not rise and
        set that day. A winter sun that never gets that high: noon."""
        up, noon, down = sun.rise_set(self.date, self.lat, self.lon)
        edge = down if evening else up
        if edge is None:
            return None
        a, b = noon, edge
        for _ in range(30):
            mid = a + (b - a) / 2
            if _seen(mid, self.lat, self.lon)[0] > elevation:
                a = mid
            else:
                b = mid
        return self.hour_of(a)

    def run(self, hour: float, to_hour: float) -> "Run":
        """The clock of a film from ``hour`` to ``to_hour``; not later than the start = the next day."""
        a = self.moment(hour)
        nxt = self.date + timedelta(days=1)
        b = self.moment(to_hour)
        if to_hour <= hour + 1e-9:
            b = replace(self, year=nxt.year, month=nxt.month, day=nxt.day).moment(to_hour)
        return Run(self, a, b)


@dataclass(frozen=True)
class Run:
    real: RealSun
    start: datetime
    end: datetime

    def at(self, f: float) -> tuple[RealSun, float]:
        """(the place at that moment, what the clock shows) a share ``f`` through the film. Even in time."""
        t = self.start + (self.end - self.start) * min(max(float(f), 0.0), 1.0)
        return replace(self.real, at=t), self.real.hour_of(t)

    @property
    def hours(self) -> float:
        return (self.end - self.start).total_seconds() / 3600.0


@functools.lru_cache(maxsize=4096)
def _seen(when: datetime, lat: float, lon: float) -> tuple[float, float]:
    """(elevation, bearing) as the sun is seen. ``sun.refraction_deg`` stops at once when the sun's upper edge is under the
    horizon: in a film the light would jump by half a degree there, so the air's lift fades out until ``NO_REFRACTION``."""
    az, el = sun.position(when, lat, lon, refraction=False)
    lift = sun.refraction_deg(max(el, sun.SUN_RISE_ELEVATION + 1e-6))
    if el < sun.SUN_RISE_ELEVATION:
        lift *= max(0.0, (el - NO_REFRACTION) / (sun.SUN_RISE_ELEVATION - NO_REFRACTION))
    return el + lift, az


# ---------------------------------------------------------------------------------------------------------------------
# typed times and words
# ---------------------------------------------------------------------------------------------------------------------

_CLOCK = re.compile(r"^(\d{1,2})(?:\s*[:.h]\s*(\d{2}))?\s*(?:h|u|uur|uhr)?\s*(am|pm|a\.m\.|p\.m\.)?$", re.IGNORECASE)


def read_clock(text: str) -> float:
    """"14:30", "14.30", "14h30", "1430", "14", "2:30 pm" -> 14.5. ValueError with a sentence."""
    t = (text or "").strip()
    if re.match(r"^\d{4}$", t):
        t = t[:2] + ":" + t[2:]
    m = _CLOCK.match(t)
    if m:
        h, mi, half = int(m.group(1)), int(m.group(2) or 0), (m.group(3) or "").lower()[:1]
        if half and 1 <= h <= 12:
            h = h % 12 + (12 if half == "p" else 0)
        elif half:
            h = 99
        if h * 60 + mi <= 24 * 60 and mi < 60:
            return h + mi / 60.0
    raise ValueError(f"'{t}' is no clock time. Type it as 14:30.")


def compass(bearing: float) -> str:
    return COMPASS[int(math.floor((bearing % 360.0) / 45.0 + 0.5)) % 8]


def words(real: RealSun, hour: float) -> str:
    """"The sun stands 41° high in the south-west: day" / "The sun is 5° below the horizon in the north-west: dusk"."""
    from .weather import part_of_day
    el, az = real.sun(hour)
    part = part_of_day(el, 18.0 if real.sinking(hour) else 6.0)
    where = f"in the {compass(az)}"
    if el > 85.0:
        return f"The sun stands almost straight above: {part}"
    if el >= 0.5:
        return f"The sun stands {ut.deg(el, 0)} high {where}: {part}"
    if el > -1.0:
        return f"The sun is on the horizon {where}: {part}"
    return f"The sun is {ut.deg(-el, 0)} below the horizon {where}: {part}"


def day_words(real: RealSun) -> str:
    """"21 June 2026: sunrise 05:18, sunset 22:06"."""
    from .weather import clock
    d = real.date
    name = f"{d.day} {MONTHS[d.month - 1]} {d.year}"
    up, noon, down = sun.rise_set(d, real.lat, real.lon)
    if up is None and down is None:
        high = _seen(noon, real.lat, real.lon)[0] > 0.0
        return f"{name}: the sun {'does not set' if high else 'does not rise'}"
    bits = [f"{w} {clock(real.hour_of(t))}" for w, t in (("sunrise", up), ("sunset", down)) if t is not None]
    return f"{name}: " + ", ".join(bits)


def clock_words(real: RealSun, hour: float) -> str:
    """"The clock there: UTC+2, summer time"."""
    when = real.moment(hour)
    ahead = real.ahead(when)
    m = int(round(abs(ahead) * 60.0))
    text = "UTC" + (f"{'-' if ahead < 0 else '+'}{m // 60}" + (f":{m % 60:02d}" if m % 60 else "") if m else "")
    _off, rule = real.clock_rule()
    if not rule:
        return f"The clock there: {text}"
    return f"The clock there: {text}, {'summer' if ahead > _off else 'winter'} time"


def run_words(run: Run) -> str:
    from .weather import clock
    a, b = run.real.hour_of(run.start), run.real.hour_of(run.end)
    m = int(round(run.hours * 60.0))
    length = f"{m // 60} h" + (f" {m % 60} min" if m % 60 else "") if m >= 60 else f"{m} min"
    nxt = " the next day" if b <= a else ""
    return f"The film goes from {clock(a)} to {clock(b)}{nxt} ({length}): Build & play"


def from_settings(get) -> RealSun | None:
    """The :class:`RealSun` of a project's settings: ``get`` = ``FRWeather`` or a saved scene's dict of it (the names
    ``real_…``). None while the tick is off or no place was given."""
    read = (lambda k, d: get.get(k, d)) if isinstance(get, dict) else (lambda k, d: getattr(get, k, d))
    if not read("real_sun", False) or not read("real_known", False):
        return None
    zone = read("real_zone", "CET")
    if zone not in ZONES:
        zone = "CET"
    return RealSun(float(read("real_lat", 0.0)), float(read("real_lon", 0.0)), int(read("real_year", 2027)),
                   min(max(int(read("real_month", 6)), 1), 12), max(int(read("real_day", 21)), 1), zone,
                   float(read("real_offset", 0.0)) if zone == "OTHER" else 0.0)
