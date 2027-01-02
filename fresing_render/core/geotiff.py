"""Reading the free height and land-cover files of a real place (task 0802, study 0636 R3). No Blender, no network, no
new library: the standard library and NumPy. The hand-over note: ``tasks/0802/HEIGHT-API.md``.

**A plan before the bytes.** The files are "cloud" GeoTIFFs of 10 MB to many GB, of which a place needs a few hundred
kB. A ``Request`` never opens or fetches anything: it says which bytes it needs next, the caller brings them (a range
request, a file on disk), until it needs no more::

    area = Area((-500, -500, 500, 500), 1.0)            # metres round the place, a point every metre
    ask = Request(area, file_xy(ll, 4326), crs=4326)    # ll(x, y) -> (latitude, longitude): the caller's projection
    while todo := ask.needs():
        for start, length in todo:
            ask.feed(start, bring(start, length))
    heights = Heights(area)
    heights.add(ask.raster())                           # one per file: neighbours join without a seam
    ground = heights.finish()                           # z in metres, holes filled and counted
    put_on(terrain, ground)

**What is read:** TIFF and BigTIFF, both byte orders; tiles and strips; no compression, deflate, LZW, PackBits; the
three predictors; whole numbers of 8 / 16 / 32 bits and 32 / 64-bit floats, one value per point (``bands=3``: a colour
picture's first three, task 0863d); the no-data value,
SCALE / OFFSET, the smaller copies ("overviews") in the file, the position from the file's own tags. And the PNG height
tiles of the web map ("terrarium": ``web_tiles``, ``web_raster``).

**Everything else is refused** (``HeightFileError``, a plain sentence that names what is missing) – never a wrong
height. A size in a file is only believed as far as its bytes prove it: nothing is allocated from a number alone.

Units: metres; x east, y north; rows of every result run from south to north, as ``core/terrain.py``'s. Heights are above
the file's own sea level (Copernicus: EGM2008, the Netherlands: NAP) – they are not turned into one another.
"""

from __future__ import annotations

import math
import re
import struct
import zlib
from dataclasses import dataclass

import numpy as np

HEAD = 65536                    # bytes asked for first: a cloud file has its whole directory there
MORE = 4096                     # the least asked for when the directory goes on elsewhere
GAP = 16384                     # two pieces closer than this are asked for as one
MAX_LEVELS = 64                 # pictures in one file (the full one + its smaller copies)
MAX_TAGS = 1000
MAX_TAG_BYTES = 1 << 20         # of one tag that is read whole
MAX_BLOCK = 1 << 28             # bytes of one tile or strip, unpacked
MAX_UNPACK = 1 << 32            # bytes unpacked for one request
MAX_CELLS = 36_000_000          # file points held for one request
MAX_POINTS = 25_000_000         # points of an area
MAX_WEB_TILES = 1024
LOWEST, HIGHEST = -12_000.0, 9_000.0    # m: a "height" outside is a file's own mark for "nothing here", said or not
UNSAID = -9999.0                # the mark many files use without saying so
# The vertical systems a file can name (GeoTIFF key 4096), from the EPSG registry v12.029 (as PROJ 9.8.1 ships it): all
# its vertical systems with their unit and direction. 4979 = latitude, longitude and height (metres), which some write.
_METRE_SYSTEMS = (
    (3855, 3855), (3886, 3886), (3900, 3900), (4440, 4440), (4458, 4458), (4979, 4979), (5193, 5193), (5195, 5195),
    (5214, 5214), (5237, 5237), (5317, 5317), (5597, 5597), (5600, 5611), (5613, 5613), (5615, 5621), (5701, 5701),
    (5703, 5705), (5709, 5714), (5716, 5733), (5735, 5738), (5740, 5753), (5755, 5788), (5790, 5799), (5829, 5829),
    (5843, 5843), (5868, 5872), (5874, 5874), (5941, 5941), (6178, 6187), (6638, 6644), (6647, 6647), (6693, 6695),
    (6916, 6916), (7446, 7447), (7651, 7652), (7699, 7700), (7707, 7707), (7832, 7832), (7837, 7837), (7839, 7839),
    (7841, 7841), (7888, 7890), (7962, 7962), (7968, 7968), (7979, 7979), (8089, 8089), (8266, 8267), (8357, 8357),
    (8434, 8434), (8675, 8675), (8690, 8691), (8841, 8841), (8881, 8881), (8904, 8904), (8911, 8911), (9130, 9130),
    (9245, 9245), (9255, 9255), (9274, 9274), (9279, 9279), (9303, 9303), (9335, 9335), (9351, 9351), (9389, 9390),
    (9392, 9402), (9451, 9451), (9458, 9458), (9471, 9471), (9650, 9651), (9663, 9663), (9666, 9666), (9669, 9669),
    (9675, 9675), (9681, 9681), (9721, 9722), (9923, 9923), (9927, 9927), (10190, 10190), (10352, 10354),
    (10482, 10485), (10565, 10565), (10588, 10588), (10642, 10642), (10740, 10740), (10763, 10763), (10900, 10900),
    (10918, 10918), (10999, 10999), (11157, 11157), (20000, 20000), (20034, 20036))
_FEET_SYSTEMS = frozenset((5614, 5702, 5754, 6130, 6131, 6132, 6358, 6359, 6360, 8050, 8051, 8052, 8053, 8228, 8897,
                           10919))
_DEPTH_SYSTEMS = frozenset((5336, 5612, 5706, 5715, 5734, 5739, 5789, 5831, 5861, 5862, 5863, 5864, 5865, 5866, 5867,
                            5873, 6357, 7976, 8358, 8378, 9287, 9288, 9672, 10150, 10151, 10349, 10364, 10370, 10371,
                            10372, 10373, 10374, 10375, 10376, 10377, 10378, 10379, 10547, 10548, 10549, 10550, 10551,
                            10552, 10649, 10650, 10678))       # metres, counted downwards

R_WEB = 6378137.0               # m, the web map's round earth
WEB_ZOOM = 15                   # the finest height tiles there are
WORLDCOVER = {10: "trees", 20: "shrubs", 30: "grass", 40: "crops", 50: "built-up", 60: "bare ground",
              70: "snow and ice", 80: "water", 90: "wetland", 95: "mangroves", 100: "moss and lichen"}

_PLACES = {4326: "latitude and longitude (WGS 84)", 3857: "the web map's metres", 28992: "the Dutch grid (RD New)",
           27700: "the British grid", 4258: "latitude and longitude (ETRS89)", 2056: "the Swiss grid",
           2154: "the French grid (Lambert-93)"}
_SAME = {7415: 28992, 4979: 4326}               # "place + height" numbers -> their place part
_PACKED = {1: "none", 5: "LZW", 8: "deflate", 32946: "deflate", 32773: "PackBits"}
_NOT_PACKED = {2: "fax", 3: "fax", 4: "fax", 6: "JPEG (old)", 7: "JPEG", 34712: "JPEG 2000", 34887: "LERC",
               34925: "LZMA", 50000: "Zstandard", 50001: "WebP", 50002: "JPEG XL"}
_TYPES = {1: (1, "u1"), 2: (1, "S1"), 3: (2, "u2"), 4: (4, "u4"), 5: (8, None), 6: (1, "i1"), 7: (1, "u1"),
          8: (2, "i2"), 9: (4, "i4"), 10: (8, None), 11: (4, "f4"), 12: (8, "f8"), 13: (4, "u4"), 16: (8, "u8"),
          17: (8, "i8"), 18: (8, "u8")}


class HeightFileError(ValueError):
    """A file or a request that is refused; the message says why in plain words."""


class HeightUnitUnknown(HeightFileError):
    """The file does not say plainly whether its heights are metres or feet: ask. A ``Request(..., metres=True)`` for
    the same file is the answer "metres"."""


