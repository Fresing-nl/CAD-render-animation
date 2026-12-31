"""Two invented places in the Netherlands' grid (task 0863f): a village behind a dyke and a port – the map, the fine ground
heights, the photo from above and the true roofs, all of one made-up truth. They lie in the open North Sea, where there is no
land. **Never a real place's data in the repository**: nothing here was copied from one.

``AT[name]`` = where the middle lies. In metres round it: ``truth(name, x, y)`` = the ground (m above NAP), ``land`` = what the
heights' service says of it (nan under buildings and on water), ``colour`` = the photo, ``street_map`` = the map's answer,
``buildings`` = every house with its true roof. ``dtm(name, bbox, w, h)`` and ``photo(name, bbox, w, h)`` are the two services'
answers (GeoTIFF, JPEG) for a box in the Dutch grid, ``square(name)`` = the place to ask for.

    ~/venv/bin/python tools/make_test_polder.py            # both places as fetched: dist/polder/<name>_place, _before
"""

from __future__ import annotations

import io
import json
import math
import struct
import sys
import zlib
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT, ROOT / "tools"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import make_test_places as made                          # noqa: E402
from fresing_render.core import geo                      # noqa: E402
from fresing_render.core import place_nl as N            # noqa: E402

AT = {"dyke village": (53.05, 3.60), "port": (53.20, 3.90)}
SIDE = {"dyke village": 460.0, "port": 460.0}
NOTHING = 3.4028234663852886e+38                         # what the heights' service writes where it has none


# ---------------------------------------------------------------------------------------------------- the buildings

@dataclass
class Part:
    """A box of a building under one roof. ``along``: the ridge runs along the box's own x (True) or y."""
    ring: list                      # four corners, metres round the building's middle, before its turn
    roof: str                       # flat, gable, hip, mono, pyramid
    eaves: float                    # m above the building's ground
    top: float
    along: bool = True


@dataclass
class Building:
    no: int
    x: float
    y: float
    turn: float
    outline: list
    parts: list
    tags: dict = field(default_factory=dict)
    paint: tuple = (150, 82, 60)

    def out(self, pts) -> list:
        c, s = math.cos(self.turn), math.sin(self.turn)
        return [(self.x + u * c - v * s, self.y + u * s + v * c) for u, v in pts]

    @property
    def ring(self) -> list:
        return self.out(self.outline)

    @property
    def bag(self) -> str:
        """A number in the form of the Dutch register's; 9999 is no municipality."""
        return f"9999100000{self.no:06d}"

    def planes(self) -> list:
        """The true roof: [[(x, y, m above the building's ground), …] per face]."""
        out = []
        for p in self.parts:
            r = p.ring
            u0, v0, u1, v1 = min(q[0] for q in r), min(q[1] for q in r), max(q[0] for q in r), max(q[1] for q in r)
            e, t = p.eaves, p.top
            um, vm = (u0 + u1) / 2, (v0 + v1) / 2
            if p.roof == "flat":
                f = [[(u0, v0, e), (u1, v0, e), (u1, v1, e), (u0, v1, e)]]
            elif p.roof == "mono":
                f = [[(u0, v0, e), (u1, v0, e), (u1, v1, t), (u0, v1, t)]] if p.along else \
                    [[(u0, v0, e), (u1, v0, t), (u1, v1, t), (u0, v1, e)]]
            else:
                if p.along:
                    a = 0.0 if p.roof == "gable" else (v1 - v0) / 2 if p.roof == "hip" else (u1 - u0) / 2
                    A, B = (u0 + a, vm, t), (u1 - a, vm, t)
                    f = [[(u0, v0, e), (u1, v0, e), B, A], [(u1, v1, e), (u0, v1, e), A, B]]
                    f += [[(u1, v0, e), (u1, v1, e), B], [(u0, v1, e), (u0, v0, e), A]] if a else []
                else:
                    a = 0.0 if p.roof == "gable" else (u1 - u0) / 2 if p.roof == "hip" else (v1 - v0) / 2
                    A, B = (um, v0 + a, t), (um, v1 - a, t)
                    f = [[(u1, v0, e), (u1, v1, e), B, A], [(u0, v1, e), (u0, v0, e), A, B]]
                    f += [[(u0, v0, e), (u1, v0, e), A], [(u1, v1, e), (u0, v1, e), B]] if a else []
            out += [[(*q, h) for q, h in zip(self.out([(a, b) for a, b, _h in face]), [h for _a, _b, h in face])] for face in f]
        return out


