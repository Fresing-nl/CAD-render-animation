"""Shapes for traffic (task 0883b): as few triangles as a shape needs to stay within so many millimetres of itself, instead of a share of them.

``coarser(V, T, tol)`` takes points away (it never moves one) as long as what is left lies within ``tol`` of every face the point stood on. A line between
two labels (paint against glass, one panel against the next) and an open edge are lines of their own: they stay where they are, within ``line``, and both
neighbours keep the same points along them, so nothing opens between them. No triangle turns over. No Blender.
"""
from __future__ import annotations

import heapq

import numpy as np


def coarser(V, T, tol, label=None, line=None, want=0, rings=()):
    """-> (points kept: places in V, triangles, their labels). ``want`` = stop at so many triangles.
    The rings tuple marks the two ends of a turned part with −1 and +1, other vertices with 0."""
    V, T = np.asarray(V, float), np.asarray(T, np.int64)
    label = np.zeros(len(T), int) if label is None else np.asarray(label, int)
    line = tol if line is None else line
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    ar = np.linalg.norm(fn, axis=1)
    ok = ar > 1e-12
    T, label, fn, ar = T[ok], label[ok], fn[ok] / ar[ok, None], ar[ok]
    n, m = len(V), len(T)
    planes = [[] for _ in range(n)]                                                   # per point: (a, b, c, d, scale), the faces and lines it answers for
    L = np.concatenate([fn, -np.einsum("ij,ij->i", fn, V[T[:, 0]])[:, None]], 1) / tol
    for t, (a, b, c) in enumerate(T.tolist()):
        for q in (a, b, c):
            planes[q].append(np.append(L[t], ar[t]))
    # the lines: open edges, edges with two labels, edges where more than two faces meet
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    of = np.tile(np.arange(m), 3)
    K = np.sort(E, 1)
    o = np.lexsort((K[:, 1], K[:, 0]))
    K, of, E = K[o], of[o], E[o]
    new = np.concatenate([[True], (K[1:] != K[:-1]).any(1), [True]])
    at = np.flatnonzero(new)
    lines = [set() for _ in range(n)]
    for i, j in zip(at[:-1].tolist(), at[1:].tolist()):
        if j - i == 2 and label[of[i]] == label[of[i + 1]]:
            continue
        a, b = K[i].tolist()
        lines[a].add(b), lines[b].add(a)
        d = V[b] - V[a]
        for f in of[i:j].tolist():
            w = np.cross(d, fn[f])
            w /= max(np.linalg.norm(w), 1e-15)
            p = np.append(np.append(w, -w @ V[a]) / (.5 * line), d @ d)
            planes[a].append(p), planes[b].append(p)
    planes = [np.array(p).reshape(-1, 5) for p in planes]
    faces = [set() for _ in range(n)]
    tri = T.tolist()
    for t, q in enumerate(tri):
        for a in q:
            faces[a].add(t)
    alive, left, stamp = [True] * m, m, [0] * n
    H = np.concatenate([V, np.ones((n, 1))], 1)
    X = V.tolist()

    def near(a):
        return {q for t in faces[a] for q in tri[t]} - {a}

    def cost(u, v):
        """How far ``u`` would be off when it goes onto ``v`` (1 = as far as it may), with a little for the length."""
        if rings and rings[u] and rings[u] != rings[v]:
            return None
        k = lines[u]
        if k and (v not in k or len(k) != 2):
            return None
        p = planes[u]
        d = np.abs(p[:, :4] @ H[v])
        e = float(.5 * ((d * d * p[:, 4]).sum() / p[:, 4].sum()) ** .5 + .25 * d.max())       # on a round face the farthest plane says four times what the shape is really off
        return e + .02 * float(((V[u] - V[v]) ** 2).sum()) ** .5 if e <= 1 else None

    heap = []

    def ask(u):
        best = None
        for v in near(u):
            c = cost(u, v)
            if c is not None and (best is None or c < best[0]):
                best = (c, v) if best is None or c < best[0] else best
                heapq.heappush(heap, (c, u, v, stamp[u], stamp[v]))

    for u in range(n):
        if faces[u]:
            ask(u)

    def normal(a, b, c):
        ax, ay, az = X[a]
        ux, uy, uz = X[b][0] - ax, X[b][1] - ay, X[b][2] - az
        vx, vy, vz = X[c][0] - ax, X[c][1] - ay, X[c][2] - az
        return uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx, max(ux * ux + uy * uy + uz * uz, vx * vx + vy * vy + vz * vz, (ux - vx) ** 2 + (uy - vy) ** 2 + (uz - vz) ** 2)

    def turns(u, v):
        for t in faces[u]:
            q = tri[t]
            if v in q:
                continue
            a = normal(*q)
            b = normal(*[v if i == u else i for i in q])
            la, lb = (a[0] ** 2 + a[1] ** 2 + a[2] ** 2) ** .5, (b[0] ** 2 + b[1] ** 2 + b[2] ** 2) ** .5
            f = fn[t]                                                                 # against what this face was at first, so that it cannot creep round
            if a[0] * b[0] + a[1] * b[1] + a[2] * b[2] < .55 * la * lb or f[0] * b[0] + f[1] * b[1] + f[2] * b[2] < .35 * lb or lb / b[3] < min(.04, .8 * la / a[3]):
                return True
        return False
    while heap and left > want:
        c, u, v, su, sv = heapq.heappop(heap)
        if stamp[u] != su or stamp[v] != sv or not faces[u]:
            continue
        both = faces[u] & faces[v]
        third = {q for t in both for q in tri[t]} - {u, v}
        if not both or len(near(u) & near(v)) != len(third) or turns(u, v):
            continue
        if lines[u]:                                                                  # the line goes on past the point that goes
            w = next(iter(lines[u] - {v}))
            if w == v or w in lines[v]:
                continue
            lines[w].discard(u), lines[v].discard(u), lines[w].add(v), lines[v].add(w)
            lines[u] = set()
        for t in both:
            alive[t] = False
            for q in tri[t]:
                faces[q].discard(t)
        left -= len(both)
        for t in faces[u]:
            tri[t] = [v if i == u else i for i in tri[t]]
            faces[v].add(t)
        faces[u] = set()
        planes[v] = np.concatenate([planes[v], planes[u]])
        if len(planes[v]) > 60:
            planes[v] = _few(planes[v])
        stamp[u] += 1
        stamp[v] += 1
        ask(v)
        for q in near(v):
            c = cost(q, v)
            if c is not None:
                heapq.heappush(heap, (c, q, v, stamp[q], stamp[v]))
            c = cost(v, q)
            if c is not None:
                heapq.heappush(heap, (c, v, q, stamp[v], stamp[q]))
    keep = [t for t in range(m) if alive[t]]
    T, label = np.array([tri[t] for t in keep], int).reshape(-1, 3), label[keep]
    used, inv = np.unique(T, return_inverse=True)
    return used, inv.reshape(-1, 3), label


