"""The earth cut open (task 0869b), no Blender: the line it is cut along, what lies under the ground there, the layers and
the numbers on the depth marks. ``blender/ground_cut.py`` draws it.

Every place in the ground is told by two numbers: ``s`` = metres along the line, ``u`` = metres beside it, towards the
one who looks. The cut takes away what lies between ``behind`` and ``front`` (u, seen from the side one looks from) and
between two places ``s``. What is dug, the cables and the digging part stand in front of the cut face: it never goes
through them, unless the user puts it there.

- ``Line``: a row of short straight pieces; ``to_su`` and ``at`` turn world places into (s, u) and back. The node trees do
  the same sum, so an edge is in the same place everywhere.
- ``way``: such a line from where a part goes in a film (it stands still, lowers its tool, goes back a little).
- ``digging``: how deep a part digs at every place of the line, and how far the slot is finished in every picture.
- ``LAYERS``, ``layer_at``: the layers, their borders and how these wander. ``ticks``: a depth scale with round numbers.

It explains, it does not calculate: the layers are what the user typed, not a survey of the ground."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

SAY = "It shows how it works. It is no calculation of depth, forces or stability, and no survey of the ground"
STEP = 0.5                          # m between two points of a bending line (a straight one has one piece)
MOST = 4000                         # points at most: a longer line gets longer pieces
MARGIN = 0.08                       # m: the cut face stands this far behind what is under the ground
BESIDE = 8.0                        # m beside the line at most: what lies farther off belongs to something else
LEAST = 0.30                        # m under the ground: what goes less deep (a track, a wheel) is not "under the ground"
SIDES = ("LEFT", "RIGHT")
NOWHERE = -1e6                      # "the slot is finished up to here" before anything is dug


# ---------------------------------------------------------------------------------------------------- the line

class Line:
    """The line the ground is cut along, seen from above. Straight on at both ends."""

    def __init__(self, points):
        p = np.asarray(points, np.float64).reshape(-1, 2)
        if not np.isfinite(p).all():
            raise ValueError("The line of the cut has a point that is no number")
        keep = np.ones(len(p), bool)
        keep[1:] = np.hypot(*(p[1:] - p[:-1]).T) > 1e-6
        p = p[keep]
        if len(p) < 2:
            raise ValueError("The line of the cut needs two different points")
        self.points = p
        d = p[1:] - p[:-1]
        self.long = np.hypot(d[:, 0], d[:, 1])
        self.dir = d / self.long[:, None]
        self.left = np.stack([-self.dir[:, 1], self.dir[:, 0]], 1)
        self.s = np.concatenate([[0.0], np.cumsum(self.long)])

    def facing(self, right: bool) -> "Line":
        """The same line seen from its other side: ``u`` then grows to the right (what is nearer to the one who looks)."""
        out = Line(self.points)
        if right:
            out.left = -out.left
        return out

    @property
    def length(self) -> float:
        return float(self.s[-1])

    def piece(self, xy) -> np.ndarray:
        """The number of the nearest piece of each place."""
        xy = np.asarray(xy, np.float64).reshape(-1, 2)
        out = np.empty(len(xy), np.int64)
        for a in range(0, len(xy), 2048):
            # Separate components avoid two large 3D arrays for a winding path.
            x = xy[a:a + 2048, 0, None] - self.points[:-1, 0]
            y = xy[a:a + 2048, 1, None] - self.points[:-1, 1]
            dx, dy = self.dir.T
            t = np.clip(x * dx + y * dy, 0.0, self.long)
            out[a:a + 2048] = np.argmin((x - t * dx) ** 2 + (y - t * dy) ** 2, 1)
        return out

    def to_su(self, xy) -> np.ndarray:
        """(n, 2): how far along the line and how far to its left."""
        xy = np.asarray(xy, np.float64).reshape(-1, 2)
        k = self.piece(xy)
        q = xy - self.points[k]
        return np.stack([self.s[k] + (q * self.dir[k]).sum(1), (q * self.left[k]).sum(1)], 1)

    def near(self, xy, room: float) -> np.ndarray:
        """The numbers of the pieces that can be the nearest one of any place within ``room`` metres of ``xy``."""
        q = np.asarray(xy, np.float64) - self.points[:-1]
        t = np.clip((q * self.dir).sum(1), 0.0, self.long)
        d = np.hypot(*(q - t[:, None] * self.dir).T)
        return np.flatnonzero(d <= d.min() + 2.0 * room + 1e-9)

    def along(self, xy) -> np.ndarray:
        """``to_su(xy)[:, 0]`` of places that lie together (a part): only the pieces near them are asked."""
        xy = np.asarray(xy, np.float64).reshape(-1, 2)
        mid = 0.5 * (xy.min(0) + xy.max(0))
        k = self.near(mid, float(np.hypot(*(xy - mid).T).max()))
        xy = xy - mid                                                 # (small numbers: nothing is lost in the squares)
        along = self.dir[k]
        a = xy @ along.T
        start = self.points[k] - mid
        a -= (start * along).sum(1)
        if len(k) == 1:
            return self.s[k[0]] + a[:, 0]
        across = self.left[k]
        b = xy @ across.T
        b -= (start * across).sum(1)
        # One column per nearby leg, one row per vertex. Reuse these two
        # arrays for squared distances, keeping a for the winning station.
        past = np.clip(a, 0.0, self.long[k])
        np.subtract(a, past, out=past)
        past *= past
        b *= b
        b += past
        n = np.argmin(b, 1)
        return self.s[k[n]] + a[np.arange(len(xy)), n]

    def at(self, s, u=0.0) -> np.ndarray:
        """The world places (n, 2) of ``s`` and ``u``."""
        s, u = np.broadcast_arrays(np.asarray(s, np.float64), np.asarray(u, np.float64))
        s, u = s.ravel(), u.ravel()
        k = np.clip(np.searchsorted(self.s, s, side="right") - 1, 0, len(self.long) - 1)
        return self.points[k] + (s - self.s[k])[:, None] * self.dir[k] + u[:, None] * self.left[k]

    def stretched(self, before: float, after: float) -> "Line":
        """The same line, longer at its two ends. ``s`` starts anew at the new first point."""
        a = self.points[0] - max(before, 0.0) * self.dir[0]
        b = self.points[-1] + max(after, 0.0) * self.dir[-1]
        return Line(np.concatenate([[a], self.points[1:-1] if len(self.long) > 1 else np.zeros((0, 2)), [b]]))

    def turned(self) -> float:
        """The tightest bend: its radius in metres (inf: a straight line)."""
        if len(self.dir) < 2:
            return math.inf
        a = np.abs(np.arctan2(self.dir[:-1, 0] * self.dir[1:, 1] - self.dir[:-1, 1] * self.dir[1:, 0],
                              (self.dir[:-1] * self.dir[1:]).sum(1)))
        with np.errstate(divide="ignore"):
            r = 0.5 * (self.long[:-1] + self.long[1:]) / a
        return float(r.min())


def straight(x0, y0, x1, y1) -> Line:
    return Line([(x0, y0), (x1, y1)])


def way(points, facing=(1.0, 0.0), step: float = STEP) -> Line:
    """Follow the part through its turns, one place per picture. Lowering the tool or lifting it back along the
    same stretch leaves no kink. A part that never goes anywhere gets a line through it the way it faces."""
    p = np.asarray(points, np.float64).reshape(-1, 2)
    p = p[np.isfinite(p).all(1)]
    f = np.asarray(facing, np.float64)[:2]
    f = f / max(float(np.hypot(*f)), 1e-9) if np.hypot(*f) > 1e-9 else np.array([1.0, 0.0])
    if not len(p):
        return Line([(0.0, 0.0), tuple(f)])
    total = float(np.hypot(*(p[1:] - p[:-1]).T).sum()) if len(p) > 1 else 0.0
    step = max(step, total / MOST)
    # Keep the gentle smoothing of a normal drive. Check its error at the
    # original pictures, including short legs between two sampling points.
    kept = [0]
    for i in range(1, len(p)):
        if math.hypot(*(p[i] - p[kept[-1]])) >= step:
            kept.append(i)
    if len(kept) == 1:
        if np.max(np.linalg.norm(p - p[0], axis=1)) <= 0.02:
            return Line([p[0], p[0] + f])
        return _corners(p)
    q = p[kept]
    if len(q) > 3:
        q[1:-1] = 0.25 * q[:-2] + 0.5 * q[1:-1] + 0.25 * q[2:]
    # Pieces that go straight on become one. Do not lose a reversal.
    out = [0]
    for k in range(1, len(q) - 1):
        a, b = q[k] - q[out[-1]], q[k + 1] - q[k]
        if a @ b <= 0 or abs(a[0] * b[1] - a[1] * b[0]) > 1e-4 * float(np.hypot(*a) * np.hypot(*b)):
            out.append(k)
    out.append(len(q) - 1)
    ends = np.array(kept)[out]
    k = np.searchsorted(ends[1:-1], np.arange(len(p)))
    a = q[out]
    legs = np.diff(a, axis=0)
    d = legs[k]
    v = p - a[k]
    t = (v * d).sum(1) / np.maximum((d * d).sum(1), 1e-18)
    # The last piece continues straight beyond its end.
    t = np.clip(t, 0, np.where(k == len(a) - 2, np.inf, 1.0))
    forward = (legs[1:] * legs[:-1]).sum(1) > 0
    if forward.all() and np.max(np.linalg.norm(v - t[:, None] * d, axis=1)) <= 0.02:
        return Line(a)

    return _corners(p)


def _corners(p) -> Line:
    # A corner can be sharper than a right angle, even on a turn on the
    # spot. Keep its actual shape, down to a centimetre. Only a swing back
    # over the same ground at either end can be left out.
    from .real_shapes import simplify
    q = p[simplify(p, 0.01)]
    for _ in range(2):
        if len(q) >= 3:
            v, d = q[0] - q[1], q[2] - q[1]
            t = np.clip((v @ d) / (d @ d), 0.0, 1.0)
            if np.linalg.norm(v - t * d) <= 0.01:
                q = q[1:]
        q = q[::-1]
    if len(q) > MOST:
        q = q[np.linspace(0, len(q) - 1, MOST).astype(int)]
    return Line(q)


def stations(line: Line, step: float = 0.25, most: int = MOST) -> np.ndarray:
    """Even places along the line, both ends in it."""
    n = int(min(max(math.ceil(line.length / step), 1), most))
    return np.linspace(0.0, line.length, n + 1)


def fan(line: Line, s_at, most: float) -> tuple:
    """((n, 2) which way "towards the one who looks" is at every station, how far one can go that way – ``most`` at most –
    before the ground there belongs to another place of the line). Inside a bend the ways to the viewer run together: a strip
    drawn wider than the bend's radius folds over itself, and nothing can be cut with it."""
    s_at = np.asarray(s_at, np.float64)
    e = 2.0 * STEP                                                    # (the pieces' own directions jump at every corner)
    d = line.at(np.minimum(s_at + e, line.length)) - line.at(np.maximum(s_at - e, 0.0))
    d /= np.maximum(np.hypot(*d.T), 1e-9)[:, None]
    hand = float(np.sign(line.dir[0, 0] * line.left[0, 1] - line.dir[0, 1] * line.left[0, 0]))
    side = np.stack([-d[:, 1], d[:, 0]], 1) * hand
    far = np.full(len(s_at), float(most))
    if len(line.dir) < 2 or most <= 1.0:
        return side, far
    k = np.unique(np.linspace(0, len(s_at) - 1, min(len(s_at), 400)).round().astype(int))
    u = np.geomspace(1.0, most, max(int(math.log(most) / math.log(1.12)), 1) + 1)
    p = line.at(s_at[k])[:, None] + side[k][:, None] * u[None, :, None]
    got = line.to_su(p.reshape(-1, 2))[:, 0].reshape(len(k), len(u))
    longest = float(np.minimum(line.long, 4.0 * STEP).max())
    off = np.abs(got - s_at[k][:, None]) > longest + 0.02 * u[None]
    free = np.where(off.any(1), 0.85 * u[np.maximum(off.argmax(1) - 1, 0)], most)
    few = np.concatenate([free[:1], free, free[-1:]])
    free = np.minimum(np.minimum(few[:-2], few[2:]), free)
    return side, np.interp(s_at, s_at[k], free)


