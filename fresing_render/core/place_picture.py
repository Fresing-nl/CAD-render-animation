"""The check picture of a real place (task 0863c): the map as it came – land, water, woods, streets, railways, buildings –
drawn from above, so the user sees that it is the right spot before anything is made. NumPy only: no Blender, no network, no
map tiles from anywhere. The square's middle is (0, 0), +x east, +y north, metres.

``draw(map, square)`` → ``Picture``. ``Square`` helpers: ``grab`` = what of the square's frame lies under the mouse, ``moved`` =
the square after a drag. The picture holds what was fetched; a square moved past it shows bare paper there.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import geo, place_store, real_place
from . import real_shapes as SH
from .words import plural

PIXELS = 1100             # the picture's longer side
MARGIN = 30.0             # m round the ground that the map is asked for too

PAPER = (242, 239, 233)
WATER = (150, 198, 224)
LAND = {"forest": (160, 200, 140), "wood": (160, 200, 140), "scrub": (190, 212, 160), "heath": (205, 210, 160),
        "grass": (205, 230, 180), "meadow": (205, 230, 180), "park": (195, 235, 195), "garden": (205, 230, 180),
        "pitch": (165, 215, 195), "farmland": (236, 238, 208), "farmyard": (240, 220, 185), "orchard": (185, 215, 160),
        "sand": (246, 232, 190), "beach": (250, 238, 184), "dune": (240, 230, 190), "wetland": (205, 226, 216),
        "industrial": (228, 218, 226), "port": (228, 218, 226), "commercial": (240, 220, 218), "retail": (246, 218, 214),
        "residential": (228, 226, 224), "parking": (236, 236, 236), "quarry": (200, 198, 196), "apron": (218, 214, 222),
        "runway": (190, 188, 200), "cemetery": (180, 206, 180), "grave_yard": (180, 206, 180), "bare_rock": (220, 214, 206)}
MAIN = {"motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link", "secondary", "secondary_link"}
SMALL = {"footway", "path", "cycleway", "steps", "bridleway", "track", "pedestrian", "corridor"}
ROAD, ROAD_MAIN, ROAD_SMALL, ROAD_EDGE = (255, 255, 255), (252, 214, 150), (205, 178, 150), (150, 145, 140)
RAIL, HOUSE, HOUSE_EDGE, QUAY = (90, 90, 96), (176, 140, 124), (120, 92, 80), (190, 184, 176)
LEGEND = (("Streets", ROAD_MAIN), ("Water", WATER), ("Buildings", HOUSE), ("Woods", LAND["wood"]), ("Railways", RAIL))
KEEP_M = 50.0             # a side of the square is never shorter
HANDLES = ("sw", "se", "ne", "nw", "s", "e", "n", "w")


class Stopped(Exception):
    pass


@dataclass
class Picture:
    """``pixels`` rows x columns x 4 (uint8, row 0 = south); ``rect`` = what it covers (metres); ``counts`` of the map."""
    pixels: np.ndarray
    rect: tuple
    square: object
    counts: dict = field(default_factory=dict)
    credit: str = ""

    def words(self) -> str:
        c = self.counts
        bits = [(c.get("road", 0), "street or path", "streets and paths"), (c.get("building", 0), "building", None),
                (c.get("water", 0) + c.get("river", 0), "water", None), (c.get("rail", 0), "railway", None)]
        got = [plural(n, one, many) for n, one, many in bits if n]
        return "In and round the square: " + (" · ".join(got) if got else "nothing but open land or sea")

    def making(self, km2: float) -> str:
        """How long making the square takes, in words (six invented places from 0.5 to 4 km², measured on 4 cores)."""
        c = self.counts
        s = 5 + 12 * km2 + 0.55 * c.get("road", 0) + 0.02 * c.get("building", 0) + 1e-5 * c.get("building", 0) ** 2
        how = "less than half a minute" if s < 28 else "about half a minute" if s < 45 else "about a minute" if s < 90 \
            else f"about {round(s / 60)} minutes"
        much = " So many buildings need over 10 GB of free memory: with less, take a smaller square." \
            if km2 > 1.5 and c.get("building", 0) > 3000 else ""
        return f"Making it takes {how}. You can go on working meanwhile.{much}"


def _paint(img, rs, cs, m, colour) -> None:
    img[rs, cs][m] = colour


def draw(m, sq, pixels: int = PIXELS, stop=None) -> Picture:
    """The map ``m`` (``mapdata.MapData``) of the square ``sq`` (``place_store.Square``)."""
    x0, y0, x1, y1 = real_place.rect_of(sq.width, sq.depth)
    x0, y0, x1, y1 = x0 - MARGIN, y0 - MARGIN, x1 + MARGIN, y1 + MARGIN
    step = max(x1 - x0, y1 - y0) / pixels
    g = SH.Grid((x0 + step / 2, y0 + step / 2), step, (max(int((y1 - y0) / step), 2), max(int((x1 - x0) / step), 2)))
    img = np.empty((*g.shape, 3), np.uint8)
    img[:] = PAPER
    loc = geo.Local(sq.lat, sq.lon)

    def xy(a):
        x, y = loc.xy(np.asarray(a)[:, 0], np.asarray(a)[:, 1])
        return np.column_stack([x, y])

    def near(p) -> bool:
        lo, hi = p.min(0), p.max(0)
        return hi[0] >= x0 and lo[0] <= x1 and hi[1] >= y0 and lo[1] <= y1

    def ask():
        if stop is not None and stop():
            raise Stopped

    def rings(t):
        r = [xy(q) for q in t.rings if len(q) >= 3]
        return r if r and any(near(q) for q in r) else []

    def lines(things, width, colour):
        """Lines at least ``width`` pixels wide."""
        P = [xy(t.points) for t in things if t.points is not None and len(t.points) >= 2]
        A, B = SH.segments_of([p for p in P if near(p)], False)
        if len(A):
            r = 0.5 * width * step
            img[SH.near(g, A, B, r + step) <= r] = colour

    by = {k: [] for k in ("land", "water", "coast", "river", "quay", "road", "rail", "building", "tank", "tree")}
    for t in m.things:
        if t.kind in by:
            by[t.kind].append(t)
    ask()
    sea = _sea(m, xy, g)
    if sea is not None:
        img[sea] = WATER
    ask()
    order = sorted(((t, rings(t)) for t in by["land"]), key=lambda k: -sum(abs(SH.area(r)) for r in k[1]) if k[1] else 0.0)
    for t, r in order:
        if r and t.what in LAND:
            _paint(img, *SH.fill(g, r), LAND[t.what])
    ask()
    for t in by["water"]:
        r = rings(t)
        if r:
            _paint(img, *SH.fill(g, r), WATER)
    lines(by["river"], 3.0, WATER)
    lines(by["coast"], 1.4, (90, 140, 170))
    for t in by["quay"]:
        r = rings(t)
        if r:
            _paint(img, *SH.fill(g, r), QUAY)
    lines(by["quay"], 2.0, QUAY)
    ask()
    open_ = [t for t in by["road"] if str(t.tags.get("tunnel", "no")) in ("no", "")]
    small = [t for t in open_ if t.what in SMALL]
    big = [t for t in open_ if t.what in MAIN]
    mid = [t for t in open_ if t.what not in SMALL and t.what not in MAIN]
    lines(small, 1.2, ROAD_SMALL)
    ask()
    lines(mid, max(5.0, 8.0 / step), ROAD_EDGE)
    lines(big, max(7.0, 11.0 / step), ROAD_EDGE)
    ask()
    lines(mid, max(3.4, 6.5 / step), ROAD)
    lines(big, max(5.4, 9.5 / step), ROAD_MAIN)
    lines(by["rail"], 2.0, RAIL)
    ask()
    A, B = [], []
    for t in by["building"] + by["tank"]:
        r = rings(t)
        if r:
            _paint(img, *SH.fill(g, r), HOUSE)
            a, b = SH.segments_of(r, True)
            A.append(a)
            B.append(b)
    if A and step < 1.5:
        img[SH.near(g, np.vstack(A), np.vstack(B), step) <= 0.6 * step] = HOUSE_EDGE
    out = np.full((*g.shape, 4), 255, np.uint8)
    out[..., :3] = img
    c = m.counts()
    return Picture(out, (x0, y0, x0 + g.shape[1] * step, y0 + g.shape[0] * step), sq, c, m.credit)


def _sea(m, xy, g):
    """Where the sea is (rows x columns), from the map's coast: the same rule the place itself is made by."""
    x0, y0, x1, y1 = g.rect
    lines = [q for t in m.of("coast") if t.points is not None and len(t.points) >= 2
             for q, _k in SH.clip_line(xy(t.points), (x0 - g.step, y0 - g.step, x1 + g.step, y1 + g.step))]
    if not lines:
        return None
    from . import real_water
    return real_water._sea_mask(g, lines, [])[0]


