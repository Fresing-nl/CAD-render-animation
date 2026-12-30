"""Brake tester let into the floor: two sets of rollers in their galvanised frames, a feeler roller between them, and the display on the wall or a post."""
from __future__ import annotations

import math

from . import Choice, Kind, Lift
from . import _kit as K


def _size(label, load, r, roll, apart, gap, wide, deep):
    return {"label": label, "load": load, "r": r, "roll": roll, "apart": apart, "gap": gap, "wide": wide, "deep": deep}


SIZES = {"car": _size("cars and vans, 4 t axle", 4000, .1025, .700, .40, .80, .68, .24), "truck": _size("trucks, 13 t axle", 13000, .1025, 1.000, .40, .80, .68, .25)}


class BrakeTester(Lift):
    def setup(self):
        self.low = self.high = 0.0
        n = self.n
        self.out = n["gap"] / 2 + n["roll"] + .16                                           # half the whole set's width
        self.half = n["wide"] / 2

    def nodes(self, h):
        return {f"feeler_{s}": K.at(0, 0, -.035) for s in "lr"}

    def holes(self):
        n = self.n
        return [(-self.half, s * n["gap"] / 2 if s > 0 else -self.out, self.half, self.out if s > 0 else -n["gap"] / 2, n["deep"]) for s in (1, -1)]

    def shapes(self, b):
        n = self.n
        r, a = n["r"], n["apart"] / 2
        for (x0, y0, x1, y1, d), s in zip(self.holes(), (1, -1)):
            for a0, a1, c0, c1 in ((x0 - .04, x1 + .04, y0 - .04, y0), (x0 - .04, x1 + .04, y1, y1 + .04), (x0 - .04, x0, y0, y1), (x1, x1 + .04, y0, y1)):
                b.box("FRAME", "galv", a0, a1, c0, c1, -d if b.light else -.06, .003, .001)
                if b.near:
                    b.box("PAN WALL", "galv", a0 + .02, a1 - .02, (c0 + .02 if a1 - a0 < .1 else c0 + .021), (c1 - .02 if a1 - a0 < .1 else c1 - .021), -d, -.06, 0)
            b.box("PAN", "galv", x0 - .01, x1 + .01, y0 - .01, y1 + .01, -d - .008, -d, 0)
            i0 = s * (n["gap"] / 2 + .02)
            i1 = s * (n["gap"] / 2 + .02 + n["roll"])
            for x, up in ((-a, 0.0), (a, .03)):                                                 # the front rollers sit a little higher
                z = -r + .012 + up
                b.rod("ROLLER", "grit", (x, i0, z), (x, i1, z), r, 24 if b.close else 14 if b.near else 8, .003)
                if b.near:
                    b.rod("ROLLER SHAFT", "steel_worn", (x, i1, z), (x, i1 + s * .06, z), .025)
                if b.close:
                    for j in range(10):                                                           # welded grip: rows of beads
                        t = 2 * math.pi * j / 10
                        b.box("GRIP ROW", "grit", x + (r + .001) * math.cos(t) - .004, x + (r + .001) * math.cos(t) + .004, i0 + s * .01, i1 - s * .01, z + (r + .001) * math.sin(t) - .004, z + (r + .001) * math.sin(t) + .004, .001)
            with b.on("feeler_" + ("l" if s > 0 else "r")):
                b.rod("FEELER ROLLER", "steel_worn", (0, i0 + s * .03, 0), (0, i1 - s * .03, 0), .024)
            g = r + .015
            for x0b, x1b in ((-self.half + .004, -a - g), (a + g, self.half - .004)):
                b.box("COVER", "galv", x0b, x1b, y0 + .004, y1 - .004, -.008, 0, .001)
                b.tread(x0b + .01, x1b - .01, y0 + .04, y1 - .04, 0, .06)
            e0, e1 = sorted((i1 + s * .012, s * self.out - s * .004))
            b.box("DRIVE COVER", "galv", -a - g, a + g, e0, e1, -.008, 0, .001)
            b.bolts([(x, (e0 + e1) / 2, 0) for x in (-a, 0, a)], "z", .006, .004)
            if b.near:
                b.box("CHAIN CASE", "dark", -a - .05, a + .05, e0 + .02, e1 - .02, -.24, -.03, .01)
                b.box("EDGE MARK", "yellow", -self.half, self.half, y0 - .036 if s > 0 else y1 + .004, y0 - .004 if s > 0 else y1 + .036, .003, .0042, 0)
        if self.sp["display"] != "none":
            self._display(b)

    def _display(self, b):
        x, y = 2.6, self.out + .55
        post = self.sp["display"] == "post"
        z = 1.55
        if post:
            b.box("POST", "dark", x - .05, x + .05, y - .05, y + .05, .02, z, .006)
            b.box("POST FOOT", "dark", x - .22, x + .22, y - .22, y + .22, 0, .02, .004)

        def face():                                                                                # two round scales, one for each side
            b.box("DISPLAY", "paint", -.40, .40, 0, .14, 0, .62, .02)
            for s in (1, -1):
                c = (s * .19, -.001, .38)
                b.rod("SCALE", "label", (c[0], 0, c[2]), (c[0], -.004, c[2]), .155, 32 if b.close else 18 if b.near else 8, 0)
                if b.near:
                    q = K.at(c[0], -.006, c[2], K.ry(math.radians(205 - s * 25)))
                    b.turned(q, lambda: b.box("NEEDLE", "red", -.02, .13, -.002, 0, -.004, .004, 0))
                    b.rod("NEEDLE HUB", "black", (c[0], -.004, c[2]), (c[0], -.014, c[2]), .016)
                    for k in range(11 if b.close else 6):
                        t = math.radians(225 - k * (27 if b.close else 54))
                        b.turned(K.at(c[0], -.0052, c[2], K.ry(t)), lambda: b.box("SCALE MARK", "black", .118, .145, -.001, 0, -.0025, .0025, 0))
            b.box("SCREEN", "screen", -.16, .16, -.003, 0, .06, .17, 0)
        b.turned(K.at(x, y, z, K.rz(math.radians(-90))), face)


KIND = Kind("brake_tester", "Brake tester", "beside", SIZES, BrakeTester, "car", (Choice("display", "Display", (("post", "on a post"), ("wall", "for the wall"), ("none", "none"))),), (), (), "RAL 5010")
