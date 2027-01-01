"""Oil drain: a tank on castors with a bowl on a rod that pulls out (``height`` = the bowl's rim), a sight glass, a tray and the hose to empty it."""
from __future__ import annotations

import math

from . import Kind, Lift
from . import _kit as K

SIZES = {"70": {"label": "70 l", "load": 0, "r": .20, "tall": .62, "bowl": .25, "low": 1.15, "high": 1.72}, "90": {"label": "90 l", "load": 0, "r": .22, "tall": .66, "bowl": .30, "low": 1.24, "high": 1.74}}


class OilDrain(Lift):
    def setup(self):
        self.low, self.high = self.n["low"], self.n["high"]

    def nodes(self, h):
        return {"bowl": K.at(0, 0, h - self.low)}

    def shapes(self, b):
        n = self.n
        r, z0, z1, lo, R = n["r"], .14, .14 + n["tall"], self.low, n["bowl"]
        b.turn("TANK", "paint", [(0, z0), (r * .8, z0), (r, z0 + .05), (r, z1 - .05), (r * .8, z1), (0, z1)], n=None if not b.light else 8)
        for k in range(4):
            b.turned(K.at(0, 0, 0, K.rz(math.pi / 4 + k * math.pi / 2)), lambda: (b.box("FOOT", "paint", r * .5, r + .07, -.02, .02, z0 - .03, z0, .003), b.castor(r + .05, 0, .045, .026, z0 - .03)))
        x = 0.0
        b.rod("ROD SLEEVE", "dark", (x, 0, z1 - .01), (x, 0, z1 + .16), .030)
        with b.on("bowl"):
            b.rod("ROD", "zinc", (x, 0, z1 + .16 - (self.high - lo) - .06), (x, 0, lo - .16), .020)
            t = .005
            b.turn("BOWL", "paint", [(.018, lo - .17), (.05, lo - .16), (R * .75, lo - .09), (R, lo - .06), (R, lo), (R - t, lo), (R - t, lo - .058), (R * .75 - t, lo - .085), (.05, lo - .152), (.018, lo - .162)], closed=True)
            if b.near:
                b.box("BOWL GRID", "zinc", -R * .9, R * .9, -.004, .004, lo - .062, lo - .056, .001)
                b.box("BOWL GRID", "zinc", -.004, .004, -R * .9, R * .9, lo - .062, lo - .056, .001)
                b.rod("BOWL OIL", "oil", (0, 0, lo - .140), (0, 0, lo - .138), .10)
        if b.near:
            b.rod("LOCK KNOB", "black", (.03, 0, z1 + .10), (.075, 0, z1 + .10), .018)
            b.rod("SIGHT GLASS", "glass", (r + .010, .0, z0 + .10), (r + .010, 0, z1 - .10), .010)
            b.rod("SIGHT OIL", "oil", (r + .010, 0, z0 + .10), (r + .010, 0, z0 + .24), .007)
            for z in (z0 + .09, z1 - .10):
                b.rod("SIGHT END", "zinc", (r - .01, 0, z), (r + .026, 0, z), .012)
            b.tube("PUSH HANDLE", "zinc", K.rounded_line([(-r + .01, .11, z1 - .12), (-r - .12, .11, z1 + .10), (-r - .12, -.11, z1 + .10), (-r + .01, -.11, z1 - .12)], .05), .011)
            b.box("TOOL TRAY", "paint", -.15, .15, r - .02, r + .13, z1 - .03, z1 - .024, .001)
            b.box("TOOL TRAY EDGE", "paint", -.15, .15, r + .126, r + .13, z1 - .024, z1 + .010, .001)
            b.tube("DRAIN HOSE", "hose", [(0, -r + .01, z0 + .05), (.03, -r - .05, z0 + .08), (.12, -r - .06, z0 + .30), (.10, -r - .03, z1 - .10), (.02, -r - .02, z1 - .05), (-.05, -r - .035, z1 - .14)], .012, spline=5)
            b.words(n["label"].split()[0], (0, -r - .0006, z0 + .40), (1, 0, 0), (0, 0, 1), .06)

    def takes(self):
        return {}


KIND = Kind("oil_drain", "Oil drain", "beside", SIZES, OilDrain, "90", (), (), (), "RAL 3020")
