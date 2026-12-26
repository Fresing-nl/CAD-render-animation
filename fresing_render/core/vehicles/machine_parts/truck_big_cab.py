"""The cabs of the big forklifts and of the rough-ground one (task 0891c, group B): one round shell, its posts what is left between the openings, every
pane, seal and door gap laid on that same shell – so nothing stands beside the curve. Numbers of one cab: ``Cab``."""
from __future__ import annotations

import functools
import math
from dataclasses import dataclass, replace

import numpy as np

from ..kit import Door, Part, part, weld
from ..machine_frame import Mount
from . import _lift as L
from . import truck_big_skin as B
from . import truck_small_hidden as H
from ._lift import FLAT, FRONT, SIDE, TOP, K, Sd, bent, bolt, cross, ext, few, grown, m3, rbox, rect, revolve, soft, tube, turned, unit

MOST = {"body": (30300, 6900, 850), "weight": (24600, 4200, 900), "cab": (30000, 6600, 850), "drive": (7000, 1900, 150), "wheel": (7300, 1540, 110),
        "tyre": (3000, 700, 90)}                                     # triangles: more for the large smooth castings, less for all the rest

ROUND = ("RIM", "LOCK RING", "HUB", "WHEEL NUT")                                 # … and a thinned rim is no longer round
WHOLE = ("STEP", "GAP", "SEAM", "DOOR", "LID", "COVER", "FENDER", "DECK PLATE", "SHIELD HOLE", "COUNTERWEIGHT", "SIDE COVER", "DECK BOX", "GRILLE", "TANK", "BOX", "FILTER", "LETTERS", "LIFTING EYE", "EDGE MARK", "HANDRAIL", "DECK EDGE")

CALM = ("COUNTERWEIGHT", "SIDE COVER", "DECK BOX", "FENDER", "CAB", "SEAT", "DASH", "CONSOLE", "COWL", "HOOD", "BONNET", "GUARD")          # drawn as light as they may be: thinned by a share, their shine breaks up


