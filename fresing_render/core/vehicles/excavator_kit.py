"""What excavators are made with (task 0908b; no Blender): welded boxes, cast bosses, pins with their keepers, pipes with clamps, sheet-metal doors.

On top of ``machine_kit`` (0891b). A module that uses either wears ``@drawn``: it tells the kit which level is being made. The way to a good excavator
and what each piece costs: ``tasks/0908/EXCAVATOR-WAY.md``. Metres; x forward, y left, z up; a plate is drawn in x – z and pushed along y.
"""
from __future__ import annotations

import functools
import contextlib
import math

import numpy as np

from . import machine_kit as K
from .kit import FRONT, SIDE, TOP, Model, bar, circle, cross, m3, part, prism, rbox, revolve, rounded, solid          # noqa: F401
from .kit import Part, tube as _tube
from .machine_kit import arc, through                              # noqa: F401

BOTH = (1, -1)


def drawn(make):
    """For a module's ``make(v)``: the kit draws at the level asked for."""
    @functools.wraps(make)
    def at(v, *more):
        was = K.DETAIL[0]
        K.DETAIL[0] = v.level
        try:
            with K.flats_keep():                                      # a flat face keeps its own shine, the bevel beside it does the turning
                out = make(v, *more)
        finally:
            K.DETAIL[0] = was
        return out if isinstance(out, Model) else Model([p for p in flat(out)])
    return at


def flat(q) -> list:
    """Pieces in lists of lists as one list."""
    out = []
    for p in q:
        out += flat(p) if isinstance(p, (list, tuple)) else [p] if p is not None else []
    return out


def near() -> bool:
    return K.DETAIL[0] != "light"


@contextlib.contextmanager
def level(name):
    """Draw a small thing as another level would."""
    was, K.DETAIL[0] = K.DETAIL[0], name
    try:
        yield
    finally:
        K.DETAIL[0] = was


def pick(close, near_, light):
    return close if K.close() else near_ if near() else light


def few(*ps) -> list:
    """Only at Close-up."""
    return flat(ps) if K.close() else []


def lean(P, tol=None) -> np.ndarray:
    """A drawn line as this level needs it: at Normal and in traffic without the points nobody sees."""
    P = np.asarray(P, float)
    if K.close() and tol is None:
        return P
    tol, keep = tol or (.004 if near() else .02), [0]

    def cut(a, b):
        if b - a < 2:
            return
        d = P[b] - P[a]
        n = max(np.linalg.norm(d), 1e-9)
        q = P[a + 1:b] - P[a]
        off = np.abs(d[0] * q[:, 1] - d[1] * q[:, 0]) / n
        k = int(off.argmax())
        if off[k] > tol:
            cut(a, a + 1 + k)
            keep.append(a + 1 + k)
            cut(a + 1 + k, b)
    cut(0, len(P) - 1)
    return P[[*keep, len(P) - 1]]


def less(P, tol=.0025) -> np.ndarray:
    """A closed outline with only the points this level needs."""
    P = np.asarray(P, float)
    if K.close() or len(P) < 9:
        return P
    k = int(np.argmax(((P - P[0]) ** 2).sum(1)))                      # (in two halves: a line that runs back to itself has no length)
    return np.concatenate([lean(P[:k + 1], tol)[:-1], lean(np.concatenate([P[k:], P[:1]]), tol)[:-1]])


def straighter(P, tol=.0016) -> np.ndarray:
    """A hose's or pipe's points without the ones that lie on a straight stretch."""
    P = np.asarray(P, float)
    if len(P) < 3:
        return P
    d = P[-1] - P[0]
    t = np.clip((P[1:-1] - P[0]) @ d / max(d @ d, 1e-12), 0, 1)[:, None]
    off = np.linalg.norm(P[1:-1] - P[0] - t * d, axis=1)
    k = int(off.argmax()) + 1
    return np.concatenate([straighter(P[:k + 1], tol)[:-1], straighter(P[k:], tol)]) if off[k - 1] > tol else P[[0, -1]]


def slab(name, mat, outline, frame, w0, w1, r=.003, node="body", holes=(), seg=None, both=True, angle=42):
    """``machine_kit.slab``, at Normal with the points that count."""
    return K.slab(name, mat, less(outline), frame, w0, w1, r, node, [less(h) for h in holes], seg, both, angle)


def turned(name, mat, prof, n=48, angle=32):
    """A turned part about y with just so many sides: [(radius, y)] closed by itself, its rims sharp."""
    return K._revolved(name, mat, [*prof, prof[0]], n, max(angle, 380 / n if n > 7 else 0))


def seal(name, outline, where, w=.010, up=.008):
    return K.seal(name, less(outline, .016), where, w, up)


def shifted(P, t) -> np.ndarray:
    """A line moved ``t`` to its left."""
    P = np.asarray(P, float)
    d = np.diff(P, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1), 1e-12)[:, None]
    n = np.stack([-d[:, 1], d[:, 0]], 1)
    m = np.concatenate([n[:1], n[:-1] + n[1:], n[-1:]])
    m /= np.linalg.norm(m, axis=1)[:, None]
    k = np.concatenate([[1.0], 1 / np.clip((m[1:-1] * n[1:]).sum(1), .5, 1), [1.0]])
    return P + m * (k * t)[:, None]


