"""The real Dutch coast (task 0873b): land heights every 0.5 m and a sea bed every 20 m as ONE ground. No Blender, no
network: ``plan`` says what has to be fetched and how much that is, the caller brings the bytes (``core/geotiff.py``'s
``Request``), ``join`` makes the ground, ``make`` hands it to ``core/real_place.py``. Hand-over note:
``tasks/0873/COAST-NL.md``.

**The Dutch grid** (EPSG 28992): ``to_rd`` / ``from_rd``. The same numbers as PROJ 9.8.1 to under 1 mm. The Netherlands'
own exact recipe (RDNAPTRANS 2018) adds a correction table that is not in here: against it these formulas are at most
21 cm off along the coast, 10 cm on average (240 places from Cadzand to Rottum). Both sources are in the same grid, so
that moves the whole ground beside the map, never land against sea bed.

**One ground** (``join``):

- Where the land source has a height it counts, except where it saw the water's surface over a measured bed.
- The sea bed is measured on another day than the land, so the two differ where they meet. The bed is lifted or lowered to
  the land's height there, less and less over ``STRIP`` metres; further out it is as measured.
- Where neither has a height, the ground runs straight on from one side to the other, and is marked as filled.
- A quay or a harbour wall stays upright: high ground with deep water right beside it is not joined.
- Nothing is made up: the sea bed is as smooth as points 20 m apart make it, unless ``detail`` asks for ripples.

Heights are metres above NAP. The tides are averages from a table (``TIDES``) or typed: nothing here knows today's water.
"""

from __future__ import annotations

import functools
import json
import math
import os
from dataclasses import dataclass, field, replace

import numpy as np

from . import geo
from . import geotiff as G
from . import mapdata as M
from . import real_place as RP
from . import real_shapes as P
from . import terrain as T

RD = 28992                              # the Dutch grid's EPSG number
# RD New: a double stereographic projection of the Bessel 1841 ellipsoid round Amersfoort, and the seven numbers from
# Bessel to ETRS89. Read from PROJ 9.8.1's EPSG registry ("Amersfoort to ETRS89 (8)", accuracy 0.25 m).
_BESSEL = (6377397.155, 1.0 / 299.1528128)
_GRS80 = (6378137.0, 1.0 / 298.257222101)
_LAT0, _LON0, _K0, _X0, _Y0 = 52.0 + 9.0 / 60 + 22.178 / 3600, 5.0 + 23.0 / 60 + 15.5 / 3600, 0.9999079, 155000.0, 463000.0
_MOVE = np.array([565.7381, 50.4018, 465.2904])
_TURN = (0.395025981036064 / 206264.80624709636, -0.330772431242031 / 206264.80624709636,
         1.87607329462821 / 206264.80624709636)
_GROW = 4.07244e-6


def _to_xyz(lat, lon, h, ell):
    a, f = ell
    e2 = f * (2 - f)
    s, c = np.sin(lat), np.cos(lat)
    n = a / np.sqrt(1 - e2 * s * s)
    return (n + h) * c * np.cos(lon), (n + h) * c * np.sin(lon), (n * (1 - e2) + h) * s


def _from_xyz(x, y, z, ell):
    a, f = ell
    e2 = f * (2 - f)
    p = np.hypot(x, y)
    lat = np.arctan2(z, p * (1 - e2))
    for _ in range(4):                                     # (to 1e-13 near the ground)
        s = np.sin(lat)
        lat = np.arctan2(z + e2 * a / np.sqrt(1 - e2 * s * s) * s, p)
    return lat, np.arctan2(y, x)


def _turning():
    x, y, z = _TURN                                        # (coordinate frame rotation, small angles)
    return np.array([[1, z, -y], [-z, 1, x], [y, -x, 1]]) * (1 + _GROW)


_R = _turning()
_R_BACK = np.linalg.inv(_R)
_E = math.sqrt(_BESSEL[1] * (2 - _BESSEL[1]))


def _sphere():
    a, f = _BESSEL
    e2 = _E * _E
    p0 = math.radians(_LAT0)
    s, c = math.sin(p0), math.cos(p0)
    rn, rm = a / math.sqrt(1 - e2 * s * s), a * (1 - e2) / (1 - e2 * s * s) ** 1.5
    n = math.sqrt(1 + e2 * c ** 4 / (1 - e2))
    chi0 = math.asin(s / n)
    q0 = math.atanh(s) - _E * math.atanh(_E * s)
    return math.sqrt(rn * rm), n, chi0, math.atanh(math.sin(chi0)) - n * q0


_RAD, _N, _CHI0, _M = _sphere()


def to_rd(lat, lon):
    """Latitude, longitude (degrees, ETRS89 = WGS 84 here) -> the Dutch grid's (x, y) in metres."""
    lat, lon = np.radians(np.asarray(lat, float)), np.radians(np.asarray(lon, float))
    p = np.stack(_to_xyz(lat, lon, 43.0, _GRS80)) - _MOVE.reshape((3,) + (1,) * np.ndim(lat))
    x, y, z = (_R_BACK[k, 0] * p[0] + _R_BACK[k, 1] * p[1] + _R_BACK[k, 2] * p[2] for k in range(3))
    b, l = _from_xyz(x, y, z, _BESSEL)
    s = np.sin(b)
    chi = np.arcsin(np.tanh(_N * (np.arctanh(s) - _E * np.arctanh(_E * s)) + _M))
    dl = _N * (l - math.radians(_LON0))
    s0, c0 = math.sin(_CHI0), math.cos(_CHI0)
    k = 2 * _K0 * _RAD / (1 + s0 * np.sin(chi) + c0 * np.cos(chi) * np.cos(dl))
    return _X0 + k * np.cos(chi) * np.sin(dl), _Y0 + k * (c0 * np.sin(chi) - s0 * np.cos(chi) * np.cos(dl))


def from_rd(x, y):
    """The Dutch grid's metres -> (latitude, longitude) in degrees."""
    dx, dy = np.asarray(x, float) - _X0, np.asarray(y, float) - _Y0
    r = np.hypot(dx, dy)
    c = 2 * np.arctan(r / (2 * _K0 * _RAD))
    s0, c0 = math.sin(_CHI0), math.cos(_CHI0)
    t = np.where(r > 0, np.sin(c) / np.where(r > 0, r, 1.0), 1.0 / (_K0 * _RAD))
    chi = np.arcsin(np.cos(c) * s0 + dy * t * c0)
    l = math.radians(_LON0) + np.arctan2(dx * t, c0 * np.cos(c) - s0 * dy * t) / _N
    q = (np.arctanh(np.sin(chi)) - _M) / _N
    b = np.arcsin(np.tanh(q))
    for _ in range(6):
        b = np.arcsin(np.tanh(q + _E * np.arctanh(_E * np.sin(b))))
    p = _to_xyz(b, l, 0.0, _BESSEL)
    X, Y, Z = (_R[k, 0] * p[0] + _R[k, 1] * p[1] + _R[k, 2] * p[2] + _MOVE[k] for k in range(3))
    lat, lon = _from_xyz(X, Y, Z, _GRS80)
    return np.degrees(lat), np.degrees(lon)


# ----------------------------------------------------------------------------------------------------------- the sources

