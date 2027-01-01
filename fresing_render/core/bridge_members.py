"""What great bridges and landmarks are put together from (task 1035e): cables in their true curve, hangers, saddles, anchor blocks, box ribs, lattices with their plates and
rivets, legs, piers, fenders, sheaves, small houses. No Blender, no road: every one takes plain numbers in metres (x, y, z with z up).

``Mesh`` collects them (``rail_work_mesh.Mesh`` with more materials). ``m.fine``: 2 = seen from 3 m (rivets, forks, bolts), 1 = normal, 0 = far away (only what makes the
outline). Every solid is closed and looks out. The hand-over note: ``tasks/1035/e-API.md``."""

from __future__ import annotations

import math

import numpy as np

from . import rail_work_mesh as RM
from .rail_work_mesh import angle, i_beam, rect, tube, unit  # noqa: F401  (sections for whoever builds)

X, Y, Z = np.eye(3)
MATS = (*RM.MATS, "asphalt", "mark", "mark2", "cable", "sheath", "strand", "glass", "sign", "red", "green", "white", "walk", "water", "redlamp", "greenlamp", "ashlar", "cast", "bright")
MAT = {m: i for i, m in enumerate(MATS)}


OFF = 0.003
STILL = ("asphalt", "mark", "mark2", "water")           # one surface through all its pieces


class Mesh(RM.Mesh):
    """``fine`` 0 … 2: how near it is seen. ``on`` = (from, to): the part of the way (0 … 1) a lamp burns, kept per point."""

    def __init__(self, seed: int = 1, fine: int = 2):
        super().__init__(seed)
        self.fine = fine
        self.on, self.O = (0.0, 1.0), []

    def add(self, V, faces, mat, at=None, low=None, smooth=False, closed=True):
        """Every piece sits up to ``OFF`` off its place, each its own way: two faces that lie in one plane would come out black or patchy in a picture."""
        n = len(self.M)
        V = np.asarray(V, float).reshape(-1, 3)
        if mat not in STILL:
            own = np.full(len(V), self.rng.random()) if at is None else np.asarray(at, float)[:, 2]
            V = V + OFF * (2.0 * np.modf(np.abs(own)[:, None] * (7919.0, 6101.0, 4337.0))[0] - 1.0)
        super().add(V, faces, "concrete", at, low, smooth, closed)
        for i in range(n, len(self.M)):
            self.M[i][:] = MAT[mat]
        self.O.append(np.broadcast_to(np.asarray(self.on, float), (len(self.V[-1]), 2)))

    def data(self) -> dict:
        d = super().data()
        d["on"] = np.concatenate(self.O) if self.O else np.zeros((0, 2))
        return d

    def triangles(self) -> int:
        return int(sum(len(f) * (f.shape[1] - 2) for f in self.F))


# --------------------------------------------------------------------------------------------------------------------- solids

def loft(m, rings, mat, smooth=False, caps=True, at=None, low=None):
    """A closed body through rings of points (n, k, 3), each convex and in the same order."""
    R = np.asarray(rings, float)
    n, k = R.shape[:2]
    i, j = np.meshgrid(np.arange(n - 1), np.arange(k), indexing="ij")
    i, j = i.ravel(), j.ravel()
    h = (j + 1) % k
    F = [np.stack([i * k + j, i * k + h, (i + 1) * k + h, (i + 1) * k + j], 1)]
    if caps:
        fan = np.stack([np.zeros(k - 2, int), np.arange(1, k - 1), np.arange(2, k)], 1)
        F += [np.concatenate([fan[:, ::-1], fan + (n - 1) * k])]
    m.add(R.reshape(-1, 3), F, mat, at=at, low=low, smooth=smooth, closed=caps)


def block(m, a, b, mat, edge=0.0):
    """A box between two corners."""
    a, b = np.minimum(a, b).astype(float), np.maximum(a, b).astype(float)
    h = 0.5 * (b - a)
    m.boxes([0.5 * (a + b)], X * h[0], Y * h[1], Z * h[2], mat, edge if m.fine else 0.0)


def ring(cx, cy, z, a, b, k=0, cut=0.0):
    """A level ring: a box ``a`` x ``b`` (half sides, along x and y), its corners cut by ``cut``; ``k`` > 0: round with ``k`` points."""
    if k:
        w = np.arange(k) * 2 * math.pi / k + math.pi / k
        p = np.stack([a * np.cos(w), b * np.sin(w)], 1)
    elif cut > 0.0:
        c = min(cut, 0.45 * a, 0.45 * b)
        p = np.array([(a - c, -b), (a, -b + c), (a, b - c), (a - c, b), (-a + c, b), (-a, b - c), (-a, -b + c), (-a + c, -b)])
    else:
        p = np.array([(a, -b), (a, b), (-a, b), (-a, -b)])
    return np.column_stack([p + (cx, cy), np.full(len(p), float(z))])