# --------------------------------------------------------------------------------------------- smooth surfaces (the rule of 0885)
def cushion(corners, radii, frame, w0, w1, r, n=8, seg=6) -> "m3.Manifold":
    """A body with round edges in even rows of points: the outline ``corners`` with ``radii`` pushed along the frame's third axis, both rims round with ``r``
    (a pair: at w0, at w1). Its reflection runs evenly because no point stands out of its row; ``pressed`` makes a piece of it."""
    P = K._ccw(rounded(corners, radii, n))
    r0, r1 = (r, r) if np.isscalar(r) else r
    a = np.linspace(0, math.pi / 2, seg + 1)
    rows = [(r0 * (1 - math.sin(t)), w0 + r0 - r0 * math.cos(t)) for t in a] if r0 > 0 else [(0, w0)]
    rows += [(r1 * (1 - math.cos(t)), w1 - r1 + r1 * math.sin(t)) for t in a] if r1 > 0 else [(0, w1)]
    V = np.concatenate([np.concatenate([K._ring(P, d) if d > 0 else P, np.full((len(P), 1), w)], 1) for d, w in rows])
    m, i = len(P), np.arange(len(P))
    j = (i + 1) % m
    T = [q for k in range(len(rows) - 1) for q in (np.stack([k * m + i, k * m + j, k * m + m + j], 1), np.stack([k * m + i, k * m + m + j, k * m + m + i], 1))]
    for k, turn in ((0, True), (len(rows) - 1, False)):
        t = np.asarray(m3.triangulate([V[k * m:k * m + m, :2]]), int).reshape(-1, 3)
        T.append((t[:, ::-1] if turn else t) + k * m)
    F = np.asarray(frame, float)
    T = np.concatenate(T)
    M = m3.Manifold(m3.Mesh64(V @ F.T, (T if np.linalg.det(F) > 0 else T[:, ::-1]).astype(np.uint64)))
    assert M.status() == m3.Error.NoError and M.volume() > 0, M.status()
    return M


class Curve:
    """The true curve of a ``cushion``: which way its surface faces at a place on it."""
    def __init__(self, corners, radii, frame, w0, w1, r):
        P = K._ccw(rounded(corners, radii, 60))
        q = np.linalg.norm(P - np.roll(P, 1, 0), axis=1) > 1e-9
        self.P, self.frame, self.w = P[q], np.asarray(frame, float), (w0, w1)
        self.r = (r, r) if np.isscalar(r) else tuple(r)
        d = np.roll(self.P, -1, 0) - self.P
        long = np.linalg.norm(d, axis=1)
        e = np.stack([d[:, 1], -d[:, 0]], 1) / long[:, None]           # the way out of each piece of the line
        k = (long > .02)[:, None]                                      # a flat keeps its own direction up to its ends
        b, g = np.roll(e, 1, 0), np.roll(k, 1, 0)
        n = np.where(k & ~g, e, np.where(g & ~k, b, e + b))
        self.n = n / np.linalg.norm(n, axis=1)[:, None]

    def at(self, V):
        """-> (the way out, how far off the surface a place lies)."""
        Q = np.asarray(V, float) @ np.linalg.inv(self.frame).T
        A, B = self.P, np.roll(self.P, -1, 0)
        d = B - A
        N, off = np.zeros((len(Q), 3)), np.zeros(len(Q))
        for i in range(0, len(Q), 2000):
            p = Q[i:i + 2000]
            t = np.clip(((p[:, None, :2] - A) * d).sum(2) / (d * d).sum(1), 0, 1)
            g = p[:, None, :2] - A - t[:, :, None] * d
            k = (g * g).sum(2).argmin(1)
            j = np.arange(len(p))
            t = t[j, k][:, None]
            n = self.n[k] * (1 - t) + np.roll(self.n, -1, 0)[k] * t
            n /= np.linalg.norm(n, axis=1)[:, None]
            inside = -np.einsum("ij,ij->i", g[j, k], n)
            s = np.zeros(len(p))
            for w, r, q in ((self.w[0], self.r[0], -1), (self.w[1], self.r[1], 1)):
                if r > 0:
                    x = (r - (w - p[:, 2]) * q) / r
                    s = np.where(x > 0, q * np.minimum(x, 1), s)
            c = np.sqrt(1 - s * s)
            r = np.where(s < 0, self.r[0], self.r[1])
            face = np.minimum(np.abs(p[:, 2] - self.w[0]), np.abs(p[:, 2] - self.w[1])) < 1e-5
            flat = face & (inside > r - 1e-5)
            N[i:i + 2000] = np.concatenate([n * c[:, None], s[:, None]], 1)
            off[i:i + 2000] = np.where(flat, 0, np.abs(inside - r * (1 - c)))
        return N @ self.frame.T, off


