"""What the buses are made with (task 0888b; no Blender). How to go from photos to a bus: ``tasks/0888/BUS-WAY.md``.

A bus is laid out from tiles (``bus_space.py``). Its **ends** – front and rear – are curved: ``End`` = the skin of a van (``van_kit.Form`` and its
``Sheet``), cut off where the sides begin, so all the van's words work on it: panes, sunk lamps, pressings, joints. Its **sides** are flat: ``Tile`` =
a bench that lays pieces of sheet with a turned edge, a real joint between them and something dark behind it. The roof's edge is worked out by the same rule
as the ends' (``shoulder``), so the three meet without a step.

Metres; x forward, y left, z up from the road. A tile is drawn on the left: its front end x = 0, back to ``-v.length``, its face y = ``v.half``.
The rear is drawn as if it were a front (x = 0 where the sides end, +x backwards) and turned round at the end (``End.done(turn=True)``).
"""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from .bus_parts._kit import Wall, flat                                                  # noqa: F401
from .kit import (LEVEL, Model, Part, add_lips, bar, circle, cross, cutter, loops, m3, part, plate, rbox, rect, revolve, rounded, smoothstep, tube, weld, FRONT, SIDE, TOP)      # noqa: F401
from .modular import swapped
from .parts import bowl, dress, fr_badge, lamp_box, lamp_over, number_plate, piece, resample, round_lamp, tagged                                        # noqa: F401
from .van_kit import Cut, Form, Pressed, Sheet, Van, curve, fewer, grown, grown_cut, halves, less, poly_sd, sym, through        # noqa: F401

LOW = .685                              # the line between skirt and side of a city bus, metres above the road
SKIRT = "bumper"                        # what the skirt, the arches and the bumpers are painted with (the second colour)
JOINT = .008                            # a joint between two pieces of sheet
GLUED = .012                            # … between two panes
BEHIND = .024                           # how far behind the face the dark of a joint lies
ROUND = 1.24                            # as ``van_kit._round``: a corner of radius r begins this much earlier


# --------------------------------------------------------------------------------------------- what all pieces of one bus share
def tuck(z, skirt=.29):
    """How far the side goes in at its lower edge."""
    return -.018 * np.clip((skirt + .11 - np.asarray(z, float)) / .11, 0, 1.1) ** 2


def shoulder(half, top, r=.30, fall=.012, n=9, inner=None):
    """The roof's edge from the side up to ``inner`` (metres from the middle) as (y, z): the same line ``Form`` has with these numbers."""
    R = r * ROUND
    t = np.linspace(0, math.pi / 2, 60)
    y, z = half - R + R * np.cos(t) ** .8, top - R + R * np.sin(t) ** .8
    P = np.stack([y, z - fall * y * y], 1)
    if inner is not None and inner < P[-1, 0]:
        P = np.concatenate([P, [(inner, top - fall * inner * inner)]])
    elif inner is not None:
        k = int(np.argmax(P[:, 0] < inner))
        s = (P[k - 1, 0] - inner) / (P[k - 1, 0] - P[k, 0])
        P = np.concatenate([P[:k], [P[k - 1] + s * (P[k] - P[k - 1])]])
    a = np.concatenate([[0], np.cumsum(np.abs(np.diff(np.unwrap(np.arctan2(*np.gradient(P, axis=0).T)))))])
    a = a + np.linspace(0, .25 * max(a[-1], .1), len(a))                                      # even in angle, a little in length
    q = np.linspace(0, a[-1], n)
    return np.stack([np.interp(q, a, P[:, 0]), np.interp(q, a, P[:, 1])], 1)


