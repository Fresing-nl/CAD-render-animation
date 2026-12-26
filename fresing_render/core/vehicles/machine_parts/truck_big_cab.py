"""The cabs of the big forklifts and of the rough-ground one (task 0891c, group B): one round shell, its posts what is left between the openings, every
pane, seal and door gap laid on that same shell – so nothing stands beside the curve. Numbers of one cab: ``Cab``."""
from __future__ import annotations

import functools
import math
from dataclasses import dataclass

import numpy as np

from ..kit import part, weld
from ..machine_frame import Mount
from . import _lift as L
from ._lift import FLAT, FRONT, SIDE, TOP, K, Sd, bent, bolt, cross, ext, few, grown, m3, rbox, rect, revolve, slab, soft, tube, turned, unit

MOST = {"body": (33500, 8600, 850), "weight": (35000, 4900, 450), "cab": (26500, 6200, 850), "drive": (8000, 1900, 150), "wheel": (6200, 1230, 110),
        "tyre": (2800, 700, 90)}                                     # triangles: more for the large smooth castings, less for all the rest

ROUND = ("RIM", "LOCK RING", "HUB", "WHEEL NUT")                                 # … and a thinned rim is no longer round
WHOLE = ("STEP", "GAP", "SEAM", "DOOR", "LID", "COVER", "FENDER", "DECK PLATE", "SHIELD HOLE", "COUNTERWEIGHT", "SIDE COVER", "DECK BOX", "GRILLE", "TANK", "BOX", "FILTER")


# --------------------------------------------------------------------------------------------- true rounds
SMALL = .025                                                       # below this ``machine_kit``'s quick round does
def _step(f, P, v, e=2e-4):
    """How fast a body's distance grows there, along each axis."""
    n = len(P)
    w = f(np.concatenate([P + np.eye(3)[i] * e for i in range(3)]))
    return np.stack([(w[i * n:(i + 1) * n] - v) / e for i in range(3)], 1)


def _true(fa, fb, a, b, P, r):
    """Inside both, the edge round with ``r`` at whatever angle the two meet. ``machine_kit._round`` takes them as square: where they are not, its round bends,
    goes flat and bends again. Its bend begins at half and is strongest in the middle."""
    out = np.maximum(a, b)
    if r <= 0:
        return out
    k = np.nonzero((np.minimum(a, b) > -1.6 * r) & (out > -1.2 * r) & (out < .5 * r + .012))[0]
    if not len(k):
        return out
    Q = P[k]
    ga, gb = _step(fa, Q, a[k]), _step(fb, Q, b[k])
    la, lb = np.maximum(np.linalg.norm(ga, axis=1), .3), np.maximum(np.linalg.norm(gb, axis=1), .3)
    u, v = a[k] / la + r, b[k] / lb + r
    c = np.clip(np.einsum("ij,ij->i", ga, gb) / la / lb, -.55, .985)          # (never sharper: where a wall is thinner than the round, or a body has its own crease inside, it would dig holes)
    i = (u - c * v > 0) & (v - c * u > 0) & (np.maximum(u, v) > 0) & (la < 1.7) & (lb < 1.7)          # (steeper: a jump deep inside one of them)
    u, v, c = u[i], v[i], c[i]
    m = np.sqrt((u * u + v * v - 2 * c * u * v) / (1 - c * c))
    wide = np.arccos(c)
    t = np.arccos(np.clip(v / m, -1, 1)) / wide
    out[k[i]] = m * (1 - (wide / (2 * math.pi)) ** 2 * np.sin(math.pi * np.clip(t, 0, 1)) ** 2) - r
    return out


def _near(b, P, r):
    """``b`` near its box; far from it only how far the box is – where the round does not reach that far."""
    return b.by(P) if r < .05 else b(P)


def meet(a, b, r=.004):
    """What lies in both, the new edge a true round."""
    if r < SMALL:
        return K.meet(a, b, r)
    return Sd(lambda P: _true(a.f, b.f, a(P), _near(b, P, r), P, r), np.maximum(a.lo, b.lo), np.minimum(a.hi, b.hi))


def less(a, b, r=.004):
    """``a`` without ``b``."""
    if r < SMALL:
        return K.less(a, b, r)
    def f(P):
        return _true(a.f, lambda Q: -b.f(Q), a(P), -_near(b, P, r), P, r)
    return Sd(f, a.lo, a.hi)