def pressed(name, mat, corners, radii, frame, w0, w1, r, n=None, seg=None, node="body"):
    """``cushion`` as a piece whose shine is worked out from its true curve."""
    M = cushion(corners, radii, frame, w0, w1, r, n or pick(10, 5, 1), seg or pick(6, 3, 1))
    return true(solid(name, mat, M, 32, node), Curve(corners, radii, frame, w0, w1, r))


def true(p, c):
    """The shine of a piece cut from a ``cushion`` taken from its ``Curve`` wherever its surface is that body's: also beside a cut."""
    if near() and len(p.V):
        g, off = c.at(p.V)
        ok = (off < .0025) & (np.einsum("ij,ij->i", g, p.N) > .75)
        p.N[ok] = g[ok]
    return p


def skin(name, mat, G, closed=True, ends=((0, 0, -1), (0, 0, 1)), node="body"):
    """A surface through even rows of points ``G`` (rows, points, 3), its shine from its own slope; ``closed`` = every row runs round; ``ends`` = which way the
    first and the last row's face looks (None = open)."""
    G = np.asarray(G, float)
    k, n = G.shape[:2]
    if closed:
        a = np.roll(G, -1, 1) - np.roll(G, 1, 1)
    else:
        a = np.gradient(G, axis=1)
    b = np.gradient(G, axis=0)
    for q, e in ((0, ends[0]), (-1, ends[1])):                        # the rims run into flat faces
        if e is not None:
            b[q] = b[q] - (b[q] @ np.asarray(e, float))[:, None] * np.asarray(e, float)
    N = np.cross(a, b)
    N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-12)
    V, Ns, T, i = [G.reshape(-1, 3)], [N.reshape(-1, 3)], [], np.arange(n if closed else n - 1)
    j = (i + 1) % n
    for q in range(k - 1):
        T += [np.stack([q * n + i, q * n + j, q * n + n + j], 1), np.stack([q * n + i, q * n + n + j, q * n + n + i], 1)]
    T = np.concatenate(T)
    c = np.cross(V[0][T[:, 1]] - V[0][T[:, 0]], V[0][T[:, 2]] - V[0][T[:, 0]])
    if np.einsum("ij,ij->i", c, Ns[0][T[:, 0]]).sum() < 0:
        T = T[:, ::-1]
    from .kit import Part
    out = [Part(name, mat, V[0], T, Ns[0], node)]
    return out[0]


def lid(name, mat, P, to, node="body"):
    """A flat face over a closed row of points, looking ``to``."""
    from .kit import Part
    P, t = np.asarray(P, float), np.asarray(to, float)
    u = np.cross([0, 1.0, 0] if abs(t[1]) < .9 else [1.0, 0, 0], t)
    Q = np.stack([P @ u, P @ np.cross(t, u)], 1)
    ccw = np.sum(Q[:, 0] * np.roll(Q[:, 1], -1) - np.roll(Q[:, 0], -1) * Q[:, 1]) > 0
    T = np.asarray(m3.triangulate([Q if ccw else Q[::-1]]), int).reshape(-1, 3)
    return Part(name, mat, P.copy(), T if ccw else len(P) - 1 - T, np.tile(t, (len(P), 1)), node)


def whole(ps, node="body"):
    """Pieces of one name as one."""
    from .kit import Part
    n, V, T, N = 0, [], [], []
    for p in ps:
        V.append(p.V), T.append(p.T + n), N.append(p.N)
        n += len(p.V)
    return Part(ps[0].name, ps[0].mat, np.concatenate(V), np.concatenate(T), np.concatenate(N), node)


# --------------------------------------------------------------------------------------------- plates and welds
def fillet(P, u, v, r, mat="weld", closed=False, name="WELD") -> list:
    """The weld in the corner two plates make along ``P`` (n, 3): ``u`` / ``v`` = the ways out along the one and the other plate (one each, or one per point), ``r`` =
    how far it reaches up both. Only its round face: nobody sees the rest. Close-up only."""
    if not K.close():
        return []
    from .kit import Part
    P = np.asarray(P, float)
    u, v = (np.broadcast_to(np.asarray(q, float), P.shape) for q in (u, v))
    u, v = (q / np.linalg.norm(q, axis=1)[:, None] for q in (u, v))
    k = np.full(len(P), float(r))[:, None]
    if not closed:
        k[[0, -1]] *= .55                                              # it ends in a small crater
    m = (u + v) / np.linalg.norm(u + v, axis=1)[:, None]
    V = np.stack([P + u * k, P + (u + v) * k * .62, P + v * k], 1)
    N = np.stack([.88 * u + .47 * v, m, .47 * u + .88 * v], 1)
    N /= np.linalg.norm(N, axis=2)[:, :, None]
    n = len(P)
    i = np.arange(n if closed else n - 1)
    j = (i + 1) % n
    T = np.concatenate([np.concatenate([np.stack([3 * i + c, 3 * j + c, 3 * j + c + 1], 1), np.stack([3 * i + c, 3 * j + c + 1, 3 * i + c + 1], 1)]) for c in (0, 1)])
    V, N = V.reshape(-1, 3), N.reshape(-1, 3)
    if np.einsum("ij,ij->i", np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), N[T[:, 0]]).sum() < 0:
        T = T[:, ::-1]
    return [Part(name, mat, V, T, N, "body")]