def _box(u0, v0, u1, v1) -> list:
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def _house(w, d, eaves, top, roof="gable", along=True):
    r = _box(-w / 2, -d / 2, w / 2, d / 2)
    return r, [Part(r, roof, eaves, top, along)]


def _with_annex(w, d, eaves, top, aw, ad, ah, along=True):
    """A house with a lower flat part behind it."""
    b = _box(-w / 2, -d / 2, w / 2, d / 2)
    a = _box(-w / 2, d / 2, -w / 2 + aw, d / 2 + ad)
    ring = [b[0], b[1], b[2], (a[1][0], d / 2), a[2], a[3]]
    return ring, [Part(b, "gable", eaves, top, along), Part(a, "flat", ah, ah)]


def _l_house(w, d, w2, d2, eaves, top):
    """Two wings under two ridges: an L."""
    b = _box(-w / 2, -d / 2, w / 2, d / 2)
    a = _box(w / 2 - w2, d / 2, w / 2, d / 2 + d2)
    ring = [b[0], b[1], a[2], a[3], (a[0][0], d / 2), b[3]]
    return ring, [Part(b, "gable", eaves, top, True), Part(a, "gable", eaves, top - 0.8, False)]


def _church():
    nave, tower = _box(-11, -5.5, 11, 5.5), _box(-17, -3, -11, 3)
    ring = [tower[0], (-11, -3), nave[0], nave[1], nave[2], nave[3], (-11, 3), tower[3]]
    return ring, [Part(nave, "gable", 7.0, 14.0, True), Part(tower, "pyramid", 17.0, 27.0)]


RED, BROWN, GREY, DARK, WHITE = (168, 84, 58), (124, 84, 66), (120, 122, 124), (78, 80, 84), (205, 206, 204)


def buildings(name: str) -> list:
    r = np.random.default_rng(863)
    out: list = []

    def add(x, y, turn, shape, paint=RED, **tags):
        ring, parts = shape
        out.append(Building(len(out) + 1, float(x), float(y), math.radians(turn), ring, parts,
                            {k.replace("__", ":"): str(v) for k, v in {"building": "house", **tags}.items()}, paint))

    if name == "dyke village":
        for k, y in enumerate((-52, -36, -4, 40, 57, 74, 91, 108, 125, 142)):               # along the main street
            for side in (-1, 1):
                if side > 0 and 60 < y:
                    continue                                                                  # (the church's ground)
                e, t = 3.0 + 0.3 * float(r.integers(0, 8)), 7.4 + 0.3 * float(r.integers(0, 8))
                turn = 90 if side < 0 else -90
                x = main(y) + side * 15
                shape = (_house(8.5, 10.5, e, t, "gable", k % 3 != 0), _with_annex(8.0, 8.5, e, t, 4.5, 3.5, 3.0, k % 2 == 0),
                         _house(9.5, 10.0, e, t, "hip", False), _house(9.0, 10.0, 5.8, 8.8, "gable", True))[k % 4]
                add(x, y, turn, shape, (RED, BROWN, DARK, RED)[k % 4])
        for k, x in enumerate((-150, -132, -114, -96, -78, -60)):                            # the side street, north of it
            add(x, 35, 0, _house(9.0, 9.0, 5.4, 8.9, "gable", True), RED if k % 2 else DARK, building__levels=2)
        for k, x in enumerate((-150, -128, -104, -82, -58)):                                 # … and south
            add(x, 5, 180, _with_annex(9.0, 8.5, 2.9, 7.6, 5.0, 4.0, 2.9), (BROWN, RED, GREY)[k % 3])
        add(-176, 20, 90, _house(26.0, 8.5, 5.6, 9.2), RED, building="terrace")
        for k, x in enumerate((52, 74, 96, 118, 140)):                                       # bungalows with flat roofs
            add(x, 4, 0, _house(13.0, 9.0, 3.1, 3.1, "flat"), GREY)
        add(80, 40, 0, _l_house(24.0, 9.0, 9.0, 12.0, 3.4, 7.8), DARK, building="school")
        add(98, 108, 0, _church(), DARK, building="church", name="Church")
        add(-150, -78, 12, _house(24.0, 15.0, 3.0, 10.5, "gable", True), (112, 98, 80), building="farm_auxiliary")   # a farm
        add(-118, -66, 12, _house(12.0, 9.5, 3.6, 9.0, "hip"), RED, building="farmhouse")
        add(-172, -52, 12, _house(20.0, 12.0, 3.4, 5.6, "mono"), GREY, building="barn")
        add(96, -88, 8, _house(9.0, 9.0, 5.2, 9.6, "gable", False), BROWN)                    # against the dyke
        add(150, -84, 4, _house(10.0, 9.0, 4.4, 9.0, "hip"), RED)
        add(182, 100, 0, _house(4.0, 5.0, 2.4, 3.4, "mono"), GREY, building="shed")
    else:
        add(-160, 60, 0, _house(70.0, 34.0, 9.0, 13.0, "gable", True), GREY, building="warehouse")
        add(-80, 60, 0, _house(44.0, 34.0, 11.0, 11.0, "flat"), WHITE, building="warehouse")
        add(-20, 58, 0, _house(48.0, 30.0, 8.0, 12.0, "mono"), GREY, building="industrial")
        add(50, 60, 0, _house(58.0, 32.0, 10.0, 16.0, "gable", True), DARK, building="industrial")
        add(126, 62, 0, _house(26.0, 18.0, 21.0, 21.0, "flat"), WHITE, building="office", building__levels=6)
        add(168, 58, 0, _house(20.0, 34.0, 7.0, 9.6, "hip", False), RED, building="warehouse")
        add(-186, -6, 0, _house(30.0, 12.0, 4.0, 4.0, "flat"), GREY, building="shed")
        add(-186, -36, 0, _house(24.0, 12.0, 6.0, 8.5, "gable"), RED, building="shed")
        add(60, 130, 0, _with_annex(30.0, 20.0, 7.5, 10.5, 18.0, 12.0, 4.5), DARK, building="industrial")
        add(130, 128, 0, _house(34.0, 24.0, 8.5, 10.0, "mono", False), GREY, building="industrial")
    return out


