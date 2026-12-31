"""Closed bodies for a 3D printer, made from a CAD part's triangles (task 0871). NumPy + manifold3d, no Blender; sizes are
**mm on the print** (the part already scaled down).

``shape(pos, tri, rules)`` -> ``Shape``: the part as one or more closed solids (``manifold3d.Manifold``) with its small
holes filled and its thin places as thick as ``rules.wall``, and what was done to it. In short:

1. ``read``: points at one place become one point, the triangles fall into bodies that hang together. A closed body
   is turned the right way out (its volume says which way that is; a closed hollow inside gets filled: nobody sees it,
   and powder or resin would stay in it). A body with a small opening gets it closed. Anything else is a **sheet**: a
   plate drawn without thickness.
2. ``fill_holes``: a hole is a piece of surface whose rims are all smaller than ``rules.hole`` and that goes *into* the
   part (the volume between it and its lids is negative). It is taken out and the rims get lids. A pin that sticks out
   of the same face has the same small rim but a positive volume: it stays.
3. ``thicken``: how thick a part is under each of its faces is measured with rays going in. A face with less than
   ``wall`` under it moves outwards by half of what is missing, whole, and the corners follow the faces that meet there
   (so a plate keeps its outline and its sharp edges, a wire stays round). When that would make the body run through
   itself (``pierced``), or the part is no clean surface at all, every thin triangle becomes a small solid of its own
   (the hull of the triangle with a ball round each corner) and they are melted together: always closed.

``pierced`` is the honest check: an edge of the mesh that goes through a face. Every body that was changed is checked.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

SMOOTH = math.cos(math.radians(32.0))      # faces that meet flatter than this are one round face
FLAT = math.cos(math.radians(1.0))         # … and flatter than this one flat face
MAX_HULLS = 6000                           # little solids melted together for one body at most
RAYS_PER_FACE = 7                          # places measured on one flat face at most
MAX_CURVED_RAYS = 6000                     # … and on all round faces of one body


@dataclass
class Rules:
    """What the printer can make, mm on the print."""

    wall: float = 0.8           # nothing thinner than this
    hole: float = 1.0           # holes and gaps under this are filled
    detail: float = 1.0         # things smaller than this are left out
    smooth: float = 0.025       # how far a surface may move to need fewer triangles


@dataclass
class Shape:
    bodies: list = field(default_factory=list)      # Manifolds, in the part's own axes
    holes: int = 0                                  # holes filled
    thin: float = 0.0                               # the thinnest place before (mm); 0 = nothing was too thin
    sheets: int = 0                                 # plates without thickness that got one
    turned: int = 0                                 # bodies that were inside out
    closed: int = 0                                 # small openings closed
    crumbs: int = 0                                 # bodies smaller than ``detail`` left out
    rough: int = 0                                  # bodies made of little solids (step 3's second way)
    lost: str = ""                                  # why nothing is left of it


def _mf():
    import manifold3d
    return manifold3d


def as_mesh(m) -> tuple:
    """(points (n, 3) float64, triangles (k, 3) int64) of a Manifold."""
    me = m.to_mesh64()
    return np.array(me.vert_properties, np.float64)[:, :3], np.array(me.tri_verts, np.int64)


_KEPT: list = []


def mesh_of(m) -> tuple:
    """``as_mesh`` for a body that is asked again and again (the last few are kept)."""
    for n, (q, got) in enumerate(_KEPT):
        if q is m:
            if n:
                _KEPT.insert(0, _KEPT.pop(n))
            return got
    got = as_mesh(m)
    _KEPT.insert(0, (m, got))
    del _KEPT[24:]
    return got


def solid(V, T):
    """A Manifold of a closed surface, or None."""
    mf = _mf()
    if len(T) < 4:
        return None
    m = mf.Manifold(mf.Mesh64(np.array(V, np.float64, order="C"), np.array(T, np.uint64, order="C")))
    if m.status() != mf.Error.NoError or m.is_empty():
        return None
    return m


def union(ms: list):
    mf = _mf()
    ms = [m for m in ms if m is not None and not m.is_empty()]
    if not ms:
        return mf.Manifold()
    # ``as_original``: manifold3d carries a row for every body a solid was ever made of through each later step; a railing
    # of a thousand little hulls made one cut of 12 triangles take 0.6 s instead of 1 ms
    return ms[0] if len(ms) == 1 else mf.Manifold.batch_boolean(ms, mf.OpType.Add).as_original()


def box_of(m) -> tuple:
    b = np.array(m.bounding_box(), np.float64)
    return b[:3], b[3:]


# ---- graphs of triangles ------------------------------------------------------------------------------------------


def moved(m, M):
    return m.transform(np.asarray(M, float)[:3, :4])


def cut_to(m, lo, hi):
    """The part of a body inside a box."""
    size = np.maximum(np.asarray(hi, float) - np.asarray(lo, float), 1e-6)
    a, b = box_of(m)
    if (a >= lo).all() and (b <= hi).all():
        return m
    return m ^ _mf().Manifold.cube(tuple(size)).translate(tuple(np.asarray(lo, float)))


def labels(n: int, a, b) -> np.ndarray:
    """0 … k-1 per item: the same number for items joined by the pairs (a, b)."""
    lab = np.arange(n)
    a, b = np.asarray(a, np.int64), np.asarray(b, np.int64)
    while len(a):
        ra, rb = lab[a], lab[b]
        lo, hi = np.minimum(ra, rb), np.maximum(ra, rb)
        if (lo == hi).all():
            break
        np.minimum.at(lab, hi, lo)
        while True:                                    # every item points at its root
            up = lab[lab]
            if (up == lab).all():
                break
            lab = up
    return np.unique(lab, return_inverse=True)[1].reshape(-1)


def half_edges(T) -> tuple:
    """(from, to, triangle) of the three edges of every triangle."""
    t = np.arange(len(T))
    return T[:, [0, 1, 2]].T.reshape(-1), T[:, [1, 2, 0]].T.reshape(-1), np.tile(t, 3)


def pairs(T, nv: int) -> tuple:
    """(half-edge i, half-edge j) for every edge exactly two triangles use, and the half-edges with no such partner."""
    f, to, _t = half_edges(T)
    key = np.minimum(f, to) * nv + np.maximum(f, to)
    order = np.argsort(key, kind="stable")
    k = key[order]
    start = np.flatnonzero(np.r_[True, k[1:] != k[:-1]])
    count = np.diff(np.r_[start, len(k)])
    two = start[count == 2]
    alone = np.ones(len(k), bool)
    alone[two] = alone[two + 1] = False
    return order[two], order[two + 1], np.sort(order[alone])


def normals(V, T) -> tuple:
    """(unit normals, areas) of the triangles."""
    c = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    n = np.linalg.norm(c, axis=1)
    return c / np.maximum(n, 1e-300)[:, None], n / 2.0


def volume(V, T) -> float:
    if not len(T):
        return 0.0
    o = V[T[0, 0]]
    a, b, c = V[T[:, 0]] - o, V[T[:, 1]] - o, V[T[:, 2]] - o
    return float(np.einsum("ij,ij->", a, np.cross(b, c)) / 6.0)


def compact(V, T) -> tuple:
    used, inv = np.unique(T, return_inverse=True)
    return V[used], inv.reshape(-1, 3)


def weld(pos, tri, tol: float) -> tuple:
    """Points closer than about ``tol`` become one; triangles without area go."""
    pos = np.asarray(pos, np.float64).reshape(-1, 3)
    tri = np.asarray(tri, np.int64).reshape(-1, 3)
    if not len(tri):
        return pos[:0], tri
    good = np.isfinite(pos).all(1)
    tri = tri[good[tri].all(1)]
    if not len(tri):
        return pos[:0], tri
    pos, tri = compact(pos, tri)
    for shift in (0.0, 0.5):                                 # twice, half a step apart: a pair on a step's border too
        q = np.floor((pos - pos.min(0)) / tol + shift).astype(np.int64)
        _u, first, inv = np.unique(q, axis=0, return_index=True, return_inverse=True)
        pos, tri = pos[first], inv.reshape(-1)[tri]
    bad = (tri[:, 0] == tri[:, 1]) | (tri[:, 1] == tri[:, 2]) | (tri[:, 2] == tri[:, 0])
    return pos, tri[~bad]


def _turn_alike(T, nv: int) -> np.ndarray:
    """The triangles turned so that neighbours run their shared edge opposite ways (a walk; small or broken files)."""
    i, j, _ = pairs(T, nv)
    f, _to, t = half_edges(T)
    same = f[i] == f[j]                                       # both run it the same way: one must turn
    near: dict = {}
    for a, b, s in zip(t[i].tolist(), t[j].tolist(), same.tolist()):
        near.setdefault(a, []).append((b, s))
        near.setdefault(b, []).append((a, s))
    turn = np.full(len(T), -1)
    for seed in range(len(T)):
        if turn[seed] >= 0:
            continue
        turn[seed] = 0
        todo = [seed]
        while todo:
            a = todo.pop()
            for b, s in near.get(a, ()):
                if turn[b] < 0:
                    turn[b] = turn[a] ^ int(s)
                    todo.append(b)
    out = T.copy()
    out[turn == 1] = out[turn == 1][:, ::-1]
    return out


def loops_of(f, to) -> list | None:
    """The closed rings of the directed edges (f -> to), each a list of points; None when they do not form plain rings."""
    nxt: dict = {}
    for a, b in zip(np.asarray(f).tolist(), np.asarray(to).tolist()):
        if a in nxt:
            return None
        nxt[a] = b
    out = []
    while nxt:
        a0, b = nxt.popitem()
        ring = [a0]
        while b != a0:
            ring.append(b)
            b = nxt.pop(b, None)
            if b is None:
                return None
        out.append(ring)
    return out


def _lid(V, ring: list) -> np.ndarray:
    """Triangles that close a ring; their edges run the ring the way it is given."""
    P = V[ring]
    c = P - P.mean(0)
    n = np.cross(c, np.roll(c, -1, axis=0)).sum(0)            # the ring's own direction
    length = np.linalg.norm(n)
    if len(ring) == 3 or length < 1e-30:
        return np.array([[ring[0], ring[k], ring[k + 1]] for k in range(1, len(ring) - 1)], np.int64)
    n = n / length
    x = np.cross(n, (1.0, 0, 0) if abs(n[0]) < 0.8 else (0, 1.0, 0))
    x /= np.linalg.norm(x)
    flat = np.stack([c @ x, c @ np.cross(n, x)], 1)
    t = np.asarray(_mf().triangulate([flat]), np.int64).reshape(-1, 3)
    return np.asarray(ring, np.int64)[t]


def _across(V, ring) -> float:
    P = V[ring]
    return 2.0 * float(np.linalg.norm(P - P.mean(0), axis=1).max())


# ---- 1. reading a part --------------------------------------------------------------------------------------------

def read(pos, tri, rules: Rules, tol: float) -> tuple:
    """(closed Manifolds, sheets [(V, T)], turned, closed openings)."""
    V, T = weld(pos, tri, tol)
    if not len(T):
        return [], [], 0, 0
    r = np.argmin(T, axis=1)                                   # the very same triangle twice: once is enough
    key = T[np.arange(len(T))[:, None], (r[:, None] + np.arange(3)) % 3]
    T = T[np.sort(np.unique(key, axis=0, return_index=True)[1])]
    i, j, _alone = pairs(T, len(V))
    x, y = _crowded(V, T)
    t = half_edges(T)[2]
    lab = labels(len(T), t[np.r_[i, x]], t[np.r_[j, y]])
    bodies, sheets, turned, closed = [], [], 0, 0
    order = np.argsort(lab, kind="stable")
    for rows in np.split(order, np.flatnonzero(np.diff(lab[order])) + 1):
        v, tt = compact(V, T[rows])
        a, b, alone = pairs(tt, len(v))
        f, to, _ = half_edges(tt)
        if (f[a] == f[b]).any():
            tt = _turn_alike(tt, len(v))
            a, b, alone = pairs(tt, len(v))
            f, to, _ = half_edges(tt)
            if (f[a] == f[b]).any():                          # a one-sided strip: no inside
                sheets.append((v, tt))
                continue
        if len(alone):                                        # edges run as often one way as the other are closed too
            e = np.minimum(f, to) * len(v) + np.maximum(f, to)
            u, back = np.unique(e[alone], return_inverse=True)
            open_ = np.bincount(back.reshape(-1), np.where(f[alone] < to[alone], 1.0, -1.0), minlength=len(u)) != 0
            alone = alone[open_[back.reshape(-1)]]
        if len(alone):
            rings = loops_of(to[alone], f[alone])
            area = float(normals(v, tt)[1].sum())
            lids = [_lid(v, r) for r in rings] if rings else []
            lid_area = sum(float(normals(v, x)[1].sum()) for x in lids if len(x))
            small = rings and max(_across(v, r) for r in rings) <= rules.hole
            if not rings or not (small or lid_area < 0.01 * area) or _flat(v, tt):
                sheets.append((v, tt))
                continue
            tt = np.concatenate([tt] + [x for x in lids if len(x)])
            closed += len(rings)
        vol = volume(v, tt)
        area = float(normals(v, tt)[1].sum())
        if abs(vol) < 1e-6 * area * float(np.ptp(v, axis=0).max()):       # folded flat: a plate drawn twice
            sheets.append(_one_side(v, tt))
            continue
        if vol < 0:
            tt = tt[:, ::-1]
            turned += 1
        m = solid(v, tt)
        if m is None:
            sheets.append((v, tt))
        else:
            bodies.append(m)
    # a closed body right inside another one of the part is its hollow (drawn the other way round): filled
    if turned and len(bodies) > 1:
        turned = max(0, turned - _inside_count(bodies))
    return bodies, sheets, turned, closed


def _crowded(V, T) -> tuple:
    """Pairs of half-edges at edges that more than two triangles use (two bodies that share a wall or touch along an
    edge): going round the edge through the solid side of a triangle, the first one that runs the edge the other way is
    its own body's."""
    f, to, t = half_edges(T)
    lo, hi = np.minimum(f, to), np.maximum(f, to)
    key = lo * len(V) + hi
    order = np.argsort(key, kind="stable")
    k = key[order]
    start = np.flatnonzero(np.r_[True, k[1:] != k[:-1]])
    count = np.diff(np.r_[start, len(k)])
    x, y = [], []
    for s, c in zip(start[count > 2], count[count > 2]):
        h = order[s:s + c]
        plus = f[h] == lo[h]
        if 2 * int(plus.sum()) != c:
            continue
        e = V[hi[h[0]]] - V[lo[h[0]]]
        e = e / max(np.linalg.norm(e), 1e-300)
        w = V[T[t[h]].sum(1) - f[h] - to[h]] - V[lo[h[0]]]     # to each triangle's third point
        u = w[0] - e * (w[0] @ e)
        u /= max(np.linalg.norm(u), 1e-300)
        ang = np.arctan2(w @ np.cross(e, u), w @ u)
        left = [int(q) for q in np.flatnonzero(~plus)]
        for p in np.flatnonzero(plus):
            way = [((ang[p] - ang[q]) % (2 * math.pi)) for q in left]
            way = [2 * math.pi if d < 1e-5 or d > 2 * math.pi - 1e-5 else d for d in way]
            q = left.pop(int(np.argmin(way)))
            x.append(h[p])
            y.append(h[q])
    return np.array(x, np.int64), np.array(y, np.int64)


