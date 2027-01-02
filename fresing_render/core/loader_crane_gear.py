"""What a thing hangs in under a truck crane's hook (task 0897b): a master link with four chains to the thing's upper corners, the same link with two straps
round under it, or a pallet fork. No Blender here.

All in the thing's own frame: x along it, y to its left, z up from the middle of the top of its box. The **ring** is the point the hook takes (the inner top
of the master link, the eye of the fork). The slings are drawn at a row of heights of the ring (``Gear.shapes``): lying on the thing at 0, straight at
``rig``; a chain is as long at every height, what is not held up lies in waves on the thing's own top. In between the shapes are mixed (shape keys).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import lifting_shapes as SH

STEPS = 9                           # heights the slings are drawn at
WAVES = 2                           # the waves of a chain that lies
CHAINS = ((2000, .006), (4000, .008), (6700, .010), (11000, .013), (1e12, .016))      # up to kg on four legs: the chain's bar (m)
STRAPS = ((2000, "violet", .045), (4000, "green", .06), (6000, "yellow", .08), (1e12, "red", .11))      # up to kg on two slings: colour, width (m)
AIR = .03                           # m between a tight chain and what stands on the thing's top


@dataclass(frozen=True)
class Shape:
    """What the gear has to know of a thing: its points and triangles in its own frame, and its top looked at from above."""
    hx: float
    hy: float
    high: float
    x: np.ndarray                   # the grid's middles
    y: np.ndarray
    z: np.ndarray                   # (len(x), len(y)) the highest there, 0 = the top; -high where there is nothing
    P: np.ndarray
    T: np.ndarray

    def top(self, x, y) -> np.ndarray:
        i = np.clip(np.rint((np.asarray(x) - self.x[0]) / (self.x[1] - self.x[0])).astype(int), 0, len(self.x) - 1)
        j = np.clip(np.rint((np.asarray(y) - self.y[0]) / (self.y[1] - self.y[0])).astype(int), 0, len(self.y) - 1)
        return self.z[i, j]


@dataclass
class Gear:
    rig: float                                      # the ring over the top when all is tight
    link: tuple = ()                                # the master link: bar, inner length, inner width
    still: list = field(default_factory=list)       # [Mesh] what stays on the thing
    faces: np.ndarray | None = None
    shapes: list = field(default_factory=list)      # [(ring's height, points)]
    normals: np.ndarray | None = None
    kind: str = ""                                  # "chain" / "web"
    colour: str = ""


def link_for(k: float) -> tuple:
    """The master link for a crane of the size ``k``."""
    return .010 + .006 * k, .11 + .05 * k, .065 + .035 * k


# ------------------------------------------------------------------------------------------------ where it is taken
def corners(s: Shape) -> np.ndarray:
    """(4, 3): where the chains go – the outermost place of each quarter that lies in the thing's upper part and has something under it."""
    X, Y = np.meshgrid(s.x, s.y, indexing="ij")
    inside = (np.abs(X) <= s.hx * .94) & (np.abs(Y) <= s.hy * .94)
    out = []
    for sx, sy in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
        q = inside & (X * sx > 0) & (Y * sy > 0)
        far = np.where(q, np.minimum(X * sx / s.hx, Y * sy / s.hy) + .3 * (X * sx / s.hx + Y * sy / s.hy), -9)
        for part in (.25, .5, .75, .97):                                # the upper quarter, or as far down as it takes
            ok = q & (s.z > -part * s.high - 1e-6) & (far > .55)
            if ok.any():
                break
        else:
            ok = q
        i = np.unravel_index(np.argmax(np.where(ok, far, -99)), far.shape)
        out.append((X[i], Y[i], max(s.z[i], -s.high)))
    return np.array(out)