# ------------------------------------------------------------------------------------------------------- the ground

def dyke(x):
    """The dyke's middle line in the village: y at x."""
    return -118.0 + 14.0 * np.sin(np.asarray(x, float) / 95.0)


def main(y):
    """The main street: x at y."""
    return 6.0 * np.sin(np.asarray(y, float) / 60.0)


TERP = (98.0, 108.0, 24.0, 2.6)                          # the church's mound: x, y, radius of its top, height
FIELD = (-215.0, -40.0, 172.0, 236.0)                    # the drained fields behind the village: x, x, y, y
DITCHES = ([[(x, FIELD[2]), (x, FIELD[3])] for x in range(-200, -49, 25)]
           + [[(-236, 166), (-30, 166)], [(-236, -30), (-236, 166)], [(30, 196), (236, 196)], [(196, -60), (196, 196)]]
           + [[(x, 205), (x, 236)] for x in range(50, 236, 25)])


def _near(x, y, line):
    p = np.array(line, float)
    best = np.full(np.shape(x), np.inf)
    for a, b in zip(p[:-1], p[1:]):
        d = b - a
        t = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / (d @ d), 0, 1)
        best = np.minimum(best, np.hypot(x - a[0] - t * d[0], y - a[1] - t * d[1]))
    return best


def _bank(over, top, foot, slope):
    """A bank: ``top`` where ``over`` <= 0, falling with ``slope`` to ``foot``."""
    return np.maximum(top - np.maximum(over, 0.0) * slope, foot)


BASIN = (-140.0, 236.0, -999.0, -40.0)                   # the port's basin: x, x, y, y


def _wet(name, x, y):
    if name == "dyke village":
        return (y < dyke(x) - 42) | np.any([_near(x, y, d) < 0.7 for d in DITCHES], axis=0)
    a, b, c, d = BASIN
    return (x > a) & (x < b) & (y > c) & (y < d)


