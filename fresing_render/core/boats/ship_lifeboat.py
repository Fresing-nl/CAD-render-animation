"""A ship's enclosed lifeboat and the davits it hangs in (task 0890b; no Blender), for every type of ship: a round hull and a boxy canopy that meet at the gunwale, a steering
place with panes all round, hatches, rails and grab lines, tape that shines in a lamp's light, hooks with their falls, a propeller in its nozzle. Metres; the boat's own middle
at (0, 0, 0), x to its bow, z = 0 a little over its gunwale. ``boat`` fits into (l, .34 l, -.21 l … +.235 l).
"""
from __future__ import annotations

import math

import manifold3d as m3
import numpy as np

from . import fit as F, plain as PL, ship_kit as K
from ..vehicles import kit
from ..vehicles.kit import part, rounded
from .cabin import ccw
from .hull import arrays
from .model import Move

E = np.array
GUNWALE = -.10                          # its height, m at 8.2 m of boat


class Body:
    """Its skin: ``at(x, q)`` = the point at x and at the angle q round the section (0 = the top, +90 port gunwale, 180 the keel), degrees."""

    def __init__(self, l):
        self.l, self.k = l, l / 8.2

    def at(self, x, q):
        x, q = np.broadcast_arrays(E(x, float), np.radians(E(q, float)))
        k, u = self.k, np.clip(2 * x / self.l, -1, 1)
        end = lambda a, b: np.sqrt(np.maximum(0, 1 - np.abs(u) ** np.where(u > 0, a, b)))            # noqa: E731
        w, up, down = 1.31 * k * end(2.9, 5.0), 1.40 * k * end(3.4, 7.0), 1.18 * k * end(2.6, 4.4)
        s, c = np.sin(q), np.cos(q)
        roof = c >= 0
        y = np.where(roof, .955, 1.0) * w * np.sign(s) * np.abs(s) ** np.where(roof, .42, .72)
        z = np.where(roof, up * np.abs(c) ** .62, -down * np.abs(c) ** .95)
        return np.stack([x, y, GUNWALE * k + z], -1)

    def normal(self, x, q):
        e = .02
        a, b = self.at(x + e, q) - self.at(x - e, q), self.at(x, E(q) + .6) - self.at(x, E(q) - .6)
        n = np.cross(b, a)
        n /= np.maximum(1e-9, np.linalg.norm(n, axis=-1))[..., None]
        P = self.at(x, q)
        P[..., 2] -= GUNWALE * self.k
        return n * np.sign(np.einsum("...i,...i->...", n, P * [0, 1, 1]) + 1e-12)[..., None]

    def skin(self, name, mat, q0, q1, nx, nq, node):
        x = -.5 * self.l * np.cos(np.linspace(0, math.pi, nx))
        X, Q = np.meshgrid(x, np.linspace(q0, q1, nq), indexing="ij")
        V = self.at(X, Q).reshape(-1, 3)
        i, j = (g.ravel() for g in np.meshgrid(np.arange(nx - 1), np.arange(nq - 1), indexing="ij"))
        a = i * nq + j
        T = np.concatenate([np.stack([a, a + 1, a + nq + 1], 1), np.stack([a, a + nq + 1, a + nq], 1)])
        V, T = kit.weld(V, T, 1e-4)
        T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
        p = part(name, mat, V, T, 50, node)
        c, n = p.V[p.T].mean(1) - [0, 0, GUNWALE * self.k], np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]])
        if np.einsum("ij,ij->i", c * [0, 1, 1], n).sum() < 0:
            p.T, p.N = p.T[:, ::-1], -p.N
        return p

    def round(self, x, q):
        """The angle that lies ``q`` metres from the gunwale at x (up +), port side."""
        a = np.linspace(20, 175, 156)
        P = self.at(np.full(156, x), a)
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        return np.interp(np.interp(90, a, s) - E(q), s, a)

    def patch(self, name, mat, shape, x0, side, thick, node, cell=.16, angle=35):
        """A flat shape (x forward, up from the gunwale, metres) laid on the skin about x0, ``thick`` proud of it, with its rim."""
        V, T, n = [], [], 0
        a, b, c, d = shape.bounds()
        for x in np.arange(a, c, cell):
            for y in np.arange(b, d, cell):
                got = shape ^ m3.CrossSection([[(x, y), (x + cell, y), (x + cell, y + cell), (x, y + cell)]])
                if got.area() < 1e-6:
                    continue
                P = got.to_polygons()
                q = np.concatenate([E(p) for p in P])
                t = np.asarray(m3.triangulate([E(p) for p in P]), int)
                V.append(q)
                T.append(t + n)
                n += len(q)
        P, T = np.concatenate(V), np.concatenate(T)
        P, T = kit.weld(np.column_stack([P, np.zeros(len(P))]), T, 1e-4)
        lift = lambda Q, h: self._on(Q, x0, h)                               # noqa: E731
        rim = [E(p) for p in shape.to_polygons()]
        Vs, Ts = [lift(P[:, :2], thick)], [T]
        m = len(P)
        for r in rim:
            i = np.arange(len(r))
            j = (i + 1) % len(r)
            Vs += [lift(r, thick), lift(r, -.02)]
            Ts += [np.stack([m + i, m + len(r) + i, m + len(r) + j], 1), np.stack([m + i, m + len(r) + j, m + j], 1)]
            m += 2 * len(r)
        V, T = np.concatenate(Vs), np.concatenate(Ts)
        p = part(name, mat, V * [1, side, 1], T if side < 0 else T[:, ::-1], angle, node)
        k = len(Ts[0])
        f = np.cross(p.V[p.T[:k, 1]] - p.V[p.T[:k, 0]], p.V[p.T[:k, 2]] - p.V[p.T[:k, 0]])
        if (f[:, 1] * side).sum() < 0:
            p.T, p.N = p.T[:, ::-1], -p.N
        return p

    def _on(self, Q, x0, h):
        a = E([self.round(x0, z) for z in Q[:, 1]])
        x = x0 + Q[:, 0]
        return self.at(x, a) + self.normal(x, a) * h

    def place(self, x0, up, side, h=.004):
        """``place`` of ``fit.letters``: read from outside."""
        def at(s, t):
            x = x0 - side * s
            a = float(self.round(x0, up + t))
            return tuple((self.at(x, a) + self.normal(x, a) * h) * [1, side, 1]), tuple(self.normal(x, a) * [1, side, 1])
        return at