def nosed(cx, cy, z, a, b, k=8):
    """A level ring with round ends across the water: ``a`` half along x, ``b`` half along y (ends of radius ``a``)."""
    w = np.linspace(-0.5 * math.pi, 0.5 * math.pi, k + 1)
    b = max(b - a, 0.0)
    p = np.concatenate([np.stack([-a * np.sin(w), b + a * np.cos(w)], 1), np.stack([a * np.sin(w), -b - a * np.cos(w)], 1)])
    return np.column_stack([p + (cx, cy), np.full(len(p), float(z))])


def frames_along(P, side=None):
    """(t, left, up) per point of a line; ``side`` = a fixed sideways direction for a line in one upright plane."""
    P = np.asarray(P, float)
    t = unit(np.gradient(P, axis=0))
    left = np.broadcast_to(unit(np.asarray(side, float)), P.shape) if side is not None else unit(np.cross(Z, t) + 1e-9 * Y)
    return t, left, np.cross(t, left)


def cable(m, P, r, mat="cable", k=0, side=None):
    """A round thing along the points ``P`` (n, 3), its radius ``r`` (one number or one per point)."""
    k = k or (6, 8, 12)[m.fine]
    P = np.asarray(P, float)
    _t, left, up = frames_along(P, side)
    w = np.arange(k) * 2 * math.pi / k
    r = np.broadcast_to(np.asarray(r, float), (len(P),))
    R = P[:, None] + r[:, None, None] * (np.cos(w)[None, :, None] * left[:, None] + np.sin(w)[None, :, None] * up[:, None])
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    at = np.stack([np.repeat(s, k), np.tile(w * float(r.mean()), len(P)), np.full(k * len(P), m.rng.random())], 1)
    loft(m, R, mat, smooth=True, at=at)


def rib(m, P, w, h, mat="steel", side=Y, diaphragms=0.0):
    """A box ``w`` wide and ``h`` high (one number or one per point) bent along points in an upright plane; ``diaphragms`` m apart a frame that stands out where its plates
    are joined."""
    P = np.asarray(P, float)
    n = len(P)
    t, left, up = frames_along(P, side)
    w, h = (np.broadcast_to(np.asarray(v, float), (n,))[:, None] for v in (w, h))
    q = [P - left * 0.5 * w - up * 0.5 * h, P + left * 0.5 * w - up * 0.5 * h, P + left * 0.5 * w + up * 0.5 * h, P - left * 0.5 * w + up * 0.5 * h]
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    a, b = float(w.mean()), float(h.mean())
    at = np.stack([np.repeat(s, 4), np.tile([0.0, a, a + b, 2 * a + b], n), np.full(4 * n, 0.4)], 1)
    loft(m, np.stack(q, 1), mat, at=at, low=np.tile([1.0, 1.0, 0.0, 0.0], n) * np.repeat(h[:, 0], 4))
    if diaphragms and m.fine:
        d = np.arange(0.5 * diaphragms, s[-1], diaphragms)
        c = np.stack([np.interp(d, s, P[:, i]) for i in range(3)], 1)
        tt, ll, uu = (unit(np.stack([np.interp(d, s, v[:, i]) for i in range(3)], 1)) for v in (t, left, up))
        ww, hh = np.interp(d, s, w[:, 0])[:, None], np.interp(d, s, h[:, 0])[:, None]
        for sg in (1.0, -1.0):
            m.boxes(c + ll * sg * (0.5 * ww + 0.012), tt * 0.16, ll * 0.012, uu * 0.5 * hh, mat)
            if m.fine > 1:
                for e in (-0.09, 0.09):
                    for v in np.linspace(-0.42, 0.42, 7):
                        m.bolts(c + ll * sg * (0.5 * ww + 0.024) + tt * e + uu * v * hh, ll * sg, 0.024, 0.02, mat)
    return t, up


# ------------------------------------------------------------------------------------------------------------- cables that hang

def hanging(xa, za, xb, zb, load, own, pull, n=48):
    """The true curve between two points of a cable that carries ``load`` (kN per level metre) beside its ``own`` weight (kN per metre of itself), with the level pull ``pull``
    (kN): (x, z). Works for a cable that carries nothing too (then it is the chain line)."""
    x = np.linspace(xa, xb, n + 1)
    chord = (zb - za) / (xb - xa)
    z = za + chord * (x - xa)
    for _ in range(12):
        s = np.gradient(z, x)
        q = (load + own * np.sqrt(1.0 + s * s)) / pull                 # z'' = q
        a = np.concatenate([[0.0], np.cumsum(0.5 * (q[1:] + q[:-1]) * np.diff(x))])
        b = np.concatenate([[0.0], np.cumsum(0.5 * (a[1:] + a[:-1]) * np.diff(x))])
        z = za + b + (x - xa) * (zb - za - b[-1]) / (xb - xa)
    return x, z


def pull_for(span, sag, load, own, rise=0.0):
    """The level pull (kN) that gives a cable over ``span`` the asked ``sag`` in its middle."""
    H = (load + own) * span * span / (8.0 * sag)
    for _ in range(20):
        x, z = hanging(0.0, 0.0, span, rise, load, own, H, 64)
        got = 0.5 * rise - z[32]
        H *= got / sag
        if abs(got / sag - 1.0) < 1e-6:
            break
    return H