def _few(p):
    """Planes that say the same said once."""
    s = np.linalg.norm(p[:, :3], axis=1, keepdims=True)
    k = np.concatenate([np.round(p[:, :3] / s, 1), np.round(p[:, 3:4], 1), np.round(np.log(s), 1)], 1)
    _k, at, inv = np.unique(k, axis=0, return_index=True, return_inverse=True)
    q = p[at].copy()
    q[:, 4] = np.bincount(inv.reshape(-1), p[:, 4], len(at))
    return q


def settled(V, used, F, rounds=3, most=.03):
    """The places of the kept points moved in or out a little, so that the coarse faces lie half inside and half outside the full shape: flat faces over a round
    shape all lie inside it otherwise. ``V`` = all points of the full shape."""
    from mathutils.bvhtree import BVHTree
    P = np.asarray(V, float)[used].copy()
    for _ in range(rounds):
        n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
        N = np.zeros_like(P)
        for c in range(3):
            np.add.at(N, F[:, c], n)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-15)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-15)
        near = BVHTree.FromPolygons(P.tolist(), F.tolist()).find_nearest
        got = [near(p) for p in np.asarray(V, float).tolist()]
        t, at = np.array([g[2] for g in got]), np.array([g[0] for g in got])
        r = np.einsum("ij,ij->i", V - at, n[t])
        a, b, c = P[F[t, 0]], P[F[t, 1]], P[F[t, 2]]
        full = np.maximum(np.linalg.norm(np.cross(b - a, c - a), axis=1), 1e-15)
        w = np.stack([np.linalg.norm(np.cross(y - at, z - at), axis=1) / full for y, z in ((b, c), (c, a), (a, b))], 1)
        up, down = np.zeros(len(P)), np.full(len(P), 1e-9)
        for c in range(3):
            np.add.at(up, F[t, c], w[:, c] * r)
            np.add.at(down, F[t, c], w[:, c])
        P += N * np.clip(up / down, -most, most)[:, None]
    return P


