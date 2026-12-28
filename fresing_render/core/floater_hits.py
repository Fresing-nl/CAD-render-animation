"""Hits (task 0840c): what floats against a ship, a quay, a pile and against each other. No Blender; NumPy + manifold3d.

How to use it: ``tasks/0840/FLOAT-API.md``, "Hits". In short::

    quay = Obstacle("Quay", [(points, triangles), …], band=(-3, 4))          # the sea's coordinates
    tug = Obstacle("Tug", meshes, band=(-4, 5), path=Path(places, turns, fps, t0))      # moves as given, frame by frame
    hits = Hits(sim, [quay, tug], shapes=[points or None, …])
    sim.frames(state, frames, fps, t=t0, after=hits)                          # then ``hits.log``, ``hits.squeezed``

**An obstacle** never gives way (a ship is far heavier than what bumps into her, and her way is the film's). It is read
as a stack of level outlines (``Obstacle``): its meshes are cut at a few heights, the cuts joined to closed outlines
(gaps narrower than ``MOUTH`` shut, holes nobody floats in filled), and only the heights kept where the outline changes.
A straight quay wall or a pile is then one layer; a flared bow a few, with the slope between them. A flat top (a quay, a
deck) carries what comes to lie on it.

**A body** is a convex shape: the box, or the hull round the points given (a round buoy is hit on its round side), with
at most ``SHAPE_MOST`` corners and nowhere more than ``SHAPE_TOL`` inside the real one.

**A contact** is worked out exactly, not by sampling: along every edge of one thing the distance to a convex other is
the highest of a few straight lines, so its lowest point is found in closed form, with the direction square to both edges.
A contact counts before they touch: a body may come nearer in a step by at most the gap that is left, so nothing
goes through a thin wall and nothing sinks in more than the water can push it in one step.

**The push** (``_solve``): every contact gives a push along its direction (never a pull), as much as it takes, with
friction ``FRICTION`` and a bounce of ``BOUNCE`` above ``BOUNCE_FROM``. It works on the body's weight *and* the water that
moves along with it, exactly as ``Sim.push``; between two bodies the push is equal and opposite at one point, so what
the two carry together (weight and water, and its turn about any point) stays the same to the last digit. What little
they lie in each other is taken out as a shift, never as speed. A body squeezed between a ship and a quay with less room
than it is wide cannot get out: it stays where it is, no faster than what squeezes it, and ``squeezed`` says so.

Two things that lie in each other at the start (or when a crane lets go) pass through each other until they are clear;
``overlapping`` names them.

Same input = same film, bit for bit; what never touches moves as without hits.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import floaters as F

BOUNCE = 0.2             # share of the speed that comes back (a steel box against a wall, in water; study 0597)
BOUNCE_FROM = 0.25       # m/s: slower hits do not bounce
FRICTION = 0.4
MOUTH = 0.5              # m: a gap in an outline narrower than this is shut
SHAPE_MOST = 80          # corners of a body's shape
SHAPE_TOL = 0.004        # m: so far a corner of the real one may stick out of it
LEVEL = 0.5              # m: outlines are looked at at least every so many metres
LEVEL_TOL = 0.01         # m: an outline in between that is so near the straight line between two others is left out
STEPS_MOST = 12          # flat faces that make a step, the biggest first
THIN, HEIGHTS = 0.1, 40  # m: outlines are not looked at closer together than this, nor at (about) more heights
STICKS = 0.02            # m: a corner of an obstacle that lies so far outside its outlines gets one of its own
FACE_AREA = 0.1          # m^2: a flat face at least this big makes a step (a deck, a quay's top)
THICK = 0.5              # m: a sheet (one side only) counts as so thick, behind its face
SLOP = 0.002             # m: so far in each other is "touching"
DEEP = 0.05              # m: farther in each other than this at the start: they pass through each other until clear
SHOW = 0.02              # m: farther in than this counts as squeezed
NEAR = 3.0               # m: obstacle edges kept at hand round a body
ROUNDS = 12
SLACK = 1e-8             # how much a contact gives: next to nothing (contacts that say the same share the push) …
GIVE = 3e-3              # … and how much it gives where there is no room
AHEAD = 0.004            # m: farther in each other than this one step on is looked at again
SOFT = 0.25              # share of what they lie in each other that is taken out per step


# ---- a convex body --------------------------------------------------------------------------------------------------

class Shape:
    """A convex shape: corners ``V`` (n, 3), faces ``N`` · x <= ``c``, edges ``E`` (m, 2) numbers of corners."""

    def __init__(self, V, N, c, E):
        self.V, self.N, self.c, self.E = V, N, c, E
        self.radius = float(np.sqrt((V * V).sum(-1).max()))
        self.loops: dict = {}

    def loop(self, k):
        """The corners of face ``k``, in turn round its normal."""
        got = self.loops.get(k)
        if got is None:
            n = self.N[k]
            i = np.flatnonzero(np.abs(self.V @ n - self.c[k]) < 1e-5 + 1e-6 * self.radius)
            d = self.V[i] - self.V[i].mean(0)
            u = d[int(np.argmax((d * d).sum(-1)))]
            got = self.loops[k] = i[np.argsort(np.arctan2(d @ np.cross(n, u), d @ u), kind="stable")]
        return got


def _hull(points, corners: bool = False):
    """Corners, faces and edges of the hull round the points (``corners``: only the corners, however many faces)."""
    import manifold3d
    mesh = manifold3d.Manifold.hull_points(np.ascontiguousarray(points, np.float64)).to_mesh64()
    P, T = np.array(mesh.vert_properties[:, :3], float), np.array(mesh.tri_verts, np.int64)
    if len(T) < 4:
        raise ValueError("flat")
    if corners and len(P) > 200:
        return P
    a = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    size = np.sqrt((a * a).sum(-1))
    order = np.argsort(-size, kind="stable")
    own = np.full(len(T), -1)
    N, c = [], []
    scale = float(np.ptp(P, axis=0).max())
    for t in order:                                                  # triangles in one plane are one face
        if own[t] >= 0:
            continue
        if size[t] < 1e-12 * scale * scale:
            break
        n = a[t] / size[t]
        off = np.abs(P[T] @ n - P[T[t, 0]] @ n).max(-1)
        mine = (own < 0) & (off < 1e-7 * scale + 1e-9) & (a @ n >= -1e-9 * size)
        own[mine] = len(N)
        N.append(n)
        c.append(float((P @ n).max()))
    edges, half = [], {}
    for t, (i, j, k) in enumerate(T):
        for u, v in ((i, j), (j, k), (k, i)):
            o = half.pop((v, u), None)
            if o is None:
                half[(u, v)] = t
            elif own[o] != own[t]:
                edges.append((min(u, v), max(u, v)))
    if len(N) < 4:
        raise ValueError("flat")
    E = np.array(sorted(edges), np.int64).reshape(-1, 2)
    used = np.unique(E)
    back = np.full(len(P), -1)
    back[used] = np.arange(len(used))
    return Shape(P[used], np.array(N), np.array(c), back[E])


def box(size) -> np.ndarray:
    return np.array([(x, y, z) for x in (-0.5, 0.5) for y in (-0.5, 0.5) for z in (-0.5, 0.5)]) * np.asarray(size, float)


def shape(points, most: int = SHAPE_MOST, tol: float = SHAPE_TOL) -> Shape:
    """The hull round ``points`` with few corners: at most ``most``, or as many as leave nothing sticking out by more
    than ``tol``."""
    P = np.unique(np.round(np.asarray(points, float).reshape(-1, 3), 6), axis=0)
    if len(P) < 4 or not np.isfinite(P).all():
        raise ValueError("A shape needs points that are not in one plane")
    try:
        full = _hull(P, True)
    except ValueError:
        raise ValueError("A shape needs points that are not in one plane") from None
    if isinstance(full, Shape):
        if len(full.V) <= 12:
            return full
        full = full.V
    P, radius = full, float(np.sqrt((full * full).sum(-1).max()))
    wide = np.ptp(P, axis=0)
    ball = float(wide.min()) > 0.8 * float(wide.max())               # (a ball needs more corners than a tube or a plate)
    if ball:
        most *= 3
    ways = np.array([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if x or y or z], float)
    ways /= np.sqrt((ways * ways).sum(-1))[:, None]
    have = sorted({int(i) for i in np.argmax(P @ ways.T, axis=0)})
    while True:
        got = _hull(P[have])
        out = (P @ got.N.T - got.c).max(-1)
        far = np.argsort(-out, kind="stable")
        far = [int(i) for i in far[:max(1, (most - len(have)) // 4)] if out[i] > tol]
        if not far or len(have) >= most:
            if ball and out.max() > tol:                             # half of what sticks out, half of what is missing
                mid = P.mean(0)
                near = float((got.c - got.N @ mid).min())
                got = _hull((got.V - mid) * (1.0 + 0.5 * float(out.max()) / max(near, 1e-6)) + mid)
            return got
        # (never two new corners close together in one go: the second is mostly covered by the first)
        new = []
        for i in far:
            if all(np.sqrt(((P[i] - P[j]) ** 2).sum()) > 4.0 * math.sqrt(tol * radius) for j in new):
                new.append(i)
        have = sorted({*have, *new})


def along_edges(P0, P1, N, c, over: float = 0.002):
    """Edges ``P0`` – ``P1`` (S, 3) against the convex shape ``N``, ``c``: where each comes nearest. The distance along an
    edge (the highest of the faces' distances) is a bent line that opens upwards. Returns (t0, t1, gap0, gap1, n): the
    stretch of the edge that is as near as it gets (within ``over``), the gaps at its ends (less than 0: inside), and the
    direction out of the shape there (S, 3) – square to the edge where it does not touch with an end."""
    S = len(P0)
    a = (P1 - P0) @ N.T
    b = P0 @ N.T - c
    row = np.arange(S)
    k0, k1 = np.argmax(b, axis=1), np.argmax(b + a, axis=1)
    at0, at1 = a[row, k0] >= 0.0, a[row, k1] <= 0.0
    t = np.where(at0, 0.0, 1.0)
    go = ~(at0 | at1)
    for _ in range(24):
        if not go.any():
            break
        i = row[go]
        a0, a1, b0, b1 = a[i, k0[i]], a[i, k1[i]], b[i, k0[i]], b[i, k1[i]]
        ti = np.clip((b1 - b0) / (a0 - a1), 0.0, 1.0)
        f = b[i] + a[i] * ti[:, None]
        k = np.argmax(f, axis=1)
        done = f[np.arange(len(i)), k] <= b0 + a0 * ti + 1e-12
        t[i] = ti
        falls = a[i, k] < 0.0
        k0[i] = np.where(~done & falls, k, k0[i])
        k1[i] = np.where(~done & ~falls, k, k1[i])
        go[i] = ~done
    a0, a1 = a[row, k0], a[row, k1]
    inner = ~(at0 | at1)
    w = np.where(inner, a1 / np.where(inner, a1 - a0, 1.0), np.where(at0, 1.0, 0.0))
    n = w[:, None] * N[k0] + (1.0 - w)[:, None] * N[k1]
    size = np.sqrt((n * n).sum(-1))
    n = n / np.maximum(size, 1e-9)[:, None]
    low = (b + a * t[:, None]).max(-1)
    # the stretch where it is no more than ``over`` farther
    room = (low + over)[:, None] - b
    with np.errstate(divide="ignore", invalid="ignore"):
        q = room / a
    t0 = np.clip(np.where(a < -1e-12, q, -np.inf).max(-1), 0.0, 1.0)
    t1 = np.clip(np.where(a > 1e-12, q, np.inf).min(-1), 0.0, 1.0)
    t0, t1 = np.minimum(t0, t), np.maximum(t1, t)
    size = np.maximum(size, 0.05)
    return t0, t1, (b + a * t0[:, None]).max(-1) / size, (b + a * t1[:, None]).max(-1) / size, n


# ---- level outlines --------------------------------------------------------------------------------------------------

def _area(p):
    q = np.roll(p, -1, axis=0)
    return 0.5 * float((p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]).sum())


def _inside(p, q) -> bool:
    """Point ``q`` in the closed outline ``p``."""
    r = np.roll(p, -1, axis=0)
    over = (p[:, 1] > q[1]) != (r[:, 1] > q[1])
    dy = np.where(over, r[:, 1] - p[:, 1], 1.0)
    x = p[:, 0] + (q[1] - p[:, 1]) / dy * (r[:, 0] - p[:, 0])
    return bool((over & (x > q[0])).sum() % 2)


def _cut(P, T, z):
    """The level cut of a mesh: segments (S, 2, 2), the mesh's inside on their left."""
    h = P[:, 2] - z
    h = np.where(h == 0.0, 1e-12, h)[T]
    up = h > 0.0
    k = up.sum(-1)
    T, h, up, k = T[(k == 1) | (k == 2)], h[(k == 1) | (k == 2)], up[(k == 1) | (k == 2)], k[(k == 1) | (k == 2)]
    if not len(T):
        return np.zeros((0, 2, 2))
    lone = np.where(k == 1, np.argmax(up, axis=1), np.argmin(up, axis=1))
    r = np.arange(len(T))
    i, j, l = lone, (lone + 1) % 3, (lone + 2) % 3

    def cross(u, v):
        # (each edge cut the same way from both its triangles: the two ends come out the same to the last bit)
        a, b, ha, hb = T[r, u], T[r, v], h[r, u], h[r, v]
        swap = _later(P[a], P[b])
        a, b, ha, hb = np.where(swap, b, a), np.where(swap, a, b), np.where(swap, hb, ha), np.where(swap, ha, hb)
        f = ha / (ha - hb)
        return P[a, :2] + (P[b, :2] - P[a, :2]) * f[:, None]
    p, q = cross(i, j), cross(i, l)
    flip = (k == 1)
    return np.stack([np.where(flip[:, None], p, q), np.where(flip[:, None], q, p)], 1)


def _later(a, b):
    """Row by row: a comes after b."""
    d = np.sign(a - b)
    return (d[:, 0] * 4 + d[:, 1] * 2 + d[:, 2]) > 0


def _chains(seg):
    """Segments put together: ([closed outlines], [open lines])."""
    seg = seg[np.abs(seg[:, 0] - seg[:, 1]).max(-1) > 1e-7]
    if not len(seg):
        return [], []
    _, num = np.unique(np.round(seg.reshape(-1, 2), 5), axis=0, return_inverse=True)
    num = num.reshape(-1, 2)
    at: dict = {}
    for s, (a, b) in enumerate(num.tolist()):
        if a != b:
            at.setdefault(a, []).append((s, b, 0))
            at.setdefault(b, []).append((s, a, 1))
    used = np.zeros(len(seg), bool)
    closed, lines = [], []

    def walk(first):
        here, way, pts = first, [], []
        while True:
            nxt = next(((s, o, w) for s, o, w in at[here] if not used[s] and w == 0), None) or \
                next(((s, o, w) for s, o, w in at[here] if not used[s]), None)
            if nxt is None:
                break
            s, o, w = nxt
            used[s] = True
            way.append(1 - w)
            pts.append(seg[s, w])
            last = seg[s, 1 - w]
            here = o
            if o == first:
                closed.append(np.array(pts))
                return
        if pts:
            pts.append(last)
            line = np.array(pts)
            lines.append(line if sum(way) * 2 >= len(way) else line[::-1])
    for n in sorted(k for k, v in at.items() if len(v) % 2):         # the open ends first
        while any(not used[s] for s, _o, _w in at[n]):
            walk(n)
    for n in sorted(at):
        while any(not used[s] for s, _o, _w in at[n]):
            walk(n)
    return [c for c in closed if len(c) > 2], lines


def _no_twins(closed) -> list:
    """Without the outlines that are another one the other way round (a body drawn twice, once inside out)."""
    if len(closed) < 2:
        return closed
    seen: dict = {}
    for c in closed:
        seen.setdefault((len(c), round(abs(_area(c)), 4), *np.round(c.mean(0), 3).tolist()), []).append(c)
    out = []
    for some in seen.values():
        there = [c for c in some if _area(c) > 0.0]
        out += there if there and len(there) < len(some) else some
    return out


def _decks(P, T) -> np.ndarray:
    """The faces that look up of what is no closed body (a quay's deck drawn as a sheet, a ship without a bottom), as
    corners (K, 3, 3): what stands on them must not fall through."""
    up = _area3(P, T)[:, 2] > 0.0
    if not up.any():
        return np.zeros((0, 3, 3))
    used, t = np.unique(T, return_inverse=True)
    _u, weld = np.unique(np.round(P[used] / 1e-5).astype(np.int64), axis=0, return_inverse=True)
    t = weld.ravel()[t.reshape(-1, 3)]
    n = int(t.max()) + 1
    a, b = t.ravel(), t[:, [1, 2, 0]].ravel()
    _k, at = np.unique(np.minimum(a, b) * n + np.maximum(a, b), return_inverse=True)
    way = np.bincount(at.ravel(), np.where(a < b, 1.0, -1.0))         # 0: as many faces one way round as the other
    if not way.any():
        return np.zeros((0, 3, 3))
    # which pieces hang together: every corner takes the lowest number it is joined to
    own = np.arange(n)
    for _ in range(n):
        low = np.minimum.reduce(own[t], axis=1)
        new = own.copy()
        for c in range(3):
            np.minimum.at(new, t[:, c], low)
        new = new[new]
        if np.array_equal(new, own):
            break
        own = new
    open_ = np.zeros(n, bool)
    open_[own[a[way[at.ravel()] != 0.0]]] = True
    return P[T[up & open_[own[t[:, 0]]]]]


def _area3(P, T):
    return np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])