def round_weld(o, y, out, r, mat="weld", closed=True) -> list:
    """The weld round a plate with the outline ``o`` (x, z) that lies on a side at ``y``, seen from ``out`` (+1 / -1)."""
    if not K.close():
        return []
    o = np.asarray(o, float)
    keep = np.linalg.norm(o - np.roll(o, 1, 0), axis=1) > 1e-5
    o = K._ccw(o[keep] if closed else o)
    d = np.roll(o, -1, 0) - np.roll(o, 1, 0) if closed else np.gradient(o, axis=0)
    n = np.stack([d[:, 1], 0 * d[:, 0], -d[:, 0]], 1)
    return fillet(np.stack([o[:, 0], np.full(len(o), y), o[:, 1]], 1), n, (0, out, 0), r, mat, closed)


def ring_weld(at, r, y, out, size, mat="weld", n=28) -> list:
    """The weld round a boss of the radius ``r`` on a side plate at ``y``."""
    return round_weld(circle(at[0], at[2], r, n), y, out, size, mat)


def bead(line, y, up, out, r, mat="weld", name="WELD") -> list:
    """The weld in the corner of two plates: ``line`` in x – z at the height ``y``; ``up`` = +1 / -1 on which side of the line the plate stands, ``out`` = +1 / -1
    the side (y) it is seen from. Close-up only."""
    if not K.close():
        return []
    line = np.asarray(line, float)
    d = np.gradient(line, axis=0)
    n = np.stack([-d[:, 1], np.zeros(len(d)), d[:, 0]], 1) * up
    return fillet(np.stack([line[:, 0], np.full(len(line), y), line[:, 1]], 1), n, (0, out, 0), r, {"body": "weld", "blackpaint": "blackweld", "chassis": "blackweld"}.get(mat, mat), name=name)


def seam(a, b, y, out, r=.007, mat="weld") -> list:
    """A butt weld across a side plate from ``a`` to ``b`` (x, z): a low flat bead."""
    if not K.close():
        return []
    n = 2
    P = np.stack([np.linspace(a[0], b[0], n), np.full(n, y), np.linspace(a[1], b[1], n)], 1)
    return [bar("WELD", mat, P, [(-.0005, -r), (r * .30, -r * .45), (r * .30, r * .45), (-.0005, r)], (0, out, 0), angle=60)]


def box(name, top, low, wide, t=.012, lip=.014, plate=.016, mat="body", ends=True, r=.004) -> list:
    """A welded box: two side plates standing between a top and a bottom plate that reach ``lip`` over them, with the weld in all four corners.
    ``top`` / ``low`` = its outer lines in x – z, both from the rear to the front."""
    top, low = lean(top), lean(low)
    out, h = [], wide / 2
    if not near():
        return [slab(name, mat, np.concatenate([low, top[::-1]]), SIDE, -h, h, 0)]
    ti, li = shifted(top, -plate), shifted(low, plate)
    side = np.concatenate([li, ti[::-1]])
    for q in BOTH:
        out.append(slab(name, mat, side, SIDE, *sorted((q * (h - lip - t), q * (h - lip))), 0))
        out += bead(ti, q * (h - lip), -1, q, .009, mat) + bead(li, q * (h - lip), 1, q, .009, mat)
    for outer, inner in ((top, ti), (low, li)):
        out.append(slab(name + " PLATE", mat, np.concatenate([inner, outer[::-1]]), SIDE, -h, h, r if K.close() else 0, seg=1))
    if ends:                                                          # closed at both ends
        for i in (0, -1):
            a, b = side[0 if i == 0 else len(li) - 1], side[-1 if i == 0 else len(li)]
            d = (b - a) / np.linalg.norm(b - a)
            n = np.array([d[1], -d[0]]) * (.006 if i == 0 else -.006)
            out.append(slab(name, mat, np.array([a + n, b + n, b - n, a - n]), SIDE, -h + lip + t / 2, h - lip - t / 2, 0))
    return out


def ear(name, outline, y, thick, holes=(), r=.005, mat="body") -> list:
    """A pair of plates standing at ``y`` to both sides, ``thick`` thick (outwards from ``y``)."""
    return [slab(name, mat, outline, SIDE, *sorted((q * y, q * (y + thick))), r if K.close() else 0, seg=1, holes=holes if K.close() else ()) for q in BOTH]


# --------------------------------------------------------------------------------------------- pins and bosses
def boss(name, at, half, r, bore=0.0, mat="body", edge=.008, collar=0.0) -> list:
    """A cast eye along y: a turned body with round rims; ``collar`` = a thicker middle by so much."""
    n = pick(32, 12, 8)
    e = edge if K.close() else 0
    p = [(bore, -half), (r - e, -half), (r - .29 * e, -half + .29 * e), (r, -half + e)] if e else [(bore, -half), (r, -half)]
    prof = p + ([(r, -half * .5), (r + collar, -half * .5 + collar), (r + collar, half * .5 - collar), (r, half * .5)] if collar and K.close() else []) + [(a, -b) for a, b in p[::-1]]
    return [turned(name, mat, prof, n).moved(t=(at[0], at[1], at[2]))]


