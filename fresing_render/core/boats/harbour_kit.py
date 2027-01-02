"""What tugs and work craft have that other boats have not (task 0892d; no Blender): a full round hull or a pontoon worked out from a few numbers, a
bulwark with freeing ports, round fenders in lengths, tyres on chains, a wheelhouse with leaning glass from its outline, towing winch, bitts, hook,
funnels, mast, monitors, spuds. Made of ``boat_kit``'s and ``fit``'s pieces; how a type is put together of them: ``tasks/layout/0892d.md``."""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable

import manifold3d as m3
import numpy as np

from . import boat_kit as K, fit as F, hull as H, shared as S
from .boat_kit import box, by, close, cyl, light
from .cabin import Ring, ccw
from .hull import arrays
from .model import Move
from .ship_form import Area
from .ship_forms import Lined, Plan
from ..vehicles import kit
from ..vehicles.kit import part, revolve, tube, weld

E = np.array
UP = E([0, 0, 1.0])


# --------------------------------------------------------------------------------------------- the hull
def spread(n):
    """n + 1 shares from 0 to 1, closer together at both ends."""
    t = np.linspace(0, 1, n + 1)
    return .72 * (1 - np.cos(np.pi * t)) / 2 + .28 * t


@dataclass(frozen=True)
class Shape:
    """A hull by its sections. All are functions of ``u`` = 0 at the stern … 1 at the bow: ``keel`` = the height of its bottom in the middle, ``chine`` = (half
    breadth, height) of the corner between bottom and side, ``deck`` = (half breadth, height) of the deck's edge. ``aft`` and ``fore`` = x of her ends at a
    share of her depth (0 = keel, 1 = deck). ``bottom`` and ``side``: how far from that corner its rounding begins, as shares of the bottom and the side."""
    keel: Callable
    chine: Callable
    deck: Callable
    aft: Callable
    fore: Callable
    bottom: float = .5
    side: float = .5
    arc: int = 4

    def _end(self, u, arc):
        """The heights of the rows at one end."""
        return self._section(E([u]), arc)[:, 0, 1]

    def rows(self, u, arc=None):
        """(rows, len(u), 3): one half of her, from the keel's middle to the deck's edge."""
        u = np.asarray(u, float)
        out = self._section(u, arc)
        # the ends' own heights say where each row begins and ends: stern and stem are then drawn by ``aft`` and ``fore`` alone
        a, b = (E([f(np.clip((z - e[0]) / max(1e-9, e[-1] - e[0]), 0, 1)) for z in e]) for f, e in ((self.aft, self._end(0.0, arc)), (self.fore, self._end(1.0, arc))))
        x = a[:, None] + (b - a)[:, None] * u[None]
        return np.concatenate([x[..., None], out], 2)

    def _section(self, u, arc=None):
        k = np.broadcast_to(self.keel(u), u.shape)
        (cy, cz), (dy, dz) = self.chine(u), self.deck(u)
        P0, C, D = (np.stack(np.broadcast_arrays(a, b), 1).astype(float) for a, b in ((0 * u, k), (cy, cz), (dy, dz)))
        C = np.stack([np.minimum(C[:, 0], np.maximum(D[:, 0], C[:, 0])), np.maximum(C[:, 1], P0[:, 1] + 1e-3)], 1)
        A, B = C + (P0 - C) * self.bottom, C + (D - C) * self.side
        t = np.linspace(0, 1, (arc or self.arc) + 2)[:, None, None]
        return np.concatenate([P0[None], (1 - t) ** 2 * A + 2 * t * (1 - t) * C + t * t * B, D[None]])


def block(b, T, D, x0, x1, corner=(.9, 1.2), rake=((2.5, .55), (3.5, .75)), flare=(.35, .5), bilge=.35, tuck=.97):
    """The ``Shape`` of a square-ended hull from ``x0`` to ``x1``, half breadth ``b``: ``corner`` = the radius of her corners seen from above (aft, fore), ``rake`` = over
    how many metres her bottom rises to each end and by what share of the draught, ``flare`` = how far her ends lean out, ``bilge`` = the round of the bottom's corner in metres."""
    L = x1 - x0

    def half(u):
        d = np.minimum(E(u, float) * L, 99), np.minimum((1 - E(u, float)) * L, 99)
        y = 0 * d[0] + b
        for q, r in zip(d, corner):
            if r > 0:
                y = np.minimum(y, b - r + np.sqrt(np.maximum(0, r * r - np.maximum(0, r - q) ** 2)))
        return y

    def keel(u):
        z = 0 * E(u, float) - T
        for q, (m, up) in zip((E(u, float) * L, (1 - E(u, float)) * L), rake):
            t = np.clip(1 - q / max(m, .01), 0, 1)
            z = np.maximum(z, -T + T * up * (.35 * t + .65 * t * t))
        return z
    return Shape(keel, lambda u: (tuck * half(u), keel(u) + .01 + bilge * .12), lambda u: (half(u), 0 * E(u, float) + D - T), lambda s: x0 + flare[0] * (1 - s), lambda s: x1 - flare[1] * (1 - s), min(.8, bilge / (b * .97)), min(.8, bilge / D), 5)


def closed(A):
    """The body between the rows of one half and their mirror image (``hull.loft`` for rows of any stations)."""
    r, c = A.shape[:2]
    L, R = A, A * [1, -1, 1]
    V = np.concatenate([L.reshape(-1, 3), R.reshape(-1, 3)])
    j = np.arange(c - 1)
    T = []

    def quad(a, b, d, e):
        T.extend([np.stack([a, b, d], -1).reshape(-1, 3), np.stack([a, d, e], -1).reshape(-1, 3)])
    ro = r * c
    for i in range(r - 1):
        a, b = i * c, (i + 1) * c
        quad(a + j + 1, a + j, b + j, b + j + 1)
        quad(ro + a + j, ro + a + j + 1, ro + b + j + 1, ro + b + j)
        for e, w in ((0, 1), (c - 1, -1)):
            q = [E(v) for v in (a + e, ro + a + e, ro + b + e, b + e)]
            quad(*(q if w > 0 else q[::-1]))
    s = (r - 1) * c
    quad(s + j + 1, s + j, ro + s + j, ro + s + j + 1)
    return H.solid(*weld(V, np.concatenate(T), 1e-6))


