"""What port machines are drawn with (task 0891e; no Blender): welded boxes, bosses, pins, pipes, covers; at its end fenders, ladders, rails and warning stripes.

The first part is 0891f's ``earth_kit`` as it stood on 26 Dec 2026, copied because that task was not on ``main`` yet: when both are, one of the two goes.
On top of ``machine_kit`` (0891b). A module that uses either wears ``@drawn``: it tells the kit which level is being made. Metres; x forward, y left, z up; a
plate is drawn in x – z and pushed along y.
"""
from __future__ import annotations

import functools
import contextlib
import math

import numpy as np

from . import machine_kit as K
from .kit import FRONT, SIDE, TOP, Model, bar, circle, cross, m3, part, prism, rbox, revolve, solid          # noqa: F401
from .kit import rounded as _rounded
from .kit import Part, tube as _tube
from .machine_kit import arc, through                              # noqa: F401

BOTH = (1, -1)


def drawn(make):
    """For a module's ``make(v)``: the kit draws at the level asked for."""
    @functools.wraps(make)
    def at(v, *more):
        was = K.DETAIL[0]
        K.DETAIL[0] = "close" if v.full else v.level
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
        out += flat(p) if not hasattr(p, "T") and p is not None else [p] if p is not None else []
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
    if K.close():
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


def slab(name, mat, outline, frame, w0, w1, r=.003, node="body", holes=(), seg=None, both=True, angle=42):
    """``machine_kit.slab``, at Normal with the points that count."""
    return K.slab(name, mat, less(outline), frame, w0, w1, r, node, [less(h) for h in holes], seg, both, angle)


def turned(name, mat, prof, n=48, angle=32):
    """A turned part about y with just so many sides: [(radius, y)] closed by itself, its rims sharp."""
    return K._revolved(name, mat, [*prof, prof[0]], n, max(angle, 380 / n if n > 7 else 0))


def seal(name, outline, where, w=.010, up=.008):
    return K.seal(name, less(outline, .016), where, w, up)


def rounded(corners, radii, seg=6) -> np.ndarray:
    """``kit.rounded``, a wide bend of a few degrees in as many steps as it takes to look bent (3 degrees each, but not in traffic)."""
    if K.light() or np.ndim(corners) != 2 or len(corners) < 3:
        return _rounded(corners, radii, seg)
    P, R = [np.asarray(q[:2], float) for q in corners], [radii] * len(corners) if np.isscalar(radii) else list(radii)
    out = []
    for i, p in enumerate(P):
        a, b = P[i - 1] - p, P[(i + 1) % len(P)] - p
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        ang = math.acos(np.clip(a @ b / (la * lb), -1, 1))
        if R[i] <= 0 or ang > math.pi - 1e-3:
            out.append(p)
            continue
        d = min(R[i] / math.tan(ang / 2), .49 * la, .49 * lb)
        r, m = d * math.tan(ang / 2), a / la + b / lb
        c = p + m / np.linalg.norm(m) * r / math.sin(ang / 2)
        p0, p1 = p + a / la * d - c, p + b / lb * d - c
        t0 = math.atan2(p0[1], p0[0])
        dt = (math.atan2(p1[1], p1[0]) - t0 + math.pi) % (2 * math.pi) - math.pi
        k = max(2, round(seg * abs(dt) / (math.pi / 2)), min(math.ceil(abs(dt) / math.radians(2.0 if K.close() else 3.0)), 15) if r > .12 else 0)
        out += [c + r * np.array([math.cos(t0 + dt * q / k), math.sin(t0 + dt * q / k)]) for q in range(k + 1)]
    return np.array(out)


def sheet(name, mat, outline, holes=(), z=0.0, node="body"):
    """One flat face in (u, v), seen from + w."""
    q = [K._ccw(outline), *(K._ccw(h)[::-1] for h in holes)]
    T, V = np.asarray(m3.triangulate(q), int).reshape(-1, 3), np.concatenate(q)
    return part(name, mat, np.concatenate([V, np.full((len(V), 1), z)], 1), T, 60, node)