def _panel(w, h, r):
    return m3.CrossSection([ccw(rounded([(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)], r, 2 if PL.plain() else 5))])


def _steering(l, node, mat):
    """The place the steersman looks out of, well aft: a raised box that narrows upwards, a pane in each of its sides and corners."""
    k = l / 8.2
    x0, z0, z1 = -.27 * l, 1.12 * k, 1.90 * k
    foot, head = (1.02 * k, .78 * k), (.72 * k, .56 * k)                # half its length and breadth
    at = lambda a, t, off=0.0: E([x0 + ((foot[0] + (head[0] - foot[0]) * t) + off) * a[0], ((foot[1] + (head[1] - foot[1]) * t) + off) * a[1], z0 + (z1 - z0) * t])      # noqa: E731
    c = [(1, .62), (.66, 1), (-.66, 1), (-1, .62), (-1, -.62), (-.66, -1), (.66, -1), (1, -.62)]                                                                       # its corners are cut off
    body = m3.Manifold.hull_points([tuple(at(a, t)) for a in c for t in (0, 1)])
    V, T = arrays(body)
    out = [part("LIFEBOAT CABIN", mat, V, T, 20, node), kit.rbox("LIFEBOAT CABIN", mat, (1.36 * k, 1.06 * k, .07), (x0, 0, z1 + .02), .03, 1, node)]
    for a, b in zip(c, c[1:] + c[:1]):
        P = [at(a, .30), at(b, .30), at(b, .84), at(a, .84)]
        P = E(P)
        m, n = P.mean(0), np.cross(P[1] - P[0], P[3] - P[0])
        n = n / np.linalg.norm(n)
        n = n if n @ (m - [x0, 0, m[2]]) > 0 else -n
        big = m + (P - m) * [.86, .86, .86]
        V = np.concatenate([big + n * .012, m + (P - m) * .97 + n * .004])
        out.append(part("LIFEBOAT WINDOW", "glass", big + n * .016, E([(0, 1, 2), (0, 2, 3)]) if np.cross(big[1] - big[0], big[2] - big[0]) @ n > 0 else E([(0, 2, 1), (0, 3, 2)]), 30, node))
        if not PL.plain():
            out.append(PL.tube("LIFEBOAT WINDOW RIM", "rubber", big + n * .012, .016, 5, closed=True, node=node))
        del V
    return out