def _under(decks, z) -> list:
    """What lies less than ``THICK`` under ``decks`` at height ``z``: level polygons, anticlockwise."""
    h = decks[:, :, 2] - z
    lo, hi = h.min(-1), h.max(-1)
    whole = (lo >= 0.0) & (hi <= THICK)
    out = list(decks[whole][:, :, :2])
    for tri in decks[~whole & (hi > 0.0) & (lo < THICK)]:            # cut off at the height itself and THICK above it
        poly = tri
        for sign, at in ((1.0, z), (-1.0, z + THICK)):
            d = (poly[:, 2] - at) * sign
            q = []
            for i in range(len(poly)):
                j = (i + 1) % len(poly)
                if d[i] >= 0.0:
                    q.append(poly[i])
                if (d[i] >= 0.0) != (d[j] >= 0.0):
                    q.append(poly[i] + (poly[j] - poly[i]) * d[i] / (d[i] - d[j]))
            poly = np.array(q).reshape(-1, 3)
            if len(poly) < 3:
                break
        if len(poly) >= 3:
            out.append(poly[:, :2])
    return out


def outline(meshes, z: float, keep=(), mouth: float = MOUTH, region=None) -> list:
    """The outline of everything solid at height ``z``: closed lines (n, 2), the outer ones anticlockwise, holes the other
    way round. ``keep``: places (x, y) somebody floats at – the hole round one stays a hole (a dock basin).
    ``region``: (x0, y0, x1, y1), nothing outside it."""
    import manifold3d as M
    CS = M.CrossSection
    solid, parts = [], []
    for P, T, *decks in meshes:
        if decks:
            solid += _under(decks[0], z)
        closed, lines = _chains(_cut(P, T, z))
        closed = _no_twins(closed)
        if len(closed) == 1 or all(_area(c) > 0.0 for c in closed):
            solid += [c if _area(c) > 0.0 else c[::-1] for c in closed]
        elif closed:
            parts.append(CS([np.ascontiguousarray(c) for c in closed], M.FillRule.EvenOdd))
        for line in lines:                                           # a sheet: THICK behind its face
            d = np.diff(line, axis=0)
            n = np.stack([-d[:, 1], d[:, 0]], -1) / np.maximum(np.sqrt((d * d).sum(-1)), 1e-12)[:, None] * THICK
            solid += [np.array([a, b, b + m, a + m]) for a, b, m in zip(line[:-1], line[1:], n)]
    solid = [np.ascontiguousarray(c) for c in solid if abs(_area(c)) > 1e-7]
    if solid:
        parts.append(CS(solid, M.FillRule.Positive))
    parts = [p for p in parts if not p.is_empty()]
    if not parts:
        return []
    got = CS.batch_boolean(parts, M.OpType.Add) if len(parts) > 1 else parts[0]
    if mouth > 0.0:
        g = mouth / 2.0
        got = got + got.offset(g, M.JoinType.Miter, 4.0).offset(-g, M.JoinType.Miter, 4.0)
    loops = got.simplify(0.002).to_polygons()
    loops = [np.array(p, float) for p in loops if abs(_area(p)) > 1e-4]
    keep = [np.asarray(q, float)[:2] for q in keep]
    kept = [p for p in loops if _area(p) < 0.0 and any(_inside(p, q) for q in keep)]
    outer = [p for p in loops if _area(p) > 0.0]
    within = [any(_inside(h, p[0]) for h in kept) for p in outer]
    outer_loops = [p for p, w in zip(outer, within) if not w] or outer
    got = CS([np.ascontiguousarray(p) for p in outer_loops], M.FillRule.Positive)
    if kept:
        got = got - CS([np.ascontiguousarray(p[::-1]) for p in kept], M.FillRule.Positive)
        isles = [np.ascontiguousarray(p) for p, w in zip(outer, within) if w]
        if isles:
            got = got + CS(isles, M.FillRule.Positive)
    if region is not None:
        x0, y0, x1, y1 = map(float, region)
        got = got ^ CS([np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])], M.FillRule.Positive)
    return [np.array(p, float) for p in got.simplify(0.003).to_polygons() if abs(_area(p)) > 1e-4]


