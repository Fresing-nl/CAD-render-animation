"""What the lifts are drawn with (task 0899a; no Blender): a ``Bench`` that keeps every part under the name of what it moves with, few triangles per piece,
and the sums of what moves – cylinders between two eyes, scissors, ropes and hoses that keep their length. Metres; x = the way a vehicle drives in, y left, z up.

``Bench.level``: "close" (whatever one sees at 1 – 5 m), "near", "light". ``b.close`` / ``b.near`` say whether small things are worth making.
"""
from __future__ import annotations

import contextlib
import math
from dataclasses import dataclass

import manifold3d as m3
import numpy as np

from ..vehicles import kit
from ..vehicles.kit import FRONT, SIDE, TOP, Part, circle, join, part, rect, rounded              # noqa: F401

LEVELS = {"close": 40000, "near": 8000, "light": 800}


def _inset(P, d):
    a, b = P - np.roll(P, 1, 0), np.roll(P, -1, 0) - P
    n0, n1 = (np.stack([-e[:, 1], e[:, 0]], 1) / (np.linalg.norm(e, axis=1, keepdims=True) + 1e-12) for e in (a, b))
    m = n0 + n1
    return P + d * m / np.maximum(.5, (m * n0).sum(1, keepdims=True))


def slab(name, mat, outline, frame, w0, w1, bevel=0.0, holes=(), node="body", angle=50):
    """An outline (with holes) given a thickness from ``w0`` to ``w1`` along the frame's depth, both faces with broken edges."""
    rings = []
    for k, o in enumerate((outline, *holes)):
        P = np.asarray(o, float)[:, :2]
        P = P[np.linalg.norm(P - np.roll(P, 1, 0), axis=1) > 1e-6]
        area = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
        rings.append(P if (area > 0) == (k == 0) else P[::-1])
    if w1 < w0:
        w0, w1 = w1, w0
    n, flat = sum(map(len, rings)), np.concatenate(rings)
    cap = np.asarray(m3.triangulate([p.astype(float) for p in rings], -1.0), int)
    rows = [(flat, w0), (flat, w1)]
    if bevel:
        thin = np.concatenate([_inset(P, bevel) for P in rings])
        rows = [(thin, w0), (flat, w0 + bevel), (flat, w1 - bevel), (thin, w1)]
    V = np.concatenate([np.concatenate([p, np.full((n, 1), w)], 1) for p, w in rows])
    nxt = np.concatenate([np.roll(np.arange(len(P)), -1) + o for P, o in zip(rings, np.cumsum([0, *map(len, rings[:-1])]))])
    i, T = np.arange(n), [cap[:, ::-1], cap + n * (len(rows) - 1)]
    for r in range(len(rows) - 1):
        a, b = r * n, (r + 1) * n
        T += [np.stack([a + i, a + nxt, b + nxt], 1), np.stack([a + i, b + nxt, b + i], 1)]
    T = np.concatenate(T)
    if np.linalg.det(frame) < 0:
        T = T[:, ::-1]
    return part(name, mat, V @ np.asarray(frame).T, T, angle, node)


_STROKES = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg"}


def figure(n: str, h: float) -> list:
    """The outlines of one stencilled sign, 0 – 9, ".", "t", its middle at 0."""
    w, s = h * .56, h * .17
    x0, x1, y0, y1, e = -w / 2, w / 2, -h / 2, h / 2, h * .025
    if n == ".":
        return [np.array([(-s / 2, y0), (s / 2, y0), (s / 2, y0 + s), (-s / 2, y0 + s)])]
    if n == "t":
        return [np.array([(-s / 2, y0), (w * .3, y0), (w * .3, y0 + s), (s / 2, y0 + s), (s / 2, y1 - s * .6), (-s / 2, y1 - s * .6)]),
                np.array([(-w * .42, y1 - 2.2 * s), (-s / 2 - e, y1 - 2.2 * s), (-s / 2 - e, y1 - 1.3 * s), (-w * .42, y1 - 1.3 * s)]),
                np.array([(s / 2 + e, y1 - 2.2 * s), (w * .42, y1 - 2.2 * s), (w * .42, y1 - 1.3 * s), (s / 2 + e, y1 - 1.3 * s)])]
    box = {"a": (x0, y1 - s, x1, y1), "d": (x0, y0, x1, y0 + s), "g": (x0 + s + e, -s / 2, x1 - s - e, s / 2), "b": (x1 - s, e, x1, y1 - s - e),
           "c": (x1 - s, y0 + s + e, x1, -e), "f": (x0, e, x0 + s, y1 - s - e), "e": (x0, y0 + s + e, x0 + s, -e)}
    return [np.array([(box[k][0], box[k][1]), (box[k][2], box[k][1]), (box[k][2], box[k][3]), (box[k][0], box[k][3])]) for k in _STROKES[n]]