def boat(l=8.2, node="body", mat="orange", number=1, people=60) -> list:
    """The whole boat."""
    if K.light():
        from .ship_parts.deck_things import _boat
        return _boat(l, mat, node)
    k, B, fine = l / 8.2, Body(l), not PL.plain()
    g = GUNWALE * k
    out = [B.skin("LIFEBOAT", mat, -90, 90, 34 if fine else 15, 37 if fine else 15, node), B.skin("LIFEBOAT", mat, 90, 270, 34 if fine else 15, 31 if fine else 11, node)]
    xs = -.5 * l * np.cos(np.linspace(.12, math.pi - .12, 40 if fine else 14))
    for s in (1, -1):                                                   # the gunwale: a rubber that takes the knocks, over a ledge
        P = B.at(xs, 90.0) * [1, s, 1]
        out.append(PL.tube("LIFEBOAT FENDER", "rubber", P + [0, s * .012, .0], .055 * k, 8, node=node))
        out.append(PL.tube("LIFEBOAT LEDGE", mat, P + [0, s * .004, .075 * k], .030 * k, 6, node=node))
    out += _steering(l, node, mat)
    x = np.linspace(-.40 * l, .30 * l, 14)
    out.append(PL.slab("LIFEBOAT KEEL", mat, -.38 * l, .30 * l, -.06 * k, .06 * k, g - 1.42 * k, g - 1.05 * k, .03, node))
    # doors: a large one each side aft of the middle, a round one in the bow, flat ones on the roof
    for s in (1, -1):
        for x0, w, h, z in ((.02 * l, .95, .86, .20), (.235 * l, .62, .66, .22)):
            out.append(B.patch("LIFEBOAT HATCH", mat, _panel(w * k, h * k, .13 * k).translate((0, z * k)), x0, s, .035 * k, node))
            if fine:
                out.append(B.patch("LIFEBOAT HATCH SEAL", "rubber", _panel((w + .07) * k, (h + .07) * k, .16 * k).translate((0, (z - .035) * k)), x0, s, .010 * k, node))
                for q in (-.30, .30):                                  # hinges below, a handle
                    a = B.round(x0, z * k)
                    p = B.at(x0 + q * w * k, a) * [1, s, 1]
                    out.append(PL.cyl("LIFEBOAT HINGE", "steel", p + [-.07 * k, s * .04 * k, 0], p + [.07 * k, s * .04 * k, 0], .024 * k, 8, node=node))
                a = B.round(x0, (z + .62 * h) * k)
                p, n = B.at(x0 + .30 * w * k, a) * [1, s, 1], B.normal(x0, a) * [1, s, 1]
                out.append(PL.tube("LIFEBOAT HANDLE", "steel", [p + n * .03 - [.10 * k, 0, 0], p + n * .09 - [.10 * k, 0, 0], p + n * .09 + [.10 * k, 0, 0], p + n * .03 + [.10 * k, 0, 0]], .014 * k, 6, node=node))
        # small panes along the canopy
        for x0 in (-.115 * l, .135 * l, .335 * l):
            out.append(B.patch("LIFEBOAT WINDOW", "glass", _panel(.36 * k, .20 * k, .07 * k).translate((0, .72 * k)), x0, s, .012, node))
        # tape that shines: along the canopy over the gunwale, on the hull under it
        for x0 in (-.40, -.30, -.09, .125, .315, .40) if fine else (-.30, .125):
            out.append(B.patch("LIFEBOAT TAPE", "white", _panel(.42 * k, .055 * k, .004).translate((0, .115 * k)), x0 * l, s, .004, node, cell=.22))
        if fine:
            out += [p.moved(node=node) for p in F.letters(f"NO {number}", .20 * k, B.place(-.185 * l, .30 * k, s), "black", "LIFEBOAT NUMBER")]
            out += [p.moved(node=node) for p in F.letters(f"{people} P", .15 * k, B.place(.36 * l, .30 * k, s), "black", "LIFEBOAT NUMBER")]
            # the grab line hangs in loops from its eyes
            xe = np.linspace(-.41 * l, .40 * l, 11)
            line = []
            for a, b in zip(xe, xe[1:]):
                for t in np.linspace(0, 1, 7)[:-1]:
                    x = a + (b - a) * t
                    q = B.round(x, -(.13 + .30 * 4 * t * (1 - t) * .62) * k)
                    line.append((B.at(x, q) + B.normal(x, q) * .03 * k) * [1, s, 1])
            out.append(PL.tube("LIFEBOAT LINE", "white", line, .014 * k, 6, node=node))
            for a in xe:
                q = B.round(a, -.13 * k)
                p, n = B.at(a, q) * [1, s, 1], B.normal(a, q) * [1, s, 1]
                out.append(PL.cyl("LIFEBOAT EYE", "steel", p - n * .01, p + n * .045 * k, .022 * k, 8, node=node))
            # a rail along the roof's edge to hold on to
            xr = np.linspace(-.10 * l, .33 * l, 7)
            R = E([B.at(x, 38.0) + B.normal(x, 38.0) * .12 * k for x in xr]) * [1, s, 1]
            out.append(PL.tube("LIFEBOAT RAIL", "steel", [B.at(xr[0], 38.0) * [1, s, 1], *R, B.at(xr[-1], 38.0) * [1, s, 1]], .017 * k, 6, node=node))
            out += [PL.tube("LIFEBOAT RAIL", "steel", [B.at(x, 38.0) * [1, s, 1], r], .013 * k, 5, node=node) for x, r in zip(xr[1:-1], R[1:-1])]
            # what it slides on along a ship's side
            for x0 in (-.17 * l, .17 * l):
                out.append(PL.tube("LIFEBOAT SKATE", "rubber", [(B.at(x0, a) + B.normal(x0, a) * .034 * k) * [1, s, 1] for a in np.linspace(100, 142, 6)], .038 * k, 6, node=node))
    # hooks, each in its well, and the heads of the falls on them
    for x0 in (-.405 * l, .385 * l):
        z = float(B.at(x0, 0.0)[2])
        out += [PL.slab("LIFEBOAT WELL", mat, x0 - .26 * k, x0 + .26 * k, -.19 * k, .19 * k, z - .22 * k, z + .10 * k, .04, node), PL.slab("LIFEBOAT HOOK", "steel", x0 - .05 * k, x0 + .05 * k, -.045 * k, .045 * k, z + .05 * k, z + .34 * k, .015, node)]
        if fine:
            out += [PL.tube("LIFEBOAT HOOK", "steel", [(x0 + .11 * k * math.sin(a), 0, z + .42 * k - .11 * k * math.cos(a)) for a in np.linspace(-.4, 4.2, 10)], .032 * k, 8, node=node), PL.cyl("LIFEBOAT LAMP", "white", (x0 + .20 * k, .12 * k, z + .1 * k), (x0 + .20 * k, .12 * k, z + .19 * k), .035 * k, 10, node=node)]
    # behind: a shaft, a propeller in a ring that turns to steer, the outlet
    xp, zp = -.505 * l, g - .92 * k
    if fine:
        out += [q.moved(node=node) for q in F.nozzle((xp, 0, zp), .30 * k, .26 * k, mat)] + F.propeller((xp + .02, 0, zp), .27 * k, 3, node)[0]
    else:
        out += [PL.cyl("LIFEBOAT RING", mat, (xp - .13 * k, 0, zp), (xp + .13 * k, 0, zp), .34 * k, 8, node), PL.cyl("LIFEBOAT RING", "dark", (xp - .135 * k, 0, zp), (xp - .131 * k, 0, zp), .29 * k, 8, node)]
    out += [PL.slab("LIFEBOAT SKEG", mat, -.43 * l, xp + .14 * k, -.035 * k, .035 * k, zp - .06 * k, zp + .10 * k, .02, node), PL.slab("LIFEBOAT SKEG", mat, -.475 * l, -.36 * l, -.045 * k, .045 * k, zp - .42 * k, g - .55 * k, .03, node)]
    if fine:
        out += [PL.slab("LIFEBOAT RUDDER", mat, xp - .34 * k, xp - .03 * k, -.02 * k, .02 * k, zp - .30 * k, zp + .30 * k, .01, node), PL.cyl("LIFEBOAT STOCK", "steel", (xp - .05 * k, 0, zp + .20 * k), (xp - .05 * k, 0, zp + .72 * k), .035 * k, 10, node=node)]
        out += [PL.tube("LIFEBOAT SPRAY PIPE", "steel", [B.at(x, 0.0) + [0, 0, .034 * k] for x in np.linspace(-.12 * l, .34 * l, 12)], .016 * k, 6, node=node)]
        out.append(PL.cyl("LIFEBOAT EXHAUST", "steel", (-.462 * l, .30 * k, g + .10 * k), (-.492 * l, .30 * k, g + .06 * k), .045 * k, 12, node=node))
        out += [PL.tube("LIFEBOAT AERIAL", "white", [(-.30 * l, .36 * k, 1.90 * k), (-.32 * l, .36 * k, 2.55 * k)], .009, 4, node=node)]
    return out