# --------------------------------------------------------------------------------------------- the sides
class Tile(Wall):
    """A bay, a door, a post, an arch: pieces of flat sheet in the bus's side."""
    def sheet(self, name, mat, outline, out=0.0, holes=(), gap=JOINT, r=.003, depth=.016, node="body", lip=True, low=False, look=1):
        """A piece of sheet: ``outline`` (x, z) less ``holes``, half the joint left free all round, its edge turned in. ``out`` = metres outside the bus's
        face; ``low`` = its lower edge goes in as the skirt does; ``look`` -1: it is seen from inside."""
        c = cross(outline)
        for h in holes:
            c = c - (h if isinstance(h, m3.CrossSection) else cross(h))
        near = self.near
        lip = lip and near
        if near and gap:
            c = c.offset(-(gap / 2 + (r if lip else 0)), m3.JoinType.Miter, 2.0)
        if not near:
            c = c.simplify(.006)
        if c.is_empty():
            return None
        y, rows = self.v.half + out, [c]
        if low and near:
            z0 = self.v.skirt
            cuts = [z0 - .05, z0 + .02, z0 + .05, z0 + .11, 9.0] if self.v.close else [z0 - .05, z0 + .04, z0 + .11, 9.0]
            rows = [q for a, b in zip(cuts, cuts[1:]) if not (q := c ^ cross(rect(-9, a, 9, b, 0, 1))).is_empty()]
        V, T, n = [], [], 0
        for q in rows:
            polys = q.to_polygons()
            V.append(np.concatenate([np.asarray(p, float) for p in polys]))
            T.append(np.asarray(m3.triangulate(polys), int) + n)
            n += len(V[-1])
        U, T = np.concatenate(V), np.concatenate(T)
        P = np.stack([U[:, 0], np.full(len(U), y), U[:, 1]], 1)
        N = np.tile([0, 1.0, 0], (len(P), 1))
        if low:
            z = U[:, 1]
            P[:, 1] += tuck(z, self.v.skirt)
            s = (tuck(z + 1e-3, self.v.skirt) - tuck(z - 1e-3, self.v.skirt)) / 2e-3
            N = np.stack([0 * s, np.ones(len(s)), -s], 1) / np.sqrt(1 + s * s)[:, None]
        if len(rows) > 1:
            key = np.round(P / 1e-5).astype(np.int64)
            _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
            P, N, T = P[first], N[first], inv.reshape(-1)[T]
        f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
        T = T[np.abs(f[:, 1]) > 1e-12]
        if f[:, 1].sum() * look < 0:
            T = T[:, ::-1]
        p = Part(name, mat, P, T, N * look, node)
        if lip:
            add_lips(p, r, depth, 2 if self.v.close else 1)
        self.add(p)
        return p

    def behind(self, x0, x1, z0, z1, holes=(), deep=BEHIND, mat="dark", node="body"):
        """The dark behind the joints."""
        if self.near:
            self.sheet("JOINT BACK", mat, rect(x1, z0, x0, z1, 0, 1), -deep, holes, 0, lip=False, node=node)

    def glazed(self, name, outline, clear, out=0.0, node="body", gap=GLUED, edge="frit", mat="pane"):
        """A pane glued on: clear inside ``clear`` (one or more outlines), black round it."""
        clear = [clear] if np.ndim(clear[0][0]) == 0 else clear
        for c in clear:
            self.sheet(name, mat, c, out, gap=0, lip=False, node=node)
        self.sheet(name + " EDGE", edge, outline, out, clear, gap, .0015, .006, node)

    def strip(self, name, mat, pts, section, node="body", closed=False, angle=35):
        """A moulding along points (x, z) on the face; ``section`` = [(out, across)]."""
        P = np.array([(x, self.v.half, z) for x, z in pts])
        self.add(bar(name, mat, P, section, [0, 1.0, 0], node, closed, angle))

    def ring(self, name, mat, outline, section, node="body", n=60):
        """A moulding all along an outline."""
        o = np.asarray(outline, float)
        self.strip(name, mat, resample(o, n) if n else o, section, node, True)