class CoastError(ValueError):
    """A coast that cannot be made, in one plain sentence."""


@dataclass(frozen=True)
class Source:
    """Where heights come from; ``credit`` can be shown as it is. CC0 asks for no credit: it is given all the same."""
    id: str
    name: str
    holder: str
    fineness: float                 # m between its points
    licence: str
    licence_link: str
    page: str
    address: str                    # what the fetching part asks
    credit: str
    measured: str                   # when, as its holder says (read at the source, 23 Dec 2026)


CC0 = "https://creativecommons.org/publicdomain/zero/1.0/"
LAND_SOURCE = Source(
    "ahn", "Actueel Hoogtebestand Nederland (AHN), ground heights (DTM)", "the Dutch provinces, state and water boards", 0.5,
    "CC0 1.0", CC0, "https://www.ahn.nl/", "https://service.pdok.nl/rws/ahn/wcs/v1_0",
    "Land heights: AHN (CC0)", "in 2020 to 2022")
BED_SOURCE = Source(
    "bed", "Bathymetrie Nederland - kust en vaklodingen 20 mtr", "Rijkswaterstaat", 20.0, "CC0 1.0", CC0,
    "https://data.overheid.nl/dataset/61446-bathymetrie-nederland---kust-en-vaklodingen-20-mtr",
    "https://downloads.rijkswaterstaatdata.nl/bodemhoogte_20mtr/bodemhoogte_20mtr.tif",
    "Sea bed: Rijkswaterstaat (CC0)", "up to 2025, each spot the last time a ship came by")
WCS_MOST = 2000                     # points a side the land service gives at once (as the open program nlmod 0.12 asks it)
BED_FILE_MB = 102                   # the whole sea bed in one file (101,971,218 bytes, 14693 x 31389 points; its server
BED_BLOCK = 128 * 20.0              # gives parts of it: the directory is ~0.1 MB, a block of 128 x 128 points ~40 kB)
REACH = (-7000.0, 289000.0, 300000.0, 640000.0)            # the Dutch grid's numbers for the Netherlands and its coast


def rd_of(loc: geo.Local):
    """The function a ``geotiff.Request`` wants: metres round the place -> the Dutch grid."""
    def to_file(x, y):
        return to_rd(*loc.ll(np.asarray(x, float), np.asarray(y, float)))
    return to_file


@dataclass
class Plan:
    """What to fetch for one place, before anything is asked for."""
    lat: float
    lon: float
    width: float
    depth: float
    terrain: T.Terrain
    area: G.Area
    to_file: object
    rect: tuple                     # (x0, y0, x1, y1) in the Dutch grid, whole metres, round the place
    boxes: list                     # the same cut up for the land service: each at most WCS_MOST points a side
    land_step: float                # m between the points to ask the land service for
    land_mb: float                  # at most (unpacked)
    bed_mb: float                   # at most, when the server gives parts of a file

    def land(self, size: int | None = None) -> G.Request:
        return G.Request(self.area, self.to_file, RD, size=size)

    def bed(self, size: int | None = None) -> G.Request:
        return G.Request(self.area, self.to_file, RD, size=size)

    def land_addresses(self) -> list:
        """One address per box: each answers with a GeoTIFF of the ground's heights (tried on 23 Dec 2026)."""
        n = lambda a, b: int(round((b - a) / self.land_step))                                        # noqa: E731
        return [f"{LAND_SOURCE.address}?service=WCS&version=1.0.0&request=GetCoverage&coverage=dtm_05m&crs=EPSG:28992"
                f"&bbox={x0:.0f},{y0:.0f},{x1:.0f},{y1:.0f}&width={n(x0, x1)}&height={n(y0, y1)}&format=image/tiff"
                for x0, y0, x1, y1 in self.boxes]

    def words(self) -> str:
        """One line, to be shown before the yes."""
        return (f"To fetch: at most {_mb(self.land_mb)} of land heights and {_mb(self.bed_mb)} of sea bed "
                f"({BED_FILE_MB} MB when the server only gives the whole file).")


def _mb(v: float) -> str:
    return f"{v:.0f} MB" if v >= 9.5 else f"{max(v, 0.1):.1f} MB"


# The Netherlands' border on land and through the Dollard, and a line round its part of the North Sea: lat, lon. Drawn by
# hand from the border villages, 1 to 3 km true: good enough to know whose road signs and whose measured shore a place has.
BORDER = (
    (51.370, 3.365), (51.305, 3.370), (51.235, 3.430), (51.242, 3.525), (51.290, 3.590), (51.290, 3.640), (51.268, 3.720),
    (51.250, 3.775), (51.213, 3.795), (51.213, 3.850), (51.228, 3.900), (51.225, 3.980), (51.262, 4.090), (51.288, 4.172),
    (51.350, 4.230), (51.375, 4.260), (51.378, 4.340), (51.360, 4.393), (51.415, 4.400), (51.475, 4.390), (51.478, 4.480),
    (51.440, 4.540), (51.425, 4.600), (51.430, 4.670), (51.475, 4.700), (51.500, 4.745), (51.510, 4.780), (51.482, 4.840),
    (51.420, 4.780), (51.405, 4.900), (51.430, 4.980), (51.470, 5.030), (51.478, 5.075), (51.430, 5.080), (51.385, 5.110),
    (51.320, 5.140), (51.310, 5.210), (51.265, 5.235), (51.265, 5.330), (51.275, 5.400), (51.282, 5.470), (51.262, 5.540),
    (51.220, 5.560), (51.185, 5.640), (51.182, 5.750), (51.158, 5.800), (51.150, 5.835), (51.100, 5.808), (51.030, 5.765),
    (50.960, 5.735), (50.915, 5.715), (50.885, 5.670), (50.850, 5.642), (50.810, 5.650), (50.765, 5.690), (50.755, 5.740),
    (50.755, 5.800), (50.753, 5.900), (50.754, 6.020), (50.778, 6.035), (50.805, 6.020), (50.845, 6.060), (50.872, 6.083),
    (50.920, 6.080), (50.930, 6.050), (50.955, 6.020), (50.978, 5.988), (50.985, 5.895), (51.020, 5.885), (51.050, 5.875),
    (51.070, 5.930), (51.088, 5.980), (51.108, 6.045), (51.130, 6.095), (51.170, 6.165), (51.222, 6.085), (51.245, 6.085),
    (51.275, 6.135), (51.330, 6.180), (51.360, 6.220), (51.400, 6.225), (51.470, 6.220), (51.510, 6.205), (51.545, 6.160),
    (51.600, 6.105), (51.650, 6.115), (51.668, 6.035), (51.720, 6.030), (51.750, 5.955), (51.780, 5.985), (51.820, 5.955),
    (51.832, 5.990), (51.848, 6.060), (51.845, 6.150), (51.862, 6.140), (51.890, 6.130), (51.893, 6.185), (51.865, 6.230),
    (51.865, 6.290), (51.830, 6.360), (51.828, 6.400), (51.860, 6.415), (51.858, 6.492), (51.868, 6.500), (51.898, 6.540),
    (51.900, 6.650), (51.915, 6.750), (51.935, 6.810), (51.965, 6.830), (52.000, 6.790), (52.035, 6.735), (52.050, 6.690),
    (52.085, 6.750), (52.118, 6.760), (52.122, 6.860), (52.175, 6.890), (52.200, 6.985), (52.230, 6.995), (52.240, 7.040),
    (52.290, 7.060), (52.370, 7.070), (52.420, 6.990), (52.430, 6.930), (52.455, 6.855), (52.485, 6.760), (52.530, 6.690),
    (52.560, 6.715), (52.610, 6.705), (52.640, 6.750), (52.650, 6.890), (52.655, 7.030), (52.750, 7.065), (52.800, 7.068),
    (52.850, 7.082), (52.885, 7.090), (52.940, 7.180), (53.000, 7.208), (53.100, 7.200), (53.180, 7.222), (53.240, 7.210),
    (53.310, 7.075), (53.350, 6.970), (53.420, 6.880), (53.500, 6.760), (53.560, 6.635), (53.650, 6.500), (54.000, 6.200),
    (55.000, 5.000), (55.750, 3.500), (54.300, 2.900), (52.800, 2.700), (51.900, 2.500), (51.500, 3.050))


