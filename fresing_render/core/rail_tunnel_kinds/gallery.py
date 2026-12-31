"""A roof against snow and stones before the tunnel, on posts on the valley's side."""

import numpy as np

from .. import rail_tunnel_shapes as T
from ..rail_work_mesh import rect
from ..rail_work_row import Mouth
from ._ground import walled

MOUTH = Mouth("gallery", "Gallery against snow", "A sloping concrete roof before the tunnel keeps snow and stones off the track, open between posts on the valley's side.", 28.0, "concrete",
              (1900, 9999), ("ch", "at", "jp"))


def _roof(s):
    """Its underside over the rails."""
    return s.crown - 0.25


def ground(s, way, d, y, left, right, z, H, out, fill, cut, fade):
    return walled(s, d, y, left, right, z, H, out, cut, _roof(s) + 0.9, fade)


def build(m, e):
    s = e.s
    T.face(m, e, "collar", band=False, rail=True)
    if e.front < 4.0:
        return
    fr = 0.5 * e.th + 0.05
    d = np.linspace(fr, e.front, max(4, int(e.front / 3.0) + 1))
    u = e.along(d)
    p, _q, n = s.at(u)
    l, r = s.edges(u)
    high = _roof(s)
    side = {}
    for sg in (1.0, -1.0):
        g = T.beyond(s, e.ground, u, sg, s.beside + e.th + 0.8) - p[:, 2]
        side[sg] = float(np.median(g)) > 0.55 * high
    hill = {sg: v for sg, v in side.items() if v}
    up = 1.0 if side[1.0] or not hill else -1.0
    E, W = l + s.beside + e.th + 0.25, r - s.beside - e.th - 0.25
    lift = lambda y: high + 0.55 + np.where(up > 0, y - W, E - y) * 0.09                         # noqa: E731 - it falls to the valley
    prof = np.stack([np.stack([E, np.full(len(d), high)], 1), np.stack([E, lift(E)], 1), np.stack([W, lift(W)], 1), np.stack([W, np.full(len(d), high)], 1)], 1)
    m.sweep(p, n, prof, "concrete", along=u)
    a, b = E - 0.45, W + 0.45                                # earth on it
    top = np.stack([np.stack([a, lift(a) - 0.02], 1), np.stack([a, lift(a) + 0.32], 1), np.stack([b, lift(b) + 0.22], 1), np.stack([b, lift(b) - 0.02], 1)], 1)
    m.sweep(p, n, top, "moss", along=u)
    for sg, y in ((1.0, E), (-1.0, W)):                      # a kerb along the roof's edges
        o = y - sg * 0.2
        k = np.stack([np.stack([o + sg * 0.22, lift(y) - 0.10], 1), np.stack([o + sg * 0.22, lift(y) + 0.45], 1), np.stack([o - sg * 0.05, lift(y) + 0.45], 1), np.stack([o - sg * 0.05, lift(y) - 0.10], 1)], 1)
        m.sweep(p, n, k, "concrete", along=u)
        q = (l + s.beside) if sg > 0 else (r - s.beside)
        wall = np.full(len(d), high + 0.02) if side[sg] else np.minimum(T.side_top(e, d, sg, 0.55 * high) + 0.15, 0.62 * high)
        w = np.stack([np.stack([q, np.full(len(d), e.f - 1.0)], 1), np.stack([q, wall], 1), np.stack([q + sg * e.th, wall], 1), np.stack([q + sg * e.th, np.full(len(d), e.f - 1.0)], 1)], 1)
        m.sweep(p, n, w, "concrete", along=u, own=0.5, up=w[0, :, 1])                              # the wall that holds the slope, or a low one under the posts
        if side[sg]:
            continue
        v = np.linspace(fr + 0.4, e.front - 0.45, max(2, int(round(e.front / 4.2)) + 1))
        o_, _x, nn = s.at(e.along(v))
        t, left = T.flat(o_, nn)
        g = T.beyond(s, e.ground, e.along(v), sg, s.beside + e.th + 0.4) - o_[:, 2]
        foot = np.minimum(g, e.f) - 1.2
        c = o_ + left * (np.interp(v, d, q) + sg * 0.5 * e.th)[:, None]
        hw = np.interp(v, d, wall)
        m.boxes(c + T.Z * (0.5 * (hw - 0.05 + high))[:, None], t * 0.32, left * 0.26, T.Z * (0.5 * (high - hw + 0.05))[:, None], "concrete", 0.05)
        m.boxes(c + left * sg * (0.5 * e.th + 0.04) + T.Z * (0.5 * (foot + hw) - 0.03)[:, None], t * 0.36, left * 0.16, T.Z * (0.5 * (hw - foot))[:, None], "concrete", 0.04)
        for h in (0.45, 0.95):
            m.bars(c[:-1] + T.Z * (hw[:-1] + h)[:, None], c[1:] + T.Z * (hw[1:] + h)[:, None], T.tube(0.03, 8), T.Z, "zinc", smooth=True)
        m.bars(c[:-1] + T.Z * (high - 0.28), c[1:] + T.Z * (high - 0.28), rect(0.40, 0.58), T.Z, "concrete")
    v = np.arange(fr + 1.5, e.front, 3.0)                    # ribs under the roof
    o_, _x, nn = s.at(e.along(v))
    _t, left = T.flat(o_, nn)
    m.bars(o_ + left * (np.interp(v, d, W) + 0.5)[:, None] + T.Z * (high - 0.145), o_ + left * (np.interp(v, d, E) - 0.5)[:, None] + T.Z * (high - 0.145), rect(0.35, 0.26), T.Z, "concrete")