# ---------------------------------------------------------------------------------------------------- what is dug

def underside(x, z) -> tuple:
    """The lower edge of a hull seen from the side: its corners (x, z), x growing."""
    x, z = np.asarray(x, np.float64), np.asarray(z, np.float64)
    o = np.lexsort((z, x))
    out: list = []
    for p in zip(x[o].tolist(), z[o].tolist()):
        while len(out) > 1 and ((out[-1][0] - out[-2][0]) * (p[1] - out[-2][1])
                                - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0])) <= 0.0:
            out.pop()
        if out and p[0] - out[-1][0] < 1e-9:
            continue                                                  # (straight above the first one)
        out.append(p)
    q = np.array(out)
    return q[:, 0], q[:, 1]


def _low_ones(x, z, bins: int = 48) -> np.ndarray:
    """Which of many points can be on ``underside``: those not above the lower edge of a few of them (nothing is lost: a point
    above the lower edge of some is above that of all)."""
    lo, far = float(x.min()), float(np.ptp(x))
    if len(x) < 200 or far < 1e-9:
        return np.arange(len(x))
    b = np.minimum(((x - lo) * (bins / far)).astype(np.int64), bins - 1)
    least = np.full(bins, np.inf)
    np.minimum.at(least, b, z)
    some = np.flatnonzero((z == least[b]) | (x == lo) | (x == x.max()))
    ex, ez = underside(x[some], z[some])
    return np.flatnonzero(z <= np.interp(x, ex, ez) + 1e-9)


