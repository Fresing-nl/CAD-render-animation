"""What hangs in the air on a drawn boat (task 0892d): the mesh cut into the bits that hold together, bits within ``gap`` metres of each other joined, and every group that is not joined to the
hull named, with how far it is from the nearest thing. Used by ``tests/test_harbour_boats.py``."""
import numpy as np


def bits(parts):
    """[(name, points, triangles)]: every connected bit of every part."""
    out = []
    for p in parts:
        V, T = np.asarray(p.V, float), np.asarray(p.T)
        if not len(T):
            continue
        inv = np.unique(np.round(V, 4), axis=0, return_inverse=True)[1].ravel()
        t, lab = inv[T], np.arange(inv.max() + 1)
        while True:
            low, new = lab[t].min(1), lab.copy()
            for k in range(3):
                np.minimum.at(new, t[:, k], low)
            new = new[new]
            if (new == lab).all():
                break
            lab = new
        for u in np.unique(lab[t[:, 0]]):
            q = T[lab[t[:, 0]] == u]
            w, i = np.unique(q, return_inverse=True)
            out.append((p.name, V[w], i.reshape(-1, 3)))
    return out


def loose(parts, gap=.03, reach=.6):
    """[(names, middle, metres to the nearest fast thing, its name)], worst first."""
    from mathutils.bvhtree import BVHTree
    B = bits(parts)
    lo, hi = np.array([b[1].min(0) for b in B]) - gap, np.array([b[1].max(0) for b in B]) + gap
    kept = {}

    def tree(i):
        if i not in kept:
            kept[i] = BVHTree.FromPolygons(B[i][1].tolist(), B[i][2].tolist())
        return kept[i]

    def touch(a, b):
        P = B[a][1]
        P = P[((P >= lo[b]) & (P <= hi[b])).all(1)]
        P = P[::max(1, len(P) // 300)]
        return any(tree(b).find_nearest(q.tolist(), gap)[0] is not None for q in P)

    def group(start):
        got, todo = list(start), list(start)
        free[start] = False
        while todo:
            i = todo.pop()
            for j in np.nonzero(free & (lo <= hi[i]).all(1) & (hi >= lo[i]).all(1))[0]:
                if touch(i, j) or touch(j, i) or tree(i).overlap(tree(j)):
                    free[j] = False
                    todo.append(j)
                    got.append(j)
        return got

    free = np.ones(len(B), bool)
    group([i for i, b in enumerate(B) if b[0].startswith("HULL")])
    out = []
    while free.any():
        g = group([int(np.nonzero(free)[0][0])])
        P = np.concatenate([B[i][1] for i in g])
        P = P[::max(1, len(P) // 200)]
        best, who, own = reach, "", set(g)
        for j in np.nonzero((lo <= P.max(0) + reach).all(1) & (hi >= P.min(0) - reach).all(1))[0]:
            if j not in own:
                for q in P:
                    r = tree(j).find_nearest(q.tolist(), best)
                    if r[0] is not None and r[3] < best:
                        best, who = r[3], B[j][0]
        out.append((sorted({B[i][0] for i in g})[:4], tuple(np.round((P.min(0) + P.max(0)) / 2, 2).tolist()), round(best, 3), who))
    return sorted(out, key=lambda q: -q[2])
