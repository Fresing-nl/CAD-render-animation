"""Rails as true outlines (task 0904b): the cross-section of every row of ``rail_types.RAILS`` as points. No Blender.

The numbers are read off the dimensioned drawings listed in ``tasks/0904/REF-track.md`` part 1.1 (six flat-bottom rails, the
grooved 60R2 / 59R2, the crane rails' tables); a rail without a drawing takes the usual shape in its own main sizes. Metres;
``x`` across (+ = to the left of the track's direction), ``z`` up from the middle of the running surface, the points go round
once, anti-clockwise seen from the front (looking back along the track), beginning at the running surface's middle.

``outline(rail, level)`` -> ``Outline``: "close" (every fillet), "near" (the shape one sees from a few metres), "far" (a
rail's silhouette). ``band`` = where along the running surface a point lies, -1 … 1 over the head's width, 9 away from it: the
look draws the bright band with it.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from . import rail_types as RT

LEVELS = ("close", "near", "far")
LIP = 4.0                   # … on a grooved rail's lip: no wheel runs there, but vehicles do
OFF = 9.0                   # ``band`` of a point that is not on the running surface (minus on its minus side: no jump in between)


@dataclass(frozen=True)
class Drawing:
    """What a rail's drawing says beyond its main sizes, mm. ``flat``: how wide the middle arc (radius ``r0``) is; then
    ``r1``, the corner's ``r2``; the head's side leans outwards 1 : ``side``; the slope under the head 1 : ``under``, the two
    sides of it meeting ``deep`` under the top; ``foot_in`` / ``foot_out`` = the foot's slopes 1 : n (one slope where alike),
    the inner ones meeting ``rise`` above the foot; ``edge`` = its thickness at the edge. ``web_r``: the web's hollow."""
    flat: float = 20.0
    r0: float = 300.0
    r1: float = 80.0
    r2: float = 13.0
    side: float = 20.0
    under: float = 2.75
    deep: float = 0.0           # 0: from the rail's sizes
    foot_in: float = 2.75
    foot_out: float = 10.0
    rise: float = 30.0
    edge: float = 11.0
    chin: float = 3.0           # the head's lower corner
    neck: float = 14.0          # head to web
    knee: float = 16.0          # web to foot
    toe: float = 3.0


DRAWN = {
    "54E1": Drawing(20.02, 300, 80, 13, 20, 2.75, 49.4, 2.75, 10, 30.2, 11, 3, 14, 16, 3),
    "60E1": Drawing(20.46, 300, 80, 13, 20, 2.75, 51.0, 2.75, 14, 31.5, 11.5, 3, 18, 20, 4),
    "46E3": Drawing(23.02, 300, 80, 13, 16.5, 4.0, 42.5, 4.0, 4.0, 25.0, 10, 1.5, 6, 8, 3),
    "49E1": Drawing(15.27, 300, 80, 13, 17.2, 3.0, 51.5, 3.0, 7.8, 27.5, 10.5, 2, 7, 10, 3),
    "56E1": Drawing(11.79, 305, 80, 12.7, 20, 2.75, 49.21, 2.75, 10, 30.2, 11.2, 3, 8, 12, 3),
    "136RE": Drawing(31.75, 254, 31.75, 14.3, 40, 4.0, 49.21, 4.0, 4.0, 30.2, 11, 8, 19, 19, 1.6),
    "115RE": Drawing(28.0, 254, 31.75, 9.5, 40, 4.0, 42.86, 4.0, 4.0, 28.6, 11, 8, 19, 19, 1.6),
    "54E4": Drawing(15.27, 300, 80, 13, 20, 3.0, 55.0, 3.0, 10, 28.0, 11, 2, 8, 12, 3),
    "50E6": Drawing(15.0, 300, 80, 13, 20, 2.75, 49.0, 2.75, 10, 28.0, 10, 3, 10, 14, 3),
    "45E1": Drawing(11.79, 305, 80, 12.7, 20, 2.75, 46.0, 2.75, 10, 27.0, 10, 3, 8, 12, 3),
    "17": Drawing(12.0, 200, 40, 6.0, 40, 3.0, 24.0, 3.0, 3.0, 17.0, 5.0, 1.5, 4, 5, 1.5),
}
# the grooved rail, mm (the 60R type's drawing): the groove's depth, its walls 1 : 6, the lip's top so much lower than the
# rail's, the head in all, how far the web stands off the running head's middle
GROOVE_DEEP, GROOVE_WALL, LIP_LOW, HEAD_ALL, WEB_OFF = 47.0, 6.0, 6.0, 113.0, 6.7


@dataclass(frozen=True)
class Outline:
    """``p`` (n, 2): x, z (m), closed (the last point is not the first again). ``band`` (n,): see the module's text."""
    p: np.ndarray
    band: np.ndarray

    @property
    def area(self) -> float:
        x, z = self.p[:, 0], self.p[:, 1]
        return float(0.5 * (x * np.roll(z, -1) - np.roll(x, -1) * z).sum())


