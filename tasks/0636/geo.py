"""Study 0636 prototype: map maths in plain Python + NumPy (no library). A candidate for ``core/geo_place.py``.

- ``Local``: latitude / longitude (WGS 84) <-> the scene's metres. A **transverse Mercator projection centred on the
  picked area** (scale 1 at the centre): x east, y north, the area's centre at the scene's origin. Inside 10 km of the
  centre a length is right to 2 parts in a million and "up the picture" is true north to 0.1 degrees.
- ``flat``: the quick formula (metres per degree at the centre) – what many tools use; kept to show its error.
- Web-map tile numbers, the size of an area, a pasted map link → latitude, longitude.

Tests: ``test_geo.py`` (against ``pyproj`` when it is installed, and against closed forms).
"""

from __future__ import annotations

import math
import re

import numpy as np

A = 6378137.0                    # WGS 84 semi-major axis, m
F = 1.0 / 298.257223563
E2 = F * (2.0 - F)
_N = F / (2.0 - F)
_A = A / (1.0 + _N) * (1.0 + _N ** 2 / 4.0 + _N ** 4 / 64.0)
# Krüger series (Karney 2011, to n^3 – sub-millimetre inside a few hundred km of the central meridian)
_ALPHA = (_N / 2.0 - 2.0 * _N ** 2 / 3.0 + 5.0 * _N ** 3 / 16.0,
          13.0 * _N ** 2 / 48.0 - 3.0 * _N ** 3 / 5.0,
          61.0 * _N ** 3 / 240.0)
_BETA = (_N / 2.0 - 2.0 * _N ** 2 / 3.0 + 37.0 * _N ** 3 / 96.0,
         _N ** 2 / 48.0 + _N ** 3 / 15.0,
         17.0 * _N ** 3 / 480.0)
_DELTA = (2.0 * _N - 2.0 * _N ** 2 / 3.0 - 2.0 * _N ** 3,
          7.0 * _N ** 2 / 3.0 - 8.0 * _N ** 3 / 5.0,
          56.0 * _N ** 3 / 15.0)


def _tm(lat, lon, lon0):
    """Transverse Mercator, scale 1, central meridian lon0: (easting, northing from the equator) in metres."""
    phi, lam = np.radians(lat), np.radians(np.asarray(lon, dtype=np.float64) - lon0)
    e = math.sqrt(E2)
    t = np.sinh(np.arctanh(np.sin(phi)) - e * np.arctanh(e * np.sin(phi)))
    xi = np.arctan2(t, np.cos(lam))
    eta = np.arctanh(np.sin(lam) / np.sqrt(1.0 + t * t))
    x, y = eta.copy() if isinstance(eta, np.ndarray) else eta, xi.copy() if isinstance(xi, np.ndarray) else xi
    for j, a in enumerate(_ALPHA, start=1):
        y = y + a * np.sin(2 * j * xi) * np.cosh(2 * j * eta)
        x = x + a * np.cos(2 * j * xi) * np.sinh(2 * j * eta)
    return _A * x, _A * y


def _tm_inv(x, y, lon0):
    xi, eta = np.asarray(y, dtype=np.float64) / _A, np.asarray(x, dtype=np.float64) / _A
    xi0, eta0 = xi.copy(), eta.copy()
    for j, b in enumerate(_BETA, start=1):
        xi0 = xi0 - b * np.sin(2 * j * xi) * np.cosh(2 * j * eta)
        eta0 = eta0 - b * np.cos(2 * j * xi) * np.sinh(2 * j * eta)
    chi = np.arcsin(np.sin(xi0) / np.cosh(eta0))
    phi = chi.copy()
    for j, d in enumerate(_DELTA, start=1):
        phi = phi + d * np.sin(2 * j * chi)
    lam = np.arctan2(np.sinh(eta0), np.cos(xi0))
    return np.degrees(phi), lon0 + np.degrees(lam)