class Bench:
    """Parts of one lift at one level. ``with b.on("carriage_l"):`` = what follows moves with that; points are then in its own coordinates."""

    def __init__(self, level="near"):
        self.level, self.parts, self.node = level, [], "body"
        self.close, self.near, self.light = level == "close", level != "light", level == "light"

    @contextlib.contextmanager
    def on(self, node):
        was, self.node = self.node, node
        try:
            yield self
        finally:
            self.node = was

    def add(self, *parts):
        for p in parts:
            p.node = self.node
            self.parts.append(p)
        return parts[-1] if parts else None

    def turned(self, M, make):
        """What ``make()`` adds, moved by the 4x4 ``M``."""
        n = len(self.parts)
        make()
        self.parts[n:] = [p.moved(M[:3, :3], M[:3, 3]) for p in self.parts[n:]]

    # ---- shapes
    def box(self, name, mat, x0, x1, y0, y1, z0, z1, c=.004):
        """A box from – to on every axis, its edges broken by ``c`` (44 triangles; 12 in Traffic)."""
        lo, hi = np.minimum([x0, y0, z0], [x1, y1, z1]).astype(float), np.maximum([x0, y0, z0], [x1, y1, z1]).astype(float)
        c = 0 if self.light or not self.close and (hi - lo).min() < .026 else min(c, *((hi - lo) * .32))
        if c <= 0:
            V, F, _ = kit.box_cage(2, 2, 2, lambda i, j, k: (hi[0] if i else lo[0], hi[1] if j else lo[1], hi[2] if k else lo[2]))
            return self.add(part(name, mat, V, kit.tris(F), 20))
        V, own = [], {}
        for s in np.ndindex(2, 2, 2):
            for a in range(3):                                           # one point per corner and face
                p = [hi[k] - c if s[k] else lo[k] + c for k in range(3)]
                p[a] = hi[a] if s[a] else lo[a]
                own[s, a] = len(V)
                V.append(p)
        T = []

        def face(q, out):
            P = np.array([V[i] for i in q])
            q = list(q)
            if np.cross(P[1] - P[0], P[2] - P[0]) @ out < 0:
                q = q[::-1]
            T.extend([(q[0], q[i], q[i + 1]) for i in range(1, len(q) - 1)])
        for a in range(3):
            u, v = (a + 1) % 3, (a + 2) % 3
            for s in (0, 1):
                def at(i, j, ax=a, a=a, u=u, v=v, s=s):
                    t = [0, 0, 0]
                    t[a], t[u], t[v] = s, i, j
                    return own[tuple(t), ax]
                out = np.zeros(3)
                out[a] = 2 * s - 1
                face((at(0, 0), at(1, 0), at(1, 1), at(0, 1)), out)
        for a in range(3):                                               # the twelve edges along a
            u, v = (a + 1) % 3, (a + 2) % 3
            for i, j in np.ndindex(2, 2):
                t0, t1 = [0, 0, 0], [0, 0, 0]
                t0[u], t0[v], t1[u], t1[v], t1[a] = i, j, i, j, 1
                out = np.zeros(3)
                out[u], out[v] = 2 * i - 1, 2 * j - 1
                face((own[tuple(t0), u], own[tuple(t1), u], own[tuple(t1), v], own[tuple(t0), v]), out)
        for s in np.ndindex(2, 2, 2):
            face((own[s, 0], own[s, 1], own[s, 2]), 2.0 * np.array(s) - 1)
        return self.add(part(name, mat, np.array(V), np.array(T), 20))

    def rod(self, name, mat, p, q, r, n=None, c=.002, r2=None, hole=0.0):
        """A round bar from p to q with broken edges; ``r2`` = another radius at q; ``hole`` = a tube with this inner radius."""
        p, q = np.asarray(p, float), np.asarray(q, float)
        L, r2 = float(np.linalg.norm(q - p)), r if r2 is None else r2
        n = n or (6 if self.light else (24 if self.close else 12) if max(r, r2) > .03 else 12 if self.close else 7)
        n = min(n, 8) if self.light else n
        c = 0 if self.light or not self.close and r < .024 else min(c, r * .3, L * .3)
        prof = [(r - c, 0), (r, c), (r2, L - c), (r2 - c, L)] if c else [(r, 0), (r2, L)]
        if hole:
            prof = prof + [(hole, L), (hole, 0)]
        else:
            prof = [(0, 0), *prof, (0, L)]
        return self.turn(name, mat, prof, p, q - p, n, closed=bool(hole))

    def turn(self, name, mat, prof, at=(0, 0, 0), axis=(0, 0, 1), n=None, angle=40, closed=False):
        """An outline [(radius, along)] turned round ``axis`` through ``at``."""
        P = np.asarray(prof, float)
        big = P[:, 0].max()
        n = n or (8 if self.light else (32 if self.close else 18) if big > .08 else 18 if self.close else 12)
        w = np.asarray(axis, float) / np.linalg.norm(axis)
        u = np.cross(w, (0, 0, 1.) if abs(w[2]) < .9 else (1., 0, 0))
        u /= np.linalg.norm(u)
        v = np.cross(w, u)
        a = 2 * math.pi * np.arange(n) / n
        ring = np.cos(a)[:, None] * u + np.sin(a)[:, None] * v
        V = (np.asarray(at, float) + P[:, None, :1] * ring[None] + P[:, None, 1:] * w).reshape(-1, 3)
        i, T, k = np.arange(n), [], len(P)
        j = (i + 1) % n
        for q in range(k if closed else k - 1):
            s, e = q * n, ((q + 1) % k) * n
            T += [np.stack([s + i, s + j, e + j], 1), np.stack([s + i, e + j, e + i], 1)]
        V, T = kit.weld(V, np.concatenate(T), 1e-7)
        c = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        if np.einsum("ij,ij->i", V[T[:, 0]] - V.mean(0), c).sum() < 0:
            T = T[:, ::-1]
        return self.add(part(name, mat, V, T, angle))

    def plate(self, name, mat, outline, frame, w0, w1, c=.003, holes=(), angle=50):
        o = np.asarray(outline, float)
        if self.light:
            c, holes = 0.0, ()
            q = kit.cross(o).simplify(.012).to_polygons() if len(o) > 8 else ()
            o = np.asarray(q[0]) if len(q) else o                         # a thin sheet would vanish: it keeps its points
        return self.add(slab(name, mat, o, frame, w0, w1, min(c, abs(w1 - w0) * .3), holes, angle=angle))

    def tube(self, name, mat, pts, r, n=None, spline=0, closed=False):
        return self.add(kit.tube(name, mat, pts, r, n or (5 if self.light else 12 if self.close else 7), spline=0 if self.light else spline, closed=closed))

    def bolts(self, places, look="z", r=.011, h=.010, mat="zinc", washer=True):
        """Bolt heads at ``places`` looking ``look`` ("x", "-x" …): a washer and a hexagon. Only from close by."""
        if not self.close or not len(places):
            return
        s = -1 if look[0] == "-" else 1
        ax = np.eye(3)["xyz".index(look[-1])] * s
        out = []
        n = len(self.parts)
        if washer:
            self.turn("WASHER", mat, [(0, 0), (r * 2.0, 0), (r * 2.0, .0025), (0, .0025)], (0, 0, 0), ax, 14)
        self.turn("BOLT", mat, [(0, .002), (r * 1.6, .002), (r * 1.6, h * .85), (r * 1.35, h), (0, h)], (0, 0, 0), ax, 6, 20)
        one = join(self.parts[n:], "BOLTS")
        del self.parts[n:]
        for p in places:
            out.append(one.moved(t=p))
        self.add(join(out, "BOLTS"))

    def words(self, text, at, right, up, h, mat="label", t=.0008):
        """A painted load sign ("3.5t") lying on a face: ``right`` and ``up`` are its directions."""
        if self.light:
            return
        right, up = np.asarray(right, float), np.asarray(up, float)
        F = np.stack([right, up, np.cross(right, up)], 1)
        wide = [.34 if ch == "." else .74 for ch in text]
        x, out = -sum(wide) * h / 2, []
        for ch, w in zip(text, wide):
            for o in figure(ch, h):
                q = slab("SIGN", mat, o + [x + w * h / 2, 0], np.eye(3), 0, t)
                out.append(q.moved(F, at))
            x += w * h
        self.add(join(out))

    def stripes(self, x0, x1, y0, y1, z, wide=.09, t=.0008, along="x"):
        """Black slanting stripes on a yellow edge that lies flat at height ``z``."""
        if self.light:
            return
        n, d = max(1, int((x1 - x0 if along == "x" else y1 - y0) / (2 * wide))), min(abs(y1 - y0) if along == "x" else abs(x1 - x0), wide)
        out = []
        for i in range(n):
            a = (i + .25) * 2 * wide
            if along == "x":
                o = [(x0 + a, y0), (x0 + a + wide, y0), (x0 + a + wide + d * .7, y1), (x0 + a + d * .7, y1)]
                o = [(min(p[0], x1), p[1]) for p in o]
            else:
                o = [(x0, y0 + a), (x1, y0 + a + d * .7), (x1, y0 + a + wide + d * .7), (x0, y0 + a + wide)]
                o = [(p[0], min(p[1], y1)) for p in o]
            out.append(slab("STRIPE", "black", o, TOP, z, z + t))
        self.add(join(out))

    def tread(self, x0, x1, y0, y1, z, pitch=.10, mat="steel_worn"):
        """Raised drops of a tread plate, only from close by."""
        if not self.close:
            return
        nx, ny = max(1, int((x1 - x0) / pitch)), max(1, int((y1 - y0) / pitch))
        V, T = [], []
        for i in range(nx):
            for j in range(ny):
                cx, cy = x0 + (i + .5) * (x1 - x0) / nx, y0 + (j + .5) * (y1 - y0) / ny
                s = 1 if (i + j) % 2 else -1
                a, w = np.array([.017, .017 * s]), np.array([-.0045 * s, .0045])
                k = len(V)
                V += [(cx - a[0], cy - a[1], z), (cx + w[0], cy + w[1], z), (cx + a[0], cy + a[1], z), (cx - w[0], cy - w[1], z), (cx, cy, z + .0018)]
                for q in range(4):
                    T.append((k + q, k + (q + 1) % 4, k + 4))
        V, T = np.array(V), np.array(T)
        c = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        T[c[:, 2] < 0] = T[c[:, 2] < 0][:, ::-1]
        self.add(part("TREAD", mat, V, T, 60))

    def thread(self, name, mat, p, q, r, pitch=.012, n=None):
        """A screw spindle: a real helix from close by, a plain bar else."""
        p, q = np.asarray(p, float), np.asarray(q, float)
        L = float(np.linalg.norm(q - p))
        if not self.close or L / pitch > 260:
            return self.rod(name, mat, p, q, r * .95)
        n, k = 10, int(L / pitch * 2)
        prof = [(0, 0)] + [(r if i % 2 else r * .82, L * i / k) for i in range(k + 1)] + [(0, L)]
        return self.turn(name, mat, prof, p, q - p, n, 30)

    def cylinder(self, name, stroke_low, r, rod=None, paint="dark"):
        """The two halves of a hydraulic cylinder along their own x: barrel from the foot's eye, rod back from the head's eye. ``stroke_low`` = the distance of
        the eyes when it is shortest. They are the nodes ``name + ".barrel"`` and ``".rod"``; ``between`` gives their places."""
        rod = rod or r * .56
        m, c = 4 if self.light else 8 if not self.close else None, .002 if self.close else 0
        with self.on(name + ".barrel"):
            self.rod("BARREL", paint, (r * .9, 0, 0), (stroke_low - r * 1.5, 0, 0), r, m, c)
            if self.near:
                self.rod("GLAND", "dark", (stroke_low - r * 1.5 - r * .7, 0, 0), (stroke_low - r * 1.35, 0, 0), r * 1.09, m, c)
                self.rod("EYE", paint, (0, -r * .55, 0), (0, r * .55, 0), r * .95, m, c)
                self.rod("PIN", "zinc", (0, -r * .85, 0), (0, r * .85, 0), r * .42, 12 if self.close else 6, c)
            if self.close:
                for x in (r * 1.7, stroke_low - r * 3.2):
                    self.rod("PORT", "zinc", (x, 0, 0), (x, 0, r + .018), .011, 10)
                    self.rod("FITTING", "zinc", (x, 0, r + .016), (x, 0, r + .034), .014, 6)
        with self.on(name + ".rod"):
            self.rod("ROD", "chrome", (-(stroke_low - r * 2.2), 0, 0), (-r * .6, 0, 0), rod, m, c)
            if self.near:
                self.rod("EYE", "dark", (0, -r * .5, 0), (0, r * .5, 0), r * .8, m, c)
                self.rod("PIN", "zinc", (0, -r * .8, 0), (0, r * .8, 0), r * .40, 12 if self.close else 6, c)

    def leg(self, name, mat, L, y, h, t, eye=None):
        """One bar of a scissor along x from eye to eye, ``h`` high and ``t`` thick, its middle plane at ``y``."""
        r = (eye or h * .5)
        o = [*circle(0, 0, r, 7 if self.close else 4, 90, 270), (h * .6, -h / 2), (L - h * .6, -h / 2), *circle(L, 0, r, 7 if self.close else 4, -90, 90), (L - h * .6, h / 2), (h * .6, h / 2)]
        if self.light:
            o = [(-h / 2, -h / 2), (L + h / 2, -h / 2), (L + h / 2, h / 2), (-h / 2, h / 2)]
        self.plate(name, mat, o, SIDE, y - t / 2, y + t / 2, .003 if self.close else 0)

    def scissor(self, name, L, half, h, t, stages=1, mat="paint"):
        """The legs of ``_kit.scissor``: every leg is two bars with a tube between; the bars lie beside each other so that they fold flat."""
        for k in range(stages):
            for j, c in enumerate("ab"):
                y = half - (2 * k + j) * t * 1.35
                with self.on(f"{name}{k + 1}{c}"):
                    for s in (-1, 1):
                        self.leg("LEG", mat, L, s * y, h, t)
                        if self.near:
                            for x in (0, L / 2, L) if c == "a" else (0, L):
                                self.rod("LEG PIN", "zinc", (x, s * (y - t * .9), 0), (x, s * (y + t * .9), 0), h * .24, 10 if self.close else 6, .002 if self.close else 0)
                    if self.near and h * .7 < y:
                        for x in (L * .14, L * .84) if self.close or stages > 1 else (L * .84,):
                            self.rod("LEG TIE", mat, (x, -y, 0), (x, y, 0), h * .30, 12 if self.close else 6, .002 if self.close else 0)

    def wheel(self, name, c, r, w, axis=(0, 1, 0), mat="plastic", hub="zinc"):
        """A small wheel or castor roller."""
        c, a = np.asarray(c, float), np.asarray(axis, float)
        self.turn(name, mat, [(0, -w / 2), (r * .55, -w / 2), (r * .6, -w * .42), (r * .82, -w * .42), (r * .9, -w / 2), (r, -w * .3), (r, w * .3), (r * .9, w / 2), (r * .82, w * .42),
                               (r * .6, w * .42), (r * .55, w / 2), (0, w / 2)] if self.close else [(0, -w / 2), (r, -w / 2), (r, w / 2), (0, w / 2)], c, a, 8 if self.light else 20 if self.close else 12)
        if self.close:
            self.rod("HUB", hub, c - a * w * .62, c + a * w * .62, r * .22, 8)

    def castor(self, x, y, r, w=.03, top=None, mat="plastic"):
        """A swivelling castor under z = ``top``."""
        top = top or r * 2.5
        self.wheel("CASTOR WHEEL", (x - r * .35, y, r), r, w, mat=mat)
        if self.near:
            for s in (-1, 1):
                self.plate("CASTOR FORK", "zinc", [(x - r * .55, r * .8), (x - r * .15, r * .8), (x + r * .35, top - .008), (x - r * .5, top - .008)], SIDE, y + s * w * .68 - .0015, y + s * w * .68 + .0015, 0)
            self.box("CASTOR PLATE", "zinc", x - r * .7, x + r * .7, y - w, y + w, top - .009, top, .002)