class Drawn(Lined):
    """A hull from a ``Shape``. ``decks`` = ((from x, height), …) aft to fore: steps are cut into it, the last is as high as the shape itself."""
    def __init__(self, shape: Shape, depth, draught, decks=(), main=(), spots=None, cut=None, body=1.0, fine=(18, 40, 72)):
        self.shape, self.decks, self.fines, self.heavy, self.cuts = shape, tuple(decks), fine, body, cut
        lines = tuple(H.Line(tuple(map(tuple, q))) for q in shape.rows(spread(32)))
        super().__init__(Plan(lines, depth - draught, spots=spots or {}, main=main))
        self.depth, self.draught = depth, draught

    def deck(self, x) -> float:
        z = self.Z(self.plan.deck)
        for x0, h in self.decks:
            if x >= x0:
                z = h
        return z

    def areas(self) -> tuple:
        a, b = self.plan.main or (self.x0, self.x1)
        return (Area("main", a, b, self.deck((a + b) / 2), min(self.edge(x) for x in np.linspace(a + .01, b - .01, 9))),)

    def solid(self, fine) -> m3.Manifold:
        n = 7 if fine[1] < 20 else self.fines[0 if fine[1] < 60 else 1 if fine[1] < 150 else 2]
        M = closed(self.shape.rows(spread(n), 1 if fine[1] < 20 else 2 if fine[1] < 60 else None if fine[1] < 150 else 2 * self.shape.arc))
        ends = [x for x, _h in self.decks[1:]] + [self.x1 + 9]
        for (x0, h), x1 in zip(self.decks, ends):
            M = M - S.box((x0 if x0 != self.decks[0][0] else self.x0 - 9, x1), (-99, 99), (h, 99))
        return self.cuts(self, M, fine) if self.cuts else M

    def body(self) -> float:
        return super().body() * self.heavy

    # ---- lines round her
    def around(self, z, u):
        """(len(u), 3): points on her port side at the heights ``z`` (a number or one per ``u``)."""
        u = np.atleast_1d(np.asarray(u, float))
        A = self.shape.rows(u)
        z = np.broadcast_to(np.asarray(z, float), u.shape)
        return E([[*(np.interp(z[i], A[:, i, 2], A[:, i, k]) for k in (0, 1)), z[i]] for i in range(len(u))])

    def rim(self, z, a=0.0, b=1.0, n=60, out=0.0, transom=False, nose=False):
        """A line round her port side at height ``z`` (a number or f(x)) from share ``a`` to ``b`` of her length, moved ``out`` from the plate. ``transom``: it begins
        in the middle of her stern; ``nose``: it ends in the middle of a square bow. -> (points, outward directions)"""
        t = spread(400)
        u = a + (b - a) * t
        if callable(z):
            x = self.around(self.depth - self.draught, u)[:, 0]
            for _ in range(3):
                P = self.around([z(q) for q in x], u)
                x = P[:, 0]
        else:
            P = self.around(z, u)
        if transom and P[0, 1] > .01:
            m = max(2, int(P[0, 1] / .05))
            P = np.concatenate([np.column_stack([np.full(m, P[0, 0]), np.linspace(0, P[0, 1], m, endpoint=False), np.full(m, P[0, 2])]), P])
        if nose and P[-1, 1] > .01:
            m = max(2, int(P[-1, 1] / .05))
            P = np.concatenate([P, np.column_stack([np.full(m, P[-1, 0]), np.linspace(P[-1, 1], 0, m + 1)[1:], np.full(m, P[-1, 2])])])
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        keep = np.r_[True, np.diff(s) > 1e-9]
        P, s = P[keep], s[keep]
        q = np.linspace(0, s[-1], n)
        P = np.stack([np.interp(q, s, P[:, k]) for k in range(3)], 1)
        N = outward(P)
        return P + N * out, N


def outward(P):
    """Level directions out of a line that runs along the port side from aft to fore."""
    t = np.gradient(P, axis=0)
    N = np.stack([-t[:, 1], t[:, 0], 0 * t[:, 0]], 1)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    if P[0, 1] < .02:
        N[0] = (-1, 0, 0) if abs(P[1, 0] - P[0, 0]) < .3 * abs(P[1, 1] - P[0, 1]) else N[0]
    if P[-1, 1] < .02:
        N[-1] = (1, 0, 0)
    return N


def both(parts):
    return F.both(parts)


def whole(P):
    """A line from the middle of the stern (or the bow) on port → the whole line round, starboard and port joined in that middle."""
    P = E(P, float)
    m = P[:, 1] < 1e-3
    if m[0]:
        return np.concatenate([(P[1:] * [1, -1, 1])[::-1], P])
    if m[-1]:
        return np.concatenate([P, (P[:-1] * [1, -1, 1])[::-1]])
    return P