def clamps(m, x, z, y, slope, r, mat="cable"):
    """Bands of two cast halves round a main cable where a hanger hangs, with their bolts."""
    x, z, slope = (np.atleast_1d(np.asarray(v, float)) for v in (x, z, slope))
    t = unit(np.stack([np.ones_like(slope), np.zeros_like(slope), slope], 1))
    c = np.stack([x, np.full_like(x, y), z], 1)
    long = max(0.9 * 2 * r, 0.5)
    m.bars(c - t * 0.5 * long, c + t * 0.5 * long, tube(r * 1.13, (6, 8, 14)[m.fine]), Z, mat, smooth=True)
    if m.fine > 1:
        up = np.cross(t, Y)
        up = np.where(up[:, 2:] < 0, -up, up)
        for e in (-0.32, 0.0, 0.32):
            for sg in (1.0, -1.0):
                q = c + t * e * long + up * sg * r * 1.2
                m.bars(q - Y * (0.5 * r), q + Y * (0.5 * r), tube(0.028, 6), Z, "zinc")
        for sg in (1.0, -1.0):
            m.boxes(c + up * sg * r * 1.16, t * 0.5 * long, Y * 0.42 * r, up * 0.05 * r, mat)


def hangers(m, x, y, top, foot, r, mat="strand", fork=True):
    """Upright ropes from ``top`` to ``foot`` heights at the places ``x`` with sockets at their feet."""
    x, top, foot = (np.asarray(v, float) for v in (x, top, foot))
    A, B = (np.stack([x, np.full_like(x, y), v], 1) for v in (foot, top))
    e = np.minimum(np.linalg.norm(B - A, axis=1) * .3, .55)[:, None]
    raised = fork and m.fine > 1
    m.bars(A + Z * .4 * e if raised else A, B, tube(r, (4, 6, 8)[m.fine]), X, mat, smooth=True)
    if fork and m.fine:
        k = 12 if r > .05 else 8
        m.bars(A + Z * .19 * e if raised else A, A + Z * e, tube(2.1 * r, k), X, "zinc", smooth=True)
        if m.fine > 1:
            # Through pin in the shoe, two ears welded to its base and a
            # compression gland where the wire bundle enters the casting.
            pin = A + Z * (.33 * e)
            for sg in (-1, 1):
                m.boxes(pin + Y * sg * 2.05 * r - Z * .10 * e, X * 1.65 * r, Y * .36 * r, Z * .25 * e, "steel")
            m.bars(pin - Y * 2.9 * r, pin + Y * 2.9 * r, tube(1.05 * r, 6), Z, "zinc")
            m.bars(A + Z * .91 * e, A + Z * 1.03 * e, tube(2.4 * r, k), X, "rubber", smooth=True)


def saddle(m, x, y, z, slopes, r, mat="steel"):
    """The cast shoe a main cable lies in on a tower's top: a trough bent with the cable, with its ribs and base plate. ``z``: the cable's middle; ``slopes`` = (before, after)."""
    long = max(5.0 * r, 1.6)
    s = np.linspace(-1.0, 1.0, 9)
    a, b = slopes
    zz = z + np.where(s < 0, s * a, s * b) * long * 0.55 * np.abs(s)
    P = np.stack([x + s * long, np.full(9, y), zz], 1)
    base = z - 3.4 * r - 0.5
    for sg in (1.0, -1.0):
        q = P + Y * sg * (r + 0.07)
        top = q[:, 2] + 0.55 * r
        V = [np.stack([q[:, 0], q[:, 1] + d, h], 1) for d, h in ((-0.06, np.full(9, base)), (0.06, np.full(9, base)), (0.06, top), (-0.06, top))]
        loft(m, np.stack(V, 1), mat)
    V = [np.stack([P[:, 0], P[:, 1] + d * (r + 0.05), h], 1) for d, h in ((-1, np.full(9, base)), (1, np.full(9, base)), (1, zz - 0.92 * r), (-1, zz - 0.92 * r))]
    loft(m, np.stack(V, 1), mat)
    if m.fine:
        w = np.linspace(-0.85, 0.85, 7) * long
        for sg in (1.0, -1.0):
            h = np.interp(w, P[:, 0] - x, zz) + 0.4 * r
            m.boxes(np.stack([x + w, np.full(7, y + sg * (r + 0.36)), 0.5 * (h + base)], 1), X * 0.03, Y * 0.24, Z * (0.5 * (h - base))[:, None], mat)
    block(m, (x - long * 1.1, y - 2.0 * r - 0.5, base - 0.14), (x + long * 1.1, y + 2.0 * r + 0.5, base), mat)
    return base - 0.14


