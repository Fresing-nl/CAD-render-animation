"""A box under a flat roof: dug from above and covered again."""

import numpy as np

from .. import rail_tunnel_shapes as T
from ..rail_work_mesh import rect
from ..rail_work_row import Mouth
from ._ground import walled

MOUTH = Mouth("cover", "Covered cutting", "A flat roof over a cutting with upright walls, dug from above and closed again: under roads, parks and in towns.", 16.0, "concrete",
              (1900, 9999), ("us", "nl", "fr"), roof=False)


def _top(s, d, front):
    return np.interp(d, [0.0, 0.55 * max(front, 0.1), max(front, 0.1)], [s.crown + 1.2, s.crown - 0.5, 1.4])


def ground(s, way, d, y, left, right, z, H, out, fill, cut, fade):
    return walled(s, d, y, left, right, z, H, out, cut, _top(s, d, s.fronts[1 if way > 0 else 0]), fade)


def build(m, e):
    s = e.s
    T.face(m, e, "", band=False, rail=True)
    T.flank(m, e, lambda d: _top(s, d, e.front) + 0.3, "concrete", joint=4.0, rail=True)
    fr = 0.5 * e.th
    m.bars([e.put(e.W - 0.4, s.crown + 0.55, fr + 0.16)], [e.put(e.E + 0.4, s.crown + 0.55, fr + 0.16)], rect(0.34, 0.95), T.Z, "concrete")       # the roof's edge beam
    c = 0.5 * (e.E + e.W)
    m.boxes([e.put(c, s.crown + 0.55, fr + 0.345)], e.left * (0.5 * (e.E - e.W) - 0.2), e.t * 0.012, T.Z * 0.16, "paint")