def digging(line: Line, s_at, tops, hull, places) -> tuple:
    """(low, reached): the lowest height the digging part comes to at every station over all pictures – nowhere over
    ``tops``, the ground before –, and per picture how far the slot is finished (m along the line; ``NOWHERE`` before it
    is). ``hull`` (n, 3) = the corners of the part's convex shape in its own axes – (pictures, n, 3) for one that changes: a
    boom that slides out –, ``places`` (pictures, 4, 4)."""
    s_at, tops = np.asarray(s_at, np.float64), np.asarray(tops, np.float64)
    low, noted, when = tops.copy(), tops.copy(), np.full(len(s_at), -1)
    hull, places = np.asarray(hull, np.float64), np.asarray(places, np.float64)
    step = float(s_at[1] - s_at[0]) if len(s_at) > 1 else 1.0
    was = None
    high = tops.max()
    for k, M in enumerate(places):
        w = (hull if hull.ndim == 2 else hull[k]) @ M[:3, :3].T + M[:3, 3]
        if w[:, 2].min() > high:                                # (it is up in the air)
            was = None
            continue
        x, z = line.along(w[:, :2]), w[:, 2]
        few = _low_ones(x, z)
        x, z = underside(x[few], z[few])
        now = np.interp(s_at, x, z, left=np.inf, right=np.inf)
        if len(x) == 1:
            now[int(np.argmin(np.abs(s_at - x[0])))] = z[0]
        if was is not None and x[0] - was[0] > step / 8.0:            # what lies between two pictures: its lowest corner
            n = int(min(math.ceil((x[0] - was[0]) / (step / 8.0)), 400))   # comes by every station
            for f in (np.arange(1, n) / n):
                now = np.minimum(now, np.interp(s_at - (1 - f) * (was[0] - x[0]), x, z + (1 - f) * (was[1] - z.min()),
                                                left=np.inf, right=np.inf))
        was = (x[0], z.min())
        more = now < noted - 0.004                                    # (since the last time noted, not since the last picture: a tool
        when[more], noted[more] = k, now[more]                        # that sinks 2 mm a picture was never noted, its slot there at once)
        low = np.minimum(low, now)
    dug = low < tops - 0.02
    if not dug.any():
        return low, np.full(len(places), NOWHERE)
    done = np.maximum.accumulate(when)                                # (a place is done when all before it are)
    n = np.searchsorted(done, np.arange(len(places)), side="right")
    first = float(s_at[int(np.argmax(dug))])
    reached = np.where(n > 0, s_at[np.maximum(n - 1, 0)], NOWHERE)
    last = float(s_at[len(dug) - 1 - int(np.argmax(dug[::-1]))])
    reached = np.minimum(reached, last)
    return low, np.where(reached < first, NOWHERE, reached)