class Lines:
    """Closed outlines as segments ``A`` – ``B`` with the way out ``n`` and, at each end, the way out of the corner."""

    def __init__(self, loops):
        rows = [[] for _ in range(6)]
        for p in loops:
            d = np.roll(p, -1, axis=0) - p
            long = np.sqrt((d * d).sum(-1))
            p = p[long > 1e-9]
            q = np.roll(p, -1, axis=0)
            d = q - p
            m = np.stack([d[:, 1], -d[:, 0]], -1) / np.sqrt((d * d).sum(-1))[:, None]
            before, after = np.roll(m, 1, axis=0), np.roll(m, -1, axis=0)
            turn = before[:, 0] * m[:, 1] - before[:, 1] * m[:, 0]           # > 0: a corner that sticks out
            for r, v in zip(rows, (p, q, m, m + before, m + after, np.column_stack([turn, before]))):
                r.append(v)
        c = lambda r, k: np.concatenate(r) if r else np.zeros((0, k))
        self.A, self.B, self.n, self.na, self.nb = (c(r, 2) for r in rows[:5])
        self.bend = c(rows[5], 3)                                    # at A: how it turns, the way out before it

    def cut(self, piece: float = 5.0) -> "Lines":
        """The same with no segment longer than ``piece``."""
        long = np.sqrt(((self.B - self.A) ** 2).sum(-1))
        k = np.maximum(np.ceil(long / piece).astype(int), 1)
        i = np.repeat(np.arange(len(k)), k)
        j = np.arange(len(i)) - np.repeat(np.cumsum(k) - k, k)
        out = self.take(i)
        out.na, out.nb = np.where((j == 0)[:, None], out.na, out.n), np.where((j + 1 == k[i])[:, None], out.nb, out.n)
        d = (self.B - self.A)[i]
        out.A, out.B = self.A[i] + d * (j / k[i])[:, None], np.where((j + 1 == k[i])[:, None], self.B[i],
                                                                     self.A[i] + d * ((j + 1) / k[i])[:, None])
        return out

    def __len__(self):
        return len(self.A)

    def take(self, i) -> "Lines":
        out = Lines(())
        for k in ("A", "B", "n", "na", "nb", "bend"):
            setattr(out, k, getattr(self, k)[i])
        return out

    def near(self, p, r) -> np.ndarray:
        """Numbers of the segments nearer than ``r`` to one point."""
        return np.flatnonzero(self._far(p[None])[2][0] < r * r)

    def _far(self, q):
        d = self.B - self.A
        w = q[:, None, :] - self.A[None]
        t = np.clip((w * d).sum(-1) / np.maximum((d * d).sum(-1), 1e-18), 0.0, 1.0)
        e = w - t[..., None] * d
        return t, e, (e * e).sum(-1)

    def distance(self, q):
        """(distance (M,), less than 0 inside; the way out (M, 2)) of places ``q``; inf where there is no line."""
        if not len(self.A):
            return np.full(len(q), np.inf), np.zeros((len(q), 2))
        if len(q) > 30 and len(q) * len(self.A) > 20000:
            return self._by_cells(q)
        return self._nearest(*self._far(q))

    def _nearest(self, t, e, dd):
        r = np.arange(len(dd))
        k = np.argmin(dd, axis=1)
        t, e, d = t[r, k], e[r, k], np.sqrt(dd[r, k])
        side = np.where((t <= 0.0)[:, None], self.na[k], np.where((t >= 1.0)[:, None], self.nb[k], self.n[k]))
        sign = np.where((e * side).sum(-1) >= 0.0, 1.0, -1.0)
        way = np.where((d > 1e-6)[:, None], sign[:, None] * e / np.maximum(d, 1e-12)[:, None], self.n[k])
        return sign * d, way


    def _by_cells(self, q):
        """``distance`` of many places: those near each other look only at the lines that can be nearest to one of them."""
        lo = q.min(0)
        cell = max(float((q.max(0) - lo).max()) / max(math.sqrt(len(q)) / 2.0, 1.0), 0.2)
        num = np.floor((q - lo) / cell).astype(np.int64)
        _u, own = np.unique(num[:, 0] * (1 << 30) + num[:, 1], return_inverse=True)
        order = np.argsort(own.ravel(), kind="stable")
        away, way = np.empty(len(q)), np.empty((len(q), 2))
        for i in np.split(order, np.flatnonzero(np.diff(own.ravel()[order])) + 1):
            mid = (q[i].min(0) + q[i].max(0)) / 2.0
            r = float(np.sqrt(((q[i] - mid) ** 2).sum(-1).max()))
            far = np.sqrt(self._far(mid[None])[2][0])
            sub = self.take(np.flatnonzero(far <= far.min() + 2.0 * r + 1e-9))
            for j in range(0, len(i), 256):
                k = i[j:j + 256]
                t, e, dd = sub._far(q[k])
                away[k], way[k] = sub._nearest(t, e, dd)
        return away, way


# ---- what does not give way ------------------------------------------------------------------------------------------

class Path:
    """Where a moving obstacle is: per frame its place (f, 3) and turn (f, 3, 3), from its own coordinates to the sea's.
    Before the first and after the last frame it stands still."""

    def __init__(self, places, turns, fps: float, t0: float = 0.0):
        self.P, self.R = np.array(places, float).reshape(-1, 3), np.array(turns, float).reshape(-1, 3, 3)
        self.fps, self.t0 = float(fps), float(t0)
        if not len(self.P) or len(self.P) != len(self.R) or not (np.isfinite(self.P).all() and np.isfinite(self.R).all()):
            raise ValueError("Its places over the film are not numbers")

    def __call__(self, t):
        x = min(max((t - self.t0) * self.fps, 0.0), len(self.P) - 1.0)
        i = min(int(x), max(len(self.P) - 2, 0))
        j, s = min(i + 1, len(self.P) - 1), x - i
        P = self.P[i] * (1.0 - s) + self.P[j] * s
        if s == 0.0 or np.array_equal(self.R[i], self.R[j]):
            return P, self.R[i]
        d = self.R[i].T @ self.R[j]                                  # the turn from one frame to the next, a share of it
        w = np.array([d[2, 1] - d[1, 2], d[0, 2] - d[2, 0], d[1, 0] - d[0, 1]]) / 2.0
        sin, cos = float(np.sqrt((w * w).sum())), (float(np.trace(d)) - 1.0) / 2.0
        if sin > 1e-12:
            w = w / sin * math.atan2(sin, cos)
        return P, F._turned(self.R[i][None], (w * s)[None])[0]


class Layer:
    """A solid between two heights: its outline at the bottom and at the top (the same one for a straight wall)."""

    def __init__(self, z0, z1, low, top):
        self.z0, self.z1, self.low, self.top = z0, z1, low, top

    @property
    def straight(self):
        return self.low is self.top