def rig_for(s: Shape, A, link: float, least: float) -> float:
    """How high the ring has to be so that the tight slings pass over what stands on the thing."""
    rig = least
    for a in A:
        d = math.hypot(a[0], a[1])
        u = np.linspace(.12, .97, 24)
        z = s.top(a[0] * (1 - u), a[1] * (1 - u)) + AIR
        if d > .05:
            rig = max(rig, link + float(((z - a[2]) / u + a[2]).max()))
    return round(rig, 3)


# ------------------------------------------------------------------------------------------------ the way of one leg
def leg(s: Shape, a, G: float, g: float, n: int, off: float) -> np.ndarray:
    """(n, 3): a sling from ``a`` to the ring's lower end ``g`` over the top, tight when that is ``G`` over it. Equal steps along it."""
    a = np.asarray(a, float)
    L = math.sqrt(a[0] ** 2 + a[1] ** 2 + (G - a[2]) ** 2)
    f = min(max(g / G, 0.0), 1.0)
    end = np.array([0.0, 0.0, max(g, 0.0) + off])
    if f > .999:
        return a + (end - (0, 0, off) - a) * np.linspace(0, 1, n)[:, None]
    d = math.hypot(a[0], a[1])
    e = -a[:2] / max(d, 1e-9)
    side = np.array([-e[1], e[0]])
    D = d * (1 - f)
    m = max(12, int(80 * (1 - f)))
    t = np.linspace(0, 1, m)

    def lying(amp):
        w = amp * np.sin(2 * math.pi * max(WAVES * (1 - f), .5) * t) * np.minimum(1, np.minimum(t, 1 - t) * 8)
        xy = a[:2] + e * (t * D)[:, None] + side * w[:, None]
        z = np.maximum(s.top(xy[:, 0], xy[:, 1]), a[2] - .3 * d) + off
        z[0] = a[2]
        z[1:] = np.maximum(z[1:], a[2] + (z[1:] - a[2]) * np.minimum(1, t[1:] * 10))
        return np.c_[xy, z]

    def length(P):
        return float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())
    foot = np.r_[a[:2] + e * D, 0.0]
    foot[2] = max(float(s.top(foot[0], foot[1])), a[2] - .3 * d) + off
    want = L - float(np.linalg.norm(end - foot))
    lo, hi = 0.0, .6 * d + .02
    for _ in range(18):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if length(lying(mid)) < want else (lo, mid)
    up = np.linspace(foot, end, 60)[1:]
    up[:, 2] = np.maximum(up[:, 2], np.where(np.arange(1, 60) < 57, s.top(up[:, 0], up[:, 1]) + off, -9))      # over what stands on the thing
    P = np.concatenate([lying(lo), up])
    q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    at = np.linspace(0, q[-1], n)
    return np.stack([np.interp(at, q, P[:, i]) for i in range(3)], 1)


