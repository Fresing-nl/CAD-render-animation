"""What the parts of a transporter are drawn with (task 0889a): the trucks' ``Bench`` and a few shapes of steelwork – boxes with holes you look
through, rows of bolts, hoses that hang, painted numbers. In a bed's own coordinates z = 0 is its top."""
from __future__ import annotations

import math

import manifold3d as m3
import numpy as np

from ..chassis._kit import Bench                                                              # noqa: F401
from ..kit import FRONT, SIDE, TOP, bar, circle, cross, join, part, plate, prism, rbox, rect, revolve, rounded, solid, tube      # noqa: F401
from ..spmt import TYPES, end_free, swing, web_half                                                     # noqa: F401
from ..wheels import nut, ring_of                                                             # noqa: F401

BED, FRAME, STEEL = "body", "frame_grey", "steel"              # the bed's paint, what hangs under it, bare metal
CAPS = ("mark_green", "red_hose", "yellow_hose", "alu", "black")


def _inset(P, d):
    """An outline moved ``d`` to its inside (to the left of the way it runs), point for point."""
    a, b = P - np.roll(P, 1, 0), np.roll(P, -1, 0) - P
    n0, n1 = (np.stack([-e[:, 1], e[:, 0]], 1) / (np.linalg.norm(e, axis=1, keepdims=True) + 1e-12) for e in (a, b))
    m = n0 + n1
    return P + d * m / np.maximum(.5, (m * n0).sum(1, keepdims=True))


def slab(name, mat, outline, frame, w0, w1, bevel=0.0, holes=(), sides=1, node="body"):
    """A plate with holes and broken edges for few triangles: every point of its outline is used once per edge. ``sides``: 1 = only the face at
    ``w1`` has broken edges, −1 = only the one at ``w0``, 2 = both. (``kit.plate`` rounds the edge's corners as well: three times the triangles.)"""
    rings = []
    for k, o in enumerate((outline, *holes)):
        P = np.asarray(o, float)[:, :2]
        P = P[np.linalg.norm(P - np.roll(P, 1, 0), axis=1) > 1e-6]
        area = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
        rings.append(P if (area > 0) == (k == 0) else P[::-1])
    n = sum(map(len, rings))
    flat, thin = np.concatenate(rings), np.concatenate([_inset(P, bevel) for P in rings]) if bevel else None
    cap = np.asarray(m3.triangulate([p.astype(float) for p in rings], -1.0), int)
    s = 1 if w1 > w0 else -1
    rows = []
    if bevel and sides in (-1, 2):
        rows += [(thin, w0), (flat, w0 + s * bevel)]
    else:
        rows.append((flat, w0))
    if bevel and sides in (1, 2):
        rows += [(flat, w1 - s * bevel), (thin, w1)]
    else:
        rows.append((flat, w1))
    V = np.concatenate([np.concatenate([p, np.full((n, 1), w)], 1) for p, w in rows])
    nxt = np.concatenate([np.roll(np.arange(len(P)), -1) + o for P, o in zip(rings, np.cumsum([0, *map(len, rings[:-1])]))])
    i = np.arange(n)
    T = [cap[:, ::-1], cap + n * (len(rows) - 1)]
    for r in range(len(rows) - 1):
        a, b = r * n, (r + 1) * n
        T += [np.stack([a + i, a + nxt, b + nxt], 1), np.stack([a + i, b + nxt, b + i], 1)]
    T = np.concatenate(T)
    if (np.linalg.det(frame) > 0) != (s > 0):
        T = T[:, ::-1]
    return part(name, mat, V @ np.asarray(frame).T, T, 50, node)



_STROKES = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg"}