def _flat(V, T) -> bool:
    P = V - V.mean(0)
    s = np.linalg.svd(P, compute_uv=False) if len(P) < 5000 else np.sqrt(np.maximum(np.linalg.eigvalsh(P.T @ P)[::-1], 0))
    return len(s) < 3 or s[2] < 1e-4 * s[0]


def _one_side(V, T) -> tuple:
    n, _a = normals(V, T)
    up = n @ n[int(np.argmax(normals(V, T)[1]))] > 0
    return compact(V, T[up])


def _inside_count(bodies) -> int:
    boxes = [box_of(m) for m in bodies]
    n = 0
    for k, (lo, hi) in enumerate(boxes):
        if any(o != k and (boxes[o][0] < lo).all() and (boxes[o][1] > hi).all() for o in range(len(boxes))):
            n += 1
    return n


# ---- 2. small holes ----------------------------------------------------------------------------------------------

def fill_holes(m, size: float) -> tuple:
    """(the body with its holes under ``size`` across filled, how many)."""
    V, T = as_mesh(m)
    i, j, _ = pairs(T, len(V))
    f, to, t = half_edges(T)
    n, _a = normals(V, T)
    sharp = (n[t[i]] * n[t[j]]).sum(1) < SMOOTH
    if not sharp.any():
        return m, 0
    si, sj = i[sharp], j[sharp]
    # the sharp edges fall into groups that touch: a small one is a rim. A rim is a plain ring: two edges a point
    rim = labels(len(V), f[si], to[si])
    lab = rim[f[si]]
    lo = np.full((rim.max() + 1, 3), np.inf)
    hi = -lo
    for idx in (f[si], to[si]):
        np.minimum.at(lo, rim[idx], V[idx])
        np.maximum.at(hi, rim[idx], V[idx])
    small = (np.linalg.norm(hi - lo, axis=1) <= size * 1.42) & ((hi - lo).max(1) <= size)
    deg = np.bincount(np.r_[f[si], to[si]], minlength=len(V))
    odd = np.zeros(len(small), bool)
    odd[rim[deg > 2]] = True
    small &= ~odd
    cut = small[lab]
    if not cut.any():
        return m, 0
    # the surface falls apart along the small rims
    whole = ~sharp
    ci, cj = np.r_[i[whole], si[~cut]], np.r_[j[whole], sj[~cut]]
    part = labels(len(T), t[ci], t[cj])
    k = part.max() + 1
    if k == 1:
        return m, 0
    edge_h = np.r_[si[cut], sj[cut]]                          # the half-edges on the rims, from both sides
    owner = part[t[edge_h]]
    main = int(np.argmax(np.bincount(part, normals(V, T)[1], minlength=k)))
    away = np.zeros(k, bool)
    lids_of: dict = {}
    for p in np.unique(owner):
        if p == main:
            continue
        h = edge_h[owner == p]
        rings = loops_of(to[h], f[h])
        if not rings:
            continue
        lids = [_lid(V, r) for r in rings]
        faces = np.concatenate([T[part == p]] + lids)
        if volume(V, faces) < -1e-3 * float(normals(V, faces)[1].sum()) * float(np.ptp(V[faces], axis=(0, 1)).max()):
            away[p] = True
            lids_of[int(p)] = rings
    if not away.any():
        return m, 0
    # rims between a piece that goes and one that stays get a lid
    stay = ~away[part]
    h = edge_h[~away[owner]]
    other = np.r_[part[t[sj[cut]]], part[t[si[cut]]]][~away[owner]]
    h = h[away[other]]
    rings = loops_of(to[h], f[h])
    if rings is None:
        return m, 0
    new = solid(*compact(V, np.concatenate([T[stay]] + [_lid(V, r) for r in rings])))
    if new is None or new.volume() < m.volume() * (1 - 1e-9) or pierced(new, 4000):
        return m, 0
    # holes, not faces: pieces that go and hang together count once
    gone = np.flatnonzero(away)
    both = away[part[t[si[cut]]]] & away[part[t[sj[cut]]]]
    join = labels(k, part[t[si[cut]]][both], part[t[sj[cut]]][both])
    return new, len(np.unique(join[gone]))


