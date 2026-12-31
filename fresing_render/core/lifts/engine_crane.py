"""Engine hoist: two legs on castors, a mast, an arm that pulls out in four holes, a ram, a chain with its hook. ``height`` = the hook."""
from __future__ import annotations

import math

import numpy as np

from . import Kind, Lift, Number
from . import _kit as K


def _size(label, load, long, wide, tall, reach, low, high):
    return {"label": label, "load": load, "long": long, "wide": wide, "tall": tall, "reach": reach, "low": low, "high": high}


SIZES = {"1": _size("1 t", 1000, 1.52, 1.05, 1.45, 1.17, .35, 2.00), "2": _size("2 t", 2000, 1.65, 1.10, 1.52, 1.25, .35, 2.15)}
HANG = .32                                                                                # from the arm's end to the inside of the hook


class EngineCrane(Lift):
    def setup(self):
        n = self.n
        self.low, self.high = n["low"], n["high"]
        self.R = float(self.sp.get("reach") or n["reach"])
        self.xm, self.zm = -n["long"] / 2 + .22, n["tall"] - .06
        far = [(z + HANG - self.zm) / self.R for z in (self.low, self.high)]
        self.low += max(0.0, (-.93 - far[0]) * self.R)
        self.high -= max(0.0, (far[1] - .93) * self.R)

    def nodes(self, h):
        a = math.asin((h + HANG - self.zm) / self.R)
        M = K.at(self.xm, 0, self.zm, K.ry(a))
        tip = K.on(M, (self.R, 0, 0))
        out = {"arm": M, "hook": K.at(*tip)}
        out.update(K.between("ram", (self.xm + .085, 0, self.zm - .98), K.on(M, (.37, 0, -.045))))
        return out

    def lines(self, h):
        tip = self.nodes(h)["hook"][:3, 3]
        return [K.Line("HOOK CHAIN", "chain", .009, np.array([tip - [0, 0, .015 + (HANG - .11) * k / 3] for k in range(4)]))]

    def shapes(self, b):
        n = self.n
        L, W = n["long"], n["wide"] / 2
        x0, x1, z = -L / 2, L / 2, .13
        b.box("BASE", "paint", x0 + .06, x0 + .14, -W + .02, W - .02, z, z + .07, .005)
        for s in (1, -1):
            y0, y1 = W - .10, W - .22
            u = K.at(x0 + .12, s * y0, 0, K.rz(-s * math.atan2(y0 - y1, L - .12)))
            ln = math.hypot(L - .12, y0 - y1)
            b.turned(u, lambda: (b.box("LEG", "paint", 0, ln, -.030, .030, z + .004, z + .062, .005), b.castor(ln - .05, 0, .045, .026, z + .004), None))
            b.castor(x0 + .10, s * (W - .05), .050, .030, z)
            if b.near:
                b.plate("BASE PLATE", "paint", [(x0 + .06, s * (W - .19)), (x0 + .30, s * (W - .17)), (x0 + .30, s * (W - .05)), (x0 + .06, s * (W - .02))][::s], K.TOP, z + .070, z + .078, .001)
                b.rod("LEG PIN", "zinc", (x0 + .24, s * (W - .115), z - .01), (x0 + .24, s * (W - .115), z + .10), .009)
                a, c = np.array([self.xm - .02, s * .04, self.zm - .20]), np.array([x0 + .08, s * (W - .13), z + .07])          # stays
                b.rod("STAY", "paint", a, c, .012)
        for s in (1, -1):
            b.box("MAST", "paint", self.xm - .04, self.xm + .04, s * .042, s * .050, z + .06, self.zm + .06, .001)
        b.box("MAST", "paint", self.xm - .045, self.xm - .037, -.050, .050, z + .06, self.zm - .10, .001)
        b.box("RAM FOOT", "dark", self.xm + .03, self.xm + .12, -.040, .040, self.zm - 1.01, self.zm - .95, .004)
        if b.near:
            b.rod("ARM PIN", "zinc", (self.xm, -.065, self.zm), (self.xm, .065, self.zm), .013)
            b.tube("PUSH HANDLE", "paint", K.rounded_line([(self.xm - .04, .05, .95), (self.xm - .16, .16, .98), (self.xm - .16, -.16, .98), (self.xm - .04, -.05, .95)], .05), .011)
            b.words(n["label"].replace(" ", ""), (self.xm + .0, -.0505, self.zm - .30), (1, 0, 0), (0, 0, 1), .05)
        with b.on("arm"):
            out = self.R - .30
            b.box("ARM", "paint", -.05, .78, -.034, .034, -.034, .034, .005)
            b.box("ARM END", "steel_worn", out - .10, self.R + .03, -.026, .026, -.026, .026, .003)
            if b.near:
                b.rod("REACH PIN", "zinc", (.72, -.055, 0), (.72, .055, 0), .009)
                b.box("RAM EYE", "paint", .33, .41, -.030, .030, -.075, -.030, .003)
                for k in range(4):
                    x = .80 + k * .085
                    if x < self.R - .02:
                        b.rod("REACH HOLE", "black", (x, -.0265, 0), (x, .0265, 0), .008, 8)
        b.cylinder("ram", self.shortest("ram"), .036, paint="dark")
        with b.on("hook"):
            z = -HANG + .008
            t = np.linspace(math.radians(118), math.radians(395), 13 if b.close else 8)
            P = [(.0, 0, -.115 - 0), (.002, 0, -HANG + .062)] + [(.034 * math.cos(-u + math.pi / 2 + math.radians(118)), 0, z + .030 + .034 * math.sin(-u + math.pi / 2 + math.radians(118))) for u in t]
            b.tube("HOOK", "steel_worn", P, .011)
            if b.near:
                b.rod("HOOK EYE", "steel_worn", (0, -.010, -.115), (0, .010, -.115), .022)

    def takes(self):
        return {"how": "point", "load": self.load, "low": self.low, "high": self.high, "at": (self.xm + self.R, 0.0), "hang": True}


KIND = Kind("engine_crane", "Engine hoist", "beside", SIZES, EngineCrane, "1", (), (Number("reach", "Arm pulled out", None, .90, 1.45),), (), "RAL 3020")