def truth(name: str, x, y):
    """The ground (water: its bed), m above NAP."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    if name == "port":
        z = np.where(_wet(name, x, y), -9.0, 3.6 + 0.0 * x)
        d = np.abs(y - 185.0)                                                     # the dyke behind the port
        return np.maximum(z, _bank(d - 3.0, 7.2, 0.0, 1 / 2.5))
    z = -1.4 + 0.10 * np.sin(x / 23) * np.sin(y / 31)
    d = y - dyke(x)
    z = np.maximum(z, _bank(np.abs(d) - 3.6, 5.2, -9.0, 1 / 2.4))                 # the dyke
    z = np.where(d < -8, np.maximum(z, 1.3), z)                                    # its foreland
    ramp = np.interp(y, [-118, -60], [5.2, -0.7])                                 # the main street runs up to it
    z = np.where((y > -118) & (y < -50), np.maximum(z, _bank(np.abs(x - main(y)) - 4.0, 0.0, -20.0, 1 / 2.0) + ramp), z)
    z = np.maximum(z, _bank(np.hypot(x - TERP[0], y - TERP[1]) - TERP[2], -1.4 + TERP[3], -9.0, 1 / 4.0))
    for b in buildings(name):                                                      # the plots stand a little higher
        if math.hypot(b.x - TERP[0], b.y - TERP[1]) > TERP[2]:
            z = np.maximum(z, _bank(np.hypot(x - b.x, y - b.y) - 11.0, -0.75, -9.0, 1 / 5.0))
    near = np.min([_near(x, y, q) for q in DITCHES], axis=0)
    z = np.minimum(z, np.maximum(near - 0.7, 0.0) / 1.3 - 2.6)
    return np.where(y < dyke(x) - 42, np.maximum(-4.0, 1.3 - (dyke(x) - 42 - y) / 3.0), z)


def _inside(x, y, ring):
    out = np.zeros(np.shape(x), bool)
    r = np.array(ring, float)
    near = (x >= r[:, 0].min()) & (x <= r[:, 0].max()) & (y >= r[:, 1].min()) & (y <= r[:, 1].max())
    out[near] = _in_ring(x[near], y[near], r)
    return out


def _in_ring(x, y, r):
    out = np.zeros(np.shape(x), bool)
    for (ax, ay), (bx, by) in zip(r, np.roll(r, -1, 0)):
        if ay != by:
            out ^= ((ay > y) != (by > y)) & (x < ax + (y - ay) * (bx - ax) / (by - ay))
    return out


def land(name: str, x, y):
    """What the fine heights say: the ground, nan under buildings and on water."""
    z = np.where(_wet(name, x, y), np.nan, truth(name, x, y))
    for b in buildings(name):
        z = np.where(_inside(x, y, b.ring), np.nan, z)
    return z


# --------------------------------------------------------------------------------------------------------- the map

def street_map(name: str) -> dict:
    m = made._new(863)
    if name == "dyke village":
        xs = np.arange(-300.0, 301.0, 15.0)
        line = [(float(x), float(dyke(x))) for x in xs]
        m.area([(x, y - 42) for x, y in line] + [(300, -400), (-300, -400)], natural="water", water="river")
        ys = [-118 + 0.0, -100, -80, -60, -40, -20, 0, 20, 40, 60, 80, 100, 120, 140, 160]
        street = [(float(main(y)), float(y)) for y in ys]
        street[0] = min(line, key=lambda p: math.dist(p, street[0]))
        cross = street[7]
        m.street(line, "unclassified", name="Dyke Road", width="5")
        m.street(street, "residential", name="Main Street", width="5.5")
        m.street([(-215, 20), (-150, 20), (-60, 20), cross, (60, 20), (150, 20), (184, 20)], "residential", name="Church Lane")
        m.area([(-236, 172), (-30, 172), (-30, 236), (-236, 236)], landuse="meadow")
        m.area([(30, 200), (236, 200), (236, 236), (30, 236)], landuse="farmland")
        m.area(made.ring(TERP[0], TERP[1], 23, 23, 0.0, 16), landuse="cemetery")
        for d in DITCHES:
            m.way(d, waterway="ditch", width="1.6")
        for a in range(0, 360, 30):
            m.node((TERP[0] + 21 * math.cos(math.radians(a + 9)), TERP[1] + 21 * math.sin(math.radians(a + 9))), natural="tree")
        for x in range(-210, 200, 26):
            if abs(x) > 14:
                m.node((x, 27.0), natural="tree")
    else:
        a, b, _c, d = BASIN
        m.area([(a, d), (b, d), (b, -400), (a, -400)], natural="water", water="harbour")
        m.area([(-300, -40), (300, -40), (300, 160), (-300, 160)], landuse="industrial")
        m.street([(-300, 100), (-210, 100), (90, 100), (300, 100)], "tertiary", name="Port Road", width="7")
        m.street([(90, 100), (90, 20), (90, -20)], "service", width="7")
        m.street([(-128, -22), (90, -20), (226, -22)], "service", width="8")
        m.street([(-300, 185), (300, 185)], "unclassified", name="Sea Dyke", width="5")
    for q in buildings(name):
        m.put(q.ring, ref__bag=q.bag, **{k.replace(":", "__"): v for k, v in q.tags.items()})
    return m.data(*AT[name])


# ------------------------------------------------------------------------------------------- the services' answers

def _noise(x, y, size, seed=0):
    """Made-up unevenness -1 … 1, the same at the same place."""
    out = np.zeros(np.shape(x))
    r = np.random.default_rng(seed)
    for k in range(5):
        a, f, p = r.uniform(0, math.tau), (1.0 + 0.7 * k) / size, r.uniform(0, math.tau, 2)
        out += np.sin((x * math.cos(a) + y * math.sin(a)) * f * 6.3 + p[0]) * np.sin((y * math.cos(a) - x * math.sin(a)) * f * 5.1 + p[1])
    return out / 3.0


def colour(name: str, x, y) -> np.ndarray:
    """The photo's colours 0 … 255: grass, fields, streets with cars, roofs with their shadows, water."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    out = np.empty((*x.shape, 3))
    n = _noise(x, y, 9.0) * 7 + _noise(x, y, 2.3, 1) * 5
    out[:] = np.array([96, 118, 66])
    if name == "port":
        out[:] = np.array([146, 143, 136])
    out += n[..., None]
    streets, water, cars = [], _wet(name, x, y), []
    if name == "dyke village":
        fields = (y > 172) & (x < -30)
        out[fields] = np.array([104, 132, 62]) + n[fields][..., None]
        crop = (y > 200) & (x > 30)
        out[crop] = np.array([164, 148, 104]) + (6 * np.sin(x[crop] * 4.2))[..., None]
        gardens = (np.abs(y - 20) < 40) & (np.abs(x) < 190)
        out[gardens] += np.array([12, 6, 4]) + 12 * np.sign(_noise(x, y, 14.0, 5))[gardens][..., None]
        streets = [(np.abs(y - dyke(x)), 2.5), (np.where((y > -118) & (y < 160), np.abs(x - main(y)), 99), 2.75),
                   (np.where((x > -215) & (x < 184), np.abs(y - 20), 99), 2.75)]
        cars = [(-140, 21.5), (-70, 18.6), (60, 21.5), (110, 18.7), (1.5, 60), (4, 100), (-30, float(dyke(-30)) + 1)]
    else:
        streets = [(np.abs(y - 100), 3.5), (np.abs(y - 185), 2.5), (np.where((y > -40) & (y < 100), np.abs(x - 90), 99), 3.5)]
        out[np.abs(y - 185) < 14] = np.array([100, 122, 68])
        cars = [(-150, 101.8), (-60, 98.2), (20, 101.8), (140, 98.2), (91.5, 40)]
        rows = (y > -36) & (y < -28) & (x > -60) & (x < 190)                         # stacked boxes along the quay
        k = np.floor((x + 300) / 6.4).astype(int)
        paint = np.array([(170, 70, 50), (60, 92, 140), (190, 150, 60), (90, 120, 100)])
        out[rows] = paint[(k * 7 + np.floor(y / 2.6).astype(int) * 3) % 4][rows]
    for d, half in streets:
        out[d < half] = np.array([128, 126, 122]) + 0.5 * n[d < half][..., None]
    for cx, cy in cars:
        out[(np.abs(x - cx) < 2.2) & (np.abs(y - cy) < 0.9)] = np.array([190, 40, 36]) if int(cx) % 3 else np.array([225, 226, 228])
    out[water] = np.array([62, 78, 80]) + 0.4 * n[water][..., None]
    for b in buildings(name):
        top = max(p.top for p in b.parts)
        dark = _inside(x - 0.45 * top, y + 0.45 * top, b.ring) | _inside(x - 0.2 * top, y + 0.2 * top, b.ring)
        out[dark] *= 0.42
    for b in buildings(name):
        i = _inside(x, y, b.ring)
        out[i] = np.array(b.paint) + 0.8 * n[i][..., None]
    return np.clip(out, 0, 255).astype(np.uint8)