class Local:
    """The scene's metres round a picked centre. ``xy(lat, lon)`` → (x east, y north); ``ll(x, y)`` back."""

    def __init__(self, lat0: float, lon0: float):
        self.lat0, self.lon0 = float(lat0), float(lon0)
        self._n0 = float(_tm(self.lat0, self.lon0, self.lon0)[1])

    def xy(self, lat, lon):
        x, y = _tm(np.asarray(lat, dtype=np.float64), lon, self.lon0)
        return x, y - self._n0

    def ll(self, x, y):
        lat, lon = _tm_inv(x, np.asarray(y, dtype=np.float64) + self._n0, self.lon0)
        return lat, (lon + 180.0) % 360.0 - 180.0                    # beside the date line too: -180 … 180

    def convergence(self, lat, lon) -> float:
        """Degrees the picture's "up" (+y) is turned from true north at a point (0 at the centre's meridian)."""
        return math.degrees(math.atan(math.tan(math.radians(lon - self.lon0)) * math.sin(math.radians(lat))))

    def scale(self, x: float) -> float:
        """How much longer a length is drawn at ``x`` metres east / west of the centre (1 at the centre)."""
        r = A / math.sqrt(1.0 - E2 * math.sin(math.radians(self.lat0)) ** 2)
        return 1.0 + x * x / (2.0 * r * r)


def metres_per_degree(lat: float) -> tuple[float, float]:
    """(metres per degree of latitude, of longitude) on the WGS 84 ellipsoid at ``lat``."""
    s = math.sin(math.radians(lat))
    w = math.sqrt(1.0 - E2 * s * s)
    m = A * (1.0 - E2) / w ** 3            # meridian radius
    n = A / w                              # prime-vertical radius
    return math.radians(1.0) * m, math.radians(1.0) * n * math.cos(math.radians(lat))


def flat(lat0: float, lon0: float, lat, lon):
    """The quick formula: degrees x metres-per-degree at the centre. Fine for 1 km, 13 m off at 10 km (55° N)."""
    my, mx = metres_per_degree(lat0)
    return (np.asarray(lon, dtype=np.float64) - lon0) * mx, (np.asarray(lat, dtype=np.float64) - lat0) * my


def box_around(lat0: float, lon0: float, width_m: float, height_m: float):
    """(west, south, east, north) in degrees of a box of the given size centred on a point."""
    loc = Local(lat0, lon0)
    lats, lons = loc.ll(np.array([-width_m / 2, width_m / 2, 0.0, 0.0]), np.array([0.0, 0.0, -height_m / 2, height_m / 2]))
    return float(lons[0]), float(lats[2]), float(lons[1]), float(lats[3])


def box_size(west: float, south: float, east: float, north: float) -> tuple[float, float, float]:
    """(width m, height m, area km²) of a box given by its corners in degrees."""
    if east < west:                                                   # a box across the date line
        east += 360.0
    loc = Local((south + north) / 2.0, (west + east) / 2.0)
    x, y = loc.xy(np.array([(south + north) / 2.0] * 2 + [south, north]),
                  np.array([west, east] + [(west + east) / 2.0] * 2))
    wdt, hgt = float(x[1] - x[0]), float(y[3] - y[2])
    return wdt, hgt, wdt * hgt / 1e6


