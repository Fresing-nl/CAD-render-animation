"""How deep one closed mesh stands in another (task 0813), mm: points of the one's surface near the places where the two
cut each other, inside the other by its winding number (safe with a mesh of several closed pieces), their distance to its
surface by a BVH tree. ``depth(a, b)`` takes anything with ``verts`` and ``tris`` (``core.lifting_shapes.Mesh``)."""

import numpy as np
from mathutils.bvhtree import BVHTree

NEAR = 0.03                 # m: points this close to a cut are looked at
STEP = 0.02                 # m: a triangle with a longer side gets points between its corners too


def pieces(m) -> np.ndarray:
    """The closed piece each vertex belongs to."""
    T = np.asarray(m.tris)
    lab = np.arange(len(m.verts))
    while True:
        low = lab[T].min(1)
        new = lab.copy()
        for j in range(3):
            np.minimum.at(new, T[:, j], low)
        new = new[new]
        if (new == lab).all():
            return lab
        lab = new


def surface_points(m) -> np.ndarray:
    V, T = np.asarray(m.verts, float), np.asarray(m.tris)
    P = V[T]
    big = P[np.linalg.norm(P[:, [1, 2, 0]] - P, axis=2).max(1) > STEP]
    out = [V, P.mean(1)]
    for a in (0.25, 0.5, 0.75):
        out += [big[:, k] * (1 - a) + big[:, (k + 1) % 3] * a for k in range(3)]
    return np.vstack(out)


def winding(P, A) -> np.ndarray:
    a, b, c = (A[None, :, k] - P[:, None] for k in range(3))
    la, lb, lc = (np.linalg.norm(x, axis=2) for x in (a, b, c))
    num = np.einsum("ijk,ijk->ij", a, np.cross(b, c))
    den = la * lb * lc + (a * b).sum(2) * lc + (b * c).sum(2) * la + (c * a).sum(2) * lb
    return (2 * np.arctan2(num, den)).sum(1) / (4 * np.pi)


def _tree(m):
    return BVHTree.FromPolygons(np.asarray(m.verts, float).tolist(), np.asarray(m.tris).tolist(), epsilon=0)


def apart(a, b) -> bool:
    return bool((a.verts.min(0) > b.verts.max(0)).any() or (a.verts.max(0) < b.verts.min(0)).any())


def _cells(X) -> set:
    return {tuple(x) for x in np.floor(X / NEAR).astype(int)}


def depth(a, b, trees: dict | None = None) -> float:
    """The deepest point of ``a``'s surface inside ``b``, mm (0: they do not cut each other)."""
    if apart(a, b):
        return 0.0
    trees = {} if trees is None else trees
    for m in (a, b):
        if id(m) not in trees:
            trees[id(m)] = _tree(m)
    cut = trees[id(a)].overlap(trees[id(b)])
    if not cut:
        return 0.0
    c = np.array(cut)
    at = np.asarray(a.verts)[np.asarray(a.tris)[np.unique(c[:, 0])]].reshape(-1, 3)
    P = surface_points(a)
    P = P[((P > at.min(0) - NEAR) & (P < at.max(0) + NEAR)).all(1)]
    use = {(x + i, y + j, z + k) for x, y, z in _cells(at) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)}
    P = P[[tuple(x) in use for x in np.floor(P / NEAR).astype(int)]]
    V, T, lab = np.asarray(b.verts, float), np.asarray(b.tris), pieces(b)
    best = 0.0
    for q in np.unique(lab[T[np.unique(c[:, 1])][:, 0]]):
        A = V[T[lab[T[:, 0]] == q]]
        Q = P[((P > A.min((0, 1))) & (P < A.max((0, 1)))).all(1)]
        if not len(Q):
            continue
        t = BVHTree.FromPolygons(A.reshape(-1, 3).tolist(), [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(A))],
                                 epsilon=0)
        near = [t.find_nearest(p) for p in Q.tolist()]
        d = np.array([x[3] for x in near])
        side = ((Q - np.array([x[0] for x in near])) * np.array([x[1] for x in near])).sum(1) / np.maximum(d, 1e-9)
        keep = (side < 0.999) & (d > 4e-4)            # (straight above a face = outside)
        Q, d = Q[keep], d[keep]
        order, n = np.argsort(-d), max(1, int(1e6 // len(A)))
        for i in range(0, len(order), n):
            k = order[i:i + n]
            if d[k[0]] * 1000 <= best:
                break
            inside = np.flatnonzero(np.abs(winding(Q[k], A)) > 0.5)
            if len(inside):
                best = float(d[k[inside[0]]] * 1000)
                break
    return best