def join(a, b, r=.004):
    """Both, the hollow corner between them filled with ``r``."""
    if r < SMALL:
        return K.join(a, b, r)
    def f(P):
        return -_true(lambda Q: -a.f(Q), lambda Q: -b.f(Q), -a(P), -_near(b, P, r), P, r)
    return Sd(f, np.minimum(a.lo, b.lo) - r * .3, np.maximum(a.hi, b.hi) + r * .3)


def _shut(p) -> bool:
    """Whether a body's skin closes, and is a solid to whoever measures it."""
    u, i = np.unique(p.V.round(5), axis=0, return_inverse=True)
    T = i.reshape(-1)[p.T]
    T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
    e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1)
    n = np.unique(e, axis=0, return_counts=True)[1]
    if (n == 1).sum() > 9 or (n > 2).any() and not K.close():        # (a pinch of two skins shows nowhere; what is measured is the level "near")
        return False
    if K.close() or (n == 1).any():                                               # a triangle of no size was left out: nobody sees it, and it is put back where it matters
        return True
    w, T = np.unique(T, return_inverse=True)
    return m3.Manifold(m3.Mesh(np.array(u[w], np.float32), np.array(T.reshape(-1, 3), np.uint32))).status() == m3.Error.NoError


def mended(f, p):
    """The body with a point on every edge that dives through it (what is drawn even leaves such an edge alone: it takes it for a corner's)."""
    _u, i, j = np.unique(p.V.round(6), axis=0, return_index=True, return_inverse=True)
    V, T = p.V[i], j.reshape(-1)[p.T]
    N, was = K._way(f, V)[0], len(V)
    for _ in range(4):
        E, of = K._edges(T)
        if len(of) * 3 != 2 * len(E):
            break
        a, b = V[E[:, 0]], V[E[:, 1]]
        L = np.linalg.norm(b - a, axis=1)
        w = np.flatnonzero((np.abs(f((a + b) / 2)) > .0022) & (L > .010))
        P = (a[w] + b[w]) / 2
        for _i in range(6):
            g, v = K._way(f, P)
            P = P - g * np.clip(v, -.012, .012)[:, None]
        g, v = K._way(f, P)
        ok = (np.abs(v) < .0006) & (np.linalg.norm(P - (a[w] + b[w]) / 2, axis=1) < .45 * L[w])
        w, P, g = w[ok], P[ok], g[ok]
        if not len(w):
            break
        new = np.full(len(E), -1)
        new[w] = len(V) + np.arange(len(w))
        V, N = np.concatenate([V, P]), np.concatenate([N, g])
        m = new[of]
        q = np.concatenate([T[:, :1], m[:, :1], T[:, 1:2], m[:, 1:2], T[:, 2:], m[:, 2:]], 1)      # each triangle with its new points in turn
        out = [T[(m < 0).all(1)]]
        for r in q[(m >= 0).any(1)]:
            r = [k for k in r if k >= 0]
            while len(r) > 2:                                         # the shortest cut first
                n = len(r)
                d = [np.linalg.norm(V[r[k - 1]] - V[r[(k + 1) % n]]) for k in range(n)]
                for k in np.argsort(d):
                    x, y, z = V[r[k - 1]], V[r[k]], V[r[(k + 1) % n]]
                    if n == 3 or np.linalg.norm(np.cross(y - x, z - x)) > 1e-9:
                        break
                out.append(np.array([[r[k - 1], r[k], r[(k + 1) % n]]]))
                r.pop(k)
        T = np.concatenate(out)
    if len(V) == was:
        return p
    p = K.part(p.name, p.mat, V, K._flip(f, V, T, N, 2), 40, p.node)
    g, _v = K._grad(f, p.V)                                          # the light as in ``K.cast``
    n = np.linalg.norm(g, axis=1, keepdims=True)
    g = g / np.maximum(n, 1e-9)
    ok = (n[:, 0] > .7) & (np.einsum("ij,ij->i", g, p.N) > .60)
    p.N[ok] = g[ok]
    return p