def really_off(V, W, P, F):
    """How far the coarse shape (``P``, ``F``) and the full one (``V``, ``W``) are apart, metres: the farthest point of each from the other."""
    from mathutils.bvhtree import BVHTree
    if not len(F):
        return 9.0
    near = BVHTree.FromPolygons(P.tolist(), F.tolist()).find_nearest
    a = max(near(p)[3] for p in V[np.unique(W)].tolist())
    near = BVHTree.FromPolygons(V.tolist(), W.tolist()).find_nearest
    q = P[F]
    return max(a, max(near(p)[3] for p in np.concatenate([q.mean(1), (q + np.roll(q, 1, 1)).reshape(-1, 3) / 2]).tolist()))


def ladder(V, W, label, fine, top, sheet=False, box=False, grow=1.22, rings=()):
    """Ever coarser versions of one shape -> [(how far it is really off, points, triangles, labels, which of ``V`` each point is)], each made from the one before.
    ``fine`` … ``top`` = the first and the last step (metres). ``box`` = a plain box round it is one of them."""
    V = np.asarray(V, float)
    used, F, lab = np.unique(W, return_inverse=True)[0], np.unique(W, return_inverse=True)[1].reshape(-1, 3), np.asarray(label)
    whole, W0 = V[used], F
    out = [(0.0, whole, F, lab, used)]
    t = fine
    while t < top * 1.001:
        ends = tuple(rings[i] for i in used) if rings else ()
        u, F, lab = coarser(V[used], F, t, lab, rings=ends)
        used = used[u]
        if not len(F):
            break
        if len(F) < .97 * len(out[-1][2]):
            P = settled(whole, np.searchsorted(np.unique(W), used), F, most=.4 * t) if sheet else V[used]
            out.append((really_off(whole, W0, P, F), P, F, lab, used))
        t *= grow
    if box:
        lo, hi = whole.min(0), whole.max(0)
        P = np.array([[(lo, hi)[i >> k & 1][k] for k in range(3)] for i in range(8)])
        F = np.array([(0, 2, 3), (0, 3, 1), (4, 5, 7), (4, 7, 6), (0, 1, 5), (0, 5, 4), (2, 6, 7), (2, 7, 3), (0, 4, 6), (0, 6, 2), (1, 3, 7), (1, 7, 5)])
        out.append((really_off(whole, W0, P, F), P, F, np.zeros(12, int), np.zeros(8, int)))
    return out


def rims(W):
    """The open edges of a shape as closed lines -> [points in order]."""
    E = np.concatenate([W[:, [0, 1]], W[:, [1, 2]], W[:, [2, 0]]])
    _k, inv, n = np.unique(np.sort(E, 1), axis=0, return_inverse=True, return_counts=True)
    on, out = {}, []
    for a, b in E[n[inv.reshape(-1)] == 1].tolist():
        on.setdefault(a, []).append(b)
    while on:
        line = [next(iter(on))]
        while line[-1] in on:
            b = on[line[-1]].pop()
            if not on[line[-1]]:
                del on[line[-1]]
            if b == line[0]:
                break
            line.append(b)
        out.append(line)
    return out