def bench(low, tops, over: int = 16) -> np.ndarray:
    """The slot's bottom at every station: as dug between its two ends. There it runs up along the part that was lowered or
    lifted: it goes on as deep as it is a little further in (``over`` stations). Nothing dug: ``low``."""
    low, tops = np.asarray(low, np.float64), np.asarray(tops, np.float64)
    deep = np.maximum(tops - low, 0.0)
    k = np.flatnonzero(deep > 0.02)
    if not len(k):
        return low.copy()

    def end(way):                                                     # the first one that is as deep as those after it
        return next(j for j, i in enumerate(way) if deep[i] >= 0.97 * deep[way[j:j + over + 1]].max())
    a, b = k[end(k)], k[::-1][end(k[::-1])]
    if b < a:
        a = b = int(np.argmax(deep))
    i = np.arange(len(low))
    return tops - np.where((i >= a) & (i <= b), deep, np.where(i < a, max(deep[a], deep[:a + 1].max()),
                                                             max(deep[b], deep[b:].max())))


def under(points, line: Line, ground, least: float = LEAST) -> tuple | None:
    """(least u, most u, lowest z) of the points that lie under the ground, or None. ``points`` (n, 3) in the world,
    ``ground`` = the ground's height at each."""
    p = np.asarray(points, np.float64).reshape(-1, 3)
    m = p[:, 2] < np.asarray(ground, np.float64) - least
    if not m.any():
        return None
    u = line.to_su(p[m, :2])[:, 1]
    return float(u.min()), float(u.max()), float(p[m, 2].min())


