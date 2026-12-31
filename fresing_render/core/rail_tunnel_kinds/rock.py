"""A hole blasted in the bare rock, only its first metres lined."""

import numpy as np

from .. import rail_tunnel_shapes as T
from ..rail_work_row import Mouth
from ._ground import walled

MOUTH = Mouth("rock", "Hole in the rock", "The track goes straight into rough rock, only a thin lining shows. Broken ledges beside it, no wall at all: mountain lines.", 12.0, "",
              (1870, 9999), ("ch", "no", "ca"), roof=False)


def _top(s, d, front):
    return np.interp(d, [0.0, max(front, 0.1)], [s.crown + 1.0, 1.5])


def ground(s, way, d, y, left, right, z, H, out, fill, cut, fade):
    return walled(s, d, y, left, right, z, H, out, cut, _top(s, d, s.fronts[1 if way > 0 else 0]), fade, 0.9)


def _noise(p, rng_seed):
    """Broken layers: blocks of several sizes, a number per place."""
    out = np.zeros(len(p))
    for k, (size, amp) in enumerate(((2.6, 0.42), (1.1, 0.24), (0.45, 0.10))):
        q = p / size * [1.0, 1.0, 1.7] + rng_seed * (k + 1) * 0.37
        q = q + 0.35 * np.sin(q[:, [1, 2, 0]] * 1.9 + k)
        c = np.floor(q)
        h = np.sin(c @ np.array([127.1, 311.7, 74.7])) * 43758.5453
        out += amp * ((h - np.floor(h)) - 0.5)
    return out


def sheet(m, P, N, seed, fixed=None):
    """A rough skin on the points ``P`` (i, j, 3), pushed out along ``N`` (3,) or (i, j, 3); ``fixed`` (i, j): how much of the roughness each point has."""
    a, b = P.shape[:2]
    V = P.reshape(-1, 3)
    N = np.broadcast_to(N, P.shape).reshape(-1, 3)
    h = _noise(V, seed) + 0.25
    h = h * (1.0 if fixed is None else fixed.ravel())
    side = np.cross(N, T.Z)
    V = V + N * h[:, None] + side * (0.4 * (_noise(V + 17.0, seed)) * (1.0 if fixed is None else fixed.ravel()))[:, None] + T.Z * (0.3 * _noise(V - 9.0, seed) * (1.0 if fixed is None else fixed.ravel()))[:, None]
    i, j = np.meshgrid(np.arange(a - 1), np.arange(b - 1), indexing="ij")
    i, j = i.ravel(), j.ravel()
    F = np.stack([i * b + j, i * b + j + 1, (i + 1) * b + j + 1, (i + 1) * b + j], 1)
    # turned to look along N
    q = V[F[:, :3]]
    turn = (np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) * N[F[:, 0]]).sum(1) < 0
    F[turn] = F[turn][:, ::-1]
    m.add(V, [F[:, [0, 1, 2]], F[:, [0, 2, 3]]], "rock", np.column_stack([V @ np.array([.7, .7, 0]), V[:, 2], np.full(len(V), 0.5)]), np.zeros(len(V)), closed=False)