def inside(lat: float, lon: float) -> bool:
    """The place lies in the Netherlands or in its part of the sea (``BORDER``: 1 to 3 km true)."""
    got = False
    for (a, b), (c, d) in zip(BORDER, BORDER[1:] + BORDER[:1]):
        if (a > lat) != (c > lat) and lon < b + (lat - a) * (d - b) / (c - a):
            got = not got
    return got


BORDER_FILE = "nl_border.json"      # (fresing_render/data) the border on land, true to 60 m
BORDER_NEAR = 200.0                 # m: a square this near the border is on it


@functools.lru_cache(1)
def _border() -> tuple:
    """(the rings: round the country and its part of the sea, then round every enclave; (from, to) of every piece of the border)."""
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", BORDER_FILE)
    with open(path, encoding="utf-8") as fh:
        d = json.load(fh)
    land = np.array(d["land"], float)
    k = next(i for i, (_lat, lon) in enumerate(BORDER) if lon > 6.95 and _lat > 53.34)    # (from the Dollard out to sea)
    sea = np.stack(to_rd(*np.array(BORDER[k:]).T), axis=1)
    lines = [land] + [np.array(r, float) for r in d["enclaves"]]
    ring = np.vstack([land, sea])
    lines[0] = np.vstack([ring, ring[:1]])                 # (the line through the sea and the Dollard too: 1 to 3 km true)
    return [ring, *(r[:-1] for r in lines[1:])], np.vstack([r[:-1] for r in lines]), np.vstack([r[1:] for r in lines])


@functools.lru_cache(64)                        # (a page asks at every redraw)
def whole(lat: float, lon: float, width: float, depth: float) -> bool:
    """The whole square lies in the Netherlands (or its part of the sea), no piece of the border in or near it. Only then the
    country's own heights, roofs and photo are asked for: outside they have nothing."""
    x, y = (float(v) for v in to_rd(lat, lon))
    if not (REACH[0] <= x <= REACH[2] and REACH[1] <= y <= REACH[3]):
        return False
    rings, a, b = _border()
    if not sum(bool(P.inside(r, np.array([x]), np.array([y]))[0]) for r in rings) % 2:     # (an enclave, and one inside it)
        return False
    # the pieces of the border against the square (turned a little against the grid: its corners' own box)
    X, Y = rd_of(geo.Local(lat, lon))(np.array([-1, 1, 1, -1]) * width / 2, np.array([-1, -1, 1, 1]) * depth / 2)
    lo, hi = np.array([X.min(), Y.min()]) - BORDER_NEAR, np.array([X.max(), Y.max()]) + BORDER_NEAR
    d = b - a
    with np.errstate(divide="ignore", invalid="ignore"):      # (each piece cut by the box, as a line is)
        t1, t2 = (lo - a) / d, (hi - a) / d
    flat = d == 0
    out = flat & ((a < lo) | (a > hi))
    t0 = np.where(flat, 0.0, np.fmin(t1, t2)).max(1)
    t9 = np.where(flat, 1.0, np.fmax(t1, t2)).min(1)
    return not bool((~out.any(1) & (np.maximum(t0, 0.0) <= np.minimum(t9, 1.0))).any())


def plan(lat: float, lon: float, width: float = 1000.0, depth: float | None = None, step: float | None = None) -> Plan:
    """What the place round (``lat``, ``lon``) needs. Raises ``CoastError`` outside the Netherlands."""
    depth = width if depth is None else depth
    try:
        loc, width, depth, step = RP._checked(lat, lon, width, depth, step)
    except RP.PlaceError as e:
        raise CoastError(str(e)) from None
    x, y = (float(v) for v in to_rd(loc.lat0, loc.lon0))
    if not (REACH[0] <= x <= REACH[2] and REACH[1] <= y <= REACH[3]):
        raise CoastError("This place is not in the Netherlands or on its coast: the Dutch heights end there")
    t = T.Terrain.new(width, depth, step, (0.0, 0.0))
    try:
        area = G.Area.of(t)
    except G.HeightFileError as e:
        raise CoastError(str(e)) from None
    f = rd_of(loc)
    X, Y = f(*area.border())
    pad = 2.0                                              # (a point more all round, for the means at the edge)
    r = (math.floor(X.min() - pad), math.floor(Y.min() - pad), math.ceil(X.max() + pad), math.ceil(Y.max() + pad))
    fine = LAND_SOURCE.fineness if step < 1.0 else 1.0 if step < 2.0 else 2.0
    most = WCS_MOST * fine
    nx, ny = math.ceil((r[2] - r[0]) / most), math.ceil((r[3] - r[1]) / most)
    boxes = [(r[0] + i * most, r[1] + j * most, min(r[0] + (i + 1) * most, r[2]), min(r[1] + (j + 1) * most, r[3]))
             for j in range(ny) for i in range(nx)]
    land = (r[2] - r[0]) * (r[3] - r[1]) / fine ** 2 * 4 / 1e6
    blocks = (math.floor((r[2] - r[0]) / BED_BLOCK) + 2) * (math.floor((r[3] - r[1]) / BED_BLOCK) + 2)
    bed = 0.12 + blocks * 128 * 128 * 4 / 1e6
    return Plan(float(loc.lat0), float(loc.lon0), width, depth, t, area, f, r, boxes, fine, land, bed)


# --------------------------------------------------------------------------------- the ground inland, the photo (0863f)

PHOTO_SOURCE = Source(
    "photo", "Luchtfoto Beeldmateriaal, 25 cm, summer 2025 (Actueel_ortho25's own year layer)", "Beeldmateriaal Nederland", 0.25,
    "CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/",
    "https://www.pdok.nl/introductie/-/article/pdok-luchtfoto-rgb-open-",
    "https://service.pdok.nl/hwh/luchtfotorgb/wms/v1_0", "Photo from above: Beeldmateriaal Nederland (CC BY 4.0)", "in summer 2025")