# ---- 3. thin places ----------------------------------------------------------------------------------------------

def faces_of(V, T) -> tuple:
    """(face number per triangle, flat? per face): flat faces, and round ones as a whole."""
    i, j, _ = pairs(T, len(V))
    t = half_edges(T)[2]
    n, a = normals(V, T)
    dot = (n[t[i]] * n[t[j]]).sum(1)
    flat = labels(len(T), t[i][dot > FLAT], t[j][dot > FLAT])
    k = flat.max() + 1
    # a flat face of one or two triangles whose neighbour bends on gently is a facet of a round face
    soft = (dot > SMOOTH) & (dot <= FLAT)
    bend = np.zeros(k, bool)
    bend[flat[t[i][soft]]] = bend[flat[t[j][soft]]] = True
    round_ = soft & bend[flat[t[i]]] & bend[flat[t[j]]]
    face = labels(len(T), np.r_[t[i][dot > FLAT], t[i][round_]], np.r_[t[j][dot > FLAT], t[j][round_]])
    is_flat = np.ones(face.max() + 1, bool)
    is_flat[face[t[i][round_]]] = False
    return face, is_flat


def _points_on(V, T, rows, count: int) -> np.ndarray:
    """Up to ``count`` places spread over the triangles ``rows`` by area (always the same ones), each with its triangle."""
    a = normals(V, T[rows])[1]
    total = a.sum()
    if total <= 0:
        return np.zeros((0, 3)), np.zeros(0, np.int64)
    if len(rows) <= 2 and count >= 5:
        w = np.array([[1, 1, 1], [4, 1, 1], [1, 4, 1], [1, 1, 4]], float)
        w /= w.sum(1)[:, None]
        P = np.einsum("wk,tkj->twj", w, V[T[rows]]).reshape(-1, 3)
        return P, np.repeat(rows, len(w))
    cum = np.cumsum(a) / total
    u = (np.arange(count) + 0.5) / count
    pick = np.minimum(np.searchsorted(cum, u), len(rows) - 1)
    r = np.random.default_rng(7).random((count, 2))
    s = np.sqrt(r[:, 0] * 0.8 + 0.1)
    w = np.stack([1 - s, s * (1 - r[:, 1]), s * r[:, 1]], 1)
    return np.einsum("ck,ckj->cj", w, V[T[rows[pick]]]), rows[pick]