class Obstacle:
    """Something that does not give way. ``meshes``: [(points (n, 3), triangles (m, 3))] in its own coordinates, z up and 0
    at the still water; ``band``: the heights a floating thing can reach (m; what lies above and below is not looked
    at); ``path``: its places over the film (None: it stands still, its own coordinates are the sea's); ``keep``: places in
    its own coordinates somebody floats at (a dock basin's hole stays open); ``region``: (x0, y0, x1, y1) in its own
    coordinates, all that can matter (a quay of 3 km): cut off there as if it ended."""

    def __init__(self, name: str, meshes, band, path=None, keep=(), mouth: float = MOUTH, region=None):
        self.name, self.path = str(name), path
        lo, hi = float(band[0]), float(band[1])
        if not hi > lo:
            raise ValueError("%s: the heights to look at are upside down" % self.name)
        got = []
        for P, T in meshes:
            P, T = np.asarray(P, float).reshape(-1, 3), np.asarray(T, np.int64).reshape(-1, 3)
            if len(T) and np.isfinite(P).all():
                z = P[:, 2][T]
                k = (z.max(-1) >= lo) & (z.min(-1) <= hi)
                if k.any():
                    decks = _decks(P, T)
                    decks = decks[(decks[:, :, 2].max(-1) >= lo) & (decks[:, :, 2].min(-1) <= hi + THICK)]
                    if region is not None:
                        decks = decks[(decks[:, :, :2].max(1) > np.asarray(region[:2])).all(-1)
                                      & (decks[:, :, :2].min(1) < np.asarray(region[2:])).all(-1)]
                    got.append((P, T[k], decks))
        self.layers = _layers(got, lo, hi, [np.asarray(k, float) for k in keep], mouth, region)
        self.edges = _edges(self.layers, lo, hi)
        A = np.concatenate([np.concatenate([l.low.A, l.top.A]) for l in self.layers] or [np.zeros((0, 2))])
        B = np.concatenate([np.concatenate([l.low.B, l.top.B]) for l in self.layers] or [np.zeros((0, 2))])
        self.box = (np.minimum(A.min(0), B.min(0)), np.maximum(A.max(0), B.max(0))) if len(A) else None

    def __bool__(self):
        return self.box is not None

    def place(self, t):
        return (np.zeros(3), np.eye(3)) if self.path is None else self.path(t)

    def distance(self, q):
        """(gap (M,), way out (M, 3)) of points ``q`` (M, 3) in its own coordinates, over the outlines at hand."""
        return _distance(self.layers, q)


def _steps(meshes, lo, hi) -> list:
    """Heights of flat faces big enough to be a step."""
    zs, areas = [], []
    for P, T, *_decks in meshes:
        a = _area3(P, T)
        size = np.sqrt((a * a).sum(-1))
        flat = np.abs(a[:, 2]) > 0.9999 * np.maximum(size, 1e-12)
        zs.append(P[T[flat], 2].mean(-1))
        areas.append(size[flat] / 2.0)
        for d in _decks:                   # (and the underside they get)
            size = np.sqrt((np.cross(d[:, 1] - d[:, 0], d[:, 2] - d[:, 0]) ** 2).sum(-1))
            flat = np.ptp(d[:, :, 2], axis=1) < 0.01 * np.sqrt(size)
            zs.append(d[flat][:, :, 2].mean(-1) - THICK)
            areas.append(size[flat] / 2.0)
    if not zs or not sum(len(z) for z in zs):
        return []
    z, a = np.concatenate(zs), np.concatenate(areas)
    num, at = np.unique(np.round(z / 0.005).astype(np.int64), return_inverse=True)
    whole = np.bincount(at.ravel(), a)
    mid = np.bincount(at.ravel(), a * z) / np.maximum(whole, 1e-12)
    ok = (whole >= FACE_AREA) & (mid > lo + 0.01) & (mid < hi - 0.01)
    mid, whole = mid[ok], whole[ok]
    out = []
    for i in np.argsort(-whole, kind="stable"):                      # the biggest first, none within 3 cm of another
        if len(out) < STEPS_MOST and all(abs(mid[i] - o) > 0.05 for o in out):
            out.append(float(mid[i]))
    return sorted(out)


def _same(a: Lines, b: Lines, tol=LEVEL_TOL) -> bool:
    if a is b or len(a) == 0 or len(b) == 0:
        return len(a) == len(b)
    if len(a) == len(b) and np.abs(a.A - b.A).max() < tol:
        return True
    if np.abs(a.A.min(0) - b.A.min(0)).max() > tol or np.abs(a.A.max(0) - b.A.max(0)).max() > tol:
        return False
    for p, q in ((a, b), (b, a)):
        for i in range(0, len(p), 64):                               # (most differ in the first few)
            if float(np.abs(q.distance(p.A[i:i + 64])[0]).max()) >= tol:
                return False
    return True


def _layers(meshes, lo, hi, keep, mouth, region=None) -> list:
    if not meshes:
        return []
    ends = [lo, *_steps(meshes, lo, hi), hi]
    known: dict = {}
    thin = max(THIN, (hi - lo) / HEIGHTS)

    def at(z):
        if z not in known:
            known[z] = Lines(outline(meshes, z, keep, mouth, region))
        return known[z]

    def fits(z0, z1, zm) -> bool:
        """The outline at ``zm`` is the one half way between those of ``z0`` and ``z1``, by its height."""
        a, b, m = at(z0), at(z1), at(zm)
        if not (len(a) and len(b) and len(m)):
            return len(a) == len(b) == len(m)
        if _same(a, b):
            return _same(a, m)
        f = (zm - z0) / (z1 - z0)
        for i in range(0, len(m), 64):
            q = m.A[i:i + 64]
            if float(np.abs((1.0 - f) * a.distance(q)[0] + f * b.distance(q)[0]).max()) > LEVEL_TOL:
                return False
        for i in range(0, len(a), 64):
            q = a.A[i:i + 64]
            if float(np.abs(m.distance(q)[0] - f * b.distance(q)[0]).max()) > LEVEL_TOL:
                return False
        return True

    def between(zs, out):
        """As few layers as go with the outlines at every height ``zs``."""
        z0, z1 = zs[0], zs[-1]
        if len(zs) > 2 and not all(fits(z0, z1, z) for z in zs[1:-1]):
            k = len(zs) // 2
            between(zs[:k + 1], out)
            between(zs[k:], out)
            return
        a, b = at(z0), at(z1)
        if len(a) or len(b):
            if not len(a) or not len(b) or _same(a, b):
                a = b = a if len(a) else b
            out.append(Layer(z0, z1, a, b))

    # an outline runs on evenly from one corner's height to the next: the heights in between need no look
    marks = np.unique(np.concatenate([np.round(P[np.unique(T), 2], 4) for P, T, *_d in meshes]
                                     + [np.round(d[:, :, 2].ravel() - THICK, 4) for _p, _t, *r in meshes for d in r]))
    def make(extra) -> list:
        out = []
        for z0, z1 in zip(ends[:-1], ends[1:]):
            e = min(0.004, (z1 - z0) / 4.0)
            some: list = []
            zs = [z0 + e]
            for z in marks[(marks > z0 + e + thin / 2.0) & (marks < z1 - e - thin / 2.0)].tolist():
                if z - zs[-1] >= thin:
                    zs.append(z)
            zs = sorted({*zs, z1 - e, *(z for z in extra if z0 + e < z < z1 - e)})
            between(zs, some)
            if some:
                if some[0].z0 == z0 + e:
                    some[0].z0 = z0
                if some[-1].z1 == z1 - e:
                    some[-1].z1 = z1
            out += some
        # one straight wall after another with the same outline is one wall
        slim: list = []
        for l in out:
            b = slim[-1] if slim else None
            if b is not None and b.straight and l.straight and abs(b.z1 - l.z0) < 1e-6 and _same(b.low, l.low):
                b.z1 = l.z1
            else:
                slim.append(l)
        return slim

    # what still sticks out between two heights looked at (a round rubbing strip, a fin) is looked at where it is widest
    out, extra = make(()), []
    V = np.unique(np.round(np.concatenate([P[np.unique(T)] for P, T, *_d in meshes]), 3), axis=0)
    V = V[(V[:, 2] > lo + 0.01) & (V[:, 2] < hi - 0.01)]
    if region is not None:
        V = V[((V[:, :2] >= region[0]) & (V[:, :2] <= region[1])).all(-1)]
    for _ in range(3):
        if not len(V) or not out:
            break
        gap = _distance(out, V)[0]
        V, gap = V[gap > STICKS], gap[gap > STICKS]
        new = []
        for i in np.argsort(-gap, kind="stable").tolist():
            z = float(V[i, 2])
            if len(new) >= 8:
                break
            if all(abs(z - o) > 0.03 for o in (*new, *extra)):
                new.append(z)
        if not new:
            break
        extra += new
        out = make(extra)
    return out


@dataclass
class Edges:
    """The sharp edges of an obstacle: ``P0`` – ``P1`` (S, 3) with the ways out ``na``, ``nb`` of the faces they join."""
    P0: np.ndarray
    P1: np.ndarray
    na: np.ndarray
    nb: np.ndarray

    def take(self, i):
        return Edges(self.P0[i], self.P1[i], self.na[i], self.nb[i])

    def near(self, p, r):
        """Numbers of those whose level distance to a point is less than ``r``."""
        if not len(self.P0):
            return np.zeros(0, np.int64)
        a, d = self.P0[:, :2], self.P1[:, :2] - self.P0[:, :2]
        w = p[:2] - a
        t = np.clip((w * d).sum(-1) / np.maximum((d * d).sum(-1), 1e-18), 0.0, 1.0)
        e = w - t[:, None] * d
        return np.flatnonzero((e * e).sum(-1) < r * r)