def pin(name, at, half, r, keeper=1, turn=90.0, side=(1, -1), mat="castiron", head=True) -> list:
    """A pin along y that comes out ``half`` to both sides: on the sides ``side`` a flat head with its grease nipple, and the plate with two screws that keeps the
    pin from turning, lying ``turn`` degrees round; ``keeper`` = on which side (0 = none)."""
    x, y, z = at
    if not near():
        return [tube(name, mat, [(x, y - half, z), (x, y + half, z)], r, 5)]
    n = pick(24, 12, 6)
    e = r * .10
    out = [turned(name, mat, [(0, -half), (r - e, -half), (r, -half + e), (r, half - e), (r - e, half), (0, half)] if K.close() else [(0, -half), (r, -half), (r, half), (0, half)], n).moved(t=at)]
    if not K.close():
        return out
    for q in side:
        end = np.array([x, y + q * half, z])
        out.append(turned("GREASE HOLE", "dark", [(r * .24, 0), (0, .0006)] if q > 0 else [(0, -.0006), (r * .24, 0)], 9).moved(t=end))
        out.append(revolve("GREASE NIPPLE", "brass", [(0, .015), (.0045, .011), (.0033, .006), (.0055, .004), (.0055, 0)], 6, "z").moved(K._turn((0, q, 0)), end))
    if keeper:
        a = math.radians(turn)
        u, w = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
        P = np.array([x, y + keeper * (half - .004), z]) + u * r * 1.02
        R = np.stack([w, u, np.cross(w, u)], 1)
        o = rounded([(-r * .85, -r * .28), (r * .85, -r * .28), (r * .85, r * .30), (-r * .85, r * .30)], r * .12, 2)
        out.append(slab("PIN KEEPER", mat, o, K.FLAT, -.004, .004, .0015, seg=1).moved(R, P))
        for s in BOTH:
            out += screw(P + w * s * r * .55 + np.array([0, keeper * .004, 0]), (0, keeper, 0), .012, "zinc")
    return out


def shim(at, r, r1, y0, y1, mat="worn") -> list:
    """A bright ring between two plates that turn on each other."""
    return [turned("WEAR RING", mat, [(r, y0), (r1, y0), (r1, y1), (r, y1)], 26).moved(t=(at[0], 0, at[2]))] if K.close() else []


def screw(at, to, d=.012, mat="zinc", washer=True) -> list:
    """A bolt's six-sided head with its washer, only what one sees of it (24 triangles)."""
    if not near():
        return []
    a = np.arange(6) * math.pi / 3
    h, r = d * .62, d * .92
    low = .10 * d if washer else -.0005
    V = [np.stack([r * np.cos(a), r * np.sin(a), 0 * a + low], 1), np.stack([r * np.cos(a), r * np.sin(a), 0 * a + h], 1)]
    i = np.arange(6)
    j = (i + 1) % 6
    T = [np.stack([i, j, 6 + j], 1), np.stack([i, 6 + j, 6 + i], 1), np.array([(6, 6 + k, 7 + k) for k in range(1, 5)])]
    if washer:
        b = np.arange(8) * math.pi / 4
        V.append(np.stack([1.45 * r * np.cos(b), 1.45 * r * np.sin(b), 0 * b + .14 * d], 1))
        T.append(np.array([(12, 12 + k, 13 + k) for k in range(1, 7)]))
    return [part("BOLT", mat, np.concatenate(V), np.concatenate(T), 30).moved(laying(to), at)]


def hinge(at, along, out_, long=.08, r=.008, leaf=.030, mat="blackpaint") -> list:
    """A cover's or door's hinge: its pin along ``along``, a leaf to each side with two screws."""
    if not K.close():
        return []
    o, a = np.asarray(out_, float), np.asarray(along, float)
    u = np.cross(a, o)
    R = np.stack([u, a, np.cross(u, a)], 1)
    ps = [tube("HINGE", mat, [(0, -long / 2, r * .8), (0, long / 2, r * .8)], r, 8)]
    for s in BOTH:
        ps.append(rbox("HINGE", mat, (leaf, long * .92, .005), (s * (leaf / 2 + r * .4), 0, .0025), 0, 0))
        for q in BOTH:
            ps += [p for p in screw((s * (leaf * .62 + r * .4), q * long * .28, .005), (0, 0, 1), .007, washer=False)]
    return [p.moved(R, at) for p in ps]


def laying(to) -> np.ndarray:
    """What is drawn with z up looks ``to``."""
    t = np.asarray(to, float)
    t = t / np.linalg.norm(t)
    u = np.cross([0, 0, 1.0] if abs(t[2]) < .9 else [1.0, 0, 0], t)
    u /= np.linalg.norm(u)
    return np.stack([u, np.cross(t, u), t], 1)


# --------------------------------------------------------------------------------------------- what is bolted on
def put(ps, at, to, up=(0, 0, 1)) -> list:
    """Pieces drawn flat (u to the right of who looks at them, v up, w out) laid on a surface at ``at`` that looks ``to``."""
    w = K.against(at, to, up)
    return [p.moved(*w) for p in ps]