def under(m, P, N, reach: float) -> np.ndarray:
    """How much of the body lies under each place ``P`` of its surface with normal ``N`` (inf: more than ``reach``)."""
    out = np.full(len(P), np.inf)
    eps = reach * 1e-5
    A = P + N * eps
    B = P - N * reach
    span = reach + eps
    cast = m.ray_cast
    for k in range(len(P)):
        depth = 0
        for h in cast(tuple(A[k]), tuple(B[k])):
            d = h.distance * span - eps
            back = h.normal[0] * N[k, 0] + h.normal[1] * N[k, 1] + h.normal[2] * N[k, 2]
            if back > 0.0:
                depth += 1
            elif d > eps * 0.5 and back < -0.35 and depth <= 1:
                out[k] = d
                break
            else:
                depth -= 1
    return out


def pierced(m, most: int = 0) -> int:
    """How many edges of the body's mesh go through one of its faces (0 = clean). ``most``: a bigger mesh is not
    looked at (0 = always)."""
    V, T = as_mesh(m)
    if most and len(T) > most:
        return 0
    f, to, _ = half_edges(T)
    once = f < to
    A, B = V[f[once]], V[to[once]]
    L = np.linalg.norm(B - A, axis=1)
    size = float(np.ptp(V, axis=0).max())
    D = (B - A) / np.maximum(L, 1e-300)[:, None]
    bad = 0
    tol = max(1e-7 * size, 1e-6)
    cast = m.ray_cast
    for k in np.flatnonzero(L > 4 * tol):
        for h in cast(tuple(A[k]), tuple(B[k])):
            d = h.distance * L[k]
            if tol < d < L[k] - tol and abs(h.normal[0] * D[k, 0] + h.normal[1] * D[k, 1] + h.normal[2] * D[k, 2]) > 1e-4:
                bad += 1
                break
    return bad