PHOTO_LAYER = "2025_ortho25"        # one year, so that the credit and the picture stay what they were (2026: only a "quick" one)
PHOTO_MOST = 8800                   # points a side of the whole photo: a bigger square gets a coarser one
PHOTO_TILE = 2000                   # … asked for in pieces (the service gives 2500 at most)
PHOTO_STEPS = (0.25, 0.5, 1.0, 2.0)
UNKNOWN = 150.0                         # m from every measured height: no building or ditch, the 30 m heights are nearer the truth
KNOWN_LEAST = 0.08                  # less of the square than this measured: no ground can be made of it


@dataclass(frozen=True)
class PhotoPlan:
    """The photo of a place in pieces, all of one size: ``boxes`` in the Dutch grid, row by row from the south-west.
    ``turn`` = (scale, angle, dx, dy): metres round the place -> pieces from the south-west corner."""
    pixel: float
    size: int                       # points a side of each piece
    columns: int
    rows: int
    boxes: tuple
    turn: tuple
    mb: float                       # about (measured on 30 Dec 2026: 3 to 4 MB a square kilometre at 25 cm)

    def queries(self) -> list:
        """What is asked after the service's address, a JPEG per piece."""
        return [f"?service=WMS&version=1.3.0&request=GetMap&layers={PHOTO_LAYER}&styles=&crs=EPSG:28992"
                f"&bbox={a:.2f},{b:.2f},{c:.2f},{d:.2f}&width={self.size}&height={self.size}&format=image/jpeg"
                for a, b, c, d in self.boxes]


def photo_plan(p: Plan) -> PhotoPlan:
    """The pieces of the photo that cover a place."""
    x0, y0, x1, y1 = p.rect
    long = max(x1 - x0, y1 - y0)
    pixel = next((s for s in PHOTO_STEPS if long / s <= PHOTO_MOST), PHOTO_STEPS[-1])
    n = math.ceil(long / pixel / PHOTO_TILE)
    size = min(PHOTO_TILE, int(math.ceil(long / pixel / n / 4.0)) * 4)
    side = size * pixel
    nx, ny = (max(1, math.ceil((b - a) / side - 1e-9)) for a, b in ((x0, x1), (y0, y1)))
    boxes = tuple((x0 + i * side, y0 + j * side, x0 + (i + 1) * side, y0 + (j + 1) * side) for j in range(ny) for i in range(nx))
    # metres round the place -> the grid is a turn and a scale (the most it is off over 4 km: a few cm)
    hx, hy = p.width / 2, p.depth / 2
    lx, ly = np.array([-hx, hx, hx, -hx]), np.array([-hy, -hy, hy, hy])
    X, Y = p.to_file(lx, ly)
    c = np.vdot(lx + 1j * ly, (X - X.mean()) + 1j * (Y - Y.mean())) / np.sum(lx * lx + ly * ly)
    turn = (abs(c) / side, float(np.angle(c)), (float(X.mean()) - x0) / side, (float(Y.mean()) - y0) / side)
    km2 = nx * ny * side * side / 1e6
    return PhotoPlan(pixel, size, nx, ny, boxes, tuple(float(v) for v in turn), 4.0 * km2 * (0.25 / pixel) ** 1.5)


@dataclass
class Photo:
    """A photo that was fetched: its pieces as they came (JPEG), in ``plan``'s order."""
    plan: PhotoPlan
    pieces: list


def jpeg_size(data: bytes) -> tuple:
    """(width, height) of a whole JPEG, (0, 0) when it is none or was cut off."""
    if data[:2] != b"\xff\xd8" or b"\xff\xd9" not in data[-64:]:
        return 0, 0
    at = 2
    while at + 9 < len(data) and data[at] == 0xFF:
        kind = data[at + 1]
        if kind == 0xFF:
            at += 1
            continue
        if 0xC0 <= kind <= 0xCF and kind not in (0xC4, 0xC8, 0xCC):
            w, h = int.from_bytes(data[at + 7:at + 9], "big"), int.from_bytes(data[at + 5:at + 7], "big")
            return (w, h) if len(data) - at > w * h / 256 else (0, 0)     # (a block of 64 points takes 2 bits at the very least)
        at += 2 + max(2, int.from_bytes(data[at + 2:at + 4], "big"))
    return 0, 0


def covers(raster: G.Raster, box, step: float) -> bool:
    """The picture that came lies over the whole box that was asked for."""
    lat, off = raster.lattice, 1.5 * step
    xs = sorted((lat.x - lat.dx / 2, lat.x + lat.dx * (lat.width - 0.5)))
    ys = sorted((lat.y - lat.dy / 2, lat.y + lat.dy * (lat.height - 0.5)))
    return xs[0] <= box[0] + off and ys[0] <= box[1] + off and xs[1] >= box[2] - off and ys[1] >= box[3] - off


def inland(p: Plan, land, coarse=None) -> tuple:
    """(heights above NAP at every point, notes) from the fine land heights alone: dykes, ditches and mounds as measured. They
    have no number under buildings and on water: the ground runs on there from the rim. ``coarse()`` = the 30 m heights at the
    same points, asked for where nothing is measured within ``UNKNOWN`` m. (None, notes) when there is too little."""
    notes: list = []
    try:
        z = _numbers(land, p.area, "land")
        if z is not None:
            z = _in_range(z, LAND_LOWEST, LAND_HIGHEST, "land", notes)
    except CoastError as e:
        return None, [f"{str(e).split(':')[0]}: the 30 m heights are used."]
    known = np.isfinite(z) if z is not None else None
    if known is None or known.mean() < KNOWN_LEAST:
        return None, ["The Dutch heights have next to nothing for this square: the 30 m heights are used."]
    if not known.all():
        gap = ~known
        far = ~_within(known, p.area.step, UNKNOWN)
        other = coarse() if coarse is not None and far.mean() > 0.01 else None
        if other is not None and other.shape == z.shape:
            z, known, share = np.where(far, other, z), known | far, _percent(float(far.mean()))
            gap = ~known
            notes.append(f"{share} of the square lies more than {UNKNOWN:.0f} m from any measured height: the 30 m heights are used there.")
        z = _harmonic(np.where(known, z, 0.0), known & P.grow(gap, 1), gap) + np.where(known & ~P.grow(gap, 1), z, 0.0)
        notes.append(f"Buildings and water have no measured height ({_percent(float(gap.mean()))} of the square): the ground there "
                     "is filled in from what lies round them.")
    return z.astype(np.float32), notes


# ------------------------------------------------------------------------------------------------------------- the tides

@dataclass(frozen=True)
class Tide:
    """Average water levels, m above NAP. ``source`` = where the numbers come from."""
    place: str
    mean: float
    low: float
    high: float
    source: str
    away: float = 0.0                                      # m from the place

    def level(self, water="mean") -> float:
        if isinstance(water, str):
            if water not in ("mean", "low", "high"):
                raise CoastError("The water stands at mean, low or high, or at a typed height in metres above NAP")
            return getattr(self, water)
        try:
            v = float(water)
        except (TypeError, ValueError):
            v = math.nan
        if not -8.0 <= v <= 8.0:                           # (nan too)
            raise CoastError("A water level is a height between -8 and 8 metres above NAP")
        return v