def _sloped(l: Layer, q, n2):
    """The ways out (M, 3) of a layer's side at places ``q`` (M, 2) on it with the level ways out ``n2``."""
    if l.straight:
        return np.column_stack([n2, np.zeros(len(n2))])
    s = (l.top.distance(q)[0] - l.low.distance(q)[0]) / max(l.z1 - l.z0, 1e-6)
    v = np.column_stack([n2, s])
    return v / np.sqrt((v * v).sum(-1))[:, None]


def _edges(layers, lo, hi) -> Edges:
    P0, P1, na, nb = [], [], [], []
    up = lambda k, s: np.broadcast_to([0.0, 0.0, s], (k, 3))
    at = lambda q, z: np.column_stack([q, np.full(len(q), z)])

    def add(a, b, c, d):
        if len(a):
            for lst, v in ((P0, a), (P1, b), (na, c), (nb, d)):
                lst.append(np.asarray(v, float))
    for i, l in enumerate(layers):
        # the upright ones: at every corner that sticks out
        for own, other, z, zo in ((l.low, l.top, l.z0, l.z1), (l.top, l.low, l.z1, l.z0)):
            k = np.flatnonzero(own.bend[:, 0] > 0.02)
            if not len(k):
                continue
            a = own.A[k]
            if l.straight:
                b = a
            else:
                d, w = other.distance(a)
                b = a - d[:, None] * w                               # the nearest place of the other outline
            add(at(a, z), at(b, zo), _sloped(l, a, own.bend[k, 1:]), _sloped(l, a, own.n[k]))
            if l.straight:
                break
        # the level ones: where a layer ends and the next does not go on
        for whole, z, sign in ((l.low, l.z0, -1.0), (l.top, l.z1, 1.0)):
            if (z <= lo + 1e-9 if sign < 0 else z >= hi - 1e-9):
                continue                                             # (cut off there by the band, no edge)
            own = whole.cut()
            j = i + int(sign)
            next_l = layers[j] if 0 <= j < len(layers) else None
            if next_l is not None and abs((next_l.z0 if sign > 0 else next_l.z1) - z) > 1e-6:
                next_l = None
            mid = (own.A + own.B) / 2.0
            side = _sloped(l, mid, own.n)
            if next_l is None:
                add(at(own.A, z), at(own.B, z), side, up(len(mid), sign))
                continue
            on = next_l.low if sign > 0 else next_l.top
            d = on.distance(mid)[0]
            free, flush = d > 0.01, np.abs(d) <= 0.01
            add(at(own.A, z)[free], at(own.B, z)[free], side[free], up(int(free.sum()), sign))
            if sign > 0 and flush.any():                             # the side goes on with another slope
                k = flush & (side[:, 2] < _sloped(next_l, mid, own.n)[:, 2] - 0.02)
                add(at(own.A, z)[k], at(own.B, z)[k], side[k], _sloped(next_l, mid, own.n)[k])
    c = lambda v: np.concatenate(v) if v else np.zeros((0, 3))
    return Edges(c(P0), c(P1), c(na), c(nb))


def _distance(layers, q, reach: float = 0.5):
    """``Obstacle.distance`` over ``layers`` (all of them, or the lines at hand of each)."""
    M = len(q)
    gap, way = np.full(M, np.inf), np.zeros((M, 3))
    z = q[:, 2]
    inside = []                                                      # (layer, which points are in it)
    for l in layers:
        on = (z > l.z0 - reach) & (z < l.z1 + reach)
        solid = np.zeros(M, bool)
        inside.append((l, solid))
        if not on.any() or not (len(l.low) or len(l.top)):
            continue
        i = np.flatnonzero(on)
        d, n = l.low.distance(q[i, :2])
        s = np.zeros(len(i))
        if not l.straight:
            d1, n1 = l.top.distance(q[i, :2])
            f = np.clip((z[i] - l.z0) / max(l.z1 - l.z0, 1e-9), 0.0, 1.0)
            both = np.isfinite(d) & np.isfinite(d1)
            s = np.where(both, (np.where(both, d1, 0.0) - np.where(both, d, 0.0)) / max(l.z1 - l.z0, 1e-9), 0.0)
            d, n = np.where(both, (1 - f) * np.where(both, d, 0.0) + f * np.where(both, d1, 0.0), np.minimum(d, d1)), \
                (1 - f)[:, None] * n + f[:, None] * n1
            n = n / np.maximum(np.sqrt((n * n).sum(-1)), 1e-9)[:, None]
        k = 1.0 / np.sqrt(1.0 + s * s)
        high, low = z[i] - l.z1, l.z0 - z[i]
        beside = (high <= 0.0) & (low <= 0.0)
        solid[i] = beside & (d < 0.0)
        side = np.where(beside & (d >= 0.0), d * k, np.inf)
        over = np.where((d < 0.0) & (high > 0.0), high, np.inf)
        under = np.where((d < 0.0) & (low > 0.0), low, np.inf)
        for g, v in ((side, np.column_stack([n * k[:, None], s * k])), (over, np.broadcast_to([0.0, 0.0, 1.0], (len(i), 3))),
                     (under, np.broadcast_to([0.0, 0.0, -1.0], (len(i), 3)))):
            better = g < gap[i]
            gap[i[better]], way[i[better]] = g[better], v[better]
        solid_i = i[solid[i]]
        if len(solid_i):
            sel = solid[i]
            gap[solid_i], way[solid_i] = (d * k)[sel], np.column_stack([n * k[:, None], s * k])[sel]
    # what is inside may be nearer to the top or the bottom than to a side
    any_in = np.zeros(M, bool)
    for _l, s in inside:
        any_in |= s
    for m in np.flatnonzero(any_in):
        k = next(k for k, (_l, s) in enumerate(inside) if s[m])
        for sign in (1, -1):
            j, end = k, None
            while True:
                l = layers[j]
                end = l.z1 if sign > 0 else l.z0
                j += sign
                if not 0 <= j < len(layers):
                    break
                nx = layers[j]
                if abs((nx.z0 if sign > 0 else nx.z1) - end) > 1e-6:
                    break
                if (nx.low if sign > 0 else nx.top).distance(q[m:m + 1, :2])[0][0] >= 0.0:
                    break
            depth = (end - z[m]) * sign
            # (a corner pressed far in sideways, by a ship on the other side, does not go over the top all at once)
            if depth < (-gap[m] if depth < DEEP else -0.3 * gap[m]):
                gap[m], way[m] = -depth, (0.0, 0.0, float(sign))
    return gap, way


# ---- the hits --------------------------------------------------------------------------------------------------------

@dataclass
class Contact:
    """Contacts between body ``a`` and body ``b`` (-1: an obstacle): the point, the way ``a`` is pushed, the gap, and how fast
    the obstacle moves there."""
    a: np.ndarray
    b: np.ndarray
    p: np.ndarray
    n: np.ndarray
    gap: np.ndarray
    v: np.ndarray


def _few(p, n, gap, most: int = 10):
    """Numbers of the contacts worth keeping: the nearest of each cluster, spread out."""
    order = np.argsort(gap, kind="stable")
    out: list = []
    for i in order:
        if all(((p[i] - p[j]) ** 2).sum() > 9e-4 or n[i] @ n[j] < 0.95 for j in out):
            out.append(int(i))
            if len(out) >= 3 * most:
                break
    if len(out) <= most:
        return np.array(out, np.int64)
    keep = out[:1]
    far = np.array([((p[i] - p[keep[0]]) ** 2).sum() for i in out])
    while len(keep) < most:
        k = int(np.argmax(far))
        keep.append(out[k])
        far = np.minimum(far, [((p[i] - p[out[k]]) ** 2).sum() for i in out])
    return np.array(sorted(keep), np.int64)


def _in_cone(o, na, nb, cos: float = 0.97):
    """Which directions ``o`` lie between ``na`` and ``nb`` (within 14 degrees)."""
    best = np.maximum((o * na).sum(-1), (o * nb).sum(-1))
    c = (na * nb).sum(-1)
    det = 1.0 - c * c
    a, b = (o * na).sum(-1), (o * nb).sum(-1)
    with np.errstate(divide="ignore", invalid="ignore"):
        x, y = (a - c * b) / det, (b - c * a) / det
        flat = np.sqrt(np.maximum(x * a + y * b, 0.0))               # how much of it lies in their plane
    return (best > cos) | ((det > 1e-6) & (x >= 0.0) & (y >= 0.0) & (flat > cos))


def _faces(V, loop, n, c, W, other, M, margin):
    """The face ``loop`` (corners of ``V``, normal ``n``, at ``c``) against the convex body ``other`` whose corners now lie
    at ``W`` and whose faces look along ``M``: its face that looks at it most, cut to size. (points, gaps)."""
    p = W[other.loop(int(np.argmin(M @ n)))]
    q = V[loop]
    for u, v in zip(q, np.roll(q, -1, axis=0)):
        if not len(p):
            break
        o = np.cross(v - u, n)                                       # out of the face, over this side of it
        size = math.sqrt(float(o @ o))
        if size < 1e-9:
            continue
        h = (p - u) @ (o / size)
        k = np.roll(h, -1)
        r = np.roll(p, -1, axis=0)
        out = []
        for i in range(len(p)):
            if h[i] <= 0.0:
                out.append(p[i])
            if (h[i] < 0.0 < k[i]) or (k[i] < 0.0 < h[i]):
                out.append(p[i] + (r[i] - p[i]) * (h[i] / (h[i] - k[i])))
        p = np.array(out).reshape(-1, 3)
    gap = p @ n - c
    near = gap < margin
    if not near.any():                                               # (a corner beside the face)
        p = W[[int(np.argmin(W @ n))]]
        return p, p @ n - c
    return p[near], gap[near]


