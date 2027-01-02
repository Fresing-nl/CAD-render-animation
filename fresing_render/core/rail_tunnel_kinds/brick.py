"""A brick face with rings of bricks on edge and brick walls beside the track."""

import numpy as np

from .. import rail_tunnel_shapes as T
from ..rail_work_row import Mouth
from ._ground import walled

MOUTH = Mouth("brick", "Brick horseshoe", "A round opening in a brick wall with rings of bricks on edge, stone copings and brick walls beside it, 1840 to 1910.", 6.0, "brick",
              (1840, 1910), ("uk", "be", "nl"), roof=False)


def _top(s, d, front):
    return np.interp(d, [0.0, max(front, 0.1)], [s.crown - 0.4, 1.3])


def ground(s, way, d, y, left, right, z, H, out, fill, cut, fade):
    return walled(s, d, y, left, right, z, H, out, cut, _top(s, d, s.fronts[1 if way > 0 else 0]), fade)


def build(m, e):
    T.face(m, e, "bricks", band=False, rail=False)
    T.flank(m, e, lambda d: _top(e.s, d, e.front) + 0.3, "wall", cope="stone", joint=0.0)
    s = e.s
    fr = 0.5 * e.th
    a, b = e.W - s.wall - T.RW.PORTAL, e.E + s.wall + T.RW.PORTAL
    for i, h in enumerate((0.50, 0.42, 0.34)):               # courses that step out under the coping
        m.bars([e.put(a, e.T - h, fr + 0.02 + 0.022 * i)], [e.put(b, e.T - h, fr + 0.02 + 0.022 * i)], T.rect(0.08, 0.075), T.Z, "wall")
    for y in (e.W - s.wall - 1.2, e.E + s.wall + 1.2):       # broad flat piers beside the opening
        z0, z1 = e.f - 0.8, e.T - 0.56
        m.boxes([e.put(y, 0.5 * (z0 + z1), fr + 0.05)], e.left * 0.42, e.t * 0.07, T.Z * 0.5 * (z1 - z0), "wall")
    if e.front > 3.0:                                        # a thick end to each side wall
        d = e.front
        q, _d, n = s.at(np.array([e.along(d)]))
        _t, left = T.flat(q, n)
        l, r = (float(v[0]) for v in s.edges(np.array([e.along(d)])))
        for sg, y in ((1.0, l + s.beside), (-1.0, r - s.beside)):
            top = float(T.side_top(e, np.array([d]), sg, 1.6)[0]) + 0.22
            c = q[0] + left[0] * (y + sg * 0.5 * e.th)
            m.boxes([c + T.Z * 0.5 * (top + e.f - 1.1)], e.t * 0.36, e.left * (0.5 * e.th + 0.10), T.Z * 0.5 * (top - e.f + 1.1), "wall")
            m.boxes([c + T.Z * (top + 0.10)], e.t * 0.46, e.left * (0.5 * e.th + 0.20), T.Z * 0.10, "stone", 0.03)
