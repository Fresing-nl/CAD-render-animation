"""The big skins of the dumpers (task 0891f): a soft block blown up from its outline seen from above and pulled to the lines of the drawing, its shine
worked out from the very same lines. Everything is cut from it afterwards, and a cut leaves the shine beside it alone: it travels with the points.

``blown`` -> a solid that carries its shine; ``piece`` -> a piece of the machine from what is left after cutting. No Blender.
"""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import K, math, pick, rounded
from ..kit import Part, auto_smooth, cross, m3, prism
from ..parts import lamp_over, tagged


def with_shine(V, N, T) -> "m3.Manifold":
    M = m3.Manifold(m3.Mesh64(np.concatenate([V, N], 1).astype(float), np.asarray(T, np.uint64)))
    assert M.status() == m3.Error.NoError, M.status()
    return M


def rows(pts):
    """A table [(x, value), …] as a smooth line: exact in its points, never past them (the slopes after Fritsch and Carlson)."""
    P = np.asarray(sorted(pts), float)
    x, y = P[:, 0], P[:, 1]
    h, d = np.diff(x), np.diff(y) / np.diff(x)
    m = np.concatenate([d[:1], np.where(d[:-1] * d[1:] > 0, 3 * (h[:-1] + h[1:]) / np.where(d[:-1] * d[1:] > 0, (2 * h[1:] + h[:-1]) / np.where(d[:-1] == 0, 1, d[:-1]) + (h[1:] + 2 * h[:-1]) / np.where(d[1:] == 0, 1, d[1:]), 1), 0), d[-1:]])

    def at(q):
        q = np.asarray(q, float)
        i = np.clip(np.searchsorted(x, q, "right") - 1, 0, len(h) - 1)
        t = (np.clip(q, x[0], x[-1]) - x[i]) / h[i]
        return y[i] * (1 + 2 * t) * (1 - t) ** 2 + h[i] * m[i] * t * (1 - t) ** 2 + y[i + 1] * t * t * (3 - 2 * t) + h[i] * m[i + 1] * t * t * (t - 1) + np.where(q < x[0], (q - x[0]) * m[0], np.where(q > x[-1], (q - x[-1]) * m[-1], 0))
    return at


def step(x, a, b):
    """0 before ``a``, 1 after ``b``, soft between."""
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * t * (t * (6 * t - 15) + 10)


def over(t, soft):
    """``t`` where it is above 0, else 0, the corner round over ``soft``."""
    return (np.sqrt(np.asarray(t, float) ** 2 + soft * soft) + t) / 2


def plan(half, xs=.10, n=None):
    """The outline seen from above from its left half [(x, half its width, radius), …] from the rear to the front, open at the rear, both halves point for point alike."""
    H = np.asarray(half, float)
    C, r = np.concatenate([H[:, :2] * [1, -1], H[::-1, :2]]), np.concatenate([H[:, 2], H[::-1, 2]])
    P = rounded(C, r, n or pick(10, 5, 1)) if r.max() > 0 else C
    out = []
    for a, b in zip(P[:-1], P[1:]):
        k = max(1, math.ceil(np.linalg.norm(b - a) / xs - 1e-6)) if X.near() else 1
        out += [a + (b - a) * t for t in np.linspace(0, 1, k + 1)[:-1]]
    return np.array([*out, P[-1]])