# ------------------------------------------------------------------------------------------------- places
def at(x=0.0, y=0.0, z=0.0, turn=None) -> np.ndarray:
    M = np.eye(4)
    M[:3, 3] = x, y, z
    if turn is not None:
        M[:3, :3] = turn
    return M


def rz(a) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]])


def ry(a) -> np.ndarray:
    """Turned about y so that +x goes **up** for a positive angle."""
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, -s], [0, 1., 0], [s, 0, c]])


def rx(a) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[1., 0, 0], [0, c, -s], [0, s, c]])


def along(p, q) -> np.ndarray:
    """At p, its x looking to q, y as level as it can be."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    x = (q - p) / np.linalg.norm(q - p)
    y = np.cross((0, 0, 1.), x) if abs(x[2]) < .999 else np.array([0, 1., 0])
    y /= np.linalg.norm(y)
    return at(*p, np.stack([x, y, np.cross(x, y)], 1))


def between(name, p, q) -> dict:
    """The places of a cylinder's halves for eyes at p (foot) and q (head)."""
    a, b = along(p, q), along(p, q)
    b[:3, 3] = q
    return {name + ".barrel": a, name + ".rod": b}


def on(M, p) -> np.ndarray:
    return M[:3, :3] @ np.asarray(p, float) + M[:3, 3]


