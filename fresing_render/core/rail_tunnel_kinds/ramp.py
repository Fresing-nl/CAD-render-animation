"""An open trough with upright walls down to a flat roof: a metro or a town line going under the street."""

import numpy as np

from .. import rail_tunnel_shapes as T
from ..rail_work_mesh import rect
from ..rail_work_row import Mouth
from ._ground import walled

MOUTH = Mouth("ramp", "Ramp under the street", "An open trough between upright walls leads down under a flat roof, with railings along the top: metro and town lines.", 45.0, "concrete",
              (1890, 9999), ("us", "de", "nl"), roof=False)


def _top(s, d, front):
    return np.full(np.shape(d), s.crown + 1.5)


def ground(s, way, d, y, left, right, z, H, out, fill, cut, fade):
    return walled(s, d, y, left, right, z, H, out, cut, _top(s, d, 0.0), fade)


def build(m, e):
    s = e.s
    T.face(m, e, "", band=False, rail=True)
    T.flank(m, e, s.crown + 1.8, "concrete", joint=5.0, rail=True)
    fr = 0.5 * e.th
    m.bars([e.put(e.W - 0.5, s.crown + 0.50, fr + 0.12)], [e.put(e.E + 0.5, s.crown + 0.50, fr + 0.12)], rect(0.26, 0.85), T.Z, "concrete")
    c = 0.5 * (e.E + e.W)                                     # a yellow and black edge
    k = np.arange(-8, 9)
    y = c + k * 0.42
    y = y[np.abs(y - c) < 0.5 * (e.E - e.W) - 0.2]
    m.boxes(e.put(0.0, s.crown + 0.22, fr + 0.255) + e.left * y[:, None], e.left * 0.11, e.t * 0.008, T.Z * 0.13, "sign")
    if e.front > 12.0:                                        # beams from wall to wall, and struts where it is deep
        d = np.arange(5.0, min(e.front * 0.55, 26.0), 5.0)
        p, _q, n = s.at(e.along(d))
        _t, left = T.flat(p, n)
        l, r = s.edges(e.along(d))
        hi = np.minimum(T.side_top(e, d, 1.0, s.crown + 1.8), T.side_top(e, d, -1.0, s.crown + 1.8))
        ok = hi > s.crown + 0.6
        if ok.any():
            q = p + T.Z * (s.crown + 0.35)
            m.bars((q + left * (r - s.beside - 0.05)[:, None])[ok], (q + left * (l + s.beside + 0.05)[:, None])[ok], rect(0.45, 0.6), T.Z, "concrete")