def along_edges(a, b, step: float) -> np.ndarray:
    """Points on the edges a[i] – b[i] ((n, 3) each) that are longer than ``step``, at most ``step`` apart, without their ends."""
    a, b = np.asarray(a, np.float64).reshape(-1, 3), np.asarray(b, np.float64).reshape(-1, 3)
    n = np.maximum(np.ceil(np.linalg.norm(b - a, axis=1) / step).astype(np.int64), 1) - 1
    k = np.repeat(np.arange(len(a)), n)
    t = (np.arange(len(k)) - np.repeat(np.cumsum(n) - n, n) + 1) / (n[k] + 1)
    return a[k] + t[:, None] * (b[k] - a[k])


def nose(x, z, ground: float, at: float) -> float:
    """How far ahead of ``at`` a part's lower edge (x, z: ``underside``) comes up out of the ground. All of it over the ground (a tool
    that is lifted): the front of its lowest part."""
    x, z = np.asarray(x, np.float64), np.asarray(z, np.float64)
    under_ = np.flatnonzero(z <= ground)
    if not len(under_):
        return float(x[np.flatnonzero(z <= z.min() + 0.02)[-1]]) - at
    k = int(under_[-1])
    if k + 1 == len(x):
        return float(x[k]) - at
    return float(x[k] + (x[k + 1] - x[k]) * (ground - z[k]) / (z[k + 1] - z[k])) - at


