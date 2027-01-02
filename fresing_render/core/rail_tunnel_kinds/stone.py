"""A face of cut stone with pillars, a cornice and a large middle stone."""

from .. import rail_tunnel_shapes as T
from ..rail_work_mesh import rect
from ..rail_work_row import Mouth

MOUTH = Mouth("stone", "Cut stone with pillars", "A grand face of cut stone: a ring of large stones, pillars beside it and a cornice on small blocks, 1840 to 1910.", 0.0, "stone",
              (1840, 1910), ("uk", "ch", "us"))


def build(m, e):
    s = e.s
    T.face(m, e, "stones", pillars=True)
    fr = 0.5 * e.th
    a, b = e.W - s.wall - T.RW.PORTAL, e.E + s.wall + T.RW.PORTAL
    m.bars([e.put(a, e.T - 0.08, fr + 0.12)], [e.put(b, e.T - 0.08, fr + 0.12)], rect(0.26, 0.16), T.Z, "stone")
    k = max(6, int((b - a) / 0.55))                          # small blocks under the cornice
    y = T.np.linspace(a + 0.2, b - 0.2, k)
    m.boxes(e.put(0.0, e.T - 0.26, fr + 0.10) + e.left * y[:, None], e.left * 0.10, e.t * 0.11, T.Z * 0.10, "stone", 0.012)
    c = 0.5 * (e.E + e.W)
    m.boxes([e.put(c, s.crown + 1.05, fr + 0.05)], e.left * 0.62, e.t * 0.06, T.Z * 0.24, "stone", 0.02)          # a plate for the year, left empty
