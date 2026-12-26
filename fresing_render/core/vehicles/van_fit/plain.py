"""What stands in and on a van, as plain shapes of the right size (task 0887a; 0887f makes the real ones).

On a wall: x = 0 its front end, y = 0 the wall, z = 0 the load floor; drawn for the left wall, so it reaches to -y and back to -x. On the
floor: x = 0 its front end, y = 0 its middle. On the roof: its mount's middle, z = 0 the roof. At the rear: x = 0 the van's end, z = 0 the road."""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from ..chassis._kit import Bench
from ..kit import rbox, revolve
from ..parts import lamp_box, number_plate, tagged
from ..van_frame import Number, Thing
from ...lamps import Lamp


FOOT = .28                                   # shelves hang on the wall, clear of a wheel box


def shelves(v):
    b, L, h, d = Bench(v), v.length, v.height or 1.10, v.depth or .35
    for x in (-.015, -L + .015):
        b.block("RACK END", "alu", (.02, d, h - FOOT), (x, -d / 2, (h + FOOT) / 2), .004, 1)
    n = 4 if v.near else 2
    for k in range(n):
        z = FOOT + .02 + k * (h - FOOT - .05) / max(1, n - 1)
        b.block("RACK SHELF", "steel", (L - .05, d - .01, .02), (-L / 2, -d / 2, z), .003, 1)
        if v.near and k < n - 1:
            m = max(1, round(L / .30))
            for q in range(m):
                b.block("DRAWER", "grey" if q % 3 else "alu", (L / m - .03, .012, .14), (-(q + .5) * (L - .05) / m - .025, -d + .008, z + .09), .004, 1)
    return b.done()


def pallet(v):
    b = Bench(v)
    for y in (-.36, 0, .36):
        b.block("PALLET", "plywood", (1.18, .10, .10), (-.60, y, .05), .004, 1)
    b.block("PALLET", "plywood", (1.20, .80, .03), (-.60, 0, .125), .004, 1)
    b.block("CARTONS", "carton", (1.16, .76, .80), (-.60, 0, .54), .01, 1)
    return b.done()


def rack(v):
    """Bars and a rail along the whole roof."""
    b, L, w = Bench(v), v.length, v.roof_half
    for s in (1, -1):
        b.rail("ROOF RACK", "alu", [(L / 2 - .05, s * (w - .03), .13), (-L / 2 + .05, s * (w - .03), .13)], .020, 8)
    for x in np.linspace(L / 2 - .12, -L / 2 + .12, max(3, round(L / .6))):
        b.block("ROOF BAR", "alu", (.04, 2 * w - .04, .03), (float(x), 0, .115), .006, 1)
        if v.near:
            b.pair([rbox("RACK FOOT", "steel", (.05, .04, .20), (float(x), w - .05, .01), .006, 1)])
    b.boxes = [((L - .1, 2 * w - .04, .03), (0, 0, .115))]
    return b.done()


def ladder(v):
    b, L = Bench(v), v.metres or 2.5
    for y in (.09, .49):
        b.rail("LADDER", "alu", [(L / 2, y, .05), (-L / 2, y, .05)], .026, 6)
    for x in np.linspace(L / 2 - .15, -L / 2 + .15, max(3, round(L / .28)) if v.near else 3):
        b.rail("LADDER RUNG", "alu", [(float(x), .09, .05), (float(x), .49, .05)], .014, 5)
    b.boxes = [((L, .45, .05), (0, .29, .05))]
    return b.done()


def beacon(v):
    b, n = Bench(v), 20 if v.near else 8
    b.add(revolve("BEACON", "black", [(0, -.07), (.055, -.07), (.055, 0), (.075, 0), (.075, .035), (0, .035)][::-1], n, "z").moved(t=(-.10, 0, 0)),
          tagged(revolve("BEACON", "lens_amber", [(0, .15), (.05, .145), (.066, .12), (.07, .035)], n, "z").moved(t=(-.10, 0, 0)), "beacon", "lens" if v.near else "face"))
    if v.near:
        b.add(tagged(revolve("BEACON", "white_lamp", [(0, .11), (.022, .11), (.022, .04)], 10, "z").moved(t=(-.10, 0, 0)), "beacon", "source"))
    b.lamps.append(Lamp("beacon", "beacon", (-.10, 0.0, .09), (1.0, 0.0, 0.0), .14, .12))
    return b.done()


def step(v):
    """In two halves: a tow ball has its place between them."""
    b = Bench(v)
    b.pair([rbox("REAR STEP", "black", (.18, .48, .05), (-.09, .41, .42), .015, 2), rbox("STEP ARM", "chassis", (.35, .05, .06), (.12, .62, .40), .008, 1)])
    return b.done()


