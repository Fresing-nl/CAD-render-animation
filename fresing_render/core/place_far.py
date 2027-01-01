"""The far land (task 0863d, study 0636 sections 2 and 4): what lies behind the square of a real place, out to the horizon –
hills, woods, fields, towns, water. **No Blender, no network.**

**What is asked** (``corners``, ``request``: ``place_store`` puts them among its own sources): the world heights every 250 m out
to ``REACH`` (3 MB at most), the land cover every 80 m and every 20 m near the square, and – only with the user's tick – a
satellite photo. The heights close to the square come from the 30 m parts that were kept for the square itself; where those end
too near its edge, a copy with a point every 120 m is asked for in place of the coarse one.

**What is made** (``work_out``): a ``Land`` in the scene's metres.

- ``ground``: rings of points round the terrain, close together at its edge and ever further apart, sewn to **every** point of
  that edge – no slit. ``lifted`` gives the points' heights: at the edge the edge's own, further out the world's; how far the two
  are mixed grows with their difference. It needs only numbers kept on the mesh, so an edge changed by hand is followed at once.
- ``woods``: the tree tops of the woods up to some 5 km as one rough surface; ``town``: the mapped outlines and the inferred streets and skyline.
- ``picture``: the colour of the ground, one picture laid round the square (left to right = once round, bottom to top = from the edge
  out), so it is fine near and coarse far; its fourth channel says where water is.
- The earth's curve is in the heights. Where the scene has a sea, land stays above it and the sea's bed lies under it.

Everything that cannot be made raises ``FarError``: one plain sentence.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

import numpy as np

from . import geotiff, place_seams

REACH = 30_000.0            # m from the picked point: how far the land goes
NEAR = 5_000.0              # m beyond the square: finer land cover, finer heights where they are there
COARSE, FINER = 256.0, 128.0        # m between two heights: every file's; the square's own file where that is needed
FINE = 32.0                         # … in the parts kept for the square
HEIGHTS_MOST = 3_000_000    # bytes of far heights
MB = {"far_heights": 1.8, "far_cover": 0.7, "photo": 18.0}      # what they come to, about (measured: the report)
TRIANGLES = 150_000         # all of it together, at most

RAYS, RINGS = 384, 108
FIRST = 300.0               # m: the rings' distances grow from this scale (the first is some 13 m out)
WALLS_ALL = 3_200             # edge points: up to so many the walls under water stand ready all round (a river may come later)
RIM = 2_600.0               # m: the last ring stands up this much, inside the haze: no gap under the horizon from high up
EARTH = 6_371_000.0
FLAT = 1_000.0              # m: no curve this near
WOOD_REACH = 5_000.0        # m beyond the square: tree tops as a surface of their own
TREE = 15.0                 # m: how high they are
SEA_FREE, SEA_UNDER = 0.6, 4.0      # m: land over, bed under the scene's sea
WIDE, HIGH = 2048, 1024     # the picture
BINS = 2048                 # the edge's differences, once round

TREES, SHRUBS, GRASS, CROPS, TOWN, BARE, SNOW, WATER, WET, MANGROVE, MOSS = 10, 20, 30, 40, 50, 60, 70, 80, 90, 95, 100
# linear colours; two each, mixed by patches (the app's own grounds near the machine: ``ground_looks``)
COLOURS = {TREES: ((0.020, 0.036, 0.011), (0.040, 0.062, 0.020)), SHRUBS: ((0.070, 0.085, 0.034), (0.105, 0.110, 0.050)),
           GRASS: ((0.098, 0.148, 0.030), (0.142, 0.182, 0.042)), TOWN: ((0.115, 0.112, 0.100), (0.235, 0.215, 0.195)),
           BARE: ((0.200, 0.175, 0.135), (0.310, 0.270, 0.205)), SNOW: ((0.780, 0.810, 0.850), (0.840, 0.860, 0.890)),
           WATER: ((0.010, 0.020, 0.024), (0.014, 0.026, 0.028)), WET: ((0.070, 0.085, 0.036), (0.110, 0.105, 0.055)),
           MANGROVE: ((0.024, 0.044, 0.016), (0.040, 0.062, 0.022)), MOSS: ((0.100, 0.105, 0.060), (0.140, 0.135, 0.085))}
FIELDS = np.array([(0.108, 0.158, 0.030), (0.066, 0.112, 0.022), (0.215, 0.178, 0.072), (0.142, 0.170, 0.042),
                   (0.098, 0.070, 0.046), (0.088, 0.138, 0.026), (0.178, 0.168, 0.062)], np.float32)
SAND = (0.36, 0.265, 0.155)                         # bare ground just above the sea
ROCK = ((0.120, 0.112, 0.100), (0.205, 0.190, 0.165))
PHOTO_GAIN = 1.15           # the photo's numbers are how much light the ground gives back, at noon in clear air


class FarError(ValueError):
    """The far land cannot be made; the message says why in plain words."""


class DamagedError(FarError):
    """A kept file that cannot be read: ``key`` = whose. It has to be asked for again."""

    def __init__(self, text: str, key: str = "far_heights"):
        super().__init__(text)
        self.key = key


class Stopped(Exception):
    """The user stopped it."""


# ------------------------------------------------------------------------------------------------------ what is asked

def corners(sq, size: int) -> list:
    """The south-west corners (lat, lon) of the ``size`` x ``size`` degree files the far land's circle touches."""
    r = np.concatenate([np.arange(0.0, REACH, 2_000.0), [REACH + 300.0]])
    a = np.linspace(0.0, 2 * math.pi, 96, endpoint=False)
    lat, lon = sq.ll((r[:, None] * np.cos(a)).ravel(), (r[:, None] * np.sin(a)).ravel())
    lat, lon = np.asarray(lat), (np.asarray(lon) + 180.0) % 360.0 - 180.0
    return sorted({(int(math.floor(p / size) * size), int(math.floor(q / size) * size)) for p, q in zip(lat, lon)})


def _box(sq, beyond: float | None = None) -> tuple:
    """The whole circle's square, or the picked square and ``beyond`` metres round it."""
    if beyond is None:
        r = REACH + 1_500.0
        return -r, -r, r, r
    x0, y0, x1, y1 = _rect(sq)
    return max(x0 - beyond, -REACH), max(y0 - beyond, -REACH), min(x1 + beyond, REACH), min(y1 + beyond, REACH)


def _rect(sq) -> tuple:
    from . import real_place
    return real_place.rect_of(sq.width, sq.depth)


def _columns(lat: float) -> int:
    """Points of a degree along a parallel in the world heights' files: fewer towards the poles."""
    a = abs(lat)
    return 3600 if a < 50 else 2400 if a < 60 else 1800 if a < 70 else 1200 if a < 80 else 720 if a < 85 else 360


