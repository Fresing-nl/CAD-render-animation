"""Fewer triangles where nobody looks (task 0891c): inner sides, undersides, what lies behind a cover – the small forklifts' own modules use it.
And ``revolve`` that never comes out inside out."""
from __future__ import annotations

import math

import numpy as np

from .. import kit
from .. import machine_kit as K
from mathutils.kdtree import KDTree

from ..kit import BVHTree, Part


def revolve(name, mat, prof, *more, **kw):
    """``kit.revolve`` with its outside always outside: the profile may be drawn either way round."""
    P = np.asarray(prof, float)
    r, h = P[:, 0], P[:, 1]
    return kit.revolve(name, mat, P if (r * np.roll(h, -1) - np.roll(r, -1) * h).sum() > 0 else P[::-1], *more, **kw)


def ring(name, mat, prof, n=12):
    """A plain turned shape for the light level, exactly ``n`` sides about y; ``prof`` = [(radius, along)] from the inner side outwards."""
    a = np.arange(n) * 2 * math.pi / n
    V, T = [], []
    for r, h in prof:
        V.append(np.stack([r * np.cos(a), 0 * a + h, r * np.sin(a)], 1) if r > 0 else np.array([[0, h, 0]]))
    at = np.cumsum([0] + [len(v) for v in V])
    i, j = np.arange(n), (np.arange(n) + 1) % n
    for k in range(len(V) - 1):
        p, q = at[k], at[k + 1]
        if len(V[k]) > 1:
            T.append(np.stack([p + i, (q + i) if len(V[k + 1]) > 1 else 0 * i + q, p + j], 1))
        if len(V[k + 1]) > 1:
            T.append(np.stack([(p + j) if len(V[k]) > 1 else 0 * i + p, q + i, q + j], 1))
    return kit.part(name, mat, np.concatenate(V), np.concatenate(T), 40)


def light_wheel(m, R, W, rim, face, mat):
    """Twelve sides and no hole: the tyre, its disc set back on the outer side, a flat one behind."""
    b = W / 2
    m.add(ring("TYRE", "solid_rubber", [(rim, -.80 * b), (R, -.84 * b), (R, .84 * b), (rim, .80 * b)]), ring("DISC", mat, [(rim, .80 * b), (0, face)]), ring("DISC", "castiron", [(0, -.80 * b), (rim, -.80 * b)]))


def ways(n=64, low=-.34):
    """Directions one looks from: all round, down to a little from below."""
    g, out = (1 + 5 ** .5) / 2, []
    for i in range(n):
        z = 1 - 2 * (i + .5) / n
        if z > low:
            r = math.sqrt(1 - z * z)
            out.append((r * math.cos(2 * math.pi * i / g), r * math.sin(2 * math.pi * i / g), z))
    return np.array(out)