def smooth(v, step: float, over: float) -> np.ndarray:
    """A row of heights evened out over ``over`` metres (the pit's floor does not follow every stone)."""
    v = np.asarray(v, np.float64)
    n = int(over / max(step, 1e-9) / 2)
    if n < 1 or len(v) < 3:
        return v.copy()
    n = min(n, len(v) - 1)
    q = np.concatenate([2 * v[0] - v[n:0:-1], v, 2 * v[-1] - v[-2:-n - 2:-1]])
    c = np.concatenate([[0.0], np.cumsum(q)])
    return (c[2 * n + 1:] - c[:-2 * n - 1]) / (2 * n + 1)


# ---------------------------------------------------------------------------------------------------- the layers

@dataclass(frozen=True)
class Soil:
    """How a kind of ground looks where it is cut: its colour (linear), how rough, the size of its grain (1 / m), how
    strong the grain is seen, how strong the fine bands are, stones 0 … 1."""
    id: str
    name: str
    colour: tuple
    grain: float
    speck: float
    bands: float
    stones: float
    about: str


KINDS = (
    Soil("TOP", "Top soil", (0.070, 0.045, 0.026), 38.0, 0.55, 0.05, 0.10, "Dark, with roots and crumbs"),
    Soil("SAND", "Sand", (0.50, 0.365, 0.205), 95.0, 0.30, 0.45, 0.00, "Light, in fine bands"),
    Soil("GREY", "Grey sand", (0.285, 0.240, 0.175), 80.0, 0.30, 0.35, 0.02, "Denser and darker than the sand on top"),
    Soil("SILT", "Silt", (0.200, 0.170, 0.125), 60.0, 0.15, 0.55, 0.00, "Very fine, in thin bands"),
    Soil("CLAY", "Clay", (0.150, 0.140, 0.135), 9.0, 0.28, 0.10, 0.00, "Smooth and dark, breaks in lumps"),
    Soil("PEAT", "Peat", (0.034, 0.020, 0.012), 30.0, 0.65, 0.60, 0.00, "Nearly black, fibres lying flat"),
    Soil("GRAVEL", "Gravel", (0.340, 0.285, 0.215), 45.0, 0.45, 0.10, 1.00, "Stones of all sizes in sand"),
    Soil("ROCK", "Rock", (0.165, 0.160, 0.155), 5.0, 0.35, 0.20, 0.00, "Grey, with cracks"),
)
BY_ID = {k.id: k for k in KINDS}
LAYERS = (("SAND", 0.9), ("GREY", 0.8), ("CLAY", 1.4), ("GRAVEL", 2.0))     # what a new cut starts with: kind, m thick
LAND = (("TOP", 0.3), ("SAND", 0.8), ("CLAY", 0.8), ("GRAVEL", 2.0))       # … under grass
MOST_LAYERS = 5
# how the borders run: (share of the thinner layer beside it, m at most) they wander up and down, and how frayed they are (m)
BORDERS = {"WAVY": (0.10, 0.22, 0.05), "STRAIGHT": (0.0, 0.0, 0.0), "UNEVEN": (0.34, 0.75, 0.10)}


@dataclass(frozen=True)
class Ground:
    """A ready-made ground: its layers from the surface down (kind, m thick, own name, own colour or None)."""
    id: str
    name: str
    layers: tuple
    borders: str
    about: str