def build(m, e):
    s = e.s
    T.face(m, e, "", band=False, rail=False)
    fr = 0.5 * e.th + 0.03
    a = T.bore(s, e.l, e.r)
    # the face's skin: rings from the opening's edge outwards over the whole wall
    c = np.array([0.5 * (e.E + e.W), T.SPRING])
    flat_to = s.wall + T.RW.PORTAL
    wide = 0.5 * (e.E - e.W) + flat_to + 5.5
    d = a - c
    far = np.maximum(np.abs(d[:, 0]) / wide, np.maximum(d[:, 1], 0.0) / (e.T + 0.5 - T.SPRING))
    far = 1.0 / np.maximum(far, 1e-6)
    B = c + d * far[:, None]
    B[:, 1] = np.where(d[:, 1] < 0, a[:, 1], np.minimum(B[:, 1], e.T + 0.5))
    B[:, 1] = np.maximum(np.minimum(B[:, 1], e.T + 0.5 - np.maximum(np.abs(B[:, 0] - c[0]) - (wide - 5.5), 0.0) / T.RW.SHOULDER), e.f - 0.8)
    fine = np.linspace(0, 1, 3 * (len(a) - 1) + 1) * (len(a) - 1)
    k = np.arange(len(a))
    a2, B2 = (np.column_stack([np.interp(fine, k, v[:, i]) for i in (0, 1)]) for v in (a, B))
    f = np.linspace(0.0, 1.0, 18)[:, None, None]
    Q = a2[None] * (1 - f) + B2[None] * f
    P = e.o + e.left * Q[..., :1] + T.Z * Q[..., 1:] + e.t * fr
    grow = np.clip(f[..., 0] * 9.0, 0.0, 1.0) * np.ones(Q.shape[:2])
    sheet(m, P, e.t, s.a + e.i * 3.1, np.maximum(grow, 0.12) * 1.25)
    # the lining stands out a little: rough concrete with a dark joint
    i = np.arange(len(a))
    V = np.concatenate([e.put(0, 0, fr + 0.42) + e.left * a[:, :1] + T.Z * a[:, 1:], e.put(0, 0, fr - 0.2) + e.left * a[:, :1] + T.Z * a[:, 1:]])
    o_ = T.bore(s, e.l, e.r, 0.28)
    W = np.concatenate([e.put(0, 0, fr + 0.42) + e.left * o_[:, :1] + T.Z * o_[:, 1:], e.put(0, 0, fr - 0.2) + e.left * o_[:, :1] + T.Z * o_[:, 1:]])
    n = len(a)
    j = i[:-1]
    m.add(np.concatenate([V, W]), [np.stack([j, j + 1, j + 1 + n, j + n], 1), np.stack([j + 2 * n, j + 3 * n, j + 1 + 3 * n, j + 1 + 2 * n], 1), np.stack([j, j + 2 * n, j + 1 + 2 * n, j + 1], 1)], "concrete", closed=False)
    # ledges beside the track
    if e.front > 2.0:
        x = np.linspace(-0.5, e.front + 1.6, int(e.front / 0.55) + 5)
        u = e.along(np.maximum(x, 0.0))
        p, _d, nn = s.at(u)
        _t, left = T.flat(p, nn)
        l, r = s.edges(u)
        for sg, b in ((1.0, l + s.beside + 0.45), (-1.0, r - s.beside - 0.45)):
            top = T.side_top(e, np.maximum(x, 0.0), sg, _top(s, np.maximum(x, 0.0), e.front) + 0.25, 0.9) + 0.15
            g = np.linspace(0.0, 1.0, 14)[None, :]
            down = np.clip((x - e.front + 1.0) / 2.6, 0.0, 1.0)       # its end goes down into the ground
            top = top - down * (top - e.f + 0.3)
            z = (e.f - 0.4) + (top - e.f + 0.4)[:, None] * g
            back = 0.10 * (z - e.f) + np.where(g > 0.97, 2.2, np.where(g > 0.90, 0.35, 0.0)) + 0.9 * down[:, None]
            z = z - np.where(g > 0.97, 0.55, 0.0)          # its upper edge bends down behind into the slope
            P = p[:, None] + left[:, None] * (b[:, None] + sg * back)[..., None] + T.Z * z[..., None]
            sheet(m, P, -left[:, None] * sg, s.a + 5.0 + sg, 0.9 * np.clip(1.25 - 0.5 * g, 0, 1) * np.ones(z.shape))
        rng = np.random.default_rng(int(s.a) + e.i)         # fallen pieces at its foot
        k = 26
        y = np.where(rng.random(k) < 0.5, 1.0, -1.0)
        d_ = rng.uniform(0.3, e.front, k)
        q, _d, nn = s.at(e.along(d_))
        _t, left = T.flat(q, nn)
        l, r = s.edges(e.along(d_))
        c_ = q + left * np.where(y > 0, l + s.beside + 0.05, r - s.beside - 0.05)[:, None] + T.Z * (e.f + 0.10)
        for o, z_ in zip(c_, rng.uniform(0.10, 0.34, k)):
            v = np.linalg.qr(rng.normal(size=(3, 3)))[0]
            m.boxes([o], v[0] * z_, v[1] * z_ * 0.8, v[2] * z_ * 0.6, "rock", 0.35 * z_)