def _sleek(V, T, N, most, worth=.012, off=4.5, slim_=.06, away_=.80, turn=.7, rounds=120):
    """Triangles taken out where neither the body nor its shine changes: a fine closed mesh with its true ways out ``N`` -> fewer of its own
    points. What counts is how far a point's place AND its way out lie off the triangle drawn instead (``worth`` = metres one radian is worth;
    ``most`` = metres), so that rows stay along a rounding's beginning and end and long triangles run along it. ``off`` = degrees the light may
    lean on an edge one can see. Points are left out, never moved."""
    n = len(V)
    H = np.concatenate([V, worth * N, np.ones((n, 1))], 1)
    a, u, v = H[T[:, 0], :6], H[T[:, 1], :6] - H[T[:, 0], :6], H[T[:, 2], :6] - H[T[:, 0], :6]
    e1 = u / np.maximum(np.linalg.norm(u, axis=1, keepdims=True), 1e-15)
    e2 = v - np.einsum("ij,ij->i", v, e1)[:, None] * e1
    e2 /= np.maximum(np.linalg.norm(e2, axis=1, keepdims=True), 1e-15)
    A = np.eye(6)[None] - e1[:, :, None] * e1[:, None] - e2[:, :, None] * e2[:, None]
    ar = np.linalg.norm(kit._normals(V, T), axis=1) / 2
    ar = np.maximum(ar, 1e-12)
    B = -np.einsum("ijk,ik->ij", A, a)
    G = np.zeros((len(T), 7, 7))
    G[:, :6, :6], G[:, :6, 6], G[:, 6, :6], G[:, 6, 6] = A, B, B, -np.einsum("ij,ij->i", B, a)
    G = (G * ar[:, None, None]).reshape(-1, 49)
    Q, W = np.zeros((n, 49)), np.zeros(n)
    for c in range(3):
        for k in range(49):
            Q[:, k] += np.bincount(T[:, c], G[:, k], n)
        W += np.bincount(T[:, c], ar, n)
    lean = math.sin(math.radians(off))
    refused, idle, luck = np.zeros(0, np.int64), 0, np.random.default_rng(3)
    for _ in range(rounds):
        E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
        E.sort(1)
        code, cnt = np.unique(E[:, 0] * n + E[:, 1], return_counts=True)
        E = np.stack([code // n, code % n], 1)
        S = (Q[E[:, 0]] + Q[E[:, 1]]).reshape(-1, 7, 7)
        area = W[E].sum(1)
        cost = np.stack([np.einsum("ij,ijk,ik->i", H[E[:, b]], S, H[E[:, b]]) for b in (1, 0)], 1) / area[:, None]
        rim = np.zeros(n, bool)                                                       # where the shine breaks off, or the piece ends: those stay
        rim[E[cnt != 2].ravel()] = True
        cost[rim[E]] = np.inf
        far = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1)
        cost += (.02 * most * far / .05)[:, None] ** 2
        for b in (0, 1):                                                               # one end may be refused and the other still go
            cost[np.isin(2 * code + b, refused), b] = np.inf
        way = cost.argmin(1)
        cost = cost.min(1)
        ok = (cost < most ** 2) & (cnt == 2)
        if ok.sum() < 8:
            if idle > 1 or not len(refused):
                break
            refused, idle = refused[:0], idle + 1
            continue
        k = min(int(ok.sum()) - 1, max(8, int(ok.sum() * .4)))
        ok &= cost <= np.partition(cost[ok], k)[k]
        rank = np.full(len(E), len(E))
        rank[:] = luck.permutation(len(E))                                             # among the cheap ones any order: by cost few are first among their neighbours
        rank[~ok] = len(E)
        low = np.full(n, len(E))
        for _twice in range(2):
            got = low.copy()
            for c in (0, 1):
                np.minimum.at(got, E[:, c], np.minimum(rank, low[E[:, 1 - c]]))
            low = got
        pick = np.flatnonzero(ok & (low[E[:, 0]] == rank) & (low[E[:, 1]] == rank))
        if not len(pick):
            break
        u, v = E[pick, way[pick]], E[pick, 1 - way[pick]]
        to, who = np.arange(n), np.full(n, -1)
        to[u], who[u] = v, np.arange(len(u))
        two = np.concatenate([E, E[:, ::-1]])
        b = two[who[two[:, 0]] >= 0]
        w = who[b[:, 0]]
        lo, hi = np.minimum(v[w], b[:, 1]), np.maximum(v[w], b[:, 1])
        at = np.minimum(np.searchsorted(code, lo * n + hi), len(code) - 1)
        bad = np.bincount(w, code[at] == lo * n + hi, len(u)) != 2                      # the two ends share exactly two neighbours
        d = V[b[:, 1]] - V[v[w]]                                                       # the new edges: does the light lean on them?
        L = np.linalg.norm(d, axis=1)
        m = N[b[:, 1]] + N[v[w]]
        leans = (L > .0075) & (np.abs(np.einsum("ij,ij->i", d, m)) > lean * L * np.linalg.norm(m, axis=1))
        bad[w[leans]] = True
        Z = to[T]
        touched = np.flatnonzero((who[T] >= 0).any(1) & (Z[:, 0] != Z[:, 1]) & (Z[:, 1] != Z[:, 2]) & (Z[:, 0] != Z[:, 2]))
        a0, a1 = kit._normals(V, T[touched]), kit._normals(V, Z[touched])
        l0, l1 = np.linalg.norm(a0, axis=1), np.linalg.norm(a1, axis=1)
        long = lambda F: np.stack([np.linalg.norm(V[F[:, c]] - V[F[:, c - 1]], axis=1) for c in range(3)], 1).max(1).clip(1e-9) ** 2     # noqa: E731
        slim = l1 / long(Z[touched]) < np.minimum(slim_, .8 * l0 / long(T[touched]))
        flat = a1 / np.maximum(l1, 1e-15)[:, None]
        away = np.min([np.einsum("ij,ij->i", flat, N[Z[touched][:, c]]) for c in range(3)], 0) < np.minimum(away_, np.min([np.einsum("ij,ij->i", a0 / np.maximum(l0, 1e-15)[:, None], N[T[touched][:, c]]) for c in range(3)], 0) - .02)
        turned = (np.einsum("ij,ij->i", a0, a1) < turn * l0 * l1) | slim | away
        bad[who[T[touched[turned]]].max(1)] = True
        refused = np.concatenate([refused, 2 * code[pick[bad]] + way[pick[bad]]])
        good = np.flatnonzero(~bad)
        if not len(good):
            continue
        idle, to = 0, np.arange(n)
        to[u[good]] = v[good]
        Q[v[good]] += Q[u[good]]
        W[v[good]] += W[u[good]]
        T = to[T]
        T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
    at, T = np.unique(T, return_inverse=True)
    return V[at], T.reshape(-1, 3), N[at]


def _shine(f, V):
    N, _v = K._grad(f, V)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)