def anchor_block(m, x, y0, y1, way, top, foot, long, cables, r, z_in, slope, mat="concrete"):
    """The mass a main cable is tied to: a stepped block ``long`` m along the bridge from ``x`` on (``way`` = +1 / -1), between ``y0`` and ``y1``, from ``foot`` to ``top``; the
    cables (their ``y``) go in through a sloping face at ``z_in`` over a splay shoe."""
    far = x + way * long
    ys = (y0 - 1.0, y1 + 1.0)
    prof = np.array([(0.0, foot), (0.0, z_in - 3.6 * r - 1.6), (0.10 * long, z_in + 2.2 * r + 1.2), (0.34 * long, top), (0.92 * long, top), (long, top - 0.30 * (top - foot)),
                     (long * 1.06, foot)])
    R = [np.stack([x + way * prof[:, 0], np.full(len(prof), y), prof[:, 1]], 1) for y in ys]
    loft(m, R, mat)
    for y in cables:                                       # a shoe and a collar where the cable goes in
        zc = z_in
        c = np.array([x + way * 0.05 * long, y, zc])
        d = unit(np.array([way, 0.0, slope * way]))
        m.bars([c - d * 1.6], [c + d * 0.8], tube(1.55 * r + 0.10, (6, 10, 20)[m.fine]), Z, "steel", smooth=True)
        m.bars([c - d * 1.75], [c - d * 1.60], tube(1.95 * r + 0.16, (6, 10, 20)[m.fine]), Z, "steel", smooth=True)
        block(m, (c[0] - way * 0.6, y - 2.6 * r - 0.8, foot), (c[0] + way * 1.2, y + 2.6 * r + 0.8, zc - 1.7 * r), mat, 0.08)
    if m.fine:                                             # a door, a ledge, vents
        yd = 0.5 * (ys[0] + ys[1])
        block(m, (far - way * 0.02 - 0.05, yd - 0.55, foot + 0.2), (far + way * 0.05 * long + 0.05, yd + 0.55, foot + 2.5), "dark")


# ---------------------------------------------------------------------------------------------------------------------- lattices

def web(n, pattern="pratt", first=0):
    """[(node, "lo" | "up", node, "lo" | "up")] of the sloping members of a lattice with ``n`` fields."""
    out = []
    for i in range(n):
        if pattern == "warren":
            out.append((i, "up", i + 1, "lo") if (i + first) % 2 else (i, "lo", i + 1, "up"))
        elif pattern == "cross":
            out += [(i, "up", i + 1, "lo"), (i, "lo", i + 1, "up")]
        else:                                              # they hang down towards the middle
            out.append((i, "up", i + 1, "lo") if i < n / 2 else (i, "lo", i + 1, "up"))
    return out


def lattice(m, lo, up, slopes, big, mat="steel", riveted=True, posts=None, out=Y, slim=0.62, shut=True):
    """A frame of steel between two lines of nodes ``lo`` and ``up`` (n, 3) in an upright plane: closed chords ``big`` m wide, posts, the sloping members ``slopes`` (``web``),
    plates and rivets (or welded joints) where they meet. ``shut``: a post at both ends too. For a bridge, a tower's side, a hall's roof."""
    lo, up = np.asarray(lo, float), np.asarray(up, float)
    n = len(lo)
    out = np.asarray(out, float)
    box = i_beam(big, 1.1 * big, 0.11 * big, 0.72 * big) if m.fine else rect(big, 1.1 * big)
    row = {"lo": lo, "up": up}
    for P in (lo, up):
        d = unit(P[1:] - P[:-1])
        ok = np.linalg.norm(P[1:] - P[:-1], axis=1) > 1e-6
        e = 0.06 * big
        m.bars((P[:-1] - d * e)[ok], (P[1:] + d * e)[ok], box, np.where(np.abs(d[ok] @ out)[:, None] > 0.9, Z, out), mat)
    high = np.linalg.norm(up - lo, axis=1)
    posts = np.arange(0 if shut else 1, n if shut else n - 1) if posts is None else np.asarray(posts, int)
    posts = posts[high[posts] > 0.8 * big]
    thin = i_beam(slim * big, 0.86 * big, 0.10 * big, 0.10 * big) if m.fine else rect(slim * big, 0.7 * big)
    old = riveted and m.fine > 1
    if len(posts) and not old:
        m.bars(lo[posts], up[posts], thin, out, mat)
    A = np.array([row[p][i] for i, p, _j, _q in slopes])
    B = np.array([row[q][j] for _i, _p, j, q in slopes])
    k = np.linalg.norm(A - B, axis=1) > 0.8 * big
    if k.any() and not old:
        m.bars(A[k], B[k], thin if riveted or not m.fine else rect(0.8 * big, 0.7 * big), out, mat)
    if not m.fine:
        return
    if old:                                                # put together from thin pieces, as it was then
        laced(m, np.concatenate([lo[posts], A[k]]), np.concatenate([up[posts], B[k]]), slim * big, 1.06 * big, out, mat, 1.2 * big)
        for P in (lo, up):
            for e in (-0.36, 0.36):
                for sg in (1.0, -1.0):
                    _rows(m, P, out * sg * 0.55 * big + Z * e * big, out * sg, max(0.36, 0.95 * big), mat)
    along = unit(np.gradient(lo, axis=0))
    for P, sg in ((lo, 1.0), (up, -1.0)):                  # the plates that hold them together
        ok = high > 0.8 * big
        c, t = P[ok], along[ok]
        if not len(c):
            continue
        w, h = big * (1.55 if riveted else 1.2), big * (1.7 if riveted else 1.3)
        shape = np.array([(-w, -0.57 * big), (w, -0.57 * big), (w, 0.45 * h), (0.55 * w, h), (-0.55 * w, h), (-w, 0.45 * h)]) * (1.0, sg)
        for side in (1.0, -1.0):
            o = c + out * side * (0.56 * big)
            V = np.stack([o[:, None] + t[:, None] * shape[None, :, :1] + Z * shape[None, :, 1:] + out * side * d for d in (0.0, 0.03)], 1)
            _plates(m, V, mat)
            if riveted and m.fine > 1:
                gx, gz = np.meshgrid(np.linspace(-0.84, 0.84, 5) * w, np.linspace(-0.38, 0.38, 3) * big, indexing="ij")
                hx, hz = np.meshgrid(np.linspace(-0.40, 0.40, 3) * w, np.linspace(0.70 * big, 0.90 * h, 3), indexing="ij")
                x, z = np.concatenate([gx.ravel(), hx.ravel()]), np.concatenate([gz.ravel(), hz.ravel()]) * sg
                q = (o + out * side * 0.03)[:, None] + t[:, None] * x[None, :, None] + Z * z[None, :, None]
                rivets(m, q.reshape(-1, 3), out * side, 0.026, mat)