def _points(name: str, bbox, w: int, h: int):
    """The middle of every point of a picture of a box in the Dutch grid, in metres round the place (rows from the north)."""
    x0, y0, x1, y1 = bbox
    X, Y = np.meshgrid(x0 + (np.arange(w) + 0.5) * (x1 - x0) / w, y1 - (np.arange(h) + 0.5) * (y1 - y0) / h)
    lat, lon = N.from_rd(X, Y)
    return geo.Local(*AT[name]).xy(lat, lon)


def dtm(name: str, bbox, w: int, h: int) -> bytes:
    """The heights' answer: a GeoTIFF in the Dutch grid as the service writes it."""
    z = land(name, *_points(name, bbox, w, h))
    return tiff(np.where(np.isfinite(z), np.round(z, 3), NOTHING).astype("<f4"), bbox)


def photo(name: str, bbox, w: int, h: int) -> bytes:
    from PIL import Image
    buf = io.BytesIO()
    Image.fromarray(colour(name, *_points(name, bbox, w, h))).save(buf, "JPEG", quality=85)
    return buf.getvalue()


def tiff(a: np.ndarray, bbox) -> bytes:
    """A deflated GeoTIFF in strips of 64 rows, EPSG 28992, ``NOTHING`` = no height."""
    h, w = a.shape
    head, raw, at, size, rows = 8, b"", [], [], 64
    for r in range(0, h, rows):
        d = zlib.compress(a[r:r + rows].tobytes(), 6)
        at.append(head + len(raw))
        size.append(len(d))
        raw += d
    sx, sy = (bbox[2] - bbox[0]) / w, (bbox[3] - bbox[1]) / h
    tags = [(256, "I", [w]), (257, "I", [h]), (258, "H", [32]), (259, "H", [8]), (262, "H", [1]), (273, "I", at), (277, "H", [1]),
            (278, "I", [rows]), (279, "I", size), (339, "H", [3]), (33550, "d", [sx, sy, 0.0]),
            (33922, "d", [0, 0, 0, bbox[0], bbox[3], 0]), (34735, "H", [1, 1, 0, 3, 1024, 0, 1, 1, 1025, 0, 1, 1, 3072, 0, 1, 28992]),
            (42113, "s", b"3.4028234663852886e+38\0")]
    kind = {"I": 4, "H": 3, "d": 12, "s": 2}
    entries = b""
    for t, k, v in tags:
        data = v if k == "s" else struct.pack(f"<{len(v)}{k}", *v)
        n = len(v)
        if len(data) > 4:
            raw += b"\0" * (len(raw) % 2)
            place = struct.pack("<I", head + len(raw))
            raw += data
            data = place
        entries += struct.pack("<HHI", t, kind[k], n) + data.ljust(4, b"\0")
    raw += b"\0" * (len(raw) % 2)
    return struct.pack("<2sHI", b"II", 42, head + len(raw)) + raw + struct.pack("<H", len(tags)) + entries + b"\0" * 4


