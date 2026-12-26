"""The walking excavator (task 0908a its legs and arm, 0908b its look): 14 t on four legs with wheels. Its other sizes: 0908d.

Its numbers stand between the real ones of ``tasks/0908/REF-excavators.md`` part 2 (narrow 2.25 to 2.63 m, a tail of 1.46 to 1.50 m); x = 0 is the front axle.
"""
from __future__ import annotations

from dataclasses import replace

from ..machine_frame import Klass, Machine, Mount
from ..machine_parts.walker_legs import pins
from .others import digger

WALKERS = (Klass("14", "14 t", 14.0, {"wheelbase": 5.20, "width": 2.50, "top": 2.78, "rear": -4.06, "r1": .67, "w1": .55, "boom": 4.2, "floor": 1.17, "pin": 1.67, "leg": 1.0}),)


def walker(g):
    p = digger(g)
    x, _y, z = pins(g.wheelbase, g.width, g.r1, g.leg)
    mid = -g.wheelbase / 2
    k = g.leg
    half = 1.20 * k                                                   # the upper part's half width: the same whether the legs stand narrow or wide, and so is the boom's place on it
    arm = (p.arm[0], round(p.arm[1] + half - .48 * g.width, 6), p.arm[2])
    seat, room = (mid + .45, .70), (1.70, 1.0)                        # the cab reaches from behind the boom's foot over its cylinders: a man needs as much room as in a large one
    mounts = {"back": Mount((mid - 1.44 * k, 0.0, g.floor + .30 * k), (-1, 0, 0), .3), "hood": Mount((mid - .85 * k, .30 * k, g.floor + .85 * k), (0, 0, 1), .2)}
    return replace(p, arm=arm, seat=seat, room=room, deck=g.floor + .93 * k, mounts=mounts, exhaust=(mid - .72 * k, -.66 * k, g.floor + .93 * k), flap=(mid - 1.15 * k, mid - .47 * k, half, g.floor + .32 * k, g.floor + .79 * k), nose=mid + x, under=z - .17 * g.leg, legs=((mid + x - .2, mid + x + .2), (mid - x - .2, mid - x + .2)), leg_z=z,
                   solids=((mid - x - .1, mid + x + .1, .20 * g.width + .1, z - .17 * g.leg, g.floor, False), (g.rear, mid + 1.08 * k, half, g.floor, g.floor + .93 * k, True), (seat[0] - room[0] / 2, seat[0] + room[0] / 2, half, p.floor, g.top, True)))


MODULES = (
    Machine("walker", "Walking excavator", None, kind=("walker", "Walking excavator"), sizes=WALKERS, plan=walker, gives=("turns",), steers=("each",), tyres=("air", "foam"),
            has={"body": ("walker",), "weight": ("walker_shell",), "drive": ("walker_diesel",), "run": ("legs",), "place": ("walker_cab",), "legs": ("walker",), "arm": ("digger_slide",), "coupler": ("", "hitch"), "tilt": ("", "rotor_two", "rotor_one", "rotor_none", "tilt_only"),
                 "under": ("", "low", "gripper"), "tool": ("digging", "ditch", "sorting", "hammer", "auger", "compactor", "shears", "magnet", "grab_sort", "grab_timber", "grab_clam", "")},
            usual={"size": "14", "things": ()}, colour="RAL 2011", drives={"raise": 26.0, "stick": -120.0, "curl": -30.0}, about="Stands on four legs with wheels and walks where nothing drives: up a steep slope, over a ditch.", starts={"walker_14t": ("Walking excavator, 14 t", {})}),)