LIMIT = {k: (a * 13 // 10, b * 15 // 10, c) for k, (a, b, c) in MOST.items()}          # what the frame may thin to: ``drawn`` keeps to MOST itself, by what is small


def lean(o, tol=.0007):
    """An outline with no more points than its bends need."""
    return np.asarray(max(cross(o).simplify(tol).to_polygons(), key=len))


def slab(name, mat, outline, frame, w0, w1, r=.003, node="body", holes=(), seg=None, both=True, angle=42):
    """``machine_kit.slab``; further off drawn with few points from the start: thinned afterwards, its edges break up in the light."""
    if K.DETAIL[0] == "near":
        outline, holes, seg, r = lean(outline, .0012), [lean(h, .0012) for h in holes], 1, 0 if r <= .005 else r
    return K.slab(name, mat, outline, frame, w0, w1, r, node, holes, seg, both, angle)


def thin(parts, most):
    """The small things of a piece thinned until they fit: the ones with the most triangles most."""
    for f in (.75, .6, .5, .5):
        n = K.triangles(parts)
        if n <= most:
            break
        parts = [K.thinned(p, f) if len(p.T) > 60 else p for p in sorted(parts, key=lambda p: -len(p.T))]
    return parts

FAR_OFF = ("WORK LAMP CUP", "DOOR LOCK", "HINGE PIN", "GRID FOOT", "COVER LOCK", "WIPER CAP", "FENDER GRIP", "HINGE", "PEDAL", "STEERING KNOB", "MIRROR FOOT", "FLOOR MAT")
LESS = ("SEAT BELLOWS", "DOOR HANDLE", "DOOR SEAL", "DOOR LOCK", "HINGE", "ROOF GUARD BAR", "SEAT BOX", "GUARD FOOT", "DOOR HOLLOW", "ROOF GUARD", "CAB PEDESTAL")          # small and dark: thinned with the rest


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


def wide(outline, frame, w0, w1) -> Sd:
    """An outline pushed along, its ends square, whose distance is right far outside too: ``machine_kit.ext`` knows it only to 10 cm beyond the outline's box, and a
    hollow corner with a larger round begins with a kink there."""
    o = K._Outline(np.asarray(outline, float))
    F = np.asarray(frame, float)
    S = ext(outline, frame, w0, w1, 0)

    def flat(p):
        d = o(p)
        i = np.flatnonzero(d > .055)
        if len(i):
            q = p[i]
            c = np.clip(q, o.lo + .035, o.lo + (o.n - 1) * o.g - .035)
            for _ in range(4):                                       # the nearest place on the line, looked for from close by
                v = o(c)
                g = np.stack([o(c + e) - o(c - e) for e in np.eye(2) * 4e-4], 1)
                g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
                on = c - g * v[:, None]
                w = q - on
                r = np.linalg.norm(w, axis=1)
                c = on + w * (np.minimum(r, .05) / np.maximum(r, 1e-9))[:, None]
            d[i] = r
        return d

    def f(P):
        q = P @ F
        return np.maximum(flat(q[:, :2]), np.maximum(q[:, 2] - w1, w0 - q[:, 2]))
    return Sd(f, S.lo, S.hi)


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
    if K.light() and mat == "body":                          # read as finely as the others and left with few points: a coarse grid crumples it
        p = B.skin(name, mat, f, .020, 0, .0065)
        if _shut(p):
            p.node = node
            return p
    if K.light() or mat == "castiron":
        return K.cast(name, mat, f, h, node, tol, even)
    if even:                                                # paint the light runs along: evened to the end, then thinned by what the shine needs
        for k, rounds in ((1.0, 8), (1.0, 5), (.94, 4)):         # (where two flats meet in a sharp hollow there is always something left to divide, and at last it folds)
            p = B.skin(name, mat, f, (.0055 if K.close() else .0090) * k, rounds, .00032 if K.close() else {"COUNTERWEIGHT": .0013, "DECK BOX": .0013, "DASH": .0025}.get(name, .0009))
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
                        m.parts = [p for p in m.parts if p is not None]
                        if v.level == "light":                       # nothing hides the driver's place: ``kit.light_only`` goes by the name
                            m.parts = [replace(p, name=p.name.replace("SEAT", "CHAIR").replace("STEERING WHEEL", "HAND WHEEL")) for p in m.parts]
                        names = WHOLE + (ROUND if kind in ("wheel", "tyre") and v.level != "light" else ())
                        if v.level != "light":
                            names = (*names, *CALM)
                        if v.level == "near":                        # what nobody sees from there: a lamp is a bright dot, not a cup
                            m.parts = [p for p in m.parts if p.name not in FAR_OFF]
                        whole = [p for p in m.parts if any(w in p.name for w in names) and p.name not in LESS]                # thinned, a plate full of holes falls apart
                        rest = MOST[kind][("close", "near", "light").index(v.level)] - K.triangles(whole)
                        other = [p for p in m.parts if not any(w in p.name for w in names) or p.name in LESS]
                        m.parts = whole + (thin if v.level == "near" else K.fewer)(other, rest)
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
    e = 6e-3 if name.split()[-1] in ("GLASS", "SEAL", "PRINT", "GAP") else 4e-4        # (on a cab: its outline is a line of short pieces, their ways out taken together)
    G = lambda Q: np.stack([(f(Q + d) - f(Q - d)) / (2 * e) for d in np.eye(3) * e], 1)              # noqa: E731
    for _ in range(60):
        d = f(P) - up
        if np.abs(d).max() < 2e-5:
            break
        P = P - way * np.clip(d, -.2, .2)[:, None] * w * .9
    else:
        if np.abs(f(P) - up).max() > .004:                             # it hangs over the body's edge: a piece that does not lie on it is not drawn
            return None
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


def cut_skin(name, mat, o, f, cuts, wall=None, door=None):
    """The cab's thin-walled skin with its openings cut out clean: the rows of ``shell_net``, the light on them exactly as before the cut (a rounding along
    every opening costs three times the triangles, and the rubber lies over it). ``door``: the outline of the left door, which becomes a piece of its own.
    -> the shell, the door."""
    V, T, N = shell_net(o, f)
    out = m3.Manifold(m3.Mesh64(np.concatenate([V, N], 1), T.astype(np.uint64))).as_original()
    U, S, M = shell_net(o, f, -(wall or WALL), .55 if K.close() else .8, 4)
    in_ = m3.Manifold(m3.Mesh64(np.concatenate([U, -M], 1), S.astype(np.uint64))).as_original()
    b = out - in_
    for c in cuts:
        b = b - c
    if door is None:
        return [_light(name, mat, b, out, in_)]
    return [_light(name, mat, b - _to_left(grown(door, .0035)), out, in_), _light("CAB DOOR", mat, b ^ _to_left(grown(door, -.0035)), out, in_)]


def _to_left(outline):
    """All that lies behind an outline seen from the side, on the machine's left."""
    F = np.concatenate([np.asarray(SIDE, float), np.zeros((3, 1))], 1)
    c = m3.Manifold.extrude(cross(outline), 9)
    return (c if np.asarray(SIDE, float)[1, 2] > 0 else c.translate((0, 0, -9))).transform(F)


def _light(name, mat, b, out, in_):
    """A cut skin as a part: what was there keeps its light, what the cut made is flat."""
    me = b.to_mesh64()
    Q, T = np.asarray(me.vert_properties), np.asarray(me.tri_verts, int)
    at, who = np.asarray(me.run_index, int) // 3, np.asarray(me.run_original_id)
    V, N, Ts, n = [], [], [], 0
    for a, z, k in zip(at[:-1], at[1:], who):
        if z <= a:
            continue
        i, t = np.unique(T[a:z], return_inverse=True)
        t = t.reshape(-1, 3)
        if k in (out.original_id(), in_.original_id()):              # what was there keeps its light, what the cut made is flat
            v, g = Q[i, :3], Q[i, 3:6]
        else:
            q = part(name, mat, Q[i, :3], t, 40)
            v, t, g = q.V, q.T, q.N
        V.append(v), N.append(g), Ts.append(t + n)
        n += len(v)
    V, N, T = (np.concatenate(q) for q in (V, N, Ts))
    a = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1)
    return Part(name, mat, V, T[a > 1e-10], N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9))