def roofs(name: str, bbox=None, first: int = 0, most: int = 100, address: str = "") -> bytes:
    """The roofs' answer for a box: CityJSON features in the form of the 3DBAG's service – walls, a ground face and the roof's
    faces of a solid in whole millimetres, the coarse form beside it, ``most`` buildings a page."""
    near, some = geo.Local(*AT[name]), []
    for b in buildings(name):
        lat, lon = near.ll(b.x, b.y)
        x, y = (float(np.ravel(v)[0]) for v in N.to_rd(lat, lon))
        if bbox is None or bbox[0] <= x <= bbox[2] and bbox[1] <= y <= bbox[3]:
            some.append((b, x, y))
    feats = []
    for b, x, y in some[first:first + most]:
        base = float(truth(name, b.x, b.y))
        verts, index = [], {}

        def corner(p, z):
            lat, lon = near.ll(p[0], p[1])
            X, Y = (float(np.ravel(v)[0]) for v in N.to_rd(lat, lon))
            k = (round((X - x) * 1000), round((Y - y) * 1000), round(z * 1000))
            if k not in index:
                index[k] = len(verts)
                verts.append(list(k))
            return index[k]
        faces = [[corner(q[:2], base + q[2]) for q in f] for f in b.planes()]
        floor = [corner(q, base) for q in b.ring][::-1]
        top = max(q[2] for f in b.planes() for q in f)
        low = [corner(q, base + 0.7 * top) for q in b.ring]
        i = f"NL.IMBAG.Pand.{b.bag}"

        def solid(lod, roof):
            return {"type": "Solid", "lod": lod, "boundaries": [[[floor]] + [[f] for f in roof]],
                    "semantics": {"surfaces": [{"type": "GroundSurface"}, {"type": "RoofSurface"}, {"type": "WallSurface"}],
                                  "values": [[0] + [1] * len(roof)]}}
        feats.append({"type": "CityJSONFeature", "id": i, "vertices": verts, "transform": {
            "scale": [0.001] * 3, "translate": [x, y, 0.0]}, "CityObjects": {
            i: {"type": "Building", "attributes": {"identificatie": i, "b3_h_maaiveld": round(base, 3), "b3_dak_type": "slanted"},
                "children": [i + "-0"], "geometry": [{"type": "MultiSurface", "lod": "0", "boundaries": [[floor[::-1]]]}]},
            i + "-0": {"type": "BuildingPart", "parents": [i], "geometry": [solid("1.2", [low]), solid("2.2", faces)]}}})
    links = [{"rel": "next", "href": f"{address}&offset={first + most}"}] if first + most < len(some) else []
    return json.dumps({"type": "FeatureCollection", "features": feats, "links": links, "numberMatched": len(some),
                       "numberReturned": len(feats)}).encode()