def blown(half, r, low, high, to=None, xs=.10, across=6, up=1, foot=0.0, n=None, seg=None):
    """A block standing on ``low`` as high as ``high`` over the outline ``half`` (``plan``), its upper rim round with ``r``, its lower one with ``foot``; ``to`` pulls its
    points to where the drawing has them. The rear edge and the front one run across; ``across`` = in how many steps its top is drawn from side to side."""
    xs = pick(1.25, 3.4, 1) * xs
    if not X.near():                                                  # (far away its edges are sharp)
        r = foot = 0
    P = plan(half, xs, n or pick(8, 3, 1))
    main, across = len(P), max(1, across) if X.near() else 1          # (point i lies opposite point main - 1 - i; the rear edge's own points come last)
    P = np.concatenate([P, *([P[-1:] + (P[:1] - P[-1:]) * c / across for c in range(1, across)])])
    m = len(P)
    a, b = P - np.roll(P, 1, 0), np.roll(P, -1, 0) - P
    a, b = (q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-12) for q in (a, b))
    na, nb = np.stack([a[:, 1], -a[:, 0]], 1), np.stack([b[:, 1], -b[:, 0]], 1)
    la, lb = np.linalg.norm(P - np.roll(P, 1, 0), axis=1)[:, None], np.linalg.norm(np.roll(P, -1, 0) - P, axis=1)[:, None]
    long = max(xs * .45, .03)
    wa, wb = np.where((la > long) & (lb <= long), 1.0, lb), np.where((lb > long) & (la <= long), 1.0, la)
    wa, wb = np.where((lb > long) & (la <= long), 0.0, wa), np.where((la > long) & (lb <= long), 0.0, wb)
    n2 = na * wa + nb * wb
    n2 /= np.linalg.norm(n2, axis=1, keepdims=True)
    q = np.linspace(0, math.pi / 2, (seg or pick(4, 2, 1)) + 1)
    lines = [(foot * (1 - math.sin(t)), low + foot - foot * math.cos(t), -math.cos(t)) for t in q] if foot > 0 else [(0.0, low, 0.0)]
    z0, z1 = lines[-1][1], high - r
    lines += [(0.0, z0 + (z1 - z0) * i / up, 0.0) for i in range(1, up)]
    lines += [(r * (1 - math.cos(t)), z1 + r * math.sin(t), math.sin(t)) for t in q] if r > 0 else [(0.0, high, 0.0)]
    V, N = [], []
    for d, z, s in lines:
        V.append(np.concatenate([K._ring(P, d) if d > 0 else P, np.full((m, 1), z)], 1))
        N.append(np.concatenate([n2 * math.sqrt(max(1 - s * s, 0)), np.full((m, 1), s)], 1))
    i = np.arange(m)
    j = (i + 1) % m
    T = [t for k in range(len(lines) - 1) for t in (np.stack([k * m + i, k * m + j, k * m + m + j], 1), np.stack([k * m + i, k * m + m + j, k * m + m + i], 1))]
    count = len(lines) * m
    for row, way in ((len(lines) - 1, 1), (0, -1)):                    # its top and its foot, from side to side
        h, k, R = main // 2, across, V[row]
        grid = [row * m + np.arange(h)]
        for c in range(1, k):
            V.append(R[1:h] + (R[main - 1 - np.arange(1, h)] - R[1:h]) * c / k)
            N.append(np.tile((0, 0, float(way)), (h - 1, 1)))
            grid.append(np.concatenate([[row * m + main + k - c - 1], count + np.arange(h - 1)]))
            count += h - 1
        grid.append(row * m + main - 1 - np.arange(h))
        for a_, b_ in zip(grid[:-1], grid[1:]):
            t = np.concatenate([np.stack([a_[:-1], a_[1:], b_[1:]], 1), np.stack([a_[:-1], b_[1:], b_[:-1]], 1)])
            T.append(t if way > 0 else t[:, ::-1])
        if main % 2:                                                  # the odd point in front
            t = np.array([(a_[-1], row * m + h, b_[-1]) for a_, b_ in zip(grid[:-1], grid[1:])])
        elif k > 1:                                                   # the front edge itself, drawn in one step round and in more from side to side
            t = np.array([(a_[-1], grid[-1][-1], b_[-1]) for a_, b_ in zip(grid[:-2], grid[1:-1])])
        else:
            continue
        T.append(t if way > 0 else t[:, ::-1])
    V, N, T = np.concatenate(V), np.concatenate(N), np.concatenate(T)
    if to is not None:
        e = 1e-4
        J = np.stack([(to(V + d) - to(V - d)) / (2 * e) for d in np.eye(3) * e], 2)       # (points, out, in)
        N = np.linalg.solve(np.transpose(J, (0, 2, 1)), N[:, :, None])[:, :, 0]
        N /= np.linalg.norm(N, axis=1, keepdims=True)
        V = to(V)
    return with_shine(V, N, T)


def curved(corners, radii, frame, w0, w1, r):
    """``earth_kit.cushion`` that carries its shine."""
    M = X.cushion(corners, radii, frame, w0, w1, r, pick(10, 5, 1), pick(6, 3, 1))
    q = M.to_mesh64()
    V, T = np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts, int)
    return with_shine(V, X.Curve(corners, radii, frame, w0, w1, r).at(V)[0], T)


def piece(name, mat, M, angle=32, keep=.80, node="body", tol=None) -> Part:
    """What is left of a skin after cutting. Where its surface is the skin's, its shine is the skin's; a cut has its own."""
    q = M.simplify(tol or pick(.00004, .0008, .003)).to_mesh64()
    P, T = np.asarray(q.vert_properties, float), np.asarray(q.tri_verts, int)
    f = np.cross(P[T[:, 1], :3] - P[T[:, 0], :3], P[T[:, 2], :3] - P[T[:, 0], :3])
    ok = np.linalg.norm(f, axis=1) > 2e-12
    T, f = T[ok], f[ok]
    if not len(T):
        return Part(name, mat, np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros((0, 3)), node)
    f /= np.linalg.norm(f, axis=1, keepdims=True)
    key, first, inv = np.unique(np.round(P[:, :3], 6), axis=0, return_index=True, return_inverse=True)
    V, W = P[first, :3], inv.reshape(-1)[T]
    same = (W[:, 0] == W[:, 1]) | (W[:, 1] == W[:, 2]) | (W[:, 0] == W[:, 2])
    T, W, f = T[~same], W[~same], f[~same]
    V1, T1, N1 = auto_smooth(V, W, angle)
    if len(T1) != len(W):                                             # (it left out a triangle without a face)
        a = np.linalg.norm(np.cross(V[W[:, 1]] - V[W[:, 0]], V[W[:, 2]] - V[W[:, 0]]), axis=1) > 1e-14
        T, W, f = T[a], W[a], f[a]
    n = N1[T1]
    if P.shape[1] >= 6 and X.near():
        g = P[T][:, :, 3:6]
        long = np.linalg.norm(g, axis=2)
        g = g / np.maximum(long, 1e-9)[:, :, None]
        d = np.einsum("tij,tj->ti", g, f)
        good = ((long > .7) & (np.abs(d) > keep)).all(1) & (np.sign(d) == np.sign(d[:, :1])).all(1)
        n[good] = g[good] * np.sign(d[good])[:, :1, None]
    rows_ = np.concatenate([V[W].reshape(-1, 3), n.reshape(-1, 3)], 1)
    _, i, at = np.unique(np.round(rows_, 5), axis=0, return_index=True, return_inverse=True)
    return Part(name, mat, rows_[i, :3], at.reshape(-1, 3), rows_[i, 3:], node)