TIDE_SOURCE = "Rijkswaterstaat / Deltares, Kenmerkende waarden Kustwateren en Grote Rivieren, 2013: averages for 2011"
# the gauges of that report: name, place in the Dutch grid (its appendix A), mean sea level, average low and high tide in
# cm above NAP (its appendix G; checked: high - low = the range it gives beside them)
GAUGES = (
    ("Bath", 73048, 379492, 16, -219, 275),
    ("Hansweert", 59050, 384960, 13, -201, 243),
    ("Terneuzen", 45793, 373070, 9, -189, 229),
    ("Vlissingen", 30593, 385312, 1, -176, 207),
    ("Bergse Diepsluis west", 70210, 392090, 3, -156, 181),
    ("Stavenisse", 59300, 401630, 3, -136, 157),
    ("Krammersluizen west", 69000, 408570, 5, -139, 163),
    ("Roompot binnen", 37216, 404735, 0, -120, 131),
    ("Cadzand", 15260, 378750, -3, -174, 193),
    ("Westkapelle", 19900, 394356, -1, -153, 182),
    ("Roompot buiten", 36920, 404796, -2, -131, 154),
    ("Brouwershavense Gat 08", 46197, 419184, 0, -106, 144),
    ("Haringvliet 10", 49862, 431612, 0, -86, 124),
    ("Hoek van Holland", 67932, 444000, 9, -60, 115),
    ("Scheveningen", 78006, 457360, 2, -69, 107),
    ("IJmuiden", 98507, 497450, 4, -68, 101),
    ("Petten zuid", 105240, 531980, 2, -76, 84),
    ("Den Helder", 111776, 553163, 0, -80, 61),
    ("Texel Noordzee", 111217, 570623, 0, -93, 74),
    ("Terschelling Noordzee", 151570, 604853, -1, -108, 88),
    ("Wierumergronden", 192882, 614562, 1, -108, 93),
    ("Huibertgat", 222032, 621365, 4, -114, 104),
    ("Oudeschild", 119053, 561696, 4, -79, 64),
    ("Vlieland haven", 135307, 589943, -2, -100, 83),
    ("West-Terschelling", 143870, 597420, 0, -101, 85),
    ("Nes", 180158, 604899, 8, -116, 106),
    ("Schiermonnikoog", 209220, 609488, 5, -122, 105),
    ("Den Oever", 131911, 549678, 11, -74, 74),
    ("Kornwerderzand", 151500, 564972, 7, -90, 88),
    ("Harlingen", 156609, 576553, 7, -99, 95),
    ("Lauwersoog", 208853, 602777, 4, -126, 106),
    ("Eemshaven", 250792, 607798, 3, -140, 122),
    ("Delfzijl", 258000, 594430, 11, -166, 140),
)
TIDES = tuple(Tide(n, m / 100, lo / 100, hi / 100, TIDE_SOURCE) for n, _x, _y, m, lo, hi in GAUGES)


def tide_at(lat: float, lon: float) -> Tide:
    """The averages of the gauge nearest to a place. Lakes behind a dam (no tide there) want a typed level."""
    x, y = (float(v) for v in to_rd(lat, lon))
    d = [math.hypot(x - g[1], y - g[2]) for g in GAUGES]
    k = min(range(len(d)), key=d.__getitem__)
    return replace(TIDES[k], away=d[k])


# -------------------------------------------------------------------------------------------------------------- one ground

LAND, BED, MOVED, FILLED, HOLE = 1, 2, 3, 4, 5             # what a point's height is (``Coast.kind``)
KINDS = {LAND: "land, measured", BED: "sea bed, measured", MOVED: "sea bed, moved to meet the land",
         FILLED: "between land and sea bed, filled in", HOLE: "a gap in the land heights, filled in from its rim"}
STRIP = 80.0                        # m: over this distance from the land the sea bed is moved to meet it
CARRY = 30.0                        # m: the bed's last height counts this far across a gap, towards the land …
FALL = 0.04                         # … less what a beach may fall on the way (m a metre)
WALL_ABOVE = 1.0                    # m over high tide: an edge of land this high beside deep water is a wall
WALL_NEAR = 45.0                    # m: … when the deep water is this near
WALL_DROP = 2.5                     # m: land over high tide this much higher than the bed at the same place is a wall too
DAM = 8.0                           # m: land narrower than twice this …
DAM_DROP = 0.8                      # … and this much higher than the bed beside it is a dam: upright as well
BANK = 15.0                         # m: a high bank that is no wall meets the bed over this distance …
BANK_TIGHT = 6.0                    # m: … and in narrow water, a channel or a breach, over this one
DEEP_UNDER = 0.5                    # m under low tide: "deep water"
SURFACE_OFF = 1.0                   # m: flat land heights this far over a deep bed, near the tide's levels, saw the water
SURFACE_WIDE = 10.0                 # m: … when the flat is at least twice this wide (a dam's top is flat too)
SURFACE_SLOPE = 0.006               # flat = less than this (a beach: 0.015 and more)
LAND_LOWEST, LAND_HIGHEST = -15.0, 330.0                   # m NAP: the country's own range, with room
ROUND = 8.0                         # m: the stairs of the coarse sheet's edge are rounded off by this much
FAR = 100.0                         # m from the nearest measured height: said in the notes
BED_LOWEST, BED_HIGHEST = -80.0, 60.0


@dataclass
class Coast:
    """One ground. ``z`` = m above NAP at the area's points (rows from the south, no holes), ``kind`` = what each point
    is (``KINDS``), ``sea`` = where the sea stands at ``level``."""
    area: G.Area
    z: np.ndarray
    kind: np.ndarray
    sea: np.ndarray
    level: float
    tide: Tide
    facts: list = field(default_factory=list)              # (what, value, source, words), as ``real_place.Fact`` wants them
    notes: list = field(default_factory=list)
    credits: list = field(default_factory=list)

    def share(self, *kinds) -> float:
        return float(np.isin(self.kind, kinds).mean())

    @property
    def measured(self) -> np.ndarray:
        """Where the ground is known well enough that no class depth of the map may replace it: not the gaps, and of what
        was filled in only what lies under water or beside it (a basin in a port that neither sheet knows is the map's)."""
        wet = np.isin(self.kind, (BED, MOVED)) & (self.z < self.level)
        filled = self.kind == FILLED
        return np.isin(self.kind, (LAND, BED, MOVED)) | filled & ((self.z < self.level) | _within(wet, self.area.step, 40.0))

    def words(self) -> str:
        p = [f"{_percent(self.share(LAND))} land heights", f"{_percent(self.share(BED, MOVED))} sea bed"]
        text = "This ground: " + ", ".join(p)
        n = self.share(FILLED, HOLE)
        return text + (f". {_percent(n)} had no height in either: filled in." if n else ". Every point has a height.")


def _percent(v: float) -> str:
    return "0 %" if v <= 0 else "less than 1 %" if v < 0.01 else "more than 99 %" if 0.99 < v < 1 else f"{100 * v:.0f} %"


