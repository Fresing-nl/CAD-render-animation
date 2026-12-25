"""For who drives people for a living (task 0887g): entry step, taxi sign, school signs, air conditioning, suitcases."""
from __future__ import annotations

import numpy as np

from ...lamps import Lamp
from ..chassis._kit import Bench
from ..kit import plate, rbox, revolve, rounded, tube, SIDE
from ..parts import tagged
from ..spec import Field, Number, Option
from ..van_frame import Thing
from ._draw import words

SIDE_DOOR = (("van", "A chassis cab has no side door to step in by"), ("-no_side", "A step at the side door needs a side door"))


def entry(v):
    """A step under the side door: electric ones slide out of a box, the other folds down on two arms."""
    b, wide = Bench(v), min(.95, abs(v.door_from - v.door_to) - .15)
    x, out, by_hand = v.door_from - .08 - wide / 2, v.out == "out", v.works == "hand"
    z, y = max(.20, min(.27, v.floor_z * .42)), -(v.van_width / 2 - .10)
    t = -.24 if out else 0.0
    b.block("ENTRY STEP", "alu", (wide, .28, .028), (x, y + .06 + t, z), .008, 2 if v.close else 1)
    if v.near:
        b.block("ENTRY STEP EDGE", "signal_yellow", (wide, .03, .034), (x, y - .075 + t, z), .008, 1)
        for k in range(9 if v.close else 0):
            b.block("ENTRY STEP RIB", "dark", (wide - .06, .006, .004), (x, y + .17 + t - k * .024, z + .015), 0, 0)
        if by_hand:
            for s in (1, -1):
                b.rail("ENTRY STEP ARM", "steel", [(x + s * (wide / 2 - .06), y + .20, z + .10), (x + s * (wide / 2 - .06), y + .08 + t, z + .01)], .012, 6)
        else:
            b.block("ENTRY STEP BOX", "black", (wide + .06, .34, .075), (x, y + .22, z + .012), .015, 1)
            if v.close:
                b.block("ENTRY STEP MOTOR", "dark", (.16, .08, .08), (x - wide / 2 + .12, y + .30, z - .03), .015, 1)
    return b.done()


def taxi(v):
    b = Bench(v)
    o = rounded([(-.03, .02), (-.19, .02), (-.165, .135), (-.055, .135)], .02, 4 if v.near else 1)
    b.add(tagged(plate("TAXI SIGN", "signal_yellow" if v.colour != "white" else "lamp_white", o, SIDE, -.22, .22), "taxi", "face"))
    b.lamps.append(Lamp("taxi", "cab", (-.11, 0, .08), (1.0, 0.0, 0.0), .40, .10, "inside"))
    b.block("TAXI SIGN FOOT", "black", (.19, .40, .05), (-.11, 0, .0), .012, 1)
    if v.near:
        s, c = .19, .98                                           # on the sloping faces
        for look in (1, -1):
            q = words("TAXI", .072, (0, 0, 0), look, "black", "SIGN LETTERS" if v.close else "SIGN TEXT", .20)
            x = -.0405 if look > 0 else -.1795
            for p in q:
                a = -look * .2145
                R = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
                b.add(p.moved(R, (x + look * .0015, 0, .0775)))
    b.boxes.append(((.14, .44, .12), (-.11, 0, .08)))
    return b.done()


def school(look):
    """A yellow-orange board with two children running, as on school buses; ``look`` 1 = seen from ahead."""
    def draw(v):
        b, x = Bench(v), -.05 if look > 0 else .05
        b.block("SCHOOL SIGN", "signal_yellow", (.022, .44, .44), (x, 0, .27), .012, 2 if v.near else 0)
        b.block("SCHOOL SIGN EDGE", "black", (.018, .46, .46), (x - look * .004, 0, .27), .012, 1)
        if v.near:
            f = x + look * .0125
            for y, k in ((.085, 1.0), (-.095, .84)):              # a big and a small one
                def P(a, z):
                    return (f, y + a * k * look, .095 + z * k)
                t = .017 * k
                b.add(revolve("SCHOOL SIGN CHILD", "black", [(0, .002), (.026 * k, .002), (.026 * k, -.002), (0, -.002)], 14, "x").moved(t=P(.01, .30)))
                for q in ((P(0, .25), P(-.005, .15)), (P(0, .24), P(.055, .19)), (P(.055, .19), P(.08, .22)), (P(0, .24), P(-.055, .20)), (P(-.055, .20), P(-.07, .15)), (P(-.005, .15), P(.045, .10)), (P(.045, .10), P(.035, .03)),
                          (P(-.005, .15), P(-.04, .09)), (P(-.04, .09), P(-.085, .075))):
                    b.add(_flat(q, t))
            b.pair([rbox("SCHOOL SIGN FOOT", "black", (.16, .03, .03), (x - look * .06, .15, .015), .006, 1), rbox("SCHOOL SIGN FOOT", "black", (.016, .03, .18), (x - look * .018, .15, .12), .004, 0)])
        b.boxes.append(((.03, .46, .46), (x, 0, .27)))
        return b.done()
    return draw


def _flat(q, t):
    p = tube("SCHOOL SIGN CHILD", "black", q, t, 6)
    p.V[:, 0] = q[0][0] + (p.V[:, 0] - q[0][0]) * .12
    return p


