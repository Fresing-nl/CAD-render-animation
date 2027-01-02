"""The bore goes on out of the hill as a tube cut off at a slant: fast lines, against the bang of air."""

import numpy as np

from .. import rail_tunnel_shapes as T
from ..rail_work_row import Mouth

MOUTH = Mouth("hood", "Slanted tube", "A smooth tube comes out of the hill and is cut off at a slant with openings in its side, against the bang of air on fast lines.", 14.0,
              "concrete", (1990, 9999), ("de", "jp", "uk"))


def build(m, e):
    s = e.s
    T.face(m, e, "", band=False, rail=True)
    if e.front < 3.0:
        return
    a, b = T.bore(s, e.l, e.r), T.bore(s, e.l, e.r, s.wall)
    k = len(a)
    H = s.crown - e.f
    n = 22
    start = 0.5 * e.th - 0.02
    # every line along the tube ends where the slant cuts it: far out at its foot, early at its crown
    reach = lambda z: start + (e.front - start) * (1.0 - 0.72 * np.clip((z - e.f) / H, 0.0, 1.0) ** 1.15)            # noqa: E731
    f = np.linspace(0.0, 1.0, n + 1)

    def skin(prof, turn):
        d = start + (reach(prof[:, 1])[None] - start) * f[:, None]
        u = e.along(d)
        p, _q, nn = s.at(u.ravel())
        left = np.concatenate([nn, np.zeros((len(nn), 1))], 1)
        l, _r = s.edges(u.ravel())
        y = np.tile(prof[:, 0], n + 1) + (l - e.l)
        V = p + left * y[:, None] + T.Z * np.tile(prof[:, 1], n + 1)[:, None]
        i, j = np.meshgrid(np.arange(n), np.arange(k - 1), indexing="ij")
        ok = np.ones(i.shape, bool)
        z = 0.5 * (prof[:-1, 1] + prof[1:, 1])               # the openings for the air: low on both sides, every third field
        for x in (4, 8, 12):
            ok[x:x + 2] &= ~((z > 2.5) & (z < 0.62 * s.crown + 0.4))
        i, j = i[ok], j[ok]
        F = np.stack([i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j], 1)
        m.add(V, [F[:, ::-1] if turn else F], "concrete", np.column_stack([u.ravel(), np.tile(prof[:, 1], n + 1), np.full(len(V), 0.5)]), np.tile(s.crown - prof[:, 1], n + 1), smooth=True, closed=False)
        return V.reshape(n + 1, k, 3), ok
    flip = e.way > 0
    I, ok = skin(a, flip)
    O, _ok = skin(b, not flip)
    F = []
    V = np.concatenate([I.reshape(-1, 3), O.reshape(-1, 3)])
    q = len(I) * k
    for i in range(n):                                       # the edges of the openings
        for j in range(k - 1):
            if ok[i, j]:
                continue
            for (i0, j0), (i1, j1), nb in (((i, j), (i, j + 1), i > 0 and ok[i - 1, j]), ((i + 1, j), (i + 1, j + 1), i < n - 1 and ok[i + 1, j]), ((i, j), (i + 1, j), j > 0 and ok[i, j - 1]), ((i, j + 1), (i + 1, j + 1), j < k - 2 and ok[i, j + 1])):
                if nb:
                    F.append((i0 * k + j0, i1 * k + j1, i1 * k + j1 + q, i0 * k + j0 + q))
    if F:
        F = np.array(F)
        m.add(V, [F], "concrete", closed=False)
    j = np.arange(k - 1)                                     # the slanted end itself
    R = np.concatenate([I[-1], O[-1]])
    m.add(R, [np.stack([j, j + 1, j + 1 + k, j + k], 1)], "concrete", closed=False)
    for sg in (0, -1):                                       # a kerb it stands on
        P = O[:, sg] + T.Z * 0.0
        m.bars([P[0] + T.Z * 0.1], [P[-1] + T.Z * 0.1], T.rect(0.5, 0.5), T.Z, "concrete")
