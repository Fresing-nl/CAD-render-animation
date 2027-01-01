"""What the parts at a cab's front are drawn with (task 0883d): flat things made in a slot's own plane – across, up, metres out – and bent onto its
surface, so one drawing fits a flat nose and a round one. ``v`` has asked for ``FACE``."""
from __future__ import annotations

import numpy as np

from ..chassis._kit import Bench
from ..kit import TOP, bar, circle, cross, part, plate, rbox, rect, revolve, rounded, tube        # noqa: F401
from ..parts import facing, number_plate, round_lamp, tagged                       # noqa: F401
from ..slots import box, on_surface

FACE = ("outline", "bow", "lean")


def _breaks(line, a0, a1, tol):
    """Where a pressing has to bend: the points of a slot's ``bow`` or ``lean`` that matter at this level, between a0 and a1."""
    P = [tuple(q) for q in line]
    if len(P) < 3:
        return []

    def keep(i, j):
        if j - i < 2:
            return []
        (x0, d0), (x1, d1) = P[i], P[j]
        off = [abs(P[k][1] - d0 - (d1 - d0) * (P[k][0] - x0) / (x1 - x0)) for k in range(i + 1, j)]
        k = int(np.argmax(off))
        return [*keep(i, i + 1 + k), i + 1 + k, *keep(i + 1 + k, j)] if off[k] > tol else []
    return [P[k][0] for k in keep(0, len(P) - 1) if a0 + .004 < P[k][0] < a1 - .004]


def sheet(v, name, mat, outline, out=0.0, thick=.03, r=.006, holes=(), look="front"):
    """A pressed plate that follows the slot's surface, its face ``out`` metres out of it, its edges rounded by ``r``. Its triangles lie only where it bends."""
    import manifold3d as m3
    cs = cross(outline)
    for h in holes:
        cs = cs - cross(h)
    light = v.level == "light"
    cs = cs.simplify(.045 if light else .0008 if v.close else .004)
    r = 0 if light else r
    if r:
        cs = cs.offset(-r, m3.JoinType.Miter, 2.0, 16)
    x0, z0, x1, z1 = cs.bounds()
    tol = v.pick(.0008, .0035, .027)
    X, Z = ([q0, *_breaks(line, q0, q1, tol), q1] for line, q0, q1 in ((v.bow, x0, x1), (v.lean, z0, z1)))
    P, T, m = [], [], 0
    for a, b in zip(X, X[1:]):
        strip = cs ^ cross(rect(a, z0 - 1, b, z1 + 1, 0))
        for c, d in zip(Z, Z[1:]):
            polys = [q for q in (strip ^ cross(rect(x0 - 1, c, x1 + 1, d, 0))).to_polygons() if len(q) > 2]
            if polys:
                t = np.asarray(m3.triangulate(polys), int)
                P.append(np.concatenate(polys)), T.append(t + m)
                m += len(P[-1])
    P, T = np.concatenate(P), np.concatenate(T)
    key = np.round(P / 2e-5).astype(np.int64)
    _u, at, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    P, T = P[at], inv.reshape(-1)[T]
    T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])                            # the rim: edges with one side only
    code = E[:, 0] * len(P) + E[:, 1]
    E = E[~np.isin(code, E[:, 1] * len(P) + E[:, 0])]
    d = P[E[:, 1]] - P[E[:, 0]]
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-12
    side = np.zeros_like(P)
    n2 = np.stack([d[:, 1], -d[:, 0]], 1)                                                     # away from the plate
    np.add.at(side, E[:, 0], n2), np.add.at(side, E[:, 1], n2)
    ln = np.linalg.norm(side, axis=1, keepdims=True)
    side = side / (ln + 1e-12) / np.maximum(ln / 2, .5)                                       # (a mitre: a sharp corner goes further out)
    rows = [(0, out)] + ([(.65 * r, out - .20 * r)] if r and v.close else []) + ([(r, out - r)] if r else []) + ([(r, out - thick)] if thick else [])
    rim = np.unique(E)
    at = np.full(len(P), -1)
    at[rim] = np.arange(len(rim))
    V, S, below = [np.column_stack([P, np.full(len(P), out)])], [T], len(P)
    last = rim
    for w, h in rows[1:]:
        V.append(np.column_stack([P[rim] + side[rim] * w, np.full(len(rim), h)]))
        new = below + np.arange(len(rim))
        a0, b0, a1, b1 = last[at[E[:, 0]]], last[at[E[:, 1]]], new[at[E[:, 0]]], new[at[E[:, 1]]]
        S += [np.stack([a0, a1, b1], 1), np.stack([a0, b1, b0], 1)]
        last, below = new, below + len(rim)
    if v.close:                                                                               # its back: seen with the cab tilted or a door open
        V.append(np.column_stack([P, np.full(len(P), out - thick)]))
        S.append(T[:, ::-1] + below)
    V, S = np.concatenate(V), np.concatenate(S)
    return part(name, mat, on_surface(v, look, V[:, 0], V[:, 1], V[:, 2]), S[:, ::-1] if look == "side" else S, 40)


