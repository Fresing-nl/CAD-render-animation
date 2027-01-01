"""Snow plough on the front (task 0887e): a curved blade on a push frame, raised for the road or down on it. x = 0 the bumper's face, z = 0 its
middle, about 0.55 m above the road."""
from __future__ import annotations

import math

import numpy as np

from ..chassis._kit import Bench
from ..kit import SIDE, Door, plate, rbox, tube
from ..parts import opened
from ..spec import Field, Option
from ..van_frame import Thing

ROAD, W, LIFT = -.53, 2.20, .30              # the road, the blade's width, how high it is carried


def make(v):
    b, n = Bench(v), "plough"
    s = v.pick(14, 8, 3)
    face = [(.58 + .16 * (1 - math.sin(a)) - .02, ROAD + .10 + .70 * t) for t, a in zip(np.linspace(0, 1, s), np.linspace(.35, math.pi - .55, s))]        # hollow to the front
    back = [(x - .012, z) for x, z in face]
    b.add(plate("PLOUGH BLADE", "orange_plate", [*face, *back[::-1]], SIDE, -W / 2, W / 2, 0, n))
    b.add(rbox("PLOUGH EDGE", "rubber", (.030, W - .02, .16), (face[0][0] - .004, 0, ROAD + .085), .004, 1 if v.near else 0, n))
    b.add(rbox("PLOUGH RIM", "orange_plate", (.05, W + .01, .035), (face[-1][0] - .005, 0, face[-1][1]), .010, 1 if v.near else 0, n))
    if v.near:
        for y in np.linspace(-W / 2 + .04, W / 2 - .04, 7 if v.close else 5):
            o = [(x - .010, z) for x, z in face]
            b.add(plate("PLOUGH RIB", "orange_plate", [*o, *[(min(x - .075, .52), z) for x, z in face[::-1]]], SIDE, float(y) - .008, float(y) + .008, 0, n))
        for y in (-.62, .62):                                             # springs let the blade give when it meets a kerb
            b.add(tube("PLOUGH SPRING", "steel", [(.50, y, ROAD + .62), (.40, y, ROAD + .36)], .030, 10, n))
        b.pair([tube("PLOUGH POLE", "orange_plate", [(face[-1][0], W / 2 - .03, face[-1][1]), (face[-1][0], W / 2 - .03, face[-1][1] + .55)], .010, 6, n), rbox("PLOUGH FLAG", "lens_red", (.012, .02, .14), (face[-1][0], W / 2 - .05, face[-1][1] + .47), 0, 0, n)])
    b.add(rbox("PUSH BEAM", "chassis", (.08, 1.35, .08), (.45, 0, ROAD + .34), .008, 1 if v.near else 0, n))
    for q in (-1, 1):
        b.add(tube("PUSH ARM", "chassis", [(.06, q * .36, ROAD + .36), (.43, q * .10, ROAD + .34)], .032, v.pick(12, 8, 4), n))
    b.add(tube("PLOUGH SHAFT", "steel", [(.06, -.46, ROAD + .36), (.06, .46, ROAD + .36)], .024, v.pick(14, 8, 4)))
    b.pair([rbox("PLOUGH PLATE", "chassis", (.05, .06, .46), (.030, .42, ROAD + .52), .006, 1 if v.close else 0)])
    b.add(rbox("PLOUGH PLATE", "chassis", (.04, .90, .10), (.030, 0, ROAD + .72), .006, 1 if v.close else 0))
    up = v.pose == "up"
    turn = math.degrees(math.asin(LIFT / .55))
    b.doors[n] = Door((.06, 0.0, ROAD + .36), "y", turn)
    b.out = opened(b.out, b.doors, {n: 1.0 if up else 0.0})
    if v.near:
        z = ROAD + .36 + (.22 if up else .02)
        b.add(tube("PLOUGH RAM", "chrome", [(.05, 0, ROAD + .72), (.36, 0, z)], .016, 8), tube("PLOUGH RAM", "chassis", [(.05, 0, ROAD + .72), (.21, 0, (ROAD + .72 + z) / 2)], .028, 10))
    b.boxes = [((.12, W, .70), (.60 if not up else .52, 0, ROAD + .45 + (LIFT if up else 0)))]
    return b.done()


MODULE = Thing("plough", "Snow plough", make, weight=.2, where="front", mount="bumper", gives=("plough",), room=lambda v: .80, area=lambda v: ((-W / 2, W / 2, -.53, .40),), mass=.18,
               fields=(Field("pose", "Blade", (Option("up", "Raised", 1), Option("down", "Down on the road", 0))),))