def frames(P, first=None) -> tuple:
    """(along, across, up) of a line's points: across lies level where it can; ``first`` = across at its start."""
    T = np.gradient(P, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=1), 1e-12)[:, None]
    A = np.cross([0, 0, 1.0], T)
    weak = np.linalg.norm(A, axis=1) < .05
    A[weak] = A[~weak][0] if (~weak).any() else (1.0, 0, 0)
    if first is not None:
        k = np.clip(np.linspace(0, len(P) / 6, len(P)), 0, 1)[:, None]
        sign = np.sign(A[min(len(A) - 1, len(A) // 6)] @ first) or 1.0
        A = A * sign * k + np.asarray(first, float) * (1 - k)
    A -= T * (A * T).sum(1)[:, None]
    A /= np.maximum(np.linalg.norm(A, axis=1), 1e-12)[:, None]
    return T, A, np.cross(T, A)


# ------------------------------------------------------------------------------------------------ chains
def chains(s: Shape, kg: float, k: float, least: float) -> Gear:
    d = next(x for w, x in CHAINS if kg <= w)
    link = link_for(k)
    bolt = SH.eye_bolt(max(.012, d * 2))
    eye = float(bolt.points["eye"][2])
    A = corners(s) + (0, 0, eye)
    g = Gear(rig_for(s, A, link[1], least), link, kind="chain")
    G = g.rig - link[1]
    one = SH.chain_link(d)
    F, n0, counts = [], 0, []
    for a in A:
        turn = np.eye(4)
        w = math.atan2(-a[1], -a[0]) - math.pi / 2                     # the eye's plane looks to the middle
        turn[:2, :2] = [[math.cos(w), -math.sin(w)], [math.sin(w), math.cos(w)]]
        turn[:3, 3] = a - (0, 0, eye)
        g.still.append(bolt.moved(turn))
        L = math.sqrt(a[0] ** 2 + a[1] ** 2 + (G - a[2]) ** 2)
        n = max(3, int(round(L / (3 * d))))
        counts.append(n)
        for _ in range(n):
            F.append(one.tris + n0)
            n0 += len(one.verts)
    g.faces = np.concatenate(F)
    N1 = SH.vertex_normals(one)
    for h in np.linspace(0, G, STEPS):
        V, N = [], []
        for a, n in zip(A, counts):
            P = leg(s, a, G, float(h), 2 * n + 1, .7 * d)
            T, X, Y = frames(P)
            T, X, Y, C = T[1::2], X[1::2], Y[1::2], P[1::2]
            q = math.pi / 4 + math.pi / 2 * (np.arange(n) % 2)[:, None]
            X, Y = X * np.cos(q) + Y * np.sin(q), Y * np.cos(q) - X * np.sin(q)
            R = np.stack([X, Y, T], 2)
            V.append((np.einsum("nij,vj->nvi", R, one.verts) + C[:, None]).reshape(-1, 3))
            N.append(np.einsum("nij,vj->nvi", R, N1).reshape(-1, 3))
        g.shapes.append((float(h) + link[1] * (h > 0), np.concatenate(V)))
    g.shapes = _heights(g.shapes, G, link[1])
    g.normals = np.concatenate(N)
    return g


def _heights(shapes, G, link) -> list:
    """The ring's height for each drawing: the link lies flat at 0 and stands on its end from its own length on."""
    return [(ring_of(h, link), V) for h, (_r, V) in zip(np.linspace(0, G, len(shapes)), shapes)]


def ring_of(low: float, link: float) -> float:
    return low + link * min(1.0, low / (.5 * link))


def low_of(ring, link: float) -> np.ndarray:
    """The height of the link's lower end for a height of the ring."""
    ring = np.asarray(ring, float)
    return np.where(ring < 1.5 * link, ring / 3, ring - link)


def tilt_of(ring, link: float) -> np.ndarray:
    """How far the link lies: 90 degrees flat on the top, 0 upright."""
    low = low_of(ring, link)
    return np.arccos(np.clip((np.asarray(ring, float) - low) / link, 0, 1))


# ------------------------------------------------------------------------------------------------ straps
def cut(s: Shape, x: float) -> np.ndarray:
    """(m, 2) y, z: the thing's outline (without its hollows) at ``x`` along it."""
    A, B, C = (s.P[s.T[:, i]] for i in range(3))
    out = []
    for a, b in ((A, B), (B, C), (C, A)):
        q = (a[:, 0] - x) * (b[:, 0] - x) < 0
        t = ((x - a[q, 0]) / (b[q, 0] - a[q, 0]))[:, None]
        out.append(a[q, 1:] + (b[q, 1:] - a[q, 1:]) * t)
    P = np.concatenate(out)
    if len(P) < 3 or np.ptp(P[:, 0]) < .02:                              # nothing there: its box
        P = np.array([(y, z) for y in (-s.hy, s.hy) for z in (-s.high, 0.0)])
    return hull(P)


def hull(P) -> np.ndarray:
    """The convex outline of points, against the clock."""
    P = np.unique(np.round(P, 5), axis=0)
    def half(Q):
        out = []
        for p in Q:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 1e-9:
                out.pop()
            out.append(p)
        return out[:-1]
    return np.array(half(P) + half(P[::-1]))


def round_under(H, top: float) -> tuple:
    """(the points of the outline a strap lies on from the left tangent down, under and up to the right one) for a ring at (0, top)."""
    n = len(H)
    ring = np.array([0.0, top])
    e = np.roll(H, -1, axis=0) - H
    sees = e[:, 0] * (ring[1] - H[:, 1]) - e[:, 1] * (ring[0] - H[:, 0]) < 0       # an edge the ring looks at from outside
    if not sees.any() or sees.all():
        i, j = int(np.argmin(H[:, 0])), int(np.argmax(H[:, 0]))
    else:
        first = next(i for i in range(n) if sees[i] and not sees[i - 1])           # against the clock: the right end of the seen edges ...
        k = first
        while sees[k % n]:
            k += 1
        j, i = first, k % n                                                        # ... to the left end
    out = [H[i]]
    while i != j:
        i = (i + 1) % n
        out.append(H[i])
    return np.array(out)


def ribbon(P, X, U, wide: float, thick: float) -> np.ndarray:
    """(n, 8, 3) a flat strap's sections: ``X`` across it, ``U`` out of its face."""
    w, t, c = wide / 2, thick / 2, min(thick * .5, wide * .1)
    S = np.array([(-w, -t + c * .4), (-w + c, -t), (w - c, -t), (w, -t + c * .4), (w, t - c * .4), (w - c, t), (-w + c, t), (-w, t - c * .4)])
    return P[:, None] + X[:, None] * S[None, :, :1] + U[:, None] * S[None, :, 1:]


def _skin(n: int, start: int = 0) -> np.ndarray:
    F = []
    for i in range(n - 1):
        for q in range(8):
            a, b = start + i * 8 + q, start + i * 8 + (q + 1) % 8
            F += [(a, b, b + 8), (a, b + 8, a + 8)]
    for z, turn in ((start, 1), (start + (n - 1) * 8, -1)):
        F += [(z, z + q + 1, z + q)[::turn] for q in range(1, 7)]
    return np.array(F)


def straps(s: Shape, kg: float, k: float, least: float) -> Gear:
    colour, wide = next((c, w) for m, c, w in STRAPS if kg <= m)
    thick, link = .006 + .02 * wide, link_for(k)
    at = min(s.hx * .55, max(s.hx - .10, s.hx * .4))
    wide = min(wide, s.hx * .35)
    g = Gear(least, link, kind="web", colour=colour)
    cuts = [cut(s, x) for x in (at, -at)]
    under = []
    for x, H in zip((at, -at), cuts):
        under.append((x, round_under(H, max(least - link[1], .1))))
    A = []
    for x, U in under:
        A += [(x, U[0][0], U[0][1]), (x, U[-1][0], U[-1][1])]
    g.rig = rig_for(s, np.array(A), link[1], least)
    G = g.rig - link[1]
    for x, U in under:                                                  # what lies round it stays
        out = U - U.mean(0)
        out = out / np.maximum(np.linalg.norm(out, axis=1), 1e-9)[:, None]
        Q = U + out * thick * .6
        Q[:, 1] = np.maximum(Q[:, 1], -s.high + thick * .6)
        P = np.c_[np.full(len(Q), x), Q]
        T = np.gradient(P, axis=0)
        T /= np.maximum(np.linalg.norm(T, axis=1), 1e-9)[:, None]
        X = np.tile([1.0, 0, 0], (len(P), 1))
        V = ribbon(P, X, np.cross(T, X), wide, thick).reshape(-1, 3)
        g.still.append(SH.Mesh(V, _skin(len(P))))
    n = 60
    g.faces = np.concatenate([_skin(n, i * n * 8) for i in range(4)])
    for h in np.linspace(0, G, STEPS):
        V = []
        for a in A:
            sg = np.sign(a[1]) or 1.0
            start = np.array(a) + (0, sg * thick * .4, thick * .5)
            P = leg(s, start, G, float(h), n, thick * .7)
            T, X, U = frames(P, (1.0, 0, 0))
            taper = np.clip((n - 1 - np.arange(n)) / (n * .12), .45, 1)[:, None]      # gathered in the link
            V.append((ribbon(P, X, U, wide, thick) - P[:, None]) * taper[:, None] + P[:, None])
        g.shapes.append((0.0, np.concatenate([v.reshape(-1, 3) for v in V])))
    g.shapes = _heights(g.shapes, G, link[1])
    g.normals = SH.vertex_normals(SH.Mesh(g.shapes[-1][1], g.faces))
    return g


# ------------------------------------------------------------------------------------------------ the pallet fork
BACK = .10                          # m the fork's upright stands behind the thing


def fork_rig(high: float) -> float:
    return .42


def fork(hx: float, hy: float, high: float, kg: float) -> list:
    """The fork's pieces as the app's vehicles draw them (``kit.Part``), standing in the pallet; its eye is the ring."""
    from .vehicles.kit import FRONT, SIDE, plate, rounded, tube
    from .vehicles.cranes._tools import rbox
    f = .8 + min(kg, 2500) / 5000
    back, rig = -hx - BACK, fork_rig(high)
    low, top = -high + .035, rig - .10 * f
    half = min(max(.45 * hy, .10), .35)
    H = top + .06 - low
    a, b = .05 * f, .045 * f
    arm = [(back - a, top - .16 * f), (back + a, top - .16 * f), (back + a + .10 * f, top - .05 * f), (.07 * f, top - .05 * f), (.09 * f, top), (.07 * f, top + .06 * f), (back - a, top + .06 * f)]
    out = [rbox("FORK UPRIGHT", "body", (.10 * f, .12 * f, H), (back, 0, low + H / 2 - .02), .012, 3)]
    out += [plate("FORK ARM", "body", arm, SIDE, q * .055 * f - .007, q * .055 * f + .007, .003) for q in (1, -1)]
    out.append(plate("FORK BRACE", "body", [(back + a, top - .75 * f), (back + a, top - .60 * f), (-hx * .2, top - .05 * f), (-hx * .2 - .14 * f, top - .05 * f)] if top - .1 * f > .25 else
                     [(back + a, top - .30 * f), (back + a, top - .16 * f), (back + a + .16 * f, top - .05 * f), (back + a + .03, top - .05 * f)], SIDE, -.012, .012, .002))
    eye = [(.05 * math.cos(t), .05 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 24, endpoint=False)]
    out.append(plate("FORK EYE", "chassis", rounded([(-.09, top - .05 * f), (.09, top - .05 * f), (.075, rig + .035), (-.075, rig + .035)], .03, 5), SIDE, -.014, .014, .002,
                     holes=([(x, rig - .05 + z) for x, z in eye],)))
    out.append(rbox("FORK BAR", "body", (.09 * f, 2 * half + .22, .12 * f), (back, 0, low + .16), .010, 3))
    for q in (1, -1):
        P = [(back - .03, low + .24), (back + .015, low + .24), (back + .02, low + .045), (hx * .85, low + .014), (hx * .85, low), (back, low), (back - .03, low + .03)]
        out.append(plate("FORK TINE", "steel", P, SIDE, q * half - .05, q * half + .05, .004))
        out.append(rbox("TINE HOLDER", "chassis", (.12 * f, .13, .16), (back - .005, q * half, low + .17), .010, 1))
    out.append(plate("FORK SIGN", "yellow_hose", rounded([(-.05, -.08), (.05, -.08), (.05, .08), (-.05, .08)], .008, 2), FRONT, back - .05 * f - .003, back - .05 * f).moved(t=(0, 0, low + H * .6)))
    z0 = low + min(H * .55, .9)
    out.append(tube("FORK CHAIN", "galv", [(back + b, .05, z0), (back + b + .02, .06, z0 - .12), (back + b, .05, z0 - .24)], .008, 8, spline=5))
    return out