# --------------------------------------------------------------------------------------------- the shell
def _from(z, z0, w=.16):
    """How far above ``z0``, begun in a long arc and not in a crease."""
    u = z - z0
    return np.where(u > w, u, np.where(u < -w, 0.0, (u + w) ** 2 / (4 * w)))


@functools.lru_cache(64)
def plan_of(o: Cab, step=.008):
    """Its outline from above at the sill: flat sides, a bowed front, four corners whose bend grows and fades."""
    H = o.half
    ys = np.linspace(-H, H, 61)
    c = K.cross([(o.x0, -H), *[(o.x1 - o.bow * (y / H) ** 2, y) for y in ys], (o.x0, H)])
    back = max(.12, o.roof + .045)
    r = max(min(o.round_, H * .6), back + .01)
    rnd = lambda a, r: a.offset(-r, K.m3.JoinType.Round, circular_segments=240).offset(r, K.m3.JoinType.Round, circular_segments=240)      # noqa: E731
    half = lambda a, b: K.cross([(a, -9), (b, -9), (b, 9), (a, 9)])   # noqa: E731
    m = (o.x0 + o.x1) / 2 - .1
    P = max(((rnd(c, r) ^ half(m, 99)) + (rnd(c, back) ^ half(-99, m + 1e-4))).to_polygons(), key=len)
    d = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1)
    run = np.concatenate([[0], np.cumsum(d)])
    n = int(run[-1] / .004)
    Q = np.concatenate([P, P[:1]])
    at = np.arange(n) * run[-1] / n
    Z = np.interp(at, run, Q[:, 0]) + 1j * np.interp(at, run, Q[:, 1])
    f = np.fft.fftfreq(n, run[-1] / n)
    Z = np.fft.ifft(np.fft.fft(Z) * np.exp(-2 * (math.pi * f * .022) ** 2))      # evened over a few centimetres: the bend no longer jumps where an arc begins
    k = max(1, int(round(step / .004)))
    return np.stack([Z.real, Z.imag], 1)[::k]