# ------------------------------------------------------------------------------------------------- ropes, chains, hoses
@dataclass
class Line:
    """Something that bends: a hose, a rope, a chain. Always as many points, whatever the height; it never gets longer."""
    name: str
    look: str                       # "hose", "rope", "chain", "spiral"
    r: float
    P: np.ndarray
    winds: bool = False             # it is wound up somewhere (a balancer's rope): the only kind whose drawn length changes

    @property
    def length(self) -> float:
        return float(np.linalg.norm(np.diff(self.P, axis=0), axis=1).sum())


def _arc(c, u, v, r, a0, a1, n):
    t = np.linspace(a0, a1, n)
    return np.asarray(c, float) + r * (np.cos(t)[:, None] * np.asarray(u, float) + np.sin(t)[:, None] * np.asarray(v, float))


def rounded_line(P, r, n=4) -> np.ndarray:
    """A bent bar's middle line: straight pieces with their corners rounded by ``r``."""
    P = np.asarray(P, float)
    out = [P[0]]
    for a, c, b in zip(P[:-2], P[1:-1], P[2:]):
        u, v = a - c, b - c
        lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        k = min(r, lu * .45, lv * .45)
        p, q = c + u / lu * k, c + v / lv * k
        for t in np.linspace(0, 1, n):
            out.append((1 - t) ** 2 * p + 2 * t * (1 - t) * c + t * t * q)
    return np.array([*out, P[-1]])


