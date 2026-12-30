"""A real place on the earth, in plain numbers (task 0801, from study 0636): no Blender, no network, NumPy only.

- :class:`Local`: latitude / longitude (WGS 84) <-> the scene's metres: x east, y north, the picked centre at (0, 0).
  A transverse Mercator projection centred on the place (scale 1 there). Inside 10 km of the centre a length is right
  to 2 parts in a million and +y is true north to 0.11 degrees at 52 N (``convergence`` gives the exact number).
- :func:`read_place`: a pasted map link or typed coordinates -> a place, a question ("which number is the latitude?")
  or a refusal in plain words. Only numbers already in the text are read; nothing is looked up.
- The size of an area in metres, the box in degrees round a point, web-map tile numbers.

How the next tasks use it: ``tasks/0801/PLACE-API.md``. Tests: ``tests/test_real_place.py``.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

import numpy as np

A = 6378137.0                    # WGS 84 semi-major axis, m
F = 1.0 / 298.257223563
E2 = F * (2.0 - F)
_N = F / (2.0 - F)
_A = A / (1.0 + _N) * (1.0 + _N ** 2 / 4.0 + _N ** 4 / 64.0)
# Krüger series (Karney 2011, to n^4): micrometres inside a few hundred km of the central meridian, both ways
_ALPHA = (_N / 2.0 - 2.0 * _N ** 2 / 3.0 + 5.0 * _N ** 3 / 16.0 + 41.0 * _N ** 4 / 180.0,
          13.0 * _N ** 2 / 48.0 - 3.0 * _N ** 3 / 5.0 + 557.0 * _N ** 4 / 1440.0,
          61.0 * _N ** 3 / 240.0 - 103.0 * _N ** 4 / 140.0,
          49561.0 * _N ** 4 / 161280.0)
_BETA = (_N / 2.0 - 2.0 * _N ** 2 / 3.0 + 37.0 * _N ** 3 / 96.0 - _N ** 4 / 360.0,
         _N ** 2 / 48.0 + _N ** 3 / 15.0 - 437.0 * _N ** 4 / 1440.0,
         17.0 * _N ** 3 / 480.0 - 37.0 * _N ** 4 / 840.0,
         4397.0 * _N ** 4 / 161280.0)
_DELTA = (2.0 * _N - 2.0 * _N ** 2 / 3.0 - 2.0 * _N ** 3 + 116.0 * _N ** 4 / 45.0,
          7.0 * _N ** 2 / 3.0 - 8.0 * _N ** 3 / 5.0 - 227.0 * _N ** 4 / 45.0,
          56.0 * _N ** 3 / 15.0 - 136.0 * _N ** 4 / 35.0,
          4279.0 * _N ** 4 / 630.0)


def _tm(lat, lon, lon0):
    """Transverse Mercator, scale 1, central meridian lon0: (easting, northing from the equator) in metres."""
    phi, lam = np.radians(lat), np.radians(np.asarray(lon, dtype=np.float64) - lon0)
    e = math.sqrt(E2)
    t = np.sinh(np.arcsinh(np.tan(phi)) - e * np.arctanh(e * np.sin(phi)))
    xi = np.arctan2(t, np.cos(lam))
    eta = np.arctanh(np.sin(lam) / np.sqrt(1.0 + t * t))
    x, y = eta, xi
    for j, a in enumerate(_ALPHA, start=1):
        y = y + a * np.sin(2 * j * xi) * np.cosh(2 * j * eta)
        x = x + a * np.cos(2 * j * xi) * np.sinh(2 * j * eta)
    return _A * x, _A * y


def _tm_inv(x, y, lon0):
    xi, eta = np.asarray(y, dtype=np.float64) / _A, np.asarray(x, dtype=np.float64) / _A
    xi0, eta0 = xi, eta
    for j, b in enumerate(_BETA, start=1):
        xi0 = xi0 - b * np.sin(2 * j * xi) * np.cosh(2 * j * eta)
        eta0 = eta0 - b * np.cos(2 * j * xi) * np.sinh(2 * j * eta)
    chi = np.arctan2(np.sin(xi0), np.hypot(np.sinh(eta0), np.cos(xi0)))     # not arcsin: 0.1 m off beside a pole
    phi = chi
    for j, d in enumerate(_DELTA, start=1):
        phi = phi + d * np.sin(2 * j * chi)
    lam = np.arctan2(np.sinh(eta0), np.cos(xi0))
    return np.degrees(phi), lon0 + np.degrees(lam)


def _checked(lat, lon) -> tuple[float, float]:
    lat, lon = float(lat), float(lon)
    if not (abs(lat) <= 90.0 and abs(lon) <= 180.0):                  # also refuses "not a number"
        raise ValueError(f"Not a place on earth: latitude {lat:g} (-90 to 90), longitude {lon:g} (-180 to 180).")
    return lat, lon


class Local:
    """The scene's metres round a picked centre. ``xy(lat, lon)`` → (x east, y north); ``ll(x, y)`` back.

    Numbers or arrays. Works across the date line and over the poles (there +y is the centre's own meridian going
    on). Meant for places within some 100 km of the centre.
    """

    def __init__(self, lat0: float, lon0: float):
        self.lat0, self.lon0 = _checked(lat0, lon0)
        self._n0 = float(_tm(self.lat0, self.lon0, self.lon0)[1])

    def xy(self, lat, lon):
        x, y = _tm(np.asarray(lat, dtype=np.float64), lon, self.lon0)
        return x, y - self._n0

    def ll(self, x, y):
        lat, lon = _tm_inv(x, np.asarray(y, dtype=np.float64) + self._n0, self.lon0)
        return lat, (lon + 180.0) % 360.0 - 180.0                    # beside the date line too: -180 … 180

    def convergence(self, lat, lon) -> float:
        """Degrees the picture's "up" (+y) is turned from true north at a point, clockwise seen from above
        (0 on the centre's meridian; positive east of it in the northern half, west of it in the southern)."""
        d = math.radians(lon - self.lon0)
        return math.degrees(math.atan2(math.sin(d) * math.sin(math.radians(lat)), math.cos(d)))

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
    """(west, south, east, north) in degrees of a box of the given size centred on a point. Across the date line west is the
    larger number (west 179.9, east -179.9). A box that reaches a pole has no such corners: ValueError."""
    if not (width_m > 0.0 and height_m > 0.0):
        raise ValueError("The area needs a width and a height above 0 m.")
    lat0, lon0 = _checked(lat0, lon0)
    if (90.0 - abs(lat0)) * 110_574.0 <= math.hypot(width_m, height_m) / 2.0:
        raise ValueError("This area reaches a pole; pick a place further from it.")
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


# ---- a pasted place ------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Reading:
    """What :func:`read_place` made of a text.

    ``status`` "ok": ``lat`` and ``lon`` (degrees, north and east positive) hold the place, ``zoom`` the link's zoom
    or None. "ask": two plain numbers that fit both ways round – ``lat`` and ``lon`` stay None, ``choices`` holds both
    readings (latitude first, then longitude first): the user picks one. "no": not understood. ``message`` says it in
    plain words ("" when ok).
    """
    status: str
    lat: float | None = None
    lon: float | None = None
    zoom: float | None = None
    choices: tuple = ()
    message: str = ""


_NUM = r"([-+]?\d{1,3}(?:\.\d+)?)"
_END = r"(?![\d.])"
_COMMA = r"(?:,|%2C)(?:\+|%20)?"
# Every site writes the latitude first. The order counts: a pin or a search is the place, the view only what was on
# the screen, so a link with both gives the pin. Forms: Google's Maps URLs (query=, center=) and its addresses (q=, ll=,
# @, !3d!4d), Apple's map links (ll=, q=, coordinate=), Bing's custom map URL (cp=, sp=point., where1=),
# OpenStreetMap's (mlat/mlon, #map=, search?query=, the old lat=&lon=).
_VALUE = r"=([^&#]*)"
_PINS = tuple(re.compile(p, re.IGNORECASE) for p in (
    "!3d" + _NUM + r"!4d" + _NUM + _END,                                           # google …/data=…!3d53.54!4d9.92
    r"[?&]sp=point\." + _NUM + "_" + _NUM + _END,                                   # bing: a pushpin
))
_SEARCHES = (re.compile(r"[?&](?:q|query|where1|coordinate)" + _VALUE, re.IGNORECASE),      # a search or a marked place
             re.compile(r"/(?:place|search)/([^/?#]+)", re.IGNORECASE))            # google.*/maps/place/52°22'…/
_VIEWS = tuple(re.compile(p, re.IGNORECASE) for p in (
    r"[?&]ll=(?:loc:)?" + _NUM + _COMMA + _NUM + r"(?=$|[&#(])",
    r"[?&]center=" + _NUM + _COMMA + _NUM + r"(?=$|[&#])",
    r"[?&]cp=" + _NUM + r"(?:~|%7E)" + _NUM + _END,                                # bing.com/maps?cp=53.54~9.92
    r"#map=\d+(?:\.\d+)?/" + _NUM + "/" + _NUM + _END,                             # openstreetmap.org/#map=15/53.54/9.92
    r"/@" + _NUM + "," + _NUM + _END,                                              # google.*/maps/@53.54,9.92,15z
    r"^geo:" + _NUM + "," + _NUM + _END,                                           # geo:53.54,9.92
))
_MARKER = (re.compile(r"[?&]mlat=" + _NUM + r"(?=$|[&#])", re.IGNORECASE),           # openstreetmap: either order
           re.compile(r"[?&]mlon=" + _NUM + r"(?=$|[&#])", re.IGNORECASE))
_OLD = (re.compile(r"[?&]lat=" + _NUM + r"(?=$|[&#])", re.IGNORECASE),
        re.compile(r"[?&]lon=" + _NUM + r"(?=$|[&#])", re.IGNORECASE))
_IN_LINK = re.compile(r"^" + _NUM + r"(?:\s*,\s*|\s+(?=[-+]?\d+\.))" + _NUM + "$")
_IS_LINK = re.compile(r"\w+://|geo:|(?:[\w-]+\.)+[a-z]{2,}/", re.IGNORECASE)
_ZOOM = re.compile(r"#map=(\d+(?:\.\d+)?)/|/@[-+\d.]+,[-+\d.]+,(\d+(?:\.\d+)?)z")
_PAIR = re.compile(r"^" + _NUM + r"\s*°?\s*[,;/ ]\s*" + _NUM + r"\s*°?$")
_COMMAS = re.compile(r"^([-+]?\d{1,3}),(\d+)\s*°?\s*[; ]\s*([-+]?\d{1,3}),(\d+)\s*°?$")      # 53,5373; 9,9180
_LABELS = re.compile(r"^(lat|lon|lng|long|latitude|longitude)\s*[:=]?\s*" + _NUM + r"\s*°?\s*[,;]?\s*"
                     r"(lat|lon|lng|long|latitude|longitude)\s*[:=]?\s*" + _NUM + r"\s*°?$", re.IGNORECASE)
# one angle: 53.5373 · 53.5373° · 53°32.238' · 53°32'14.3" · 53 32 14 – with its letter after it, or before it
_ANGLE = (r"(-?\d{1,3}(?:\.\d+)?)(?![\d.])\s*°?\s*(?:(\d{1,2}(?:\.\d+)?)(?![\d.])\s*'?\s*"
          r"""(?:(\d{1,2}(?:\.\d+)?)(?![\d.])\s*(?:"|'')?\s*)?)?""")
_AFTER = re.compile(r"^" + _ANGLE + r"([NSEWZO])\s*[,;]?\s*" + _ANGLE + r"([NSEWZO])$", re.IGNORECASE)
_BEFORE = re.compile(r"^([NSEWZO])\s*" + _ANGLE + r"\s*[,;]?\s*([NSEWZO])\s*" + _ANGLE + "$", re.IGNORECASE)

_HOW = ('Paste a link from OpenStreetMap, Google Maps, Bing Maps or Apple Maps, or type the place as '
        '"53.5373 N 9.9180 E".')


def _no(why: str) -> Reading:
    return Reading("no", message=f"{why} {_HOW}")


def _place(lat: float, lon: float, zoom: float | None = None) -> Reading:
    if abs(lat) > 90.0:
        return _no(f"{abs(lat):g} is no latitude: it goes from 0 to 90 degrees north or south.")
    if abs(lon) > 180.0:
        return _no(f"{abs(lon):g} is no longitude: it goes from 0 to 180 degrees east or west.")
    return Reading("ok", lat, lon, zoom)


def _lettered(t: str) -> Reading | None:
    """Two angles with N / S / E / W letters (also Z, Dutch for south), or None when the text has another form."""
    m = _AFTER.match(t)
    if m:
        g = m.groups()
        found = ((g[3], g[:3]), (g[7], g[4:7]))
    else:
        m = _BEFORE.match(t)
        if not m:
            return None
        g = m.groups()
        found = ((g[0], g[1:4]), (g[4], g[5:8]))
    out, unsure = {}, False
    for letter, (d, mi, sec) in found:
        if (mi and "." in d) or (sec and "." in mi):
            return _no("Only the last of degrees, minutes and seconds may have decimals.")
        if float(mi or 0) >= 60.0 or float(sec or 0) >= 60.0:
            return _no("Minutes and seconds go up to 59.")
        letter = letter.upper().replace("Z", "S")
        if d.startswith("-") and letter not in "SW":
            return _no(f"A minus sign and the letter {letter} say two different things.")
        v = abs(float(d)) + float(mi or 0) / 60.0 + float(sec or 0) / 3600.0
        unsure = unsure or letter == "O"                              # Oost / Ost is east, Ouest / Oeste is west
        out["lat" if letter in "NS" else "lon"] = -v if letter in "SW" or d.startswith("-") else v
    if len(out) != 2:
        return _no("A place needs one north or south number and one east or west number.")
    got = _place(out["lat"], out["lon"])
    if unsure and got.status == "ok" and got.lon:
        east, west = (got.lat, abs(got.lon)), (got.lat, -abs(got.lon))
        return Reading("ask", choices=(east, west),
                       message=f'"O" is east in some languages and west in others. {in_words(*east)}, or '
                               f"{in_words(*west)}?")
    return got


def _plain(t: str) -> str:
    """Typed or pasted signs in one form."""
    for a, b in (("−", "-"), ("′", "'"), ("’", "'"), ("″", '"'), ("”", '"'), ("º", "°"), ("\u00a0", " ")):
        t = t.replace(a, b)
    return t


def _decoded(t: str) -> str:
    """%C2%B0 as it stands in an address → °."""
    return re.sub(r"(?:%[0-9A-Fa-f]{2})+",
                  lambda m: bytes.fromhex(m.group(0).replace("%", "")).decode("utf-8", "replace"), t)


def _decimal_commas(t: str) -> str:
    """53,5373 N beside letters or words is 53.5373: the two angles always have a letter or a space between them."""
    return re.sub(r"(?<=\d),(?=\d)", ".", t)


def _searched(value: str) -> Reading | None:
    """What a link's search or place holds: a pair (latitude first) or angles with letters; None for a name."""
    v = re.sub(r"\s*\([^()]*\)\s*$", "", _plain(_decoded(value.replace("+", " "))).strip())      # a label in brackets behind it
    v = re.sub(r"^loc:", "", v, flags=re.IGNORECASE).strip()
    m = _IN_LINK.match(v)
    if m:
        return _place(float(m.group(1)), float(m.group(2)))
    return _lettered(_decimal_commas(v))


def _from_link(t: str) -> Reading | None:
    """The place a map link means: the pin or search first, the view only when there is nothing else."""
    def view_zoom(got: Reading) -> Reading:
        z = _ZOOM.search(t)
        if got.status != "ok" or not z:
            return got
        return Reading("ok", got.lat, got.lon, float(z.group(1) or z.group(2)))

    turned = re.match(r"(?:https?://)?(?:[\w-]+\.)*yandex\.", t, re.IGNORECASE)     # (Yandex writes east first, in all it has)
    m = re.search(r"[?&]pt=" + _NUM + _COMMA + _NUM + r"(?=$|[&#,~])", t, re.IGNORECASE) if turned else None
    if m:
        return view_zoom(_place(float(m.group(2)), float(m.group(1))))
    lat, lon = (rx.search(t) for rx in _MARKER)
    if lat and lon:
        return view_zoom(_place(float(lat.group(1)), float(lon.group(1))))
    for rx in _PINS:
        m = rx.search(t)
        if m:
            return view_zoom(_place(float(m.group(1)), float(m.group(2))))
    for rx in _SEARCHES:
        for m in rx.finditer(t):
            got = _searched(m.group(1))
            if got:
                return view_zoom(got)
    for rx in _VIEWS:
        m = rx.search(t)
        if m:
            a, b = float(m.group(1)), float(m.group(2))
            return view_zoom(_place(b, a) if turned else _place(a, b))
    lat, lon = (rx.search(t) for rx in _OLD)
    if lat and lon:
        return view_zoom(_place(float(lat.group(1)), float(lon.group(1))))
    return None


def read_place(text: str) -> Reading:
    """A pasted map link or typed coordinates → :class:`Reading`.

    Letters (N S E W), the words lat / lon and the known links say which number is which. Two bare numbers do not:
    when both could be a latitude the answer is "ask", never a guess.
    """
    t = (text or "").strip()
    if not t:
        return _no("Nothing was typed.")
    if _IS_LINK.match(t):
        return _from_link(t) or _no("This link holds no coordinates. A short link must be opened in the browser "
                                    "first; then copy the long address.")
    t = _plain(_decoded(t))
    if t[:1] + t[-1:] in ("()", "[]"):                                # (52.3702, 4.8952)
        t = t[1:-1].strip()
    dotted = _decimal_commas(t)
    got = _lettered(dotted)
    if got:
        return got
    m = _LABELS.match(dotted)
    if m:
        out = {m.group(k)[:3].lower().replace("lng", "lon"): float(m.group(k + 1)) for k in (1, 3)}
        return _place(out["lat"], out["lon"]) if len(out) == 2 else _no("A place needs one latitude and one longitude.")
    m = _COMMAS.match(t)
    if m:
        a, b = float(f"{m.group(1)}.{m.group(2)}"), float(f"{m.group(3)}.{m.group(4)}")
    elif re.match(r"^\d+,\d+$", t):
        return _no(f'"{t}" can be one number or two.')
    else:
        m = _PAIR.match(t)
        if not m:
            return _no("This is not a place the app can read.")
        a, b = float(m.group(1)), float(m.group(2))
    if abs(a) > 90.0 and abs(b) <= 90.0 and abs(a) <= 180.0:
        return _no(f"The first number, {a:g}, is no latitude (0 to 90 degrees). Were the two numbers swapped?")
    if abs(a) <= 90.0 and abs(b) <= 90.0 and a != b:
        return Reading("ask", choices=((a, b), (b, a)),
                       message=f"Which number is the latitude (north / south)? {in_words(a, b)}, or {in_words(b, a)}?")
    return _place(a, b)


def in_words(lat: float, lon: float) -> str:
    """53.5373 N 9.918 E – the form :func:`read_place` always understands without a question."""
    def one(v, plus, minus):
        return f"{abs(v):.7f}".rstrip("0").rstrip(".") + " " + (minus if v < 0 else plus)
    return f"{one(lat, 'N', 'S')} {one(lon, 'E', 'W')}"


def parse_place(text: str):
    """(lat, lon, zoom or None), or None when not understood. Two bare numbers are taken **latitude first**: only for
    text a program wrote in that order. What a user typed or pasted goes through :func:`read_place`, which asks."""
    got = read_place(text)
    if got.status == "ask":
        return (*got.choices[0], None)
    return (got.lat, got.lon, got.zoom) if got.status == "ok" else None