def cast(name, mat, f, h=.009, node="body", tol=1.0, even=None):
    """``machine_kit.cast``; further off with calmer triangles, and drawn again a little finer when evening them out has torn the skin."""
    if K.light() or mat == "castiron":
        return K.cast(name, mat, f, h, node, tol, even)
    if even:                                                # paint the light runs along: evened to the end, then thinned by what the shine needs
        from . import truck_small_hidden as H
        for k in (1.0, .94, 1.07):
            p = H.skin(name, mat, f, h * k, most=.00038 if K.close() else .0006)
            if _shut(p):
                p.node = node
                return p
    even = even if K.close() or not even else 3.0
    tol = tol if K.close() or name not in ("COUNTERWEIGHT", "SIDE COVER", "DECK BOX", "CAB") else tol * (1.8 if name == "COUNTERWEIGHT" else 3.0)
    for k, e in ((1.0, even), (.94, even), (1.07, even), (.88, even), (1.0, 0)):
        p = K.cast(name, mat, f, h * k, node, tol, e)
        if _shut(p):
            break
    return mended(f, p) if K.close() and even else p


def drawn(kind, most=24):
    """As ``_lift.drawn``, with the limits of this file."""
    def wrap(fn):
        kept = {}

        @functools.wraps(fn)
        def make(v):
            key = (v.key(), v.level)
            m = kept.get(key)
            if m is None:
                was, K.DETAIL[0] = K.DETAIL[0], v.level
                old, L.LEVEL[0] = L.LEVEL[0], "light" if v.level == "light" else "near"
                try:
                    with L.flats_keep():
                        m = L.Sheet(v)
                        fn(m, v)
                        names = WHOLE + (ROUND if kind in ("wheel", "tyre") and v.level != "light" else ())
                        if v.level == "near":                                                          # the cab's own shell keeps its share: lamps stand on it
                            shell = K.fewer([p for p in m.parts if p.name == "CAB"], 900)
                            m.parts, names = [p for p in m.parts if p.name != "CAB"] + shell, (*names, "CAB")
                        whole = [p for p in m.parts if any(w in p.name for w in names)]                # thinned, a plate full of holes falls apart
                        rest = MOST[kind][("close", "near", "light").index(v.level)] - K.triangles(whole)
                        m.parts = whole + K.fewer([p for p in m.parts if not any(w in p.name for w in names)], rest)
                finally:
                    K.DETAIL[0], L.LEVEL[0] = was, old
                while len(kept) >= most:
                    kept.pop(next(iter(kept)))
                kept[key] = m
            return L.Model(list(m.parts), None, list(m.lamps), doors=dict(m.doors), boxes=list(m.boxes), far=list(m.far), logo=list(m.logo), steer=m.steer)
        return make
    return wrap


WALL = .052                                                          # how deep the posts are


@dataclass(frozen=True)
class Cab:
    x0: float                                                        # its back, its front, at the floor
    x1: float
    z0: float                                                        # its underside, its roof
    z1: float
    half: float                                                      # half its width at the sill
    lean: float = .07                                                # each side comes in by this much up to the roof
    rake: float = .24                                                # the windscreen's top lies this much further back
    back: float = .05                                                # the rear wall's top lies this much further forward
    bow: float = .10                                                 # how far the front bulges
    round_: float = .16                                              # the front corners, seen from above
    sill: float = .42                                                # the glass begins this high above the floor (at the doors)
    front: float = .22                                               # … and in front
    door: tuple = (-.62, .24)                                        # the door, as shares of the length from the front … (see ``places``)
    roof: float = .10                                                # the roof's edge
    mat: str = "blackpaint"
    panel: str = "blackpaint"                                        # below the glass
    grid: bool = False                                               # bars before the windscreen's upper part and over the roof
    split: float = .5                                                # where the door ends: share of the cab's length from its back
    bars: int = 0


@functools.lru_cache(256)
def _fair(pts, off, step, bow):
    return L.faired(pts, off, step, bow=bow)


def fair(pts, off=.003, step=.012, bow=False):
    """``faired``, each line worked out once: the same line is asked for by every piece it bounds."""
    return _fair(tuple((round(float(a), 5), round(float(b), 5)) for a, b in pts), off, step, bow)


# --------------------------------------------------------------------------------------------- things laid on a bent skin
def hit(f: Sd, at, way, far=5.0):
    """Where a line from ``at`` along ``way`` first meets the body -> (place, the way out there). As ``machine_kit.hit``, in a few large steps: these
    skins are bent by more than one rule, and small steps never come to rest on them."""
    at, w = np.asarray(at, float), unit(*way)
    a, b = 0.0, far
    for n in (240, 24, 24, 24):
        s = np.linspace(a, b, n)
        d = f(at + s[:, None] * w)
        i = np.flatnonzero(d <= 0)
        k = int(i[0]) if len(i) else int(np.argmin(d))
        a, b = s[max(k - 1, 0)], s[k] if len(i) else s[min(k + 1, n - 1)]
    p = at + (a + b) / 2 * w
    e = 5e-4
    g = np.array([float((f((p + q)[None]) - f((p - q)[None]))[0]) for q in np.eye(3) * e])
    return p, unit(*g)


