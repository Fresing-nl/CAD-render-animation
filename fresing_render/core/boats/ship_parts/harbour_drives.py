"""What drives the harbour and towing boats (task 0892d): one screw or two on their shafts, open or in a ring, a deep rudder behind each. The pods: ``tug_pods.py``."""
import numpy as np

from .. import boat_kit as K, fit as F
from ..boat_kit import box, by, cyl
from ..model import Model
from ..ship_frame import Drive, Field, Number, Option
from ...vehicles import kit
from ...vehicles.kit import revolve

E = np.array


def _screws(v):
    parts, moves = [], {}
    n = len(v.spots)
    for k, (x, y, z, r, top) in enumerate(v.spots):
        a = "m" if n == 1 else "ps"[y < 0] if n == 2 else f"{k + 1}"
        with kit.at_level("close" if K.close() else "near" if not K.light() else "light"):
            got, mv = F.propeller((x, y, z), r * .985, 4, "prop_" + a, hand=1 if y >= 0 else -1)
        parts += got
        moves.update(mv)
        parts += [cyl("STERN TUBE", "hull", (x + .22 * r, y, z), (x + 3.6 * r, y, z + .10 * r), .17 * r, by(20, 12, 7), r2=.26 * r)]
        h = max(.2, top - z)
        if v.ring == "ring":
            t = np.linspace(-.5, .5, by(9, 6, 3))
            S = [*((1.05 * r + .15 * r * max(0, 1 - (2 * q) ** 2) ** .5 + .03 * r, q * r) for q in t), *((1.03 * r + .03 * r * abs(2 * q) ** 2, q * r) for q in t[::-1])]
            parts.append(F.outward(revolve("NOZZLE", "hull", S, by(52, 28, 11), "x", 35, closed=True)).moved(t=(x, y, z)))
            parts.append(box("NOZZLE HEAD", "hull", (.9 * r, .5 * r, max(.05, h - 1.05 * r) + .25 * r), (x, y, z + 1.12 * r + max(.05, h - 1.05 * r) / 2), .03 * r))
        else:
            parts.append(box("BRACKET", "hull", (.45 * r, .10 * r, h + .2 * r), (x + .75 * r, y, z + h / 2 + .1 * r), .03 * r))
        # rudder, its stock into the hull, a heel under it
        got, mv = F.rudder((x - 1.30 * r, y, z + 1.08 * r), 2.30 * r, 1.25 * r, .16 * r, "rudder_" + a)
        for p in got:
            if p.name == "RUDDER STOCK":
                p.V = (p.V - [x - 1.30 * r, y, z + 1.08 * r]) * [max(1, 1.8 * r), max(1, 1.8 * r), max(1, (h - .9 * r + .20) / .16)] + [x - 1.30 * r, y, z + 1.08 * r]
        parts += got
        moves.update(mv)
        parts.append(box("RUDDER HEEL", "hull", (2.6 * r, .14 * r, .11 * r), (x - .35 * r, y, z - 1.27 * r), .02 * r))
    return Model(K.dressed(K.seen(parts)), moves=moves)


def _rooms(v):
    return tuple(q for x, y, z, r, top in v.spots for q in ((x - 2.3 * r, x + 1.0 * r, y - 1.24 * r, y + 1.24 * r, z - 1.33 * r, z + 1.22 * r), (x - 1.6 * r, x + 3.6 * r, y - .3 * r, y + .3 * r, z - .3 * r, max(z + 1.3 * r, top + .1))))


MODULES = (Drive("harbour_screws", "Screws with a rudder behind each", _screws, ships=(8, 80), weight=0, asks=("spots",), what="prop", count=lambda v: int(v.count), rooms=_rooms, mass=lambda v: 1.1 * sum(q[3] ** 2.6 for q in v.spots) + .1, high=lambda v: .01,
                 limits=(16000, 7000, 900), auto={"count": lambda f: 1}, fields=(Number("count", "How many", 1, 3, 1, "", True, "Drive"), Field("ring", "They turn", (Option("ring", "In a ring"), Option("open", "Free", .6)), True, "Drive"))),)