def _blocks(sq, box) -> set:
    """Which pieces of 1024 x 1024 points of the world heights' full files a box touches."""
    x, y = (g.ravel() for g in np.meshgrid(np.linspace(box[0], box[2], 25), np.linspace(box[1], box[3], 25)))
    lat, lon = sq.ll(x, y)
    out = set()
    for p, q in zip(np.asarray(lat), (np.asarray(lon) + 180.0) % 360.0 - 180.0):
        a, b = math.floor(p), math.floor(q)
        out.add((a, b, int((a + 1 - p) * 3600) // 1024, int((q - b) * _columns(max(abs(a), abs(a + 1)) - 1e-6)) // 1024))
    return out


def finer_file(sq):
    """The corner of the one file that is asked for a height every 120 m: the square's, when the 30 m parts kept for the
    square end within 2 km of its edge – and only where that stays within ``HEIGHTS_MOST``. None = none."""
    if len(corners(sq, 1)) > 2 or _blocks(sq, _box(sq, 2_000.0)) <= _blocks(sq, _box(sq, 100.0)):
        return None
    return int(math.floor(sq.lat)), int(math.floor(sq.lon))


class Asks:
    """Several pictures of one file – a coarse one of the whole circle, a fine one of its middle – asked for together, as
    one ``geotiff.Request``. ``raster()`` = the pieces, the coarse one first."""

    def __init__(self, asks):
        self.asks = list(asks)

    @property
    def held(self) -> bool:
        return any(a.held for a in self.asks)

    def needs(self) -> list:
        return geotiff._joined([r for a in self.asks for r in a.needs()], geotiff.GAP)

    def feed(self, start: int, data) -> None:
        for a in self.asks:
            a.feed(start, data)

    def raster(self) -> list:
        return [a.raster() for a in self.asks]


def request(sq, key: str, corner=None, size: int | None = None) -> Asks:
    """What the file at ``corner`` must give of ``key`` ("far_heights", "far_cover", "photo")."""
    def ask(box, step, **how):
        return geotiff.Request(geotiff.Area(box, step), geotiff.file_xy(sq.ll, 4326), 4326, size=size, **how)
    if key == "far_heights":
        return Asks([ask(_box(sq), FINER if corner is not None and tuple(corner) == finer_file(sq) else COARSE,
                         rough=True)])
    if key == "far_cover":
        return Asks([ask(_box(sq), 80.0, cover=True), ask(_box(sq, NEAR), 20.0, cover=True)])
    return Asks([ask(_box(sq), 160.0, bands=3), ask(_box(sq, NEAR), 40.0, bands=3)])


# ----------------------------------------------------------------------------------------------- what was kept, at any point

def _smooth(a, b, v):
    t = np.clip((np.asarray(v, np.float32) - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _blur(a: np.ndarray, n: int) -> np.ndarray:
    """The mean over (2 n + 1) x (2 n + 1) points, the outermost ones repeated."""
    for axis in (0, 1):
        p = np.moveaxis(np.pad(a, [(n + 1, n) if k == axis else (0, 0) for k in (0, 1)], mode="edge"), axis, 0)
        c = np.cumsum(p, axis=0, dtype=np.float64)
        a = np.moveaxis((c[2 * n + 1:] - c[:-2 * n - 1]) / (2 * n + 1), 0, axis)
    return a.astype(np.float32)


def _cubic(grid: np.ndarray, area, x, y) -> np.ndarray:
    """A grid at any points, round between its own (straight lines would show the far hills as flat facets)."""
    u, v = (np.asarray(x) - area.x0) / area.step, (np.asarray(y) - area.y0) / area.step
    iu, iv = np.floor(u).astype(np.int64), np.floor(v).astype(np.int64)
    fu, fv = (u - iu).astype(np.float32), (v - iv).astype(np.float32)

    def w(t):
        return (((-0.5 * t + 1.0) * t - 0.5) * t, (1.5 * t - 2.5) * t * t + 1.0, ((-1.5 * t + 2.0) * t + 0.5) * t,
                (0.5 * t - 0.5) * t * t)
    out = np.zeros(u.shape, np.float32)
    ny, nx = grid.shape
    for a, wv in zip(range(-1, 3), w(fv)):
        row = np.clip(iv + a, 0, ny - 1)
        for b, wu in zip(range(-1, 3), w(fu)):
            out += grid[row, np.clip(iu + b, 0, nx - 1)] * wv * wu
    return out


def _linear(grid: np.ndarray, area, x, y) -> np.ndarray:
    u = np.clip((np.asarray(x) - area.x0) / area.step, 0, grid.shape[1] - 1.001)
    v = np.clip((np.asarray(y) - area.y0) / area.step, 0, grid.shape[0] - 1.001)
    iu, iv = u.astype(np.int64), v.astype(np.int64)
    fu, fv = u - iu, v - iv
    return ((grid[iv, iu] * (1 - fu) + grid[iv, iu + 1] * fu) * (1 - fv)
            + (grid[iv + 1, iu] * (1 - fu) + grid[iv + 1, iu + 1] * fu) * fv).astype(np.float32)


def _inside(area, x, y, by: float = 0.0):
    return ((x >= area.x0 + by) & (y >= area.y0 + by) & (x <= area.x0 + (area.nx - 1) * area.step - by)
            & (y <= area.y0 + (area.ny - 1) * area.step - by))


_NAME = re.compile(r"-([NS])(\d\d)([EW])(\d\d\d)")


class Source:
    """What was kept, at any point: ``height`` (metres above the world's sea), ``kind`` (the land cover's numbers, 0 =
    unknown), ``colour`` (the photo). ``kept`` = a ``place_store.Kept``."""

    def __init__(self, kept, photo: bool = False, stop=None):
        self.square, self.stop = kept.square, stop or (lambda: False)
        self.far = kept.far
        self.map = kept.map
        if self.map is None and kept.folder:
            # far_of leaves the near map unopened. Read only the already authorised local copy.
            from . import mapdata, place_store
            data = place_store.files(kept.folder)
            files = [data["bytes"][f["name"]] for s in data["sources"] if s["key"] == "map" for f in s["files"]]
            if files:
                try:
                    self.map = mapdata.read(files)
                except mapdata.MapError:
                    pass  # a damaged optional map must not cost the far land

        if "far_heights" not in self.far:
            raise FarError("The heights of the far land are not there yet: get them first")
        self._heights()
        self._check()
        self._cover()
        self._check()
        self.photo_used = False
        self.photo = self._photo() if photo and self.far.get("photo", (None, None))[1] else None
        self._check()

    def _check(self) -> None:
        if self.stop():
            raise Stopped

    def _files(self, key: str, make) -> list:
        from .place_store import Pieces, PlaceStoreError
        about, files = self.far.get(key, ({"files": []}, {}))
        out = []
        for f in about["files"]:
            whole = int(f.get("whole") or 0)
            m = _NAME.search(f["name"])
            corner = (int(m[2]) * (1 if m[1] == "N" else -1), int(m[4]) * (1 if m[3] == "E" else -1)) if m else None
            try:
                out.append(Pieces.from_bytes(files[f["name"]], whole).answer(make(about, corner, whole or None)))
            except (geotiff.HeightFileError, PlaceStoreError, KeyError) as ex:
                raise DamagedError(f"What was kept of the far land cannot be read ({str(ex).rstrip('.')}): get it again", key) from None
            self._check()
        return out

    # ---- heights
    def _heights(self) -> None:
        sq, reach = self.square, REACH + 3 * COARSE
        self.coarse = geotiff.Area((-reach, -reach, reach, reach), COARSE)
        self.finer = geotiff.Area(_box(sq, NEAR), FINER)
        rough, finer = geotiff.Heights(self.coarse), None
        first = finer_file(sq)
        for corner, (r,) in zip(self._corners("far_heights"), self._files("far_heights", lambda _a, c, n: request(sq, "far_heights", c, n))):
            r.a[~((r.a > -500.0) & (r.a < 9_000.0))] = np.nan        # (no height on earth: an empty place)
            rough.add(r)
            if corner == first:
                finer = geotiff.Heights(self.finer)
                finer.add(r)
        z, empty = rough.known(), self.far["far_heights"][0].get("empty") or ()
        if empty:                                # no file there: open sea
            x, y = np.meshgrid(self.coarse.x0 + np.arange(self.coarse.nx) * COARSE, self.coarse.y0 + np.arange(self.coarse.ny) * COARSE)
            lat, lon = sq.ll(x, y)
            lon = (lon + 180.0) % 360.0 - 180.0
            for a, b in empty:
                z = np.where((np.floor(lat) == a) & (np.floor(lon) == b), np.float32(0.0), z)
        if np.isnan(z).all():
            z = np.zeros(z.shape)
        self.z = geotiff._filled(z).astype(np.float32)
        self.z_finer = self._with_weight(finer.known(), 6) if finer is not None else None
        # the 30 m parts kept for the square: as far as they reach
        self.fine = geotiff.Area(_box(sq, NEAR), FINE)
        fine, any_ = geotiff.Heights(self.fine), False
        about = self.far.get("heights", ({}, {}))[0]
        if about:
            crs = int(about.get("crs") or 4326)
            try:
                for (r,) in self._files("heights", lambda a, _c, n: Asks([geotiff.Request(
                        self.fine, geotiff.file_xy(sq.ll, crs), crs, size=n, held=True, metres=bool(a.get("metres")))])):
                    fine.add(r)
                    any_ = True
            except (FarError, geotiff.HeightFileError):      # (a user's own file: the coarse ones do)
                any_ = False
        known = fine.known() if any_ else None
        self.z_fine = self._with_weight(known, 14) if known is not None and np.isfinite(known).any() else None

    def _corners(self, key: str) -> list:
        out = []
        for f in self.far[key][0]["files"]:
            m = _NAME.search(f["name"])
            out.append((int(m[2]) * (1 if m[1] == "N" else -1), int(m[4]) * (1 if m[3] == "E" else -1)) if m else None)
        return out

    @staticmethod
    def _with_weight(z: np.ndarray, n: int) -> tuple:
        """(heights without holes, how much they count: 1 well inside what is known, 0 at its border)."""
        ok = np.isfinite(z)
        w = np.clip(2.0 * _blur(ok.astype(np.float32), n) - 1.0, 0.0, 1.0)
        return np.where(ok, z, 0.0).astype(np.float32), w * ok

    def height(self, x, y) -> np.ndarray:
        x, y = np.asarray(x, np.float64), np.asarray(y, np.float64)
        z = _cubic(self.z, self.coarse, x, y)
        for got, area, how in ((self.z_finer, self.finer, _cubic), (self.z_fine, self.fine, _linear)):
            if got is None:
                continue
            at = _inside(area, x, y, 2 * area.step)
            if at.any():
                xi, yi = x[at], y[at]
                edge = np.minimum(np.minimum(xi - area.x0, area.x0 + (area.nx - 1) * area.step - xi),
                                  np.minimum(yi - area.y0, area.y0 + (area.ny - 1) * area.step - yi))
                w = _linear(got[1], area, xi, yi) * _smooth(0.0, 1_000.0, edge)
                w = np.where(w > 0, w, 0.0)
                z[at] = z[at] * (1.0 - w) + how(got[0], area, xi, yi) * w
        return z

    # ---- land cover
    def _cover(self) -> None:
        sq = self.square
        self.kinds = []                          # [(area, kinds)], the finest first
        far, near = geotiff.Area(_box(sq), 80.0), geotiff.Area(_box(sq, NEAR), 20.0)
        a, b = geotiff.Cover(far), geotiff.Cover(near)
        for r, q in self._files("far_cover", lambda _a, c, n: request(sq, "far_cover", c, n)):
            a.add(r)
            b.add(q)
        if self.far.get("far_cover"):
            self.kinds = [(near, b.kinds), (far, a.kinds)]
        self.trees = [(area, _blur((k == TREES).astype(np.float32), 1)) for area, k in self.kinds]

    def kind(self, x, y) -> np.ndarray:
        out = np.zeros(np.shape(x), np.uint8)
        for area, k in self.kinds:
            u, v = np.rint((x - area.x0) / area.step).astype(np.int64), np.rint((y - area.y0) / area.step).astype(np.int64)
            ok = (out == 0) & (u >= 0) & (v >= 0) & (u < area.nx) & (v < area.ny)
            out[ok] = k[v[ok], u[ok]]
        return out

    def wood(self, x, y) -> np.ndarray:
        """How much of the ground round a point is trees, 0 … 1."""
        out, done = np.zeros(np.shape(x), np.float32), np.zeros(np.shape(x), bool)
        for area, k in self.trees:
            ok = ~done & _inside(area, x, y)
            out[ok] = _linear(k, area, x[ok], y[ok])
            done |= ok
        return out

    # ---- the photo
    def _photo(self) -> list:
        sq = self.square
        got = self._files("photo", lambda _a, c, n: request(sq, "photo", c, n))
        return [r for k in (1, 0) for r in (g[k] for g in got) if r.a.size]        # the fine ones first

    def colour(self, x, y) -> tuple:
        """(linear colours, how much of each is known)."""
        n = len(x)
        rgb, seen = np.zeros((n, 3), np.float32), np.zeros(n, np.float32)
        to = geotiff.file_xy(self.square.ll, 4326)
        for a in range(0, n, 400_000):
            at = slice(a, a + 400_000)
            X, Y = to(x[at], y[at])
            for r in self.photo or ():
                u, v = r.lattice.uv(X, Y)
                u, v = u - r.c0, v - r.r0
                h, w = r.a.shape[:2]
                # (half a point further than its last ones: there the next file begins)
                ok = (seen[at] < 0.999) & (u >= -0.51) & (v >= -0.51) & (u <= w - 0.49) & (v <= h - 0.49)
                if not ok.any():
                    continue
                u, v = np.clip(u[ok], 0, w - 1), np.clip(v[ok], 0, h - 1)
                iu, iv = np.minimum(u.astype(np.int64), max(0, w - 2)), np.minimum(v.astype(np.int64), max(0, h - 2))
                fu, fv = (u - iu).astype(np.float32), (v - iv).astype(np.float32)
                c, m = np.zeros((len(u), 3), np.float32), np.zeros(len(u), np.float32)
                for i, wv in ((0, 1 - fv), (1, fv)):
                    for k, wu in ((0, 1 - fu), (1, fu)):
                        p = r.a[np.minimum(iv + i, h - 1), np.minimum(iu + k, w - 1)]
                        t = wv * wu * (p.min(axis=1) > 0)
                        c += p * t[:, None]
                        m += t
                idx = np.flatnonzero(ok) + a
                m = np.where(m > 0.5, m, 0.0)
                rgb[idx] = np.where((m > 0)[:, None], c / np.maximum(m, 1e-6)[:, None], rgb[idx])
                seen[idx] = np.maximum(seen[idx], (m > 0).astype(np.float32))
            if self.stop():
                raise Stopped
        rgb = rgb / 10_000.0 * PHOTO_GAIN
        grey = rgb.mean(axis=1, keepdims=True)
        return np.clip(grey + (rgb - grey) * 1.2, 0.004, 0.9), seen


class Invented(Source):
    """A made-up land for the test tour, the PC check and tests: no files, no network. Gentle hills, mountains from 8 km on, a lake to
    the west, a town to the north. ``zero`` = how high its middle lies."""

    def __init__(self, zero: float = 24.0, stop=None):
        self.zero, self.stop, self.photo, self.far = zero, stop or (lambda: False), None, {}

    def far_credits(self, photo: bool = False) -> list:
        return []

    def _lake(self, x, y):
        return ((np.asarray(x) + 3_400) / 1_900) ** 2 + ((np.asarray(y) - 1_500) / 900) ** 2 + 0.7 * (_noise(x, y, 900.0, 12) - 0.5) < 1.0

    def height(self, x, y) -> np.ndarray:
        r = np.hypot(x, y)
        h = self.zero + (90 * (_noise(x, y, 2_600.0, 13) - 0.5) + 25 * (_noise(x, y, 700.0, 14) - 0.5)) * _smooth(300, 2_500, r)
        ridge = np.maximum(1.0 - np.abs(2.4 * (_noise(x, y, 4_800.0, 15) - 0.5)) - 0.3 * _noise(x, y, 1_400.0, 16), 0.0)
        h = h + _smooth(6_000, 16_000, r) * ridge ** 1.5 * 1_500
        return np.where(self._lake(x, y), self.zero - 18.0, np.maximum(h, self.zero - 16.0)).astype(np.float32)

    def kind(self, x, y) -> np.ndarray:
        h, n = self.height(x, y) - self.zero, _noise(x, y, 1_000.0, 17)
        k = np.where(_noise(x, y, 1_700.0, 18) > 0.52, CROPS, GRASS)
        k = np.where((n > 0.62) | (h > 90) & (n > 0.3), TREES, k)
        k = np.where(np.hypot(np.asarray(x) - 300, np.asarray(y) - 1_900) < 650 + 500 * (n - 0.5), TOWN, k)
        k = np.where(h > 620, BARE, k)
        k = np.where(h > 1_000, SNOW, k)
        return np.where(self._lake(x, y), WATER, k).astype(np.uint8)

    def wood(self, x, y) -> np.ndarray:
        return (self.kind(x, y) == TREES).astype(np.float32)


# -------------------------------------------------------------------------------------------------- the terrain's edge

@dataclass(frozen=True)
class Crossing:
    """One exit, in scene metres looking outwards. See tasks/1020/EDGE-API.md."""
    id: str
    kind: str
    line: tuple
    width: float
    z: float
    surface: str
    end: tuple | None = None
    spacing: float = 0.
    phase: float = 0.
    crossfall: float = 0.
    wet: tuple | None = None
    source: str = "map"
    confidence: str = "map"


def _outside(p, rect):
    """Split at every crossing (including segments with both ends outside). Return
    each outside part and its chainage in the original line for the marking phase."""
    x0, y0, x1, y1 = rect
    if len(p) < 2:
        return
    if np.all((p[:, 0] > x0) & (p[:, 0] < x1) & (p[:, 1] > y0) & (p[:, 1] < y1)):
        return
    run, chain, start = [], 0., 0.
    for a, b in zip(p, p[1:]):
        dx, dy = b - a
        length = math.hypot(dx, dy)
        if length < 1e-6:
            continue
        lo, hi = 0., 1.
        for v, dv, left, right in ((a[0], dx, x0, x1), (a[1], dy, y0, y1)):
            if abs(dv) < 1e-9:
                if not left < v < right:
                    hi = 0.
            else:
                u, w = (left - v) / dv, (right - v) / dv
                lo, hi = max(lo, min(u, w)), min(hi, max(u, w))
        if hi > lo:
            if lo * length > 1e-5:
                if not run:
                    run, start = [a], chain
                run.append(a + lo * (b - a))
            if run:
                yield np.array(run), start, chain + lo * length
                run = []
            if (1 - hi) * length > 1e-5:
                run, start = [a + hi * (b - a), b], chain + hi * length
        else:
            if not run:
                run, start = [a], chain
            run.append(b)
        chain += length
    if run:
        yield np.array(run), start, chain


def _properties(th):
    from . import real_roads, real_water
    if real_roads.is_tunnel(th.tags):
        return
    if th.kind == "road":
        way = real_roads.way_of(th, None, [], False)
        return "road", way.width, way.slot, 12. if way.width >= 5 else 0.
    if th.kind == "rail":
        return "rail", 4., "ballast", 0.6
    if th.kind == "river":
        width = real_water._width(th, real_water.row_of(th.what), None)[0]
        return "water", width, "water", 0.
    if th.kind == "trees":
        return "trees", 8., "trees", 9.
    if th.kind == "land" and th.what in ("farmland", "farmyard", "meadow", "orchard", "vineyard", "grass"):
        return "field", 2., th.what, 0.


def _project(source):
    from . import geo, real_place
    m = getattr(source, "map", None)
    if not m:
        return []
    loc = geo.Local(source.square.lat, source.square.lon)
    xy = real_place._xy_all(m, loc)
    return [(th, xy[id(th)]) for th in m.things]


def _water_exits(th, rings, border, incomplete):
    """Where the map supplies banks instead of a line, pair bank intersections.
    The area itself remains authoritative for painting the water and its islands."""
    x0, y0, x1, y1 = border.rect
    for side, (axis, fixed, sign, lo, hi) in enumerate(((1, y0, -1, x0, x1), (0, x1, 1, y0, y1),
                                                        (1, y1, 1, x0, x1), (0, x0, -1, y0, y1))):
        cuts = []
        for p in rings:
            a = p[:, axis] - fixed
            b = np.roll(a, -1)
            across = (a > 0) != (b > 0)
            q = p[:, 1-axis]
            cuts.extend((q[across] + (np.roll(q, -1)-q)[across] * a[across]/(a-b)[across]).tolist())
        cuts.sort()
        for i, (a, b) in enumerate(zip(cuts[::2], cuts[1::2])):
            a, b = max(a, lo), min(b, hi)
            if b - a < .3:
                continue
            p = np.array([fixed, fixed], float)
            p[1-axis] = .5 * (a+b)
            # Find the first real bank on that normal, never extrapolate a basin.
            ends = []
            for ring in rings:
                u, v = ring - p, np.roll(ring, -1, axis=0) - p
                cross = (u[:, 1-axis] > 0) != (v[:, 1-axis] > 0)
                u, v = u[cross], v[cross]
                f = u[:, 1-axis]/(u-v)[:, 1-axis]
                ends.extend((sign * (u[:, axis]+f*(v-u)[:, axis])).tolist())
            length = min((e for e in ends if e > .01), default=0.)
            if length < .3:
                continue
            q = p.copy()
            q[axis] += sign * length
            k = np.argmin(np.sum((border.xy - p)**2, axis=1))
            z = border.water[k] if border.water is not None and np.isfinite(border.water[k]) else border.z[k]
            yield Crossing(f"water:{th.id}:{side}:{i}", "water", (tuple(p), tuple(q)), b-a, float(z),
                           "water", None if th.open or incomplete else tuple(q), wet=((a-b)/2, (b-a)/2), source="banks")


def crossings(source, border, projected=None) -> tuple:
    """An explicit hand-over from the joint wins, including an empty one."""
    if border.crossings is not None:
        return tuple(border.crossings)
    out = []
    x0, y0, x1, y1 = border.rect
    for index, (th, arrays) in enumerate(_project(source) if projected is None else projected):
        if index % 256 == 0:
            source._check()
        if th.kind == "water" and th.rings:
            out.extend(_water_exits(th, arrays[:len(th.rings)], border, source.map.incomplete))
            continue
        props = _properties(th)
        if not props:
            continue
        kind, width, slot, spacing = props
        for part, p in enumerate(arrays):
            if len(p) < 2:
                continue
            if part < len(th.rings):
                # Start a closed parcel inside so a line never ends at an arbitrary first vertex.
                at = (p[:, 0] > x0) & (p[:, 0] < x1) & (p[:, 1] > y0) & (p[:, 1] < y1)
                p = np.roll(p, -int(at.argmax()), axis=0)
                p = np.vstack([p, p[0]])
            for i, (q, start, stop) in enumerate(_outside(p, border.rect)):
                for sign, chain in ((1, start), (-1, stop)):
                    line = tuple(map(tuple, q[::sign]))
                    x, y = line[0]
                    if min(abs(x - x0), abs(x - x1), abs(y - y0), abs(y - y1)) > 1e-5 or not (
                            x0 - 1e-5 <= x <= x1 + 1e-5 and y0 - 1e-5 <= y <= y1 + 1e-5):
                        continue
                    k = np.argmin(np.sum((border.xy - line[0]) ** 2, axis=1))
                    wet = kind == "water"
                    z = border.water[k] if wet and border.water is not None and np.isfinite(border.water[k]) else border.z[k]
                    cut = source.map.incomplete or "#" in th.id or (part >= len(th.rings) and th.is_area)
                    end = None if cut else line[-1]
                    out.append(Crossing(f"{kind}:{th.id}:{part}:{i}:{sign}", kind, line, width, float(z), slot, end,
                                        spacing, (-sign * chain) % spacing if spacing else 0.,
                                        wet=(-width / 2, width / 2) if wet else None))
    return tuple(out)


@dataclass
class Border:
    """The terrain's edge, every point of it once round (from its south-west corner, counter-clockwise): ``xy``, ``z``,
    ``colour`` (linear) – and its ``rect``."""
    rect: tuple
    xy: np.ndarray
    z: np.ndarray
    colour: np.ndarray
    water: np.ndarray | None = None              # the z of a river or pond that reaches the edge there, else nan

    crossings: tuple | None = None
    rise: np.ndarray | None = None           # rise across the first strip, from the last cell in the square

    detailed: bool = True
    focal_px: float = 1663.0     # 1920 px, 60 degrees when making a place before its camera

    @classmethod
    def of(cls, t, colours, water=None) -> "Border":
        """``t`` = the ``core/terrain.Terrain``; ``colours`` = one linear colour per slot; ``water`` = its ``core/water.Water``."""
        ny, nx = t.h.shape
        j, i = around(ny, nx)
        x0, y0, _x1, _y1 = t.rect
        w = t.shares[:, j, i].T
        c = w @ np.asarray(colours, np.float32)[:, :3] / np.maximum(w.sum(axis=1, keepdims=True), 1e-6)
        wet = np.full(len(j), np.nan, np.float32)
        for b in water.bodies if water is not None else ():
            (r0, r1), (c0, c1) = ((k.start, k.stop) for k in b.win)
            at = np.flatnonzero((j >= r0) & (j < r1) & (i >= c0) & (i < c1))
            at = at[b.wet[j[at] - r0, i[at] - c0]]
            wet[at] = np.fmax(wet[at], b.surface[j[at] - r0, i[at] - c0])
        return cls(tuple(float(v) for v in t.rect), np.stack([x0 + i * t.step, y0 + j * t.step], 1).astype(np.float64),
                   t.h[j, i].astype(np.float32), c.astype(np.float32), wet, detailed=getattr(t, "detail_far", True),
                   rise=place_seams.rise(t, j, i) if getattr(t, "detail_seams", True) else None)

    @property
    def along(self) -> np.ndarray:
        """Metres from the first point to each, along the edge."""
        x0, y0, x1, y1 = self.rect
        w, h = x1 - x0, y1 - y0
        x, y = self.xy.T
        out = np.where(y == y0, x - x0, np.where(x == x1, w + y - y0, np.where(y == y1, w + h + x1 - x, 2 * w + h + y1 - y)))
        return np.where((x == x0) & (y == y0), 0.0, out)


def around(ny: int, nx: int) -> tuple:
    """(rows, columns) of a grid's outermost points, once round from the south-west corner."""
    s, e = np.arange(nx - 1), np.arange(ny - 1)
    return (np.concatenate([np.zeros(nx - 1, int), e, np.full(nx - 1, ny - 1), ny - 1 - e]),
            np.concatenate([s, np.full(ny - 1, nx - 1), nx - 1 - s, np.zeros(ny - 1, int)]))


class Rays:
    """The way from the edge to the circle. ``u`` 0 … 1 = once round, ``t`` 0 … 1 = from the edge out (rings ever further
    apart). Half the rays are shared out along the edge, half by direction, so a long, narrow square has no gaps."""

    def __init__(self, rect, n: int = RAYS):
        x0, y0, x1, y1 = self.rect = rect
        w, h = x1 - x0, y1 - y0
        self.round = 2 * (w + h)
        turn = [0.0, w, w + h, 2 * w + h]
        a = np.unique(np.concatenate([np.linspace(0.0, self.round, 8 * n + 1), turn]))
        phi = np.unwrap(np.arctan2(*self._edge(a)[::-1]))
        share = 0.5 * a / self.round + 0.5 * (phi - phi[0]) / (2 * math.pi)
        want = np.arange(n) / n
        for c in turn:                           # a ray leaves from every corner
            k = float(np.interp(c, a, share))
            i = int(round(k * n)) % n
            want[i] = k
        self.u = np.arange(n + 1) / n
        self.a = np.append(np.interp(want, share, a), self.round)
        self.phi = np.append(np.interp(want, share, phi), phi[-1])
        self.n = n

    def _edge(self, a):
        x0, y0, x1, y1 = self.rect
        w, h = x1 - x0, y1 - y0
        k = [0.0, w, w + h, 2 * w + h, 2 * (w + h)]
        return np.interp(a, k, [x0, x1, x1, x0, x0]), np.interp(a, k, [y0, y0, y1, y1, y0])

    def u_of(self, along):
        return np.interp(along, self.a, self.u)

    @staticmethod
    def share(t):
        k = 1.0 + REACH / FIRST
        return (k ** np.asarray(t, np.float64) - 1.0) / (k - 1.0)

    def at(self, u, t) -> tuple:
        """(x, y, metres from the edge) of points."""
        bx, by = self._edge(np.interp(u, self.u, self.a))
        p = np.interp(u, self.u, self.phi)
        f = self.share(t)
        dx, dy = REACH * np.cos(p) - bx, REACH * np.sin(p) - by
        return bx + dx * f, by + dy * f, np.hypot(dx, dy) * f


# ----------------------------------------------------------------------------------------------- heights that meet the edge

def _round(a: np.ndarray, n: int) -> np.ndarray:
    """The mean over 2 n + 1 of a closed row, twice."""
    if n < 1:
        return a
    n = min(n, (len(a) - 1) // 2)
    for _ in range(2):
        c = np.cumsum(np.concatenate([[0.0], a[-n:], a, a[:n]]))
        a = (c[2 * n + 1:] - c[:-2 * n - 1]) / (2 * n + 1)
    return a


def lifted(edge_u, difference, about: float, u, d, base, low, high) -> np.ndarray:
    """The heights of points at (``u``, ``d`` metres from the edge) whose world height is ``base``: the edge's own ``difference`` (its
    height less the world's there, at ``edge_u``) laid over them, whole at the edge and gone further out. What is far takes the
    mean of a longer piece of the edge. ``low`` / ``high``: not under / over this. ``about`` = the edge's length."""
    at = np.arange(BINS) / BINS
    row = np.interp(at, np.append(edge_u, edge_u[0] + 1.0), np.append(difference, difference[0])).astype(np.float64)
    wide = 60.0 + 14.0 * _round(np.abs(row), BINS // 64)
    wide = _round(np.minimum(wide, 4_000.0), BINS // 64)
    sizes = [0, 8, 32, 128, 512]
    table = np.stack([_round(row, n) for n in sizes])
    out = np.asarray(base, np.float64).copy()
    near = np.asarray(d) < 4_000.0
    if near.any():
        uu, dd = np.asarray(u, np.float64)[near] % 1.0 * BINS, np.asarray(d, np.float64)[near]
        i = uu.astype(np.int64) % BINS
        f, k = uu - np.floor(uu), (i + 1) % BINS
        level = np.interp(np.log2(1.0 + 0.4 * dd / about * BINS), [0.0, 3.0, 5.0, 7.0, 9.0], np.arange(5.0))
        a = np.minimum(level.astype(np.int64), 3)
        g = level - a
        here = (table[a, i] * (1 - f) + table[a, k] * f) * (1 - g) + (table[a + 1, i] * (1 - f) + table[a + 1, k] * f) * g
        out[near] += here * (1.0 - _smooth(0.0, 1.0, dd / (wide[i] * (1 - f) + wide[k] * f)))
    return np.minimum(np.maximum(out, low), high).astype(np.float32)


@dataclass
class Piece:
    """One mesh: ``xy``, ``face`` (rows of 4, a triangle's last point -1), and per point what ``lifted`` needs."""
    xy: np.ndarray
    face: np.ndarray
    u: np.ndarray
    d: np.ndarray
    base: np.ndarray
    low: np.ndarray
    high: np.ndarray
    colour: np.ndarray | None = None             # per face (towns), per point (woods)
    z: np.ndarray | None = None
    flat: np.ndarray | None = None               # per face: not shaded round

    @property
    def triangles(self) -> int:
        return int(2 * len(self.face) - (self.face[:, 3] < 0).sum())


@dataclass
class Land:
    ground: Piece
    woods: Piece | None
    trees: Piece | None                          # single ones along the near woods' borders
    town: Piece | None
    picture: np.ndarray                          # rows (from the edge out) x columns (once round) x 4: sRGB colour, water; uint8
    edge: int                                    # the ground's first points are the terrain's edge, this many; then as many again,
    wall: np.ndarray                             # … which stand higher where this is True: the level of water that ends there
    u: np.ndarray                                # the ground's faces' corners in the picture (u, t)
    zero: float                                  # metres above the world's sea of z = 0
    sea: float | None
    around: float                                # the edge's length
    kinds: np.ndarray                            # per face of the ground: ``SHOWN``'s number (the plain view's colours)
    photo: bool = False                          # really seen in it (then its owners are named)
    asked: bool = False                          # … asked for
    notes: list = field(default_factory=list)
    crossings: tuple = ()
    features: tuple = ()

    @property
    def triangles(self) -> int:
        return sum(p.triangles for p in (self.ground, self.woods, self.trees, self.town) if p is not None)


SHOWN = ("land", "woods", "water", "fields", "town", "bare", "snow", "haze")        # (haze: the last ring, which stands up)
_SHOWN = {TREES: 1, MANGROVE: 1, WATER: 2, CROPS: 3, TOWN: 4, BARE: 5, SNOW: 6}


def curve(x, y) -> np.ndarray:
    """How far the earth falls away (m)."""
    r = np.maximum(np.hypot(x, y) - FLAT, 0.0)
    return r * r / (2.0 * EARTH)


def edge_heights(border: Border, wall: np.ndarray) -> np.ndarray:
    """The heights the land outside begins with: the edge's own, or the level of the water that ends there."""
    if border.water is None:
        return border.z
    return np.where(wall & (border.water > border.z), border.water, border.z).astype(np.float32)


def heights_of(land: Land, border: Border) -> None:
    """Every piece's ``z`` for an edge as it is now."""
    g, n = land.ground, land.edge
    top = edge_heights(border, land.wall)
    diff = top - g.base[n:2 * n]
    for p in (g, land.woods, land.trees, land.town):
        if p is not None:
            p.z = lifted(g.u[:n], diff, land.around, p.u, p.d, p.base, p.low, p.high)
    join_edge(g.z, g.u, border, top, g.base)


def join_edge(z, u, border, top, base):
    """Also used when a brush changes the ground. Older meshes have no third copy of the edge."""
    n = len(top)
    z[:n], z[n:2 * n] = border.z, top
    if np.array_equal(u[:n], u[2 * n:3 * n]):
        rise = border.rise if border.rise is not None else 0.0
        # A discontinuity (e.g. a 390 m cliff in one cell) has no slope to extrapolate.
        # Follow the source there instead of inventing a spike beyond the cliff.
        jump = base[2 * n:3 * n] - base[n:2 * n]
        rise = np.where(np.abs(rise) > 3 * place_seams.STRIP, 0, rise)
        rise = np.where((np.abs(jump) > 3 * place_seams.STRIP) & (np.abs(base[n:2 * n] - top) < .1), jump, rise)
        z[2 * n:3 * n] = top + np.where(top > border.z, 0.0, rise)


def edge_colours(border: Border, edge_u, u, d) -> np.ndarray:
    """The edge's own colour carried outwards, per point: linear colour and, fourth, how much it counts (gone after 130 m)."""
    out = np.zeros((len(u), 4), np.float32)
    k = max(2, int(6.0 / max(border.along[1], 0.1)))
    near = np.asarray(d) < 130.0
    mix = _smooth(place_seams.STRIP, 35.0, np.asarray(d)[near])
    at = np.append(edge_u, edge_u[0] + 1.0)
    for c in range(3):
        v = _round(border.colour[:, c].astype(np.float64), k)
        pos = np.asarray(u)[near] % 1.0
        exact = np.interp(pos, at, np.append(border.colour[:, c], border.colour[0, c]))
        out[near, c] = exact + mix * (np.interp(pos, at, np.append(v, v[0])) - exact)
    out[near, 3] = 1.0 - _smooth(5.0, 130.0, np.asarray(d)[near])
    return out


def work_out(source: Source, border: Border, sea: float | None = None, photo: bool = False, say=None, *, month: int | None = None) -> Land:
    """``sea`` = z of the scene's sea. Month (1–12) is reserved for 1037k's shared palette."""
    from . import place_far_town as town_plan
    district = town_plan.District(source, border)
    say = say or (lambda *_: None)
    rays = Rays(border.rect)
    say("ground", 0.25)
    source._check()
    # ---- the points: the edge's own, then the rings
    ub = rays.u_of(border.along)
    n = len(ub)
    # Reserve the actual perimeter before spending triangles on distant rings and roofs.
    rings = max(1, min(RINGS, (TRIANGLES - 4 * n - 14_000) // (2 * RAYS)))
    i, j = np.meshgrid(np.arange(1, rings + 1), np.arange(RAYS), indexing="ij")
    x, y, d = rays.at(j.ravel() / RAYS, i.ravel() / rings)
    # Even on a very narrow rectangle the first coarse ring must be outside the strip.
    bx, by = rays._edge(rays.a[:-1])
    shift = place_seams.STRIP * (1 - _smooth(0, 100, d))
    x += shift * np.tile(bx / np.max(bx), rings)
    y += shift * np.tile(by / np.max(by), rings)
    outer = place_seams.outer(border.xy, border.rect)
    X, Y = (np.concatenate([a, a, b, c]) for a, b, c in zip(border.xy.T, outer.T, (x, y)))
    U = np.concatenate([ub, ub, ub, j.ravel() / RAYS])
    D = np.concatenate([np.zeros(2 * n), np.full(n, place_seams.STRIP), d])
    h, kind, wood = source.height(X, Y), source.kind(X, Y), source.wood(X, Y)
    source._check()
    water = (kind == WATER) | (kind == 0)
    at_sea = water & (h < 1.0)
    side = water & ~at_sea & (h < 200.0)                    # (beside a steep shore a height is half water, half cliff)
    if side.any():
        q = np.array([(1, 0), (-1, 0), (0, 1), (0, -1), (0.7, 0.7), (-0.7, 0.7), (0.7, -0.7), (-0.7, -0.7)])
        q = np.concatenate([r * q for r in (90.0, 180.0, 270.0)])
        a, b_ = X[side], Y[side]
        at_sea[side] = np.any([(source.height(a + i, b_ + j) < 0.5) & np.isin(source.kind(a + i, b_ + j), (0, WATER)) for i, j in q], axis=0)
    zero = _zero(h[:n], border.z, at_sea[:n] | (kind[:n] == 0) & (np.abs(h[:n]) < 0.05), wood[:n], sea)
    h = h - 0.8 * TREE * _smooth(0.2, 0.9, wood) * (1.0 - _smooth(0.8 * WOOD_REACH, WOOD_REACH, D))     # (its tree tops are in the heights)
    base = h - zero - curve(X, Y)
    low, high = np.full(len(X), -1e6), np.full(len(X), 1e6)
    if sea is not None:
        low, high = _by_the_sea(X, Y, D, at_sea, sea, border.rect)
    low[:2 * n], high[:2 * n] = -1e6, 1e6
    # ---- the rim: the last ring once more, standing up in the haze
    last = np.arange(len(X) - RAYS, len(X))
    xr, yr = X[last] * 1.002, Y[last] * 1.002
    X, Y, U, D = (np.concatenate([a, b]) for a, b in ((X, xr), (Y, yr), (U, U[last]), (D, D[last] + 60.0)))
    base = np.concatenate([base, np.maximum(base[last], -500.0) + RIM])
    low, high = np.concatenate([low, np.full(RAYS, -1e6)]), np.concatenate([high, np.full(RAYS, 1e6)])
    wall = np.zeros(n, bool)
    if border.water is not None:                 # (some metres more than now: the user may widen the river)
        wall = _round(np.isfinite(border.water).astype(np.float64), 8) > 1e-6
    if n <= WALLS_ALL:                           # (where it is dry they have no height: nothing is seen of them)
        wall[:] = True
    face, corner_u, corner_t = _faces(ub, n, rings + 1, wall)
    g = Piece(np.stack([X, Y], 1), face, U.astype(np.float32), D.astype(np.float32), base.astype(np.float32),
              low.astype(np.float32), high.astype(np.float32))
    kd = np.concatenate([kind, kind[last]])
    kd = np.where((kd == 0) & np.concatenate([at_sea, at_sea[last]]), WATER, kd)
    table = np.zeros(256, np.int32)
    for k, v in _SHOWN.items():
        table[k] = v
    say("picture", 0.4)
    pic = picture(source, rays, photo, zero)
    if border.detailed:
        district.paint(pic, rays)
    source._check()
    say("woods", 0.85)
    left = TRIANGLES - g.triangles
    woods, trees = (None, None)
    if border.detailed:
        woods, trees = _woods(source, rays, zero, sea, border.rect, min(30000, int(left * 0.55)), district)
        trees = _hedges(trees, district, rays, zero, sea, min(3000, left//12))
    left -= sum(p.triangles for p in (woods, trees) if p is not None)
    source._check()
    plan = town_plan.populate(district, left) if border.detailed else town_plan.Town(district, 0)
    town = plan.piece(rays, zero, sea)
    source._check()
    shown = table[kd[face[:, 0]]]
    shown[-RAYS:] = SHOWN.index("haze")
    land = Land(g, woods, trees, town, pic, n, wall, np.stack([corner_u, corner_t], -1).astype(np.float32), float(zero), sea, float(rays.round),
                shown, bool(photo and source.photo and source.photo_used))
    land.crossings, land.features = district.crossings, tuple(plan.items)
    if any(f.confidence == "guess" for f in plan.items):
        land.notes.append("Far land: where the map has no outlines, the buildings and skyline are a guess.")
    heights_of(land, border)
    return land


def _zero(h, z, wet, wood, sea) -> float:
    """Metres above the world's sea of the scene's z = 0: what the scene's own sea says, unless the land is far off it; without one what
    the terrain's edge says where it is open land, with too little of that what there is."""
    if sea is not None:
        ok = ~wet
        if not ok.any() or abs(float(np.median(h[ok] - z[ok])) + sea) < 12.0:
            return -float(sea)
    dry = ~wet
    for ok in (dry & (wood < 0.1), dry):
        if ok.sum() >= max(20, 0.03 * len(h)):
            return float(np.median(h[ok] - 0.8 * TREE * _smooth(0.2, 0.9, wood[ok]) - z[ok]))
    return -float(sea) if sea is not None else float(np.median(h - z))


def _by_the_sea(x, y, d, at_sea, sea, rect) -> tuple:
    """(the lowest, the highest) points may lie beside the scene's own sea: that one is flat a little further than the land
    here and curves away from the camera, wherever it stands on the terrain – the land has room for both."""
    size = math.hypot(rect[2] - rect[0], rect[3] - rect[1])
    r = np.hypot(x, y)
    level = sea - curve(x, y)
    free = SEA_FREE + size * np.maximum(r - FLAT, 0.0) / EARTH
    near = np.maximum(40.0 - d, 0.0) * 0.4                       # (at the edge the terrain's own shore counts)
    return (np.where(at_sea, -1e6, level + free - near), np.where(at_sea, level - SEA_UNDER + near * 3.0, 1e6))


def _faces(ub, n: int, rings: int, wall) -> tuple:
    """(faces, their corners' u, their corners' t): the walls under water that ends at the edge, the edge sewn to the first ring,
    then ring to ring."""
    first = np.arange(RAYS) / RAYS
    a = np.flatnonzero(wall | np.roll(wall, -1))
    b = a + 1
    if n > WALLS_ALL:                            # (a long edge: two steps in one face where both are wet, the water is flat)
        two = np.isin(a, a[(a % 2 == 0) & (a + 2 <= n) & wall[a] & wall[(a + 1) % n] & wall[(a + 2) % n]])
        a, b = a[~np.isin(a, a[two] + 1)], np.where(two, a + 2, b)[~np.isin(a, a[two] + 1)]
    end = np.append(ub, 1.0)[b]
    b = b % n
    walls = np.stack([a, b, n + b, n + a], 1)
    wu = np.stack([ub[a], end, end, ub[a]], 1)
    a = np.arange(n) + n
    b = np.roll(a, -1)
    strip = np.stack([a, a + n, b + n, b], 1)
    su = np.stack([ub, ub, np.append(ub[1:], 1.0), np.append(ub[1:], 1.0)], 1)
    # the sewing: both rows walked once round, always the one that is behind
    ua, ur = np.append(ub, 1.0), np.append(first, 1.0)
    order = np.argsort(np.concatenate([ua[1:], ur[1:]]), kind="stable")
    step_a = order < len(ua) - 1
    a = np.concatenate([[0], np.cumsum(step_a)])[:-1]
    r = np.concatenate([[0], np.cumsum(~step_a)])[:-1]
    idx = np.stack([a, r, np.where(step_a, a + 1, r + 1)], 1)
    ring = np.stack([np.zeros_like(a), np.ones_like(a), np.where(step_a, 0, 1)], 1) > 0
    tri = np.where(ring, 3 * n + idx % RAYS, 2 * n + idx % n)
    uu = np.where(ring, ur[np.minimum(idx, RAYS)], ua[np.minimum(idx, n)])
    tt = np.where(ring, 1.0 / (rings - 1), 0.0)
    i, j = np.meshgrid(np.arange(rings - 1), np.arange(RAYS), indexing="ij")
    i, j = i.ravel(), j.ravel()
    k, m = (j + 1) % RAYS, 3 * n
    quad = np.stack([m + i * RAYS + j, m + (i + 1) * RAYS + j, m + (i + 1) * RAYS + k, m + i * RAYS + k], 1)
    qu = np.stack([j, j, j + 1, j + 1], 1) / RAYS
    qt = np.minimum(np.stack([i + 1, i + 2, i + 2, i + 1], 1) / (rings - 1), 1.0)
    return (np.concatenate([walls, strip, np.column_stack([tri, np.full(len(tri), -1)]), quad]),
            np.concatenate([wu, su, np.column_stack([uu, np.zeros(len(uu))]), qu]),
            np.concatenate([np.zeros_like(wu), np.zeros_like(su), np.column_stack([tt, np.zeros(len(tt))]), qt]))


# ------------------------------------------------------------------------------------------------------- the picture

_TABLE: dict = {}


def _noise(x, y, size: float, seed: int = 1) -> np.ndarray:
    """Soft patches of about ``size`` metres, 0 … 1 (the same everywhere, always)."""
    if seed not in _TABLE:
        _TABLE[seed] = np.random.default_rng(863 + seed).random((256, 256)).astype(np.float32)
    t = _TABLE[seed]
    u, v = np.asarray(x) / size, np.asarray(y) / size
    iu, iv = np.floor(u).astype(np.int64), np.floor(v).astype(np.int64)
    fu, fv = (u - iu).astype(np.float32), (v - iv).astype(np.float32)
    fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
    a, b, c, e = iv & 255, (iv + 1) & 255, iu & 255, (iu + 1) & 255
    return (t[a, c] * (1 - fu) + t[a, e] * fu) * (1 - fv) + (t[b, c] * (1 - fu) + t[b, e] * fu) * fv


def _parcels(x, y, size: float = 230.0) -> tuple:
    """(a random number per field, metres to its nearest edge): fields with straight sides, no two alike."""
    turn = _noise(x, y, 2_600.0, 7) * 1.6
    c, s = np.cos(turn), np.sin(turn)
    u, v = (x * c + y * s) / size, (y * c - x * s) / (0.62 * size)
    iu, iv = np.floor(u), np.floor(v)
    rng = np.random.default_rng(41).random((3, 128, 128)).astype(np.float32)
    best, second, who = np.full(u.shape, 9.0, np.float32), np.full(u.shape, 9.0, np.float32), np.zeros(u.shape, np.float32)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            i, j = (iv + a).astype(np.int64) & 127, (iu + b).astype(np.int64) & 127
            q = np.maximum(np.abs(iu + b + 0.2 + 0.6 * rng[0, i, j] - u), np.abs(iv + a + 0.2 + 0.6 * rng[1, i, j] - v)).astype(np.float32)
            new = q < best
            second = np.where(new, best, np.minimum(second, q))
            best, who = np.where(new, q, best), np.where(new, rng[2, i, j], who)
    return who, (second - best) * 0.5 * size


def _srgb(c: np.ndarray) -> np.ndarray:
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * np.power(np.maximum(c, 1e-6), 1 / 2.4) - 0.055)


def picture(source: Source, rays: Rays, photo: bool, zero: float = 0.0, wide: int = WIDE, high: int = HIGH) -> np.ndarray:
    """The ground's colour round the square: rows from the edge out, columns once round; sRGB and, fourth, water. uint8."""
    out = np.zeros((high, wide, 4), np.uint8)
    u = (np.arange(wide) + 0.5) / wide
    # The outer pixels cover tens of metres. Sample progressively wider
    # footprints there and interpolate between rows, keeping the near texels.
    for a in range(0, high, 96):
        end = min(a+96, high)
        stride = 1 if a < .29*high else 2 if a < .61*high else 3
        rows = np.arange(a, end, stride)
        if rows[-1] != end-1:
            rows = np.append(rows, end-1)
        t = (rows + 0.5) / high
        x, y, d = (v.ravel() for v in rays.at(*np.broadcast_arrays(u[None, :], t[:, None])))
        rgb, wet = _colours(source, x, y, d, photo)
        out[rows] = np.rint(np.column_stack([_srgb(rgb), np.clip(wet, 0, 1)]) * 255.).reshape(len(t), wide, 4)
        for k in range(1, stride):
            lo = rows[:-1][rows[:-1]+k < rows[1:]]
            hi = np.minimum(lo+stride, end-1)
            w = (k/(hi-lo))[:, None, None]
            out[lo+k] = np.rint(out[lo]*(1-w) + out[hi]*w)
        source._check()
    return out


def _colours(source: Source, x, y, d, photo: bool) -> tuple:
    n1, n2, n3 = _noise(x, y, 38.0, 1), _noise(x, y, 11.0, 2), _noise(x, y, 420.0, 3)
    # the land cover's squares with a ragged edge
    by = 16. + 44.*_smooth(3600., 5900., d + 1100.*(n3-.5))
    q, r = _noise(x, y, 26.0, 4) - 0.5, _noise(x, y, 26.0, 5) - 0.5
    kind = source.kind(x + 2 * by * q, y + 2 * by * r)
    h = source.height(x, y)
    unknown = kind == 0
    kind = np.where(unknown, np.where(h < 0.5, WATER, GRASS), kind)
    mix = np.clip(0.5 * n1 + 0.3 * n2 + 0.45 * n3 - 0.12, 0.0, 1.0)[:, None]
    rgb = np.zeros((len(x), 3), np.float32)
    for k, (dark, light) in COLOURS.items():
        at = kind == k
        if at.any():
            rgb[at] = np.asarray(dark, np.float32) * (1 - mix[at]) + np.asarray(light, np.float32) * mix[at]
    land = (kind == CROPS) | (kind == GRASS)
    if land.any():
        who, edge = _parcels(x[land], y[land])
        crop = kind[land] == CROPS
        pick = np.where(crop, (who * 97.0 % 1.0 * len(FIELDS)).astype(int), np.where(who < 0.5, 0, 3))
        c = FIELDS[pick] * (0.82 + 0.36 * mix[land])
        rgb[land] = np.where(crop[:, None], c, rgb[land] * 0.55 + c * 0.45)
        # a hedge here and there, with gaps, else only a rougher strip of grass
        hedge = _smooth(9.0, 4.0, edge) * _smooth(0.40, 0.60, _noise(x[land], y[land], 90.0, 9)) * np.where(who * 13.0 % 1.0 < 0.35, 0.8, 0.25)
        rgb[land] += (np.float32((0.040, 0.062, 0.018)) - rgb[land]) * hedge[:, None]
    low = (kind == BARE) & (h < 7.0)
    rgb[low] += (np.float32(SAND) - rgb[low]) * (0.8 * _smooth(7.0, 4.0, h[low]))[:, None]
    at = kind == TOWN
    if at.any():                                                 # roofs and gardens
        g = _noise(x[at], y[at], 17.0, 6)[:, None]
        rgb[at] = np.where(g > 0.52, rgb[at], np.where(g > 0.40, np.float32((0.165, 0.085, 0.060)), np.float32((0.060, 0.088, 0.030))))
    # bare rock where it is steep
    e = 60.0
    steep = np.hypot(source.height(x + e, y) - h, source.height(x, y + e) - h) / e
    k = (_smooth(0.55, 0.95, steep + 0.25 * (n1 - 0.5)) * np.isin(kind, (GRASS, BARE, MOSS, SHRUBS, CROPS)))[:, None]
    rgb = rgb * (1 - k) + (np.float32(ROCK[0]) * (1 - mix) + np.float32(ROCK[1]) * mix) * k
    # Break caps into snow shelves, leaving rock exposed on steep faces.
    ice = kind == SNOW
    if ice.any():
        ledge = _smooth(.26, .92, steep[ice] + .56*(n1[ice]-.5) + .36*(n3[ice]-.5))
        rgb[ice] += (np.float32(ROCK[1]) - rgb[ice]) * ledge[:, None]
    # Match the square's worn and damp patches in world metres. Thin only
    # this incidental detail, not the crop, water mask or underlying rock.
    reach = 290. + 120.*(n3-.5) + 32.*(n1-.5)
    near = (d < reach) & (land | low)
    if near.any():
        from . import ground_looks
        places = ground_looks.vary(x[near], y[near])
        bank = low[near]
        tone = ground_looks.tints(np.stack([~bank, bank]), ("grass", "sand"), places)
        rgb[near] *= 1. + (tone[:, :3] - 1.) * _smooth(reach[near], 0., d[near])[:, None]
    wet = (kind == WATER).astype(np.float32)
    if photo and source.photo:
        c, seen = source.colour(x, y)
        source.photo_used = source.photo_used or bool((seen * (1.0 - wet) > 0.01).any())
        s = (seen * (1.0 - wet))[:, None]                          # (water keeps its own: the photo ends some way out at sea)
        c = c * (0.90 + 0.20 * (0.6 * n1 + 0.4 * n2))[:, None]       # (its points are 40 m and more: a little life between them)
        rgb = rgb * (1 - s) + c * s
    return rgb, wet


# ------------------------------------------------------------------------------------------------- woods and towns

def _ground_at(source, x, y, d, zero, sea, rect) -> tuple:
    """(base, low, high) of points that stand on dry far land."""
    wood = source.wood(x, y)
    h = source.height(x, y) - 0.8 * TREE * _smooth(0.2, 0.9, wood) * (1.0 - _smooth(0.8 * WOOD_REACH, WOOD_REACH, d))
    base = h - zero - curve(x, y)
    low, high = np.full(len(x), -1e6), np.full(len(x), 1e6)
    if sea is not None:
        low, _ = _by_the_sea(x, y, d, np.zeros(len(x), bool), sea, rect)
    return base, low, high


CURTAIN, WALL = 1.35 * TREE, 10.0


def _woods(source, rays, zero, sea, rect, most: int, district) -> tuple:
    """The tree tops: the ground's own cells that are mostly trees, lifted, their borders closed down to the ground; and single
    trees along the near borders."""
    rings = int(np.searchsorted(Rays.share(np.arange(RINGS + 1) / RINGS) * REACH, WOOD_REACH))
    first = int(np.searchsorted(Rays.share(np.arange(RINGS + 1) / RINGS) * REACH, 18.0))
    n = rings - first + 1
    if n < 2 or most < 100:
        return None, None
    single = min(TREES_MOST, int(most * 0.45) // 26)
    most -= single * 26
    i, j = np.meshgrid(np.arange(first, rings + 1), np.arange(RAYS), indexing="ij")
    cu, ct = (j[:-1] + 0.5) / RAYS, (i[:-1] + 0.5) / RINGS
    x, y, _ = rays.at(cu.ravel(), ct.ravel())
    full = ((source.wood(x, y) > 0.5) & ~np.isin(source.kind(x, y), (WATER, TOWN))).reshape(n - 1, RAYS)
    if district.segments or district.areas or district.buildings:
        # Clear whole canopy cells, not just trunks. Include the corner jitter
        # and a crown radius. A gap creates two new exposed edges.
        xx, yy, _ = rays.at((cu.ravel()+.8/RAYS) % 1., ct.ravel()+.8/RINGS)
        radius = np.hypot(xx-x, yy-y) + 10.
        reserved = district.blocked(x, y, radius) | district.inside(x, y, district.no_woods)
        for _, rings in district.buildings:
            for ring in rings:
                a, b = ring.min(0)
                c, e = ring.max(0)
                reserved |= (x >= a-radius) & (x <= c+radius) & (y >= b-radius) & (y <= e+radius)
        full &= ~reserved.reshape(full.shape)
    if not full.any():
        return None, None
    # Fit the closed mesh to the budget along a winding contour. The cost
    # includes every newly exposed side, including the wrap across ray zero.
    px = district.pixels(x, y, TREE).reshape(full.shape)
    def cost(mask):
        sides = np.count_nonzero(mask != np.roll(mask, 1, 1))
        sides += np.count_nonzero(mask[1:] != mask[:-1]) + mask[0].sum() + mask[-1].sum()
        return 2*(mask.sum() + sides)

    if cost(full) > most:
        lo, hi = 0., px[full].max()
        best = np.zeros_like(full)
        for _ in range(14):
            mid = (lo + hi) / 2
            take = full & (px > mid)
            if cost(take) <= most:
                hi, best = mid, take
            else:
                lo = mid
        full = best
    if not full.any():
        return None, None
    right, left_ = np.roll(full, -1, 1), np.roll(full, 1, 1)
    out, in_ = np.vstack([full[1:], np.zeros((1, RAYS), bool)]), np.vstack([np.zeros((1, RAYS), bool), full[:-1]])
    # the corners a little out of line, each tree top its own height
    rng = np.random.default_rng(863)
    u = (j + rng.uniform(-0.28, 0.28, j.shape)) / RAYS
    t = (i + rng.uniform(-0.28, 0.28, i.shape)) / RINGS
    x, y, d = rays.at(u.ravel() % 1.0, t.ravel())
    base, low, high = _ground_at(source, x, y, d, zero, sea, rect)
    top = TREE * (0.72 + 0.55 * rng.random(len(x)) + 0.25 * (_noise(x, y, 300.0, 8) - 0.5))
    m = len(x)
    border = np.ones(m, bool)                           # a wood's edge is lower and lighter than its middle
    border.reshape(i.shape)[1:-1] = ~(full[1:] & full[:-1] & left_[1:] & left_[:-1])
    top = np.where(border, 0.66 * top, top)
    projected = district.pixels(x, y, TREE)
    top *= .34 + .66 * _smooth(4., 13., projected)
    close = (projected > 22.) & border                             # (no humps where one could stand before them)
    top[close] = TREE * (0.46 + 0.12 * rng.random(int(close.sum())))
    # At a convex corner the last crowns give way to scrub. Shrink the
    # cutout and the canopy together, including at the first and last ring.
    across = full.astype(np.uint8) + left_
    neighbours = np.zeros(i.shape, np.uint8)
    neighbours[:-1] += across
    neighbours[1:] += across
    taper = np.where(neighbours.ravel() == 1, .14 + .26*_noise(x, y, 34., 72), 1.)
    top *= taper

    def at(a, b):
        return a * RAYS + b % RAYS
    a, b = np.nonzero(full)
    faces, stand = [np.stack([at(a, b), at(a + 1, b), at(a + 1, b + 1), at(a, b + 1)], 1)], []
    for side, p, q in ((~right, (0, 1), (1, 1)), (~left_, (1, 0), (0, 0)), (~out, (1, 1), (1, 0)), (~in_, (0, 0), (0, 1))):
        a, b = np.nonzero(full & side)
        k, w = at(a + p[0], b + p[1]), at(a + q[0], b + q[1])
        c = np.maximum(projected[k], projected[w]) > 15.
        stand.append(np.stack([k[c], w[c]], 1))
        # The top uses shade, the sides need height. Sharing those upper
        # vertices turns the shader cutout into a solid rectangular wall.
        faces.append(np.stack([k + m, w + m, w + 2*m, k + 2*m], 1)[:, ::-1])
    face = np.concatenate(faces)
    side = np.arange(len(face)) >= len(faces[0])
    # the border: a curtain as high as the highest tree, the look cuts the crowns out of it (its points carry WALL + metres up)
    X, Y, UU, DD = np.tile(x, 3), np.tile(y, 3), np.tile(u.ravel() % 1.0, 3), np.tile(d, 3)
    B = np.concatenate([base + top, base - 1.5, base + CURTAIN*taper])
    L = np.concatenate([low + top, low - 1.5, low + CURTAIN*taper])
    shade = np.concatenate([0.75 + 0.5 * rng.random(m), np.full(m, WALL - 1.5), np.full(m, WALL + CURTAIN)])
    used = np.unique(face)
    new = np.zeros(3 * m, np.int64)
    new[used] = np.arange(len(used))
    woods = Piece(np.stack([X, Y], 1)[used], new[face], UU[used].astype(np.float32), DD[used].astype(np.float32),
                  B[used].astype(np.float32), L[used].astype(np.float32), np.full(len(used), 1e6, np.float32),
                  shade[used].astype(np.float32), None, side)
    return woods, _single_trees(np.concatenate(stand), rng, x, y, u.ravel(), d, base, low, single, district)


TREES_REACH, TREES_MOST = 1100.0, 1_300          # m from the edge; how many


def _single_trees(sides, rng, x, y, u, d, base, low, most: int, district) -> Piece | None:
    """Trees along ``sides`` (rows of two points' numbers): a crown of five sides, one in four a fir, and a stem. ``colour`` = 1 on the
    stem, up 0 … 1, a random number, its height."""
    if not len(sides):
        return None
    long = np.hypot(x[sides[:, 0]] - x[sides[:, 1]], y[sides[:, 0]] - y[sides[:, 1]])
    want = long / np.maximum(4.0, d[sides[:, 0]] / 70.0)
    px = district.pixels(x[sides[:, 0]], y[sides[:, 0]], TREE)
    want *= _smooth(14., 48., px)
    n = np.floor(want * min(1.0, most / max(want.sum(), 1.0)) + rng.random(len(want))).astype(int)
    at = np.repeat(np.arange(len(n)), n)
    if len(at) > most:
        at = np.sort(rng.choice(at, most, replace=False))
    if not len(at):
        return None
    m, (a, b), f = len(at), sides[at].T, rng.random(len(at))
    f = np.where(np.abs(u[a] - u[b]) > 0.5, 0.0, f)                       # (a side over the seam of the round)

    def mid(v):
        return v[a] * (1 - f) + v[b] * f
    cx, cy = (mid(v) + rng.uniform(-2.5, 2.5, m) for v in (x, y))
    tall = TREE * rng.uniform(0.75, 1.3, m)
    wide, turn = tall * rng.uniform(0.24, 0.34, m), rng.uniform(0, 2 * np.pi, m)
    clear = ~district.blocked(cx, cy, 1.15 * wide) & ~district.inside(cx, cy, {"water"})
    if not clear.any():
        return None
    a, b, f, cx, cy, tall, wide, turn = (v[clear] for v in (a, b, f, cx, cy, tall, wide, turn))
    return _crowns(rng, cx, cy, tall, wide, turn, mid(u), mid(d), mid(base), mid(low))


def _hedges(trees, district, rays, zero, sea, budget):
    """Raise clumps on the same broken lines as the colour sheet. Leave
    mapped parcels alone. Their verges and uses come from the map instead."""
    if budget < 26:
        return trees
    rng = np.random.default_rng(1043)
    x, y, d = rays.at(rng.random(14000), rng.uniform(.007, .235, 14000))
    source = district.source
    field = np.isin(source.kind(x, y), (GRASS, CROPS))
    if not field.any():
        return trees
    x, y, d = x[field], y[field], d[field]
    who, edge = _parcels(x, y)
    hedge = (edge < 3.5) & (who*13. % 1. < .35) & (_noise(x, y, 90., 9) > .54)
    x, y, d = x[hedge], y[hedge], d[hedge]
    if not len(x):
        return trees
    tall = rng.uniform(1.3, 4.1, len(x))
    clear = (~district.blocked(x, y, 3.) & (district.pixels(x, y, tall) > rng.uniform(7., 27., len(x)))
             & ~district.inside(x, y, {use for use, _ in district.areas}))
    for _, rings in district.buildings:
        for ring in rings:
            a, b = ring.min(0) - 3.
            c, e = ring.max(0) + 3.
            clear &= ~((x >= a) & (x <= c) & (y >= b) & (y <= e))
    if not clear.any():
        return trees
    x, y, d, tall = (q[clear][:budget//26] for q in (x, y, d, tall))
    base, low, _ = _ground_at(source, x, y, d, zero, sea, district.rect)
    shrubs = _crowns(rng, x, y, tall, .62*tall, rng.uniform(0., math.tau, len(x)), _u_at(rays, x, y), d, base, low)
    if trees is None:
        return shrubs
    shrubs.face[shrubs.face >= 0] += len(trees.xy)
    return Piece(*(np.concatenate((getattr(trees, key), getattr(shrubs, key)))
                   for key in ("xy", "face", "u", "d", "base", "low", "high", "colour")))


def _crowns(rng, cx, cy, tall, wide, turn, u, d, base, low):
    m = len(cx)
    who = rng.random(m)
    fir = who < 0.25
    round_, five = np.arange(5) * 2 * np.pi / 5, np.ones(5)
    # points of one tree: the crown's lowest, two rings of five, its top; the stem's two rings of three
    way = np.concatenate([[0.0], round_, round_ + np.pi / 5, [0.0], np.tile(np.arange(3) * 2 * np.pi / 3, 2)])

    def points(a, b, low, one, two):
        return np.concatenate([[0], a * five, b * five, [0], np.full(6, 0.035)]), np.concatenate([[low], one * five, two * five, [1.0], np.zeros(3), np.full(3, 0.5)])
    (r0, v0), (r1, v1) = points(0.90, 0.88, 0.14, 0.36, 0.72), points(0.80, 0.42, 0.10, 0.17, 0.55)
    r, v = np.where(fir[:, None], r1, r0), np.where(fir[:, None], v1, v0)
    r = r * np.where(np.arange(18) < 12, rng.uniform(0.85, 1.15, (m, 18)), 1.0)
    way = way[None] + turn[:, None]
    X, Y = cx[:, None] + np.cos(way) * wide[:, None] * r, cy[:, None] + np.sin(way) * wide[:, None] * r
    up = (tall[:, None] + 0.8) * v - 0.8
    n5 = (np.arange(5) + 1) % 5
    k5 = np.arange(5)
    one = np.concatenate([np.stack([0 * k5, 1 + n5, 1 + k5, 0 * k5 - 1], 1), np.stack([1 + k5, 1 + n5, 6 + k5, 0 * k5 - 1], 1),
                          np.stack([1 + n5, 6 + n5, 6 + k5, 0 * k5 - 1], 1), np.stack([6 + k5, 6 + n5, 0 * k5 + 11, 0 * k5 - 1], 1),
                          [[12, 13, 16, 15], [13, 14, 17, 16], [14, 12, 15, 17]]])
    face = np.where(one[None] < 0, -1, one[None] + 18 * np.arange(m)[:, None, None]).reshape(-1, 4)

    def each(w, plus=0.0):
        return (np.repeat(w[:, None], 18, 1) + plus).ravel().astype(np.float32)
    look = np.stack([np.tile(np.arange(18) > 11, m), v.ravel(), each(who), each(tall)], 1).astype(np.float32)
    return Piece(np.stack([X.ravel(), Y.ravel()], 1), face, each(u % 1.0), each(np.maximum(d, 0.0)),
                 each(base, up), each(low, up), np.full(18 * m, 1e6, np.float32), look)


WALLS = np.array([(0.52, 0.49, 0.44), (0.36, 0.20, 0.14), (0.62, 0.60, 0.56), (0.42, 0.32, 0.24)], np.float32)
ROOFS = np.array([(0.165, 0.070, 0.045), (0.085, 0.080, 0.078), (0.125, 0.060, 0.042), (0.200, 0.190, 0.180)], np.float32)
HOUSE = 14                                          # triangles of one: four walls, two gables, two halves of a roof


def _u_at(rays: Rays, x, y) -> np.ndarray:
    """The ray that passes nearest to a point (from the way it lies, seen from the square's own edge)."""
    x0, y0, x1, y1 = rays.rect
    ex, ey = np.clip(x, x0, x1), np.clip(y, y0, y1)
    w, h = x1 - x0, y1 - y0
    along = np.where(ey <= y0, ex - x0, np.where(ex >= x1, w + ey - y0, np.where(ey >= y1, w + h + x1 - ex, 2 * w + h + y1 - ey)))
    return rays.u_of(np.clip(along, 0.0, rays.round)) % 1.0