HEAD, HANG = 6.23, .40                                                 # the davit's wheel over the deck, the height the falls hang from under it


def _low(l, zb) -> float:
    """The wheel in the boat's own blocks, over the deck: the same at both ends."""
    B = Body(l)
    return max(float(B.at(a * l, 0.0)[2]) for a in (-.405, .385)) + zb + .5 + .60 * l / 8.2 + .12


def falls(l, x, y, zb, node) -> dict:
    """The boat's ropes pay out as she goes down (``core/boats/pose.py``): what else moves with a boat ``on_davits``."""
    return {node + "_low": Move((x, y, _low(l, zb)), how="fixed", on=node, lo=0, hi=0), node + "_falls": Move((x, y, HEAD - HANG), how="reach", to=node + "_low", lo=0, hi=0)}


def on_davits(l, x, y, s, zb, node, number=1, out=False) -> tuple:
    """The boat with its davits, ``s`` = the side it goes over, its middle at (x, y), its gunwale about ``zb`` + .5 over the deck. (parts, where the boat's middle is).
    ``out`` = it hangs clear of the ship's side: nothing under it, so that it can go straight down."""
    k = l / 8.2
    at = E([x, y, zb + .5])
    parts = [p.moved(t=at, node=node) for p in boat(l, node, number=number)]
    A = [(-.405 * l, 1), (.385 * l, -1)]
    back_ = max(0.0, .17 * (l - 8.4)) if out else 0.0
    if K.light():
        return parts + [PL.tube("DAVIT", "crane", [(x + a, y - s * 1.7, 0), (x + a, y - s * 1.7, 5.2), (x + a, y, 5.9)], .16, 4) for a, _i in A], at
    B = Body(l)
    head = 6.25
    for a, i in A:
        xa = x + a
        arm = [(-2.02, .10), (-1.52, .10), (-1.42, 1.9), (-1.36, 3.7), (-1.02, 5.1), (-.35, 5.92), (.36, 6.10), (.36, 6.42), (-.62, 6.30), (-1.36, 5.55), (-1.80, 4.1), (-1.92, 2.0)]
        arm = [(p - back_ if p < -.9 else p, q) for p, q in arm]       # (a broad boat: the arm stands further back)
        c = m3.CrossSection([ccw(rounded([(s * p, q) for p, q in arm], .05, 2) if not PL.plain() else [(s * p, q) for p, q in arm])])
        web = c.extrude(.10).translate([0, 0, -.05])
        flange = (c - c.offset(-.055, m3.JoinType.Miter)).extrude(.30).translate([0, 0, -.15])                       # a welded I: a thin web, broad flanges round it
        V, T = arrays((web + flange).rotate([90, 0, 90]).translate([xa, y, 0]))
        parts.append(part("DAVIT", "crane", V, T, 25))
        parts += [PL.slab("DAVIT FOOT", "crane", xa - .42, xa + .42, *sorted((y - s * (2.25 + back_), y - s * (1.5 + back_ if out else 1.25))), 0, .11, .02)] + ([] if out else [PL.slab("BOAT CRADLE", "crane", xa - .10, xa + .10, *sorted((y - s * 1.55, y - s * .55)), 1.92, 2.14, .02)])
        yh, rh, low = y - s * .11, .22, _low(l, zb)                    # out over the wheel in the arm's head, down round the block's own wheel, up to the plate under the head
        parts += [PL.cyl("DAVIT SHEAVE", "gear", (xa - .10, yh, HEAD), (xa + .10, yh, HEAD), rh - .01, 20), PL.cyl("DAVIT PIN", "steel", (xa - .20, yh, HEAD), (xa + .20, yh, HEAD), .05, 10)]
        parts += [PL.slab("DAVIT BECKET", "crane", xa + e - .015, xa + e + .015, yh - .07, yh + .07, HEAD - HANG - .05, HEAD + .06, 0) for e in (-.14, .14)] + [PL.cyl("DAVIT PIN", "steel", (xa - .17, yh, HEAD - HANG), (xa + .17, yh, HEAD - HANG), .035, 8)]
        top = low - .12
        parts += [PL.tube("FALL", "steel", [(xa, y + q, HEAD - HANG), (xa, y + q, low)], .013, 5, node=node + "_falls", caps=False) for q in (-.11, .11)]
        parts.append(PL.tube("FALL", "steel", [(xa, y + .11 * math.cos(q), low - .11 * math.sin(q)) for q in np.linspace(0, math.pi, 7)], .013, 5, node=node, caps=False))
        parts += [PL.slab("FALL BLOCK", "gear", xa - .06, xa + .06, y - .14, y + .14, top - .06, top + .26, .04, node), PL.cyl("FALL SHEAVE", "steel", (xa - .08, y, top + .12), (xa + .08, y, top + .12), .10, 14, node), PL.tube("FALL RING", "steel", [(xa, y + .07 * math.sin(q), top - .14 + .09 * math.cos(q)) for q in np.linspace(0, 2 * math.pi, 11)[:-1]], .022, 6, closed=True, node=node)]
        # the wire back over the arm to the winch
        back = [(xa, yh + s * rh, HEAD - HANG), *[(xa, yh + s * rh * math.cos(q), HEAD + rh * math.sin(q)) for q in np.linspace(0, 2.0, 5)], (xa, y - s * 1.42, 5.62), (xa, y - s * 1.92, 4.0), (xa, y - s * 2.06, .62), (x + i * -.55, y - s * 2.02, .72)]
        parts += [PL.tube("FALL", "steel", back, .013, 5)] + [PL.cyl("DAVIT ROLLER", "gear", (p[0] - .07, p[1], p[2] - .03), (p[0] + .07, p[1], p[2] - .03), .09, 10) for p in back[-4:-1]]
        parts += [PL.cyl("DAVIT RAM", "gear", (xa + .30, y - s * 1.62, .55), (xa + .30, y - s * 1.55, 2.2), .10, 14), PL.cyl("DAVIT ROD", "chrome", (xa + .30, y - s * 1.55, 2.2), (xa + .30, y - s * 1.50, 3.5), .055, 12)]
        parts += [PL.slab("DAVIT EAR", "crane", xa + .12, xa + .36, *sorted((y - s * (1.62 + e), y - s * (1.42 + e))), z - .09, z + .09, .02) for z, e in ((.55, .10), (3.5, .0))]
        parts += [PL.tube("GRIPE", "yellow", [(xa + i * .5, y - s * 1.38, 4.4), (xa + i * .5, y - s * .2, at[2] + 1.36 * k), (xa + i * .5, y + s * 1.30 * k, at[2] - .1), (xa + i * .5, y + s * .3, at[2] - 1.34 * k), (xa + i * .5, y - s * 1.45, 2.0)], .014, 4)] if not PL.plain() and False else []
    parts += [PL.tube("DAVIT TIE", "crane", [(x + A[0][0], y - s * 1.80, z), (x + A[1][0], y - s * 1.80, z)], .075, 10) for z in (4.05,)]
    # the winch between them: two grooved drums, a gear box, its motor, a hand brake
    yw = y - s * 2.0
    parts += [PL.slab("DAVIT WINCH FOOT", "gear", x - .95, x + .95, yw - .42, yw + .42, 0, .14, .02), PL.rbox("DAVIT WINCH", "gear", (.46, .62, .80), (x, yw, .62), .05, 1)]
    parts += [PL.cyl("DAVIT DRUM", "steel", (x + i * .25, yw, .68), (x + i * .78, yw, .68), .20, 20) for i in (-1, 1)] + [PL.cyl("DAVIT DRUM", "gear", (x + i * .78, yw, .68), (x + i * .82, yw, .68), .31, 20) for i in (-1, 1)]
    parts += [PL.cyl("DAVIT MOTOR", "band", (x, yw + s * (-.30 if out else .30), .80), (x, yw + s * (-.95 if out else .95), .80), .17, 16), PL.tube("DAVIT BRAKE", "red", [(x + .1, yw - .1, 1.0), (x + .55, yw - .1, 1.45)], .025, 6)]
    if not PL.plain():                                                  # a stage to step on board from, its rail, the paper with how it works
        ys = y - s * (.163 * l + .09 if out else 1.36)
        parts += [PL.slab("BOAT STAGE", "deck", x - 1.7, x + 1.9, *sorted((ys - s * .62, ys + s * .0)), 3.28, 3.34, .01), PL.tube("BOAT STAGE EDGE", "yellow", [(x - 1.7, ys, 3.31), (x + 1.9, ys, 3.31)], .035, 6)]
        parts += [PL.tube("BOAT STAGE LEG", "crane", [(x + q, ys - s * .5, 0), (x + q, ys - s * .5, 3.28)], .05, 8) for q in (-1.5, 1.7)] + F.ladder((x + 1.2, ys - s * .66, .05), (x + 1.2, ys - s * .66, 4.2), .45)
        parts += [PL.rbox("BOAT CARD", "white", (.6, .02, .42), (x - .9, ys - s * .53, 1.6), 0, 0)] + [PL.slab("BOAT CARD POST", "white", x - .9 + q - .02, x - .9 + q + .02, *sorted((ys - s * .52, ys - s * .55)), 0, 1.8, 0) for q in (-.22, .22)]
    return parts, at
