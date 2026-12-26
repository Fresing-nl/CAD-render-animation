"""Propellers for the boats of task 0892f: one or two, open or in a ring, on a shaft with a rudder behind each; or a leg on her stern."""
from .. import boat_kit as K, fit as F, hull as H
from ..boat_kit import close, light
from ..model import Model
from ..ship_frame import Drive, Number
from ...vehicles import kit
from ...vehicles.kit import part
from ._craft import pick


def _screws(v):
    parts, moves = [], {}
    for x, y, z, r, top in v.spots:
        n, s = "p" if y > 0 else "s" if y < 0 else "m", 1 if y >= 0 else -1
        with kit.at_level("close" if close() else "light"):
            got, mv = F.propeller((x, y, z), r, 4 if r > .3 else 3, "prop_" + n, hand=s)
        parts += got
        moves.update(mv)
        long = v.shaft * r
        rise = min(.42 * long, max(.12 * long, top - z - .1 * r + .12 * long))
        strut = () if y == 0 else ((.12, ((0, .10 * r, top - z + .15), (0, -.10 * r, top - z + .15))),)
        parts += F.shaft((x + .15 * r, y, z), (x + long, y, z + rise), max(.022, .10 * r), strut)
        if v.ring == "nozzle":
            parts += F.nozzle((x, y, z), r * 1.05, r * 1.15)
            parts.append(part("RING STAY", "hull", *H.arrays(H.side_prism([(x - .45 * r, z + 1.08 * r), (x + .5 * r, z + 1.08 * r), (x + .6 * r, top + .12), (x - .5 * r, top + .12)], y - .16 * r, y + .16 * r)), 30))
            parts.append(part("RING FOOT", "hull", *H.arrays(H.side_prism([(x - 1.5 * r, z - 1.22 * r), (x + 1.2 * r, z - 1.22 * r), (x + 1.2 * r, z - 1.10 * r), (x - 1.5 * r, z - 1.10 * r)], y - .10 * r, y + .10 * r)), 30))
        got, mv = F.rudder((x - 1.18 * r, y, z + 1.02 * r), 2.05 * r, 1.25 * r, .16 * r, "rudder_" + n)
        parts += got
        moves.update(mv)
        parts.append(K.cyl("RUDDER STOCK", "steel", (x - 1.18 * r, y, z + 1.0 * r), (x - 1.18 * r, y, max(top + .1, z + 1.1 * r)), .08 * r + .012, 10))
    return Model(K.seen(parts), moves=moves)


def _boxes(v):
    return tuple((x - 2.2 * r, x + v.shaft * r + .35, y - 1.25 * r, y + 1.25 * r, z - 1.24 * r, max(top, z + 1.1 * r) + .32) for x, y, z, r, top in v.spots)


def _far(v):
    return []


MODULES = (
    Drive("craft_screws", "Propeller and rudder", _screws, ships=(5, 45), weight=0, asks=("spots",), what="prop", count=lambda v: int(v.count), rooms=_boxes, mass=lambda v: 1.1 * sum(s[3] ** 2 for s in v.spots), high=lambda v: .01,
          limits=(2400, 1000, 400), distant=_far, fields=(pick("ring", "Round the propeller", (("open", "Nothing"), ("nozzle", "A ring", .5)), "Drive"), Number("count", "How many", 1, 2, 1, "", True, "Drive"),
                                                                                           Number("shaft", "Shaft outside her, times the propeller's radius", 1.5, 14, .5, "", True, "Drive")), auto={"count": lambda f: 1, "shaft": lambda f: 6.0}),
)