def cover_plate(w, h, t=.006, r=.02, mat="body", screws=(2, 2), d=.012, gap=True) -> list:
    """A cover plate bolted on, flat (u, v, out): round corners, a rubber edge under it, ``screws`` = how many along and up."""
    o = rounded([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], r, pick(5, 2, 1))
    out = [slab("COVER PLATE", mat, o, K.FLAT, .002, .002 + t, .0018 if K.close() else 0, seg=1)]
    if K.close():
        if gap:
            out.append(slab("COVER SEAL", "rubber", K.grown(o, -.0035), K.FLAT, -.001, .003, 0))
        e = d * 1.25
        for x in np.linspace(-w / 2 + e, w / 2 - e, screws[0]):
            for y in np.linspace(-h / 2 + e, h / 2 - e, screws[1]):
                if min(w / 2 - abs(x), h / 2 - abs(y)) < e * 1.01:
                    out += screw((x, y, .002 + t), (0, 0, 1), d, "zinc")
    return out


def plate_sign(lines, w, h, mat="alu", ink="ink", rows=3) -> list:
    """A small riveted plate, flat (u, v, out): its lines of text in real letters, ``rows`` of small print below, a rivet in each corner."""
    if not K.close():
        return []
    out = [slab("NAME PLATE", mat, rounded([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], .004, 2), K.FLAT, 0, .0012, 0)]
    n = len(lines) + rows * .55
    z, step = h * .5 - h * .10, h * .84 / n
    for t in lines:
        high = step * .62
        long = K.wide(t, high)
        if long > w * .84:
            high *= w * .84 / long
        out += [p.moved(t=(-w * .42, z - high, .0012)) for p in K.letters(t, high, ink, out=.0004, name="NAME PLATE")]
        z -= step
    for i in range(rows):
        a = w * (.84 if i % 2 == 0 else .55)
        out.append(slab("NAME PLATE", ink, [(-w * .42, z - step * .28), (-w * .42 + a, z - step * .28), (-w * .42 + a, z - step * .12), (-w * .42, z - step * .12)], K.FLAT, .0012, .0015, 0))
        z -= step * .55
    for a in BOTH:
        for b in BOTH:
            out.append(turned("NAME PLATE", "zinc", [(0, 0), (.0022, 0), (.0015, .001), (0, .0012)], 6).moved(K._turn((0, 0, 1)) @ np.array([[1, 0, 0], [0, 0, 1.0], [0, -1.0, 0]]), (a * (w / 2 - .005), b * (h / 2 - .005), .0012)))
    return out


def nipple(at, to, size=1.0) -> list:
    """A grease nipple."""
    if not K.close():
        return []
    return [revolve("GREASE NIPPLE", "brass", [(0, .015 * size), (.003 * size, .014 * size), (.0045 * size, .009 * size), (.0033 * size, .006 * size), (.0055 * size, .004 * size), (.0055 * size, 0)], 6, "z").moved(laying(to), at)]


def grease_block(at, to, n, along, gap=.022, mat="blackpaint") -> list:
    """The block the machine is greased at: a nipple for every line, the lines leaving at its lower end."""
    if not K.close():
        return []
    t, a = np.asarray(to, float), np.asarray(along, float)
    R = np.stack([a, np.cross(t, a), t], 1)
    w = n * gap + .014
    ps = [slab("GREASE BLOCK", mat, rounded([(-w / 2 - .016, -.018), (w / 2 + .016, -.018), (w / 2 + .016, .018), (-w / 2 - .016, .018)], .006, 2), K.FLAT, 0, .005, 0), slab("GREASE BLOCK", "zinc", rounded([(-w / 2, -.013), (w / 2, -.013), (w / 2, .013), (-w / 2, .013)], .003, 1), K.FLAT, .005, .026, .0015, seg=1)]
    ps += [q for s in BOTH for q in screw((s * (w / 2 + .008), 0, .005), (0, 0, 1), .008, "zinc")]
    ps += [q for i in range(n) for q in nipple(((i - (n - 1) / 2) * gap, .003, .026), (0, 0, 1))]
    return [p.moved(R, at) for p in ps]


def thin_line(pts, r=.0035, bend=.02, clips=(), mat="blackpaint") -> list:
    """A grease line: a thin steel pipe with a nut at both ends; ``clips`` = [(place, the way out of the plate)] of the straps that hold it."""
    if not K.close():
        return []
    from .machines import bent
    P = np.asarray(bent([tuple(p) for p in pts], bend, 3), float)
    out = [tube("GREASE LINE", mat, P, r, 5)]
    for a, b in ((P[0], P[1]), (P[-1], P[-2])):
        d = (b - a) / np.linalg.norm(b - a)
        out.append(tube("GREASE LINE", "brass", [a - d * .004, a + d * .014], r * 1.9, 6))
    for at, to in clips:
        out += [rbox("GREASE CLIP", "zinc", (.012, .030, .002), (0, .006, r * 2 + .001), 0, 0).moved(laying(to), at)] + screw(np.asarray(at, float) + laying(to) @ np.array([0, .014, r * 2 + .002]), to, .007, "zinc", washer=False)
    return out