def pane(name, outline, where, node="body", band=.022, rubber=.013, deep=.022) -> list:
    """``machine_kit.pane_in`` for a flat pane with the triangles spent where one sees them: the rubber's outside, round in its corners; the black print's
    inner edge, that nobody can follow, from few points at Normal."""
    o = K._ccw(np.asarray(outline, float))
    inner = K.grown(o, -rubber * .5)
    ps = [sheet(name + " GLASS", "pane", inner, node=node)]
    if K.light():
        return [K.laid(p, where) for p in ps]
    thin = less(o, .0025) if not K.close() else o
    ps.append(sheet(name + " PRINT", "frit", K.grown(thin, -rubber * .8), [K.grown(thin, -band - rubber * .6)], -.0003, node))
    R, d = rubber, deep
    s = [(R * .30, -d * .5), (R * .30, d * .18), (R * .12, d * .30), (-R * .45, d * .28), (-R, d * .10), (-R, -.002)] if K.close() else [(R * .30, -d * .5), (R * .20, d * .28), (-R, -.002)]
    ring = np.concatenate([o, np.zeros((len(o), 1))], 1)
    out = np.concatenate([K._ring(o, -1.0) - o, np.zeros((len(o), 1))], 1)
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    ps.append(K._rim(name + " SEAL", "seal", ring, out, np.array(s), node, 14))
    return [K.laid(p, where) for p in ps]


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
def bead(line, y, up, out, r, mat="body", name="WELD") -> list:
    """The weld in the corner of two plates: ``line`` in x – z at the height ``y``; ``up`` = +1 / -1 on which side of the line the plate stands, ``out`` = +1 / -1
    the side (y) it is seen from. Close-up only."""
    if not K.close():
        return []
    P = np.stack([line[:, 0], np.full(len(line), y), line[:, 1]], 1)
    d = np.gradient(line, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    n = np.stack([-d[:, 1], np.zeros(len(d)), d[:, 0]], 1) * up
    w = np.cross(n[0], np.array([d[0, 0], 0, d[0, 1]]))              # ``bar``'s second axis
    q = out * (1 if w[1] > 0 else -1)
    return [bar(name, mat, P, [(r, 0), (0, q * r), (-.001, -q * .001)], n, angle=60)]


def seam(a, b, y, out, r=.007, mat="body") -> list:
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
    n = pick(28, 12, 6)
    e = r * .10
    out = [turned(name, mat, [(0, -half), (r - e, -half), (r, -half + e), (r, half - e), (r - e, half), (0, half)] if K.close() else [(0, -half), (r, -half), (r, half), (0, half)], n).moved(t=at)]
    if not K.close():
        return out
    for q in side:
        end = np.array([x, y + q * half, z])
        out.append(turned("GREASE HOLE", "dark", [(0, 0), (r * .24, 0), (r * .24, .0012), (0, .0012)], 9).moved(t=end if q > 0 else end - [0, .0012, 0]))
        out.append(revolve("GREASE NIPPLE", "brass", [(0, .015), (.003, .014), (.0045, .009), (.0033, .006), (.0055, .004), (.0055, 0)], 6, "z").moved(K._turn((0, q, 0)), end))
    if keeper:
        a = math.radians(turn)
        u, w = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
        P = np.array([x, y + keeper * (half - .004), z]) + u * r * 1.02
        R = np.stack([w, u, np.cross(w, u)], 1)
        o = rounded([(-r * .85, -r * .28), (r * .85, -r * .28), (r * .85, r * .30), (-r * .85, r * .30)], r * .12, 3)
        out.append(slab("PIN KEEPER", mat, o, K.FLAT, -.004, .004, .0015).moved(R, P))
        for s in BOTH:
            out += screw(P + w * s * r * .55 + np.array([0, keeper * .004, 0]), (0, keeper, 0), .012, "zinc")
    return out


def shim(at, r, r1, y0, y1, mat="worn") -> list:
    """A bright ring between two plates that turn on each other."""
    return [turned("WEAR RING", mat, [(r, y0), (r1, y0), (r1, y1), (r, y1)], pick(36, 18, 6)).moved(t=(at[0], 0, at[2]))] if K.close() else []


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


# --------------------------------------------------------------------------------------------- pipes
def tube(name, mat, pts, r, n=10, node="body", closed=False, **more):
    """``kit.tube``; one of an even thickness shines round all the way, however few sides it has."""
    if K.light() or not np.isscalar(r) or more or n == 6 and K.close():      # (six sides = a nut)
        return _tube(name, mat, pts, r, n, node, closed, **more)
    P = np.asarray(pts, float)
    P = P[np.concatenate([[True], np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-6])]
    t = np.roll(P, -1, 0) - np.roll(P, 1, 0) if closed else np.gradient(P, axis=0)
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


def rect_of(P, w) -> np.ndarray:
    """The upright box round a letter's line, half a stroke wider."""
    (a, b), (c, d) = P.min(0) - w, P.max(0) + w
    return np.array([(a, b), (c, b), (c, d), (a, d)])


def bold(text, high, weight=.17) -> list:
    """Large painted letters as one flat piece, their curves round, nothing past the line they stand on."""
    if not near():
        return []
    x, whole = 0.0, None
    for ch in text.upper():
        for line in K._STROKES.get(ch, []):
            P, soft = K._smooth(line, n=pick(9, 2, 1))
            one = None
            for i in range(len(P) - 1):
                a, b = P[i], P[i + 1]
                d = K.unit(*(b - a)) * weight / 2
                e, f, g = d * (not soft[i]), d * (not soft[i + 1]), np.array([d[1], -d[0]])
                q = m3.CrossSection([np.array([a - e + g, b + f + g, b + f - g, a - e - g])])
                if soft[i]:
                    q = q + m3.CrossSection([a + circle(0, 0, weight / 2, pick(16, 6, 6))])
                one = q if one is None else one + q
            if one is not None:
                one = (one ^ K.m3.CrossSection([rect_of(np.array(P), weight / 2)])).translate((x / high, 0))
                whole = one if whole is None else whole + one
        x += K.wide(ch, high, weight) + high * .2
    q = whole.simplify(pick(.004, .03, .1)).to_polygons()
    V = np.concatenate(q) * high
    V = np.concatenate([V, np.zeros((len(V), 1))], 1)
    return [Part("LETTERS", "ink", V, np.asarray(m3.triangulate(q), int), np.tile((0, 0, 1.0), (len(V), 1)), "body")]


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


# --------------------------------------------------------------------------------------------- what is on every port machine (0891e)
def groove(o, w=.005):
    """The gap round a cover, to cut out of a skin."""
    c, R = cross(o), m3.JoinType.Round
    return c.offset(w / 2, R, 2.0, 24) - c.offset(-w / 2, R, 2.0, 24)


def fender(name, mat, line, y0, y1, t=.012, lip=.06, seg=1) -> list:
    """A sheet along ``line`` (x – z, over the wheel from the front to the back) from ``y0`` to its outer edge ``y1``, that edge turned down by ``lip``."""
    line = lean(line)
    out_ = shifted(line, -t)
    s = 1 if y1 > y0 else -1
    ps = [slab(name, mat, np.concatenate([line, out_[::-1]]), SIDE, *sorted((y0, y1)), pick(.004, 0, 0), seg=seg)]
    if near() and lip:
        ps.append(slab(name, mat, np.concatenate([shifted(line, lip), out_[::-1]]), SIDE, *sorted((y1, y1 - s * .014)), pick(.004, 0, 0), seg=1))
    return ps


def louvres(name, x0, x1, z0, z1, n, y, s, deep=.05, lean_=0.0, mat="blackpaint") -> list:
    """Slats before a dark pocket on a side that looks to ``s``; ``lean_`` = how far its front edge leans back over its height."""
    k = lean_ / max(z1 - z0, 1e-9)
    at = lambda x, z, e: (x + (e * k * (z - z0)), z)                  # noqa: E731
    out = [slab(name, "dark", [at(x0, z0, 1), at(x1, z0, 1), at(x1, z1, 1), at(x0, z1, 1)], SIDE, *sorted((y - s * deep, y - s * (deep - .004))), 0)]
    if near():
        h = (z1 - z0) / (n if K.close() else max(3, n // 2))
        for i in range(n if K.close() else max(3, n // 2)):
            z = z0 + h * (i + .5)
            a, b = at(x0, z, 1)[0] + .006, at(x1, z, 1)[0] - .006
            q = [(-.40 * deep, -h * .42), (0, -h * .30), (0, -h * .22), (-.62 * deep, h * .42), (-.72 * deep, h * .40)]      # a slat: its lip outside, leaning in upwards
            out.append(prism_x(name, mat, [(y + s * u, z + w) for u, w in q], a, b))
    return out


def prism_x(name, mat, yz, x0, x1):
    """A section in y – z pushed along x."""
    return solid(name, mat, prism(cross(yz), FRONT, min(x0, x1), max(x0, x1)), 30)


def rail(P, r=.021, bend=.09, mat="blackpaint", name="HAND RAIL", feet=()) -> list:
    """A handrail along corners; ``feet`` = the ends that stand on a plate: a flange with two screws."""
    from .machines import bent
    P = [tuple(p) for p in P]
    out = [tube(name, mat, bent(P, bend, pick(8, 7, 1)) if near() and len(P) > 2 else P, r, pick(12, 6, 3))]
    for i in feet if K.close() else ():
        x, y, z = P[i]
        out.append(rbox("RAIL FOOT", mat, (.10, .06, .010), (x, y, z + .005), .002, 1))
        out += [p for q in BOTH for p in screw((x + q * .034, y, z + .010), (0, 0, 1), .010, washer=False)]
    return out


def fence(line, z, high=1.0, r=.019, mat="blackpaint", middle=True) -> list:
    """A railing round a deck: posts at the corners of ``line`` (x, y), a top and a middle rail."""
    L = [np.asarray(p, float) for p in line]
    top = [(p[0], p[1], z + high) for p in L]
    out = rail([(*L[0], z), *top, (*L[-1], z)], r, .10, mat, feet=(0, -1))
    if near():
        out += rail([(p[0], p[1], z + high * .52) for p in L], r * .85, .06, mat) if middle else []
        for p in L[1:-1]:
            out.append(tube("HAND RAIL", mat, [(p[0], p[1], z), (p[0], p[1], z + high - r)], r * .9, pick(10, 5, 3)))
    return out


def tread(name, x0, x1, y0, y1, z, mat="galv", t=.035) -> list:
    """A grating to stand on: a frame with bars, from far one plate."""
    if not K.close():
        return [rbox(name, mat, (x1 - x0, y1 - y0, t), ((x0 + x1) / 2, (y0 + y1) / 2, z - t / 2), 0, 0)]
    ps = [rbox(name, mat, (x1 - x0, .005, t), ((x0 + x1) / 2, y, z - t / 2), 0, 0) for y in (y0 + .0025, y1 - .0025)] + [rbox(name, mat, (.005, y1 - y0, t), (x, (y0 + y1) / 2, z - t / 2), 0, 0) for x in (x0 + .0025, x1 - .0025)]
    long = x1 - x0 >= y1 - y0
    a, b, c, d = (y0, y1, x0, x1) if long else (x0, x1, y0, y1)
    for q in np.arange(a + .035, b - .01, .042):                      # the bars that carry, along the longer side
        ps.append(rbox(name, mat, (d - c, .004, t * .9) if long else (.004, d - c, t * .9), ((c + d) / 2, q, z - t * .55) if long else (q, (c + d) / 2, z - t * .55), 0, 0))
    for q in np.arange(c + .10, d - .04, .125):
        ps.append(rbox(name, mat, (.005, b - a, .010) if long else (b - a, .005, .010), (q, (a + b) / 2, z - .006) if long else ((a + b) / 2, q, z - .006), 0, 0))
    ps.append(rbox(name, "dark", (x1 - x0 - .01, y1 - y0 - .01, .002), ((x0 + x1) / 2, (y0 + y1) / 2, z - t - .012), 0, 0))
    return ps


def ladder(x0, x1, y, z0, z1, s, n=4, deep=.24, lean_=.10, mat="blackpaint") -> list:
    """Steps up a side that looks to ``s``: two cheeks leaning out by ``lean_`` at the foot, gratings between them."""
    out = []
    for x in (x0, x1):
        o = rounded([(y + s * (deep * .5 + lean_), z0 - .03), (y + s * deep * .5, z1), (y - s * deep * .5, z1), (y + s * (lean_ - deep * .5), z0 - .03)], .02, pick(3, 1, 1))
        out.append(slab("STEP", mat, o, FRONT, x - .006, x + .006, pick(.002, 0, 0), seg=1))
    for z in np.linspace(z0, z1 - (z1 - z0) / n * .9, n):
        yy = y + s * lean_ * (1 - (z - z0) / max(z1 - z0, .1))
        out += tread("STEP TREAD", x0 + .006, x1 - .006, yy - deep * .46, yy + deep * .46, z, "galv" if near() else mat, .028)
    return out


def stripes(name, outline, where, wide=.13, slope=1.0, mats=("gasred", "white"), up=.0012) -> list:
    """A panel with warning stripes stuck on: ``outline`` in the plane ``where`` (``machine_kit.plane``), the stripes leaning by ``slope``."""
    c = cross(K._ccw(np.asarray(outline, float)))
    if not near():
        return [K.laid(slab(name, mats[0], outline, K.FLAT, 0, up, 0), where)]
    P = np.asarray(outline, float)
    lo, hi = P.min(0), P.max(0)
    h = hi[1] - lo[1]
    out = [K.laid(sheet(name, mats[1], outline, z=up * .5), where)]
    parts = []
    for x in np.arange(lo[0] - abs(slope) * h - wide, hi[0] + abs(slope) * h + wide, 2 * wide):
        q = c ^ m3.CrossSection([np.array([(x, lo[1]), (x + wide, lo[1]), (x + wide + slope * h, hi[1]), (x + slope * h, hi[1])])])
        parts += [np.asarray(p) for p in q.to_polygons() if len(p) > 2]
    if parts:
        V = np.concatenate(parts)
        T = np.asarray(m3.triangulate(parts), int).reshape(-1, 3)
        out.append(K.laid(Part(name, mats[0], np.concatenate([V, np.full((len(V), 1), up)], 1), T, np.tile((0, 0, 1.0), (len(V), 1)), "body"), where))
    return out


def written(text, high, at, to, up=(0, 0, 1.0), mat="ink", weight=.17, lift=.0016) -> list:
    """Painted letters, their middle at ``at`` on a surface that looks ``to``."""
    ps = bold(text, high, weight)
    t, u = np.asarray(to, float) / np.linalg.norm(to), np.asarray(up, float)
    r = np.cross(u, t)
    r /= np.linalg.norm(r)
    R = np.stack([r, np.cross(t, r), t], 1)
    out = []
    for p in ps:
        p.mat = mat
        m = (p.V.max(0) + p.V.min(0)) / 2
        out.append(p.moved(t=(-m[0], -m[1], 0)).moved(R, np.asarray(at, float) + t * lift))
    return out


def grille(x, y0, y1, z0, z1, way=-1, n=12) -> list:
    """A cooler's mesh on a face that looks along x to ``way``: bars before the dark, its core behind."""
    out = [rbox("COOLER", "dark", (.006, y1 - y0, z1 - z0), (x - way * .06, (y0 + y1) / 2, (z0 + z1) / 2), 0, 0)]
    if near():
        out += [rbox("GRILLE", "blackpaint", (.012, y1 - y0, .008 if K.close() else .025), (x - way * .014, (y0 + y1) / 2, z), 0, 0) for z in np.linspace(z0, z1, pick(n * 2, n // 2 + 1, 3))[1:-1]]
        out += [rbox("GRILLE", "blackpaint", (.010, .012, z1 - z0), (x - way * .024, y, (z0 + z1) / 2), 0, 0) for y in np.linspace(y0, y1, pick(n, 4, 2))[1:-1]]
    return out


def mirror(at, s, out_=.35, drop=.30, size=(.20, .36), mat="blackpaint") -> list:
    """A mirror on a bent arm: ``at`` = its foot, ``s`` = the side it stands out to; it looks back."""
    a = np.asarray(at, float)
    e = a + [.10, s * out_, .10]
    out = [tube("MIRROR ARM", mat, K.through([a, a + [.04, s * out_ * .4, .10], e, e - [0, 0, drop + size[1] / 2]], pick(.02, .02, .4)), .013, pick(10, 8, 3))]
    w = K.against(e + [-.035, 0, -drop - size[1] / 2 + .02], (-1.0, -.30 * s, -.04))
    o = [(-size[0] / 2, -size[1] / 2), (size[0] / 2, -size[1] / 2), (size[0] / 2, size[1] / 2), (-size[0] / 2, size[1] / 2)]
    out += [pressed("MIRROR", "plastic", o, .05, K.FLAT, -.065, 0, (.026, .005), pick(7, 3, 1), pick(4, 1, 1)).moved(*w), K.laid(slab("MIRROR GLASS", "chrome", rounded(K.grown(np.array(o), -.014), .04, pick(6, 2, 1)), K.FLAT, -.002, .0010, 0), w)]
    return out