def cooler(v):
    """Air conditioning for the passengers: a flat pod with two fans."""
    b, n = Bench(v), 24 if v.close else 12
    o = rounded([(.55, .0), (-.55, .0), (-.50, .15), (.38, .15)], .045, 5 if v.near else 1)
    b.add(plate("AIR CONDITIONING", "lamp_white", o, SIDE, -.42, .42, .02 if v.close else 0.0))
    b.boxes.append(((1.05, .84, .14), (0, 0, .07)))
    if v.near:
        for y in (.19, -.19):
            b.add(revolve("AIR CONDITIONING FAN", "dark", [(0, .156), (.135, .156), (.15, .148), (0, .148)], n, "z").moved(t=(-.12, y, 0)))
            for r in (.05, .09, .125) if v.close else ():
                a = np.linspace(0, 2 * np.pi, 24, endpoint=False)
                b.add(tube("AIR CONDITIONING GRID", "black", [(-.12 + r * np.cos(t), y + r * np.sin(t), .158) for t in a], .003, 4, closed=True))
        for k in range(7 if v.close else 0):
            b.block("AIR CONDITIONING SLOT", "dark", (.012, .60, .004), (.16 + k * .028, 0, .1505), 0, 0)
    return b.done()


CASES = (("shirt_red", .42, .26, .62), ("cloth_navy", .46, .28, .70), ("grey", .38, .24, .56), ("shirt_blue", .44, .26, .66), ("black", .40, .30, .50), ("shirt_green", .36, .22, .54))


def luggage(v):
    """A rack with two boards and suitcases on them."""
    b, w, h = Bench(v), (v.wide or 1.2) / 2, v.height or 1.20
    if not v.near:
        return b.done()
    n = 8 if v.close else 5
    for s in (1, -1):
        b.rail("LUGGAGE RACK", "alu", [(-.03, s * (w - .02), .01), (-.03, s * (w - .02), h - .02), (-.55, s * (w - .02), h - .02), (-.55, s * (w - .02), .01)], .014, n)
    for z in (.05, h * .56):
        b.block("LUGGAGE RACK", "grey", (.55, 2 * w - .03, .02), (-.29, 0, z), .004, 0)
        b.rail("LUGGAGE RACK", "alu", [(-.03, w - .02, z + .12), (-.03, -w + .02, z + .12)], .010, n)
    if (v.cases or "yes") == "yes":
        y, k = w - .06, 0
        for z, room in ((.06, h * .56 - .08), (h * .56 + .01, h - h * .56 - .04)):
            y = w - .06
            while True:
                mat, a, d, c = CASES[k % len(CASES)]
                c = min(c, room - .03)
                if y - d < -w + .05:
                    break
                g = 3 if v.close else 1
                b.block("SUITCASE", mat, (a, d - .02, c), (-.30, y - d / 2, z + c / 2 + .005), .045, g)
                if v.close:
                    b.rail("SUITCASE GRIP", "black", [(-.36, y - d / 2, z + c), (-.36, y - d / 2, z + c + .022), (-.24, y - d / 2, z + c + .022), (-.24, y - d / 2, z + c)], .008, 6)
                    b.block("SUITCASE BAND", "black", (.012, d - .012, c + .006), (-.20, y - d / 2, z + c / 2 + .005), .004, 0)
                y, k = y - d, k + 1
            k += 1
    return b.done()


MODULES = (
    Thing("entry_step", "Step at the side door", entry, weight=1, where="outside", slots=("entry",), asks=("door_from", "door_to", "van_width", "floor_z"), mass=.02, needs=SIDE_DOOR,
          fields=(Field("out", "Step", (Option("in", "In", 3), Option("out", "Out", 1))), Field("works", "Works", (Option("electric", "By itself", 3), Option("hand", "By hand", 1))))),
    Thing("taxi_sign", "Taxi sign", taxi, weight=.6, where="roof", mount="front", area=lambda v: ((-.23, .23, -.21, 0.0),), high=lambda v: .14, mass=.002, gives=("taxi",), fields=(Field("colour", "Colour", (Option("yellow", "Yellow", 3), Option("white", "White", 1))),)),
    Thing("school_front", "School sign at the front", school(1), weight=.3, where="roof", mount="front", area=lambda v: ((-.24, .24, -.20, 0.0),), high=lambda v: .51, mass=.004, gives=("school",)),
    Thing("school_rear", "School sign at the rear", school(-1), weight=.3, where="roof", mount="rear", area=lambda v: ((-.24, .24, 0.0, .20),), high=lambda v: .51, mass=.004, gives=("school",)),
    Thing("cooler", "Air conditioning for the passengers", cooler, weight=.4, where="roof", mount="middle", area=lambda v: ((-.43, .43, -.56, .56),), high=lambda v: .17, mass=.04),
    Thing("luggage", "Luggage rack with suitcases", luggage, weight=.8, where="floor", mount="rear", above=True, room=lambda v: .58, wide=lambda v: v.wide or 1.2, high=lambda v: (v.height or 1.20) + .01, most=1, mass=.06,
          fields=(Number("wide", "Width", .6, 1.6, .1), Number("height", "Height", .8, 1.6, .1), Field("cases", "Suitcases", (Option("yes", "On it", 3), Option("no", "Empty", 1))))),
)
