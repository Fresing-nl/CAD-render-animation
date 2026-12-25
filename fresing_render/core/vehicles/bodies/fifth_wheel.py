"""A tractor's "body": the fifth wheel, the catwalk before it and the trailer's hoses (task 0883a, plain; 0883e). x = 0 its middle."""
from __future__ import annotations

import math

import numpy as np

from ..chassis._kit import Bench
from ..kit import TOP, plate, rbox, rounded, tube
from ..truck_frame import Body


def make(v):
    b = Bench(v)
    hor = [(-.42, -.46), (-.20, -.46), (.18, -.40), (.44, -.24), (.44, .24), (.18, .40), (-.20, .46), (-.42, .46), (-.55, .33), (-.52, .16), (-.30, .055), (-.02, .055), (.02, .0), (-.02, -.055), (-.30, -.055), (-.52, -.16), (-.55, -.33)]
    b.add(plate("FIFTH WHEEL", "grease", rounded(hor, .035, 4 if v.near else 1), TOP, .125, .175, .008))
    b.pair([rbox("FIFTH WHEEL STAND", "chassis", (.30, .12, .13), (-.05, .37, .07), .02, 1)])
    b.add(rbox("MOUNTING PLATE", "chassis", (.95, .98, .02), (-.05, 0, .01), .004, 1))
    a, e = .60, v.gap - .06                                             # the catwalk from the plate to the cab
    if e - a > .15:
        b.add(rbox("CATWALK", "alu", (e - a, 1.55, .025), ((a + e) / 2, 0, .015), .004, 1))
        if v.near:
            b.out += [rbox("CATWALK RIB", "alu", (e - a - .04, .012, .008), ((a + e) / 2, float(y), .030), 0, 0) for y in np.linspace(-.72, .72, 15)]
        post = min(e - .15, a + .35)
        b.add(tube("HOSE POST", "chassis", [(post, -.36, 0), (post, -.36, .38), (post, .28, .38), (post, .28, 0)], .018, 8 if v.near else 4))
        if v.near:
            x, z = v.gap - .03, .72
            for y, mat in zip((-.26, -.12, .04, .18), ("red_hose", "yellow_hose", "black", "black")):
                t = np.linspace(0, 1, 84)
                axis = np.stack([x + (post - x) * t, y + .04 * np.sin(3 * t), z - (z - .36) * t - .28 * np.sin(math.pi * t)], 1)
                ang, w = 2 * math.pi * 11 * t, np.clip(np.minimum(t, 1 - t) / .06, 0, 1) * .036
                b.out.append(tube("AIR HOSE", mat, axis + np.stack([w * np.cos(ang) * .5, w * np.cos(ang + 1.57), w * np.sin(ang)], 1), .0065, 4))
            b.add(rbox("HOSE PANEL", "black", (.05, .62, .16), (x + .005, -.04, z), .015, 1))
            b.out += [rbox("HOSE PANEL FOOT", "chassis", (.03, .04, z - .04), (x + .012, y, z / 2 - .02), 0, 0) for y in (-.26, .18)]      # (behind a crane there is no cab's back to hold it)
    b.boxes = [((1.0, .95, .18), (-.05, 0, .09))]
    return b.done()


MODULE = Body("tractor", "Tractor for a semi-trailer", make, weight=5, asks=("gap",), length=None, gives=("fifth",), high=lambda v: .2, usual={"rear": ("lamps",)})