def figure(n: str, h: float) -> list:
    """The outlines of one stencilled figure, its middle at 0: slanted strokes with cut corners and the stencil's bridges."""
    w, s, out = h * .56, h * .17, []
    x0, x1, y0, y1, e, c = -w / 2, w / 2, -h / 2, h / 2, h * .025, h * .11
    on, sharp = _STROKES[n], {"a": "bf", "d": "ce"}
    lean = np.array([[1, 0], [.12, 1]])
    if n == "1":
        return [np.array([(-s * .1, y0), (s * .9, y0), (s * .9, y1), (s * .1, y1), (-s * 1.5, y1 - h * .17), (-s * 1.5, y1 - h * .34), (-s * .1, y1 - h * .22)]) @ lean]
    for k in on:
        if k in "ad":                                               # top or bottom: its corners are cut where a stroke goes on round them
            y, i, d = (y1, y1 - s, -c) if k == "a" else (y0, y0 + s, c)
            r, l = (q in on for q in sharp[k])
            o = [(x0, i), *(((x0, y + d), (x0 + c, y)) if l else ((x0, y),)), *(((x1 - c, y), (x1, y + d)) if r else ((x1, y),)), (x1, i)]
        else:
            o = {"g": [(x0 + s + e, -s / 2), (x1 - s - e, -s / 2), (x1 - s - e, s / 2), (x0 + s + e, s / 2)], "b": [(x1 - s, e), (x1, e), (x1, y1 - s - e), (x1 - s, y1 - s - e)],
                 "c": [(x1 - s, y0 + s + e), (x1, y0 + s + e), (x1, -e), (x1 - s, -e)], "f": [(x0, e), (x0 + s, e), (x0 + s, y1 - s - e), (x0, y1 - s - e)],
                 "e": [(x0, y0 + s + e), (x0 + s, y0 + s + e), (x0 + s, -e), (x0, -e)]}[k]
        out.append(np.array(o) @ lean)
    return out


def hollow(name, mat, outline, holes=(), wall=.016, x0=0.0, x1=1.0, side=()):
    """A long box: ``outline`` [(y, z)] along x from x0 to x1, hollow, open at its ends; ``side`` = outlines (x, z) cut through from side to side."""
    cs = cross(outline)
    M = prism(cs, FRONT, x0, x1) - prism(cs.offset(-wall), FRONT, x0 - .1, x1 + .1)
    for h in side:
        M = M - prism(cross(h), SIDE, -3.0, 3.0)
    return solid(name, mat, M, 30)


def bolts(name, places, look, r=.012, h=.012, mat="steel"):
    """Bolt heads at ``places``, looking ``look`` ("x", "-x", "y", "-y", "z", "-z")."""
    one = nut(r * 1.8, h, mat)                                       # its axis along y
    turn = {"y": np.eye(3), "-y": np.diag([1., -1, 1]), "z": np.array([[1., 0, 0], [0, 0, -1], [0, 1, 0]]), "-z": np.array([[1., 0, 0], [0, 0, 1], [0, -1, 0]]),
            "x": np.array([[0., 1, 0], [-1, 0, 0], [0, 0, 1]]), "-x": np.array([[0., -1, 0], [1, 0, 0], [0, 0, 1]])}[look]
    return join([one.moved(turn, p) for p in places], name)


def hang(a, b, down, n=7) -> list:
    """A hose from a to b that hangs ``down`` metres in its middle."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    s = np.linspace(0, 1, n)
    P = a + (b - a) * s[:, None]
    P[:, 2] -= down * 4 * s * (1 - s)
    return P.tolist()


def ring(cx, cy, r, n, start=0.0):
    a = np.radians(start) + 2 * math.pi * np.arange(n) / n
    return [(cx + r * math.cos(t), cy + r * math.sin(t)) for t in a]


def knee(t) -> list:
    """The front edge of the bent arm from the turntable to its hinge, (x, z) from the turntable's middle on the bed's top."""
    top, px, pz = -t.edge, t.ahead, -t.hinge
    return [(.292, top), (.318, top - .05), (px * .5 + .186, (top + pz) / 2 + .10), (px + .050, pz + .135)]