def net(outline, h):
    """A flat outline as an even net of triangles, so that it can be bent."""
    c = outline if isinstance(outline, m3.CrossSection) else cross(outline)
    q = np.concatenate(c.to_polygons())
    lo, hi = q.min(0), q.max(0)
    nx, nz = (max(1, int(np.ceil(s / h))) for s in hi - lo)
    xs, zs = np.linspace(lo[0], hi[0], nx + 1), np.linspace(lo[1], hi[1], nz + 1)
    Vs, Ts, n = [], [], 0
    for a, b in zip(xs[:-1], xs[1:]):
        col = c ^ m3.CrossSection([[(a, lo[1] - 1), (b, lo[1] - 1), (b, hi[1] + 1), (a, hi[1] + 1)]])
        for d, e in zip(zs[:-1], zs[1:]):
            p = (col ^ m3.CrossSection([[(a - 1, d), (b + 1, d), (b + 1, e), (a - 1, e)]])).to_polygons()
            if p:
                Ts.append(np.asarray(m3.triangulate(p), int) + n), Vs.append(np.concatenate(p))
                n += len(Vs[-1])
    V, T = weld(np.pad(np.concatenate(Vs), ((0, 0), (0, 1))), np.concatenate(Ts), 1e-6)
    return V[:, :2], T


def skin(name, mat, f: Sd, outline, frame, way, up=0.0, h=.05, node="body"):
    """An outline drawn in ``frame``'s plane, thrown along ``way`` (1 or -1 of the frame's third axis) onto the body ``f``, ``up`` metres above its skin."""
    V2, T = net(outline, h if K.close() else h * 2 if not K.light() else .3)
    w = np.asarray(frame, float)[:, 2]
    far = max(f.lo @ w, f.hi @ w) if way > 0 else min(f.lo @ w, f.hi @ w)
    P = V2 @ np.asarray(frame, float)[:, :2].T + w * (far + way * .02)
    e = 4e-4
    G = lambda Q: np.stack([(f(Q + d) - f(Q - d)) / (2 * e) for d in np.eye(3) * e], 1)              # noqa: E731
    for _ in range(60):
        d = f(P) - up
        if np.abs(d).max() < 2e-5:
            break
        P = P - way * np.clip(d, -.2, .2)[:, None] * w * .9
    N = G(P)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    c = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    if (c * N[T].mean(1)).sum() < 0:
        T = T[:, ::-1]
    p = part(name, mat, P, T, 60, node)
    if len(p.V) == len(P):
        p.N = N
    return p


def ring_of(outline, out, in_):
    return cross(grown(outline, out)) - cross(grown(outline, -in_))


def pane(m, name, f, outline, frame, way, deep=.016, h=.05, glass="pane"):
    """A pane set back in its opening, its rubber round it, the black print at its edge."""
    o = grown(outline, .004)
    m.add(skin(name + " GLASS", glass, f, o, frame, way, -deep, h))
    if K.light():
        return
    m.add(skin(name + " SEAL", "seal", f, ring_of(outline, .008, .010), frame, way, .0025, h))
    if K.close():
        m.add(skin(name + " PRINT", "frit", f, ring_of(outline, -.012, .030), frame, way, -deep + .0008, h))


def solid(f: Sd, h, tol, even):
    """A smooth body as a mesh that can be cut."""
    k, t = K.FINE[K.DETAIL[0]]
    V, T = K.nets(f, h * k)
    me = m3.Manifold(m3.Mesh64(V, T.astype(np.uint64))).simplify(t * tol).to_mesh64()
    V, T = np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts, int)
    if even:
        V, T = K.evened(f, V, T, 2.0 if K.close() else 4.0, 4 if K.close() else 2, even if K.close() else 3.0)
    return m3.Manifold(m3.Mesh64(np.array(V, float), np.array(T, np.uint64)))