def square(name: str, side: float | None = None):
    from fresing_render.core import place_store as P
    return P.Square.of(*AT[name], side or SIDE[name])


def boxes_of(query: str) -> tuple:
    """(bbox, width, height) of a question to either service."""
    import urllib.parse as up
    q = {k.lower(): v[0] for k, v in up.parse_qs(query).items()}
    return tuple(float(v) for v in q["bbox"].split(",")), int(q["width"]), int(q["height"])


def surface(name: str, lat, lon):
    """What the world's 30 m heights say there: the ground with its houses, blurred – and the sea level it is counted from."""
    from fresing_render.core import geo
    x, y = geo.Local(*AT[name]).xy(np.asarray(lat, float), np.asarray(lon, float))
    x, y = np.broadcast_arrays(x, y)
    z = np.zeros(x.shape)
    for dx in (-12.0, 0.0, 12.0):
        for dy in (-12.0, 0.0, 12.0):
            z += truth(name, x + dx, y + dy) / 9.0
            for b in buildings(name):
                z += _inside((x + dx).ravel(), (y + dy).ravel(), b.ring).reshape(x.shape) * 6.0 / 9.0
    return z


def write(out: str) -> None:
    """Both places fetched from an invented server on this PC: ``<out>/<name>_place``, and ``<name>_before`` = as a place
    was made without the Netherlands' own sources."""
    import os
    os.makedirs(out, exist_ok=True)
    os.environ["FRESING_PLACE_FILE"] = str(Path(out).resolve() / "yes.json")
    sys.path.insert(0, str(ROOT / "tests"))
    import bpy
    import place_server
    from fresing_render.blender import place_fetch as F
    from fresing_render.core import place_store as P
    bpy.context.preferences.system.use_online_access = True
    for name in AT:
        srv = place_server.Server()
        sq = srv.polder(name, SIDE[name])
        for key, size, fn, kind in (("heights", 1, lambda la, lo: surface(name, la, lo), "f4"),
                                    ("cover", 3, lambda la, lo: 30 + 0 * (la + lo), "u1")):
            for _, path, (a, b) in P.files_of(sq, key):
                srv.files[f"/{key}/{path}"] = place_server.tile(a, b, size, fn, kind, at=(sq.lat, sq.lon))
        F.policy = lambda srv=srv: srv.policy("on")
        for end, want in (("before", P.KEYS), ("place", P.wants(sq, F.policy(), air=True))):
            folder = str(Path(out).resolve() / f"{name.split()[0]}_{end}")
            j = F.Job(bpy.context.scene, sq, want, folder, F.policy(), "", True, True)
            j._thread.start()
            print(name, end, j.wait(120), j.error, j.note, j.kept and [s["key"] for s in j.kept.sources])
        srv.close()


if __name__ == "__main__":
    write(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "dist" / "polder"))