class _Missing(Exception):
    """Bytes that have not been brought yet."""

    def __init__(self, ranges):
        self.ranges = ranges


# --------------------------------------------------------------------------------------------------------------------
# the area, and from its metres to a file's own numbers
# --------------------------------------------------------------------------------------------------------------------

class Area:
    """The points wanted: ``rect`` = (x0, y0, x1, y1) in metres round the place, one every ``step`` metres, the first
    at (x0, y0). ``Area.of(terrain)`` = a terrain's own points."""

    def __init__(self, rect, step: float):
        try:
            x0, y0, x1, y1 = (float(v) for v in rect)
            step = float(step)
        except (TypeError, ValueError):
            raise HeightFileError("An area is four numbers in metres and the distance between its points") from None
        if not all(math.isfinite(v) for v in (x0, y0, x1, y1, step)) or step <= 0 or x1 <= x0 or y1 <= y0:
            raise HeightFileError("An area needs a width, a depth and a distance between its points above 0")
        nx, ny = (x1 - x0) / step + 1, (y1 - y0) / step + 1
        if nx * ny > MAX_POINTS:
            raise HeightFileError(f"This area has {nx * ny / 1e6:.0f} million points; at most {MAX_POINTS // 10**6} "
                                  f"million fit. Take a smaller area or a larger distance between the points.")
        self.x0, self.y0, self.step = x0, y0, step
        self.nx, self.ny = int(math.floor(nx + 1e-6)), int(math.floor(ny + 1e-6))
        if self.nx < 2 or self.ny < 2:
            raise HeightFileError("An area needs at least two points each way")

    @classmethod
    def of(cls, terrain) -> "Area":
        a = cls(terrain.rect, terrain.step)
        a.ny, a.nx = terrain.shape
        return a

    @property
    def shape(self):
        return self.ny, self.nx

    def border(self, n: int = 65):
        """Points all round the area's edge, half a step outside it."""
        h = self.step / 2
        xs = np.linspace(self.x0 - h, self.x0 + (self.nx - 1) * self.step + h, n)
        ys = np.linspace(self.y0 - h, self.y0 + (self.ny - 1) * self.step + h, n)
        x = np.concatenate([xs, xs, np.full(n, xs[0]), np.full(n, xs[-1])])
        y = np.concatenate([np.full(n, ys[0]), np.full(n, ys[-1]), ys, ys])
        return x, y

    def middle(self):
        return self.x0 + (self.nx - 1) * self.step / 2, self.y0 + (self.ny - 1) * self.step / 2


def file_xy(ll, crs: int):
    """``ll(x, y)`` → (latitude, longitude) turned into the function a ``Request`` wants, for the world-wide files:
    4326 (Copernicus, WorldCover) or 3857 (the web map). Another ``crs`` needs its own formulas: refused."""
    if crs == 4326:
        def to_file(x, y):
            lat, lon = ll(x, y)
            return lon, lat
    elif crs == 3857:
        def to_file(x, y):
            lat, lon = ll(x, y)
            return R_WEB * np.radians(lon), R_WEB * np.arcsinh(np.tan(np.radians(lat)))
    else:
        raise HeightFileError(f"There are no formulas here for {_place_name(crs)}")
    return to_file


def _place_name(crs) -> str:
    return f"{_PLACES[crs]}, EPSG {crs}" if crs in _PLACES else f"EPSG {crs}"


def _period(crs) -> float:
    """After how much x a file's coordinates come round again (the date line), 0 = never."""
    return 360.0 if crs == 4326 else 2 * math.pi * R_WEB if crs == 3857 else 0.0


@dataclass
class _Lattice:
    """Where a picture's points lie: point (u, v) – column, row from 0, their middles – at (x, y) of the file."""
    x: float
    y: float
    dx: float
    dy: float
    width: int
    height: int
    period: float = 0.0

    def uv(self, X, Y):
        X = np.asarray(X, np.float64)
        with np.errstate(all="ignore"):                       # nonsense in a file: the callers look for it
            if self.period:                                   # beside the date line: the turn nearest this picture
                mid = self.x + self.dx * (self.width - 1) / 2
                X = X - self.period * np.round((X - mid) / self.period)
            return (X - self.x) / self.dx, (np.asarray(Y, np.float64) - self.y) / self.dy


def _ground_step(area: Area, to_file, lat: _Lattice) -> tuple[float, float]:
    """Metres on the ground between two points of a picture, along its columns and its rows, at the area's middle."""
    x, y = area.middle()
    h = area.step
    X, Y = to_file(np.array([x - h, x + h, x, x]), np.array([y, y, y - h, y + h]))
    u, v = lat.uv(X, Y)
    if not (np.isfinite(u).all() and np.isfinite(v).all()):
        raise HeightFileError("This place cannot be put on the file's grid")
    with np.errstate(all="ignore"):
        a, b, c, d = (u[1] - u[0]) / (2 * h), (u[3] - u[2]) / (2 * h), (v[1] - v[0]) / (2 * h), (v[3] - v[2]) / (2 * h)
        det = a * d - b * c
        gx, gy = float(np.hypot(d, c) / abs(det)), float(np.hypot(b, a) / abs(det))
    if not (1e-3 <= gx <= 1e7 and 1e-3 <= gy <= 1e7):                 # nan too: a file's nonsense, or a pole
        raise HeightFileError("This place cannot be put on the file's grid")
    return gx, gy


# --------------------------------------------------------------------------------------------------------------------
# the bytes brought so far
# --------------------------------------------------------------------------------------------------------------------

class _Bytes:
    def __init__(self, size=None):
        self.size = size
        self.parts: list[tuple[int, bytes]] = []        # sorted, never overlapping

    def add(self, start: int, data: bytes) -> None:
        end = start + len(data)
        keep = []
        for s, d in self.parts:                          # what is held stays; only the new parts are taken
            if s + len(d) <= start or s >= end:
                keep.append((s, d))
            elif s <= start and s + len(d) >= end:
                return
            else:
                if s < start:
                    keep.append((s, d[:start - s]))
                if s + len(d) > end:
                    keep.append((end, d[end - s:]))
        keep.append((start, data))
        self.parts = sorted(keep, key=lambda p: p[0])

    def get(self, start: int, n: int, more: int = 0) -> bytes:
        """``n`` bytes from ``start``; not here yet → ``_Missing`` (asking for at least ``more``)."""
        if n == 0:
            return b""
        end = start + n
        if self.size is not None and end > self.size:
            raise HeightFileError(f"This file is cut off or damaged: it points at byte {end:,} and has only "
                                  f"{self.size:,}")
        out, at = [], start
        for s, d in self.parts:
            if s > at:
                break
            if s + len(d) > at:
                piece = d[at - s:end - s]
                out.append(piece)
                at += len(piece)
                if at == end:
                    return out[0] if len(out) == 1 else b"".join(out)
        stop = max(end, at + more)
        if self.size is not None:
            stop = min(stop, self.size)
        raise _Missing([(at, stop - at)])


def _joined(ranges, gap: int):
    out = []
    for a, n in sorted(ranges):
        if out and a <= out[-1][1] + gap:
            out[-1][1] = max(out[-1][1], a + n)
        else:
            out.append([a, a + n])
    return [(a, b - a) for a, b in out]


# --------------------------------------------------------------------------------------------------------------------
# the file's directory
# --------------------------------------------------------------------------------------------------------------------

@dataclass
class _Tag:
    type: int
    count: int
    at: int                     # where its values are