def cut_skin(name, mat, f: Sd, cuts, wall=None):
    """A thin-walled skin with openings cut out clean: the skin itself stays as calm as it was before (a rounding along every opening costs three times the
    triangles, and the rubber lies over it)."""
    wall = wall or WALL
    M = solid(f, .012, 2.0, 1.0) - solid(f.grown(-wall), .020, 5.0, 0)
    for c in cuts:
        M = M - c
    me = M.to_mesh64()
    p = part(name, mat, np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts, int), 40, "body")
    g, _v = K._grad(f, p.V)
    g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
    d = np.einsum("ij,ij->i", g, p.N)
    p.N[np.abs(d) > .60] = (g * np.sign(d)[:, None])[np.abs(d) > .60]
    return p


# --------------------------------------------------------------------------------------------- the shell
def hull_of(o: Cab) -> Sd:
    """The cab's outside as one body."""
    side = soft([(o.x0, o.z0), (o.x1 - .10, o.z0), (o.x1, o.z0 + .16), (o.x1 - .01, o.z0 + .30), (o.x1 - o.rake - .035, o.z1 - .018), (o.x0 + o.back + .42, o.z1 + .012), (o.x0 + o.back + .035, o.z1 - .012), (o.x0 + .01, o.z0 + .6)],
                [.02, .10, .10, .5, .15, .8, .10, .5])
    H = o.half
    R = o.round_
    n = 21
    ys = np.linspace(-H, H, n)
    fx = o.x1 - o.bow * (np.abs(ys) / H) ** 2
    plan = soft([(o.x0, -H), *[(x, y) for x, y in zip(fx, ys)], (o.x0, H)], [.07, R, *[0] * (n - 2), R, .07])
    zt = o.z1 + .3
    t = o.lean / (o.z1 - o.z0 - .2)
    face = soft([(-H, o.z0 - .2), (H, o.z0 - .2), (H, o.z0 + .2), (H - t * (zt - o.z0 - .2), zt), (-H + t * (zt - o.z0 - .2), zt), (-H, o.z0 + .2)], [0, 0, 1.2, 0, 0, 1.2])
    # the plan's front goes back with the windscreen: sheared along x with the height
    P_ = ext(plan, TOP, o.z0 - 1, o.z1 + 1, 0)
    sh = o.rake / (o.z1 - .10 - o.z0 - .30)

    def back(P):
        q = P.copy()
        zz = np.maximum(P[:, 2] - o.z0 - .30, 0)
        s = np.clip((P[:, 0] - (o.x0 + .3)) / max(o.x1 - o.x0 - .5, .2), 0, 1)
        q[:, 0] = P[:, 0] + sh * zz * s
        return q
    S, F = ext(side, SIDE, -3, 3, 0), ext(face, FRONT, -9, 9, 0)
    a = Sd(lambda P: P_.f(back(P)), [o.x0, -H, o.z0], [o.x1, H, o.z1 + .02])
    b = K.meet(Sd(S.f, [o.x0, -H, o.z0], [o.x1, H, o.z1 + .02]), a, o.roof)
    return K.meet(b, F, o.roof * 1.0)


def openings(o: Cab) -> dict:
    """The openings: name -> (outline, frame, which way it looks)."""
    zb, zt = o.z0 + o.sill, o.z1 - .115
    p = .036                                                         # half a post
    L_ = o.x1 - o.x0
    xd = o.x0 + L_ * o.split                                         # the door's rear edge
    slope = o.rake / (o.z1 - .10 - o.z0 - .30)
    fx = lambda z: o.x1 - o.bow - .055 - slope * max(z - o.z0 - .30, 0) - .012                      # noqa: E731  (the front post's rear edge)
    door = soft([(xd + p, zb + .02), (fx(zb) - .03, zb - .13), (fx(zt) - .03, zt), (xd + p, zt)], [.05, .06, .07, .05])
    quarter = soft([(o.x0 + .085, zb + .06), (xd - p, zb + .02), (xd - p, zt), (o.x0 + o.back + .115, zt)], [.05, .05, .05, .08])
    H = o.half - .062
    ht = lambda z: H - o.lean * (z - o.z0) / (o.z1 - o.z0) - .012                                   # noqa: E731
    zf = o.z0 + o.front
    front = soft([(-ht(zf) + .03, zf), (ht(zf) - .03, zf), (ht(zt) - .03, zt - .035), (-ht(zt) + .03, zt - .035)], .07)
    zr = o.z0 + max(o.sill + .10, .5)
    rear = soft([(-ht(zr) + .03, zr), (ht(zr) - .03, zr), (ht(zt) - .03, zt), (-ht(zt) + .03, zt)], .06)
    xr0, xr1 = o.x0 + o.back + .16, o.x1 - o.rake - .20
    roof = soft([(xr0, -ht(zt) + .06), (xr1, -ht(zt) + .06), (xr1, ht(zt) - .06), (xr0, ht(zt) - .06)], .06)
    return {"DOOR": (door, SIDE, 1), "QUARTER": (quarter, SIDE, 1), "WINDSCREEN": (front, FRONT, 1), "REAR": (rear, FRONT, -1), "ROOF": (roof, TOP, 1)}


