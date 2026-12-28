"""Rail gear for a truck (task 0907a): an axle before the bumper, an axle under the frame behind the last wheels. Its numbers are ``core/rail_gear.py``'s,
its look ``rail_parts.py``'s; how it gets onto the track: ``tasks/0907/ROADRAIL-API.md``."""
from __future__ import annotations

from ... import rail_gear as G
from .. import rail_parts as R
from ..modular import Fact
from ..truck_frame import Field, Option, Thing
from ._kit import Bench

FACTS = {"bumper_z": Fact("the bumper's mount above the road", lambda lay: round(lay.seam.mounts["bumper"].at[2] + lay.drop, 4), .78)}
TRACTOR = "Rail gear stands under the frame's rear end, where a tractor has its trailer"


def front(v):
    b = Bench(v)
    R.draw(b, G.size("truck_front", 0.0, 1), "rail_f", (0.0, v.bumper_z), "beam", paint=R.COLOURS[v.colour], holes=v.web == "holes")
    return b.done()


def rear(v):
    b = Bench(v)
    R.draw(b, G.size("truck_rear", 0.0, -1), "rail_r", (0.0, v.frame_z), "frame", v.drive == "own", R.COLOURS[v.colour], holes=v.web == "holes")
    return b.done()


MODULES = (
    Thing("rail_front", "Rail gear, front axle", front, weight=0, where="front", mount="bumper", asks=("bumper_z",), room=lambda v: round(G.reach("truck_front"), 3), area=lambda v: ((-.85, .85, -.30, .10),),
          mass=.45, gives=("rail_front",), fields=R.looks(), needs=(("rigid", TRACTOR),), moving=R.moving("rail_f")),
    Thing("rail_rear", "Rail gear, rear axle", rear, weight=0, where="rear", asks=("frame_z",), slots=("rail",), inside=G.INSIDE, mass=.60, gives=("rail_rear",),
          fields=(Field("drive", "Drives on the rails", (Option("tyres", "With its tyres", 3), Option("own", "Motors on the rail wheels", 1))), *R.looks()),
          needs=(("rigid", TRACTOR),
                 ("-tail_lift", "A tail lift folds away where the rail gear hangs"), ("-crane_rear", "A crane at the rear has its legs where the rail gear hangs")), moving=R.moving("rail_r")),
)
