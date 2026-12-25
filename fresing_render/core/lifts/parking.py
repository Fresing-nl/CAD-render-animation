"""Parking lifts: platforms on two posts, for two cars over each other or for three. ``height`` = the drive-on height of the top platform; in the one for three the
middle platform goes half as high."""
from __future__ import annotations

import math

import numpy as np

from . import Choice, Kind, Lift
from . import _kit as K


def _size(label, load, cars, high, long, wide):
    return {"label": label, "load": load * (cars - 1), "each": load, "cars": cars, "high": high, "long": long, "wide": wide}


SIZES = {
    "2x2.0": _size("two cars, 2 t each", 2000, 2, 1.80, 4.10, 2.30), "2x2.6": _size("two cars, 2.6 t each", 2600, 2, 2.10, 4.30, 2.50),
    "3x2.0": _size("three cars, 2 t each", 2000, 3, 3.60, 4.30, 2.40), "3x2.6": _size("three cars, 2.6 t each", 2600, 3, 4.00, 4.50, 2.60),
}
TD = .10


class Parking(Lift):
    def setup(self):
        n = self.n
        self.three = n["cars"] == 3
        self.low, self.high = (.24 if self.three else .12), n["high"]
        self.p = .075 if not self.three else .09                                           # half a post
        self.xp = -.35                                                                     # the posts stand a little behind the middle
        self.yp = n["wide"] / 2 + .05 + self.p
        self.H = n["high"] + (.42 if not self.three else .42)
        self.up = 1.05 if not self.three else 1.30                                         # the upright that hangs in the post
        self.H = max(self.H, n["high"] - TD + self.up + .12) if not self.three else self.H + .5

    def levels(self, h):
        """The drive-on height of every platform."""
        return {"top": h, **({"mid": .12 + (h - self.low) * .5} if self.three else {})}

    def nodes(self, h):
        out = {k: K.at(0, 0, z) for k, z in self.levels(h).items()}
        d = h - self.low
        for s, sy in (("l", 1), ("r", -1)):
            out["ram_" + s] = K.at(self.xp, sy * self.yp, d / 2)
            out["catch_" + s] = K.at(self.xp - self.p - .012, sy * self.yp, .62, K.ry(.3 * K.smooth_saw(d, .10)))
        return out

    @property
    def rod_top(self):
        return (self.high - self.low) / 2 + .34

    def lines(self, h):
        d, r, out = h - self.low, .035, []
        for s, sy in (("l", 1), ("r", -1)):
            y, zc, x = sy * self.yp, self.rod_top + d / 2, self.xp + .012
            P = np.concatenate([[[x + r, y, .26 + d]], K._arc((x, y, zc), (1, 0, 0), (0, 0, 1), r, 0, math.pi, 9), [[x - r, y, .10]]])
            out.append(K.Line("CHAIN " + s, "chain", .010, P))
        return out

    def shapes(self, b):
        p, H, W = self.p, self.H, self.yp
        t = .008
        for s, sy in (("l", 1), ("r", -1)):
            b.turned(K.at(self.xp, sy * W, 0, np.diag([1., sy, 1])), lambda: self._post(b, p, H, t))
            with b.on("ram_" + s):
                b.rod("RAM", "chrome", (.012, 0, .20), (.012, 0, self.rod_top - .03), .016)
                if b.near:
                    b.rod("CHAIN WHEEL", "steel_worn", (.012, -.014, self.rod_top), (.012, .014, self.rod_top), .028)
            if b.near:
                with b.on("catch_" + s):
                    b.box("SAFETY CATCH", "red", -.022, .012, -.016, .016, -.05, .05, .003)
        for k in self.levels(self.low):
            with b.on(k):
                self._platform(b, k)
        # the shaft that keeps both sides level, the pump, the switch with its key
        x = self.xp - p - .05
        if b.near:
            b.box("SYNC COVER", "zinc", x - .035, x + .035, -W, W, H - .10, H - .03, .004)
        else:
            b.box("SYNC COVER", "zinc", x - .03, x + .03, -W, W, H - .10, H - .03)
        b.box("OIL UNIT", "dark", self.xp - .14, self.xp + .14, W + p + .01, W + p + .20, 1.0, 1.42, .015)
        if b.near:
            b.rod("MOTOR", "grey", (self.xp, W + p + .10, 1.42), (self.xp, W + p + .10, 1.66), .062)
            x = self.n["long"] / 2 * -1 - .25
            b.box("KEY POST", "light_grey", x - .04, x + .04, W + .05, W + .13, .02, 1.20, .006)
            b.box("KEY SWITCH", "dark", x - .07, x + .07, W + .02, W + .05, 1.0, 1.24, .006)
            b.rod("SWITCH", "red", (x, W + .02, 1.18), (x, W, 1.18), .022)
            b.rod("KEY", "zinc", (x, W + .02, 1.08), (x, W + .005, 1.08), .014)
            b.box("POST FOOT", "light_grey", x - .08, x + .08, W + .01, W + .17, 0, .02, .003)

    def _post(self, b, p, H, t):
        o = [(-p, -p), (-p, p), (p, p), (p, -p), (p * .45, -p), (p * .45, -p + t), (p - t, -p + t), (p - t, p - t), (-p + t, p - t), (-p + t, -p + t), (-p * .45, -p + t), (-p * .45, -p)]
        if b.light:
            b.box("POST", "paint", -p, p, -p, p, .01, H)
        else:
            b.plate("POST", "paint", o, K.TOP, .014, H, 0)
            b.box("POST CAP", "dark", -p - .004, p + .004, -p - .004, p + .004, H - .001, H + .012, .004)
            for s in (1, -1):
                b.plate("GUSSET", "paint", [(s * p, .014), (s * (p + .16), .014), (s * p, .34)], K.SIDE, -.006, .006, .001)
            b.box("CATCH BAR", "zinc", -p - .010, -p - .001, -.016, .016, .20, H - .3, .001)
        b.box("BASE PLATE", "paint", -p - .20, p + .20, -p - .015, p + .12, 0, .014, .003)
        b.bolts([(s * (p + .15), y, .014) for s in (1, -1) for y in (-p + .03, p + .07)], "z", .010, .013)
        b.rod("CYLINDER", "dark", (.012, 0, .02), (.012, 0, self.rod_top - .06), .028)
        if b.close:
            z = .35
            while z < H - .4:
                b.box("CATCH TOOTH", "black", -p - .0106, -p - .0098, -.012, .012, z, z + .028, 0)
                z += .10

    def _platform(self, b, k):
        n = self.n
        L, W = n["long"] / 2, n["wide"] / 2
        yp, xp, p = self.yp, self.xp, self.p
        zc = -TD
        for s in (1, -1):
            b.box("SIDE BEAM", "paint", -L, L, s * W, s * (W - .055), zc, .085, .005)
        # sheets with raised waves: two lanes for the wheels, a lower middle
        if b.near:
            m = int(2 * W / .115)
            pts = []
            y0, y1 = -W + .055, W - .055
            for i in range(m + 1):
                y = y0 + (y1 - y0) * i / m
                up = 0.0 if i % 2 else -.022
                q = (y1 - y0) / m * .28
                pts += [(max(y0, y - q), up), (min(y1, y + q), up)]
            o = [*pts, *[(y, z - .004) for y, z in reversed(pts)]]
            b.plate("PLATFORM SHEET", "galv", o, K.FRONT, -L + .02, L - .30, 0)
            for x in np.arange(-L + .4, L - .2, .8):
                b.box("PLATFORM TIE", "paint", x - .02, x + .02, -W + .055, W - .055, zc + .005, -.030, 0)
        else:
            b.box("PLATFORM SHEET", "galv", -L, L - .3, -W + .055, W - .055, -.03, 0)
        b.box("WHEEL STOP", "galv", L - .30, L - .24, -W + .06, W - .06, -.03, .09, .004)
        b.box("END PLATE", "galv", L - .24, L, -W + .06, W - .06, -.03, 0, .003)
        b.plate("RAMP", "galv", [(-L + .02, 0), (-L + .02, -.03), (-L - .38, zc - .005 if k != "top" or not self.three else -.06), (-L - .38, zc + .008 if k != "top" or not self.three else -.05)], K.SIDE, -W + .06, W - .06, 0)
        for s in (1, -1):                                                                  # what hangs in the posts
            up = self.up if k == "top" else .50
            b.box("CARRIAGE", "dark", xp - p + .014, xp + p - .014, s * (yp - p * .55), s * (yp - p - .02), zc + .02, up, .004)
            b.box("CARRIAGE FOOT", "paint", xp - .19, xp + .19, s * (yp - p - .018), s * (W - .001), zc, .13, .005)
            if b.near:
                b.box("CHAIN EYE", "zinc", xp + .025, xp + .068, s * yp - .014, s * yp + .014, .0, .05, .002) if k == "top" else None
                b.box("PLATFORM EDGE", "yellow", -L + .02, L - .02, s * (W - .001), s * (W - .054), .085, .0865, 0)

    def takes(self):
        n = self.n
        L = n["long"] / 2
        return {"how": "park", "load": n["each"], "width": n["wide"] - .25, "length": n["long"] + .9, "height": None, "low": self.low, "high": self.high,
                "places": [{"on": k, "z": z, "x0": -L, "x1": L - .30, "width": n["wide"] - .13} for k, z in [("floor", 0.0), *self.levels(self.high).items()]],
                "under": self.high - TD if not self.three else self.high / 2 - TD, "way": {"heading": 0.0, "enter": ("forward", "backward"), "width": n["wide"], "sill": self.low, "ramp": .4}}


KIND = Kind("parking", "Parking lift", "lift", SIZES, Parking, "2x2.0", (), (), (), "RAL 7016")