def door_edge(o: Cab):
    """The door's outline: over the sill's whole height, to the front post."""
    xd = o.x0 + (o.x1 - o.x0) * o.split
    slope = o.rake / (o.z1 - .10 - o.z0 - .30)
    fx = lambda z: o.x1 - o.bow - .055 - slope * max(z - o.z0 - .30, 0) + .012                      # noqa: E731
    return soft([(xd, o.z0 + .035), (fx(o.z0) - .02, o.z0 + .035), (fx(o.z0 + .3), o.z0 + .30), (fx(o.z1 - .085), o.z1 - .085), (xd, o.z1 - .085)], [.05, .08, .3, .07, .05])


def shell(m, o: Cab):
    """The shell with its openings, panes, door gaps, handles, hinges. -> the hull, for what is laid on it."""
    f = hull_of(o)
    W = openings(o)
    if K.light():
        s = f
        m.add(cast("CAB", o.mat, s, .03, tol=1.0))
        for n, (q, F, w) in W.items():
            if n == "ROOF" and not o.bars:
                continue
            for y in ((1, -1) if F is SIDE else (w,)):
                m.add(skin("CAB GLASS", "glass", f, q, F, y, .004))
        return f
    cuts = []
    for n, (q, F, w) in W.items():
        far = {"DOOR": (.12, 2), "QUARTER": (.12, 2), "WINDSCREEN": (o.x0 + (o.x1 - o.x0) * .45, o.x1 + 1), "REAR": (o.x0 - 1, o.x0 + o.back + .30), "ROOF": (o.z1 - .20, o.z1 + 1)}[n]
        for a, b in ((far, (-far[1], -far[0])) if F is SIDE else (far,)):
            M = m3.Manifold.extrude(cross(grown(q, -.004)), b - a).translate((0, 0, a))
            cuts.append(M.transform(np.concatenate([np.asarray(F, float), np.zeros((3, 1))], 1)))
    m.add(cut_skin("CAB", o.mat, f, cuts))
    for n, (q, F, w) in W.items():
        for y in ((1, -1) if F is SIDE else (w,)):
            pane(m, n, f, q, F, y, .003, .085)
    # ---- the door: its gap, black all round, its handle and hinges
    d = door_edge(o)
    for y in (1, -1):
        m.add(skin("DOOR GAP", "dark", f, ring_of(d, .0035, .0035), SIDE, y, .0006, .06))
        m.add(few(skin("DOOR SEAL", "seal", f, ring_of(d, .013, -.0045), SIDE, y, .0010, .10)))
        xd = o.x0 + (o.x1 - o.x0) * o.split
        for z in (o.z0 + .22, o.z1 - .32):
            p, n = hit(f, (xd - .004, y * 2, z), (0, -y, 0))
            F, at = L.against(p, n)
            m.add(*[L.laid(q, (F, at)) for q in (slab("HINGE", "blackpaint", rect(-.055, -.030, .055, .030, .010, 3), FLAT, -.002, .008, .002), tube("HINGE PIN", "blackpaint", [(0, -.036, .010), (0, .036, .010)], .0085, 12), *few([q for a in (-.036, .036) for q in bolt((a, 0, .008), (0, 0, 1), .009)]))])
        xh = o.x1 - o.bow - .15
        p, n = hit(f, (xh, y * 2, o.z0 + o.sill - .22), (0, -y, 0))
        F, at = L.against(p, n)
        m.add(*[L.laid(q, (F, at)) for q in handle(y)])
    # ---- the roof's gutter: a line all round, and the wiper before the driver
    m.add(few(rubber_foot(o)))
    wiper(m, o, f)
    return f


def handle(y):
    """A pull handle over its hollow, with a lock."""
    return [slab("DOOR HOLLOW", "dark", rect(-.075, -.030, .075, .030, .024, 3), FLAT, -.002, .0010, 0), slab("DOOR HOLLOW", "plastic", rect(-.083, -.038, .083, .038, .028, 3), FLAT, -.002, .005, 0, holes=[rect(-.072, -.027, .072, .027, .022, 3)]),
            slab("DOOR HANDLE", "plastic", rect(-.070, .002, .070, .024, .010, 4), FLAT, .004, .020, .006), revolve("DOOR LOCK", "chrome", [(0, .006), (.009, .006), (.011, .003), (.011, 0)], 16, "z").moved(t=(-y * .100, 0, 0))]