def leans(o: Cab):
    """(the roof's height at x, how far the front leans back a metre, the back forward, the sides in)"""
    x1 = o.x0 + o.back + .42
    top = lambda x: o.z1 + .012 - np.where(x < x1, .05 * (x1 - x), .030 / max(o.x1 - o.rake - x1 - .04, .2) * (x - x1)) - .0016 * np.exp(-((x - x1) / .06) ** 2)      # noqa: E731
    return top, o.rake / (o.z1 - .40 - o.z0), (o.back + .03) / (o.z1 - o.z0 - .6), o.lean / (o.z1 - o.z0 - .2)


def hull_of(o: Cab) -> Sd:
    """The cab's outside as one body: its plan drawn upwards, leaning in on all four sides, so that every corner stays one round from the sill to the roof."""
    H, r = o.half, o.roof
    plan = ext(plan_of(o), TOP, o.z0 - 9, o.z1 + 9, 0)
    top, rake, rear, side = leans(o)

    def f(P):
        z = P[:, 2]
        s = np.clip((P[:, 0] - o.x0 - .15) / max(o.x1 - o.x0 - .40, .2), 0, 1)
        s = s * s * (3 - 2 * s)
        a = plan.f(np.stack([P[:, 0] + rake * _from(z, o.z0 + .30) * s - rear * _from(z, o.z0 + .6) * (1 - s), P[:, 1] * H / (H - side * _from(z, o.z0 + .2)), z], 1))
        b = np.maximum(z - top(P[:, 0]), o.z0 - z)
        u, v = np.maximum(a + r, 0), np.maximum(b + r, 0)             # one round, floor and roof, as ``shell_net`` draws it
        m = np.sqrt(u * u + v * v)
        return np.where((u > 0) & (v > 0), m * (1 - .0625 * (2 * u * v / np.maximum(m * m, 1e-12)) ** 2) - r, np.maximum(a, b))
    return Sd(f, [o.x0, -H, o.z0], [o.x1, H, o.z1 + .02])


def _along(o: Cab, turn):
    """Where the rows' points stand on its outline: in even turns of ``turn`` degrees, on a flat side far apart -> (places in metres along it, the outline's table)."""
    P = plan_of(o, .004)
    d = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1)
    t = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    out = np.stack([t[:, 1], -t[:, 0]], 1) / np.linalg.norm(t, axis=1, keepdims=True)
    run = np.concatenate([[0], np.cumsum(d)])
    a = np.unwrap(np.arctan2(out[:, 1], out[:, 0]))
    bend = np.degrees(np.abs(np.roll(a, -1) - a)) % 360
    bend = np.minimum(bend, 360 - bend)
    per = bend / d
    kind = np.where(per < 4, 0, np.where(per < 60, 1, 2))
    cut = [k for k in range(len(P)) if kind[k] != kind[k - 1]]
    at = []
    for a, b in zip(cut, cut[1:] + [cut[0] + len(P)]):
        w = np.arange(a, b) % len(P)
        L_ = d[w].sum()
        n = max(1, math.ceil(bend[w].sum() / turn - .3), math.ceil(L_ / (.35 if K.close() else .7) - .2))
        at.append(run[a] + np.arange(n) * L_ / n)
    return np.concatenate(at) % run[-1], (run, np.concatenate([P, P[:1]]), np.concatenate([out, out[:1]]))


