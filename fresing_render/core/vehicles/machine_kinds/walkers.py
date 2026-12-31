"""A plain walking excavator (task 0908a): it proves the legs, ``machine_stand`` and the sliding stick. 0908d makes the real ones in three sizes and takes it over."""
from __future__ import annotations

from dataclasses import replace

from ..machine_frame import Klass, Machine
from ..machine_parts.walker_legs import pins
from .others import digger

WALKERS = (Klass("14", "14 t", 14.0, {"wheelbase": 5.20, "width": 2.50, "top": 2.78, "rear": -4.06, "r1": .67, "w1": .55, "boom": 4.2, "floor": 1.17, "pin": 1.67, "leg": 1.0}),)


def walker(g):
    p = digger(g)
    x, _y, z = pins(g.wheelbase, g.width, g.r1, g.leg)
    mid = -g.wheelbase / 2
    return replace(p, nose=mid + x, under=z - .17 * g.leg, legs=((mid + x - .2, mid + x + .2), (mid - x - .2, mid - x + .2)), leg_z=z, solids=((mid - x - .1, mid + x + .1, .20 * g.width + .1, z - .17 * g.leg, g.floor, False), *p.solids[1:]))


MODULES = (
    Machine("walker", "Walking excavator", None, kind=("walker", "Walking excavator"), sizes=WALKERS, plan=walker, gives=("turns",), steers=("each",), tyres=("air", "foam"),
            has={"body": ("walker",), "weight": ("block",), "drive": ("diesel",), "run": ("legs",), "place": ("cabin",), "legs": ("walker",), "arm": ("digger_slide",), "coupler": ("", "hitch"), "tilt": ("", "rotor_two", "rotor_one", "rotor_none", "tilt_only"),
                 "under": ("", "low", "gripper"), "tool": ("digging", "ditch", "sorting", "hammer", "auger", "compactor", "shears", "magnet", "grab_sort", "grab_timber", "grab_clam", "")},
            usual={"size": "14", "things": ("work_front", "mirror_l")}, colour="RAL 2011", drives={"raise": 26.0, "stick": -120.0, "curl": -30.0}, about="Stands on four legs with wheels and walks where nothing drives: up a steep slope, over a ditch.", starts={"walker_14t": ("Walking excavator, 14 t", {})}),)
