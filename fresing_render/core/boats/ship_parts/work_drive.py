"""Thrusters of a work ship (task 0890e1): stout legs under the sloping stern, each with its gear housing, a deep ring on stays and a skewed propeller."""
import math

import numpy as np

from .. import fit as F, outfit as O, plain as PL, ship_kit as K
from ...vehicles.kit import revolve
from ..model import Model, Move
from ..ship_frame import Drive
from .drives import _count, _names, _rooms, _t


def _azimuths(v):
    parts, moves = [], {}
    n = 10 if K.light() else 14 if PL.plain() else 36
    for a, (x, y, z, r, top) in zip(_names(v.spots), v.spots):
        a = "thruster_" + a
        h = top - z                                                     # from the propeller's axle to the plates
        got = [F.cyl("LEG RING", "hull", (0, 0, h - .16 * r), (0, 0, h + .75 * r), .95 * r, n, r2=1.05 * r), F.outward(revolve("POD", "hull", [(0, -.95 * r), (.15 * r, -.92 * r), (.30 * r, -.60 * r), (.35 * r, -.1 * r), (.33 * r, .45 * r), (.22 * r, .86 * r), (0, .98 * r)], n, "x", 40))]
        leg = [[(.52 * r * k * math.cos(t) - .02 * r, .30 * r * k * math.sin(t), q) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)] for q, k in ((.12 * r, .82), (.45 * r, .86), (.75 * h, 1.0), (h - .10 * r, 1.45))]
        got.append(O.lofted("LEG", "hull", leg, 45))
        if v.close:
            got += [F.cyl("LEG BOLT", "steel", (.80 * r * math.cos(t), .80 * r * math.sin(t), h - .21 * r), (.80 * r * math.cos(t), .80 * r * math.sin(t), h - .15 * r), .045 * r, 6) for t in np.linspace(0, 2 * math.pi, 18, endpoint=False)]
            got += [PL.rbox("ANODE", "steel", (.34 * r, .07 * r, .12 * r), (0, s * .34 * r, 0), .02, 1) for s in (-1, 1)]
        if K.light():
            got += F.nozzle((-.98 * r, 0, 0), r, r * .95)
        else:
            w = [(1.00, -.46), (1.05, -.50), (1.16, -.44), (1.24, -.10), (1.26, .20), (1.20, .42), (1.10, .48), (1.02, .40), (.995, .12)]
            got.append(F.outward(revolve("NOZZLE", "hull", [(q * r, d * r) for q, d in w], 24 if PL.plain() else 56, "x", 40, closed=True)).moved(t=(-.98 * r, 0, 0)))
            got += [O.beam("NOZZLE STAY", "hull", (-.10 * r, s * .22 * r, g * .20 * r), (-.62 * r, s * .80 * r, g * .72 * r), .16 * r, .07 * r) for s in (-1, 1) for g in (-1, 1)]
            got.append(O.beam("NOZZLE STAY", "hull", (-.30 * r, 0, .75 * r), (-.95 * r, 0, 1.22 * r), .34 * r, .30 * r))
        parts += [p.moved(t=(x, y, z), node=a) for p in got]
        q, mv = F.propeller((x - .98 * r, y, z), .97 * r, 4, a + "_prop", hand=1 if y >= 0 else -1)
        parts += [O.kit.thinned(p, .45) if PL.plain() and len(p.T) > 60 else p for p in q]
        moves[a] = Move((x, y, z), (0, 0, 1), "turn", -180, 180, title="Thruster")
        m = mv[a + "_prop"]
        moves[a + "_prop"] = Move(m.at, m.axis, free=True, on=a, title=m.title)
    return O.lean(Model(parts, moves=moves))


MODULE = Drive("azimuths", "Thrusters on short legs", _azimuths, normal=1.6, weight=0, fields=(_count(2, 6),), asks=("spots",), what="azimuth", count=lambda v: int(v.count), auto={"count": lambda f: 4 if f["beam"] / f["draught"] > 5 else 2}, rooms=_rooms(1.9, 1.4, up=1.1, wide=1.3), mass=_t,
               ships=(50, 260), high=lambda v: .01)