# ------------------------------------------------------------------------------------------------- the square in the view

@dataclass
class Frame:
    """The square as it is dragged, in the picture's metres: its middle and its sides."""
    x: float = 0.0
    y: float = 0.0
    width: float = 1000.0
    depth: float = 1000.0

    @property
    def rect(self) -> tuple:
        return (self.x - self.width / 2, self.y - self.depth / 2, self.x + self.width / 2, self.y + self.depth / 2)

    def handles(self) -> dict:
        a, b, c, d = self.rect
        return {"sw": (a, b), "se": (c, b), "ne": (c, d), "nw": (a, d), "s": (self.x, b), "e": (c, self.y), "n": (self.x, d),
                "w": (a, self.y)}

    def square(self, of) -> place_store.Square:
        """The dragged square as a place on earth (``of`` = the square whose picture it lies on)."""
        lat, lon = of.ll(self.x, self.y)
        return place_store.Square.of(float(lat), float(lon), self.width, self.depth)


def grab(f: Frame, x: float, y: float, reach: float) -> str:
    """What the mouse at (x, y) takes hold of: a handle, "move" inside, "" beside it. ``reach`` = metres round a handle."""
    best, d0 = "", reach
    for k, (hx, hy) in f.handles().items():
        d = math.sqrt((x - hx) ** 2 + (y - hy) ** 2)
        if d <= d0:
            best, d0 = k, d
    if best:
        return best
    a, b, c, d = f.rect
    if a <= x <= c and b <= y <= d:
        return "move"
    for k, off, along in (("s", y - b, a <= x <= c), ("n", y - d, a <= x <= c), ("w", x - a, b <= y <= d),
                          ("e", x - c, b <= y <= d)):
        if along and abs(off) <= reach:
            return k
    return ""


def moved(f: Frame, what: str, dx: float, dy: float, most: float = 12000.0) -> Frame:
    """The frame after a drag of ``what`` by (dx, dy): the opposite side stays where it is; whole 10 m."""
    r = lambda v: round(v / 10.0) * 10.0                                      # noqa: E731
    if what == "move":
        return Frame(f.x + dx, f.y + dy, f.width, f.depth)
    a, b, c, d = f.rect
    side = lambda v: min(max(r(v), KEEP_M), most)                             # noqa: E731
    w, h = f.width, f.depth
    x, y = f.x, f.y
    if "e" in what:
        w = side(f.width + dx)
        x = a + w / 2
    if "w" in what:
        w = side(f.width - dx)
        x = c - w / 2
    if "n" in what:
        h = side(f.depth + dy)
        y = b + h / 2
    if "s" in what:
        h = side(f.depth - dy)
        y = d - h / 2
    return Frame(x, y, w, h)