def _corner_angles(V, T) -> np.ndarray:
    out = np.empty((len(T), 3))
    for k in range(3):
        a, b = V[T[:, (k + 1) % 3]] - V[T[:, k]], V[T[:, (k + 2) % 3]] - V[T[:, k]]
        c = (a * b).sum(1) / np.maximum(np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1), 1e-300)
        out[:, k] = np.arccos(np.clip(c, -1, 1))
    return out


def offsets(V, T, d) -> np.ndarray:
    """How each point moves when every triangle moves ``d`` (per triangle) along its normal: the shortest way that puts
    the point on all its moved faces."""
    n, _a = normals(V, T)
    w = _corner_angles(V, T)
    A = np.zeros((len(V), 3, 3))
    b = np.zeros((len(V), 3))
    nn = n[:, :, None] * n[:, None, :]
    for k in range(3):
        np.add.at(A, T[:, k], w[:, k, None, None] * nn)
        np.add.at(b, T[:, k], (w[:, k] * d)[:, None] * n)
    val, vec = np.linalg.eigh(A)
    keep = val > 0.04 * np.maximum(val[:, 2:3], 1e-300)
    inv = np.where(keep, 1.0 / np.where(keep, val, 1.0), 0.0)
    x = np.einsum("nij,nj,nkj,nk->ni", vec, inv, vec, b)
    far = np.linalg.norm(x, axis=1)
    most = np.zeros(len(V))
    for k in range(3):
        np.maximum.at(most, T[:, k], np.abs(d))
    lim = 2.5 * most
    return x * np.minimum(1.0, lim / np.maximum(far, 1e-300))[:, None]


