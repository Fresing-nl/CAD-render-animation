"""A plain concrete face with walls that fall away beside the track."""

import numpy as np

from .. import rail_tunnel_shapes as T
from ..rail_work_mesh import rect
from ..rail_work_row import Mouth
from ._ground import walled

MOUTH = Mouth("wings", "Concrete with side walls", "A plain concrete face with a collar, and side walls that fall with the slope: most tunnels since 1920.", 8.0, "concrete",
              (1920, 9999), ("jp", "de", "us"), roof=False)


def _top(s, d, front):
    return np.interp(d, [0.0, max(front, 0.1)], [s.crown + 0.6, 1.1])


def ground(s, way, d, y, left, right, z, H, out, fill, cut, fade):
    return walled(s, d, y, left, right, z, H, out, cut, _top(s, d, s.fronts[1 if way > 0 else 0]), fade)


def build(m, e):
    T.face(m, e, "collar")
    T.flank(m, e, lambda d: _top(e.s, d, e.front) + 0.25, "concrete", joint=4.0)
    for sg, y in ((1.0, e.E), (-1.0, e.W)):                 # drains beside the collar
        P = np.array([e.put(y + sg * 1.0, e.T - 0.3, 0.5 * e.th + 0.10), e.put(y + sg * 1.0, e.f + 0.1, 0.5 * e.th + 0.10)])
        m.bars(P[:1], P[1:], T.tube(0.065, 10), e.t, "zinc", smooth=True)
        h = np.arange(e.f + 0.8, e.T - 0.5, 1.8)
        m.bars(e.put(y + sg * 0.91, 0.0, 0.5 * e.th + 0.06) + T.Z * h[:, None], e.put(y + sg * 1.09, 0.0, 0.5 * e.th + 0.06) + T.Z * h[:, None], rect(0.13, 0.04), T.Z, "zinc")