def laced(m, A, B, wide, deep, out, mat, clear=0.4):
    """Members of the riveted age: two channels side by side, held together by flat bars that zigzag on both faces. ``clear``: m at both ends without bars (the plates)."""
    A, B = np.asarray(A, float).reshape(-1, 3), np.asarray(B, float).reshape(-1, 3)
    if not len(A):
        return
    d = unit(B - A)
    side = unit(np.cross(np.broadcast_to(out, d.shape), d))
    t = 0.13 * wide
    for sg in (1.0, -1.0):
        c = side * sg * (0.5 * wide - 0.5 * t)
        m.bars(A + c, B + c, rect(t, deep), out, mat)
    P, Q = [], []
    for a, b, u, s in zip(A, B, d, side):
        long = float(np.linalg.norm(b - a)) - 2 * clear
        if long < wide:
            continue
        n = max(1, int(round(long / (1.05 * wide))))
        at = a + u * (clear + np.linspace(0.0, long, n + 1))[:, None] + s * (np.where(np.arange(n + 1) % 2 == 0, 0.40, -0.40) * wide)[:, None]
        for sg in (1.0, -1.0):
            P.append(at[:-1] + out * sg * (0.5 * deep + 0.008))
            Q.append(at[1:] + out * sg * (0.5 * deep + 0.008))
    if P:
        m.bars(np.concatenate(P), np.concatenate(Q), rect(0.17 * wide, 0.018), out, mat)


def _rows(m, P, off, look, step, mat):
    """A row of rivets along a line of points, ``off`` it."""
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    if s[-1] > 2 * step:
        q = np.arange(0.5 * step, s[-1], step)
        rivets(m, np.stack([np.interp(q, s, P[:, i]) for i in range(3)], 1) + off, look, 0.026, mat)


def _plates(m, V, mat):
    """Many plates of one outline: ``V`` (n, 2, k, 3) = both faces."""
    n, _two, k = V.shape[:3]
    i = np.arange(k)
    side = np.stack([i, (i + 1) % k, (i + 1) % k + k, i + k], 1)
    fan = np.stack([np.zeros(k - 2, int), np.arange(1, k - 1), np.arange(2, k)], 1)
    tri = np.concatenate([fan[:, ::-1], fan + k])
    v = V[0].reshape(-1, 3)
    c = v.mean(0)
    vol = sum(float(np.dot(np.cross(v[a] - c, v[b] - c), v[d] - c)) for a, b, d in tri)
    if vol < 0:
        side, tri = side[:, ::-1], tri[:, ::-1]
    base = (np.arange(n) * 2 * k)[:, None, None]
    m.add(V.reshape(-1, 3), [(side[None] + base).reshape(-1, 4), (tri[None] + base).reshape(-1, 3)], mat, closed=False)


def rivets(m, P, N, r=0.024, mat="steel"):
    """Round heads: a low cone of six sides each (18 triangles would be a bolt; this is 12)."""
    P = np.asarray(P, float).reshape(-1, 3)
    if not len(P):
        return
    N = unit(np.broadcast_to(np.asarray(N, float), P.shape))
    a = unit(np.cross(N, np.where(np.abs(N[:, 2:]) > 0.9, X, Z)))
    b = np.cross(N, a)
    w = np.arange(6) * math.pi / 3
    lo = P[:, None] + r * (np.cos(w)[None, :, None] * a[:, None] + np.sin(w)[None, :, None] * b[:, None])
    hi = P + N * 0.62 * r
    V = np.concatenate([lo, hi[:, None]], 1)
    f = np.array([(i, (i + 1) % 6, 6) for i in range(6)])
    base = (np.arange(len(P)) * 7)[:, None, None]
    m.add(V.reshape(-1, 3), [(f[None] + base).reshape(-1, 3)], mat, smooth=True, closed=False)