class Hits:
    """``after=`` of ``Sim.frames``: bodies against obstacles and each other. ``shapes``: per body its points from the
    box's middle in the box's axes (None: the box). ``flow``: (x, y) m/s the water itself runs past the obstacles with,
    when the bodies' speeds are counted in the water (the app's vessel "Ahead"). ``held(t)``: bodies something else moves
    (yes / no per body, or their numbers): they push, nothing pushes them. ``each_other`` False: bodies pass through each other.

    Afterwards: ``log`` [(t, body, other's name, m/s)] of the hits, ``squeezed`` {body: (t, deepest m, names)},
    ``overlapping`` {(name, name)} that lay in each other at the start."""

    def __init__(self, sim, obstacles=(), shapes=None, flow=(0.0, 0.0), held=None, each_other: bool = True):
        self.sim, b = sim, sim.b
        n = len(b)
        self.names = list(b.names)
        self.obstacles = [o for o in obstacles if o]
        shapes = [None] * n if shapes is None else list(shapes)
        if len(shapes) != n:
            raise ValueError("%d bodies need %d shapes" % (n, n))
        self.shapes = []
        for i in range(n):
            pts = box(b.size[i]) if shapes[i] is None else np.asarray(shapes[i], float).reshape(-1, 3)
            self.shapes.append(shape(pts - b.cg[i]))
        self.radius = np.array([s.radius for s in self.shapes])
        self.flow = np.array([*flow, 0.0], float)
        self.held, self.each_other = held, each_other
        self.t = None
        self.log: list = []
        self.squeezed: dict = {}
        self.overlapping: set = set()
        self._through: set = set()                                   # pairs that pass through each other for now
        self._seen: set = set()                                      # pairs looked at before
        self._was_held = np.zeros(n, bool)
        self._last: dict = {}                                        # (body, other) -> when they last hit
        O = len(self.obstacles)
        self._from, self._room = np.zeros((O, n, 3)), np.full((O, n), -1.0)
        self._hand = [[None] * n for _ in range(O)]
        self._pairs, self._pairs_at = None, None

    # -- finding contacts --

    def _around(self, o, i, x):
        """The lines and edges of obstacle ``o`` round a place ``x`` (its own coordinates)."""
        ob, r = self.obstacles[o], self.radius[i] + NEAR
        inside = min(float(e.distance(x[None, :2])[0][0]) for l in ob.layers for e in (l.low, l.top) if len(e))
        if inside < 0.0:                                             # (over a wide quay: its nearest line is far off)
            r = 2.0 * r - inside
        layers = []
        for l in ob.layers:
            low = l.low.take(l.low.near(x[:2], r))
            layers.append(Layer(l.z0, l.z1, low, low if l.straight else l.top.take(l.top.near(x[:2], r))))
        self._hand[o][i] = (x.copy(), layers, ob.edges.take(ob.edges.near(x, r)))

    def _against(self, o, i, pos, R, P, Q, margin):
        """Contacts of body ``i`` with obstacle ``o`` at place ``P``, turn ``Q``: (points, pushes, gaps) in its coordinates."""
        s = self.shapes[i]
        x = Q.T @ (pos - P)
        T = Q.T @ R
        hand = self._hand[o][i]
        if hand is None or ((x - hand[0])[:2] ** 2).sum() > (NEAR - 0.5) ** 2:
            self._around(o, i, x)
            hand = self._hand[o][i]
        _x, layers, edges = hand
        V = s.V @ T.T + x
        gap, way = _distance(layers, V)
        k = gap < margin
        pts, pushes, gaps = [V[k]], [way[k]], [gap[k]]
        # its edges against the body: those that reach its sphere
        if len(edges.P0):
            a, d = edges.P0 - x, edges.P1 - edges.P0
            t = np.clip(-(a * d).sum(-1) / np.maximum((d * d).sum(-1), 1e-18), 0.0, 1.0)
            e = a + t[:, None] * d
            j = np.flatnonzero((e * e).sum(-1) < (s.radius + margin) ** 2)
            if len(j):
                a, d = a[j] @ T, d[j] @ T                            # in the body's axes
                # (only the stretch that can touch it: a long edge has no use for its far ends)
                long = np.sqrt((d * d).sum(-1))
                u = d / np.maximum(long, 1e-9)[:, None]
                mid = -(a * u).sum(-1)
                half = s.radius + 2.0 * margin
                lo, hi = np.clip(mid - half, 0.0, long), np.clip(mid + half, 0.0, long)
                p0, p1 = a + u * lo[:, None], a + u * hi[:, None]
                t0, t1, g0, g1, n = along_edges(p0, p1, s.N, s.c)
                out = -(n @ T.T)
                ok = (np.minimum(g0, g1) < margin) & _in_cone(out, edges.na[j], edges.nb[j])
                far = (t1 - t0) * (hi - lo) > 0.03
                for tt, g, sel in ((t0, g0, ok), (t1, g1, ok & far)):
                    c = p0[sel] + (p1 - p0)[sel] * tt[sel][:, None]
                    pts.append(c @ T.T + x)
                    pushes.append(out[sel])
                    gaps.append(g[sel])
        pts, pushes, gaps = np.concatenate(pts), np.concatenate(pushes), np.concatenate(gaps)
        if len(gaps) > 1:
            keep = _few(pts, pushes, gaps)
            pts, pushes, gaps = pts[keep], pushes[keep], gaps[keep]
        return pts, pushes, gaps

    def _between(self, i, j, pos, R, margin):
        """Contacts of two bodies: (points, pushes on i, gaps), from body i's centre."""
        a, b = self.shapes[i], self.shapes[j]
        T = R[i].T @ R[j]                                            # b's axes in a's
        d = R[i].T @ (pos[j] - pos[i])
        Vb = b.V @ T.T + d
        Nb = b.N @ T.T
        cb = b.c + Nb @ d
        # the face that keeps them farthest apart
        sa = (Vb @ a.N.T).min(0) - a.c
        sb = (a.V @ Nb.T).min(0) - cb
        ka, kb = int(np.argmax(sa)), int(np.argmax(sb))
        apart = max(float(sa[ka]), float(sb[kb]))
        if apart > margin:
            return None
        n = a.N[ka] if sa[ka] >= sb[kb] else -Nb[kb]                 # from a to b
        slack = abs(apart) + margin + 0.02
        top, low = float((a.V @ n).max()), float((Vb @ n).min())
        pts, pushes, gaps = [], [], []
        for V, E, N, c, h, sign in ((a.V, a.E, Nb, cb, a.V @ n - top, 1.0), (Vb, b.E, a.N, a.c, low - Vb @ n, -1.0)):
            e = E[np.maximum(h[E[:, 0]], h[E[:, 1]]) > -slack]
            if not len(e):
                continue
            p0, p1 = V[e[:, 0]], V[e[:, 1]]
            t0, t1, g0, g1, m = along_edges(p0, p1, N, c)
            ok = np.minimum(g0, g1) < margin
            far = (t1 - t0) * np.sqrt(((p1 - p0) ** 2).sum(-1)) > 0.03
            for tt, g, sel in ((t0, g0, ok), (t1, g1, ok & far)):
                pts.append(p0[sel] + (p1 - p0)[sel] * tt[sel][:, None])
                pushes.append(sign * m[sel])
                gaps.append(g[sel])
        if not pts:
            return None
        pts, pushes, gaps = np.concatenate(pts), np.concatenate(pushes), np.concatenate(gaps)
        if not len(gaps):
            return None
        if apart < 0.0:
            # no face keeps them apart: two edges that cross may
            m = np.unique(np.round(pushes[gaps < 0.0], 9), axis=0)
            m /= np.maximum(np.sqrt((m * m).sum(-1)), 1e-9)[:, None]
            room = (a.V @ m.T).min(0) - (Vb @ m.T).max(0) if len(m) else np.zeros(0)
            k = int(np.argmax(room)) if len(m) else 0
            if not len(m) or room[k] < apart + 0.001 - 0.02 * apart:
                # face on face: all contacts push the one way that takes them apart soonest. (Edge by edge, two equal
                # boxes in line would each find the other's side faces nearer, and push only sideways: task 0840c)
                on_a = sa[ka] >= sb[kb] - 0.001
                got = _faces(a.V, a.loop(ka), a.N[ka], a.c[ka], Vb, b, Nb, margin) if on_a else \
                    _faces(Vb, b.loop(kb), Nb[kb], cb[kb], a.V, a, a.N, margin)
                pts, gaps = got
                pushes = np.repeat((-a.N[ka] if on_a else Nb[kb])[None], len(gaps), 0)
            elif room[k] < 0.0:
                near = np.flatnonzero((pushes @ m[k] > 0.9999) & (gaps < 0.0))
                pts, gaps = pts[near], np.full(len(near), float(room[k]))
                pushes = np.repeat(m[k][None], len(near), 0)
        keep = _few(pts, pushes, gaps)
        return pts[keep] @ R[i].T, pushes[keep] @ R[i].T, gaps[keep]

    def _passes(self, key, gaps, names) -> bool:
        """A pair that lies in each other when first seen passes through until it is clear."""
        deep = float(gaps.min()) if len(gaps) else 1.0
        if key not in self._seen:
            self._seen.add(key)
            if deep < -DEEP:
                self._through.add(key)
                self.overlapping.add(names)
        elif key in self._through and deep > -SLOP:
            self._through.discard(key)
        return key in self._through

    def contacts(self, s, t: float, dt: float, held) -> Contact:
        """All contacts at time ``t`` that may close within ``dt``."""
        n = len(self.shapes)
        rows: list = []
        speed = np.sqrt(((s.vel + self.flow) ** 2).sum(-1)) + np.sqrt((s.turn ** 2).sum(-1)) * self.radius
        for o, ob in enumerate(self.obstacles):
            P, Q = ob.place(t)
            P1, Q1 = ob.place(t + dt)
            still = ob.path is None or (np.array_equal(P, P1) and np.array_equal(Q, Q1))
            x = (s.pos - P) @ Q
            due = np.sqrt(((x - self._from[o]) ** 2).sum(-1)) >= self._room[o]
            for i in np.flatnonzero(due & ~held):
                # how far it is from the box round the obstacle, then from its outlines
                xy, r = x[i, :2], self.radius[i]
                far = np.maximum(np.maximum(ob.box[0] - xy, xy - ob.box[1]), 0.0)
                far = math.sqrt(float(far @ far)) - r
                if far < 1.0:
                    far = min(math.hypot(max(min(float(e.distance(xy[None])[0][0]) for e in (y.low, y.top) if len(e)), 0.0),
                                         max(y.z0 - x[i, 2], x[i, 2] - y.z1, 0.0))
                              for y in ob.layers if len(y.low) or len(y.top)) - r
                if far > 1.0:
                    self._from[o, i], self._room[o, i] = x[i], far - 0.5
                    self._seen.add((i, o))
                    self._through.discard((i, o))
                    continue
                w = np.zeros(3)
                there = P1 + Q1 @ x[i] - s.pos[i] if not still else w
                margin = 0.03 + 1.5 * dt * (speed[i] + math.sqrt(float(there @ there)) / dt)
                if not still:
                    margin += 1.5 * float(np.abs(Q1 - Q).sum()) * r
                p, m, g = self._against(o, i, s.pos[i], s.R[i], P, Q, margin)
                if self._passes((i, o), g, (self.names[i], ob.name)) or not len(g):
                    continue
                v = np.zeros((len(g), 3)) if still else ((p @ Q1.T + P1) - (p @ Q.T + P)) / dt
                rows.append((np.full(len(g), i), np.full(len(g), -1 - o), p @ Q.T + P, m @ Q.T, g, v - self.flow))
        if self.each_other and n > 1:
            for i, j in self._near_pairs(s):
                if held[i] and held[j]:
                    continue
                d = s.pos[j] - s.pos[i]
                margin = 0.03 + 1.5 * dt * (math.sqrt(float(((s.vel[i] - s.vel[j]) ** 2).sum()))
                                            + float(np.sqrt((s.turn[i] ** 2).sum()) * self.radius[i])
                                            + float(np.sqrt((s.turn[j] ** 2).sum()) * self.radius[j]))
                key = (i, j, "body")
                if math.sqrt(float(d @ d)) > self.radius[i] + self.radius[j] + margin:
                    self._seen.add(key)
                    self._through.discard(key)
                    continue
                got = self._between(i, j, s.pos, s.R, margin)
                if self._passes(key, np.zeros(0) if got is None else got[2], (self.names[i], self.names[j])) or got is None:
                    continue
                p, m, g = got
                rows.append((np.full(len(g), i), np.full(len(g), j), p + s.pos[i], m, g, np.zeros((len(g), 3))))
        if not rows:
            return None
        return Contact(*(np.concatenate(c) for c in zip(*rows)))

    def _near_pairs(self, s) -> list:
        """Pairs of bodies near each other, looked up again when one has moved a metre."""
        if self._pairs is None or ((s.pos - self._pairs_at) ** 2).sum(-1).max() > 1.0:
            self._pairs_at = s.pos.copy()
            out = []
            for i in range(len(s.pos) - 1):
                d = s.pos[i + 1:] - s.pos[i]
                r = self.radius[i + 1:] + self.radius[i] + 3.0
                out += [(i, i + 1 + int(j)) for j in np.flatnonzero((d * d).sum(-1) < r * r)]
            self._pairs = out
        return self._pairs

    # -- pushing --

    def __call__(self, s, t: float) -> None:
        """After a step: ``s`` is changed."""
        n = len(self.shapes)
        dt = F.STEP if self.t is None else t - self.t
        self.t = t
        if not n or dt <= 0.0:
            return
        held = np.zeros(n, bool)
        got = None if self.held is None else self.held(t)
        if got is not None and len(got):
            held[np.asarray(got)] = True                             # (yes / no per body, or their numbers)
        for i in np.flatnonzero(self._was_held & ~held):             # just let go: looked at afresh
            self._seen = {k for k in self._seen if i not in (k[0], k[1] if len(k) == 3 else -1)}
            self._room[:, i] = -1.0
        self._was_held = held
        c = self.contacts(s, t, dt, held)
        if c is None:
            return
        # what is linked by contacts is worked out together, each group by itself
        group = np.arange(n)
        for a, b in {(int(a), int(b)) for a, b in zip(c.a, c.b) if b >= 0 and not held[a] and not held[b]}:
            ga, gb = group[a], group[b]
            group[group == max(ga, gb)] = min(ga, gb)
        # (a held body takes no push: a contact belongs to the other one's group)
        of = np.array([group[b] if b >= 0 and held[a] else group[a] for a, b in zip(c.a, c.b)])
        for g in np.unique(of):
            k = np.flatnonzero(of == g)
            mine = Contact(*(x[k] for x in (c.a, c.b, c.p, c.n, c.gap, c.v)))
            who = sorted({i for i in (*mine.a.tolist(), *mine.b.tolist()) if i >= 0 and not held[i]})
            before = s.vel[who].copy(), s.turn[who].copy()
            hit = self._solve(s, mine, dt, held)
            for _ in range(2):
                more = self._ahead(s, mine, t, dt)
                if more is None:
                    break
                s.vel[who], s.turn[who] = before
                mine = more
                hit = self._solve(s, mine, dt, held)
            self._apart(s, mine, held)
            self._note(mine, *hit, t)
        size = np.sqrt((s.turn ** 2).sum(-1))
        over = (size > F.W_MAX) & ~held
        s.turn[over] *= (F.W_MAX / size[over])[:, None]

    def _ahead(self, s, c: Contact, t, dt):
        """``c`` with the contacts added that show only where the bodies come to lie one step on: a corner that turns past
        the one it was nearest to, a light body thrown round. None: nothing would lie in anything."""
        rel = s.vel[c.a]
        u = np.where((c.b >= 0)[:, None], s.vel[np.maximum(c.b, 0)], c.v)
        spin = np.sqrt((s.turn ** 2).sum(-1)) * self.radius
        fast = np.sqrt(((rel - u) ** 2).sum(-1)) + spin[c.a] + np.where(c.b >= 0, spin[np.maximum(c.b, 0)], 0.0)
        if fast.max() < 1.0:
            return None
        rows = []
        for i, j in sorted({(int(a), int(b)) for a, b, f in zip(c.a, c.b, fast) if f >= 1.0}):
            on = [i, j] if j >= 0 else [i]
            pos = s.pos.copy()
            R = s.R.copy()
            pos[on] = s.pos[on] + s.vel[on] * dt
            R[on] = F._turned(s.R[on], s.turn[on] * dt)
            if j >= 0:
                got = self._between(i, j, pos, R, 0.0)
                if got is None:
                    continue
                p, m, g = got
                p = p + pos[i]
                v = np.zeros((len(g), 3))
            else:
                ob = self.obstacles[-1 - j]
                P, Q = ob.place(t)
                P1, Q1 = ob.place(t + dt)
                # (the bodies' own places are in the water, the obstacle's in the world: _solve takes the flow off too)
                p, m, g = self._against(-1 - j, i, pos[i] + self.flow * dt, R[i], P1, Q1, 0.0)
                v = ((p @ Q1.T + P1) - (p @ Q.T + P)) / dt - self.flow
                p, m = p @ Q1.T + P1 - self.flow * dt, m @ Q1.T
            k = g < -AHEAD
            if not k.any():
                continue
            p, m, g, v = p[k], m[k], g[k], v[k]
            at = p - pos[i]
            u = s.vel[i] + np.cross(s.R[i] @ s.turn[i], at) - v
            if j >= 0:
                u = u - s.vel[j] - np.cross(s.R[j] @ s.turn[j], p - pos[j])
            rows.append((np.full(len(g), i), np.full(len(g), j), at + s.pos[i], m, g - (u * m).sum(-1) * dt, v))
        if not rows:
            return None
        return Contact(*(np.concatenate(x) for x in zip((c.a, c.b, c.p, c.n, c.gap, c.v), *rows)))

    def _pull(self, s, c: Contact, held):
        b, K = self.sim.b, len(c.a)
        if s.water is None:
            A, ia = np.zeros((len(b), 6)), np.zeros((len(b), 3))
        else:
            A, ia = s.water[0], s.water[2]
        # three ways per contact: the push and two along the face
        side = F._cross(c.n, np.where(np.abs(c.n[:, :1]) < 0.7, [[1.0, 0.0, 0.0]], [[0.0, 1.0, 0.0]]))
        side /= np.sqrt((side * side).sum(-1))[:, None]
        D = np.stack([c.n, side, F._cross(c.n, side)], 1).reshape(-1, 3)                 # (3 K, 3)
        who = sorted({*c.a.tolist(), *(int(j) for j in c.b if j >= 0)})
        J = np.zeros((3 * K, 6 * len(who)))                          # speed at the contact from the bodies' speeds
        H = np.zeros((6 * len(who), 3 * K))                          # the bodies' speeds from the pushes
        v0 = np.zeros(6 * len(who))
        for q, i in enumerate(who):
            v0[6 * q:6 * q + 3] = s.vel[i]
            v0[6 * q + 3:6 * q + 6] = s.R[i] @ s.turn[i]
            for sign, on in ((1.0, c.a == i), (-1.0, c.b == i)):
                k = np.flatnonzero(np.repeat(on, 3))
                if not len(k):
                    continue
                arm = F._cross(c.p[k // 3] - s.pos[i], D[k])
                J[k, 6 * q:6 * q + 3], J[k, 6 * q + 3:6 * q + 6] = sign * D[k], sign * arm
                if held[i]:
                    continue
                m = len(k)
                H[6 * q:6 * q + 3, k] = sign * F._solve(np.full(m, b.mass[i]), np.repeat(A[i:i + 1], m, 0), D[k]).T
                H[6 * q + 3:6 * q + 6, k] = sign * s.R[i] @ ((arm @ s.R[i]) / (b.inertia[i] + ia[i])).T
        return who, D, J, H, v0

    def _solve(self, s, c: Contact, dt: float, held):
        """The speeds after the pushes. Gives which contacts were a hit, and how fast."""
        K = len(c.a)
        who, D, J, H, v0 = self._pull(s, c, held)
        W = J @ H
        fast = J @ v0 - (D * np.repeat(c.v, 3, 0)).sum(-1)
        vn = fast[0::3]
        # no nearer than the gap allows; a real hit comes back a little
        goal = np.where(c.gap > 0.0, -c.gap / dt, 0.0)
        hit = (vn < -BOUNCE_FROM) & (c.gap + vn * dt < 0.0)
        goal = np.where(hit, np.maximum(goal, -BOUNCE * vn), goal)
        L, tight = _pushes(W, fast, goal, FRICTION)
        dv = H @ L
        # the fastest there is; a hit makes nobody much faster. Where it would, there was as good as no room
        most = max([float(np.sqrt((c.v ** 2).sum(-1)).max())] + [
            float(np.sqrt((v0[6 * q:6 * q + 3] ** 2).sum()) + self.radius[i] * np.sqrt((v0[6 * q + 3:6 * q + 6] ** 2).sum()))
            for q, i in enumerate(who)])
        if not tight and any(float(np.sqrt(((v0 + dv)[6 * q:6 * q + 3] ** 2).sum())) > 2.0 * most + 0.3 for q in range(len(who))):
            L, tight = _pushes(W, fast, goal, FRICTION, GIVE)
            dv, tight = H @ L, True
        for q, i in enumerate(who):
            if held[i]:
                continue
            v, w = v0[6 * q:6 * q + 3] + dv[6 * q:6 * q + 3], v0[6 * q + 3:6 * q + 6] + dv[6 * q + 3:6 * q + 6]
            if tight:
                v = v * min(1.0, most / max(math.sqrt(float(v @ v)), 1e-12))
                w = w * min(1.0, most / self.radius[i] / max(math.sqrt(float(w @ w)), 1e-12))
            s.vel[i], s.turn[i] = v, s.R[i].T @ w
        return hit & (L[0::3] > 0.0), vn

    def _apart(self, s, c: Contact, held) -> None:
        """What they lie in each other goes out as a shift."""
        K = len(c.a)
        deep = np.maximum(-c.gap - SLOP, 0.0)
        if (deep > 0.0).any():
            who, _D, J, H, _v = self._pull(s, c, held)
            W = J @ H
            k = np.arange(0, 3 * K, 3)
            L2 = _pushes(W[np.ix_(k, k)], np.zeros(K), np.minimum(SOFT * deep, 0.02), None)[0]
            dx = H[:, k] @ L2
            for q, i in enumerate(who):
                if held[i]:
                    continue
                x, w = dx[6 * q:6 * q + 3], dx[6 * q + 3:6 * q + 6]
                x = x * min(1.0, 0.03 / max(float(np.sqrt((x * x).sum())), 1e-12))
                w = w * min(1.0, 0.03 / max(float(np.sqrt((w * w).sum())), 1e-12))
                s.pos[i] = s.pos[i] + x
                s.R[i] = F._turned(s.R[i][None], (s.R[i].T @ w)[None])[0]

    def _other(self, j) -> str:
        return self.names[j] if j >= 0 else self.obstacles[-1 - j].name

    def _note(self, c, hit, vn, t) -> None:
        for a, b in {(int(a), int(b)) for a, b in zip(c.a[hit], c.b[hit])}:
            if t - self._last.get((a, b), -1e9) > 0.25:
                self.log.append((t, a, self._other(b), -float(vn[hit & (c.a == a) & (c.b == b)].min())))
            self._last[(a, b)] = t
        for i in {int(x) for k in np.flatnonzero(c.gap < -SHOW) for x in (c.a[k], c.b[k]) if x >= 0}:
            # squeezed: something else pushes from the other side as well. How much room is missing: both sides together
            on = np.flatnonzero((c.a == i) | (c.b == i))
            way = np.where((c.a[on] == i)[:, None], c.n[on], -c.n[on])
            other = np.where(c.a[on] == i, c.b[on], c.a[on])
            against = (way @ way.T < -0.7) & (other[:, None] != other[None]) & (c.gap[on] < 0.0)[:, None] & (c.gap[on] < 0.0)
            if not against.any():
                continue
            both = np.where(against, -c.gap[on][:, None] - c.gap[on][None], 0.0)
            x, y = np.unravel_index(int(np.argmax(both)), both.shape)
            if both[x, y] > max(SHOW, self.squeezed.get(i, (0.0, 0.0))[1]):
                self.squeezed[i] = (self.squeezed[i][0] if i in self.squeezed else t, float(both[x, y]),
                                    sorted({self._other(int(other[x])), self._other(int(other[y]))}))


def _least(W, q, on=None, slack=None):
    """L >= 0 with ``W L + q`` >= 0 and one of the two 0 in every row: exactly, by trying which rows push (``on``: a first
    guess). Where no L does it (squeezed with no room), one that leaves the least, with pushes no larger than that takes.
    Also gives which rows push and whether there was no room."""
    K = len(q)
    s = 1.0 / np.sqrt(np.maximum(np.diag(W), 1e-15))
    M, p = W * s[:, None] * s, q * s
    M[np.arange(K), np.arange(K)] += slack or SLACK
    small = 1e-9 * max(float(np.abs(p).max()), 1e-12)
    on = np.zeros(K, bool) if on is None else on.copy()
    x = np.zeros(K)

    def solve():
        y = np.zeros(K)
        i = np.flatnonzero(on)
        if len(i):
            y[i] = np.linalg.solve(M[np.ix_(i, i)], -p[i])
        return y
    y = solve()
    if (y[on] <= 0.0).any():                                         # (a bad guess: from nothing)
        on[:] = False
        y = x
    x = y
    for _ in range(4 * K + 8):
        w = -(p + M @ x)
        w[on] = -np.inf
        k = int(np.argmax(w))
        if w[k] <= small:
            break
        on[k] = True
        while True:
            y = solve()
            bad = on & (y <= 0.0)
            if not bad.any():
                break
            i = np.flatnonzero(bad)
            f = x[i] / np.maximum(x[i] - y[i], 1e-300)
            j = i[int(np.argmin(f))]
            x = np.where(on, x + float(f.min()) * (y - x), 0.0)
            x[j] = 0.0
            on[j] = False
        x = y
    if slack is None and SLACK * float(x.max(initial=0.0)) > 1e-3 * float(np.abs(p).max(initial=0.0)):
        # pushes against each other that would grow for ever: the same with contacts that give a little
        return (*_least(W, q, None, GIVE)[:2], True)
    return x * s, on, False


def _pushes(W, fast, goal, friction, slack=None):
    """The pushes that bring the speeds ``fast + W L`` to at least ``goal``. With ``friction`` every third row is a push,
    the two after it slide along the face: the two kinds are worked out in turn until they no longer change. Also gives whether
    there was no room for that."""
    if friction is None:
        return _least(W, fast - goal)[::2]
    K = len(goal)
    L = np.zeros(3 * K)
    k = np.arange(0, 3 * K, 3)
    N, on = W[np.ix_(k, k)], None
    d = np.maximum(np.diag(W), 1e-15)
    slides = np.delete(np.arange(3 * K), k)
    for _ in range(ROUNDS):
        new, on, tight = _least(N, fast[k] + W[np.ix_(k, slides)] @ L[slides] - goal, on, slack)
        same = np.abs(new - L[k]).max() <= 1e-4 * np.abs(new).max()
        L[k] = new
        if same:
            break
        u = fast + W @ L
        for _ in range(3):
            for i in np.flatnonzero((L[k] > 0.0) | (L[k + 1] != 0.0) | (L[k + 2] != 0.0)) * 3:
                x, y = L[i + 1] - u[i + 1] / d[i + 1], L[i + 2] - u[i + 2] / d[i + 2]
                size, room = math.hypot(x, y), friction * L[i]
                if size > room:
                    x, y = x * room / size, y * room / size
                u += W[:, i + 1] * (x - L[i + 1]) + W[:, i + 2] * (y - L[i + 2])
                L[i + 1], L[i + 2] = x, y
    else:
        L[k] = _least(N, fast[k] + W[np.ix_(k, slides)] @ L[slides] - goal, on, slack)[0]
    return L, tight