def _lean(V, T, N, E):
    """How far the light leans on each edge ``E`` (sine), and its length."""
    d, m = V[E[:, 1]] - V[E[:, 0]], N[E[:, 0]] + N[E[:, 1]]
    L = np.linalg.norm(d, axis=1)
    return np.abs(np.einsum("ij,ij->i", d, m)) / np.maximum(L * np.linalg.norm(m, axis=1), 1e-12), L


def _mended(f, V, T, N, off=5.0, rounds=5):
    """The few long edges that cut straight through a rounding (a narrow lip between two openings) divided until the light lies on them."""
    for _ in range(rounds):
        E, of = K._edges(T)
        lean, L = _lean(V, T, N, E)
        bad = (lean > math.sin(math.radians(off))) & (L > .0065)
        if not bad.any():
            break
        P = (V[E[bad, 0]] + V[E[bad, 1]]) / 2
        for _i in range(12):
            g, v = K._way(f, P)
            P = P - g * np.clip(v, -.002, .002)[:, None]
        new = np.full(len(E), -1)
        new[bad] = len(V) + np.arange(bad.sum())
        V, N = np.concatenate([V, P]), np.concatenate([N, K._way(f, P)[0]])
        m = new[of]
        k = (m >= 0).sum(1)
        out = [T[k == 0]]
        for turn in range(3):
            t, q = np.roll(T, -turn, 1), np.roll(m, -turn, 1)
            i = (k == 1) & (q[:, 0] >= 0)
            out += [np.stack([t[i, 0], q[i, 0], t[i, 2]], 1), np.stack([q[i, 0], t[i, 1], t[i, 2]], 1)]
            i = (k == 2) & (q[:, 2] < 0)
            out += [np.stack([q[i, 0], t[i, 1], q[i, 1]], 1), np.stack([t[i, 0], q[i, 0], q[i, 1]], 1), np.stack([t[i, 0], q[i, 1], t[i, 2]], 1)]
        i = k == 3
        out += [np.stack([T[i, 0], m[i, 0], m[i, 2]], 1), np.stack([m[i, 0], T[i, 1], m[i, 1]], 1), np.stack([m[i, 2], m[i, 1], T[i, 2]], 1), m[i]]
        T = K._flip(f, V, np.concatenate(out), N, 2)
    return V, T


def blunt(a, b, r):
    """``machine_kit._round`` with a rounding ``r`` of its own at every point."""
    u, v = np.maximum(a + r, 0), np.maximum(b + r, 0)
    m, both = np.maximum(u, v), (u > 0) & (v > 0)
    m[both] *= (1 + (np.minimum(u, v)[both] / m[both]) ** K.SOFT) ** (1 / K.SOFT)
    return np.minimum(np.maximum(a, b), -r) + m


