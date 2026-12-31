"""A pit to stand under vehicles: tiled walls with lamps in them, an edge that keeps wheels out, steps, a cover that rolls or slides over it, and a jack that
runs along it. ``height`` = the top of the jack above the floor (below it = down in the pit)."""
from __future__ import annotations

import math

import numpy as np

from . import Choice, Kind, Lift, Number
from . import _kit as K


def _size(label, load, long, wide, deep, below):
    return {"label": label, "load": load, "long": long, "wide": wide, "deep": deep, "below": below}


SIZES = {  # the opening's length and width, the depth, the width below the edge
    "car": _size("car and van, 6 m", 4000, 6.0, .85, 1.50, .85), "truck": _size("truck, 12 m", 15000, 12.0, 1.02, 1.55, 1.02),
    "long": _size("truck and trailer, 20 m", 20000, 20.0, 1.02, 1.55, 1.62),
}


class Pit(Lift):
    def setup(self):
        n = self.n
        self.L, self.w, self.D, self.wb = float(self.sp.get("length") or n["long"]), n["wide"] / 2, n["deep"], n["below"] / 2
        self.big = n["load"] > 5000
        self.low, self.high = -.12, .42 if self.big else .35
        self.steps = 6
        self.go = .24
        self.x1 = self.L / 2 - self.steps * self.go                                    # where the steps begin
        self.jx = min(self.x1 - .5, max(-self.L / 2 + .7, self.sp.get("jack_x", 0.0)))
        self.rail = -.30                                                               # the top of the rails the jack hangs on

    def holes(self):
        return [(-self.L / 2, -self.w, self.L / 2, self.w, self.D)]

    def nodes(self, h):
        return {"jack": K.at(self.jx, 0, 0), "ram": K.at(self.jx, 0, h - self.low)}

    def shapes(self, b):
        L, w, D, wb = self.L / 2, self.w, self.D, self.wb
        self._walls(b, L, w, D, wb)
        self._edge(b, L, w)
        self._steps(b, L, w, D, wb)
        if self.sp["jack"] == "jack":
            self._jack(b, w)
        if self.sp["cover"] != "none":
            self._cover(b, L, w)

    def _walls(self, b, L, w, D, wb):
        t, z0 = .02, -.36
        b.box("PIT FLOOR", "concrete", -L - t, L + t, -wb - t, wb + t, -D - .03, -D, 0)
        for s in (1, -1):
            b.box("PIT WALL", "concrete", -L - t, L + t, s * (w + .001), s * (w + t), z0, -.03, 0)
            if wb > w + .01:
                b.box("PIT CEILING", "concrete", -L - t, L + t, s * w, s * (wb + t), z0 - .02, z0, 0)
            b.box("PIT WALL", "tile", -L - t, L + t, s * wb, s * (wb + t), -D, z0, 0)
            b.box("PIT END", "tile", s * L, s * (L + t), -wb, wb, -D, z0, 0)
            b.box("PIT END", "concrete", s * L, s * (L + t), -w, w, z0, -.03, 0)
        if b.near:                                                                     # tile joints, a grey foot, lamps, sockets, air, the floor's grate
            p = .15 if b.close and self.L < 8 else .30 if b.close else .60
            V = []
            for s in (1, -1):
                y = s * (wb - .0006)
                x = -L + p
                while x < L - .01:
                    V.append((x - .0015, x + .0015, y, y + s * .001, -D, z0))
                    x += p
                z = -D + p
                while z < z0 - .02:
                    V.append((-L, L, y, y + s * .001, z - .0015, z + .0015))
                    z += .15 if b.close else .30
            parts = []
            for q in V:                                                                # a joint is one flat strip: 2 triangles
                x0, x1, y, _y, a, c = q
                P = np.array([(x0, y, a), (x1, y, a), (x1, y, c), (x0, y, c)])
                T = np.array([(0, 1, 2), (0, 2, 3)])
                parts.append(K.part("TILE JOINT", "concrete", P, T[:, ::-1] if y < 0 else T, 30))
            b.add(K.join(parts))
            k = max(2, int((self.x1 + L) / (1.55 if b.close or self.L < 13 else 2.6)))
            for i in range(k):
                x = -L + .15 + (i + .5) * (self.x1 + L - .3) / k
                for s in (1, -1):
                    a, c = s * (wb - .002), s * (wb - .045)
                    b.box("LAMP HOUSING", "light_grey", x - .56, x + .56, a, c, -.60, -.44, .006)
                    b.box("PIT LAMP", "lamp", x - .52, x + .52, c, c - s * .006, -.585, -.455, .002)
            b.box("GRATE", "galv", -L + .05, self.x1 - .1, -wb + .10, wb - .10, -D, -D + .012, .001)
            if b.close:
                m = min(110, int((self.x1 + L) / .11))
                for i in range(m):
                    x = -L + .1 + i * (self.x1 + L - .25) / m
                    b.box("GRATE BAR", "dark", x, x + .028, -wb + .13, wb - .13, -D + .0121, -D + .0126, 0)
            for i, x in enumerate((-L + .7, 0.0)):
                b.box("SOCKET BOX", "grey", x - .11, x + .11, wb - .001, wb - .06, -.92, -.76, .006)
                b.rod("SOCKET", "yellow" if i else "red", (x - .05, wb - .06, -.84), (x - .05, wb - .085, -.84), .030)
                b.rod("AIR TAP", "zinc", (x + .05, wb - .06, -.84), (x + .05, wb - .10, -.84), .012)
            b.rod("AIR PIPE", "zinc", (-L + .05, wb - .025, -.70), (self.x1 - .1, wb - .025, -.70), .013)

    def _edge(self, b, L, w):
        """A steel angle round the opening and, along it, the raised edge that keeps wheels out."""
        t = .012
        for s in (1, -1):
            if b.near:
                o = [(0, 0), (-.0, -.10), (t, -.10), (t, -t), (.09, -t), (.09, 0)]
                F = np.array([[0., 0, 1], [s, 0, 0], [0, 1, 0]])
                b.plate("EDGE ANGLE", "galv", [(w + p, z + .002) for p, z in o], F, -L, L, .001)
                b.box("WHEEL EDGE", "yellow", -L, self.x1 + .2, s * (w + .02), s * (w + .055), .002, .062, .010)
                for i in range(int(self.L / (.5 if b.close else 1.6))):
                    x = -L + .1 + i * (.5 if b.close else 1.6)
                    if x + .22 < self.x1:
                        b.box("EDGE BLACK", "black", x, x + .22, s * (w + .0192), s * (w + .0558), .010, .0626, .0)
                b.box("COVER RAIL", "steel_worn", -L, L, s * (w - .002), s * (w - .035), -.055, -.046, .001)
            else:
                b.box("WHEEL EDGE", "yellow", -L, self.x1, s * w, s * (w + .055), 0, .062)
            b.box("EDGE ANGLE", "galv", s * L, s * (L + .09), -w - .09, w + .09, -.012, .002, .001)

    def _steps(self, b, L, w, D, wb):
        n, rise = self.steps, D / (self.steps + 1)
        for i in range(n):
            z, x = -D + (i + 1) * rise, self.x1 + i * self.go
            ww = min(w, wb) - .01
            b.box("STEP", "galv", x, x + self.go + .02, -ww, ww, z - .035, z, .003)
            if b.near:
                b.box("STEP NOSE", "yellow", x - .001, x + .03, -ww + .01, ww - .01, z, z + .0012, 0)
        for s in (1, -1):
            if b.near:
                y = s * (min(w, wb) - .012)
                b.plate("STAIR SIDE", "galv", [(self.x1 - .05, -D), (self.x1 + .15, -D), (L, -rise * 1.2), (L, -rise * .3), (L - .12, -rise * .3)], K.SIDE, y - .004, y + .004, .001)
        for s in (1, -1) if b.light else ():
            b.box("HANDRAIL", "yellow", self.x1 + .4, L + .05, s * (w + .11), s * (w + .15), 1.03, 1.07)
            for x in (L + .05, self.x1 + .4):
                b.box("HANDRAIL", "yellow", x - .02, x + .02, s * (w + .11), s * (w + .15), 0, 1.03)
        if b.near:                                                                     # a rail round the head of the steps
            for s in (1, -1):
                P = K.rounded_line([(L + .05, s * (w + .13), 0), (L + .05, s * (w + .13), 1.05), (self.x1 + .4, s * (w + .13), 1.05), (self.x1 + .4, s * (w + .13), 0)], .08)
                b.tube("HANDRAIL", "yellow", P, .019)
                b.tube("HANDRAIL", "yellow", [(L + .05, s * (w + .13), .55), (self.x1 + .4, s * (w + .13), .55)], .015)
                for x in (L + .05, self.x1 + .4):
                    b.box("RAIL FOOT", "yellow", x - .05, x + .05, s * (w + .13) - .05, s * (w + .13) + .05, .002, .012, .002)

    def _jack(self, b, w):
        """A frame on four rollers that hang on the rails, with one ram (car) or two (truck)."""
        zr = self.rail
        rams = (.24, -.24) if self.big else (0.0,)
        r = .062 if self.big else .042
        for s in (1, -1):                                                                                                  # the rails
            b.box("JACK RAIL", "steel_worn", -self.L / 2 + .1, self.x1 - .15, s * w, s * (w - .055), zr - .012, zr, .002)
            if b.near:
                b.box("JACK RAIL", "steel_worn", -self.L / 2 + .1, self.x1 - .15, s * (w - .001), s * (w - .010), zr - .10, zr - .012, .001)
        with b.on("jack"):
            for x in (-.22, .22):
                b.box("JACK BEAM", "paint", x - .045, x + .045, -w + .05, w - .05, zr - .10, zr + .01, .006)
            for s in (1, -1):
                b.box("JACK SIDE", "paint", -.27, .27, s * (w - .062), s * (w - .085), zr - .10, zr + .045, .004)
                if b.near:
                    for x in (-.20, .20):
                        b.wheel("JACK ROLLER", (x, s * (w - .035), zr + .034), .034, .032, mat="steel_worn")
            for y in rams:
                b.box("RAM HEAD", "paint", -.20, .20, y - r - .03, y + r + .03, zr - .105, zr + .015, .008)
                b.rod("CYLINDER", "dark", (0, y, zr - .72), (0, y, zr + .03), r + .012)
                if b.near:
                    b.rod("GLAND", "zinc", (0, y, zr + .03), (0, y, zr + .048), r + .006)
            if b.near:
                y = rams[0]
                b.box("PUMP", "dark", .10, .26, y - .10, y + .06, zr - .40, zr - .12, .012)
                b.rod("PUMP LEVER", "zinc", (.18, y - .02, zr - .34), (.52, y - .02, zr - .22), .012)
                b.rod("LEVER GRIP", "black", (.42, y - .02, zr - .255), (.56, y - .02, zr - .206), .017)
                b.tube("OIL HOSE", "hose", [(.18, y - .06, zr - .39), (.12, y - .08, zr - .50), (.03, y - .04, zr - .55), (0, y - r - .01, zr - .52)], .008, spline=4)
        with b.on("ram"):
            lo = self.low
            for y in rams:
                b.rod("RAM", "chrome", (0, y, zr - .60), (0, y, lo - .05), r * .74)
                b.rod("SADDLE", "steel_worn", (0, y, lo - .05), (0, y, lo - .004), r * 1.05)
                if b.close:
                    for k in (-1, 0, 1):
                        b.box("SADDLE RIB", "steel_worn", k * r * .5 - .006, k * r * .5 + .006, y - r * .8, y + r * .8, lo - .005, lo, .001)
            if self.big:
                b.box("AXLE BEAM", "yellow", -.05, .05, -.40, .40, lo - .09, lo - .05, .006)

    def _cover(self, b, L, w):
        """Slats on the edge's rail: ``covered`` of the pit's length, from the far end; what is not laid out is rolled up there."""
        run = self.x1 + L - .2
        c = max(0.0, min(1.0, self.sp.get("covered", .35)))
        x1 = -L + .10 + c * run
        if self.sp["cover"] == "roll":
            p = .05 if b.close and c * run / .05 < 150 else .10 if b.near else c * run + .01
            n = max(1, int(c * run / p))
            ends = []
            for i in range(n):
                x = -L + .10 + i * p
                q = K.Bench(b.level)
                q.box("COVER SLAT", "alu", x + .002, x + p - .002, -w + .006, w - .006, -.045, -.018, 0)
                ends += q.parts
            b.add(K.join(ends, "COVER SLAT"))
            b.box("COVER EDGE", "yellow", x1, x1 + .06, -w + .006, w - .006, -.045, -.008, .004)
            r = math.sqrt((1 - c) * run * .028 / math.pi + .05 ** 2)                        # the rest lies on the roller at the end
            r = min(r, .19)
            b.rod("COVER ROLL", "alu", (-L - .22, -w + .01, r + .02), (-L - .22, w - .01, r + .02), r, 20 if b.close else 12, .001)
            if b.near:
                for s in (1, -1):
                    b.plate("ROLL BRACKET", "dark", [(-L - .34, 0), (-L - .10, 0), (-L - .17, .30), (-L - .27, .30)], K.SIDE, s * (w + .02), s * (w + .03), .002)
        else:                                                                               # single grates laid in
            m = max(1, int(c * run / .50)) if c > .02 else 0
            for i in range(m):
                x = -L + .10 + i * .50
                b.box("COVER PLATE", "alu", x + .003, x + .497, -w + .006, w - .006, -.045, -.004, .004)
                b.tread(x + .03, x + .47, -w + .04, w - .04, -.004, .12)

    def takes(self):
        y = 1.05 if self.big else .78
        t = {"how": "stand", "load": self.load, "width": None, "length": None, "height": None, "low": self.low, "high": self.high,
             "stand": [{"y": s * y, "width": .6 if self.big else .4, "x0": -self.L / 2, "x1": self.L / 2} for s in (1, -1)],
             "clear": 2 * self.w + .11, "way": {"heading": 0.0, "enter": ("backward", "forward"), "sill": 0.0, "width": None}}
        if self.sp["jack"] == "jack":
            t["jack"] = {"x": self.jx, "from": -self.L / 2 + .7, "to": self.x1 - .5}
        return t


KIND = Kind("pit", "Pit", "lift", SIZES, Pit, "truck",
            (Choice("jack", "Jack in the pit", (("jack", "Yes, it runs along it"), ("none", "No"))), Choice("cover", "Cover", (("roll", "a roller of slats"), ("plates", "loose plates"), ("none", "none")))),
            (Number("length", "Length", None, 4.0, 30.0), Number("jack_x", "Jack stands at", 0.0, -14.0, 14.0), Number("covered", "Covered", .35, 0.0, 1.0, "of its length")), (), "RAL 5010")