def along(P, step, ends=False):
    """Points every ``step`` metres on a line, and the directions there."""
    P = E(P, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = max(1, int(round(s[-1] / step)))
    q = np.linspace(0, s[-1], n + 1) if ends else (np.arange(n) + .5) * s[-1] / n
    A = np.stack([np.interp(q, s, P[:, k]) for k in range(3)], 1)
    t = np.gradient(P, axis=0)
    D = np.stack([np.interp(q, s, t[:, k]) for k in range(3)], 1)
    return A, D / np.maximum(np.linalg.norm(D, axis=1, keepdims=True), 1e-9)


# --------------------------------------------------------------------------------------------- bulwark
def bulwark(form, a, b, base, top, lean=.10, mat="hull", inner="crane", cap="hull", ports=(), stays=1.0, n=60, transom=False, deep=.34, capr=.045, nose=False):
    """A plate wall on the deck's edge from share ``a`` to ``b`` of her length: ``base`` and ``top`` = heights, numbers or f(x); it leans in ``lean`` metres for each metre of
    height; ``ports`` = x of the freeing ports (each .55 m long). -> parts of the port side and of starboard"""
    P, N = form.rim(base, a, b, by(n, max(14, n // 2), 9), 0.0, transom, nose)
    if transom and P[0, 1] < 1e-3:                                                          # both halves meet in the middle of the stern
        P[0, 1] = 0.0
    h = E([(top(x) if callable(top) else top) for x in P[:, 0]]) - P[:, 2]
    h = np.maximum(h, .02)
    k = E([(lean(x) if callable(lean) else lean) for x in P[:, 0]])
    Q = P - N * (h * k)[:, None] + UP * h[:, None]
    parts = []
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    at = lambda q, A: np.stack([np.interp(q, s, A[:, j]) for j in range(3)], 1)                       # noqa: E731
    cuts = sorted(np.interp(ports, P[np.argsort(P[:, 0]), 0], s[np.argsort(P[:, 0])])) if len(ports) and not light() else []
    runs, last = [], 0.0
    for c in cuts:
        if c - .3 > last + .1 and c + .3 < s[-1] - .1:
            runs += [(last, c - .28, 0), (c - .28, c + .28, 1)]
            last = c + .28
    runs.append((last, s[-1], 0))
    for q0, q1, port in runs:
        q = np.unique(np.r_[q0, s[(s > q0 + .02) & (s < q1 - .02)], q1])
        lo, hi, nn = at(q, P), at(q, Q), at(q, N)
        if port:
            lo = lo + (hi - lo) * (.30 / np.maximum(np.linalg.norm(hi - lo, axis=1), .31))[:, None]
        parts.append(K.sheet("BULWARK", mat, lo, hi, .010, -nn))
        if not light():
            parts.append(K.sheet("BULWARK INSIDE", inner, lo - nn * .012, hi - nn * .012, .004, -nn))
    parts.append(tube("BULWARK CAP", cap, Q - N * .01, capr, by(10, 6, 4)))
    if stays and not light():
        A, _ = along(P, stays)
        sa = np.linspace(0, s[-1], len(A) * 2 + 1)[1::2]
        for q, (lo, hi, nn) in zip(sa, zip(at(sa, P), at(sa, Q), at(sa, N))):
            if any(abs(q - c) < .34 for c in cuts) or hi[2] - lo[2] < .3:
                continue
            nn = nn / np.linalg.norm(nn)
            parts += K.stay(lo - nn * .02, hi[2] - lo[2] - .05, deep, -nn, (hi - lo) @ nn, mat=inner)
    return both(K.boxed(parts))


# --------------------------------------------------------------------------------------------- fenders
def logs(P, r=.28, piece=1.05, gap=.035, mat="fender", band="steel", every=1):
    """Round rubber in lengths, drawn on a chain through its middle: each length with rounded ends, a steel strap over the joints."""
    P = E(P, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    at = lambda q: np.stack([np.interp(q, s, P[:, k]) for k in range(3)], 1)                         # noqa: E731
    if light():
        return [tube("FENDER", mat, at(np.linspace(0, s[-1], max(4, int(s[-1] / 2.2)))), r, 5)]
    n = max(1, int(round(s[-1] / piece)))
    L = s[-1] / n
    out = []
    for k in range(n):
        a, b = k * L + gap, (k + 1) * L - gap
        e = min(.10, r * .4)
        q = E([a, a + e * .35, a + e, *np.linspace(a + e, b - e, by(6, 3, 2))[1:-1], b - e, b - e * .35, b])
        out.append(tube("FENDER", mat, at(q), [r * .78, r * .94, *[r] * (len(q) - 4), r * .94, r * .78], by(32 if r > .10 else 20, 12, 5)))
    if band:
        for k in range(1, n, every):
            out.append(tube("FENDER STRAP", band, at(E([k * L - .028, k * L + .028])), r * .90, by(18, 10, 5)))
    return K.boxed(out)


def tyres(P, N, step=1.6, r=.52, w=.30, up=.75, inward=0.0):
    """Old tyres that hang on chains along her side; ``P`` = where their middles hang, ``up`` = metres up to where the chain is made fast."""
    out = []
    A, _ = along(P, step)
    for q in A:
        i = int(np.argmin(np.linalg.norm(P - q, axis=1)))
        n = N[i] / np.linalg.norm(N[i])
        out += F.tyre(q + n * w * .5, n, r, w)
        if not light():
            t = np.cross(UP, n)
            for s in (-1, 1):
                a, b = q + n * w * .5 + t * s * r * .42 + UP * r * .72, q + t * s * r * .52 + UP * up - n * (.02 + inward)
                out.append(chain(a, b, .018, "black"))
                out.append(tube("CHAIN EYE", "black", [b + n * .02, b - n * .16], .020, 5))
    return out


def _hung(parts):
    """The chains of the tyres end on her plate: their eye is moved to the nearest of it, the chain leans along."""
    from mathutils.bvhtree import BVHTree
    B = None
    for k, p in enumerate(parts):
        if p.name != "CHAIN EYE" or not k or parts[k - 1].name != "CHAIN":
            continue
        if B is None:
            V, T, n = [], [], 0
            for q in parts:
                if len(q.T) and q.node == "body" and q.name.startswith(("HULL", "BULWARK", "HOUSE", "RAIL")) and not q.name.startswith(("HULL DECK", "BULWARK STAY")):
                    V.append(np.asarray(q.V, float))
                    T.append(np.asarray(q.T) + n)
                    n += len(q.V)
            if not V:
                return
            B = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(T).tolist())
        W = np.asarray(p.V, float)
        c = (W.min(0) + W.max(0)) / 2
        at, no, _i, d = B.find_nearest(c.tolist(), .6)
        if at is None:
            continue
        to = E(at) - c
        parts[k] = p.moved(t=tuple(to))
        q = parts[k - 1]
        V = np.asarray(q.V, float)
        z = V[:, 2]
        t = np.clip((z - z.min()) / max(1e-6, np.ptp(z)), 0, 1)[:, None]
        q.V = V + to * t


def held(parts):
    """An arm for every lamp whose shelf or bracket ends short of what carries it: to the nearest thing, at most 0.7 m away."""
    if light():
        return []
    _hung(parts)
    from mathutils.bvhtree import BVHTree
    B = [(p, np.asarray(p.V).min(0), np.asarray(p.V).max(0)) for p in parts if len(p.T) and not p.name.startswith(("LAMP", "NAME", "PERSON", "PANE", "GLASS", "WIPER", "LADDER WIRE"))]
    out, trees = [], {}
    for p in parts:
        if p.name not in ("LAMP SHELF", "LAMP BRACKET"):
            continue
        V = np.asarray(p.V)
        c, best, hit = (V.min(0) + V.max(0)) / 2, .7, None
        for k, (q, lo, hi) in enumerate(B):
            if (lo > c + best).any() or (hi < c - best).any():
                continue
            if k not in trees:
                trees[k] = BVHTree.FromPolygons(np.asarray(q.V, float).tolist(), np.asarray(q.T).tolist())
            r = trees[k].find_nearest(c.tolist(), best)
            if r[0] is not None:
                best, hit = r[3], E(r[0])
        if hit is not None and best > np.ptp(V, axis=0).min() / 2 + .02:
            out.append(tube("LAMP ARM", "gear", [c, hit + (hit - c) / best * .015], .016, by(8, 6, 4)).moved(node=p.node))
    return K.boxed(out)


def chain(a, b, r=.02, mat="steel", sag=0.0):
    """A chain between two points: links close by, a rough line from further off."""
    a, b = E(a, float), E(b, float)
    d = np.linalg.norm(b - a)
    if not close():
        P = [a + (b - a) * t - UP * sag * 4 * t * (1 - t) for t in ((0, .5, 1) if sag else (0, 1))]
        return tube("CHAIN", mat, P, r * 1.3, 4)
    n = max(2, int(d / (r * 5.2)))
    t = np.linspace(0, 1, 2 * n + 1)
    P = a + (b - a) * t[:, None] - UP * sag * 4 * (t * (1 - t))[:, None]
    e = (b - a) / d
    u = np.cross(e, UP)
    u = u / np.linalg.norm(u) if np.linalg.norm(u) > .05 else E([1., 0, 0])
    w = np.cross(e, u)
    out = []
    for k in range(n):
        m, h = P[2 * k + 1], d / n * .62
        s = u if k % 2 else w
        out.append(tube("CHAIN", mat, [m + e * h * x + s * r * 1.3 * y for x, y in ((-1, 0), (-.6, 1), (.6, 1), (1, 0), (.6, -1), (-.6, -1))], r * .62, 4, closed=True))
    return K.boxed(out)[0]


def blocks(P, N, w=.34, h=.9, piece=.42, mat="fender"):
    """Upright blocks of rubber side by side round the bow, two grooves in each: what she pushes with."""
    if light():
        return [F.outward(kit.bar("FENDER", mat, along(P, 1.5, True)[0], [(-.03, -h / 2), (w, -h / 2), (w, h / 2), (-.03, h / 2)], np.stack([np.interp(np.linspace(0, 1, len(along(P, 1.5, True)[0])), np.linspace(0, 1, len(N)), N[:, k]) for k in range(3)], 1)))]
    out = []
    A, D = along(P, piece)
    for q, d in zip(A, D):
        n = E([d[1], -d[0], 0]) if (E([d[1], -d[0], 0]) @ N[int(np.argmin(np.linalg.norm(P - q, axis=1)))]) > 0 else E([-d[1], d[0], 0])
        n = n / np.linalg.norm(n)
        t = np.cross(UP, n)
        R = np.stack([n, t, UP], 1)
        b = piece * .95
        S = kit.rounded([(-.04, -b / 2), (w, -b / 2), (w, -b * .20), (w * .80, -b * .13), (w * .80, b * .13), (w, b * .20), (w, b / 2), (-.04, b / 2)], .035, by(3, 1, 1))
        V, T = arrays(m3.CrossSection([ccw(E(S))]).extrude(h - .02).translate([0, 0, -h / 2 + .01]))
        out.append(part("FENDER", mat, V @ R.T + q, T, 35))
        if close():
            out += [cyl("FENDER BOLT", "steel", q + n * w * .79 + UP * z, q + n * w * .83 + UP * z, .035, 6) for z in (-h * .3, h * .3)]
    return K.boxed(out)


def pad_block(at, size, mat="fender", turn=0.0):
    """A thick rubber pad with upright grooves on a push knee; ``at`` = the middle of its back, it looks forward."""
    d, w, h = size
    out = [box("FENDER", mat, (d, w, h), (d / 2, 0, 0), .05)]
    if not light():
        n = max(2, int(w / .16))
        out += [box("FENDER", mat, (.05, w / n * .55, h * .96), (d + .02, -w / 2 + (k + .5) * w / n, 0), .015) for k in range(n)]
    return F.turned(out, z=turn, t=at)


def planks(x0, x1, y0, y1, z, w=.22, t=.055, holes=(), seed=3):
    """A deck of heavy planks across her, steel strips along it; ``holes`` = (x0, x1, y0, y1) left open."""
    if light():
        return [box("PLANKS", "timber", (x1 - x0, y1 - y0, t), ((x0 + x1) / 2, (y0 + y1) / 2, z + t / 2), 0, seg=0)]
    n = max(1, int(round((x1 - x0) / w)))
    w = (x1 - x0) / n
    rnd = np.random.default_rng(seed)
    out = []
    for k in range(n):
        x = x0 + (k + .5) * w
        runs = [(y0, y1)]
        for a, c, d, e in holes:
            if a - w / 2 < x < c + w / 2:
                runs = [q for r0, r1 in runs for q in ((r0, min(r1, d)), (max(r0, e), r1)) if q[1] - q[0] > .15]
        for r0, r1 in runs:
            out.append(box("PLANKS", "timber", (w - .018, r1 - r0, t + rnd.uniform(-.004, .005)), (x, (r0 + r1) / 2, z + t / 2), .006 if close() else 0, seg=None if close() else 0))
    m = max(2, int(round((y1 - y0) / 2.2)))
    for y in np.linspace(y0 + .45, y1 - .45, m):
        runs = [(x0, x1)]
        for a, c, d, e in holes:
            if d - .06 < y < e + .06:
                runs = [q for r0, r1 in runs for q in ((r0, min(r1, a)), (max(r0, c), r1)) if q[1] - q[0] > .15]
        out += [box("PLANK STRIP", "gear", (r1 - r0, .09, .012), ((r0 + r1) / 2, y, z + t + .008), 0, seg=0) for r0, r1 in runs]
    return K.boxed(out)


# --------------------------------------------------------------------------------------------- the wheelhouse
def slab(name, mat, outline, z0, z1, angle=30):
    return part(name, mat, *arrays(H.prism(outline, z0, z1)), angle)


def bridge(half, z0, sill, head, roof=.30, foot=.20, lean=.22, door="aft", door_y=0.0, door_x=None, low=None, sky=0.0, panes=1.35, mat="house", band="frame", fascia="trim", over=.18, title="Wheelhouse door", floor=None,
           posts=.10, wipers=True, helm=1, chairs=2, desk=None, front=None, step=None, slope=0.0, detailed=False):
    """A wheelhouse all of glass from the port half of its outline at the window sill, [(x, y)] from the middle of the front to the middle of the stern: it leans
    out ``lean`` metres from the sill to the head, below the sill it draws in by ``foot``. ``sky`` = a sloping ring of roof windows so many metres high over the
    head. ``slope``: the roof's edge leans in so far (a coloured, sloping band). ``door``: "aft", "side" (both sides, at ``door_x``) or "". -> (parts, moves, the height of its roof, the outline there)"""
    pts = [q for q in half if q[1] > 1e-6]
    O = K.mirrored(pts)
    if np.sum(E(O)[:, 0] * np.roll(E(O)[:, 1], -1) - np.roll(E(O)[:, 0], -1) * E(O)[:, 1]) < 0:
        O = O[::-1]
    o = lambda d: tuple(K.ring_out(O, d))                                                          # noqa: E731
    rings = [Ring(z0, low or o(-foot)), Ring(sill, o(0)), Ring(head, o(lean))]
    if sky:
        rings.append(Ring(head + sky, o(lean - 1.25 * sky)))
    c = K.House(rings, .05, .07, bands={1: band, **({2: band} if sky else {})}, mat=mat)
    c.detailed = detailed
    c.drop = .05
    z0f = floor if floor is not None else z0
    n = len(O)
    kw = dict(rim=.045, r=.09, stand=.016)
    X = E(O)[:, 0]
    face_on = []
    for i in range(n):
        w = c.wall(1, i)
        if w.w < .34:
            continue
        aft = w.n[0] < -.9
        m = max(1, int(round((w.w - .1) / panes)))
        h = w.h
        lo, hi = .07, h - .08
        if aft and door == "aft":
            a = .5 * w.w - door_y                                                          # (seen from aft port lies left)
            for x0, x1 in ((.0, a - .50), (a + .50, w.w)):
                if x1 - x0 > .42:
                    c.pane(1, i, x0 + posts * .8, lo, x1 - posts * .8, hi, **kw)
        elif door == "side" and abs(w.n[1]) > .9 and w.w > 1.7:
            a = door_x if door_x is not None else .5
            a = (max(p[0] for p in (O[i], O[(i + 1) % n])) - a) if w.n[1] > 0 else a - min(p[0] for p in (O[i], O[(i + 1) % n]))
            for x0, x1 in ((.0, a - .50), (a + .50, w.w)):
                if x1 - x0 > .42:
                    q = max(1, int(round((x1 - x0) / panes)))
                    for k in range(q):
                        c.pane(1, i, x0 + (x1 - x0) * k / q + posts * .6, lo, x0 + (x1 - x0) * (k + 1) / q - posts * .6, hi, **kw)
        else:
            c.panes(1, i, m, lo, hi, posts * .8, posts, **kw)
        if w.n[0] > .35:
            face_on.append(w)
        if sky:
            v = c.wall(2, i)
            if v.w > .5:
                c.pane(2, i, .16, .09, v.w - .16, v.h - .07, **kw)
    if wipers:
        for w in face_on:
            c.bits += K.wiper(w, (w.w * .5, .04), (w.w * .5 + .10, .26), (w.w * .5 + min(.42, w.w * .28), min(.85, w.h * .72)), detailed=detailed)
    # the ways in: upright casings of their own, for the walls lean
    zt = min(head - .02, z0f + 2.12)
    if door == "aft":
        x = X.min() + foot * .0 - (lean if head - sill < 2 else 0) - .02
        c.extra.append(S.box((x, x + 1.0), (door_y - .50, door_y + .50), (z0 + .02, head - .01)))
        q = K.face((x, door_y + .50, z0f), (0, -1, 0), (0, 0, 1), 1.0, head - z0f)
        c.leaf(q, None, .50, .14, .70, min(1.80, zt - z0f - .24), "door_bridge", title=title, low=True)
    if door == "side":
        ys = E(O)[:, 1].max()
        for s in (1, -1):
            y = s * (ys + max(lean * .55, -foot))
            a = door_x if door_x is not None else 0.0
            c.extra.append(S.box((a - .48, a + .48), sorted((y, y - s * .9)), (z0 + .02, head - .01)))
            q = K.face((a + s * .48, y, z0f), (-s, 0, 0), (0, 0, 1), .96, head - z0f)
            c.leaf(q, None, .48, .14, .70, min(1.80, zt - z0f - .24), "door_bridge_" + "ps"[s < 0], left=s > 0, title=title)
    if not light():
        for i in range(n):                                                                        # a drip edge along the sill
            a, b = E([*O[i], sill]), E([*O[(i + 1) % n], sill])
            c.bits += [tube("HOUSE SILL", mat, [a, b], .022, by(6, 4, 4))]
    c.corner_beads(0)
    parts = c.parts()
    top = rings[-1]
    T = top.outline
    z = top.z
    r = K.House([Ring(z - .01, tuple(K.ring_out(T, .02))), Ring(z + .04, tuple(K.ring_out(T, over))), Ring(z + roof - .03, tuple(K.ring_out(T, over * .75 - slope * .95))), Ring(z + roof, tuple(K.ring_out(T, over * .5 - slope)))], .05)
    V, t = arrays(r._solid())
    m = V[t].mean(1)[:, 2]
    N = np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 2]] - V[t[:, 0]])
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    e = (m > z + .02) & (m < z + roof - .02) & (np.abs(N[:, 2]) < .8)
    parts += ([kit.Part("ROOF EDGE", fascia, *kit.auto_smooth(V, t[e], 24))] if e.any() else []) + [kit.Part("ROOF", mat, *kit.auto_smooth(V, t[~e], 24))]
    x0, x1, wide = X.min() - lean, X.max() + lean, 2 * E(O)[:, 1].max()
    if not light():
        parts += [slab("BRIDGE FLOOR", "lining", H.inset(rings[1].outline if sill - z0 > .3 else rings[0].outline, .14 + foot), z0f + .02, z0f + .05), slab("BRIDGE CEILING", "ceiling", H.inset(T, .14), z - .09, z - .06),
                  tube("ROOF GUTTER", mat, [(*p, z + roof - .02) for p in K.ring_out(T, over * .75 - slope * .95)], .014, 5, closed=True)]
        fx = (front if front is not None else X.max()) - .16
        d = desk or min(2.6, wide - 1.3)
        parts += K.console(fx, 0, z0f + .05, d, .60, max(2, int(d / .55)), min(.98, sill - z0f + .10))
        seats = [(0.0,), (0.0,), (.62, -.62)][min(2, chairs)]
        if detailed:
            from . import boat_full
            boat_full.instruments(parts, fx, 0, z0f + .05, d, max(2, int(d / .55)), min(.98, sill - z0f + .10), .60)
        for y in seats:
            at = (fx - 1.22, y, z0f + .05)
            parts += boat_full.pilot_seat(at, 1 if y > 0 else -1) if detailed else K.chair(at, 0)
        parts += [box("BRIDGE LOCKER", "lining", (.55, wide * .32, .92), (x0 + .55 + foot + lean, s * wide * .28, z0f + .50), .02) for s in ((1, -1) if door != "aft" or wide > 2.8 else ())]
        parts += [box("OVERHEAD PANEL", "console", (.26, d * .8, .18), (fx - .25, 0, z - .18), .03)]
        if helm:
            parts += K.person((fx - 1.20, seats[0], z0f + .05), 0, "SITTING", "OFFICE", 1.80, 1, helmet=False)
    return parts, dict(c.moves), z + roof, [tuple(p) for p in K.ring_out(T, over * .5 - slope)]


def deckhouse(outline, z0, z1, work=None, mat="house", r=.10, edge=.06, roof="deck", thick=.07, lean=0.0, rim=True):
    """A house of plate: ``work(c)`` puts its doors, windows and boxes on ``c`` (a ``boat_kit.House`` of one storey). -> parts, moves"""
    O = [tuple(p) for p in ccw(outline)]
    c = K.House([Ring(z0, tuple(O)), Ring(z1, tuple(K.ring_out(O, -lean)) if lean else tuple(O))], r, thick, mat=mat)
    c.drop = .06
    if work:
        work(c)
    c.corner_beads(0)
    parts = c.parts()
    top = c.rings[1].outline
    if rim:
        parts.append(slab("HOUSE EDGE", mat, K.ring_out(top, edge), z1 - .03, z1 + .045))
        parts.append(slab("HOUSE DECK", roof, H.inset(top, .06), z1 + .03, z1 + .058))
    if not light():
        parts.append(slab("CABIN FLOOR", "lining", H.inset(O, thick + .08), z0 + .07, z0 + .10))
        parts.append(slab("CABIN CEILING", "ceiling", H.inset(O, thick + .08), z1 - .14, z1 - .10))
    return parts, dict(c.moves)


def facing(c, d, k=0):
    """The wall of a house that looks most along ``d`` (x, y): its number."""
    n = len(c.rings[k].outline)
    return max(range(n), key=lambda i: c.wall(k, i).n[:2] @ E(d, float) * (1 if c.wall(k, i).w > .3 else .1) + .02 * c.wall(k, i).w)


def porthole(c, i, a, b, r=.17):
    """A round window in its bolted ring."""
    return c.pane(0, i, a - r, b - r, a + r, b + r, r=r * .98, rim=.045, stand=.02, mat="steel" if close() else "frame", lean=False)


def square(c, i, a, b, w=.62, h=.62, r=.10, rim=.05, mat="frame"):
    """A window in a rubber frame, its middle at (a, b) on wall ``i``, metres."""
    return c.pane(0, i, a - w / 2, b - h / 2, a + w / 2, b + h / 2, r=r, rim=rim, stand=.016, mat=mat, lean=False)


# --------------------------------------------------------------------------------------------- towing gear
def drum(r, w, rope=.055, full=1.35, flange=1.75, mat="gear", line="rope", y=0.0):
    """A winch's drum along y with its rope wound on it turn beside turn; ``r`` = its core, ``full`` = how far the rope fills it."""
    n = by(30, 14, 8)
    R = r * full
    out = []
    if light():
        return [cyl("WINCH DRUM", line, (0, y - w / 2, 0), (0, y + w / 2, 0), R, 8), *[cyl("WINCH FLANGE", mat, (0, y + s * w / 2 - .02, 0), (0, y + s * w / 2 + .02, 0), r * flange, 10) for s in (-1, 1)]]
    m = max(4, int(w / rope))
    q = by(5, 3, 2)
    prof = [(0, -w / 2)]
    for k in range(m):
        for a in np.linspace(0, math.pi, q, endpoint=False):
            prof.append((R + rope * .5 * math.sin(a), -w / 2 + w * (k + .5 - .5 * math.cos(a)) / m))
    prof += [(R, w / 2), (0, w / 2)]
    out.append(F.outward(revolve("WINCH ROPE", line, prof, n, "y", 60)).moved(t=(0, y, 0)))
    for s in (-1, 1):
        c = y + s * w / 2
        out += [cyl("WINCH FLANGE", mat, (0, c, 0), (0, c + s * .045, 0), r * flange, by(36, 18, 10), bevel=.008), cyl("WINCH FLANGE", mat, (0, c + s * .045, 0), (0, c + s * .09, 0), r * .55, by(20, 10, 6))]
        if close():
            out += [box("WINCH RIB", mat, (r * 1.1, .03, .03), (0, 0, 0), .006).moved(np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]]), (r * 1.05 * math.cos(a), c + s * .06, r * 1.05 * math.sin(a))) for a in np.arange(6) * math.pi / 3]
    return out