def skin(name, mat, f, h=.0085, rounds=8, most=None, off=None):
    """``machine_kit.cast`` for a skin the light runs along: first evened until nothing is left to divide (``cast`` stops after four rounds,
    in the middle of a long bend: flat places), then every point left out that neither the body nor its shine needs. ``most`` = metres and
    shine together a surface may be off (``_sleek``)."""
    close = K.close()
    most, off = most or (.00028 if close else .00035), off or (1.6 if close else 2.4)
    V, T = K.nets(f, h)
    M = K.m3.Manifold(K.m3.Mesh64(V, T.astype(np.uint64)))
    if M.status() == K.m3.Error.NoError:
        me = M.simplify(.0009).to_mesh64()
        V, T = np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts, int)
    V, T = K.evened(f, V, T, off, rounds if close else min(rounds, 6))
    V, T = _mended(f, V, T, _shine(f, V))
    N = _shine(f, V)
    if close:
        V, T, N = _sleek(V, T, N, most)
    else:                                                                              # from some way off: three times, with edges turned in between
        for again in (True, True, False):
            V, T, N = _sleek(V, T, N, most, off=5.9, slim_=.015, away_=.60, turn=.5)
            T = K._flip(f, V, T, N, 2) if again else T
    p = kit.part(name, mat, V, T, 40)
    g, _v = K._grad(f, p.V)
    n = np.linalg.norm(g, axis=1, keepdims=True)
    g = g / np.maximum(n, 1e-9)
    ok = (n[:, 0] > .7) & (np.einsum("ij,ij->i", g, p.N) > .60)
    p.N[ok] = g[ok]
    return p


def sleek(m, names, most=.0010):
    """Finished pieces from some way off, without what neither their shape nor their shine needs: tubes, a seat (never by a share)."""
    if m.near and not m.close:
        m.parts[:] = [sleeked(p, most) if p.name in names and len(p.T) > 60 and p.uv is None else p for p in m.parts]


def sleeked(p, most, off=5.9, times=1):
    _u, first, at = np.unique(np.concatenate([p.V.round(6), p.N.round(5) + 0.0], 1), axis=0, return_index=True, return_inverse=True)
    T = at.reshape(-1)[p.T]
    V, T, N = p.V[first], T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])], p.N[first]
    for _i in range(times):
        V, T, N = _sleek(V, T, N, most, off=off, slim_=.03, away_=.60, turn=.5)
    return Part(p.name, p.mat, V, T, N, p.node, p.lamp, p.zone)


def box(x0, x1, y0, y1, z0, z1):
    """A block that hides what lies behind it, of another module: (points, triangles)."""
    V = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float)
    T = np.array([(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)])
    return V, T


def block(outline, half):
    """The same with any outline from the side [(x, z), …], ``half`` wide to both sides."""
    me = kit.prism(kit.cross(np.asarray(outline, float)), kit.SIDE, -half, half).to_mesh64()
    return np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts, int)


CLEAR = ("clear", "glass", "pane")


WHOLE = ("COUNTERWEIGHT", "HOOD", "COVER", "SILL", "FENDER", "SEAT", "GUARD", "DOOR", "DASH", "COLUMN", "WELL")      # skins: whole so far round what is seen
ROUND = .045, .025                                                                 # metres: close, near


