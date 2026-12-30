"""An invented world for the far land (task 0863d), as files with the real servers' own shape: heights of 1 x 1 degree, land cover of
3 x 3, a satellite photo of 1 x 1 – each with its smaller copies, in pieces, pieces nobody can need left out.

``World(lat, lon, height, kind, colour)``: functions of metres east / north of its middle. ``kept(square, keys)`` = what a
fetch would have kept; ``put(server)`` lays the files on ``place_server.Server``."""

from __future__ import annotations

import math
import struct
import sys
import zlib
from pathlib import Path

import numpy as np

for _p in ("tools", "."):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / _p))

import make_test_places as TP  # noqa: E402

from fresing_render.core import geo, geotiff, mapdata, place_far, place_store  # noqa: E402

BLOCK = 512


def tiff(levels, geo_step, corner, none=None) -> bytes:
    """A tiled, packed GeoTIFF in degrees. ``levels`` = [(width, height, dtype, bands, block(row, col) -> array or None)], the full
    picture first."""
    out, ifds = bytearray(b"II" + struct.pack("<HI", 42, 0)), []
    for k, (w, h, dtype, bands, block) in enumerate(levels):
        offs, lens = [], []
        for r in range(-(-h // BLOCK)):
            for c in range(-(-w // BLOCK)):
                a = block(r, c)
                if a is None:
                    offs.append(0)
                    lens.append(0)
                    continue
                a = np.asarray(a, dtype)
                if a.dtype.kind != "f":
                    a = np.diff(a, axis=1, prepend=np.zeros_like(a[:, :1]))           # predictor 2, each band by itself
                d = zlib.compress(a.tobytes(), 1)
                offs.append(len(out))
                lens.append(len(d))
                out += d
        dt = np.dtype(dtype)
        tags = {256: (4, [w]), 257: (4, [h]), 258: (3, [dt.itemsize * 8] * bands), 259: (3, [8]), 277: (3, [bands]), 284: (3, [1]),
                317: (3, [1 if dt.kind == "f" else 2]), 322: (3, [BLOCK]), 323: (3, [BLOCK]), 324: (4, offs), 325: (4, lens),
                339: (3, [{"u": 1, "f": 3}[dt.kind]] * bands)}
        if k:
            tags[254] = (4, [1])
        else:
            tags.update({33550: (12, [*geo_step, 0.0]), 33922: (12, [0, 0, 0, corner[1], corner[0], 0]),
                         34735: (3, [1, 1, 0, 3, 1024, 0, 1, 2, 1025, 0, 1, 1, 2048, 0, 1, 4326])})
            if none is not None:
                v = str(none).encode() + b"\0"
                tags[42113] = (2, v)
        ifds.append(tags)
    size = {2: 1, 3: 2, 4: 4, 12: 8}
    code = {3: "H", 4: "I", 12: "d"}
    link = 4
    for tags in ifds:
        entries = b""
        for t in sorted(tags):
            typ, v = tags[t]
            raw = v if typ == 2 else struct.pack(f"<{len(v)}{code[typ]}", *v)
            n = len(raw) // size[typ]
            if len(raw) > 4:
                at = len(out)
                out += raw
                raw = struct.pack("<I", at)
            entries += struct.pack("<HHI", t, typ, n) + raw.ljust(4, b"\0")
        at = len(out)
        out[link:link + 4] = struct.pack("<I", at)
        out += struct.pack("<H", len(tags)) + entries
        link = len(out)
        out += bytes(4)
    return bytes(out)


class World:
    def __init__(self, lat, lon, height, kind=None, colour=None, no=()):
        """``no`` = keys the servers have nothing of ("heights", "cover", "photo")."""
        self.lat, self.lon, self.local = lat, lon, geo.Local(lat, lon)
        self.height, self.no = height, set(no)
        self.kind = kind or (lambda x, y: np.full(np.shape(x), 30))
        self.colour = colour or (lambda x, y: np.stack([np.full(np.shape(x), v) for v in (900.0, 1100.0, 500.0)], -1))
        self._made: dict = {}

    def _levels(self, corner, size, cols, rows, dtype, bands, value, fills):
        """``fills`` = [(copy, m from the middle that are filled)]."""
        out = []
        for f, reach in fills:
            w, h = -(-cols // f), -(-rows // f)

            def xy(la, lo):
                d = (np.asarray(lo) - self.lon + 180.0) % 360.0 - 180.0
                return self.local.xy(np.clip(la, -89.99, 89.99), self.lon + d)
            r0, c0 = np.meshgrid(np.arange(-(-h // BLOCK)), np.arange(-(-w // BLOCK)), indexing="ij")     # the pieces' middles
            px, py = xy(corner[0] + size - (r0 + 0.5) * BLOCK * f * size / rows, corner[1] + (c0 + 0.5) * BLOCK * f * size / cols)
            near = np.hypot(px, py) < reach + 0.75 * BLOCK * f * size / rows * 111_000

            def block(r, c, f=f, w=w, h=h, near=near):
                if not near[r, c]:
                    return None
                i, j = np.meshgrid(np.arange(r * BLOCK, (r + 1) * BLOCK), np.arange(c * BLOCK, (c + 1) * BLOCK), indexing="ij")
                lat = corner[0] + size - (i + 0.5) * f * size / rows
                lon = corner[1] + (j + 0.5) * f * size / cols
                v = value(*xy(lat, lon)).astype(np.float64)
                v[(i >= h) | (j >= w)] = 0
                return v
            out.append((w, h, dtype, bands, block))
        return out

    def file(self, key: str, corner) -> bytes | None:
        """The whole file a server has at ``corner`` (south, west); None = there is none (open sea)."""
        k = (key, tuple(corner))
        if key in self.no:
            return None
        if k not in self._made:
            self._made[k] = self._file(key, corner)
        return self._made[k]

    def _file(self, key, corner):
        if key == "heights":
            cols = place_far._columns(max(abs(corner[0]), abs(corner[0] + 1)) - 1e-6)
            lev = self._levels(corner, 1, cols, 3600, "<f4", 1, lambda x, y: np.round(self.height(x, y) * 16) / 16, [(1, 5_000), (2, 5_000), (4, 20_000), (8, 33_000)])
            return tiff(lev, (1 / cols, 1 / 3600), (corner[0] + 1, corner[1]))
        if key == "cover":
            lev = self._levels(corner, 3, 36_000, 36_000, "u1", 1, self.kind, [(1, 2_000), (2, 9_000), (4, 9_000), (8, 33_000)])
            return tiff(lev, (3 / 36_000, 3 / 36_000), (corner[0] + 3, corner[1]), 0)
        lev = self._levels(corner, 1, 12_000, 12_000, "<u2", 4, lambda x, y: np.concatenate(
            [self.colour(x, y), np.full((*np.shape(x), 1), 2500.0)], -1), [(1, 0), (2, 0), (4, 9_000), (8, 0), (16, 33_000)])
        return tiff(lev, (1 / 12_000, 1 / 12_000), (corner[0] + 1, corner[1]), 0)

    def got(self, sq, key: str):
        """What a fetch of ``key`` keeps: only the bytes asked for."""
        files, sizes, empty = {}, {}, []
        for name, _path, corner in place_store.files_of(sq, key):
            data = self.file(place_store.ROW.get(key, key), corner)
            if data is None:
                empty.append(corner)
                continue
            req, parts = place_store.request(sq, key, size=len(data), corner=corner), place_store.Pieces(len(data))
            for _ in range(40):
                need = req.needs()
                if not need:
                    break
                for a, n in need:
                    parts.add(a, data[a:a + n])
                    req.feed(a, data[a:a + n])
            else:
                raise AssertionError("the reader never had enough")
            files[name], sizes[name] = parts.to_bytes(), len(data)
        return place_store.got(key, files, origin="an invented world", sizes=sizes, empty=empty)

    def kept(self, sq, photo: bool = False, near: bool = True):
        keys = (("heights", "cover") if near else ()) + place_store.FAR[:2] + (("photo",) if photo else ())
        gots = [self.got(sq, k) for k in keys]
        return place_store.Kept(sq, None, sources=[g.about for g in gots], far={g.key: (g.about, g.files) for g in gots})

    def paths(self, sq, keys=("heights", "cover", "far_heights", "far_cover", "photo")) -> dict:
        """{(row, path): bytes} for a server."""
        out = {}
        for key in keys:
            for _name, path, corner in place_store.files_of(sq, key):
                row = place_store.ROW.get(key, key)
                if (data := self.file(row, corner)) is not None:
                    out[row, path] = data
        return out


# ------------------------------------------------------------------------------------------------- the invented places

def waves(x, y, size, seed):
    return place_far._noise(np.asarray(x) + 9e5, np.asarray(y) + 9e5, size, seed) - 0.5


def _joined(name, x, y, h):
    """The invented map's own ground (``tools/make_test_places.ground``) in its square, ``h`` from 900 m on."""
    r = np.maximum(np.abs(np.asarray(x)), np.abs(np.asarray(y)))
    k = place_far._smooth(480.0, 900.0, r)
    q = np.clip(x, -600, 600), np.clip(y, -600, 600)
    return TP.ground(name, *q) * (1 - k) + h * k


def hills(x, y):
    """A village's valley among low hills, mountains of 1,600 m from 9 km on, a long lake to the west."""
    r = np.hypot(x, y)
    h = 95 + 70 * waves(x, y, 1500, 11) + 160 * waves(x, y, 4200, 12) + 22 * waves(x, y, 420, 13)
    far = place_far._smooth(5_000, 17_000, r)
    ridge = 1 - np.abs(2 * waves(x, y, 5200, 14)) - 0.35 * np.abs(waves(x, y, 1500, 15))
    h = h + far * np.maximum(ridge, 0) ** 1.6 * 1500
    side = np.maximum(np.abs(y - 1200 - 0.18 * x + 900 * waves(x, y, 5000, 16)) - 700, 0) + np.maximum(-13_000 - x, 0) + np.maximum(x + 1800, 0)
    h = np.maximum(40 + (h - 40) * place_far._smooth(0, 3_500, side), 42.0)          # (its valley)
    return np.where(lake(x, y), 40.0, _joined("village", x, y, h))


def lake(x, y):
    return (np.abs(y - 1200 - 0.18 * x + 900 * waves(x, y, 5000, 16)) < 700) & (x < -1800) & (x > -13_000)


def hills_kind(x, y):
    h = hills(x, y)
    k = np.where(waves(x, y, 900, 21) + 0.4 * waves(x, y, 260, 22) > 0.10, 10, np.where(waves(x, y, 1700, 23) > 0.02, 40, 30))
    k = np.where((waves(x, y, 1500, 24) > 0.24) & (h < 160), 50, k)
    k = np.where((h > 200) & (h < 900) & (waves(x, y, 700, 25) > -0.22), 10, k)
    k = np.where(h > 1000, 60, k)
    k = np.where(h > 1350, 70, k)
    return np.where(lake(x, y), 80, k)


def polder(x, y):
    """Flat fields, a wide river with its dike."""
    d = river(x, y)
    h = np.where(d < 220, 0.5, np.where(d < 262, 6.0, 2.2 + 1.6 * waves(x, y, 700, 31)))
    return _joined("farmland", x, y, h)


def river(x, y):
    return np.abs(y - 1700 - 900 * np.sin(np.asarray(x) / 5200.0) - 700 * waves(x, y, 6000, 32))


def polder_kind(x, y):
    k = np.where(waves(x, y, 1300, 33) > 0.0, 40, 30)
    k = np.where(waves(x, y, 900, 34) + 0.4 * waves(x, y, 200, 35) > 0.34, 10, k)
    k = np.where(waves(x, y, 2300, 36) > 0.21, 50, k)
    return np.where(river(x, y) < 220, 80, k)


def coast(x, y):
    """Land to the north, sea to the south, a headland to the east."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    k = place_far._smooth(600, 1500, np.abs(x))
    s = np.interp(x, [-600, -430, -300, -180, -60, 60, 150, 260, 400, 600], [-60, -90, -40, -70, -10, 30, -30, -20, 60, 70])
    s = y - s * (1 - k) + k * (500 * np.sin(x / 2100.0) + 5_500 * np.exp(-((x - 7_500) / 2_300.0) ** 2) + 160 * waves(x, y, 700, 41))
    land = np.minimum(s * 0.045, 4) + 6 * np.exp(-((s - 85) / 30) ** 2) + np.clip((s - 150) * 0.02, 0, 9) \
        + (30 + 110 * waves(x, y, 2600, 42)) * place_far._smooth(600, 5_000, s) + 20 * waves(x, y, 700, 43) * place_far._smooth(600, 1500, s)
    h = np.where(s > 0, np.maximum(land, 0.1), 0.0)
    return np.where(np.maximum(np.abs(x), np.abs(y)) < 480, np.maximum(h, TP.ground("coast", x, y) * (s <= 0)), h)       # (its island)


def coast_kind(x, y):
    h = coast(x, y)
    k = np.where(waves(x, y, 1100, 44) > 0.05, 40, 30)
    k = np.where(waves(x, y, 800, 45) + 0.4 * waves(x, y, 220, 46) > 0.17, 10, k)
    k = np.where((waves(x, y, 1700, 47) > 0.20) & (h > 2), 50, k)
    k = np.where(h < 3.6, 60, k)
    return np.where(h <= 0.0, 80, k)


def seen_as(kind):
    """The photo's numbers from a land-cover function, a little yellower than the app's own colours."""
    table = np.full((101, 3), 700.0)
    for k, c in {10: (330, 480, 260), 30: (900, 1050, 480), 40: (1500, 1350, 760), 50: (1700, 1600, 1450), 60: (2300, 2000, 1500),
                 70: (8200, 8300, 8400), 80: (220, 420, 520)}.items():
        table[k] = c

    def colour(x, y):
        return table[kind(x, y)] * (0.75 + 0.6 * (waves(x, y, 300, 51) + 0.5)[..., None])
    return colour


MAPS = {"hills": "village", "polder": "farmland", "coast": "coast"}


def whole(name: str, side: float, photo: bool = False, w=None):
    """(``Kept`` with the map, the heights and the far land's files, the world)."""
    w = w or world(name)
    sq = place_store.Square.of(TP.LAT, TP.LON, side)
    k = w.kept(sq, photo)
    k.map = mapdata.read(TP.FOLDER / f"{MAPS[name]}.json")
    a = sq.area()
    y, x = np.mgrid[0:a.ny, 0:a.nx] * a.step
    k.heights, k.surface = TP.ground(MAPS[name], x + a.x0, y + a.y0), False
    return k, w


PLACES = {"hills": (hills, hills_kind), "polder": (polder, polder_kind), "coast": (coast, coast_kind)}


def world(name: str, lat: float = TP.LAT, lon: float = TP.LON, **more) -> World:
    h, k = PLACES[name]
    return World(lat, lon, h, k, seen_as(k), **more)