def sleeve(P, r, a=.25, b=.75, mat="plastic", name="HOSE GUARD") -> list:
    """The spiral that keeps a hose from chafing, over a part of its length: round ribs one after another."""
    if not K.close():
        return []
    P = np.asarray(P, float)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    q = np.linspace(a * d[-1], b * d[-1], max(8, int((b - a) * d[-1] / .011)) // 2 * 2 + 1)
    Q = np.stack([np.interp(q, d, P[:, i]) for i in range(3)], 1)
    return [tube(name, mat, Q, [r * (1.30 if i % 2 else 1.10) for i in range(len(Q))], 7)]


# --------------------------------------------------------------------------------------------- pipes
def tube(name, mat, pts, r, n=10, node="body", closed=False, **more):
    """``kit.tube``; one of an even thickness shines round all the way, however few sides it has."""
    if K.light() or not np.isscalar(r) or more or n == 6 and K.close():      # (six sides = a nut)
        return _tube(name, mat, pts, r, n, node, closed, **more)
    P = np.asarray(pts, float)
    P = P[np.concatenate([[True], np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-6])]
    d = np.diff(np.concatenate([P[-1:], P, P[:1]]) if closed else P, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    if not closed:
        d = np.concatenate([d[:1], d, d[-1:]])
    if (np.einsum("ij,ij->i", d[:-1], d[1:]) < .82).any():            # a sharp corner stays one
        return _tube(name, mat, pts, r, n, node, closed)
    t = d[:-1] + d[1:]                                                # half way between the piece before and the one after
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    u = np.cross((0, 0, 1.0) if abs(t[0][2]) < .9 else (1.0, 0, 0), t[0])
    a, V, N, k = 2 * np.pi * np.arange(n) / n, [], [], len(P)
    for p, d in zip(P, t):
        u = u - (u @ d) * d
        u /= np.linalg.norm(u)
        N.append(np.cos(a)[:, None] * u + np.sin(a)[:, None] * np.cross(d, u))
        V.append(p + r * N[-1])
    i, T = np.arange(n), []
    j = (i + 1) % n
    for q in range(k if closed else k - 1):
        b, c = q * n, ((q + 1) % k) * n
        T += [np.stack([b + i, b + j, c + j], 1), np.stack([b + i, c + j, c + i], 1)]
    if not closed:                                                    # flat ends
        fan = np.array([(0, q, q + 1) for q in range(1, n - 1)])
        for q, e in ((0, -1), (k - 1, 1)):
            T.append(len(V) * n + (fan if e > 0 else fan[:, ::-1]))
            V.append(V[q]), N.append(np.tile(e * t[q], (n, 1)))
    return Part(name, mat, np.concatenate(V), np.concatenate(T), np.concatenate(N), node)


def _letter(c, b=.23) -> tuple:
    """A capital or figure 1 high with even strokes ``b`` wide, its corners bent, its ends cut square: (outlines to join, how wide)."""
    w, a, R = .68, b / 2, .20
    P = {"F": [[(a, 0), (a, 1)], [(0, 1 - a), (w - .04, 1 - a)], [(0, .50), (w - .11, .50)]], "E": [[(a, 0), (a, 1)], [(0, 1 - a), (w - .02, 1 - a)], [(0, .50), (w - .09, .50)], [(0, a), (w - .02, a)]],
         "I": [[(a, 0), (a, 1)]], "N": [[(a, 0), (a, 1)], [(w - a, 0), (w - a, 1)]], "R": [[(a, 0), (a, 1)], [(0, 1 - a), (w - a, 1 - a), (w - a, .46), (0, .46)]],
         "S": [[(w - .02, 1 - a), (a, 1 - a), (a, .5), (w - a, .5), (w - a, a), (.02, a)]], "G": [[(w, 1 - a), (a, 1 - a), (a, a), (w - a, a), (w - a, .5)], [(w * .5, .5), (w, .5)]],
         "2": [[(.02, 1 - a), (w - a, 1 - a), (w - a, .5), (a, .5), (a, 0)], [(0, a), (w, a)]]}.get(c)
    if P is None:
        return [], w * .55
    out = []
    for L in P:
        L = np.array(L)
        n = len(L)
        if n > 2:                                                     # both edges with their own radius
            r = [0, *[R] * (n - 2), 0]
            L = np.array(_open(L, r, pick(7, 3, 1)))
        out.append(np.concatenate([_edge(L, b / 2), _edge(L, -b / 2)[::-1]]))
    if c == "N":
        out.append(np.array([(0, 1), (b * 1.12, 1), (w, 0), (w - b * 1.12, 0)]))
    if c == "R":
        out.append(np.array([(w - .42, .46), (w - .15, .46), (w + .02, 0), (w - .25, 0)]))
    return out, b if c == "I" else w


def _open(P, r, n) -> list:
    """An open line with its inner corners bent."""
    out = [P[0]]
    for i in range(1, len(P) - 1):
        u, v = P[i - 1] - P[i], P[i + 1] - P[i]
        u, v = u / np.linalg.norm(u), v / np.linalg.norm(v)
        t = min(r[i], .499 * min(np.linalg.norm(P[i - 1] - P[i]), np.linalg.norm(P[i + 1] - P[i])))
        for q in np.linspace(0, math.pi / 2, n + 1):                  # (all corners here are square)
            out.append(P[i] + u * t * (1 - math.sin(q)) + v * t * (1 - math.cos(q)))
    return [*out, P[-1]]


def _edge(L, d) -> np.ndarray:
    t = np.gradient(L, axis=0)
    t[0], t[-1] = L[1] - L[0], L[-1] - L[-2]
    t /= np.linalg.norm(t, axis=1)[:, None]
    return L + d * np.stack([-t[:, 1], t[:, 0]], 1)


def bold_wide(text, high) -> float:
    return sum(_letter(c)[1] + .17 for c in text) * high - .17 * high


def bold(text, high, mat="ink") -> list:
    """Large painted letters as one flat piece, its lower left corner at 0."""
    if not near():
        return []
    x, whole = 0.0, None
    for ch in text.upper():
        ps, w = _letter(ch)
        for q in ps:
            one = m3.CrossSection([q], m3.FillRule.NonZero)
            one = (one if one.area() > 0 else m3.CrossSection([q[::-1]])).translate((x, 0))
            whole = one if whole is None else whole + one
        x += w + .17
    q = whole.simplify(.001).to_polygons()
    V = np.concatenate(q) * high
    V = np.concatenate([V, np.zeros((len(V), 1))], 1)
    return [Part("LETTERS", mat, V, np.asarray(m3.triangulate(q), int), np.tile((0, 0, 1.0), (len(V), 1)), "body")]


def open_pipe(name, mat, pts, r, wall, deep, n) -> list:
    """A pipe one can look into: its end shows how thick it is, ``deep`` metres down it is dark."""
    P = np.asarray(pts, float)
    if not near():
        return [tube(name, mat, P, r, n)]
    d = np.cumsum([0, *np.linalg.norm(np.diff(P[::-1], axis=0), axis=1)])
    m = max(2, int(np.searchsorted(d, deep)) + 1)
    outer, inner = tube(name, mat, P, r, n), tube(name, "dark", P[-m:], r - wall, n)
    outer.T = outer.T[:-(n - 2)]                                      # (its end's lid goes)
    a, b = (len(P) - 1) * n, (m - 1) * n
    ring = np.concatenate([outer.V[a:a + n], inner.V[b:b + n]])
    N = np.tile(outer.N[-1], (2 * n, 1))
    i = np.arange(n)
    j = (i + 1) % n
    rim = Part(name, mat, ring, np.concatenate([np.stack([i, j, n + j], 1), np.stack([i, n + j, n + i], 1)]), N, "body")
    t = np.cross(ring[j[0]] - ring[i[0]], ring[n + j[0]] - ring[i[0]])
    if t @ N[0] < 0:
        rim.T = rim.T[:, ::-1]
    inner.T = inner.T[:-2 * (n - 2)][:, ::-1]                         # seen from inside, its lower end shut
    k = len(inner.V) - 2 * n
    inner.T = np.concatenate([inner.T, k + np.array([(0, q, q + 1) for q in range(1, n - 1)])])
    inner.N = -inner.N
    return [outer, rim, inner]


def pipe(pts, r=.013, bend=.05, mat="blackpaint", name="PIPE", nuts=True, n=5) -> list:
    """A steel pipe along corners, each bent with the radius ``bend``, with a nut at both ends."""
    from .machines import bent
    if not near():
        return []
    P = np.asarray(bent([tuple(p) for p in pts], bend, pick(n, 2, 1)), float)
    out = [tube(name, mat, P, r, pick(10, 6, 4))]
    if nuts and K.close():
        for a, b in ((P[0], P[1]), (P[-1], P[-2])):
            d = (b - a) / np.linalg.norm(b - a)
            out.append(tube("PIPE NUT", "zinc", [a - d * .004, a + d * r * 1.8], r * 1.55, 6))
    return out


def clamp(at, to, along, n, gap, r=.013) -> list:
    """The block that holds ``n`` pipes standing ``gap`` apart, on a surface at ``at`` that looks ``to``; its lid and screws."""
    if not near():
        return []
    t, a = np.asarray(to, float), np.asarray(along, float)
    t, a = t / np.linalg.norm(t), a / np.linalg.norm(a)
    w = np.cross(t, a)
    R = np.stack([a, w, t], 1)
    W = (n - 1) * gap + r * 3.2
    out = [rbox("PIPE CLAMP", "plastic", (.034, W, r * 2.5), (0, 0, r * 1.25), 0, 0).moved(R, at)]
    if K.close():
        out.append(rbox("PIPE CLAMP", "zinc", (.030, W * .98, .005), (0, 0, r * 2.5 + .0025), 0, 0).moved(R, at))
        for k in range(max(1, n - 1)):
            y = (k - (n - 2) / 2) * gap if n > 1 else 0
            out += screw(np.asarray(at, float) + w * y + t * (r * 2.5 + .004), t, .010, "zinc", washer=False)
    return out