def loop(a, b, L, n=12) -> np.ndarray:
    """A hose of length L that hangs between two clips and leaves both **downwards**: two upright runs and a half circle."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = np.array([b[0] - a[0], b[1] - a[1], 0])
    w = np.linalg.norm(d)
    r, u = w / 2, d / w
    zb = (a[2] + b[2] + math.pi * r - L) / 2                     # the height of the half circle's middle
    c = (a + b) / 2
    c[2] = zb
    return np.concatenate([[a], _arc(c, -u, (0, 0, -1), r, 0, math.pi, n), [b]])


def _sag(a, b, L, n) -> np.ndarray:
    """A hose of length L hanging between two points (a catenary, or an upright fold when they lie over each other)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = np.hypot(*(b - a)[:2])
    h = b[2] - a[2]
    if L <= math.hypot(d, h) * 1.0005:
        return a + (b - a) * np.linspace(0, 1, n)[:, None]
    d = max(d, .02)
    want = math.sqrt(L * L - h * h) / d
    lo, hi = 1e-4, 60.0
    for _ in range(70):
        k = (lo + hi) / 2
        lo, hi = (k, hi) if math.sinh(k) / k < want else (lo, k)
    c = d / (2 * lo)
    x0 = d / 2 - c * math.asinh(h / (2 * c * math.sinh(lo)))
    s = np.linspace(math.sinh(-x0 / c), math.sinh((d - x0) / c), n)
    x = x0 + c * np.arcsinh(s)
    z = c * np.cosh((x - x0) / c) - c * math.cosh(x0 / c)
    P = a + (b - a) * (x / d)[:, None]
    P[:, 2] = a[2] + z
    P[-1] = b
    return P