@dataclass
class _Level:
    """One picture of the file."""
    tags: dict
    width: int
    height: int
    block_w: int
    block_h: int
    tiled: bool
    dtype: np.dtype
    packed: int
    predictor: int
    offsets: _Tag
    counts: _Tag
    layers: int = 1             # values per point

    @property
    def across(self) -> int:
        return -(-self.width // self.block_w)

    @property
    def down(self) -> int:
        return -(-self.height // self.block_h)


class Request:
    """What ONE file must give for ``area``.

    - ``to_file(x, y)``: the area's metres (arrays) → the file's own coordinates (x or longitude first).
    - ``crs``: the EPSG number(s) ``to_file`` gives; a file that says another one is refused, so a height never comes
      from a wrong place.
    - ``cover=True``: a file of kinds (land cover), not heights: the nearest point's number, never a mean.
    - ``size``: the file's length in bytes when it is known (then a cut-off file is found before anything is fetched).
    - ``bands=n``: a colour picture with at least n values per point: its first n, as they are (0 in all = nothing there).
    - ``rough=True``: heights for a view of far hills: the smaller copies are used also when the file does not mark its empty
      places (the world heights do not; they have none); what cannot be a height on earth is left empty.
    - ``held=True``: nothing more is asked for: what was not brought is left empty.

    ``needs()`` → [(start, length), …] still to bring, [] when all is there. ``feed(start, data)`` takes the whole
    answer to one of them (fewer bytes than asked = the file ends there; the whole file at 0 is fine too).
    ``raster()`` → the piece, for ``Heights.add`` / ``Cover.add``."""

    def __init__(self, area: Area, to_file, crs, *, cover: bool = False, size: int | None = None, gap: int = GAP,
                 metres: bool = False, bands: int = 0, held: bool = False, rough: bool = False):
        self.bands, self.held, self.rough = int(bands), bool(held), bool(rough)
        self.area, self.to_file, self.cover, self.gap = area, to_file, cover, max(0, int(gap))
        self.metres = bool(metres)                      # the user's answer to a HeightUnitUnknown
        self.crs = tuple(crs) if isinstance(crs, (tuple, list, set)) else (int(crs),)
        self._b = _Bytes(None if size is None else int(size))
        self._asked: dict[int, int] = {}
        self._levels = None
        self._plan = None
        self.fed = 0                                    # bytes brought so far

    # ---- the plan ----------------------------------------------------------------------------------------------------
    def needs(self) -> list[tuple[int, int]]:
        try:
            self._ready()
        except _Missing as m:
            r = _joined(m.ranges, self.gap)
            self._asked = dict(r)
            return r
        self._asked = {}
        return []

    def feed(self, start: int, data) -> None:
        data = bytes(data)
        want = self._asked.get(start)
        if want is not None and len(data) < want:                 # the file ends here
            end = start + len(data)
            self._b.size = end if self._b.size is None else min(self._b.size, end)
        self.fed += len(data)
        if data:
            self._b.add(start, data)

    def _ready(self) -> None:
        if self._levels is None:
            self._levels = self._directory()
        if self._plan is None:
            self._plan = self._choose()
        lev, _, win = self._plan
        if win is None:
            return
        c0, r0, c1, r1 = win
        rows = range(r0 // lev.block_h, (r1 - 1) // lev.block_h + 1)
        a, b = c0 // lev.block_w, (c1 - 1) // lev.block_w + 1
        # where the tiles are: only the part of the (long) list this window needs
        lists, miss = [], []
        for tag in (lev.offsets, lev.counts):
            got = {}
            for r in rows:
                try:
                    got[r] = self._numbers(tag, r * lev.across + a, b - a)
                except _Missing as m:
                    miss += m.ranges
                    if self.held:
                        got[r] = self._there(tag, r * lev.across + a, b - a)
            lists.append(got)
        if miss and not self.held:
            raise _Missing(miss)
        blocks = []
        for r in rows:
            for k in range(b - a):
                at, n = int(lists[0][r][k]), int(lists[1][r][k])
                if self.held and not (at and n):
                    continue
                if at == 0 or n == 0:
                    if at or n:
                        raise HeightFileError("This file is damaged: a tile has a place but no length")
                    continue                                       # "nothing here": left out by the writer
                if n > 2 * self._block_bytes(lev) + 65536:
                    raise HeightFileError("This file is damaged: a tile is longer packed than unpacked")
                try:
                    self._b.get(at, n)
                except _Missing as m:
                    miss += m.ranges
                    if self.held:
                        continue
                blocks.append((r, a + k, at, n))
        if miss and not self.held:
            raise _Missing(miss)
        self._blocks = blocks

    # ---- reading the directory ---------------------------------------------------------------------------------------
    def _numbers(self, tag: _Tag, first: int, n: int) -> np.ndarray:
        size, code = _TYPES[tag.type]
        if first < 0 or first + n > tag.count:
            raise HeightFileError("This file is damaged: its list of tiles is too short")
        return np.frombuffer(self._b.get(tag.at + first * size, n * size, 0), self._order + code)

    def _there(self, tag: _Tag, first: int, n: int) -> np.ndarray:
        """The part of a list that was brought, 0 (as if left out by the writer) for the rest (``held``)."""
        out = np.zeros(n, np.int64)
        for k in range(n):
            try:
                out[k] = self._numbers(tag, first + k, 1)[0]
            except _Missing:
                pass
        return out

    def _whole(self, tags: dict, number: int, kinds: str):
        """All values of a tag, None when the file has none. ``kinds``: the letters its number type may have."""
        t = tags.get(number)
        if t is None:
            return None
        size, code = _TYPES.get(t.type, (0, None))
        if code is None or code[0] not in kinds or t.count == 0:
            raise HeightFileError(f"This file is damaged: its entry {number} holds something unexpected")
        if t.count * size > MAX_TAG_BYTES:
            raise HeightFileError(f"This file is damaged or unusual: its entry {number} is {t.count * size:,} bytes")
        raw = self._b.get(t.at, t.count * size, MORE)
        return raw if code == "S1" else np.frombuffer(raw, self._order + code)

    def _one(self, tags: dict, number: int, default: int | None = None) -> int:
        v = self._whole(tags, number, "u")
        if v is None:
            if default is None:
                raise HeightFileError(f"This file is damaged or unusual: its entry {number} is missing")
            return default
        return int(v[0])

    def _directory(self) -> dict:
        b = self._b
        if b.size is not None and b.size < 16:
            raise HeightFileError("This is not a TIFF file (it is too short)")
        head = b.get(0, 16, HEAD)
        if head[:4] == b"\x89PNG":
            raise HeightFileError("This is a PNG picture, not a GeoTIFF file")
        order = {b"II": "<", b"MM": ">"}.get(head[:2])
        magic = struct.unpack(order + "H", head[2:4])[0] if order else 0
        if magic not in (42, 43):
            raise HeightFileError("This is not a TIFF file")
        self._order = order
        big = magic == 43
        if big and struct.unpack(order + "HH", head[4:8]) != (8, 0):
            raise HeightFileError("This file is a kind of BigTIFF that cannot be read")
        at = struct.unpack(order + ("Q" if big else "I"), head[8:16] if big else head[4:8])[0]
        found, seen = [], set()
        while at:
            if at in seen:
                raise HeightFileError("This file is damaged: its list of pictures goes round in a circle")
            if len(found) >= MAX_LEVELS:
                raise HeightFileError(f"This file is damaged or unusual: it holds more than {MAX_LEVELS} pictures")
            seen.add(at)
            tags, at = self._ifd(at, big)
            found.append(tags)
        if not found:
            raise HeightFileError("This file holds no picture")
        return self._pictures(found)

    def _ifd(self, at: int, big: bool):
        o, b = self._order, self._b
        n_size, e_size, v_at, room, nxt = (8, 20, 12, 8, "Q") if big else (2, 12, 8, 4, "I")
        n = struct.unpack(o + ("Q" if big else "H"), b.get(at, n_size, MORE))[0]
        if not 0 < n <= MAX_TAGS:
            raise HeightFileError("This file is damaged: its directory makes no sense")
        raw = b.get(at + n_size, n * e_size + struct.calcsize(nxt), MORE)
        tags = {}
        for k in range(n):
            e = raw[k * e_size:(k + 1) * e_size]
            number, typ = struct.unpack(o + "HH", e[:4])
            count = struct.unpack(o + nxt, e[4:v_at])[0]
            size = _TYPES.get(typ, (0, None))[0]
            place = (at + n_size + k * e_size + v_at if count * size <= room
                     else struct.unpack(o + nxt, e[v_at:v_at + room])[0])
            tags.setdefault(number, _Tag(typ, count, place))
        return tags, struct.unpack(o + nxt, raw[n * e_size:])[0]

    def _pictures(self, found: list) -> dict:
        first = found[0]
        smaller = []
        for tags in found[1:]:
            kind = self._one(tags, 254, 0)
            if kind & 4:
                raise HeightFileError("This file keeps its empty places in a separate mask, which cannot be read")
            if kind & 1:
                smaller.append(tags)
        full = self._level(first)
        where = self._position(first, full)
        out = [(full, where)]
        for tags in smaller:
            lev = self._level(tags)
            fx, fy = full.width / lev.width, full.height / lev.height
            if fx < 1.5 or lev.dtype != full.dtype or abs(fx - fy) > 0.02 * fx + 2 * fx / min(lev.width, lev.height):
                continue                                           # not a smaller copy of the first picture
            # it covers the same ground: its points are fx, fy as far apart, its corner is the same corner
            out.append((lev, _Lattice(where.x + where.dx * (fx - 1) / 2, where.y + where.dy * (fy - 1) / 2,
                                      where.dx * fx, where.dy * fy, lev.width, lev.height, where.period)))
        values = self._values(first, full)
        if values["none"] is None and not self.cover and not self.bands and not self.rough:
            # A smaller copy is a mean of points; where the file does not say which number means "nothing here", -9999 and
            # its like were averaged into the ground. Only the full picture can tell them apart.
            values["unsaid"] = len(out) > 1
            out = out[:1]
        return dict(pictures=out, **values)

    def _level(self, tags: dict) -> _Level:
        one = self._one
        w, h = one(tags, 256), one(tags, 257)
        if not (0 < w < 2 ** 31 and 0 < h < 2 ** 31):
            raise HeightFileError("This file is damaged: its picture has no sensible size")
        layers = one(tags, 277, 1)
        if self.bands:
            if layers < self.bands:
                raise HeightFileError("This is not a colour picture: it holds too few values per point")
            if layers > 1 and one(tags, 284, 1) != 1:
                raise HeightFileError("This file keeps its colours in separate pictures, which cannot be read")
        elif layers != 1:
            raise HeightFileError(f"This file holds {layers} values per point (a colour picture?); a height or "
                                  f"land-cover file holds one")
        bits, fmt = one(tags, 258, 1), one(tags, 339, 1)
        letter = {1: "u", 2: "i", 3: "f"}.get(fmt)
        if letter is None or bits not in ((32, 64) if letter == "f" else (8, 16, 32)):
            raise HeightFileError(f"This file's numbers are of a kind that cannot be read ({bits} bits, kind {fmt})")
        dtype = np.dtype(f"{self._order}{letter}{bits // 8}")
        if self.cover and dtype.newbyteorder("=") != np.uint8:
            raise HeightFileError("This is not a land-cover file: its numbers are not kinds from 0 to 255")
        packed = one(tags, 259, 1)
        if packed not in _PACKED:
            name = _NOT_PACKED.get(packed, f"way {packed}")
            raise HeightFileError(f"This file is packed with {name}, which cannot be read; deflate, LZW, PackBits and "
                                  f"unpacked files can")
        pred = one(tags, 317, 1) if packed in (5, 8, 32946) else 1
        if pred not in (1, 2, 3) or (pred == 3 and letter != "f"):
            raise HeightFileError(f"This file is packed with a predictor that cannot be read ({pred})")
        if one(tags, 266, 1) != 1 or one(tags, 274, 1) != 1:
            raise HeightFileError("This file's picture is stored turned or mirrored, which cannot be read")
        tiled = 322 in tags or 324 in tags
        if tiled:
            bw, bh = one(tags, 322), one(tags, 323)
            if not bw or not bh or bw % 16 or bh % 16:
                raise HeightFileError("This file is damaged: its tiles have no sensible size")
        else:
            bw, bh = w, min(one(tags, 278, h) or h, h)
        if layers > 64 or bw * bh * layers * (bits // 8) > MAX_BLOCK:
            raise HeightFileError(f"This file is stored in pieces of {bw:,} x {bh:,} points; that is too large to read "
                                  f"a part of it")
        lists = []
        for number in ((324, 325) if tiled else (273, 279)):
            t = tags.get(number)
            if t is None or t.type not in (3, 4, 13, 16, 18):
                raise HeightFileError("This file is damaged: it does not say where its tiles are")
            if t.count < -(-w // bw) * -(-h // bh):
                raise HeightFileError("This file is damaged: its list of tiles is too short")
            lists.append(t)
        return _Level(tags, w, h, bw, bh, tiled, dtype, packed, pred, *lists, layers)

    def _position(self, tags: dict, full: _Level) -> _Lattice:
        keys = self._whole(tags, 34735, "u")
        said = {}
        if keys is not None and len(keys) >= 4:
            for k in range(min(int(keys[3]), len(keys) // 4 - 1)):
                key, at, _, value = (int(v) for v in keys[4 + 4 * k:8 + 4 * k])
                if at == 0:
                    said[key] = value
        model = said.get(1024)
        crs = {1: said.get(3072), 2: said.get(2048)}.get(model)
        crs = _SAME.get(crs, crs)
        if crs in (None, 0, 32767):
            raise HeightFileError("This file does not say in a readable way where on earth it lies")
        if crs not in self.crs:
            raise HeightFileError(f"This file's place is given in {_place_name(crs)}; "
                                  f"{' or '.join(_place_name(c) for c in self.crs)} was expected")
        if (model == 2 and said.get(2054, 9102) != 9102) or (model == 1 and said.get(3076, 9001) != 9001):
            raise HeightFileError("This file's place is given in units that cannot be read (not degrees or metres)")
        self._vertical = (said.get(4096) or None, said.get(4099) or None)
        scale, tie, mat = (self._whole(tags, n, "f") for n in (33550, 33922, 34264))
        if scale is not None and tie is not None and len(scale) >= 2 and len(tie) >= 6:
            dx, dy = float(scale[0]), -float(scale[1])
            x, y = float(tie[3]) - float(tie[0]) * dx, float(tie[4]) - float(tie[1]) * dy
        elif mat is not None and len(mat) >= 16:
            if mat[1] or mat[4]:
                raise HeightFileError("This file's picture lies turned on the map, which cannot be read")
            dx, dy, x, y = float(mat[0]), float(mat[5]), float(mat[3]), float(mat[7])
        else:
            raise HeightFileError("This file does not say in a readable way where on earth it lies")
        if not all(math.isfinite(v) for v in (dx, dy, x, y)) or dx == 0 or dy == 0 or \
                max(abs(v) for v in (dx, dy, x, y)) > 1e9:
            raise HeightFileError("This file is damaged: its place makes no sense")
        if said.get(1025, 1) != 2:                                  # the place is the corner of the first point's square
            x, y = x + dx / 2, y + dy / 2
        return _Lattice(x, y, dx, dy, full.width, full.height, _period(crs))

    def _values(self, tags: dict, full: _Level) -> dict:
        none = None
        raw = self._whole(tags, 42113, "S")
        if raw is not None:
            text = raw.split(b"\0")[0].decode("latin-1").strip()
            if text:
                try:
                    none = float(text)
                except ValueError:
                    raise HeightFileError("This file is damaged: its mark for \"nothing here\" is not a number") \
                        from None
        scale, offset, unit = 1.0, 0.0, ""
        raw = self._whole(tags, 42112, "S")
        if raw is not None and not self.cover:
            text = raw.decode("utf-8", "replace")
            for m in re.finditer(r"<Item\b([^<>]*)>([^<]*)</Item>", text):
                role = re.search(r"\brole\s*=\s*[\"'](\w+)[\"']", m[1])
                role = role[1].lower() if role else ""
                if role in ("scale", "offset"):
                    try:
                        v = float(m[2])
                    except ValueError:
                        v = math.nan
                    if not math.isfinite(v) or (role == "scale" and v == 0):
                        raise HeightFileError("This file is damaged: the scale of its heights makes no sense")
                    scale, offset = (v, offset) if role == "scale" else (scale, v)
                elif role == "unittype":
                    unit = m[2].strip()
        if not self.cover and not self.bands:
            self._unit(unit)
        return dict(none=none, scale=scale, offset=offset)

    def _unit(self, written: str) -> None:
        """Metres, or a refusal: a unit is never guessed. A file says it by its unit (key 4099), its vertical system
        (key 4096) or its GDAL "unittype"; a file that says nothing is in metres, as height files are."""
        system, unit = self._vertical
        word = written.lower()
        says_metres = word in ("m", "metre", "meter", "metres", "meters")
        if unit not in (None, 9001):
            raise HeightFileError("This file's heights are not in metres")
        if word and not says_metres:
            raise HeightFileError(f"This file's heights are not in metres (it says \"{written[:20]}\")")
        metres_said = unit == 9001 or says_metres
        if system in _FEET_SYSTEMS:
            if not metres_said:
                raise HeightFileError(f"This file's heights are not in metres (its height system, EPSG {system}, "
                                      f"counts in feet)")
            why = f"it says metres, but its height system (EPSG {system}) counts in feet"
        elif system in _DEPTH_SYSTEMS:
            raise HeightFileError(f"This file holds depths, not heights (height system EPSG {system})")
        elif system is None or metres_said or any(a <= system <= b for a, b in _METRE_SYSTEMS):
            return
        else:
            why = f"the app does not know its height system ({system})"
        if not self.metres:
            raise HeightUnitUnknown(f"Are this file's heights in metres or in feet? It cannot be told: {why}. Look it "
                                    f"up where the file came from; only heights in metres can be read.")

    # ---- which picture, which part -----------------------------------------------------------------------------------
    def _block_bytes(self, lev: _Level) -> int:
        return lev.block_w * lev.block_h * lev.dtype.itemsize * lev.layers

    def _choose(self):
        """(picture, its lattice, window (c0, r0, c1, r1) or None when the file does not reach the area)."""
        pictures = self._levels["pictures"]
        fine = []
        for lev, lat in pictures:
            gx, gy = _ground_step(self.area, self.to_file, lat)
            if max(gx, gy) <= self.area.step * 1.01:
                fine.append((max(gx, gy), lev, lat))
        lev, lat = max(fine, key=lambda f: f[0])[1:] if fine else pictures[0]   # the coarsest that is fine enough
        u, v = lat.uv(*self.to_file(*self.area.border()))
        if not (np.isfinite(u).all() and np.isfinite(v).all()):
            raise HeightFileError("This place cannot be put on the file's grid")
        c0, c1 = max(0, math.floor(u.min()) - 1), min(lev.width, math.ceil(u.max()) + 2)
        r0, r1 = max(0, math.floor(v.min()) - 1), min(lev.height, math.ceil(v.max()) + 2)
        if c1 <= c0 or r1 <= r0:
            return lev, lat, None
        wide = (c1 - 1) // lev.block_w + 1 - c0 // lev.block_w
        high = (r1 - 1) // lev.block_h + 1 - r0 // lev.block_h
        if (c1 - c0) * (r1 - r0) > MAX_CELLS or wide * high * self._block_bytes(lev) > MAX_UNPACK:
            why = ("its smaller copies cannot be trusted, as it does not mark its empty places"
                   if self._levels.get("unsaid") else "the file holds no smaller copy that fits")
            raise HeightFileError(f"This area is {c1 - c0:,} x {r1 - r0:,} points of the file, which is too much at "
                                  f"once, and {why}. Take a smaller area.")
        return lev, lat, (c0, r0, c1, r1)

    def told(self) -> dict:
        """What was chosen, for a line on screen or a test (after ``needs()`` gave [])."""
        self._ready()
        lev, lat, win = self._plan
        return dict(width=lev.width, height=lev.height, window=win, copies=len(self._levels["pictures"]) - 1,
                    spacing=max(_ground_step(self.area, self.to_file, lat)), bytes=self.fed,
                    blocks=len(self._blocks) if win else 0)

    # ---- the bytes → numbers -----------------------------------------------------------------------------------------
    def raster(self) -> "Raster":
        try:
            self._ready()
        except _Missing:
            raise HeightFileError("Not all of this file's pieces have been brought yet") from None
        lev, lat, win = self._plan
        if win is None:
            a = np.zeros((0, 0, self.bands) if self.bands else (0, 0), np.uint8 if self.cover else np.float32)
            return Raster(a, 0, 0, lat, self.to_file, self.cover)
        c0, r0, c1, r1 = win
        none, scale, offset = (self._levels[k] for k in ("none", "scale", "offset"))
        a = np.zeros((r1 - r0, c1 - c0, self.bands), np.float32) if self.bands else \
            np.zeros((r1 - r0, c1 - c0), np.uint8) if self.cover else np.full((r1 - r0, c1 - c0), np.nan, np.float32)
        for r, c, at, n in self._blocks:
            rows = lev.block_h if lev.tiled else min(lev.block_h, lev.height - r * lev.block_h)
            block = _unpack(self._b.get(at, n), lev, rows)
            y, x = r * lev.block_h, c * lev.block_w
            ya, yb, xa, xb = max(y, r0), min(y + rows, r1), max(x, c0), min(x + lev.block_w, c1)
            part = block[ya - y:yb - y, xa - x:xb - x]
            a[ya - r0:yb - r0, xa - c0:xb - c0] = part[..., :self.bands] if self.bands else \
                _kinds(part, none) if self.cover else _metres(part, none, scale, offset)
        return Raster(a, c0, r0, lat, self.to_file, self.cover)


def _is_none(a: np.ndarray, none) -> np.ndarray:
    if none is None or not math.isfinite(none):
        return np.zeros(a.shape, bool)
    if a.dtype.kind == "f":
        with np.errstate(over="ignore"):
            return a == a.dtype.type(none)
    info = np.iinfo(a.dtype)
    return a == int(none) if none == int(none) and info.min <= none <= info.max else np.zeros(a.shape, bool)


def _metres(a: np.ndarray, none, scale: float = 1.0, offset: float = 0.0) -> np.ndarray:
    """A file's numbers as metres (float32), "nothing here" as nan."""
    empty = _is_none(a, none)
    with np.errstate(over="ignore", invalid="ignore"):
        z = a.astype(np.float64)
        if scale != 1.0 or offset != 0.0:
            z = z * scale + offset
        empty = empty | (np.abs(z - UNSAID) < 1.0) | ~((z >= LOWEST) & (z <= HIGHEST))    # nan and endless too
    z[empty] = np.nan
    return z.astype(np.float32)


def _kinds(a: np.ndarray, none) -> np.ndarray:
    a = a.astype(np.uint8)
    a[_is_none(a, none)] = 0
    return a


# --------------------------------------------------------------------------------------------------------------------
# unpacking one tile or strip
# --------------------------------------------------------------------------------------------------------------------

_TILE_BAD = "This file is damaged: one of its tiles cannot be unpacked"
_TILE_SIZE = "This file is damaged: one of its tiles has the wrong length"


def _unpack(data: bytes, lev: _Level, rows: int) -> np.ndarray:
    size = lev.dtype.itemsize
    wide = lev.block_w * lev.layers                                  # numbers in a row
    want = rows * wide * size
    most = lev.block_h * wide * size                          # a last strip may be written at full height
    if lev.packed in (8, 32946):
        d = zlib.decompressobj()
        try:
            raw = d.decompress(data, most + 1)
        except zlib.error:
            raise HeightFileError(_TILE_BAD) from None
        if len(raw) <= most and not d.eof:                            # cut off: its checksum was never reached
            raise HeightFileError(_TILE_BAD)
    elif lev.packed == 5:
        raw = _lzw(data, want)
    elif lev.packed == 32773:
        raw = _packbits(data, want)
    else:
        raw = data[:want]
    if not want <= len(raw) <= most:
        raise HeightFileError(_TILE_SIZE)
    if lev.predictor == 3:                                            # the numbers' bytes in planes, highest first
        if lev.layers > 1:
            raise HeightFileError("This colour picture is packed in a way that cannot be read")
        b = np.frombuffer(raw, np.uint8, want).reshape(rows, lev.block_w * size)
        b = np.cumsum(b, axis=1, dtype=np.uint8).reshape(rows, size, lev.block_w)
        out = np.ascontiguousarray(b.transpose(0, 2, 1)).reshape(-1).view(f">f{size}")
        return out.reshape(rows, lev.block_w).astype(f"=f{size}")
    a = np.frombuffer(raw, lev.dtype, rows * wide).reshape(rows, lev.block_w, *((lev.layers,) if lev.layers > 1 else ()))
    a = a.astype(lev.dtype.newbyteorder("="), copy=False)
    if lev.predictor == 2:
        u = np.dtype(f"=u{size}")
        a = np.cumsum(a.view(u), axis=1, dtype=u).view(a.dtype)
    return a


def _packbits(data: bytes, want: int) -> bytes:
    out, i, n = bytearray(), 0, len(data)
    while i < n and len(out) < want:
        c = data[i]
        if c < 128:
            out += data[i + 1:i + 2 + c]
            i += 2 + c
        elif c == 128:
            i += 1
        else:
            out += data[i + 1:i + 2] * (257 - c)
            i += 2
    return bytes(out)


# LZW as TIFF packs it: after each "start again" the k-th code has a fixed width, so a whole run is cut into codes at once
_RUN = 4096 - 258 + 1
_WIDTHS = np.where(np.arange(_RUN) < 254, 9, np.where(np.arange(_RUN) < 766, 10,
                                                       np.where(np.arange(_RUN) < 1790, 11, 12))).astype(np.int64)
_STARTS = np.concatenate([[0], np.cumsum(_WIDTHS)])


def _lzw(data: bytes, want: int) -> bytes:
    if len(data) < 2 or (data[0] << 1 | data[1] >> 7) != 256:
        raise HeightFileError(_TILE_BAD)
    bits = np.frombuffer(data + bytes(4), np.uint8).astype(np.uint32)
    total = len(data) * 8
    single = [bytes([k]) for k in range(256)] + [b"", b""]
    out, got, at = [], 0, 9
    while got < want:
        n = int(np.searchsorted(_STARTS, total - at, "right")) - 1    # whole codes left
        if n <= 0:
            break
        pos = at + _STARTS[:n]
        byte = pos >> 3
        word = bits[byte] << 16 | bits[byte + 1] << 8 | bits[byte + 2]
        codes = (word >> (24 - (pos & 7) - _WIDTHS[:n]).astype(np.uint32)) & ((1 << _WIDTHS[:n]) - 1).astype(np.uint32)
        ends = np.flatnonzero((codes == 256) | (codes == 257))
        k = int(ends[0]) if len(ends) else n
        if k:
            run = codes[:k].tolist()
            if run[0] > 255:
                raise HeightFileError(_TILE_BAD)
            table = single.copy()
            last = table[run[0]]
            out.append(last)
            more, put = table.append, out.append
            size = 258
            for c in run[1:]:
                if c < size:
                    s = table[c]
                    more(last + s[:1])
                elif c == size:
                    s = last + last[:1]
                    more(s)
                else:
                    raise HeightFileError(_TILE_BAD)
                size += 1
                put(s)
                last = s
            got = got + sum(map(len, out[-k:]))
        if not len(ends):
            if n == _RUN and got < want:
                raise HeightFileError(_TILE_BAD)                      # the table is full and nothing starts again
            break
        if codes[k] == 257:
            break
        at += int(_STARTS[k + 1])
    return b"".join(out)[:want]


# --------------------------------------------------------------------------------------------------------------------
# the web map's height tiles (PNG)
# --------------------------------------------------------------------------------------------------------------------

def web_tiles(area: Area, ll, zoom: int | None = None) -> list[tuple[int, int, int]]:
    """The height tiles (zoom, x, y) an area needs, each a small PNG file: the coarsest zoom whose points are not further
    apart than the area's (``WEB_ZOOM`` at most), or ``zoom``."""
    to_file = file_xy(ll, 3857)
    x, y = area.middle()
    lat = float(np.asarray(ll(np.array([x]), np.array([y]))[0])[0])
    if zoom is None:
        metres = 2 * math.pi * R_WEB * math.cos(math.radians(lat)) / 256
        zoom = min(WEB_ZOOM, max(0, math.ceil(math.log2(max(metres, 1e-9) / (area.step * 1.01)))))
    if not 0 <= zoom <= WEB_ZOOM:
        raise HeightFileError(f"Height tiles go from zoom 0 to {WEB_ZOOM}")
    n = 2 ** zoom
    X, Y = to_file(*area.border())
    if not np.isfinite(Y).all() or np.abs(Y).max() >= math.pi * R_WEB:
        raise HeightFileError("The web map ends at 85 degrees north and south: there are no height tiles here")
    X0 = float(X[0])
    X = X - 2 * math.pi * R_WEB * np.round((X - X0) / (2 * math.pi * R_WEB))      # over the date line
    size = 2 * math.pi * R_WEB / n
    px = size / 256
    x0 = math.floor((X.min() - px + math.pi * R_WEB) / size)
    x1 = math.floor((X.max() + px + math.pi * R_WEB) / size)
    y0 = max(0, math.floor((math.pi * R_WEB - Y.max() - px) / size))
    y1 = min(n - 1, math.floor((math.pi * R_WEB - Y.min() + px) / size))
    x1 = min(x1, x0 + n - 1)
    if (x1 - x0 + 1) * (y1 - y0 + 1) > MAX_WEB_TILES:
        raise HeightFileError(f"This area needs {(x1 - x0 + 1) * (y1 - y0 + 1):,} height tiles; at most "
                              f"{MAX_WEB_TILES:,} are read. Take a smaller area or a larger distance between the points.")
    return [(zoom, tx % n, ty) for ty in range(y0, y1 + 1) for tx in range(x0, x1 + 1)]


def web_raster(tile, data, ll) -> "Raster":
    """One height tile (``tile`` = (zoom, x, y), ``data`` = the PNG file's bytes) for ``Heights.add``."""
    zoom, tx, ty = tile
    z = png_heights(data)
    n = len(z)
    size = 2 * math.pi * R_WEB / 2 ** zoom
    px = size / n
    lat = _Lattice(-math.pi * R_WEB + tx * size + px / 2, math.pi * R_WEB - ty * size - px / 2, px, -px, n, n,
                   _period(3857))
    return Raster(z, 0, 0, lat, file_xy(ll, 3857), False)


def png_heights(data) -> np.ndarray:
    """A "terrarium" height tile's metres (rows from the north, float32, nan = nothing here):
    red x 256 + green + blue / 256 - 32768."""
    rgb = _png(bytes(data)).astype(np.float64)
    z = rgb[..., 0] * 256.0 + rgb[..., 1] + rgb[..., 2] / 256.0 - 32768.0
    z[~((z >= LOWEST) & (z <= HIGHEST))] = np.nan
    if rgb.shape[2] == 4:
        z[rgb[..., 3] == 0] = np.nan
    return z.astype(np.float32)


def _png(data: bytes, *, indexed=False) -> np.ndarray:
    cut = "This height tile is cut off or damaged"
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise HeightFileError("This height tile is not a PNG picture")
    palette = None
    at, w, ch, body, ended = 8, 0, 0, [], False
    while at + 12 <= len(data):
        n = int.from_bytes(data[at:at + 4], "big")
        kind = data[at + 4:at + 8]
        if at + 12 + n > len(data) or zlib.crc32(data[at + 4:at + 8 + n]) != \
                int.from_bytes(data[at + 8 + n:at + 12 + n], "big"):
            raise HeightFileError(cut)
        chunk = data[at + 8:at + 8 + n]
        if not w:
            if kind != b"IHDR" or n != 13:
                raise HeightFileError(cut)
            w, h, depth, colour, _, _, laced = struct.unpack(">IIBBBBB", chunk)
            if w != h or not 0 < w <= 1024:
                raise HeightFileError(f"This is not a height tile: it is {w:,} x {h:,} points")
            direct = colour in (2, 6) and depth == 8
            mapped = indexed and colour == 3 and depth in (1, 2, 4, 8)
            if not (direct or mapped) or laced:
                raise HeightFileError("This is not a height tile: its colours are stored in another way")
            ch = {2: 3, 3: 1, 6: 4}[colour]
        elif indexed and kind == b"PLTE" and colour == 3:
            if not 0 < n <= 768 or n % 3:
                raise HeightFileError(cut)
            palette = np.frombuffer(chunk, np.uint8).reshape(-1, 3)
        elif kind == b"IDAT":
            body.append(chunk)
        elif kind == b"IEND":
            ended = True
            break
        at += 12 + n
    if not ended:
        raise HeightFileError(cut)
    line = (w * ch * depth + 7) // 8
    d = zlib.decompressobj()
    try:
        raw = d.decompress(b"".join(body), w * (line + 1) + 1)
    except zlib.error:
        raise HeightFileError(cut) from None
    if len(raw) != w * (line + 1) or not d.eof:
        raise HeightFileError(cut)
    out = np.zeros((w, line), np.uint8)
    before = np.zeros(line, np.uint8)
    for i in range(w):
        f = raw[i * (line + 1)]
        row = np.frombuffer(raw, np.uint8, line, i * (line + 1) + 1)
        if f == 0:
            before = row
        elif f == 1:
            before = np.cumsum(row.reshape(-1, ch), axis=0, dtype=np.uint8).reshape(-1)
        elif f == 2:
            before = row + before
        elif f in (3, 4):
            before = np.frombuffer((_average if f == 3 else _paeth)(row.tobytes(), before.tobytes(), ch), np.uint8)
        else:
            raise HeightFileError(cut)
        out[i] = before
    if ch == 1:
        if depth < 8:
            # Filters operate on packed bytes. Unpack most significant index first and skip row padding.
            shifts = np.arange(8 - depth, -1, -depth, dtype=np.int16).astype(np.uint8)
            out = ((out[:, :, None] >> shifts) & ((1 << depth) - 1)).reshape(w, -1)[:, :w]
        if palette is None or out.max() >= len(palette):
            raise HeightFileError(cut)
        return palette[out]
    return out.reshape(w, w, ch)


def _average(row: bytes, up: bytes, ch: int) -> bytes:
    out = bytearray(len(row))
    for c in range(ch):
        a, got = 0, []
        for x, b in zip(row[c::ch], up[c::ch]):
            a = (x + (a + b >> 1)) & 255
            got.append(a)
        out[c::ch] = bytes(got)
    return bytes(out)


def _paeth(row: bytes, up: bytes, ch: int) -> bytes:
    out = bytearray(len(row))
    for c in range(ch):
        a = d = 0                                                      # left, up-left
        got = []
        for x, b in zip(row[c::ch], up[c::ch]):
            pa, pb = b - d, a - d
            pc = pa + pb
            if pa < 0:
                pa = -pa
            if pb < 0:
                pb = -pb
            if pc < 0:
                pc = -pc
            a = (x + (a if pa <= pb and pa <= pc else b if pb <= pc else d)) & 255
            d = b
            got.append(a)
        out[c::ch] = bytes(got)
    return bytes(out)


# --------------------------------------------------------------------------------------------------------------------
# pieces → the area's own points
# --------------------------------------------------------------------------------------------------------------------

@dataclass
class Raster:
    """A piece of one file: ``a`` (rows as in the file), its first point (column ``c0``, row ``r0``) and where the whole
    picture lies. Heights: metres, nan = nothing there. Land cover: kinds, 0 = nothing there."""
    a: np.ndarray
    c0: int
    r0: int
    lattice: _Lattice
    to_file: object
    cover: bool

    def _window(self, area: Area):
        """The rows and columns of the area this piece can reach (whole blocks of 16 points), or None."""
        if not self.a.size:
            return None
        js = np.unique(np.r_[np.arange(0, area.ny, 16), area.ny - 1])
        ks = np.unique(np.r_[np.arange(0, area.nx, 16), area.nx - 1])
        X, Y = np.meshgrid(area.x0 + ks * area.step, area.y0 + js * area.step)
        u, v = self.lattice.uv(*self.to_file(X, Y))
        far = 2.0
        if len(js) > 1:
            far += max(np.abs(np.diff(u, axis=0)).max(), np.abs(np.diff(v, axis=0)).max())
        if len(ks) > 1:                                               # a jump at the date line only makes it wider
            far += max(np.abs(np.diff(u, axis=1)).max(), np.abs(np.diff(v, axis=1)).max())
        near = ((u > self.c0 - far) & (u < self.c0 + self.a.shape[1] + far)
                & (v > self.r0 - far) & (v < self.r0 + self.a.shape[0] + far))
        if not near.any():
            return None
        j, k = np.flatnonzero(near.any(axis=1)), np.flatnonzero(near.any(axis=0))
        return (int(js[max(0, j[0] - 1)]), int(js[min(len(js) - 1, j[-1] + 1)]) + 1,
                int(ks[max(0, k[0] - 1)]), int(ks[min(len(ks) - 1, k[-1] + 1)]) + 1)

    def _stripes(self, area: Area):
        """(rows, columns, x, y) of that part, at most about a million points at a time."""
        win = self._window(area)
        if win is None:
            return
        j0, j1, k0, k1 = win
        n = max(1, 1_000_000 // (k1 - k0))
        xs = area.x0 + np.arange(k0, k1) * area.step
        for j in range(j0, j1, n):
            rows = slice(j, min(j1, j + n))
            yield (rows, slice(k0, k1), *np.meshgrid(xs, area.y0 + np.arange(rows.start, rows.stop) * area.step))


class _Sum:
    COVER = False

    def __init__(self, area: Area):
        self.area = area

    def _check(self, r: Raster) -> None:
        if r.cover != self.COVER:
            raise HeightFileError("Heights and land cover cannot be put together")


class Heights(_Sum):
    """Puts the pieces of one source together on an area's points. A point between four points of the source takes their
    weighted mean – also when the four lie in different files, so tiles join without a seam. Where the source is finer
    than the area's points, a point takes the mean of its own square (no single wall or tree decides)."""

    def __init__(self, area: Area):
        super().__init__(area)
        self._z = np.zeros(area.shape, np.float64)
        self._w = np.zeros(area.shape, np.float64)

    def add(self, r: Raster) -> None:
        self._check(r)
        if not r.a.size:
            return
        area, lat = self.area, r.lattice
        known = np.isfinite(r.a)
        z = np.where(known, r.a, np.float32(0.0))
        n = max(1, min(64, math.ceil(area.step / min(_ground_step(area, r.to_file, lat)) - 0.01)))
        inside = ((np.arange(n) + 0.5) / n - 0.5) * area.step
        h, w = r.a.shape
        for rows, cols, X, Y in r._stripes(area):
            sz, sw = np.zeros(X.shape), np.zeros(X.shape)
            for oy in inside:
                for ox in inside:
                    u, v = lat.uv(*r.to_file(X + ox, Y + oy))
                    fu, fv = np.floor(u), np.floor(v)
                    pu, pv = u - fu, v - fv
                    iu, iv = fu.astype(np.int64), fv.astype(np.int64)
                    for di, wv in ((0, 1.0 - pv), (1, pv)):
                        for dk, wu in ((0, 1.0 - pu), (1, pu)):
                            row, col = iv + di, iu + dk
                            ok = (row >= 0) & (row < lat.height) & (col >= 0) & (col < lat.width) & (wu * wv > 0)
                            row, col = row - r.r0, col - r.c0
                            if (ok & ((row < 0) | (row >= h) | (col < 0) | (col >= w))).any():
                                raise HeightFileError("This piece of the file was read for another area")
                            row, col = np.where(ok, row, 0), np.where(ok, col, 0)
                            ww = wu * wv * ok * known[row, col]
                            sz += ww * z[row, col]
                            sw += ww
            self._z[rows, cols] += sz / (n * n)
            self._w[rows, cols] += sw / (n * n)

    def known(self) -> np.ndarray:
        """The heights where the files have them, nan elsewhere: for a caller that fills the holes itself (task 0873b)."""
        with np.errstate(invalid="ignore", divide="ignore"):
            return np.where(self._w < 0.5 - 1e-9, np.nan, self._z / self._w)

    def finish(self) -> "Ground":
        """The heights at every point, holes filled from the ground round them and counted."""
        empty = self._w < 0.5 - 1e-9
        count = int(empty.sum())
        if count == empty.size:
            raise HeightFileError("There are no heights here: these files have nothing for this area")
        with np.errstate(invalid="ignore", divide="ignore"):
            z = np.where(empty, np.nan, self._z / self._w)
        return Ground(self.area, _filled(z).astype(np.float32), empty, count)


@dataclass
class Ground:
    """``z`` (metres, rows from the south, no holes left), ``holes`` (True where the files had nothing and ``z`` was
    filled in) and their number."""
    area: Area
    z: np.ndarray
    holes: np.ndarray
    count: int

    @property
    def share(self) -> float:
        return self.count / self.z.size

    def words(self) -> str:
        """One line for the screen, "" when nothing was filled in."""
        if not self.count:
            return ""
        p = 100 * self.share
        return (f"{'Less than 1' if p < 1 else f'{p:.0f}'} % of this ground had no heights (water, mostly): filled in "
                f"from the ground round it.")

    def at(self, x: float, y: float) -> float:
        """The height at the point nearest (x, y)."""
        a = self.area
        k, j = round((x - a.x0) / a.step), round((y - a.y0) / a.step)
        return float(self.z[min(max(j, 0), a.ny - 1), min(max(k, 0), a.nx - 1)])


class Cover(_Sum):
    """Puts the pieces of a land-cover source together: each point takes the kind of the nearest point of the source."""
    COVER = True

    def __init__(self, area: Area):
        super().__init__(area)
        self.kinds = np.zeros(area.shape, np.uint8)

    def add(self, r: Raster) -> None:
        self._check(r)
        for rows, cols, X, Y in r._stripes(self.area):
            u, v = r.lattice.uv(*r.to_file(X, Y))
            col, row = np.floor(u + 0.5).astype(np.int64) - r.c0, np.floor(v + 0.5).astype(np.int64) - r.r0
            ok = (row >= 0) & (row < r.a.shape[0]) & (col >= 0) & (col < r.a.shape[1])
            got = np.where(ok, r.a[np.where(ok, row, 0), np.where(ok, col, 0)], 0)
            part = self.kinds[rows, cols]
            self.kinds[rows, cols] = np.where(part == 0, got, part)

    def finish(self) -> tuple[np.ndarray, int]:
        """(kinds, how many points have none = 0). They are not filled in: 0 means "not known"."""
        return self.kinds, int((self.kinds == 0).sum())


def _filled(z: np.ndarray) -> np.ndarray:
    """Every nan filled from the ground round it: means of ever larger squares, then smoothed inside the hole."""
    hole = np.isnan(z)
    if not hole.any():
        return z
    if hole.all():
        return np.zeros_like(z)
    ny, nx = z.shape
    p = np.pad(z, ((0, ny & 1), (0, nx & 1)), constant_values=np.nan)
    ok = ~np.isnan(p)
    q = np.where(ok, p, 0.0)
    four = lambda a: a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]  # noqa: E731
    n = four(ok.astype(np.float64))
    with np.errstate(invalid="ignore", divide="ignore"):
        small = _filled(np.where(n > 0, four(q) / n, np.nan))
    # the smaller picture back at full size, between its points
    e = np.pad(small, 1, mode="edge")
    j, k = np.arange(ny), np.arange(nx)
    ja, ka = (j + 1) // 2, (k + 1) // 2
    fj = np.where(j & 1, 0.25, 0.75)[:, None]
    fk = np.where(k & 1, 0.25, 0.75)[None, :]
    big = ((e[ja][:, ka] * (1 - fk) + e[ja][:, ka + 1] * fk) * (1 - fj)
           + (e[ja + 1][:, ka] * (1 - fk) + e[ja + 1][:, ka + 1] * fk) * fj)
    out = np.where(hole, big, z)
    j, k = np.nonzero(hole)
    up, dn, le, ri = np.maximum(j - 1, 0), np.minimum(j + 1, ny - 1), np.maximum(k - 1, 0), np.minimum(k + 1, nx - 1)
    for _ in range(8):
        out[j, k] = (out[up, k] + out[dn, k] + out[j, le] + out[j, ri]) / 4.0
    return out


def put_on(terrain, ground: Ground, zero: float | None = None) -> float:
    """The heights as the terrain's own ground (``base``), ``zero`` metres above sea level at z = 0 (default: the ground
    at the terrain's (0, 0), where the machine stands). Returns ``zero``. The paint and the stamps stay."""
    a = ground.area
    if ground.z.shape != terrain.shape or a.step != terrain.step or (a.x0, a.y0) != tuple(terrain.origin):
        raise HeightFileError("These heights were read for another terrain")
    if zero is None:
        zero = ground.at(0.0, 0.0)
    terrain.base[:] = ground.z.astype(np.float64) - zero
    terrain.refresh_all()
    return float(zero)


def read_file(path, request: Request) -> Raster:
    """A ``Request`` answered from a file on disk."""
    try:
        with open(path, "rb") as fh:
            fh.seek(0, 2)
            request._b.size = fh.tell()
            while todo := request.needs():
                for start, n in todo:
                    fh.seek(start)
                    request.feed(start, fh.read(n))
    except OSError as ex:
        raise HeightFileError(f"This file cannot be opened: {ex.strerror or ex}") from None
    return request.raster()