def tow_winch(at, w=1.7, r=.36, drums=2, turn=0.0, mat="gear", node="", line="rope", motor=1, detailed=False):
    """A towing winch across the deck: drums side by side on one shaft between heavy side frames, brake bands with their levers, gear box and motor at the end."""
    H0 = r * 2.05
    out, y = [], -drums * (w + .34) / 2 + .17 + w / 2
    foot = drums * (w + .34) + .5
    for k in range(drums):
        c = y + k * (w + .34)
        out += [p.moved(t=(0, 0, H0)) for p in drum(r, w, line=line, mat=mat, y=c, full=1.35 if k == 0 else 1.22)]
    for k in range(drums + 1):
        c = y - w / 2 - .17 + k * (w + .34)
        V, T = arrays(H.side_prism([(-r * 1.9, 0), (r * 1.9, 0), (r * .62, H0 + r * .62), (-r * .62, H0 + r * .62)], c - .05, c + .05))
        out += [part("WINCH STAND", mat, V, T, 25), cyl("WINCH BEARING", "black", (0, c - .10, H0), (0, c + .10, H0), r * .42, by(18, 10, 6))]
        if not light():
            out += [box("WINCH STAND", mat, (.05, .22, H0 * .9), (s * r * 1.05, c, H0 * .45), .006).moved(t=(0, 0, 0)) for s in (-1, 1)]
    if not light():
        for k in range(drums):
            c = y + k * (w + .34) + w / 2 + .07                                                         # the brake: a band round the flange, its screw and hand wheel
            a = np.linspace(math.radians(-40), math.radians(235), by(20, 10, 5))
            out += [kit.bar("BRAKE BAND", "black", [(r * 1.82 * math.cos(t), c, H0 + r * 1.82 * math.sin(t)) for t in a], [(-.012, -.055), (.012, -.055), (.012, .055), (-.012, .055)], [(math.cos(t), 0, math.sin(t)) for t in a]),
                    cyl("BRAKE SCREW", "steel", (r * 1.9, c, H0 - .15), (r * 1.9, c, H0 + r * 1.9), .025), *F.turned([tube("BRAKE WHEEL", "red", [(.17 * math.cos(t), .17 * math.sin(t), 0) for t in np.linspace(0, 2 * math.pi, by(18, 10, 6), endpoint=False)], .014, 5, closed=True),
                    box("BRAKE WHEEL", "red", (.32, .02, .02), (0, 0, 0), .004), box("BRAKE WHEEL", "red", (.02, .32, .02), (0, 0, 0), .004)], t=(r * 1.9, c, H0 + r * 1.9))]
    e = y + (drums - 1) * (w + .34) + w / 2 + .17
    if motor:
        out += [box("WINCH GEAR", mat, (r * 2.5, .30, r * 2.3), (0, e + .22, H0), .05), box("WINCH MOTOR", mat, (r * 1.2, .55, r * 1.0), (-r * .5, e + .62, H0 + r * .25), .06), cyl("WINCH MOTOR", "black", (-r * .5, e + .88, H0 + r * .25), (-r * .5, e + 1.02, H0 + r * .25), r * .36)]
        if not light():
            out += K.hose([(-r * .5, e + 1.0, H0 + r * .3), (-r * 1.4, e + 1.0, H0 * .8), (-r * 1.9, e + .7, .06), (-r * 3.0, e + .2, .05)], .022) + K.hose([(-r * .4, e + 1.0, H0 + r * .2), (-r * 1.3, e + .9, H0 * .7), (-r * 1.8, e + .6, .06), (-r * 3.0, e + .12, .05)], .022)
            if detailed:
                for u in (.12, .20):
                    out += [cyl("HYDRAULIC GLAND", "steel", (-3*r, e+u, -.04), (-3*r, e+u, .072), .034, 12)]
    out.append(box("WINCH FOOT", mat, (r * 4.4, foot, .09), (0, 0, .045), .012))
    return F.turned(out, z=turn, t=at)