_BALL = np.array([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1)
                  if abs(x) + abs(y) + abs(z) in (1, 3)], float)
_BALL /= np.linalg.norm(_BALL, axis=1)[:, None]


def thick_triangles(V, T, r):
    """The triangles as little solids ``r`` thick on every side (a number, or one per triangle), melted together."""
    mf = _mf()
    r = np.broadcast_to(np.asarray(r, float), (len(T),))
    if len(T) > MAX_HULLS:                                    # too many: points in one cell of a grid become one
        cell = float(np.median(r))
        for _ in range(12):
            q = np.floor(V / cell).astype(np.int64)
            _u, first, inv = np.unique(q, axis=0, return_index=True, return_inverse=True)
            t = inv.reshape(-1)[T]
            ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 2] != t[:, 0])
            _k, one = np.unique(np.sort(t[ok], 1), axis=0, return_index=True)
            if len(one) <= MAX_HULLS:
                break
            cell *= 1.4
        V, T, r = V[first], t[ok][one], r[ok][one]
    hulls = []
    for tri, rr in zip(V[T], r):
        hulls.append(mf.Manifold.hull_points((tri[:, None, :] + _BALL[None] * rr).reshape(-1, 3)))
    return union(hulls)


def thick_sheet(V, T, wall: float) -> tuple:
    """A plate without thickness as a solid ``wall`` thick, half on each side. (Manifold, made of little solids?)"""
    i, j, alone = pairs(T, len(V))
    f, to, _t = half_edges(T)
    plain = not (f[i] == f[j]).any() and loops_of(f[alone], to[alone]) is not None
    if plain:
        x = offsets(V, T, np.full(len(T), wall / 2.0))
        n = len(V)
        a, b = f[alone], to[alone]
        rim = np.concatenate([np.stack([b, a, a + n], 1), np.stack([b, a + n, b + n], 1)])
        W = np.concatenate([V + x, V - x])
        F = np.concatenate([T, T[:, ::-1] + n, rim])
        N0, _ = normals(V, T)
        N1, A1 = normals(W, F[:2 * len(T)])
        folded = ((np.concatenate([N0, -N0]) * N1).sum(1) < 0.2) & (A1 > 0)
        m = solid(W, F) if not folded.any() else None
        if m is not None and m.volume() > 0 and not pierced(m):
            return m, False
    return thick_triangles(V, T, wall / 2.0), True