def box(x0, x1, z0, z1, r=.05, seg=4):
    """An outline from x0 back to x1."""
    return rect(x1, z0, x0, z1, r, seg if LEVEL[0] == "close" else max(2, seg // 2) if LEVEL[0] == "near" else 1)


# --------------------------------------------------------------------------------------------- the ends
class End(Van):
    """The front (or the rear, drawn as a front) of a bus while it is made."""
    def sheet(self, form: Form, pressed=None) -> Sheet:
        return Sheet(self, form, pressed, 0.0)

    def meet(self, half, top, name, reach=.24):
        """The roof's line at x = 0 made exactly the one the roof tiles have (``shoulder``), eased out over ``reach``: the pieces meet without a step."""
        line, c = resample(np.pad(shoulder(half, top, n=120, inner=0.0), ((0, 0), (0, 1))), 400, False)[:, :2], np.array([half - .50, top - .70])
        a = lambda y, z: np.arctan2(z - c[1], np.abs(y) - c[0])                                                 # noqa: E731
        V = np.concatenate([p.V for p in self.out if p.name == name])
        V = V[(np.abs(V[:, 0]) < .006) & (V[:, 2] > top - .40)]
        if len(V) < 4:
            return
        q, r = a(V[:, 1], V[:, 2]), np.hypot(np.abs(V[:, 1]) - c[0], V[:, 2] - c[1])
        i = np.digitize(q, np.linspace(q.min(), q.max(), 24))
        own = np.array([(q[k], r[k]) for b in np.unique(i) for k in [np.flatnonzero(i == b)[np.argmax(r[i == b])]]])      # the outermost: a turned edge lies further in
        own = own[np.argsort(own[:, 0])]
        t = a(*line.T)
        far = np.hypot(line[:, 0] - c[0], line[:, 1] - c[1])
        o = np.argsort(t)
        for p in self.out:
            on = (p.V[:, 0] < reach) & (p.V[:, 2] > top - .40)
            if on.any() and not p.name.endswith("BACK"):
                W, w = p.V[on], 1 - smoothstep(np.clip(p.V[on][:, 0] / reach, 0, 1))
                b = a(W[:, 1], W[:, 2])
                d = (np.interp(b, t[o], far[o]) - np.interp(b, *own.T)) * w * smoothstep(np.clip((W[:, 2] - top + .40) / .06, 0, 1))
                W[:, 1] += np.sign(W[:, 1]) * np.cos(b) * d
                W[:, 2] += np.sin(b) * d
                p.V = p.V.copy()
                p.V[on] = W

    def finish(self, limits, turn=False) -> Model:
        """``limits`` = triangles (close, near, light); ``turn`` = it is the rear: turned half round."""
        parts, lamps = fewer(self.out, self.level, limits[("close", "near", "light").index(self.level)]), self.lamps
        if turn:
            R = np.diag([-1.0, -1.0, 1.0])
            parts = [replace(p.moved(R), lamp=":".join((swapped(p.lamp.rpartition(":")[0]), p.lamp.rpartition(":")[2])) if p.lamp else "") for p in parts]
            other = {"left": "right", "right": "left"}
            lamps = [replace(q, name=swapped(q.name), at=(-q.at[0], -q.at[1], q.at[2]), aim=(-q.aim[0], -q.aim[1], q.aim[2]), function=other.get(q.function, q.function)) for q in lamps]
        return Model(parts, None, lamps)


def seen(outline, lo=-3.0, hi=3.0):
    """What lies in an outline (x, z) seen from the side, right through the bus."""
    return Cut(cutter(np.asarray(outline, float), SIDE, lo, hi))


def both(a: Cut, b: Cut) -> Cut:
    """What lies in both."""
    return Cut(lambda off=0.0: a(off) ^ b(off))


def nose(deep, top, points, skirt=.29):
    """The outline of an end's middle (x, z, corner radius, softness): ``points`` = [(metres behind the foremost, height, radius[, soft])] from the lower edge up to
    where the roof is flat; closed far behind the cut."""
    out = [(deep - q[0], *q[1:]) for q in points]
    return [*out, (-.35, top, .30), (-1.30, top, .30), (-1.50, top - .30, .30), (-1.50, skirt + .20, .10), (-1.35, skirt - .005, .08), (-.4, skirt - .005, .08)]


def sides(half, skirt=.29):
    """The half width up the height, as the tiles beside it have it."""
    z = np.linspace(skirt - .01, skirt + .13, 8)
    return [*((float(q), half + float(tuck(q, skirt))) for q in z), (skirt + .6, half), (9.0, half)]


# --------------------------------------------------------------------------------------------- letters of lamps
FONT = {"0": "01110100011001110101110011000101110", "1": "00100011000010000100001000010001110", "2": "01110100010000100010001000100011111", "3": "11111000100010000010000011000101110", "4": "00010001100101010010111110001000010",
        "5": "11111100001111000001000011000101110", "6": "00110010001000011110100011000101110", "7": "11111000010001000100010000100001000", "8": "01110100011000101110100011000101110", "9": "01110100011000101111000010001001100",
        "C": "01110100011000010000100001000101110", "e": "00000000000111010001111111000001110", "n": "00000000001011011001100011000110001", "t": "01000010001110001000010000100100110", "r": "00000000001011011001100001000010000",
        "u": "00000000001000110001100011001101101", "m": "00000000001101010101101011000110001", "H": "10001100011000111111100011000110001", "a": "00000000000111000001011111000101111", "v": "00000000001000110001100010101000100",
        "S": "01110100011000001110000011000101110", "i": "00100000000110000100001000010001110", "o": "00000000000111010001100011000101110", " ": "0" * 35}


def dots(text, pitch):
    """A text in lamps -> the middles of its dots (u to the right, v up), centred; each letter 5 by 7 doubled."""
    P, u = [], 0
    for c in text:
        q = np.array([int(k) for k in FONT[c]]).reshape(7, 5)
        w = [k for k in range(5) if q[:, k].any()] or [0, 1, 2]
        for r, k in np.argwhere(q):
            P += [(u + 2 * (k - w[0]) + a, 2 * (6 - r) + b) for a in (0, 1) for b in (0, 1)]
        u += 2 * (len(w) if c != " " else 2) + 2
    P = np.array(P, float)
    return (P - (P.max(0) + P.min(0)) / 2) * pitch


def sign(name, text, P, N, up, pitch=.0165, mat="lens_amber", size=.78):
    """Lamps that write a text, on a plane: ``P`` its middle, ``N`` where it looks, ``up``."""
    N, up = np.asarray(N, float), np.asarray(up, float)
    N = N / np.linalg.norm(N)
    x = np.cross(up, N)
    x = x / np.linalg.norm(x)
    z = np.cross(N, x)
    Q = dots(text, pitch)
    if LEVEL[0] == "light":                                                                    # from far: one lit line
        w, h = Q.max(0) + pitch / 2
        V = np.asarray(P, float) + np.array([(-w, -.3 * h), (w, -.3 * h), (w, .3 * h), (-w, .3 * h)]) @ np.stack([x, z])
        return Part(name, mat, V, np.array([[0, 1, 2], [0, 2, 3]]), np.tile(N, (4, 1)))
    h = pitch * size / 2
    c = np.array([(-h, -h), (h, -h), (h, h), (-h, h)])
    U = (Q[:, None] + c[None]).reshape(-1, 2)
    V = np.asarray(P, float) + U[:, :1] * x + U[:, 1:] * z
    i = 4 * np.arange(len(Q))
    T = np.concatenate([np.stack([i, i + 1, i + 2], 1), np.stack([i, i + 2, i + 3], 1)])
    return Part(name, mat, V, T, np.tile(N, (len(V), 1)))