def crosses(m, A, B, sec, mat="steel", up=Z, one=False):
    """Crossed (or single) braces in the fields between two lines of nodes."""
    A, B = np.asarray(A, float), np.asarray(B, float)
    if len(A) < 2:
        return
    m.bars(A[:-1], B[1:], sec, up, mat)
    if not one:
        m.bars(B[:-1], A[1:], sec, up, mat)


# ----------------------------------------------------------------------------------------------------------- piers and the water

def pier(m, x, half, top, ground, thick, shape="wall", mat="concrete", water=None, cap=True, batter=0.012):
    """What a deck stands on: ``half`` m to each side of the middle, ``thick`` along the bridge, from under ``ground`` (one number: the lowest) to ``top``.
    ``shape``: "wall" with round noses | "twin" two columns with a beam | "single" one stem with a head | "piles" a row of round piles with a beam |
    "pair" two thin walls | "vee" two legs that spread."""
    foot = ground - 1.5
    high = max(top - ground, 0.5)
    a = 0.5 * thick
    k = (3, 6, 10)[m.fine]
    low = foot
    if water is not None and cap and shape != "piles":     # a cap on piles that the water washes round
        c = 1.6 + 0.03 * high
        z = water + min(1.4, 0.35 * max(top - water, 0.0))
        loft(m, [nosed(x, 0, water - 2.6, a + c, half + c, k), nosed(x, 0, z - 0.15, a + c, half + c, k), nosed(x, 0, z, a + c - 0.15, half + c - 0.15, k)], mat)
        n = max(2, int(half / 2.2))
        P = np.array([(x + sx * (a + c) * 0.55, y, 0.0) for sx in (-1, 1) for y in np.linspace(-half, half, n)])
        if water - 2.6 > ground:
            m.bars(P + Z * foot, P + Z * (water - 2.5), tube(0.55, (6, 8, 12)[m.fine]), X, mat, smooth=True)
        low = z - 0.3
    if shape == "wall":
        g = batter * (top - low)
        loft(m, [nosed(x, 0, low, a + g, half + g, k), nosed(x, 0, top - 0.9, a, half, k), nosed(x, 0, top - 0.55, a + 0.14, half + 0.14, k), nosed(x, 0, top, a + 0.14, half + 0.14, k)], mat)
    elif shape == "pair":                                  # two thin walls one behind the other: a box built out from its pier
        t = max(0.20 * thick, 0.55)
        for sg in (1.0, -1.0):
            c = x + sg * (a - t)
            loft(m, [nosed(c, 0, low, t, half, k), nosed(c, 0, top, t, half, k)], mat)
        nosed_ = [nosed(x, 0, top - 0.7, a + 0.1, half + 0.1, k), nosed(x, 0, top, a + 0.1, half + 0.1, k)]
        loft(m, nosed_, mat)
    elif shape == "vee":                                   # two legs that spread from the water to the beam
        for sg in (1.0, -1.0):
            loft(m, [ring(x + sg * 0.22 * thick, 0, low, 0.18 * thick, half, cut=0.2), ring(x + sg * (a - 0.13 * thick), 0, top, 0.13 * thick, half, cut=0.2)], mat)
    elif shape == "single":
        s = max(0.42 * half, 0.8)
        loft(m, [ring(x, 0, low, a * 1.05, s, cut=0.25), ring(x, 0, max(top - 0.9 * (half - s) - 1.2, low + 0.4), a, s, cut=0.25), ring(x, 0, top - 0.8, a * 1.05, half, cut=0.25),
                 ring(x, 0, top, a * 1.05, half, cut=0.25)], mat)
    elif shape == "twin":
        r = max(a, 0.55)
        for y in (-half + r + 0.2, half - r - 0.2):
            loft(m, [ring(x, y, low, r, r, 2 * k + 4), ring(x, y, top - 1.1, r, r, 2 * k + 4)], mat, smooth=True)
        block(m, (x - r * 1.12, -half, top - 1.2), (x + r * 1.12, half, top), mat, 0.05)
    else:
        n = max(2, int(math.ceil(2 * half / 4.2)))
        P = np.stack([np.full(n, x), np.linspace(-half + 0.8, half - 0.8, n), np.zeros(n)], 1)
        m.bars(P + Z * foot, P + Z * (top - 0.9), tube(a, (6, 10, 16)[m.fine]), X, mat, smooth=True)
        block(m, (x - a - 0.25, -half, top - 1.1), (x + a + 0.25, half, top), mat, 0.05)