def _numbers(src, area: G.Area, what: str) -> np.ndarray | None:
    """Heights with nan for "nothing here" from what the caller has: ``geotiff.Heights``, ``Ground``, an array, None."""
    if src is None:
        return None
    if isinstance(src, G.Heights):
        z = src.known()
        if src.area.shape != area.shape or (src.area.x0, src.area.y0, src.area.step) != (area.x0, area.y0, area.step):
            raise CoastError(f"The {what} heights were read for another square")
    elif isinstance(src, G.Ground):
        z = np.where(src.holes, np.nan, src.z)
    else:
        try:
            z = np.asarray(src, float)
        except (TypeError, ValueError):
            raise CoastError(f"The {what} heights are not numbers") from None
    if z.shape != area.shape:
        raise CoastError(f"The {what} heights were read for another square")
    z = np.array(z, np.float64)
    with np.errstate(invalid="ignore"):
        z[~((z >= G.LOWEST) & (z <= G.HIGHEST)) | (np.abs(z - G.UNSAID) < 1.0)] = np.nan
    return z if np.isfinite(z).any() else None


def _in_range(z: np.ndarray, lowest: float, highest: float, what: str, notes: list) -> np.ndarray:
    """Single numbers no ground here can have are left out and said; many of them = the wrong unit, refused."""
    with np.errstate(invalid="ignore"):
        out = (z < lowest) | (z > highest)
    if not out.any():
        return z
    v = np.unique(z[out])
    if len(v) > 3 and out.sum() > 0.02 * np.isfinite(z).sum():       # (up to three numbers may stand for "nothing here")
        raise CoastError(f"The {what}'s numbers are too large for metres (centimetres?): they cannot be used")
    if len(v) == 1 and out.sum() == np.isfinite(z).sum():
        raise CoastError(f"The {what} heights hold no height that can be true")
    notes.append(f"{_percent(float(out.mean()))} of the {what}'s numbers make no sense (under {lowest:g} m or over "
                 f"{highest:g} m): left out.")
    return np.where(out, np.nan, z)


def _bed_checked(b: np.ndarray, a: np.ndarray | None, tide: Tide, step: float, notes: list) -> np.ndarray:
    """The sea bed's numbers must be heights in metres: a file in centimetres or of depths counted downwards is refused."""
    b = _in_range(b, BED_LOWEST, BED_HIGHEST, "sea bed", notes)
    if a is None:
        return b
    down = False
    both = np.isfinite(a) & np.isfinite(b)
    if both.sum() >= 50:
        x, y = a[both], b[both]
        down = (np.abs(y).mean() > 0.5 and x.std() > 0.05 and y.std() > 0.05
                and np.abs(x + y).mean() < 0.5 * np.abs(x - y).mean() and np.corrcoef(x, y)[0, 1] < -0.5)
    if not down:
        # not one point under water, and higher and higher away from the land
        sea = np.isfinite(b) & ~np.isfinite(a)
        if sea.sum() >= 50 and float(b[sea].min()) > tide.low - DEEP_UNDER and float(np.median(b[sea])) > 1.0:
            d = P.distance_in(~np.isfinite(a), step, 150.0)[sea]
            down = d.std() > 1.0 and b[sea].std() > 0.05 and np.corrcoef(d, b[sea])[0, 1] > 0.5
    if down:
        raise CoastError("The sea bed's numbers count downwards (depths, not heights): they cannot be used as they are")
    return b


def _smoothed(b: np.ndarray, step: float, spacing: float) -> np.ndarray:
    """Straight lines between points ``spacing`` apart show as facets in the light: rounded off by a moving mean of one
    spacing. A ridge 150 m from crest to crest loses 3 % of its height."""
    n = int(round(spacing / step / 2))
    if n < 1:
        return b
    ok = np.isfinite(b)
    low = float(b[ok].mean())
    w = P.blur(ok.astype(np.float32), n, 1)
    v = P.blur(np.where(ok, b - low, 0.0), n, 1)
    return np.where(ok, v / np.maximum(w, 1e-6) + low, np.nan)


def _harmonic(v: np.ndarray, fixed: np.ndarray, free: np.ndarray, rounds: int = 24) -> np.ndarray:
    """``v`` with its ``free`` points put on the smooth sheet stretched between the ``fixed`` ones; the other points are a
    border nothing crosses. First on ever coarser copies, then on the points themselves (red-black over-relaxation)."""
    out = np.where(fixed, v, 0.0).astype(np.float64)
    if not free.any() or not fixed.any():
        return out
    ny, nx = v.shape
    if min(ny, nx) >= 4 and int(free.sum()) > 64:
        pad = ((0, ny & 1), (0, nx & 1))
        four = lambda a: a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]  # noqa: E731
        n = four(np.pad(fixed, pad).astype(np.float64))
        s = four(np.pad(out, pad))
        f2 = n > 0
        free2 = (four(np.pad(free, pad).astype(np.int64)) > 0) & ~f2
        c = _harmonic(np.where(f2, s / np.maximum(n, 1), 0.0), f2, free2, rounds)
        near = np.repeat(np.repeat(c, 2, 0), 2, 1)[:ny, :nx]
        out[free] = near[free]
    else:
        rounds = 4 * rounds
        out[free] = float(v[fixed].mean())
    W = nx + 2
    z = np.zeros((ny + 2) * W)
    z.reshape(ny + 2, W)[1:-1, 1:-1] = out
    on = np.zeros((ny + 2) * W)
    on.reshape(ny + 2, W)[1:-1, 1:-1] = fixed | free
    j, i = np.nonzero(free)
    k = (j + 1) * W + i + 1
    jobs = []
    for odd in (0, 1):
        q = k[(j + i) % 2 == odd]
        if not len(q):
            continue
        nb = [q - 1, q + 1, q - W, q + W]
        wt = [on[e] for e in nb]
        total = sum(wt)
        ok = total > 0
        jobs.append((q[ok], [e[ok] for e in nb], [e[ok] / total[ok] for e in wt]))
    for r in range(rounds):
        by = 1.0 if r in (0, rounds - 1) else 1.6
        for q, nb, wt in jobs:
            new = z[nb[0]] * wt[0]
            for e, w in zip(nb[1:], wt[1:]):
                new += z[e] * w
            z[q] += by * (new - z[q])
    out[free] = z.reshape(ny + 2, W)[1:-1, 1:-1][free]
    return out


def _rounded(z: np.ndarray, line: np.ndarray, land: np.ndarray, step: float) -> np.ndarray:
    """The coarse sheet ends in stairs of its own squares: the bend there rounded off along ``line``, away from the land."""
    reach = 2 * ROUND
    d = P.distance_in(~line, step, reach + step)
    e = P.distance_in(~land, step, reach + step)               # (no land: the reach everywhere)
    w = np.clip(1 - d / reach, 0, 1) * np.clip(e / reach, 0, 1) * ~land
    n = max(1, int(round(ROUND / step)))
    low = float(z.min())
    free = (~land).astype(np.float32)
    v = P.blur(np.where(land, 0.0, z - low), n, 2) / np.maximum(P.blur(free, n, 2), 1e-6) + low
    return np.where(w > 0, z + w * (v - z), z)