def thicken(m, wall: float) -> tuple:
    """(the body with nothing thinner than about ``wall``, its thinnest place before (0 = nothing thin), made of little
    solids?)."""
    V, T = as_mesh(m)
    n, area = normals(V, T)
    face, is_flat = faces_of(V, T)
    k = len(is_flat)
    order = np.argsort(face, kind="stable")
    groups = np.split(order, np.flatnonzero(np.diff(face[order])) + 1)
    curved = int(sum(len(g) for g, fl in zip(groups, is_flat) if not fl))
    share = min(1.0, MAX_CURVED_RAYS / max(1, curved))
    P, N, G, W, R = [], [], [], [], []
    for g, rows in enumerate(groups):
        if is_flat[g]:
            p, src = _points_on(V, T, rows, RAYS_PER_FACE)
        elif share >= 1.0:
            p, src = V[T[rows]].mean(1), rows
        else:
            p, src = _points_on(V, T, rows, max(8, int(len(rows) * share)))
        P.append(p)
        N.append(n[src])
        G.append(np.full(len(p), g))
        W.append(area[src] if not is_flat[g] and share >= 1.0 else np.full(len(p), 1.0))
        R.append(src)
    P, N, G, W, R = (np.concatenate(x) for x in (P, N, G, W, R))
    t = under(m, P, N, wall * 1.02)
    thin = t < wall * 0.985
    if not thin.any():
        return m, 0.0, False
    d = np.zeros(len(T))
    weight = np.bincount(G, W, minlength=k)
    part = np.bincount(G, W * thin, minlength=k) / np.maximum(weight, 1e-300)
    least = np.inf
    for g in np.flatnonzero(part > 0):
        here = G == g
        if is_flat[g] or share < 1.0:
            if part[g] < 0.25:
                continue
            q = float(np.median(t[here & thin]))
            d[groups[g]] = (wall - q) / 2.0
        else:
            if part[g] < 0.02:
                continue
            q = float(t[here & thin].min())
            miss = np.zeros(len(T))
            miss[R[here & thin]] = (wall - t[here & thin]) / 2.0
            d[groups[g]] = _calm(V, T, groups[g], miss[groups[g]]) if part[g] < 0.9 else \
                np.where(miss[groups[g]] > 0, miss[groups[g]], np.median(miss[R[here & thin]]))
        least = min(least, q)
    if not d.any():
        return m, 0.0, False
    x = offsets(V, T, d)
    N1, A1 = normals(V + x, T)
    folded = ((n * N1).sum(1) < 0.0) & (A1 > 1e-9)
    new = solid(V + x, T) if not folded.any() else None
    if new is not None and new.volume() > m.volume() and not pierced(new):
        return new, float(least), False
    rows = np.flatnonzero(d > 0)
    same = float(np.percentile(d[rows], 90))                   # one thickness: neighbours then share their corners
    return union([m, thick_faces(m, V, T, rows, groups, same)]), float(least), True


def thick_faces(m, V, T, rows, groups, r: float):
    """As ``thick_triangles``, but a whole face at once where that is the same: a flat face without holes or notches,
    and a straight round bar (its skin's hull is the bar itself). A railing then stays a few hundred triangles."""
    mf = _mf()
    want = np.zeros(len(T), bool)
    want[rows] = True
    solids, rest = [], []
    for g in groups:
        g = g[want[g]] if want[g].mean() < 0.5 else g
        if not len(g) or not want[g].any():
            continue
        if len(g) < 2:
            rest.append(g)
            continue
        P = V[np.unique(T[g])]
        n = np.cross(V[T[g, 1]] - V[T[g, 0]], V[T[g, 2]] - V[T[g, 0]])
        area = np.linalg.norm(n, axis=1).sum() / 2
        mean = n.sum(0)
        whole = False
        if np.linalg.norm(mean) > 1.999 * area:                # flat: its outline's hull has the same area?
            mean = mean / np.linalg.norm(mean)
            thin = mf.Manifold.hull_points(np.concatenate([P - mean * 0.01, P + mean * 0.01]))
            whole = not thin.is_empty() and thin.volume() / 0.02 < 1.03 * area
        else:
            h = mf.Manifold.hull_points(P)
            whole = not h.is_empty() and h.volume() > 0 and (h ^ m).volume() > 0.85 * h.volume()
            if whole:
                P = as_mesh(h.simplify(min(0.05, 0.25 * r)))[0]
        if whole:
            solids.append(mf.Manifold.hull_points((P[:, None, :] + _BALL[None] * r).reshape(-1, 3)))
        else:
            rest.append(g)
    if rest:
        solids.append(thick_triangles(V, T[np.concatenate(rest)], r))
    return union(solids)


