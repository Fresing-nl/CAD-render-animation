"""The excavator on tracks, drawn after real ones (task 0908b): first the 22 t. Its other sizes and the ones on wheels: 0908c and d.

The numbers of a size class are read off a maker's drawings (22 t: a boom of 5.70 m, shoes of 600 mm); x = 0 is the middle of the front idler.
"""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Mount, Plan

# beside what every size class has: ``turn`` = from the front idler to the middle it turns about, ``upper`` = how wide the upper part is, ``foot`` = the boom's
# foot from there, ``mid`` = how far the boom stands right of the middle, ``ram_side`` = its cylinders beside it
SIZES = (Klass("22", "22 t", 22.0, {"wheelbase": 3.66, "width": 2.99, "top": 2.955, "rear": -4.68, "r1": .40, "w1": .60, "boom": 5.70, "floor": 1.05, "pin": 1.70, "turn": 1.83, "upper": 2.54, "foot": .163, "mid": .10,
                                    "boom_wide": .39, "ram_side": .2775}, 4),)


def plan(g) -> Plan:
    x = -g.turn + (3.66 - g.wheelbase) / 2                            # it turns about the middle of its tracks
    k = g.boom / 5.70
    W, z = g.upper, g.floor
    rear = x + (g.rear + 1.83)
    deck = z + 1.15 * k
    inner = -g.mid + .40                                              # the cab's side next to the boom
    seat, room = (x + .50 * k, (inner + W / 2) / 2), (1.78 * k, round(W / 2 - inner, 3))
    mounts = {"back": Mount((rear + .02, 0.0, z + .62), (-1, 0, 0), .5), "hood": Mount((x - 1.0, -.2, deck + .10), (0, 0, 1), .4)}
    return Plan(rear, g.r1, g.r1 * 1.15, z + .20, deck, seat, room, (x + g.foot, -g.mid, g.pin), .5, 0.0, ring=(x, 0.0, z), mounts=mounts, flap=(rear + .6, x - .5, W / 2, z + .25, deck - .1), exhaust=(x - 1.55, -.65, deck + .35),
                solids=((-g.wheelbase - g.r1, g.r1, g.width / 2, 0.0, 2.2 * g.r1, False), (rear, seat[0] + room[0] / 2, W / 2, z, deck, True), (seat[0] - room[0] / 2, seat[0] + room[0] / 2, W / 2, z, g.top, True)))


MODULES = (
    Machine("excavator", "Excavator on tracks", None, kind=("digger", "Digger"), sizes=SIZES, plan=plan, gives=("turns",), steers=("skid",),
            has={"body": ("excavator_house",), "weight": ("excavator_cast",), "drive": ("excavator_diesel",), "run": ("excavator_tracks",), "place": ("excavator_cab",), "arm": ("digger",), "coupler": ("", "hitch"),
                 "tool": ("digging", "ditch", "sorting", "hammer", "auger", "compactor", "shears", "magnet", "grab_sort", "grab_timber", "grab_clam", "grab_peel", "")},
            usual={"size": "22", "things": ()}, colour="RAL 1007", about="Digs with a bucket on a boom and a stick; everything above the tracks turns.", starts={"excavator_22t": ("Excavator, 22 t", {})}),)