def lines(v, pts, out=0.0):
    """Points (across, up) on the surface -> (points in space, which way is out there)."""
    q = np.asarray(pts, float)
    P = on_surface(v, "front", q[:, 0], q[:, 1], out)
    a, b = (on_surface(v, "front", q[:, 0] + d, q[:, 1], out) for d in (-.02, .02))
    c, d = (on_surface(v, "front", q[:, 0], q[:, 1] + e, out) for e in (-.02, .02))
    N = np.cross(b - a, d - c)
    return P, N / np.linalg.norm(N, axis=1, keepdims=True)


def rail(v, name, mat, pts, section, out=0.0, closed=False, angle=35):
    """A moulding along points (across, up) of the surface; ``section`` = (out, across)."""
    P, N = lines(v, pts, out)
    return bar(name, mat, P, section, N, closed=closed, angle=angle)


def ring(v, name, mat, outline, section, n=None, angle=35):
    """A frame along a closed outline."""
    o = np.asarray(outline, float)
    c = np.concatenate([o, o[:1]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
    q = np.linspace(0, s[-1], (n or v.pick(90, 44, 12)) + 1)[:-1]
    return rail(v, name, mat, np.stack([np.interp(q, s, c[:, 0]), np.interp(q, s, c[:, 1])], 1), section, 0.0, True, angle)


def width_at(outline, z):
    """(from, to) of an outline at one height."""
    o = np.asarray(outline, float)
    a, b = o, np.roll(o, -1, 0)
    on = ((a[:, 1] - z) * (b[:, 1] - z)) <= 0
    a, b = a[on], b[on]
    t = np.where(np.abs(b[:, 1] - a[:, 1]) > 1e-9, (z - a[:, 1]) / np.where(b[:, 1] == a[:, 1], 1, b[:, 1] - a[:, 1]), 0)
    y = a[:, 0] + t * (b[:, 0] - a[:, 0])
    return float(y.min()), float(y.max())


def bars(v, name, mat, outline, zs, section, out=-.01, short=.004, n=None):
    """Bars across an opening, each as long as it is there."""
    k = n or v.pick(17, 9, 3)
    got = []
    for z in zs:
        a, b = width_at(outline, z)
        got.append(rail(v, name, mat, [(y, z) for y in np.linspace(a + short, b - short, k)], section, out))
    return got


def posts(v, name, mat, outline, ys, section, out=-.01, short=.004, n=None):
    """The same upright."""
    o = np.asarray(outline, float)[:, ::-1]
    got = []
    for y in ys:
        a, b = width_at(o, y)
        got.append(rail(v, name, mat, [(y, z) for z in np.linspace(a + short, b - short, n or v.pick(7, 5, 2))], section, out))
    return got


def smaller(outline, d):
    """An outline moved inwards by ``d``."""
    import manifold3d as m3
    return max(cross(outline).offset(-d, m3.JoinType.Round, 2.0, 24).to_polygons(), key=len)


def scaled(outline, sx, sy=None):
    o = np.asarray(outline, float)
    m = (o.min(0) + o.max(0)) / 2
    return m + (o - m) * [sx, sx if sy is None else sy]


def unit(v, name, outline, depth, wall="black", floor="black", back=.86):
    """The housing of a lamp or a grille: a wall round the opening and a floor behind it."""
    inner = scaled(outline, back)
    n = v.pick(64, 36, 10)

    def loop(o):
        c = np.concatenate([o, o[:1]])
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
        q = np.linspace(0, s[-1], n + 1)[:-1]
        return np.stack([np.interp(q, s, c[:, 0]), np.interp(q, s, c[:, 1])], 1)
    a, b = loop(np.asarray(outline, float)), loop(inner)
    A, B = on_surface(v, "front", a[:, 0], a[:, 1], -.002), on_surface(v, "front", b[:, 0], b[:, 1], -depth)
    i = np.arange(n)
    j = (i + 1) % n
    turn = 1 if np.sum(a[:, 0] * np.roll(a[:, 1], -1) - np.roll(a[:, 0], -1) * a[:, 1]) > 0 else -1
    T = np.concatenate([np.stack([i, j, n + j], 1), np.stack([i, n + j, n + i], 1)])
    return [part(name, wall, np.concatenate([A, B]), T if turn > 0 else T[:, ::-1], 30), sheet(v, name, floor, inner, -depth + .002, .012, 0)]


def spot(v, name, lamp, kind, y, z, r, back=.03, lens=True, mat="reflector", ring_="chrome", **kw):
    """A round lamp in a housing: bowl, lens, a bright ring -> (parts, lamp)."""
    P = on_surface(v, "front", y, z, -back)
    n = v.pick(30, 18, 8)
    seen = lambda p: facing(p, 1).moved(t=P)                                      # noqa: E731
    t = np.linspace(0, 1, v.pick(8, 5, 2))
    out = [tagged(seen(revolve(name + " REFLECTOR", mat, [(r * s, -.6 * r * (1 - s * s)) for s in t], n, "x", 60)), lamp, "face")]
    if v.near:
        if lens:
            q = r * .60
            out.append(tagged(seen(revolve(name + " LENS", "lens_glass", [(q * np.sin(a), -.34 * r + .30 * r * np.cos(a)) for a in np.linspace(0, np.pi / 2, v.pick(6, 4, 2))] + [(q, -.60 * r)], n, "x", 50)), lamp, "face"))
        out.append(seen(revolve(name + " RING", ring_, [(r - .002, .000), (r + .003, .004), (r + .007, .000), (r + .007, -.020), (r - .002, -.020)], n, "x", 50, closed=True)))
    return out, round_lamp(lamp, kind, P, r, **kw)


def rod(v, name, lamp, kind, pts, r=.008, back=.02, mat="lens_white", **kw):
    """A rod of light along points (across, up) -> (parts, lamp)."""
    P, _N = lines(v, pts, -back)
    p = tagged(tube(name, mat, P, r, v.pick(10, 7, 4)), lamp, "face")
    from ..parts import lamp_over
    return [p], lamp_over(lamp, kind, [p], (1, 0, 0), **kw)


def bumper_plate(v, up, out=.004, b=None):
    """The front number plate (every bumper draws one)."""
    P, N = lines(v, [(0.0, up)], out)
    return number_plate(P[0], N[0]) if v.near else [rbox("NUMBER PLATE", "plate_white", (.010, .52, .11), tuple(P[0] + N[0] * .008), 0)]


def clip(outline, y0=-9.0, z0=-9.0, y1=9.0, z1=9.0):
    """What of an outline lies in a rectangle: its largest piece."""
    return max((cross(outline) ^ cross(rect(y0, z0, y1, z1, 0))).to_polygons(), key=len)


def round_part(outline, d, a0, a1, n=12):
    """Points along the inside of an outline, ``d`` metres from its edge, seen from its middle at angles a0 … a1 (0 = outwards, 90 = up)."""
    o = smaller(outline, d) if d else np.asarray(outline, float)
    m = (o.min(0) + o.max(0)) / 2
    got = []
    A, B = o, np.roll(o, -1, 0)
    for a in np.radians(np.linspace(a0, a1, n)):
        w = np.array([np.cos(a), np.sin(a)])
        e = B - A
        k = w[0] * e[:, 1] - w[1] * e[:, 0]
        k = np.where(np.abs(k) < 1e-12, 1e-12, k)
        q = A - m
        t = (q[:, 0] * e[:, 1] - q[:, 1] * e[:, 0]) / k
        s = (q[:, 0] * w[1] - q[:, 1] * w[0]) / k
        on = (s >= -1e-9) & (s <= 1 + 1e-9) & (t > 0)
        got.append(m + w * t[on].min())
    return got


def share(outline, p, q):
    """A place in an outline's box: shares -1 … 1 across and up."""
    (a0, a1), (b0, b1) = box(np.asarray(outline))
    return (a0 + a1) / 2 + p * (a1 - a0) / 2, (b0 + b1) / 2 + q * (b1 - b0) / 2
