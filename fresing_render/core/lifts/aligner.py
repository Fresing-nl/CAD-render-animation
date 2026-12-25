"""Wheel aligner: a column with a beam and a camera at each end (its height = ``height``), a cabinet with the screen, and four targets on the wheels' clamps."""
from __future__ import annotations

import math

from . import Kind, Lift, Number
from . import _kit as K

SIZES = {"car": {"label": "camera beam 2.6 m", "load": 0, "beam": 2.60}, "van": {"label": "camera beam 2.8 m", "load": 0, "beam": 2.78}}


class Aligner(Lift):
    """x = the way the vehicle looks; the column stands at the origin in front of it, its cameras look to −x."""

    def setup(self):
        self.low, self.high = .55, 2.60

    def nodes(self, h):
        return {"beam": K.at(0, 0, h - self.low), "weight": K.at(0, 0, -(h - self.low) * .5)}

    def lines(self, h):
        y = .02
        return [K.Line("BEAM CABLE", "hose", .009, K.loop((.10, y, 1.60), (.10, y - .10, .60 + (h - self.low)), 2.3, 9))]

    def shapes(self, b):
        lo, B = self.low, self.n["beam"] / 2
        b.box("COLUMN", "paint", -.06, .06, -.09, .09, .02, 2.82, .008)
        b.box("COLUMN FOOT", "dark", -.16, .16, -.20, .20, 0, .02, .003)
        b.bolts([(x, y, .02) for x in (-.12, .12) for y in (-.16, .16)], "z", .010, .012)
        if b.near:
            for s in (1, -1):
                b.box("COLUMN RAIL", "steel_worn", -.075, -.058, s * .060 - .010, s * .060 + .010, .25, 2.75, .002)
            b.box("COLUMN CAP", "dark", -.065, .065, -.095, .095, 2.82, 2.84, .005)
        with b.on("beam"):
            b.box("CARRIAGE", "dark", -.13, -.078, -.13, .13, lo - .13, lo + .13, .006)
            b.box("BEAM", "paint", -.23, -.13, -B + .10, B - .10, lo - .055, lo + .055, .012)
            for s in (1, -1):
                def head():
                    b.box("CAMERA HOUSING", "plastic", -.10, .10, -.17, .17, -.085, .085, .025)
                    b.box("CAMERA GLASS", "screen", -.104, -.099, -.13, .13, -.06, .06, 0)
                    if b.near:
                        b.rod("CAMERA LENS", "glass", (-.112, .05, 0), (-.099, .05, 0), .026)
                        b.rod("CAMERA RING", "black", (-.108, .05, 0), (-.099, .05, 0), .034)
                        for i in range(8 if b.close else 0):
                            t = i * math.pi / 4
                            b.rod("CAMERA LAMP", "red", (-.108, .05 + .046 * math.cos(t), .046 * math.sin(t)), (-.103, .05 + .046 * math.cos(t), .046 * math.sin(t)), .005, 6)
                b.turned(K.at(-.18, s * (B - .10), lo, K.rz(s * .22)), head)
            if b.near:
                b.box("SIDE SCREEN", "screen", -.232, -.230, -.24, .24, lo - .035, lo + .035, 0)
        # the cabinet
        y = B + .15 if self.sp.get("cabinet_y") is None else self.sp["cabinet_y"]
        b.turned(K.at(.20, y, 0), lambda: self._cabinet(b))

    def _cabinet(self, b):
        b.box("CABINET", "paint", -.28, .28, -.42, .42, .10, .92, .018)
        for x in (-.22, .22):
            for y in (-.35, .35):
                b.castor(x, y, .038, .025, .10)
        b.box("CABINET TOP", "dark", -.31, .29, -.44, .44, .92, .945, .008)
        b.box("KEYBOARD", "black", -.28, -.13, -.24, .20, .945, .965, .005)
        b.box("SCREEN FOOT", "dark", .02, .10, -.05, .05, .945, 1.18, .005)
        b.box("SCREEN", "dark", -.01, .04, -.48, .48, 1.14, 1.70, .012)
        b.box("SCREEN GLASS", "screen", -.0125, -.0098, -.455, .455, 1.165, 1.68, 0)
        if b.near:
            for z in (.18, .42, .66):
                b.box("DRAWER", "light_grey", -.288, -.278, -.38, .38, z, z + .21, .004)
                b.box("DRAWER GRIP", "dark", -.300, -.288, -.14, .14, z + .165, z + .18, .002)
            b.box("PRINTER", "light_grey", -.12, .24, .20, .42, .945, 1.09, .012)
            for i, (y, z) in enumerate(((-.445, .72), (-.445, .32))):                                  # two targets with their clamps hang at the side
                b.turned(K.at(0, y, z), lambda: self._target(b))

    def _target(self, b):
        for s in (1, -1):
            b.rod("CLAMP ROD", "zinc", (-.17, -.03, s * .035), (.17, -.03, s * .035), .007)
            b.box("CLAMP JAW", "dark", s * .15, s * .18, -.055, -.015, -.06, .06, .004)
            b.rod("CLAMP CLAW", "steel_worn", (s * .165, -.055, .045), (s * .165, -.10, .045), .008)
        b.box("TARGET", "label", -.11, .11, -.11, -.10, -.11, .11, .006)
        if b.close:
            for i in range(5):
                for j in range(5):
                    b.rod("TARGET DOT", "black", (-.08 + i * .04, -.11, -.08 + j * .04), (-.08 + i * .04, -.1108, -.08 + j * .04), .013 if (i, j) == (2, 2) else .009, 10, 0)

    def takes(self):
        return {}


KIND = Kind("aligner", "Wheel aligner", "beside", SIZES, Aligner, "car", (), (Number("cabinet_y", "Cabinet stands beside at", None, -4.0, 4.0),), (), "RAL 3020")