def shell_net(o: Cab, f: Sd, off=0.0, fine=1.0, k=None):
    """The cab's skin as rows all round it, from the middle of its floor to the middle of its roof: they follow the bends, so few triangles are smooth ones.
    ``off`` = metres out of ``f``'s surface. Gives points, triangles and the ways out."""
    r, e, H = o.roof, .02, o.half
    s, (run, P, O) = _along(o, (7.5 if K.close() else 18) / fine)
    top, rake, rear, side = leans(o)

    def at(s, w):                                                    # the surface: ``s`` along the outline, ``w`` 0 … 5 up: floor, round, wall, round, roof
        s = s % run[-1]
        p, u = (np.stack([np.interp(s, run, Q[:, i]) for i in (0, 1)], 1) for Q in (P, O))
        c = np.clip(np.where(w < 2.5, 2 - w, w - 3), 0, 1) * math.pi / 2
        big = r / (1 - .0625 * np.sin(2 * c) ** 2)
        d = r - big * np.cos(c) + e * np.clip(np.where(w < 2.5, 1 - w, w - 4), 0, 1)
        low = w < 2.5
        z = np.where(low, o.z0 + r - big * np.sin(c), 0)
        X = p - u * d[:, None]
        x = X[:, 0].copy()
        for _ in range(12):                                          # leaning in: what stands at ``x`` came from ``X``
            zt = top(x)
            zw = np.where(w <= 2, z, np.where(w < 3, o.z0 + r + (w - 2) * (zt - r - o.z0 - r), zt - r + big * np.sin(c)))
            q = np.clip((x - o.x0 - .15) / max(o.x1 - o.x0 - .40, .2), 0, 1)
            q = q * q * (3 - 2 * q)
            x += .8 * (X[:, 0] - (x + rake * _from(zw, o.z0 + .30) * q - rear * _from(zw, o.z0 + .6) * (1 - q)))
        return np.stack([x, X[:, 1] * (H - side * _from(zw, o.z0 + .2)) / H, zw], 1)
    k = k or int(round((8 if K.close() else 4) * fine))
    h = o.z1 - o.z0 - 2 * r
    wall = np.concatenate([np.arange(.10, .80 - r, .09 if K.close() else .22), np.linspace(.86 - r, h, 4 if K.close() else 2)[:-1]]) / h
    ws = np.concatenate([[0], 1 + np.arange(k + 1) / k, 2 + wall, 3 + np.arange(k + 1) / k, [5]])
    n, m = len(s), len(ws)
    A, B = np.tile(s, m), np.repeat(ws, n)
    V = at(A, B)
    a, b = at(A + .006, B) - at(A - .006, B), at(A, np.minimum(B + .04, 5)) - at(A, np.maximum(B - .04, 0))
    N = np.cross(a, b)
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    mid = np.array([(o.x0 + o.x1) / 2, 0.0])
    for q, inner in ((0, (.75, .35, 0)), (m - 1, (.75, .35, 0))):     # and on to the middle, below and above
        R = V[q * n:(q + 1) * n]
        for u in inner:
            W = R[:1] * 0 + [*mid, 0] if u == 0 else np.concatenate([mid + (R[:, :2] - mid) * u, R[:, 2:]], 1)
            W[:, 2] = top(W[:, 0]) if q else o.z0
            g = K._grad(f, W)[0]
            V, N = np.concatenate([V, W]), np.concatenate([N, g / np.linalg.norm(g, axis=1, keepdims=True)])
    i, j = np.arange(n), (np.arange(n) + 1) % n
    b0 = n * m                                                        # floor: two rings and a point, then the roof's
    t0 = b0 + 2 * n + 1
    order = [b0 + n, b0, *(q * n for q in range(m)), t0, t0 + n]
    T = []
    for p, q in zip(order[:-1], order[1:]):                          # of a quad's two diagonals the one the light lies along
        a, b, c, d = p + i, p + j, q + j, q + i
        lean = lambda s, t: np.abs(np.einsum("ij,ij->i", V[t] - V[s], N[s] - N[t]))      # noqa: E731
        one = lean(a, c) <= lean(b, d)
        T += [np.where(one[:, None], np.stack([a, b, c], 1), np.stack([a, b, d], 1)), np.where(one[:, None], np.stack([a, c, d], 1), np.stack([b, c, d], 1))]
    T += [np.stack([b0 + n + j, b0 + n + i, 0 * i + b0 + 2 * n], 1), np.stack([t0 + n + i, t0 + n + j, 0 * i + t0 + 2 * n], 1)]
    return V + N * off, np.concatenate(T), N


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


