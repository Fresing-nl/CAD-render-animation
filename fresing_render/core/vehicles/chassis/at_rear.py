"""What sits at the frame's rear end (task 0883a, plain). x = 0 the end of the frame, z = 0 its upper edge."""
from __future__ import annotations

import numpy as np

from ..kit import rbox, revolve
from ..parts import facing, lamp_box, number_plate, round_lamp, tagged
from ..truck_frame import Thing
from ._kit import Bench

FOUR = ((.62, "stop.L", "stop", "lens_red", ""), (.725, "reverse.L", "reversing", "lens_white", ""), (.83, "tail.L", "tail", "lens_red", ""), (.95, "turn_rear.L", "indicator", "lens_amber", "left"))


def lights(style):
    def make(v):
        """A beam with the lamps, the number plate and a coupling jaw."""
        b, z, L, lamps = Bench(v), .70 - v.frame_z, [], []
        b.block("REAR BEAM", "chassis", (.06, 2.1, .14), (0, 0, z), .015, 1)
        if style == "round":
            for y, nm, kind, mat, fn in FOUR:
                p = tagged(facing(revolve("REAR LAMP", mat, [(0, .022), (.030, .018), (.044, .004), (.047, -.02)][::-1], 20 if v.near else 8, "x", 60), -1), nm, "face")
                L += [p.moved(np.diag([-1., -1., 1.]), (-.052, y, z)), revolve("REAR LAMP", "black", [(.050, .0), (.050, .05), (0, .05)], 20 if v.near else 8, "x", 40).moved(t=(-.052, y, z))]
                lamps.append(round_lamp(nm, kind, (-.052, y, z), .047, -1, function=fn))
        else:
            L.append(rbox("REAR LAMP", "black", (.09, .43, .15), (-.04, .80, z), .025, 1))
            for y, nm, kind, mat, fn in FOUR:
                p, q = lamp_box("REAR LAMP", nm, kind, (.03, .095, .115), (-.078, y, z), (-1, 0, 0), .010, mat, function=fn)
                L.append(p), lamps.append(q)
        p, q = lamp_box("REAR REFLECTOR", "reflex.L", "reflector_red", (.012, .10, .05), (-.036, .90, z - .115), (-1, 0, 0), .004)
        b.pair([*L, p], [*lamps, q])
        b.lamp("REAR FOG LAMP", "rear_fog", "rear_fog", (.03, .11, .08), (-.045, .46, z), (-1, 0, 0))
        b.add(*number_plate(np.array([-.035, 0.0, z]), np.array([-1.0, 0, 0])), rbox("PLATE LAMP", "black", (.05, .20, .03), (-.055, 0, z + .075), .008, 1))
        if v.near:
            b.lamp("PLATE LAMP", "plate", "plate", (.014, .10, .006), (-.06, 0, z + .058), (0, 0, -1), .002, "white_lamp")
        b.boxes = [((.10, 2.1, .16), (-.03, 0, z))]
        return b.done()
    return make


def underrun(v):
    b, d = Bench(v), -v.frame_z
    b.block("UNDERRUN BAR", "chassis", (.10, 2.36, .12), (.12, 0, .50 + d), .015, 1)
    b.pair([rbox("UNDERRUN ARM", "chassis", (.08, .06, .38), (.16, .48, .69 + d), .006, 1)])
    b.boxes = [((.10, 2.36, .12), (.12, 0, .50 + d))]
    return b.done()


def drawbar(v):
    b = Bench(v)
    h = min(.26, v.frame_z - .78)                                      # it ends above the lamps' beam
    b.block("DRAWBAR PLATE", "chassis", (.04, .80, h), (-.03, 0, .01 - h / 2), .01, 1)
    b.block("TOW COUPLING", "castiron", (.24, .24, min(.20, h)), (-.14, 0, -min(.20, h) / 2), .04, 2)
    return b.done()


def lift(v):
    """A tail lift, folded up against the doors."""
    b, d = Bench(v), -v.frame_z
    b.block("TAIL LIFT PLATE", "alu", (.07, 2.44, 1.65), (-.16, 0, .92), .015, 1, far=True)
    b.pair([rbox("TAIL LIFT ARM", "chassis", (.45, .08, .12), (.05, .50, .55 + d), .015, 1), rbox("TAIL LIFT ARM", "chassis", (.08, .08, 1.0 - .4), (-.12, .50, .82 + d), .015, 1)])
    b.block("UNDERRUN BAR", "chassis", (.10, 2.30, .12), (.02, 0, .47 + d), .015, 1)
    return b.done()


def boards(v):
    """The marker boards of a wide or long load: red and white, slanting."""
    b = Bench(v)
    parts = [rbox("MARKER BOARD", "plate_white", (.02, .42, .42), (-.12, .95, .05), .004, 1)]
    for k in (-.14, 0.0, .14):
        parts.append(rbox("MARKER STRIPE", "lens_red", (.004, .42, .07), (-.132, .95, .05 + k), 0, 0))
    b.pair(parts)
    return b.done()


low = ("frame_z",)
OWN = (("-own_tail", "This body carries its own lamps, bumper and coupling at the rear"),)
MODULES = (
    Thing("lamps", "Lamps, flat", lights("long"), weight=6, where="rear", asks=low, slots=("lamps",), gives=("lamps",), room=lambda v: .13, needs=OWN),
    Thing("lamps_round", "Lamps, round", lights("round"), weight=1, where="rear", asks=low, slots=("lamps",), gives=("lamps",), room=lambda v: .08, needs=OWN),
    Thing("underrun", "Underrun bar", underrun, weight=5, where="rear", asks=low, slots=("low",), mass=.05, needs=(*OWN, ("rigid", "A tractor's rear stays free for the trailer"),)),
    Thing("drawbar", "Drawbar coupling", drawbar, weight=2, where="rear", asks=low, slots=("middle",), gives=("drawbar",), room=lambda v: .26, mass=.15, needs=(*OWN, ("rigid", "A tractor pulls a semi-trailer, not one with a drawbar"),)),
    Thing("tail_lift", "Tail lift", lift, weight=2, where="rear", asks=low, slots=("floor", "low"), room=lambda v: .20, mass=1.0, needs=(("floor", "A tail lift needs a loading floor at the rear"),)),
    Thing("boards_rear", "Marker boards", boards, weight=0, where="rear", slots=("boards",), gives=("marks",), room=lambda v: .15),
)