def closed(V, W, label, dark, most=3.6, small=.09):
    """A sheet without its holes, for the distance: a window becomes a field of the sheet itself (one line round it instead of two), a flap becomes part of it, any other
    hole (a handle, a louvre) is ``dark``. ``most`` = the longest rim that is a hole, ``small`` = loose strips below so many square metres go. -> (W, label)."""
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    label, up = np.asarray(label, int).copy(), np.arange(len(V))

    def top(a):
        while up[a] != a:
            up[a] = up[up[a]]
            a = up[a]
        return a

    for a, b, c in W.tolist():
        up[top(a)] = top(b)
        up[top(b)] = top(c)
    of = np.array([top(a) for a in W[:, 0].tolist()])
    n = np.cross(V[W[:, 1]] - V[W[:, 0]], V[W[:, 2]] - V[W[:, 0]])
    area = {k: np.linalg.norm(n[of == k], axis=1).sum() / 2 for k in np.unique(of).tolist()}
    length = lambda q: float(np.linalg.norm(V[q] - np.roll(V[q], 1, 0), axis=1).sum())                        # noqa: E731
    by = {}
    for q in sorted(rims(W), key=length, reverse=True):
        by.setdefault(top(q[0]), []).append(q)
    gone, more, names = {k for k, a in area.items() if a < small}, [], []
    for k, (_outer, *holes) in by.items():
        for q in holes:
            if len(q) < 3 or length(q) > most or k in gone:
                continue
            mine = [j for j, r in by.items() if j != k and abs(length(r[0]) - length(q)) < .12 and np.linalg.norm(V[r[0]].mean(0) - V[q].mean(0)) < .05]
            gone.update(mine)
            t = np.array(tessellate_polygon([[Vector(p) for p in V[q].tolist()]]), int).reshape(-1, 3)
            if not len(t):
                continue
            t = np.array(q)[t]
            m = np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 2]] - V[t[:, 0]]).sum(0)
            if m @ n[np.isin(W, q).any(1)].sum(0) < 0:
                t = t[:, ::-1]
            more.append(t)
            names += [int(np.bincount(label[of == mine[0]]).argmax()) if mine else dark] * len(t)
    keep = ~np.isin(of, list(gone))
    return np.concatenate([W[keep], *more]), np.concatenate([label[keep], np.array(names, int)])


def once(seen, V, W, label, *how, **more):
    """:func:`ladder`, worked out once for shapes that are the same but for their place, or each other's mirror image (left and right). ``seen`` = a dict to keep them in."""
    o = V.min(0)
    turn = np.array([1.0, -1.0, 1.0])
    P, M = V - o, V * turn
    oM = M.min(0)
    key = lambda Q, T: (len(Q), len(T), np.round(Q * 5000).astype(int).tobytes(), np.asarray(T).tobytes(), np.asarray(label).tobytes(), how, tuple(more.items()))      # noqa: E731
    k = key(P, W)
    if k in seen:
        back, at = seen[k], o
        return [(e, q + at, F, lab, used) for e, q, F, lab, used in back]
    k2 = key(M - oM, W[:, ::-1])
    if k2 in seen:
        return [(e, (q + oM) * turn, F[:, ::-1], lab, used) for e, q, F, lab, used in seen[k2]]
    seen[k] = ladder(P, W, label, *how, **more)
    return [(e, q + o, F, lab, used) for e, q, F, lab, used in seen[k]]