def _within(mask: np.ndarray, step: float, reach: float) -> np.ndarray:
    """Points at most ``reach`` metres from a True one (long reaches on blocks of points: a tenth of it out at most)."""
    if not mask.any():
        return np.zeros(mask.shape, bool)
    k = max(1, int(reach / step / 14))
    if k > 1:
        h, w = mask.shape
        m = np.zeros((-(-h // k) * k, -(-w // k) * k), bool)
        m[:h, :w] = mask
        m = m.reshape(m.shape[0] // k, k, m.shape[1] // k, k).any((1, 3))
        return np.repeat(np.repeat(_within(m, step * k, reach), k, 0), k, 1)[:h, :w]
    return P.distance_in(~mask, step, reach + step) <= reach + 1e-6


def _steepest(v: np.ndarray, step: float, reach: float) -> np.ndarray:
    """The largest value within about ``reach`` metres of each point (in blocks)."""
    k = max(1, int(reach / step / 2))
    h, w = v.shape
    m = np.zeros((-(-h // k) * k, -(-w // k) * k))
    m[:h, :w] = v
    m = np.pad(m.reshape(m.shape[0] // k, k, m.shape[1] // k, k).max((1, 3)), 1)
    m = np.maximum(np.maximum(m[:-2], m[1:-1]), m[2:])
    m = np.maximum(np.maximum(m[:, :-2], m[:, 1:-1]), m[:, 2:])
    return np.repeat(np.repeat(m, k, 0), k, 1)[:h, :w]


def _water_surface(a: np.ndarray, b: np.ndarray, tide: Tide, step: float) -> np.ndarray:
    """Where the land heights are the water's surface: flat over tens of metres, between the tides, over a deep bed – and
    the same flat water where the bed is shallow or not known."""
    with np.errstate(invalid="ignore"):
        low = a < tide.high + 0.3
        over = low & (b < tide.low - DEEP_UNDER) & (a - b > SURFACE_OFF)
    if not over.any():
        return over
    n = max(1, int(round(7.0 / step)))
    ok = low.astype(np.float32)
    w = np.maximum(P.blur(ok, n, 1), 1e-6)
    mean = P.blur(np.where(low, a, 0.0), n, 1) / w
    gy, gx = np.gradient(mean, step)
    flat = low & (np.hypot(gx, gy) < SURFACE_SLOPE) & (np.abs(a - mean) < 0.15)
    flat = P.blur(np.where(low, flat, 0.0), n, 1) / w > 0.8       # (waves: here and there a point is off)
    flat &= low
    core = ~_within(~flat, step, SURFACE_WIDE)
    lab, k = P.label(core & over)
    if not k or not (core & over).any():
        return np.zeros(a.shape, bool)
    level = float(np.median(a[core & over]))
    same = low & (np.abs(mean - level) < 0.15) & (flat | over)
    lab, k = P.label(same)
    hit = np.zeros(k + 1, bool)
    hit[np.unique(lab[core & over])] = True
    hit[0] = False
    seen = hit[lab]
    with np.errstate(invalid="ignore"):
        seen |= _within(seen, step, 12.0) & low & (np.abs(a - level) < 0.15) & ~(b > level - 0.3)
    return seen


def _touches(lab: np.ndarray, n: int, mask: np.ndarray) -> np.ndarray:
    """For every body of ``lab`` (1 … n): does it lie beside a point of ``mask``? (index 0 = False)"""
    hit = np.zeros(n + 1, bool)
    hit[np.unique(lab[P.grow(mask, 1)])] = True
    hit[0] = False
    return hit


def join(area: G.Area, land, bed, water="mean", tide: Tide | None = None, *, detail: float = 0.0, land_date: str = "",
         bed_date: str = "", grid=None, bed_spacing: float = BED_SOURCE.fineness) -> Coast:
    """One ground from the two sources on ``area``'s points (``geotiff.Heights``, a ``Ground``, or an array with nan;
    either may be None). ``water`` = "mean", "low", "high" of ``tide``, or metres above NAP. ``detail`` = the height of
    made-up ripples on the sea bed in metres (0 = none; ``grid(x, y)`` keeps them in place when the square moves)."""
    notes: list = []
    tide = tide or next(t for t in TIDES if t.place == "Scheveningen")      # (the middle of the coast; the facts name it)
    level = tide.level(water)
    try:
        detail = float(detail or 0.0)
    except (TypeError, ValueError):
        detail = math.nan
    if not 0.0 <= detail <= 1.0:
        raise CoastError("Added detail is a height between 0 and 1 metre")
    if not (all(math.isfinite(v) for v in (tide.low, tide.mean, tide.high)) and tide.low <= tide.mean <= tide.high):
        raise CoastError("The tide needs three heights: low, mean and high water, in this order")
    try:
        bed_spacing = float(bed_spacing)
    except (TypeError, ValueError):
        bed_spacing = math.nan
    if not 0.0 < bed_spacing <= 1000.0:
        raise CoastError("The distance between the sea bed's points is between 0 and 1000 metres")
    a, b = _numbers(land, area, "land"), _numbers(bed, area, "sea bed")
    if a is not None:
        a = _in_range(a, LAND_LOWEST, LAND_HIGHEST, "land", notes)
    if a is None and b is None:
        raise CoastError("There are no heights here: neither the land nor the sea bed has anything for this square")
    step, shape = area.step, area.shape
    none = np.full(shape, np.nan)
    if b is not None:
        b = _smoothed(_bed_checked(b, a, tide, step, notes), step, bed_spacing)
    else:
        notes.append("There is no measured sea bed in this square.")
        b = none
    if a is None:
        notes.append("There are no land heights in this square: everything is as coarse as the sea bed, a point every "
                     f"{bed_spacing:g} m.")
        a = none
    seen = _water_surface(a, b, tide, step)
    if seen.any():
        notes.append(f"In {_percent(float(seen.mean()))} of the square the land heights saw the water, not the ground: the "
                     "sea bed counts there.")
        a = np.where(seen, np.nan, a)
    is_land = np.isfinite(a)
    has_bed = np.isfinite(b)
    if is_land.any() and (has_bed & ~is_land).any():
        # houses in town: the coarse sheet covers the land too, but the rim of a gap there knows better
        lab, n = P.label(~is_land)
        with np.errstate(invalid="ignore"):
            wet = np.zeros(n + 1, bool)
            wet[np.unique(lab[has_bed & (b < tide.high)])] = True
        wet[0] = True
        has_bed &= wet[lab]
    is_bed = has_bed & ~is_land
    edge = is_land & P.grow(~is_land, 1)
    wall = np.zeros(shape, bool)
    kind = np.where(is_land, LAND, np.where(is_bed, BED, HOLE)).astype(np.uint8)
    z = np.where(is_land, a, np.where(is_bed, b, 0.0))
    if edge.any() and is_bed.any():
        # the bed's height at the edge of the land: its own, or its last one carried over a small gap
        near = _within(is_bed, step, CARRY)
        free = ~has_bed & near & (edge | ~is_land)
        ext = _harmonic(np.where(has_bed, b, 0.0), has_bed & near, free)
        edge_b = edge & (has_bed | free)
        off = np.where(edge_b, a - ext, 0.0)
        with np.errstate(invalid="ignore"):
            deep = has_bed & (b < tide.low - DEEP_UNDER)
        near_deep = _within(deep & ~is_land, step, WALL_NEAR)
        high = edge & (a > tide.high + WALL_ABOVE)
        wall = high & near_deep
        wall |= edge & has_bed & deep & (a > tide.high) & (off > WALL_DROP)
        dam = is_land & ~_within(~_within(~is_land, step, DAM), step, DAM + 3 * step)
        wall |= edge_b & dam & (a > tide.mean) & (off > DAM_DROP)
        wall |= high & _within(wall, step, WALL_NEAR)              # (the same wall where a beach begins beside it …
        if (wall & high).any():                                   # … and all the way round a basin without soundings)
            lab, n = P.label(P.grow(high, 2))
            on = np.zeros(n + 1, bool)
            on[np.unique(lab[wall & high])] = True
            on[0] = False
            wall |= high & on[lab]
        drop = np.zeros(shape, bool)
        if wall.any():
            # the coarse sheet's straight lines from the top of a quay to the next point in the water are no ground
            climbs = is_bed & (z > tide.high) & _within(wall, step, bed_spacing + 5.0)
            if climbs.any():
                drop |= is_bed & _within(climbs, step, bed_spacing + 5.0) & _within(wall, step, bed_spacing + 5.0)
        if drop.any() and (is_bed & ~drop).any():
            is_bed &= ~drop
            kind[drop] = HOLE
        # the sea bed meets the land: what the two sheets differ by goes out over a long way; what a beach may fall across
        # the gap, and what a straight line between points 20 m apart may be out beside a steep bank, over a short one
        held = edge_b & ~wall
        if held.any():
            away = P.distance_in(~has_bed, step, CARRY + step)
            gy, gx = np.gradient(np.where(has_bed, b, np.nan), step)
            fall = _steepest(np.nan_to_num(np.hypot(gx, gy)), step, CARRY)
            slack = FALL * away + fall * (away + 0.5 * bed_spacing)
            far = np.where(held & (np.abs(off) <= WALL_DROP), np.sign(off) * np.maximum(np.abs(off) - slack, 0.0), 0.0)
            wide = _within(~_within(is_land, step, BANK + 5.0), step, BANK + 8.0)
            rest = np.where(held, off - far, 0.0)
            c = np.zeros(shape)
            for d, near in ((far, _within(held, step, STRIP)),
                            (rest, _within(held, step, BANK_TIGHT) | wide & _within(np.abs(rest) > 1.0, step, BANK))):
                near &= ~is_land
                c += np.where(near, _harmonic(d, held | (is_bed & ~near), near), 0.0)
            c[~is_bed] = 0.0
            z += c
            kind[np.abs(c) > 0.02] = MOVED
    gap = ~is_land & ~is_bed

    # neither has a height
    if gap.any():
        lab, n = P.label(gap)
        by_bed = _touches(lab, n, is_bed)
        rim = ~gap & P.grow(gap, 1)
        ok = _touches(lab, n, rim & ~wall)
        fixed = rim & (~wall | (P.grow((~ok[lab]) & gap, 1)))      # (walls all round: they are all there is)
        z = np.where(gap, _harmonic(z, fixed, gap), z)
        strip = gap & by_bed[lab]
        kind[strip] = FILLED
        if strip.any() and step < ROUND:
            z = _rounded(z, strip & P.grow(is_bed, 1), is_land, step)
        far = gap & ~_within(~gap, step, FAR)
        if far.any():
            notes.append(f"{_percent(float(far.mean()))} of the square lies more than {FAR:g} m from any measured height: the "
                         "ground there is only a smooth sheet between its rims.")
    if detail:
        x, y = np.meshgrid(area.x0 + np.arange(area.nx) * step, area.y0 + np.arange(area.ny) * step)
        if grid is not None:
            x, y = grid(x, y)
        under = np.isin(kind, (BED, MOVED, FILLED))
        off = np.clip(P.distance_in(under, step, 12.0) / 12.0, 0.0, 1.0)
        z = z + detail * off * np.clip((level - z) / 1.0, 0.0, 1.0) * T.fbm(x, y, max(12.0, 4 * step), 3, 873)

    # the sea: every body of ground under the water that the sea bed is part of. Not a polder behind the dunes, also when
    # the bed's sheet has its ditches: land measured lower than low tide lies dry behind a dyke
    under = z < level
    lab, n = P.label(under)
    beds = np.bincount(lab[np.isin(kind, (BED, MOVED))], minlength=n + 1)
    dry = np.bincount(lab[is_land & (z < tide.low - 0.3)], minlength=n + 1)
    got = beds > dry
    got[0] = False
    co = Coast(area, z.astype(np.float32), kind, got[lab], level, tide, notes=notes)
    _told(co, land_date, bed_date, water, detail, bed_spacing)
    return co


def _told(co: Coast, land_date: str, bed_date: str, water, detail: float, spacing: float) -> None:
    f = co.facts
    when = lambda d, src: f", measured {d or src.measured}"                                          # noqa: E731
    if co.share(LAND):
        f.append(("land heights", _percent(co.share(LAND)), "heights",
                  f"{LAND_SOURCE.name}, a point every {LAND_SOURCE.fineness:g} m{when(land_date, LAND_SOURCE)}. {LAND_SOURCE.licence}"))
        co.credits.append(LAND_SOURCE.credit)
    if co.share(BED, MOVED):
        f.append(("sea bed", _percent(co.share(BED, MOVED)), "heights",
                  f"{BED_SOURCE.name}, {BED_SOURCE.holder}, a point every {spacing:g} m{when(bed_date, BED_SOURCE)}. {BED_SOURCE.licence}"))
        co.credits.append(BED_SOURCE.credit)
    if co.share(MOVED):
        f.append(("sea bed beside the land", _percent(co.share(MOVED)), "heights",
                  f"moved up or down to meet the land, within {STRIP:g} m of it"))
    if co.share(FILLED):
        f.append(("between land and sea bed", _percent(co.share(FILLED)), "filled", "no height in either source: the ground "
                  "runs straight on from one to the other"))
    if co.share(HOLE):
        f.append(("gaps in the land heights", _percent(co.share(HOLE)), "filled", "buildings and inland water have none: "
                  "filled in from the ground round them"))
    typed = not isinstance(water, str)
    t = co.tide
    f.append(("water level", f"{co.level:+.2f} m NAP", "typed" if typed else "table",
              "typed" if typed else {"mean": "mean sea level", "low": "average low tide", "high": "average high tide"}[water]
              + f" at {t.place}{f', {t.away / 1000:.0f} km away' if t.away >= 1000 else ''} ({t.source}); not today's water"))
    if detail:
        f.append(("sea bed", f"added detail up to {detail:g} m", "guess", "made up: ripples that nobody measured"))


# ------------------------------------------------------------------------------------------------------------ the place

def make(m: M.MapData, p: Plan, land, bed, water="mean", tide: Tide | None = None, *, detail: float = 0.0,
         land_date: str = "", bed_date: str = "", cover=None, grass: bool | None = None,
         roofs=None, **more) -> RP.Place:
    """The place of ``plan``: the map's streets, houses and plants on the joined ground, as the Outdoor tab's own data. The
    joined ground is ``Place.coast``. ``more`` = what ``real_place.make`` takes besides (``rails`` …)."""
    tide = tide or tide_at(p.lat, p.lon)
    co = join(p.area, land, bed, water, tide, detail=detail, land_date=land_date, bed_date=bed_date, grid=p.to_file)
    return RP.make(m, p.lat, p.lon, p.width, p.depth, p.terrain.step, cover=cover, grass=grass, coast=co, roofs=roofs, **more)