def towbar(v):
    b, n = Bench(v), 20 if v.near else 8
    b.block("TOW BAR", "chassis", (.08, 1.10, .08), (.22, 0, .36), .01, 1)
    b.rail("TOW NECK", "castiron", [(.20, 0, .34), (-.02, 0, .31), (-.095, 0, .33), (-.10, 0, .37)], .022, 10)
    b.add(revolve("TOW BALL", "chrome", [(0, .425), (.013, .421), (.023, .41), (.025, .40), (.022, .388), (.014, .378), (.0135, .35)], n, "z").moved(t=(-.10, 0, 0)))
    return b.done()


def lift(v):
    """A lift that folds under the floor."""
    b = Bench(v)
    b.block("LIFT BOX", "chassis", (.42, .96, .13), (.27, 0, .33), .015, 2)
    b.block("LIFT PLATE", "alu", (.06, 1.50, .11), (-.02, 0, .34), .012, 1)
    b.pair([rbox("LIFT ARM", "chassis", (.36, .06, .07), (.22, .42, .235), .01, 1)])
    return b.done()


FOUR = ((.62, "stop.L", "stop", "lens_red", ""), (.725, "reverse.L", "reversing", "lens_white", ""), (.83, "tail.L", "tail", "lens_red", ""), (.95, "turn_rear.L", "indicator", "lens_amber", "left"))


def lights(v):
    """A beam with the lamps and the number plate, .70 m up. (The truck's, in ``chassis/at_rear.py``, hang on arms from a truck's frame.)"""
    b, z, L, lamps = Bench(v), .70 - v.frame_z, [], []
    b.block("REAR BEAM", "chassis", (.06, 2.1, .14), (0, 0, z), .015, 1)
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


class Low:
    """What the truck's lamp bar is drawn from, on a van's chassis: 0.60 m above the road, narrower."""
    frame_z = 0.0

    def __init__(self, v):
        self.near, self.close = v.near, v.close


def rear_lamps(v):
    m, k, up = lights(Low(v)), .90, -.10
    m.parts = [replace(p, V=p.V * [1, k, 1] + [0, 0, up]) for p in m.parts]
    m.lamps = [replace(q, at=(q.at[0], q.at[1] * k, q.at[2] + up)) for q in m.lamps]
    m.boxes = [((s[0], s[1] * k, s[2]), (a[0], a[1], a[2] + up)) for s, a in m.boxes]
    return m


VAN = ("van", "A chassis cab has lamps and a step of its body")
MODULES = (
    Thing("shelves", "Shelves", shelves, weight=5, where="wall", room=lambda v: v.length or 1.0, grow="length", likes=2.4, deep=lambda v: v.depth or .35, high=lambda v: v.height or 1.10, most=3,
          fields=(Number("length", "Length", .50, 4.0, .05), Number("height", "Height", .80, 2.00, .05), Number("depth", "Depth", .25, .50, .05)), mass=lambda v: .045 * (v.length or 1.0) * (v.height or 1.10), close=False),
    Thing("pallet", "Pallet with cartons", pallet, weight=3, where="floor", room=lambda v: 1.20, wide=lambda v: .80, high=lambda v: .95, most=4, close=False),
    Thing("rack", "Roof rack", rack, weight=4, where="roof", mount="middle", fills=True, area=lambda v: ((-v.roof_half, v.roof_half, -v.length / 2, v.length / 2),), high=lambda v: .15, gives=("rack",), asks=("length", "roof_half"),
          mass=lambda v: .012 * v.length, close=False),
    Thing("ladder", "Ladder on the rack", ladder, weight=2, where="roof", mount="middle", on="rack", fields=(Number("metres", "Length", 2.0, 5.0, .25),), high=lambda v: .08,
          area=lambda v: ((.06, .52, -(v.metres or 2.5) / 2, (v.metres or 2.5) / 2),), mass=lambda v: .005 * (v.metres or 2.5), needs=(("rack", "A ladder on the roof needs a roof rack"),), close=False),
    Thing("beacon", "Beacon", beacon, weight=2, where="roof", mount="front", area=lambda v: ((-.10, .10, -.20, 0.0),), gives=("beacon",), high=lambda v: .15, mass=.002, close=False),
    Thing("step", "Step at the rear", step, weight=3, where="rear", slots=("step",), room=lambda v: .19, mass=.02, needs=(VAN,), close=False),
    Thing("towbar", "Tow bar", towbar, weight=4, where="rear", slots=("tow",), room=lambda v: .13, gives=("ball",), mass=.03, close=False),
    Thing("lift", "Lift under the floor", lift, weight=.5, where="rear", slots=("tow", "step", "low"), room=lambda v: .05, mass=.18, close=False),
    Thing("lamps", "Rear lamps", rear_lamps, weight=1, where="rear", slots=("lamps",), room=lambda v: .13, needs=(("-van", "A van has its rear lamps in its doors"),), close=False),
)