def _arc(cx, cz, r, a, b, n) -> list:
    """Points of a circle from angle ``a`` to ``b`` (0 = straight up, + = towards +x), both ends."""
    return [(cx + r * math.sin(a + (b - a) * k / n), cz + r * math.cos(a + (b - a) * k / n)) for k in range(n + 1)]


def _rounded(points, n: int) -> list:
    """``points`` = [(x, z, radius), …] of an open line: every inner corner rounded with its radius, ``n`` pieces each."""
    out = [points[0][:2]]
    for (ax, az, _), (bx, bz, r), (cx, cz, _) in zip(points, points[1:], points[2:]):
        u, v = np.array([ax - bx, az - bz]), np.array([cx - bx, cz - bz])
        lu, lv = float(np.hypot(*u)), float(np.hypot(*v))
        if r <= 0 or n < 1 or lu < 1e-9 or lv < 1e-9:
            out.append((bx, bz))
            continue
        u, v = u / lu, v / lv
        half = 0.5 * math.acos(max(-1.0, min(1.0, float(u @ v))))
        if half > 0.5 * math.pi - 1e-3:
            out.append((bx, bz))
            continue
        t = min(r / math.tan(half), 0.49 * lu, 0.49 * lv)
        r = t * math.tan(half)
        mid = (u + v) / np.linalg.norm(u + v)
        c = np.array([bx, bz]) + mid * (r / math.sin(half))
        a, b = np.array([bx, bz]) + u * t - c, np.array([bx, bz]) + v * t - c
        wa = math.atan2(a[1], a[0])
        turn = math.atan2(a[0] * b[1] - a[1] * b[0], float(a @ b))
        out += [tuple(c + r * np.array([math.cos(wa + turn * k / n), math.sin(wa + turn * k / n)])) for k in range(n + 1)]
    return out + [points[-1][:2]]


def _crown(d: Drawing, half: float, n) -> list:
    """The running surface from its middle to the head's side (mm): three arcs that run into each other, reaching
    ``half`` where the side begins to lean. ``n`` = how many pieces each arc gets."""
    end = 0.5 * math.pi - math.atan(1.0 / d.side)
    a1 = math.asin(0.5 * d.flat / d.r0)
    c1 = (0.0, -d.r0)
    p1 = (c1[0] + d.r0 * math.sin(a1), c1[1] + d.r0 * math.cos(a1))
    c2 = (p1[0] - d.r1 * math.sin(a1), p1[1] - d.r1 * math.cos(a1))

    def corner(a2):
        q = (c2[0] + d.r1 * math.sin(a2), c2[1] + d.r1 * math.cos(a2))
        return (q[0] - d.r2 * math.sin(a2), q[1] - d.r2 * math.cos(a2))
    lo, hi = a1, end
    for _ in range(60):
        a2 = 0.5 * (lo + hi)
        lo, hi = (a2, hi) if corner(a2)[0] + d.r2 * math.sin(end) < half else (lo, a2)
    c3 = corner(a2)
    return _arc(*c1, d.r0, 0.0, a1, n[0])[:-1] + _arc(*c2, d.r1, a1, a2, n[1])[:-1] + _arc(*c3, d.r2, a2, end, n[2])


def _half_flat_bottom(rail: RT.Rail, level: str) -> list:
    """Its right half from the running surface's middle down to the foot's middle, mm."""
    d = DRAWN.get(rail.id, Drawing(rise=0.19 * rail.height * 1000, edge=0.07 * rail.height * 1000))
    H, head, foot, web = (1000 * v for v in (rail.height, rail.head, rail.foot, rail.web))
    deep = d.deep or 0.31 * H
    crown = _crown(d, 0.5 * head, {"close": (2, 4, 6), "near": (1, 2, 3), "far": (1, 1, 1)}[level])
    # the side leans outwards down to the slope under the head
    x0, z0 = crown[-1]
    s, u = 1.0 / d.side, 1.0 / d.under                       # z = z0 - (x - x0) / s  meets  z = -deep + x u
    x = (z0 + x0 / s + deep) / (u + 1.0 / s)
    chin = (x, -deep + x * u)
    w = 0.5 * web
    neck = (w, -deep + w * u)
    fi, fo = 1.0 / d.foot_in, 1.0 / d.foot_out
    knee = (w, -H + d.rise - w * fi)
    # inner slope down from the middle, outer slope up from the edge: where they meet
    e = 0.5 * foot
    xb = (d.rise - d.edge - e * fo) / (fi - fo) if fi - fo > 1e-6 else e
    n = {"close": 3, "near": 1, "far": 0}[level]
    line = [(*crown[-1], 0.0), (*chin, d.chin), (*neck, d.neck), (*knee, d.knee)]
    if w + 2 < xb < e - 2:
        line.append((xb, -H + d.rise - xb * fi, 20.0 if level == "close" else 0.0))
    top = -H + max(d.rise - e * fi if fi - fo <= 1e-6 else d.edge, 4.0)
    line += [(e, top, d.toe), (e, -H, min(d.toe, 2.0)), (0.0, -H, 0.0)]
    if level == "far":
        return [crown[0], (0.4 * head, crown[2][1]), crown[-1], chin, neck, knee, (e, top), (e, -H), (0.0, -H)]
    pts = _rounded(line, n)
    return crown[:-1] + pts