def bearings(m, x, ys, z0, z1, mat="steel"):
    """Pot bearings between a pier's top ``z0`` and a girder's sole ``z1``: plinth, pot, sliding plate."""
    ys = np.atleast_1d(np.asarray(ys, float))
    x = np.broadcast_to(np.asarray(x, float), ys.shape)
    c = np.stack([x, ys, np.zeros_like(ys)], 1)
    h = z1 - z0
    m.boxes(c + Z * (z0 + 0.25 * h), X * 0.55, Y * 0.55, Z * 0.25 * h, "concrete")
    if m.fine:
        m.bars(c + Z * (z0 + 0.5 * h), c + Z * (z0 + 0.84 * h), tube(0.34, 14), X, mat, smooth=True)
        if m.fine == 2:
            plate = c + Z * (z0 + .50 * h)
            m.boxes(plate, X * .48, Y * .45, Z * .023, mat)
            anchor = np.vstack([plate + X * i * .404 + Y * j * .37 for i in (-1, 1) for j in (-1, 1)])
            m.bolts(anchor + .023 * Z, Z, .038, .046, "zinc")
            m.bars(c + Z * (z0 + .72 * h), c + Z * (z0 + .81 * h), tube(.36, 16), X, "rubber", smooth=True)
        m.boxes(c + Z * (z0 + 0.92 * h), X * 0.48, Y * 0.42, Z * 0.08 * h, "zinc")
    else:
        m.boxes(c + Z * (z0 + 0.75 * h), X * 0.35, Y * 0.35, Z * 0.25 * h, mat)


def fender(m, x, y0, y1, way, water, bed, high=2.6, mat="timber"):
    """A guide wall in the water before a pier's face: piles, thick planks, a walkway; its face looks to ``way`` (+1 / -1 along x)."""
    n = max(3, int(abs(y1 - y0) / 3.0) + 1)
    y = np.linspace(y0, y1, n)
    P = np.stack([np.full(n, x), y, np.zeros(n)], 1)
    r = 0.19
    m.bars(P + Z * (min(bed, water) - 1.5), P + Z * (water + high + 0.25), tube(r, (4, 8, 12)[m.fine]), X, mat, smooth=True)
    for z in np.arange(water + 0.15, water + high, 0.62) if m.fine else (water + 0.6 * high,):
        h = 0.14 if m.fine else 0.45 * high
        block(m, (x + way * r, y0, z - h), (x + way * (r + 0.16), y1, z + h), mat)
        if m.fine == 2:
            m.bolts(P[1:-1] + X * way * (r + .16) + Z * z, X * way, .028, .016, "dark")
    if m.fine == 2:
        tips = P + Z * (water + high + .23)
        m.bars(tips, tips + Z * .06, tube(r + .012, 12), X, "zinc")
    if m.fine:
        block(m, (x - way * r, y0, water + high - 0.02), (x - way * (r + 0.9), y1, water + high + 0.05), mat)
        m.bars(P - X * way * 0.95 + Z * (min(bed, water) - 1.5), P - X * way * 0.95 + Z * (water + high + 1.05), tube(0.09, 8), X, mat, smooth=True)
        a, b = P[0] - X * way * 0.95 + Z * (water + high + 1.0), P[-1] - X * way * 0.95 + Z * (water + high + 1.0)
        m.bars([a, a - Z * 0.5], [b, b - Z * 0.5], rect(0.05, 0.12), Z, mat)


def dolphin(m, x, y, water, bed, r=1.1, high=3.2):
    """Steel piles that lean together in a cap, with a rubber face: a ship that drifts hits this first."""
    w = np.arange(5) * 2 * math.pi / 5 + 0.3
    A = np.stack([x + (r + 0.8) * np.cos(w), y + (r + 0.8) * np.sin(w), np.full(5, min(bed, water) - 2.0)], 1)
    B = np.stack([x + 0.75 * r * np.cos(w), y + 0.75 * r * np.sin(w), np.full(5, water + high - 0.9)], 1)
    m.bars(A, B, tube(0.24, (5, 8, 14)[m.fine]), X, "steel", smooth=True)
    k = (6, 10, 18)[m.fine]
    loft(m, [ring(x, y, water + high - 1.0, r, r, k), ring(x, y, water + high, r, r, k)], "concrete")
    loft(m, [ring(x, y, water + high, 0.16, 0.16, 8), ring(x, y, water + high + 0.42, 0.13, 0.13, 8)], "paint")
    if m.fine:
        w = np.arange(8) * math.pi / 4
        P = np.stack([x + (r + 0.12) * np.cos(w), y + (r + 0.12) * np.sin(w), np.zeros(8)], 1)
        m.bars(P + Z * (water - 0.3), P + Z * (water + high - 0.15), tube(0.14, 8), X, "rubber", smooth=True)


def ladder(m, x, y, z0, z1, out=(0.0, 1.0), wide=0.42, cage=False):
    """A steel ladder that stands off its wall by 0.2 m."""
    if not m.fine or z1 - z0 < 0.6:
        return
    o = np.array([*out, 0.0])
    s = np.array([-o[1], o[0], 0.0])
    c = np.array([x, y, 0.0]) + o * 0.2
    m.bars([c + s * d + Z * z0 for d in (-0.5 * wide, 0.5 * wide)], [c + s * d + Z * z1 for d in (-0.5 * wide, 0.5 * wide)], rect(0.014, 0.06), o, "zinc")
    if m.fine > 1:
        heels = np.vstack([c + s * d + Z * np.linspace(z0 + .12, z1 - .12, max(2, int((z1 - z0) / 2) + 1))[:, None]
                           for d in (-.5 * wide, .5 * wide)])
        m.bars(heels - o * .24, heels, rect(.03, .04), Z, "steel")
        z = np.arange(z0 + 0.15, z1, 0.30)
        m.bars(c - s * 0.5 * wide + Z * z[:, None], c + s * 0.5 * wide + Z * z[:, None], tube(0.012, 6), Z, "zinc")
        if cage:
            w = np.linspace(0.0, math.pi, 7)
            for h in np.arange(z0 + 2.4, z1, 0.9):
                q = c + Z * h + np.cos(w)[:, None] * s * 0.36 + np.sin(w)[:, None] * o * 0.62
                m.bars(q[:-1], q[1:], rect(0.008, 0.05), Z, "zinc")