def shell(m, o: Cab, doors="closed"):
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
            M = m3.Manifold.extrude(cross(grown(q, -.004)).simplify(.0006 if K.close() else .004), b - a).translate((0, 0, a))
            cuts.append(M.transform(np.concatenate([np.asarray(F, float), np.zeros((3, 1))], 1)))
    d = door_edge(o)
    cab, leaf = cut_skin("CAB", o.mat, o, f, cuts, door=d)
    m.add(cab)
    for n, (q, F, w) in W.items():
        for y in ((1, -1) if F is SIDE else (w,)):
            if n == "DOOR" and y > 0:
                continue
            pane(m, n, f, q, F, y, .003, .085)
    # ---- the door: its gap, black all round, its handle and hinges
    n0 = len(m.parts)
    m.add(leaf)
    pane(m, "DOOR", f, W["DOOR"][0], SIDE, 1, .003, .085)
    m.add(skin("DOOR SEAL", "seal", f, ring_of(d, .013, .013), SIDE, 1, -WALL + .004, .06))          # behind its gap; what it closes on
    m.parts[-1].node, own = "body", m.parts.pop()
    for y in (1, -1):
        if y < 0:
            _hung(m, m.parts[n0:], o, d, doors)
            m.add(own, skin("DOOR GAP", "dark", f, ring_of(d, .0035, .0035), SIDE, y, .0006, .06))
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


def _hung(m, ps, o, d, doors):
    """The left door on its hinges: all its pieces, turned about them when it stands open."""
    xd = o.x0 + (o.x1 - o.x0) * o.split
    a = np.array((xd - .006, o.half + .010, (o.z0 + o.z1) / 2))
    Q = L.turn_z(DOOR)
    for p in ps:
        p.node = "door_fl"
    if doors == "open":
        n0 = len(m.parts) - len(ps)
        m.parts[n0:] = [replace(p.moved(Q, a - Q @ a), node="door_fl") for p in ps]
    m.doors["door_fl"] = Door(tuple(a.tolist()), "z", DOOR)


DOOR = 78.0                                                          # degrees it opens


def handle(y):
    """A pull handle over its hollow, with a lock."""
    return [slab("DOOR HOLLOW", "dark", rect(-.075, -.030, .075, .030, .024, 3), FLAT, -.002, .0010, 0), slab("DOOR HOLLOW", "plastic", rect(-.083, -.038, .083, .038, .028, 3), FLAT, -.002, .005, 0, holes=[rect(-.072, -.027, .072, .027, .022, 3)]),
            slab("DOOR HANDLE", "plastic", rect(-.070, .002, .070, .024, .010, 4), FLAT, .004, .020, .006), revolve("DOOR LOCK", "chrome", [(0, .006), (.009, .006), (.011, .003), (.011, 0)], 16, "z").moved(t=(-y * .100, 0, 0))]


def rubber_foot(o):
    """The rubber blocks the cab stands on."""
    return [turned("CAB MOUNT", "rubber", [(0, 0), (.052, 0), (.045, -.020), (.052, -.040), (0, -.040)], 12).moved(L.UP, (x, s * (o.half - .16), o.z0 + .002)) for x in (o.x0 + .14, o.x1 - .34) for s in (1, -1)]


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


def seat(m, at, k=1.0):
    """The sprung seat, its cushions and shell in only the triangles their shine needs."""
    ps = L.seat(at, 0, k)
    if m.light:
        return ps
    from . import truck_small_place as P_
    skin_ = ("SEAT CUSHION", "SEAT BACK")
    out = [L._scaled(p, np.eye(3) * k, at) for p in P_.cushions(m.close)]
    if not m.close:
        out = [H.sleeked(p, .004, 5.9) for p in out]
    for p in ps:
        if p.name not in skin_:
            out.append(H.sleeked(p, .0002 if m.close else .0015, 3 if m.close else 5.9) if p.name.startswith("SEAT") and p.name != "SEAT BELLOWS" and len(p.T) > 60 else lean_(p)[0])
    return out