def shaded(V, N, W, P, F, first, hold=.02, around=0.0):
    """The normals of the coarse points with which the coarse shape shines most like the full one -> (len(P), 3): fitted over all of it (least squares), because a
    point that keeps its own normal smears the crease it happens to stand on over every long face that ends there. ``first`` = the normals it starts from and is
    held to a little, ``W`` = the full shape's triangles. ``around`` = metres: the sheet goes round corners, so every point is made even with what faces the same way near it."""
    from mathutils.bvhtree import BVHTree
    a, b, c = (V[W[:, k]] for k in range(3))
    ar = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    Q = np.concatenate([(a + b + c) / 3, (4 * a + b + c) / 6, (a + 4 * b + c) / 6, (a + b + 4 * c) / 6])
    M = np.concatenate([N[W].mean(1), (4 * N[W[:, 0]] + N[W[:, 1]] + N[W[:, 2]]) / 6, (N[W[:, 0]] + 4 * N[W[:, 1]] + N[W[:, 2]]) / 6, (N[W[:, 0]] + N[W[:, 1]] + 4 * N[W[:, 2]]) / 6])
    w = np.tile(ar / 4, 4)
    near = BVHTree.FromPolygons(P.tolist(), F.tolist()).find_nearest
    got = [near(q) for q in Q.tolist()]
    t, at = np.array([g[2] for g in got]), np.array([g[0] for g in got])
    x, y, z = (P[F[t, k]] for k in range(3))
    full = np.maximum(np.linalg.norm(np.cross(y - x, z - x), axis=1), 1e-15)
    B = np.stack([np.linalg.norm(np.cross(p - at, q - at), axis=1) / full for p, q in ((y, z), (z, x), (x, y))], 1)
    n = len(P)
    A, R = np.zeros((n, n)), np.zeros((n, 3))
    for i in range(3):
        for j in range(3):
            np.add.at(A, (F[t, i], F[t, j]), w * B[:, i] * B[:, j])
        np.add.at(R, F[t, i], (w * B[:, i])[:, None] * M)
    keep = hold * np.maximum(np.diag(A), 1e-9)
    A[np.diag_indices(n)] += keep
    out = np.linalg.solve(A, R + keep[:, None] * first)
    size = np.linalg.norm(out, axis=1, keepdims=True)
    out = np.where(size > .2, out / np.maximum(size, 1e-9), first)
    if n < 5:
        return out
    # An even field: normals that change in proportion to the place shine the same whatever triangles lie under them (a flat, a barrel and a ball are all like that),
    # any other does not: in a panel that is nearly flat one degree moves the horizon by a hand. So what is not a real crease goes back to it.
    if around:
        for i, (p, m) in enumerate(zip(P, out.copy())):
            u = w * (M @ m > .7) * np.exp(-((Q - p) ** 2).sum(1) / around ** 2)
            if u.sum() < 1e-3:
                continue
            on = u > 1e-4 * u.max()
            X, Y, u0 = np.concatenate([Q[on] - p, np.ones((on.sum(), 1))], 1), M[on], u[on]
            u = u0.copy()
            for _ in range(4):
                C = np.linalg.solve((X * u[:, None]).T @ X + 1e-3 * np.diag([1, 1, 1, 0]) * u0.sum(), (X * u[:, None]).T @ Y)
                u = u0 / (1 + (np.linalg.norm(X @ C - Y, axis=1) / .06) ** 2)
            if np.linalg.norm(C[3]) > .5:
                out[i] = C[3] / np.linalg.norm(C[3])
        return out
    mid = np.average(Q, axis=0, weights=w)
    X, u = np.concatenate([Q - mid, np.ones((len(Q), 1))], 1), w.copy()
    for _ in range(6):
        C = np.linalg.solve((X * u[:, None]).T @ X + 1e-7 * np.eye(4) * w.sum(), (X * u[:, None]).T @ M)
        u = w / (1 + (np.linalg.norm(X @ C - M, axis=1) / .06) ** 2)
    even = np.concatenate([P - mid, np.ones((n, 1))], 1) @ C
    size = np.linalg.norm(even, axis=1, keepdims=True)
    even = np.where(size > .5, even / np.maximum(size, 1e-9), out)
    k = np.clip((np.linalg.norm(out - even, axis=1, keepdims=True) - .34) / .26, 0, 1)         # 20 to 35 degrees
    out = even + (out - even) * k * k * (3 - 2 * k)
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)


def pick(steps, far, whole=False):
    """The version with the fewest triangles that is no more than ``far`` off; when there is none, the best of the coarse ones (``whole``: the full shape)."""
    coarse = steps if whole else steps[1:] or steps
    return min((s for s in coarse if s[0] <= far), key=lambda s: (len(s[2]), s[0]), default=None) or min(coarse, key=lambda s: s[0])