def _grooved(rail: RT.Rail, level: str) -> tuple:
    """A grooved rail (mm): the running head outside, the groove and the lip towards the track's middle (here + x)."""
    H, head, foot, web, wide = (1000 * v for v in (rail.height, rail.head, rail.foot, rail.web, rail.groove))
    n = {"close": 4, "near": 2, "far": 1}[level]
    h = 0.5 * head
    left, right = -h, HEAD_ALL - h                               # the head's outer side, the lip's outer side
    if level == "far":
        top = [(0.0, 0.0), (-h, -4.0), (-h, -33.0), (-WEB_OFF - 0.5 * web, -44.0)]
        bot = [(-WEB_OFF - 0.5 * web, -H + 16.0), (-0.5 * foot - WEB_OFF, -H + 9.0), (-0.5 * foot - WEB_OFF, -H),
               (0.5 * foot - WEB_OFF, -H), (0.5 * foot - WEB_OFF, -H + 9.0), (-WEB_OFF + 0.5 * web, -H + 16.0)]
        rest = [(-WEB_OFF + 0.5 * web, -62.0), (right, -50.0), (right, -LIP_LOW), (h + wide, -LIP_LOW),
                (h + wide - 6.0, -GROOVE_DEEP), (h + 6.0, -GROOVE_DEEP), (h, -6.0)]
        pts = top + bot + rest
    else:
        g = GROOVE_DEEP / GROOVE_WALL
        line = [(0.0, 0.0, 0.0), (left, -1.0, 9.0), (left, -33.0, 5.0), (-WEB_OFF - 0.5 * web, -44.0, 8.0),
                (-WEB_OFF - 0.5 * web, -H + 15.0, 10.0), (-0.5 * foot - WEB_OFF, -H + 8.0, 3.0), (-0.5 * foot - WEB_OFF, -H, 1.5),
                (0.5 * foot - WEB_OFF, -H, 1.5), (0.5 * foot - WEB_OFF, -H + 8.0, 3.0), (-WEB_OFF + 0.5 * web, -H + 15.0, 10.0),
                (-WEB_OFF + 0.5 * web, -63.0, 8.0), (right, -50.0, 8.0), (right, -LIP_LOW, 3.0), (h + wide, -LIP_LOW, 3.0),
                (h + wide - g, -GROOVE_DEEP, 10.0), (h + g, -GROOVE_DEEP, 10.0), (h, -1.5, 10.0), (0.0, 0.0, 0.0)]
        pts = _rounded(line, n)[:-1]
    band = [x / h if z > -7.0 and abs(x) <= h + 0.01 else LIP if x > h + wide - 0.01 and z > -LIP_LOW - 3.0 else math.copysign(OFF, x) for x, z in pts]
    return pts, band


def _crane(rail: RT.Rail, level: str) -> list:
    H, head, foot, web = (1000 * v for v in (rail.height, rail.head, rail.foot, rail.web))
    n = {"close": 4, "near": 2, "far": 0}[level]
    line = [(0.0, 0.0, 0.0), (0.5 * head, 0.0, 8.0), (0.5 * head, -0.38 * H, 3.0), (0.5 * web, -0.46 * H, 10.0),
            (0.5 * web, -H + 24.0, 14.0), (0.5 * foot, -H + 10.0, 3.0), (0.5 * foot, -H, 1.0), (0.0, -H, 0.0)]
    return _rounded(line, n)


@lru_cache(maxsize=None)
def outline(rail_id: str, level: str = "close") -> Outline:
    """The outline of a row of ``RAILS``. A grooved rail's groove lies at + x: mirror it (``mirrored``) for the rail whose
    track middle is at - x."""
    rail = RT.need(RT.RAILS, rail_id, "rail")
    if level not in LEVELS:
        raise ValueError(level)
    if rail.groove > 0:
        pts, band = _grooved(rail, level)
    else:
        half = _crane(rail, level) if rail_id.startswith("A") else _half_flat_bottom(rail, level)
        pts = [half[0]] + [(-x, z) for x, z in half[1:-1]] + [half[-1]] + half[-2:0:-1]
        h = 500.0 * rail.head
        low = -0.09 * 1000 * rail.height
        band = [x / h if z > low else math.copysign(OFF, x) for x, z in pts]
    p = np.array(pts, float) / 1000.0
    keep = np.linalg.norm(p - np.roll(p, 1, 0), axis=1) > 1e-6
    p, band = p[keep], np.array(band, float)[keep]
    for a in (p, band):
        a.setflags(write=False)
    return Outline(p, band)


def mirrored(o: Outline) -> Outline:
    """The outline for the other rail of a track (still anti-clockwise)."""
    p, b = o.p[::-1] * (-1.0, 1.0), -o.band[::-1]
    return Outline(np.roll(p, 1, 0), np.roll(b, 1))