def h_bitt(at, w=1.5, h=1.15, r=.19, turn=0.0, mat="gear", horns=True, detailed=False):
    """The staple the towing rope runs over: two thick posts with a round bar across, its ends bent up."""
    out = [cyl("TOW BITT", mat, (0, s * w / 2, 0), (0, s * w / 2, h * .80), r, by(24, 12, 7)) for s in (-1, 1)]
    e = w / 2 + r * 2.2
    path = [(0, -e, h + .22), (0, -e + .05, h + .03), (0, -w / 2 + r * .4, h * .86), (0, w / 2 - r * .4, h * .86), (0, e - .05, h + .03), (0, e, h + .22)] if horns else [(0, -w / 2 - r, h * .86), (0, w / 2 + r, h * .86)]
    if detailed and horns:
        # Fabricated horns with round cast end fittings.
        for s in (-1, 1):
            out.append(cyl("BITT HORN", mat, (0, s*(e-.13), .86*h), (0, s*e, h+.22), r*1.04, 24, bevel=.055))
        path = [(0, -e+.08, .86*h), (0, e-.08, .86*h)]
        horns = False
    out.append(tube("TOW BITT", mat, F._soft(path, .18) if horns else path, r * 1.04, by(22, 11, 6)))
    out += [box("TOW BITT", mat, (r * 3.4, r * 3.4, .04), (0, s * w / 2, .02), .01) for s in (-1, 1)]
    if not light():
        out += [part("TOW BITT", mat, *arrays(H.side_prism([(-r * 2.8, 0), (-r * .8, 0), (-r * .8, h * .55)], s * w / 2 - .015, s * w / 2 + .015)), 25) for s in (-1, 1)]
    return F.turned(K.boxed(out), z=turn, t=at)