def _calm(V, T, rows, miss) -> np.ndarray:
    """A round face that is thin only in places: what is missing, spread a little to its neighbours (no steps)."""
    v, t = compact(V, T[rows])
    val = miss.copy()
    for _ in range(3):
        s = np.zeros(len(v))
        c = np.zeros(len(v))
        for k in range(3):
            np.add.at(s, t[:, k], val)
            np.add.at(c, t[:, k], 1.0)
        val = np.maximum(miss, (s / np.maximum(c, 1))[t].mean(1))
    return val


# ---- a part --------------------------------------------------------------------------------------------------------

def lighter(m, tol: float, wall: float = 0.0):
    """Fewer triangles, no point further than ``tol`` – and never more than a tenth of how thick the body is. What is
    thinner than ``wall`` gets thicker anyway: there the round of a pipe needs only a few faces."""
    a = m.surface_area()
    mean = 2.0 * m.volume() / a if a > 0 else 0.0
    most = min(tol, 0.1 * mean) if mean >= 0.5 * wall else min(0.06, 0.3 * mean)
    out = m.simplify(most).as_original() if mean > 0 else m
    return out if not out.is_empty() and out.volume() > 0.8 * m.volume() else m


def shape(pos, tri, rules: Rules, tol: float = 1e-6) -> Shape:
    """A part's triangles (mm on the print) as closed solids that can be printed. ``tol``: points this close are one."""
    out = Shape()
    pos, tri = np.asarray(pos, float).reshape(-1, 3), np.asarray(tri, np.int64).reshape(-1, 3)
    if len(tri) and (tri.min() < 0 or tri.max() >= len(pos)):
        tri = tri[((tri >= 0) & (tri < len(pos))).all(1)]
    good = np.isfinite(pos).all(1)
    if not good.all():                                         # a point that is no number: its triangles go, the rest is closed
        tri = tri[good[tri].all(1)]
        pos = np.where(good[:, None], pos, pos[good].mean(0) if good.any() else 0.0)
    if len(pos):
        if float(np.ptp(np.asarray(pos), axis=0).max()) < rules.detail:
            out.lost = "smaller than the smallest detail"
            return out
    bodies, sheets, out.turned, out.closed = read(pos, tri, rules, tol)
    if not bodies and not sheets:
        out.lost = "it has no surface"
        return out
    done, least = [], np.inf
    for m in bodies:
        lo, hi = box_of(m)
        if (hi - lo).max() < rules.detail:
            out.crumbs += 1
            continue
        m, n = fill_holes(m, rules.hole)                      # before: with fewer corners a small hole's wall is all edges
        m, again = fill_holes(lighter(m, rules.smooth), rules.hole)
        n += again
        m = lighter(m, rules.smooth, rules.wall)
        out.holes += n
        m, thin, rough = thicken(m, rules.wall)
        if thin:
            least = min(least, thin)
        out.rough += rough
        done.append(lighter(m, 2 * rules.smooth if rough else rules.smooth))
    for v, t in sheets:
        if float(np.ptp(v, axis=0).max()) < rules.detail:
            out.crumbs += 1
            continue
        m, rough = thick_sheet(v, t, rules.wall)
        if m.is_empty():
            out.crumbs += 1
            continue
        out.sheets += 1
        out.rough += rough
        done.append(lighter(m, rules.smooth))
    out.thin = 0.0 if not np.isfinite(least) else least
    if not done:
        out.lost = "smaller than the smallest detail"
        return out
    whole = union(done)
    out.bodies = [b for b in whole.decompose() if b.volume() > 0]
    return out


def without_hollows(m) -> tuple:
    """(the bodies of a solid with the closed hollows inside them filled, hollows filled)."""
    keep, holes = [], 0
    for b in m.decompose():
        if b.volume() > 0:
            keep.append(b)
        else:
            holes += 1
    return keep, holes