def hidden(parts, extra=(), least=300, only=None) -> dict:
    """{number of the part: which of its triangles no look from outside meets}. What moves on its own (a door, the
    steering wheel) hides nothing but itself, and nothing hides it: it may stand open. A skin stays as it is ``ROUND``
    metres behind every edge one sees, and at least one row: a thinned inside right up to an arch's edge tears the edge."""
    P = [(p.V, p.T, p.node) for p in parts if p.mat not in CLEAR] + [(V, T, "body") for V, T in extra]
    D, trees, out = ways(), {}, {}

    def tree(node):
        if node not in trees:
            use = [(V, T) for V, T, n in P if n == node]
            at = np.cumsum([0] + [len(V) for V, _T in use])
            trees[node] = BVHTree.FromPolygons(np.concatenate([V for V, _T in use]).tolist(), np.concatenate([T + a for (_V, T), a in zip(use, at)]).tolist())
        return trees[node]
    for k, p in enumerate(parts):
        if len(p.T) < least or p.mat in CLEAR or only is not None and p.name not in only:
            continue
        c, n = p.V[p.T].mean(1), kit._normals(p.V, p.T)
        n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-15)
        cast, dark, face = tree(p.node).ray_cast, np.ones(len(c), bool), n @ D.T
        for i, (a, q) in enumerate(zip((c + n * .0008).tolist(), face)):
            w = np.flatnonzero(q > .06)
            for d in D[w[np.argsort(-q[w], kind="stable")]].tolist():
                if cast(a, d)[0] is None:
                    dark[i] = False
                    break
        _u, at = np.unique(p.V.round(5), axis=0, return_inverse=True)                   # one row of triangles round what is seen stays
        T = at.reshape(-1)[p.T]
        lit = np.zeros(len(_u), bool)
        lit[T[~dark].ravel()] = True
        dark &= ~lit[T].any(1)
        if any(w in p.name for w in WHOLE) and dark.any() and not dark.all():
            near = KDTree(int(lit.sum()))
            for i, a in enumerate(_u[lit].tolist()):
                near.insert(a, i)
            near.balance()
            u = np.unique(T[dark])
            far = np.zeros(len(_u), bool)
            far[u] = [near.find(a)[2] > ROUND[0 if K.close() else 1] for a in _u[u].tolist()]
            dark &= far[T].all(1)
        out[k] = dark
    return out


def coarse(p: Part, dark, share=.08) -> Part:
    """The part with its triangles ``dark`` made ``share`` as many; their border stays point for point, the rest is not touched."""
    u, first, at = np.unique(p.V.round(6), axis=0, return_index=True, return_inverse=True)
    V, T = p.V[first], at.reshape(-1)[p.T]
    S = T[dark]
    S = S[(S[:, 0] != S[:, 1]) & (S[:, 1] != S[:, 2]) & (S[:, 0] != S[:, 2])]
    if len(S) < 24:
        return p
    E = np.sort(np.concatenate([S[:, [0, 1]], S[:, [1, 2]], S[:, [2, 0]]]), 1)
    code, n = np.unique(E[:, 0] * len(V) + E[:, 1], return_counts=True)
    rim = np.stack([code[n == 1] // len(V), code[n == 1] % len(V)], 1)
    x = len(V)                                                                         # two fans on every edge of the border hold its points
    hold = np.concatenate([np.concatenate([rim, np.full((len(rim), 1), x + i)], 1) for i in (0, 1)]) if len(rim) else np.zeros((0, 3), int)
    W = np.concatenate([V, [V.mean(0) + (9, 9, 9), V.mean(0) + (9, 9, -9)]])
    W1, S1 = kit.decimate(W, np.concatenate([S, hold]), int(share * len(S)) + len(hold))
    S1 = S1[(np.abs(W1[S1] - V.mean(0)) < 8).all((1, 2))]
    q = kit.part(p.name, p.mat, W1, S1, 35, p.node)
    D = np.unique(p.T[dark])                                                           # its shine as it was drawn: no seam where the two meet
    code, i = np.unique(p.V[D].round(6), axis=0, return_index=True)
    was = {tuple(a): p.N[D[j]] for a, j in zip(code.tolist(), i)}
    for j, a in enumerate(q.V.round(6).tolist()):
        n = was.get(tuple(a))
        if n is not None and n @ q.N[j] > .8:
            q.N[j] = n
    keep = p.T[~dark]
    used, K = np.unique(keep, return_inverse=True)
    return Part(p.name, p.mat, np.concatenate([p.V[used], q.V]), np.concatenate([K.reshape(-1, 3), q.T + len(used)]), np.concatenate([p.N[used], q.N]), p.node, p.lamp, p.zone)


def lighter(m, extra=(), share=.08, least=0, only=None):
    """The sheet's pieces with fewer triangles where nobody looks. ``extra`` = blocks (``box``) of what other modules put in front."""
    if m.light:
        return
    for k, dark in hidden(m.parts, extra, least or (160 if m.close else 90), only).items():
        p = m.parts[k]
        if p.uv is None and dark.sum() > 30:
            m.parts[k] = coarse(p, dark, share)