def rubber_foot(o):
    """The rubber blocks the cab stands on."""
    return [turned("CAB MOUNT", "rubber", [(0, 0), (.052, 0), (.045, -.020), (.052, -.040), (0, -.040)], 22).moved(L.UP, (x, s * (o.half - .16), o.z0 + .002)) for x in (o.x0 + .14, o.x1 - .34) for s in (1, -1)]


def wiper(m, o, f, node="body"):
    """A wiper lying across the windscreen, its motor's cap at the foot."""
    if not m.near:
        return
    z0 = o.z0 + o.front - .035
    a, n = hit(f, (o.x1 + 1, .05, z0), (-1, 0, 0))
    pts = [a + n * .020]
    for t in (.35, .7, 1.0):
        p, q = hit(f, (o.x1 + 1, .05 + .30 * t, z0 + .46 * t), (-1, 0, 0))
        pts.append(p + q * .022)
    m.add(tube("WIPER ARM", "blackpaint", np.array(pts), .0065, 8, node, spline=3), revolve("WIPER CAP", "plastic", [(0, .034), (.018, .034), (.022, .028), (.024, 0)], 20, "z").moved(L.against(a, n)[0], a, node=node))
    c = pts[2]
    B = []
    for t in np.linspace(-1, 1, 7):
        y, z = c[1] - .10 * t * .2, c[2] + .27 * t
        p, q = hit(f, (o.x1 + 1, y, z), (-1, 0, 0))
        B.append(p - q * .004)
    m.add(tube("WIPER BLADE", "rubber", np.array(B) + n * .006, .008, 6, node, spline=2))


# --------------------------------------------------------------------------------------------- inside, and on its outside
def lean_(ps, f=.55):
    """What one sees through a pane, in fewer triangles: the cab keeps its own for the shell."""
    return [K.thinned(p, f) if len(p.T) > 60 else p for p in (ps if isinstance(ps, (list, tuple)) else [ps])]


def dash(m, o: Cab, z=None):
    """A low dash under the windscreen, following the front."""
    z = z or o.z0 + o.front + .02
    f = hull_of(o).grown(-WALL - .004)
    b = meet(f, ext(soft([(o.x1 - .46, z - .30), (o.x1 + .2, z - .30), (o.x1 + .2, z), (o.x1 - .30, z), (o.x1 - .46, z - .10)], [.02, 0, 0, .05, .05]), SIDE, -2, 2, 0), .012)
    m.add(cast("DASH", "plastic", b, .014, tol=2.5))


def fit_out(m, o: Cab, k=1.0):
    """Seat, wheel, pedals, console, screen, mat, a coat hook's worth of what one sees through the glass."""
    x = o.x0 + (o.x1 - o.x0) * .40
    z = o.z0 + WALL
    m.add(rbox("SEAT BOX", "plastic", (.46, .44, .17), (x, 0, z + .085), .02, 3), lean_(L.seat((x, 0, z + .165), 0, k)))
    xw = x + .46
    m.add(L.wheel_column((xw, 0, z + .73), 0, .62 if o.x1 - x > .8 else .5))
    m.steer = ((xw, 0.0, z + .73), tuple(unit(-.5, 0, .866).tolist()))
    if m.light:
        return
    dash(m, o)
    m.add(lean_(L.mat_of(x + .24, o.x1 - .20, -o.half + .14, o.half - .14, z)), lean_(L.pedals((xw + .22, -.02, z + .012), 0)), lean_(L.armrest((x, 0, z + .165), 0)))
    m.add(rbox("CONSOLE", "plastic", (.62, .17, .46), (x + .02, -o.half + .16, z + .23), .035, 2), rbox("CONSOLE", "plastic", (.50, .12, .34), (x - .04, o.half - .13, z + .17), .03, 2))
    p = (o.x1 - .34, -.36, z + .78)
    m.add(L.screen(p, (-1, .45, .12), .22, .15, (o.x1 - .32, -.40, z + .50)))
    m.add(few([L.turned("CUP", "white", [(0, .10), (.036, .10), (.030, 0), (0, 0)], 20).moved(L.UP, (x + .18, -o.half + .16, z + .46))]))