GROUNDS = (
    Ground("BEACH", "Beach", (("SAND", 0.7, "Loose sand", None), ("GREY", 0.9, "Dense sand", None),
                              ("GRAVEL", 0.4, "Shells and gravel", (0.40, 0.345, 0.265)), ("GREY", 2.0, "Dense sand", (0.235, 0.200, 0.150))),
           "WAVY", "Loose sand on dense sand, with a band of shells"),
    Ground("SAND_CLAY", "Sand on clay", (("TOP", 0.25, "", None), ("SAND", 1.0, "", None), ("CLAY", 2.0, "Stiff clay", None)),
           "STRAIGHT", "A metre of sand, then stiff clay"),
    Ground("CLAY_COAST", "Clay coast", (("TOP", 0.3, "", None), ("CLAY", 0.8, "Brown clay", (0.200, 0.135, 0.080)),
                                        ("SILT", 0.4, "Sandy silt", None), ("CLAY", 2.0, "Blue clay", (0.105, 0.125, 0.140))),
           "WAVY", "Brown clay, a band of silt, blue clay below"),
    Ground("PEAT_SAND", "Peat on sand", (("CLAY", 0.3, "Clay cover", (0.165, 0.130, 0.095)), ("PEAT", 0.9, "", None),
                                         ("SAND", 2.0, "", (0.42, 0.34, 0.215))),
           "WAVY", "A thin cover of clay, dark peat, sand below"),
    Ground("GRAVEL_ROCK", "Gravel, rock", (("TOP", 0.25, "", None), ("GRAVEL", 0.8, "", None),
                                          ("ROCK", 0.6, "Broken rock", (0.225, 0.210, 0.190)), ("ROCK", 2.0, "", None)),
           "UNEVEN", "Gravel on broken rock, solid rock below"),
    Ground("SEABED", "Seabed", (("SILT", 0.25, "Soft silt", None), ("SAND", 0.8, "", (0.40, 0.33, 0.215)), ("GREY", 0.6, "Dense sand", (0.235, 0.195, 0.140)),
                                ("CLAY", 2.0, "Stiff clay", None)),
           "WAVY", "Soft silt, sand and dense sand on stiff clay"),
)
GROUND_BY_ID = {g.id: g for g in GROUNDS}


def borders(thick) -> list:
    """How deep each layer ends (the last one goes on for ever: it has none)."""
    out, d = [], 0.0
    for t in list(thick)[:-1]:
        d += max(float(t), 0.0)
        out.append(d)
    return out


def wander(thick, how: str = "WAVY") -> list:
    """How far each border wanders (m, up and down). Never so far that two of them meet."""
    share, most, _frayed = BORDERS.get(how, BORDERS["WAVY"])
    t = [max(float(v), 0.0) for v in thick]
    return [min(share * min(t[k], t[k + 1] if k + 2 < len(t) else math.inf), most) for k in range(len(t) - 1)]


def layer_at(depth, thick, wave=0.0, how: str = "WAVY"):
    """The number of the layer at a depth under the ground (m). ``wave`` -1 … 1: how the borders wander there."""
    d = np.asarray(depth, np.float64)
    out = np.zeros(d.shape, int)
    for b, w in zip(borders(thick), wander(thick, how)):
        out += d > b + w * np.asarray(wave)
    return out


# ---------------------------------------------------------------------------------------------------- the marks

def ticks(deep: float, unit: float = 1.0) -> tuple:
    """(step, places) of a scale from the ground down to ``deep`` metres: round numbers in the user's unit (``unit`` =
    metres per unit), 4 – 10 of them."""
    d = max(float(deep), 1e-6) / unit
    best = 10.0 ** math.floor(math.log10(d))
    for k in (0.1, 0.2, 0.5, 1.0, 2.0, 5.0):
        if d / (best * k) <= 10.0 + 1e-9:
            best *= k
            break
    n = int(math.floor(d / best + 1e-6))
    return best * unit, [i * best * unit for i in range(n + 1)]


def decimals(step: float, unit: float = 1.0) -> int:
    """How many decimals the numbers of a scale need."""
    v = step / unit
    return next((k for k in range(4) if abs(round(v, k) - v) < 1e-6 * max(v, 1e-6)), 3)


def opened(share: float, long_: float, wide: float) -> tuple:
    """(length, width) of a cut that is ``share`` 0 … 1 open: a narrow gap that grows along the way and towards the one
    who looks, so it never springs open."""
    t = min(max(float(share), 0.0), 1.0)
    return long_ * t, wide * min(1.0, 3.0 * t)
