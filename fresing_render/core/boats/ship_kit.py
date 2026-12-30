"""What several modules of a ship draw alike (task 0890a; no Blender): guards, stairs, windows, lattice, hinged covers, lamps. Metres; a module's own coordinates.

What is repeated goes into ``Model.many`` as a unit (``ship_parts/units.py``): ``guard``, ``windows``, ``doors`` give such lists, so a rail of
200 m is one short shape and 100 places.
"""
from __future__ import annotations

import math

import manifold3d as m3
import numpy as np

from ..vehicles.kit import part, rbox, tube
from . import fit as F
from .cabin import ccw
from .hull import arrays

E = np.array
PANEL = 2.0                                                            # m of one length of rail
FLOOR = 2.9                                                            # m from floor to floor on a big ship


def light() -> bool:
    return F.light()


def slab(name, mat, x0, x1, y0, y1, z0, z1, r=.02, node="body", seg=1):
    """A block by its six sides."""
    return rbox(name, mat, (x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), 0 if light() else min(r, .4 * min(x1 - x0, y1 - y0, z1 - z0)), 0 if light() else seg, node)


def plate(name, mat, outline, z0, z1, node="body"):
    """An outline [(x, y)] from z0 to z1."""
    V, T = arrays(m3.CrossSection([ccw(outline)]).extrude(z1 - z0).translate([0, 0, z0]))
    return part(name, mat, V, T, 30, node)


def side(name, mat, outline, y0, y1, node="body"):
    """An outline [(x, z)] seen from the side, from y0 to y1."""
    P = ccw(outline)
    M = m3.CrossSection([P]).extrude(y1 - y0).rotate([90, 0, 0]).translate([0, y1, 0])
    V, T = arrays(M)
    return part(name, mat, V, T, 30, node)


def guard(path, h=1.1) -> list:
    """A rail along a path: units of two metres, the last one overlapping where the length does not go up in them."""
    if light():
        return []
    P, two, one = E(path, float), [], []
    for a, b in zip(P, P[1:]):
        L = float(np.hypot(*(b - a)[:2]))
        w = PANEL if L >= PANEL else 1.0
        if L < 1.0:
            continue
        n = max(1, math.ceil(L / w - .02))
        t = np.minimum(np.arange(n) * w + w / 2, L - w / 2) / L
        Q = a + (b - a) * t[:, None]
        if n > 1 and n * w > L + .02:                                  # the overlapping one 5 mm aside: two pipes in exactly one place come out striped in the sun
            Q[-1] += E([-(b - a)[1] / L, (b - a)[0] / L, -.8]) * .005
        (two if w == PANEL else one).extend((*q, math.atan2(b[1] - a[1], b[0] - a[0])) for q in Q)
    return [("rail", {"long": w, "high": h}, got) for w, got in ((PANEL, two), (1.0, one)) if got]


def windows(a, b, z, w=.9, h=1.1, step=2.4, side=1.2, kind="square") -> list:
    """Windows along a wall from a to b (level; seen from outside a is on the left): the unit at even steps, ``side`` metres from the wall's ends."""
    a, b = E(a, float), E(b, float)
    L = float(np.hypot(*(b - a)))
    n = int((L - 2 * side) / step) + 1
    if L < 2 * side or n < 1 or light():
        return []
    t = (np.arange(n) - (n - 1) / 2) * step / L + .5
    turn = math.atan2(-(b - a)[0], (b - a)[1])                         # outwards
    return [("window", {"wide": w, "high": h, "kind": kind}, [(*(a + (b - a) * q), z, turn) for q in t])]


def door(at, turn) -> list:
    return [] if light() else [("door", {}, [(*at, turn)])]


def gather(many) -> list:
    """Equal units together."""
    out = {}
    for i, own, P in many:
        out.setdefault((i, tuple(sorted(own.items()))), []).extend(tuple(float(c) for c in q) for q in P)
    return [(i, dict(own), P) for (i, own), P in out.items()]


def stair(a, b, w=.9) -> list:
    """A flight of steps from a up to b."""
    a, b = E(a, float), E(b, float)
    d = b - a
    s = E([-d[1], d[0], 0]) / max(1e-6, np.hypot(d[0], d[1])) * w / 2
    out = [tube("STAIR", "house", [a + k * s, b + k * s], .05, 4) for k in (-1, 1)]
    if not light():
        few = F.LEVEL[0] == "near"                                       # (at Normal every third step and the upper rail)
        n = max(2, int(d[2] / (.69 if few else .23)))
        turn = math.degrees(math.atan2(d[1], d[0]))
        for k in range(1, n):
            out += F.turned([rbox("STEP", "deck", (.24, w, .03), (0, 0, 0), 0, 0)], z=turn, t=a + d * k / n)
        out += [tube("STAIR RAIL", "rail", [a + k * s + E([0, 0, q]), b + k * s + E([0, 0, q])], .02, 3 if few else 5) for k in (-1, 1) for q in ((1.0,) if few else (.5, 1.0))]
        m = max(1, round(float(np.linalg.norm(d)) / (7.0 if few else 1.5)))
        out += [tube("STAIR RAIL", "rail", [a + k * s + d * t, a + k * s + d * t + E([0, 0, 1.0])], .02, 3 if few else 5, caps=False) for k in (-1, 1) for t in np.linspace(.03, .97, m + 1)]
    return out


def lattice(name, mat, a, b, w0, w1, bays, r=.12, node="body", up=(0, 0, 1)) -> list:
    """A lattice boom from a to b: four chords, ``w0`` / ``w1`` = its breadth and height at both ends ((wide, high) or one number), braces."""
    a, b = E(a, float), E(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    s = np.cross(E(up, float), d)
    s /= np.linalg.norm(s)
    v = np.cross(d, s)
    w0, w1 = (w if isinstance(w, (tuple, list)) else (w, w) for w in (w0, w1))
    n = 5 if light() else 8
    t = np.linspace(0, 1, (max(2, bays // 3) if light() else bays) + 1)

    def at(q, i, k):
        w, h = (w0[j] * (1 - q) + w1[j] * q for j in (0, 1))
        return a + (b - a) * q + s * i * w / 2 + v * k * h / 2
    out = [tube(name, mat, [at(0, i, k), at(1, i, k)], r, n, node) for i in (-1, 1) for k in (-1, 1)]
    for j, (p, q) in enumerate(zip(t, t[1:])):
        f = 1 if j % 2 else -1
        for i in (-1, 1):
            out.append(tube(name, mat, [at(p, i, -f), at(q, i, f)], r * .5, 4 if light() else 6, node))
            out.append(tube(name, mat, [at(p, -f, i), at(q, f, i)], r * .5, 4 if light() else 6, node))
    return out


def hazard(name, x0, x1, y, z0, z1, n=6) -> list:
    """Yellow and black blocks along an edge."""
    if light():
        return [slab(name, "yellow", x0, x1, y - .02, y + .02, z0, z1)]
    x = np.linspace(x0, x1, n + 1)
    return [slab(name, "yellow" if k % 2 else "black", a, b, y - .02, y + .02, z0, z1, 0) for k, (a, b) in enumerate(zip(x, x[1:]))]


def moved_many(many, d) -> list:
    return [(i, own, [(x + d[0], y + d[1], z + d[2], a) for x, y, z, a in P]) for i, own, P in many]