def tow_hook(at, k=1.0, turn=180.0, mat="gear"):
    """A quick-release towing hook on its bracket: arm, buffer spring, the hook lying down."""
    out = [box("TOW HOOK POST", mat, (.34, .42, .95), (0, 0, .475), .03), box("TOW HOOK POST", mat, (.12, .62, .10), (.22, 0, .90), .02), box("TOW HOOK POST", mat, (.12, .62, .10), (.22, 0, .62), .02),
           cyl("TOW HOOK PIN", "steel", (.26, 0, .52), (.26, 0, 1.0), .05), box("TOW HOOK ARM", "orange", (.62, .11, .16), (.56, 0, .76), .03), cyl("TOW HOOK SPRING", "steel", (.42, .13, .76), (.80, .13, .76), .055)]
    a = np.linspace(math.radians(110), math.radians(-150), by(16, 9, 5))
    out.append(tube("TOW HOOK", "orange", [(.86, 0, .80), *[(1.02 + .15 * math.cos(t), 0, .78 + .15 * math.sin(t)) for t in a]], .055, by(12, 8, 5)))
    return F.turned(K.boxed(out), z=turn, t=at) if k == 1 else F.turned([p.moved(np.eye(3) * k) for p in K.boxed(out)], z=turn, t=at)


def roller(a, b, r=.16, mat="steel", stand="gear"):
    """A roller in the bulwark or over the stern, between its two cheeks."""
    a, b = E(a, float), E(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    return [cyl("ROLLER", mat, a, b, r, by(26, 14, 8), bevel=.01), *[cyl("ROLLER STAND", stand, p - d * s * .02, p - d * s * .09, r * 1.35, by(20, 12, 7)) for p, s in ((a, 1), (b, -1))]]


def capstan(at, k=1.0, mat="gear"):
    """An upright capstan with its whelps."""
    out = [cyl("CAPSTAN", mat, (0, 0, 0), (0, 0, .10), .34, by(28, 14, 8)), F.outward(revolve("CAPSTAN", mat, [(0, .10), (.27, .10), (.27, .18), (.18, .32), (.18, .52), (.25, .66), (.25, .74), (.12, .78), (0, .78)], by(28, 14, 8), "z", 30))]
    if close():
        out += [box("CAPSTAN", mat, (.05, .05, .40), (.20 * math.cos(a), .20 * math.sin(a), .42), .015) for a in np.arange(8) * math.pi / 4]
    return [p.moved(np.eye(3) * k, at) for p in out]


def anchor_gear(at, turn=0.0, k=1.0, mat="gear"):
    """A small anchor winch: two chain wheels, warping heads, its motor."""
    out = [box("WINDLASS", mat, (.8, 1.5, .06), (0, 0, .03), .01)]
    for s in (-1, 1):
        out += [box("WINDLASS", mat, (.45, .05, .62), (0, s * .62, .34), .01), cyl("WINDLASS", "steel", (0, s * .26, .5), (0, s * .44, .5), .24, by(16, 10, 6)), cyl("WINDLASS", mat, (0, s * .68, .5), (0, s * .95, .5), .14, by(20, 10, 6), r2=.18),
                cyl("WINDLASS", mat, (0, s * .22, .5), (0, s * .27, .5), .30, by(24, 12, 7))]
    out += [cyl("WINDLASS", "steel", (0, -.98, .5), (0, .98, .5), .045), box("WINDLASS", mat, (.42, .36, .42), (-.30, 0, .34), .04)]
    return F.turned([p.moved(np.eye(3) * k) for p in K.boxed(out)], z=turn, t=at)


def monitor(at, turn=0.0, k=1.0, mat="red", up=18.0, detailed=False):
    """A fire monitor: its pipe, the turning elbow, the long barrel."""
    a = math.radians(up)
    d = E([math.cos(a), 0, math.sin(a)])
    c = E([.10, 0, .62])
    out = [cyl("MONITOR", mat, (0, 0, 0), (0, 0, .42), .085), cyl("MONITOR", "steel", (0, 0, .42), (0, 0, .47), .12), tube("MONITOR", mat, F._soft([(0, 0, .46), (0, 0, .60), c], .06), .075, by(12, 8, 5)),
           tube("MONITOR", mat, [c, c + d * .75, c + d * 1.05], [.075, .055, .095], by(14, 8, 5)), cyl("MONITOR", "black", c + d * 1.05, c + d * 1.12, .10)]
    if detailed:
        out[2:3] = [cyl("MONITOR ELBOW", mat, (0, 0, .45), (0, 0, .65), .084, 24, bevel=.038),
                    cyl("MONITOR ELBOW", mat, (-.025, 0, .58), c, .076, 24)]
    if not light():
        out += [tube("MONITOR WHEEL", "black", [(.10 * math.cos(t) + .02, .19, .52 + .10 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 12, endpoint=False)], .010, 4, closed=True), cyl("MONITOR", "black", (.02, .06, .52), (.02, .19, .52), .02), box("MONITOR WHEEL", "black", (.20, .012, .016), (.02, .19, .52), .002, seg=0), box("MONITOR WHEEL", "black", (.016, .012, .20), (.02, .19, .52), .002, seg=0)]
    return F.turned([p.moved(np.eye(3) * k) for p in K.boxed(out)], z=turn, t=at)


def funnel(at, l=1.1, w=.72, h=2.2, rake=-.30, pipe=2.0, out=0.0, r=.15, mat="funnel", top="black", louvres=True, turn=0.0):
    """A funnel of plate that leans aft, a dark top, its exhaust pipe bent over at the end."""
    def sec(z, g=0.0):
        t = z / h
        ll, x = l * (1 - .14 * t) / 2 + g, rake * t
        ww = w * (1 - .10 * t) / 2 + g
        q = min(ww, ll) * .45
        return [(*p, z) for p in kit.rounded([(x - ll, -ww), (x + ll, -ww), (x + ll, ww), (x - ll, ww)], q, by(5, 3, 1))]
    M = lambda a, b, g=0.0: arrays(m3.Manifold.hull_points(E(sec(a, g) + sec(b, g))))                      # noqa: E731
    parts = [part("FUNNEL", mat, *M(0, h * .84), 30), part("FUNNEL TOP", top, *M(h * .84, h), 30)]
    if not light():
        parts += [part("FUNNEL RIM", top, *M(h - .05, h, .02), 30)]
    p = [(rake, 0, h - .1), (rake * 1.15, out * .3, h + pipe * .55), (rake * 1.3, out * .7, h + pipe * .85), (rake * 1.3 - .45, out, h + pipe)]
    parts += [tube("EXHAUST", "louvre", F._soft(p, .30), r, by(20, 10, 6)), tube("EXHAUST", "dark", [E(p[-1]) - _u(E(p[-1]) - E(p[-2])) * .05, E(p[-1]) + _u(E(p[-1]) - E(p[-2])) * .004], r * .86, by(18, 10, 6))]
    if louvres and not light():
        for s in (1, -1):
            f = K.face((s * l * .30 - .05, s * (w / 2 * .985), h * .30), (-s, 0, 0), (0, 0, 1), l * .6, h * .34)
            parts += K.louvre(f, 0, 0, l * .6, h * .34)
    return F.turned(parts, z=turn, t=at)


def _u(v):
    return v / np.linalg.norm(v)


def ladder_mast(at, h=6.4, w=.44, yards=((.35, 1.5), (.62, 1.9), (.82, 1.5)), mat="house", radars=1, lean=-.02, fold=None, detailed=False):
    """A tug's mast: two uprights with rungs, narrow yards with lamps and aerials, one or two radars on brackets before its foot. ``fold`` = the node it lies down with.
    -> (parts, moves, top)"""
    x, y, z = at
    top = lambda t: E([x + lean * h * t, y, z + h * t])                                              # noqa: E731
    parts, moves = [], {}
    n = by(12, 7, 5)
    parts += [tube("MAST", mat, [top(0) + [0, s * w / 2, 0], top(.62) + [0, s * w / 2, 0], top(.72) + [0, s * w * .30, 0], top(1) + [0, s * w * .24, 0]], .055, n) for s in (-1, 1)]
    if not light():
        parts += [tube("MAST RUNG", mat, [top(t) + [0, -w / 2 * (1 if t < .62 else .6), 0], top(t) + [0, w / 2 * (1 if t < .62 else .6), 0]], .014, by(6, 4, 4)) for t in np.arange(.30, h * .98, .30) / h]
    parts += [box("MAST FOOT", mat, (.5, w + .35, .06), (x, y, z + .03), .01)]
    for t, wide in yards:
        c = top(t)
        parts += [tube("MAST YARD", mat, [c - [0, wide / 2, 0], c + [0, wide / 2, 0]], .024, by(9, 6, 4))]
        if not light():
            parts += [tube("MAST YARD", mat, [c + [0, s * wide * .42, 0], top(t - .05) + [0, s * w * .4, 0]], .013, by(6, 4, 4)) for s in (-1, 1)]
            parts += K.whip(c + [0, wide / 2 - .05, 0], .95 + .4 * (t < .5), (0, 0), .008) + K.mushroom(c + [0, -wide / 2 + .06, 0]) + K.mushroom(c + [0, wide * .28, 0], .06, .10)
    for k in range(radars):
        c = top(.02 + .17 * k) + [.62, 0, .32 + .15 * k]
        parts += K.shelf((c[0] - .10, c[1], c[2]), 1.22, .42, mat)
        if detailed:
            parts += K.shelf((c[0]+.31, c[1], c[2]), .80, .38, mat)
        got, mv = K.radar((c[0] + (.57 if detailed else .15), c[1], c[2] + .012), 1.55 - .35 * k, "radar" + ("" if k == 0 else f"_{k + 1}"), 25 - 60 * k)
        parts += got
        moves.update(mv)
    parts += [tube("MAST STAY", mat, [top(.30) + [0, 0, 0], (x + .75, y + s * .55, z)], .024, by(8, 5, 4)) for s in (-1, 1)] if not fold else []
    return parts, moves, top(1)


def _room_for(parts, x, y, z, r=.24):
    """Can somebody stand at (x, y) on the deck at ``z``? Nothing in the way from the ankles to the head, and something to stand on."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    C = E([(x + a * r, y + b * r, h) for h in (z + .10, z + 1.75) for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))])
    near = [p for p in parts if len(p.T) and (np.asarray(p.V).min(0) < C.max(0)).all() and (np.asarray(p.V).max(0) > C.min(0) - [0, 0, .4]).all()]
    if not near:
        return False
    B = BVHTree.FromPolygons(C.tolist(), [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    below = False
    for p in near:
        V = np.asarray(p.V, float)
        if ((V > C.min(0)) & (V < C.max(0))).all(1).any():
            return False
        t = BVHTree.FromPolygons(V.tolist(), np.asarray(p.T).tolist())
        if t.overlap(B):
            return False
        below = below or all(t.ray_cast(Vector((x + d, y, z + .3)), Vector((0, 0, -1)), .45)[0] is not None for d in (-.12, .12))
    return below


def people(v, places, parts, deck, outfit="OFFSHORE"):
    """Those on deck. ``places`` = [(((x, y, z, turn), …the first that is free), pose, height, look), …]; clear of what stands there, else a step or two beside it."""
    busy = getattr(v, "busy", ()) or ()
    steps = [(0.0, 0.0)] + [(d * math.cos(q), d * math.sin(q)) for d in (.3, .6, .9, 1.2) for q in np.arange(8) * math.pi / 4]
    for places_, pose, high, look in places:
        free = ((x + dx, y + dy, z, turn) for dx, dy in steps for x, y, z, turn in places_
                if not any(q[0] - .35 < x + dx < q[1] + .35 and q[2] - .35 < y + dy < q[3] + .35 and q[4] < z + 1.8 and q[5] > z + .1 for q in busy))
        got = next((q for q in free if light() or _room_for(parts, q[0], q[1], q[2])), None)
        if got:
            parts += K.person(got[:3], got[3], pose, outfit, high, look)


def side_door(c, i, a, z, node, title="Door", window=(.60, .86), w=.72, h=1.75, lamp=True):
    """A door in wall ``i`` of a deck house with a lamp over it and a sign beside it."""
    q = c.wall(0, i)
    c.leaf(0, i, a, z, w, h, node, title=title, window=window, left=q.n[1] > -.1)
    if lamp:
        c.bits += K.wall_lamp(q, a, z + h + .16, .085) + K.sign(q, a + w * .5 + .22, z + 1.35, .15, .15, "green", "white")
        c.bits += K.drip(q, a - .45, a + .45, z + h + .05)


def drop_line(a, b, r=.04, sag=2.0, mat="rope_new", name="TOW ROPE", n=16):
    """A heavy rope that hangs from ``a`` to ``b``."""
    a, b = E(a, float), E(b, float)
    t = np.linspace(0, 1, by(n * 2, n, 6))[:, None]
    return [tube(name, mat, a + (b - a) * t - UP * sag * 4 * t * (1 - t), r, by(10, 7, 4))]


def fire_hose(points, z, mat="red"):
    """A fire hose laid out on deck: from its hydrant to its nozzle. ``points`` = (x, y) …"""
    if light():
        return []
    P = [(x, y, z + .03) for x, y in points]
    (x, y), (u, w) = points[0], points[1]
    q = math.atan2(w - y, u - x)
    n = E(P[-1], float) - E(P[-2], float)
    n /= np.linalg.norm(n)
    end = E(P[-1], float)
    at = E([x + .20 * math.cos(q), y + .20 * math.sin(q), z + .40])
    return K.hydrant((x, y, z), math.degrees(q)) + K.hose([tuple(at), (x + .34 * math.cos(q), y + .34 * math.sin(q), z + .16), (x + .62 * math.cos(q), y + .62 * math.sin(q), z + .03), *P[1:]], .026, mat) + [cyl("NOZZLE", "bronze", end, end + n * .24, .034, 10, r2=.018)]


def ribbon(outline, z0, z1, mat="hull", name="STRIPE", out=.012, gap=None):
    """A painted band round a house, only the skin of it; ``gap`` = (x0, x1, y0, y1) left out, a door."""
    a, b = H.prism(K.ring_out(outline, out), z0, z1), H.prism(K.ring_out(outline, -.02), z0 - 1, z1 + 1)
    M = a - b
    if gap:
        M = M - S.box(gap[:2], gap[2:], (z0 - 1, z1 + 1))
    return [part(name, mat, *arrays(M), 25)]