def sag(a, b, L, n=13) -> np.ndarray:
    """``_sag`` with its corner points placed so that the drawn line, piece by piece, is L long."""
    want, P = L, _sag(a, b, L, n)
    for _ in range(4):
        want += L - float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())
        P = _sag(a, b, want, n)
    return P


def draw(line: Line, level: str) -> Part:
    """A line as a mesh: the same triangles at every height."""
    b = Bench(level)
    if line.look in ("chain", "ladder") and level == "close":
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line.P, axis=0), axis=1))])
        pitch = line.r * 2.2
        n = max(2, min(220, int(round(s[-1] / pitch))))
        Q = np.stack([np.interp(np.linspace(0, s[-1], n + 1), s, line.P[:, k]) for k in range(3)], 1)
        ref = np.cross(line.P[1] - line.P[0], line.P[-1] - line.P[0])            # the chain's pins lie across the plane it runs in
        if np.linalg.norm(ref) < 1e-6:
            ref = np.array([0, 1., 0]) if abs((Q[-1] - Q[0])[1]) < .5 * np.linalg.norm(Q[-1] - Q[0]) else np.array([1., 0, 0])
        ref /= np.linalg.norm(ref)
        out = []
        for i in range(n):
            x = Q[i + 1] - Q[i]
            ln = np.linalg.norm(x)
            x = x / max(ln, 1e-9)
            y = ref - (ref @ x) * x
            y /= np.linalg.norm(y)
            F = np.stack([x, y, np.cross(x, y)], 1)
            w = line.r * (1.0 if i % 2 else .72)
            b.parts = []
            b.box("LINK", "chain", -.08 * pitch, 1.08 * pitch, -w, w, -line.r * .62, line.r * .62, line.r * .3 if n < 100 else 0)
            out.append(b.parts[0].moved(F, Q[i]))
        return join(out, line.name)
    mat = {"hose": "hose", "rope": "rope", "chain": "chain", "spiral": "cable"}[line.look]
    P = line.P
    if level == "light" and len(P) > 6:
        P = P[np.unique(np.linspace(0, len(P) - 1, 6).astype(int))]
    n = {"light": 3, "near": 4 if line.r < .013 else 6, "close": 10}[level]
    return kit.tube(line.name, mat, P, line.r, n)


# ------------------------------------------------------------------------------------------------- scissors
def scissor(name, x, z, L, a, stages=1, y=0.0) -> tuple:
    """``({node: place}, height)`` of a scissor whose fixed side stands at x: legs ``name + "1a"`` (rises to +x from the fixed foot) and ``"1b"`` (falls), then
    "2a", "2b" on top. Legs are drawn along their own x from 0 to L."""
    out, c, s = {}, L * math.cos(a), L * math.sin(a)
    for k in range(stages):
        out[f"{name}{k + 1}a"] = at(x, y, z + k * s, ry(a))
        out[f"{name}{k + 1}b"] = at(x, y, z + (k + 1) * s, ry(-a))
    del c
    return out, stages * s


def smooth_saw(h, pitch) -> float:
    """0 … 1: how far a safety catch is pushed out while it rides over the teeth of its bar."""
    t = (h / pitch) % 1.0
    return t / .8 if t < .8 else (1 - t) / .2