def cut(outline, frame, a, b):
    """A cutter: a window's outline (corners with radii already bent) from ``a`` to ``b``."""
    return prism(cross(outline), frame, *sorted((a, b)))


def window(corners, r):
    """A window's outline with round corners; ``r`` a number or one per corner."""
    return rounded(corners, r, pick(7, 3, 1)) if X.near() else np.asarray(corners, float)


def round_lamp(b, name, lamp, kind, at, to, r, mat="lens_white", ring="greypaint", **more):
    """A round lamp on the bench ``b``: its glass a little domed at ``at`` looking ``to``, a ring round it."""
    t = K.unit(*to)
    u = K.unit(*np.cross(t, (0, 0, 1.0)))
    R = np.stack([u, t, np.cross(u, t)], 1)                           # a turned part's y looks along ``to``
    n = pick(22, 10, 4)
    p = tagged(X.turned(name, mat, [(0, -.004), (r, -.004), (r, .003), (r * .7, r * .09 + .003), (r * .35, r * .14 + .003), (0, r * .16 + .003)] if K.close() else [(0, -.004), (r, -.004), (r, .004), (0, .004)], n).moved(R, at), lamp, "face")
    b.out.append(p), b.lamps.append(lamp_over(lamp, kind, [p], tuple(t), **more))
    if ring and K.close():
        b.add(X.turned("LAMP RING", ring, [(r * 1.01, -.03), (r * 1.16, -.03), (r * 1.18, .006), (r * 1.10, .014), (r * 1.01, .008)], n).moved(R, at))


def reach(M, y, z, d=.006) -> float:
    """How far forward a skin comes at a place seen from the front."""
    q = M ^ m3.Manifold.cube((20, d, d), True).translate((0, y, z))
    return q.bounding_box()[3] if not q.is_empty() else M.bounding_box()[3]


def turned(name, mat, prof, n=48, angle=32) -> Part:
    """``earth_kit.turned`` with its light worked out from the profile: round all the way round, a bend of the profile sharp from ``angle`` degrees on."""
    P = np.asarray(prof, float)
    P = P[np.linalg.norm(P - np.roll(P, 1, 0), axis=1) > 1e-7]
    A, B = P, np.roll(P, -1, 0)                                       # stretch i runs from point i to the next
    if np.sum(A[:, 0] * B[:, 1] - B[:, 0] * A[:, 1]) < 0:
        P = P[::-1]
        A, B = P, np.roll(P, -1, 0)
    d = (B - A) / np.linalg.norm(B - A, axis=1)[:, None]
    out = np.stack([d[:, 1], -d[:, 0]], 1)                            # the way each stretch faces
    soft_ = (out * np.roll(out, 1, 0)).sum(1) > math.cos(math.radians(angle))      # at its first point it runs on from the stretch before it
    size = np.linalg.norm(B - A, axis=1)

    def at_(i, j):                                                    # the light at point i seen from stretch j
        if not soft_[i]:
            return out[j]
        q = out[i] * size[i] + out[i - 1] * size[i - 1] if abs(size[i] - size[i - 1]) > 1e-9 else out[i] + out[i - 1]
        return q / np.linalg.norm(q)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    c, s = np.cos(a), np.sin(a)
    V, N, T, k, i = [], [], [], 0, np.arange(n)
    j = (i + 1) % n
    for e in range(len(P)):
        f = (e + 1) % len(P)
        if A[e, 0] < 1e-9 and B[e, 0] < 1e-9:
            continue
        for (r, y), (nr, ny) in ((A[e], at_(e, e)), (B[e], at_(f, e))):
            V.append(np.stack([r * c, np.full(n, y), r * s], 1))
            N.append(np.stack([nr * c, np.full(n, ny), nr * s], 1))
        if B[e, 0] > 1e-9:
            T.append(np.stack([k + i, k + n + i, k + n + j], 1))
        if A[e, 0] > 1e-9:
            T.append(np.stack([k + i, k + n + j, k + j], 1))
        k += 2 * n
    V, N, T = np.concatenate(V), np.concatenate(N), np.concatenate(T)
    w = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    if np.einsum("ij,ij->i", w, N[T[:, 0]] + N[T[:, 1]] + N[T[:, 2]]).sum() < 0:
        T = T[:, ::-1]
    u, back = np.unique(T.reshape(-1), return_inverse=True)
    return Part(name, mat, V[u], back.reshape(-1, 3), N[u])
