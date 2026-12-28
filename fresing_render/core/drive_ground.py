"""The invented ground of a test drive (task 0916a), no Blender: heights, what the ground is, painted lines, cones and the plank deck
as plain numbers in metres. ``blender/test_drive.py`` makes it with the terrain maker.

The middle of the 200 x 200 m is (0, 0), x to the right, y up on this map::

    y  80   a hill, a gravel road up and over it
       20   the plank deck with its two ramps  |  the parking bay between cones
        5   the start, a straight lane to the right          | a wavy field on the right
      -20   the figure of eight
      -70   the side slope: one drives along it, leaning

Everything one stands on at the start is flat and at height 0. Nothing here is copied from a real place."""

from __future__ import annotations

import math

import numpy as np

from .terrain import KINDS

SIZE = 200.0                                  # m
START = (-52.0, 5.0, 0.0)                     # x, y (m), heading (rad)
ASPHALT = (-62.0, -42.0, 60.0, 27.0)          # x0, y0, x1, y1
SOFT = 3.0                                    # m: over so far a shape comes up out of the flat
HILL = (-15.0, 66.0, 34.0, 4.5)               # x, y, how far it reaches, height
ROAD = ((-56.0, 24.0), (-62.0, 40.0), (-56.0, 56.0), (-38.0, 65.0), (-15.0, 66.0), (8.0, 63.0), (28.0, 52.0), (38.0, 38.0), (40.0, 24.0))
ROAD_WIDE = 7.0
WAVES = (64.0, -50.0, 97.0, 45.0)             # the wavy field
WAVE_HIGH, WAVE_LONG = 0.10, 7.0              # m: from the middle to the top, from top to top
SLOPE = (-50.0, -86.0, 50.0, -50.0)           # the side slope: it climbs from its upper edge on the map to its lower one
SLOPE_FLAT, SLOPE_DEG = 6.0, 8.5              # m of rounding above and below, degrees in between
EIGHT = (0.0, -19.0, 40.0)                    # middle, from there to its far ends
LINE = 0.15                                   # m, how wide a painted line is
BAY = (40.0, 12.0, 16.0, 4.5)                 # middle, length, width of the parking bay
DECK_AT = (2.0, 17.0)                         # where the first ramp begins, the deck's middle line
RAMP, FLAT, HIGH, DECK_WIDE = 5.0, 9.6, 0.5, 4.6      # m: a ramp, the planks between them, the deck's height and width
PLANK = 0.4                                   # m
CONE_HIGH = 0.5

YARD = 128.0                                  # m: the flat yard, one tile
YARD_EIGHT = (0.0, -19.0, 34.0)
YARD_BAY = (34.0, 14.0, 16.0, 4.5)


def _ease(v):
    """0 below 0, 1 above 1, smooth between."""
    v = np.clip(v, 0.0, 1.0)
    return v * v * (3.0 - 2.0 * v)


def _within(x, y, box, soft: float = SOFT):
    """1 inside a box, 0 from ``soft`` m outside its edge inwards."""
    x0, y0, x1, y1 = box
    return _ease((x - x0) / soft) * _ease((x1 - x) / soft) * _ease((y - y0) / soft) * _ease((y1 - y) / soft)


def heights(x, y) -> np.ndarray:
    """The ground's height (m) at places."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    hx, hy, reach, high = HILL
    r = np.hypot((x - hx) / 1.5, y - hy) / reach                        # (longer along the road than across it)
    z = high * np.where(r < 1.0, 0.5 + 0.5 * np.cos(math.pi * np.minimum(r, 1.0)), 0.0)
    a = 2.0 * math.pi / WAVE_LONG
    z = z + _within(x, y, WAVES, 8.0) * WAVE_HIGH * np.sin(a * x + 0.35 * np.sin(0.21 * y)) * np.cos(0.6 * a * y)
    x0, y0, x1, y1 = SLOPE
    down = np.clip(y1 - y, 0.0, y1 - y0)                                # m into the slope
    f, k = SLOPE_FLAT, math.tan(math.radians(SLOPE_DEG))
    up = k * np.where(down < f, down * down / (2 * f), down - f / 2)    # it bends up, then climbs evenly
    top = k * ((y1 - y0) - f)
    up = np.where(down > (y1 - y0) - f, top - k * ((y1 - y0) - down) ** 2 / (2 * f), up)
    ends = _ease((x - (x0 - 18.0)) / 18.0) * _ease(((x1 + 18.0) - x) / 18.0)
    behind = _ease((y - (y0 - 14.0)) / 14.0)                             # … and falls behind its top to the ground's edge
    return z + up * ends * np.where(y < y0, behind, 1.0)


def _off_way(x, y, way) -> np.ndarray:
    """m from places to a polyline."""
    p = np.array(way, float)
    best = np.full(np.shape(x), np.inf)
    for (ax, ay), (bx, by) in zip(p[:-1], p[1:]):
        dx, dy = bx - ax, by - ay
        t = np.clip(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0.0, 1.0)
        best = np.minimum(best, np.hypot(x - ax - t * dx, y - ay - t * dy))
    return best


def smooth(way, n: int = 8) -> list:
    """A curve through points (Catmull-Rom), ``n`` pieces between two."""
    p = np.array(way, float)
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        for t in np.arange(n) / n:
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out + [tuple(p[-1])]


def shares(x, y) -> np.ndarray:
    """(8, …): how much of each kind of ground (in the order of ``terrain.KINDS``) lies at places; adds up to 1."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    order = list(KINDS)
    out = np.zeros((len(order), *np.shape(x)))
    left = np.ones(np.shape(x))

    def lay(kind, w):
        nonlocal left
        out[order.index(kind)] += left * w
        left = left * (1.0 - w)
    lay("asphalt", _within(x, y, ASPHALT, 1.0))
    lay("gravel", _ease((0.5 * ROAD_WIDE + 0.5 - _off_way(x, y, smooth(ROAD))) / 1.0))
    lay("sand", 0.9 * _within(x, y, SLOPE, 6.0))
    lay("mud", 0.5 * _within(x, y, WAVES, 8.0) * (0.5 + 0.5 * np.sin(0.9 * x) * np.cos(0.55 * y)))
    out[order.index("grass")] += left
    return out


