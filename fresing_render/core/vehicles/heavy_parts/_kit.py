"""What the parts of a transporter are drawn with (task 0889a): the trucks' ``Bench`` and a few shapes of steelwork – boxes with holes you look
through, rows of bolts, hoses that hang, painted numbers. In a bed's own coordinates z = 0 is its top."""
from __future__ import annotations

import math

import manifold3d as m3
import numpy as np

from ..chassis._kit import Bench                                                              # noqa: F401
from ..kit import FRONT, SIDE, TOP, bar, circle, cross, join, part, plate, prism, rbox, rect, revolve, rounded, solid, tube      # noqa: F401
from ..spmt import TYPES, end_free, reach, swing, web_half                                                     # noqa: F401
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



_FIGURES = {"0": [[(1, 1), (1, 1.75), (.78, 2), (.22, 2), (0, 1.75), (0, .25), (.22, 0), (.78, 0), (1, .25), (1, 1)]], "1": [[(.12, 1.55), (.58, 1.92), (.58, 0)]],
            "2": [[(0, 1.5), (0, 1.75), (.22, 2), (.78, 2), (1, 1.75), (1, 1.3), (.04, .25), (.04, 0), (1, 0)]], "4": [[(.72, 0), (.72, 2)], [(.55, 2), (0, .72), (0, .52), (1.12, .52)]],
            "3": [[(0, 1.6), (0, 1.78), (.22, 2), (.78, 2), (1, 1.78), (1, 1.24), (.8, 1.04), (.36, 1.04)], [(.8, 1.04), (1, .84), (1, .25), (.78, 0), (.22, 0), (0, .25), (0, .44)]],
            "5": [[(.96, 2), (.04, 2), (.04, 1.16), (.78, 1.16), (1, .92), (1, .25), (.78, 0), (.22, 0), (0, .25), (0, .44)]], "7": [[(0, 2), (1, 2), (.98, 1.8), (.36, 0)]],
            "6": [[(1, 1.56), (1, 1.75), (.78, 2), (.22, 2), (0, 1.75), (0, .25), (.22, 0), (.78, 0), (1, .25), (1, .9), (.78, 1.14), (.02, 1.14)]],
            "8": [[(.5, 1.05), (.8, 1.05), (.96, 1.25), (.96, 1.8), (.76, 2), (.24, 2), (.04, 1.8), (.04, 1.25), (.2, 1.05), (.5, 1.05)], [(.5, 1.05), (.8, 1.05), (1, .82), (1, .24), (.78, 0), (.22, 0), (0, .24), (0, .82), (.2, 1.05), (.5, 1.05)]]}


def figure(n: str, h: float) -> list:
    """One bold slanted figure as bands, its middle at 0: [(outer points, inner points)], a quad between each two."""
    turn = n == "9"
    lean, out = np.array([[1, 0], [.12, 1]]), []
    thick, w = h * .17, h * .56
    for line in _FIGURES["6" if turn else n]:
        P = (np.array(line, float) - [.5, 1]) * [w - thick, (h - thick) / 2] * (-1 if turn else 1)
        d = np.diff(P, axis=0)
        u = np.stack([-d[:, 1], d[:, 0]], 1) / np.linalg.norm(d, axis=1, keepdims=True)
        ring_ = np.allclose(P[0], P[-1])
        a, c = np.vstack([u[-1:] if ring_ else u[:1], u]), np.vstack([u, u[:1] if ring_ else u[-1:]])
        m = (a + c) / np.maximum(.6, ((a + c) * a).sum(1, keepdims=True))
        out.append(((P + m * thick / 2) @ lean, (P - m * thick / 2) @ lean))
    return out


def clipped(P, x0, y0, x1, y1):
    """A convex outline cut to a rectangle ([] = nothing of it lies inside)."""
    P = [tuple(q) for q in P]
    for ax, at, s in ((0, x0, 1), (0, x1, -1), (1, y0, 1), (1, y1, -1)):
        out = []
        for a, b in zip(P, P[1:] + P[:1]):
            da, db = s * (a[ax] - at), s * (b[ax] - at)
            if da >= 0:
                out.append(a)
            if da * db < 0:
                f = da / (da - db)
                out.append((a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])))
        P = out
        if len(P) < 3:
            return []
    return P


def slats(name, mat, box, slant, n, frame, w, lean=.55):
    """Slanting slats that fill a rectangle ``(x0, y0, x1, y1)`` to its edges, each leaning like a blind's; ``slant`` = how far they rise over its width."""
    x0, y0, x1, y1 = box
    step, V, T = (y1 - y0) / n, [], []
    k0 = math.floor(-abs(slant) / step) - 1
    for k in range(k0, n - k0):
        y = y0 + step * k + (0 if slant > 0 else 0)
        P = clipped([(x0, y), (x1, y + slant), (x1, y + slant + step * .86), (x0, y + step * .86)], x0, y0, x1, y1)
        if len(P) < 3:
            continue
        o = len(V)
        for x, z in P:
            V.append((x, z, w - lean * (z - (y + slant * (x - x0) / (x1 - x0)))))
        T += [(o, o + i, o + i + 1) for i in range(1, len(P) - 1)] + [(o, o + i + 1, o + i) for i in range(1, len(P) - 1)]
    return part(name, mat, np.array(V) @ np.asarray(frame).T, np.array(T), 20)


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