def mirror(m, at, to, node="body", w=.17, h=.28, arm=()):
    """A mirror on its arm: a round-edged housing, the glass set in it."""
    F = L.against(at, to)
    ps = [slab("MIRROR", "plastic", rect(-w / 2, -h / 2, w / 2, h / 2, .035, 5), FLAT, -.045, 0, .016), slab("MIRROR GLASS", "chrome", rect(-w / 2 + .010, -h / 2 + .010, w / 2 - .010, h / 2 - .010, .028, 5), FLAT, 0, .0012, 0)]
    m.add(*[L.laid(p, F).moved(node=node) for p in ps])
    if len(arm):
        m.add(tube("MIRROR ARM", "blackpaint", bent(arm, .05, 6), .010, 10 if m.close else 6, node))


def mirrors(m, o: Cab, f, z=None, reach=.30):
    if m.light:
        return
    z = z or o.z1 - .42
    for s in (1, -1):
        slope = o.rake / (o.z1 - .10 - o.z0 - .30)
        x = o.x1 - o.bow - .075 - slope * (z + .20 - o.z0 - .3)
        p, _n = hit(f, (x, s * 2, z + .20), (0, -s, 0))
        out = p[1] + s * reach
        mirror(m, (x + .06, out, z + .02), (-1, -s * .30, 0), arm=[p, (x + .06, out, z + .20), (x + .075, out, z + .02)])
        m.add(rbox("MIRROR FOOT", "blackpaint", (.05, .016, .05), p + [0, s * .004, 0], .004, 1))


def roof_mounts(o: Cab) -> dict:
    """Where lamps stand on its roof, on the roof's own bow."""
    f, out = hull_of(o), {}
    for i, x, h in (("roof_front", o.x1 - o.rake - .145, o.half - o.lean - .12), ("roof_rear", o.x0 + o.back + .10, o.half - o.lean - .14)):
        zs = [hit(f, (x, y, o.z1 + .5), (0, 0, -1), 1.5)[0][2] for y in (0.0, h - .05)]
        out[i] = Mount((x, 0.0, round(float(min(zs)) - .002, 4)), half=h)
    return out


def roof_bars(m, o: Cab, n=7, wide=None):
    """A guard over the glass roof: bars along, on two cross pieces."""
    y = (wide or o.half - o.lean) - .10
    xa, xb = o.x0 + o.back + .13, o.x1 - o.rake - .17
    z = o.z1 + .032
    m.add(*(rbox("ROOF GUARD", "blackpaint", (.045, 2 * y + .04, .035), (x, 0, z), .008, 2 if m.near else 0) for x in (xa, xb)))
    m.add(*(rbox("ROOF GUARD BAR", "blackpaint", (xb - xa, .014, .040), ((xa + xb) / 2, q, z + .004), .004, 1 if m.near else 0) for q in np.linspace(-y, y, n if m.near else 3)))


def front_grid(m, o: Cab, f, n=9):
    """Bars before the windscreen: what falls off a load does not come through it."""
    zt, zb = o.z1 - .09, o.z0 + o.front + .02
    ys = np.linspace(-1, 1, n if m.near else 4) * (o.half - .17)
    ring = []
    for y in ys:
        P = []
        for z in np.linspace(zb, zt, 5):
            p, q = hit(f, (o.x1 + 1, y, z), (-1, 0, 0))
            P.append(p + q * .055)
        ring.append((P[0], P[-1]))
        m.add(tube("SCREEN GRID", "blackpaint", np.array(P), .0085, 8 if m.close else 5, spline=2))
    for k in (0, 1):
        m.add(tube("SCREEN GRID", "blackpaint", np.array([r[k] for r in ring]), .013, 10 if m.close else 6, spline=2))
    if m.near:
        for y in (ys[0], ys[-1], 0):
            for z in (zb, zt):
                p, q = hit(f, (o.x1 + 1, y, z), (-1, 0, 0))
                m.add(tube("GRID FOOT", "blackpaint", [p - q * .004, p + q * .056], .011, 8))


def sun_wiper_lamps(m, o: Cab, f, names=("work_a", "work_b")):
    """Two work lamps at the roof's front edge."""
    for s, i in ((1, names[0]), (-1, names[1])):
        x = o.x1 - o.rake - .20
        L.work(m, i, (x + .10, s * (o.half - o.lean - .16), o.z1 + .065), (1, s * .15, -.45))