# -------------------------------------------------------------------------------------------------------- what turns, what is lived in

def wheel(m, c, axis, r, wide, spokes=8, mat="steel", grooves=0):
    """A sheave or a gear's rim round ``c`` with spokes and a hub."""
    c, axis = np.asarray(c, float), unit(np.asarray(axis, float))
    a = unit(np.cross(axis, Z) if abs(axis[2]) < 0.9 else X)
    b = np.cross(axis, a)
    k = (12, 24, 48)[m.fine]
    w = np.arange(k) * 2 * math.pi / k
    h = 0.5 * wide
    prof = [(-h, -0.12 * r), (h, -0.12 * r), (h, 0.05 * r)]
    if grooves and m.fine > 1:
        e = np.linspace(h, -h, 2 * grooves + 1)[1:-1]
        prof += [(v, 0.05 * r if i % 2 else 0.0) for i, v in enumerate(e)]
    prof = np.array(prof + [(-h, 0.05 * r)])
    d = np.cos(w)[:, None] * a + np.sin(w)[:, None] * b
    V = c + axis * prof[None, :, :1] + d[:, None] * (r + prof[None, :, 1:])
    n = len(prof)
    i, j = np.meshgrid(np.arange(k), np.arange(n), indexing="ij")
    i, j = i.ravel(), j.ravel()
    F = np.stack([i * n + j, i * n + (j + 1) % n, ((i + 1) % k) * n + (j + 1) % n, ((i + 1) % k) * n + j], 1)
    m.add(V.reshape(-1, 3), [F], mat)
    e = np.arange(spokes) * 2 * math.pi / spokes
    d = np.cos(e)[:, None] * a + np.sin(e)[:, None] * b
    m.bars(c + d * 0.1 * r, c + d * 0.9 * r, rect(0.35 * wide, 0.10 * r), axis, mat)
    m.bars([c - axis * 0.7 * wide], [c + axis * 0.7 * wide], tube(0.17 * r, (6, 12, 20)[m.fine]), a, mat, smooth=True)


def house(m, x, y, z, a, b, high, mat="paint", old=False, look=(1.0, 0.0), roof=True):
    """A bridge keeper's room on a floor at ``z`` (half sides ``a``, ``b``): windows all round, a roof that stands out, a door away from ``look``."""
    e = 0.12
    sill, head = z + 0.95, z + high - 0.45
    block(m, (x - a, y - b, z), (x + a, y + b, sill), "wall" if old else mat, 0.02)
    block(m, (x - a, y - b, head), (x + a, y + b, z + high), "wall" if old else mat, 0.02)
    block(m, (x - a + e, y - b + e, sill), (x + a - e, y + b - e, head), "glass")
    n, k = max(2, int(2 * a / 1.1)), max(2, int(2 * b / 1.1))
    P = [(x + v, y + sg * (b - 0.05)) for v in np.linspace(-a + 0.05, a - 0.05, n + 1) for sg in (-1, 1)] + [(x + sg * (a - 0.05), y + v) for v in np.linspace(-b + 0.05, b - 0.05, k + 1)[1:-1] for sg in (-1, 1)]
    P = np.array([(*p, 0.0) for p in P])
    m.bars(P + Z * (sill - 0.01), P + Z * (head + 0.01), rect(0.10, 0.10), X, "white" if old else mat)
    if m.fine == 2:
        block(m, (x - a - .06, y - b - .06, sill - .06), (x + a + .06, y + b + .06, sill), "zinc", .01)
        block(m, (x - .52 * a, y - .52 * b, sill), (x + .52 * a, y + .52 * b, head), "dark")
    if roof and old:
        s = min(a, b)
        loft(m, [ring(x, y, z + high, a + 0.4, b + 0.4), ring(x, y, z + high + 0.12, a + 0.4, b + 0.4), ring(x, y, z + high + 0.75 * s, a - s + 0.05, b - s + 0.05)], "dark")
    elif roof:
        block(m, (x - a - 0.45, y - b - 0.45, z + high), (x + a + 0.45, y + b + 0.45, z + high + 0.22), "zinc", 0.03)
    if m.fine:
        d = np.array([*look])
        c = np.array([x, y]) - d * np.array([a, b])
        q = np.abs(np.array([-d[1], d[0]]))
        lo, hi = c - q * 0.45 - np.abs(d) * 0.03, c + q * 0.45 + np.abs(d) * 0.03
        block(m, (*lo, z + 0.02), (*hi, z + 2.05), "white" if old else "dark")