def tile_of(lat: float, lon: float, zoom: int) -> tuple[int, int]:
    """Web-map tile (x, y) holding a point, at ``zoom`` (the "slippy map" numbering)."""
    n = 2 ** zoom
    x = int((lon + 180.0) / 360.0 * n)
    y = int((1.0 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2.0 * n)
    return min(max(x, 0), n - 1), min(max(y, 0), n - 1)


def tile_pixel_ll(x0: int, y0: int, zoom: int, px, py, size: int = 256):
    """Latitude, longitude of pixel centres (px, py counted from tile (x0, y0)'s top-left corner)."""
    n = 2 ** zoom
    fx = x0 + (np.asarray(px, dtype=np.float64) + 0.5) / size
    fy = y0 + (np.asarray(py, dtype=np.float64) + 0.5) / size
    lon = fx / n * 360.0 - 180.0
    lat = np.degrees(np.arctan(np.sinh(math.pi * (1.0 - 2.0 * fy / n))))
    return lat, lon


def tile_metres_per_pixel(lat: float, zoom: int, size: int = 256) -> float:
    return 2.0 * math.pi * A * math.cos(math.radians(lat)) / (size * 2 ** zoom)


_NUM = r"(-?\d{1,3}(?:\.\d+)?)"
_LINKS = (
    re.compile(r"[?&]mlat=" + _NUM + r"&mlon=" + _NUM),                                   # openstreetmap.org/?mlat=..&mlon=.. (the marker)
    re.compile(r"#map=(?P<z>\d+(?:\.\d+)?)/" + _NUM + "/" + _NUM),                       # openstreetmap.org/#map=15/53.54/9.92
    re.compile(r"/@" + _NUM + "," + _NUM + r"(?:,(?P<z>\d+(?:\.\d+)?)z)?"),               # google.*/maps/@53.54,9.92,15z
    re.compile(r"[?&](?:q|ll|query|center|cp)=" + _NUM + r"(?:,|%2C|~)" + _NUM),          # ?q=53.54,9.92 · bing cp=53.54~9.92
    re.compile(r"^geo:" + _NUM + "," + _NUM),                                             # geo:53.54,9.92
    re.compile(r"^\s*" + _NUM + r"\s*[,; ]\s*" + _NUM + r"\s*$"),                         # 53.54, 9.92
)
_ZOOM = re.compile(r"#map=(\d+(?:\.\d+)?)/")
# one angle with its letter: 53.5373 N · 53.5373° N · 53°32.238'N · 53°32'14.3"N · 53 32 14 N – the letter after it, or before
_ANGLE = r"""(\d{1,3}(?:\.\d+)?)\s*°?\s*(?:(\d{1,2}(?:\.\d+)?)\s*(?:['′]|\s)\s*)?(?:(\d{1,2}(?:\.\d+)?)\s*(?:"|″|'')?\s*)?"""
_AFTER = re.compile(_ANGLE + r"([NSEWnsew])(?![A-Za-z])")
_BEFORE = re.compile(r"(?<![A-Za-z])([NSEWnsew])\s*" + _ANGLE)


def _lettered(t: str):
    """Two angles with N / S / E / W letters → (lat, lon), or None."""
    first = t.lstrip()[:1].upper() in ("N", "S", "E", "W")
    found = [(m.group(2), m.group(3), m.group(4), m.group(1)) for m in _BEFORE.finditer(t)] if first else \
        [m.groups() for m in _AFTER.finditer(t)]
    if len(found) != 2:
        return None
    out = {}
    for d, m, s, h in found:
        if (m and float(m) >= 60.0) or (s and float(s) >= 60.0) or (m and "." in m and s) or (not m and s):
            return None
        v = (float(d) + float(m or 0) / 60.0 + float(s or 0) / 3600.0) * (-1.0 if h.upper() in "SW" else 1.0)
        out["lat" if h.upper() in "NS" else "lon"] = v
    if len(out) == 2 and abs(out["lat"]) <= 90.0 and abs(out["lon"]) <= 180.0:
        return out["lat"], out["lon"]
    return None


def parse_place(text: str):
    """A pasted map link, "lat, lon", "53.5373 N 9.9180 E", 53°32.238'N 9°55.080'E or 53°32'26"N 9°55'10"E →
    (lat, lon, zoom or None). None when not understood (minutes or seconds of 60 and more, a latitude past 90 …).

    Nothing is looked up: only numbers already in the text are read (no network). In a link with a marker and a
    view, the marker is the place.
    """
    t = text.strip()
    if "://" not in t and not t.lower().startswith("geo:"):
        got = _lettered(t)
        if got:
            return got[0], got[1], None
        if re.search(r"[NSEWnsew°'′\"″]", t):
            return None
    for rx in _LINKS:
        m = rx.search(t)
        if not m:
            continue
        z = m.groupdict().get("z")
        if z is None and _ZOOM.search(t):
            z = _ZOOM.search(t).group(1)
        skip = rx.groupindex.get("z")
        lat, lon = [float(g) for k, g in enumerate(m.groups(), start=1) if k != skip and g is not None][:2]
        if abs(lat) <= 90.0 and abs(lon) <= 180.0:
            return lat, lon, (float(z) if z is not None else None)
    return None