# --------------------------------------------------------------------------------------------- lines, cones, deck

def eight(at=EIGHT, points: int = 192) -> list:
    """A figure of eight that begins and ends in its middle."""
    x, y, a = at
    q = [math.pi / 2 - 2 * math.pi * i / points for i in range(points + 1)]
    return [(x + a * math.cos(t) / (1 + math.sin(t) ** 2), y + a * math.sin(t) * math.cos(t) / (1 + math.sin(t) ** 2)) for t in q]


def _stripe(way, wide: float = LINE) -> tuple:
    """(points, faces) of a line as wide as ``wide`` along places."""
    p = np.array(way, float)
    go = np.gradient(p, axis=0)
    go /= np.linalg.norm(go, axis=1, keepdims=True)
    side = np.stack([-go[:, 1], go[:, 0]], 1) * wide / 2
    pts = np.stack([p + side, p - side], 1).reshape(-1, 2)
    return pts, [(2 * i + 1, 2 * i + 3, 2 * i + 2, 2 * i) for i in range(len(p) - 1)]


def lines(eight_at=EIGHT, bay=BAY, start=START) -> tuple:
    """(points (n, 2), faces): the eight, the bay and the box one starts in, painted."""
    ways = [eight(eight_at)]
    bx, by, long, wide = bay
    ways += [[(bx - long / 2, by + s * wide / 2), (bx + long / 2, by + s * wide / 2)] for s in (-1, 1)]
    ways.append([(bx + long / 2, by - wide / 2), (bx + long / 2, by + wide / 2)])
    sx, sy, _h = start
    ways += [[(sx - 9.0, sy + s * 4.2), (sx + 9.0, sy + s * 4.2)] for s in (-1, 1)]
    ways.append([(sx + 9.0, sy - 4.2), (sx + 9.0, sy + 4.2)])
    pts, faces, n = [], [], 0
    for w in ways:
        p, f = _stripe(w)
        pts.append(p)
        faces += [tuple(i + n for i in q) for q in f]
        n += len(p)
    return np.concatenate(pts), faces


def cones(bay=BAY) -> list:
    """Where the cones stand: along both sides of the bay and across its end."""
    bx, by, long, wide = bay
    out = [(bx - long / 2 + k * long / 4, by + s * (wide / 2 + 0.45)) for k in range(5) for s in (-1, 1)]
    return out + [(bx + long / 2 + 0.6, by + s * wide / 4) for s in (-1, 0, 1)]


def cone() -> tuple:
    """(points, faces, how many faces are the white band) of one cone on its foot; the band's faces are the last."""
    rings = ((0.0, 0.14), (0.20, 0.10), (0.34, 0.068), (CONE_HIGH, 0.03))
    n = 12
    pts = [(-0.17, -0.17, 0.0), (0.17, -0.17, 0.0), (0.17, 0.17, 0.0), (-0.17, 0.17, 0.0)]
    pts += [(px, py, 0.03) for px, py, _z in pts]
    faces = [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    base = len(pts)
    for z, r in rings:
        pts += [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), max(z, 0.03)) for k in range(n)]

    def band(i):
        return [(base + i * n + k, base + i * n + (k + 1) % n, base + (i + 1) * n + (k + 1) % n, base + (i + 1) * n + k)
                for k in range(n)]
    faces += band(0) + band(2) + [tuple(base + 3 * n + k for k in range(n))]
    return pts, faces + band(1), n


def plank_height(k: int, side: int) -> float:
    """How high plank ``k`` lies on one side (0 or 1): not level, not the same left and right, one stands up."""
    return HIGH + 0.012 * math.sin(2.4 * k + 1.9 * side) + 0.008 * math.sin(5.1 * k + 0.7 * side) + (0.03 if k == 11 else 0.0)


def deck() -> tuple:
    """(points, faces): two ramps and the planks between them, closed all round."""
    x0, y0 = DECK_AT
    planks = int(round(FLAT / PLANK))
    pts, faces = [], []
    for side in (0, 1):
        a, b = (y0 - DECK_WIDE / 2, y0) if side == 0 else (y0, y0 + DECK_WIDE / 2)
        tops = [(x0, 0.0), (x0 + RAMP, plank_height(0, side))]
        for k in range(planks):
            x = x0 + RAMP + k * PLANK
            tops += [(x + (0.006 if k else 0.0), plank_height(k, side)), (x + PLANK - (0.006 if k < planks - 1 else 0.0),
                                                                          plank_height(k, side))]
        tops.append((x0 + 2 * RAMP + FLAT, 0.0))
        tops = [q for i, q in enumerate(tops) if i == 0 or q[0] > tops[i - 1][0] + 1e-9]
        n = len(pts)
        for x, z in tops:
            pts += [(x, a, z), (x, b, z), (x, a, -0.05), (x, b, -0.05)]
        for i in range(len(tops) - 1):
            p, q = n + 4 * i, n + 4 * i + 4
            faces += [(p, q, q + 1, p + 1), (p + 2, q + 2, q, p), (p + 1, q + 1, q + 3, p + 3)]
    return pts, faces
