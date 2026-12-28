"""Rail gear for a van (task 0907a): guide wheels before the front and behind the rear bumper; its rear tyres drive on the rails."""
from __future__ import annotations

from ... import rail_gear as G
from .. import rail_parts as R
from ..chassis._kit import Bench
from ..modular import Fact
from ..van_frame import Thing

FACTS = {"bumper_z": Fact("the bumper's mount above the road", lambda lay: round(lay.seam.mounts["bumper"].at[2] + lay.up, 4), .50)}


def front(v):
    b = Bench(v)
    R.draw(b, G.size("van_front", 0.0, 1), "rail_f", (0.0, v.bumper_z), "beam", paint=R.COLOURS[v.colour], small=True, holes=v.web == "holes")
    return b.done()


def rear(v):
    b = Bench(v)
    R.draw(b, G.size("van_rear", 0.0, -1), "rail_r", (0.0, 0.0), "beam", paint=R.COLOURS[v.colour], small=True, holes=v.web == "holes")
    return b.done()


MODULES = (
    Thing("rail_front", "Rail gear, front axle", front, weight=0, where="front", mount="bumper", asks=("bumper_z",), room=lambda v: round(G.reach("van_front"), 3), area=lambda v: ((-.85, .85, -.20, .20),), mass=.16,
          gives=("rail_front",), fields=R.looks(False), moving=R.moving("rail_f")),
    Thing("rail_rear", "Rail gear, rear axle", rear, weight=0, where="rear", slots=("tow", "step", "low"), room=lambda v: round(G.reach("van_rear"), 3), mass=.16, gives=("rail_rear",), fields=R.looks(False), moving=R.moving("rail_r")),
)