def dash(m, o: Cab, z=None):
    """A low dash under the windscreen, following the front."""
    z = z or o.z0 + o.front + .02
    f = hull_of(o).grown(-WALL - .004)
    b = meet(f, ext(soft([(o.x1 - .46, z - .30), (o.x1 + .2, z - .30), (o.x1 + .2, z), (o.x1 - .30, z), (o.x1 - .46, z - .10)], [.02, 0, 0, .06, .06]), SIDE, -2, 2, 0), .024)
    m.add(cast("DASH", "plastic", b, .008 if m.close else .010, even=1))


def fit_out(m, o: Cab, k=1.0):
    """Seat, wheel, pedals, console, screen, mat, a coat hook's worth of what one sees through the glass."""
    x = o.x0 + (o.x1 - o.x0) * .40
    z = o.z0 + WALL
    m.add(rbox("SEAT BOX", "plastic", (.46, .44, .17), (x, 0, z + .085), .02, 3 if m.close else 1), seat(m, (x, 0, z + .165), k))
    xw = x + .46
    m.add(L.wheel_column((xw, 0, z + .73), 0, .62 if o.x1 - x > .8 else .5))
    m.steer = ((xw, 0.0, z + .73), tuple(unit(-.5, 0, .866).tolist()))
    if m.light:
        return
    dash(m, o)
    m.add(lean_(L.mat_of(x + .24, o.x1 - .20, -o.half + .14, o.half - .14, z)), lean_([K.thinned(p, .5) if p.name == "PEDAL RIB" else p for p in L.pedals((xw + .22, -.02, z + .012), 0)]), [H.sleeked(p, .0003, 3) if m.close and p.name.startswith("ARMREST") else lean_(p)[0] for p in L.armrest((x, 0, z + .165), 0)])
    for x_, y_, a, b, h, r in ((x + .02, -o.half + .16, .62, .17, .46, .035), (x - .04, o.half - .13, .50, .12, .34, .03)):      # the two boxes beside the seat
        m.add(slab("CONSOLE", "plastic", rect(x_ - a / 2, y_ - b / 2, x_ + a / 2, y_ + b / 2, r, 6 if m.close else 2), TOP, z, z + h, r * .8, seg=6 if m.close else 2, both=False))
    p = (o.x1 - .34, -.36, z + .78)
    m.add(L.screen(p, (-1, .45, .12), .22, .15, (o.x1 - .32, -.40, z + .50)))
    m.add(few([L.turned("CUP", "white", [(0, .10), (.036, .10), (.030, 0), (0, 0)], 20).moved(L.UP, (x + .18, -o.half + .16, z + .46))]))


def mirror(m, at, to, node="body", w=.17, h=.28, arm=()):
    """A mirror on its arm: a round-edged housing, the glass set in it."""
    F = L.against(at, to)
    ps = [slab("MIRROR", "plastic", soft([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], .035, 6 if m.close else 12), FLAT, -.045, 0, .016, seg=6 if m.close else 2), slab("MIRROR GLASS", "chrome", rect(-w / 2 + .010, -h / 2 + .010, w / 2 - .010, h / 2 - .010, .028, 5), FLAT, 0, .0012, 0)]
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
    m.add(*(rbox("ROOF GUARD", "blackpaint", (.045, 2 * y + .04, .035), (x, 0, z), .008, 2 if m.close else 1 if m.near else 0) for x in (xa, xb)))
    m.add(*(rbox("ROOF GUARD BAR", "blackpaint", (xb - xa, .014, .040), ((xa + xb) / 2, q, z + .004), .004, 1 if m.close else 0) for q in np.linspace(-y, y, n if m.near else 3)))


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
        m.add(tube("SCREEN GRID", "blackpaint", np.array(P), .0085, 8 if m.close else 4, spline=2 if m.close else 0))
    for k in (0, 1):
        m.add(tube("SCREEN GRID", "blackpaint", np.array([r[k] for r in ring]), .013, 10 if m.close else 5, spline=2 if m.close else 0))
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
