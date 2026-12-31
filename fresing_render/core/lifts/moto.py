"""Scissor tables for motorcycles and for quads: a foot pump or a motor, a wheel vice, a ramp that hangs down behind and a plate under the rear wheel."""
from __future__ import annotations

import math

from . import Choice, Kind, Lift
from . import _kit as K


def _size(label, load, high, low, long, wide, leg):
    return {"label": label, "load": load, "high": high, "low": low, "long": long, "wide": wide, "leg": leg}


SIZES = {
    "moto": _size("motorcycle, 450 kg", 450, .80, .170, 2.20, .68, 1.06), "wide": _size("heavy motorcycle, 600 kg", 600, .90, .180, 2.25, .80, 1.14),
    "quad": _size("quad, 680 kg", 680, .79, .190, 2.10, 1.20, 1.06),
}


class Moto(Lift):
    def setup(self):
        n = self.n
        self.low, self.high = n["low"], n["high"]
        self.xl = -n["leg"] / 2 + .05
        self.zp = .050
        self.ramp = .62

    def angle(self, h):
        up = h - .055 - self.zp
        return up, math.asin(min(.98, up / self.n["leg"]))

    def nodes(self, h):
        up, a = self.angle(h)
        lg = self.n["leg"]
        legs, _ = K.scissor("s", self.xl, self.zp, lg, a, 1)
        out = {**legs, "top": K.at(0, 0, h), "roll": K.at(self.xl + lg * math.cos(a), 0, self.zp)}
        out.update(K.between("cyl", (self.xl + lg * .30, 0, self.zp - .01), K.on(legs["s1a"], (lg * .74, 0, 0))))
        g = min(1.0, (h - self.low) / .25)
        down = -math.asin((self.low - .010) / self.ramp)
        hang = -math.asin(min(.93, (h - .010) / self.ramp))                                      # it hangs down as far as the floor lets it
        out["ramp"] = K.at(-self.n["long"] / 2, 0, h - .004, K.rz(math.pi) @ K.ry(down + g * (hang - down)))
        return out

    def lines(self, h):
        up, a = self.angle(h)
        lg = self.n["leg"]
        legs, _ = K.scissor("s", self.xl, self.zp, lg, a, 1)
        return [K.Line("OIL HOSE", "hose", .007, K.sag((self.xl - .03, .10, self.zp), K.on(legs["s1a"], (lg * .42, .10, 0)), lg * .42 + .034, 7))]

    def shapes(self, b):
        n, lg, w = self.n, self.n["leg"], self.n["wide"] / 2
        s0 = min(w, .34)
        x0, x1 = self.xl - .10, self.xl + lg + .14
        for s in (1, -1):
            b.box("BASE RAIL", "paint", x0, x1, s * (s0 - .015), s * (s0 - .075), .004, .034, .003)
            if b.near:
                b.box("BASE GUIDE", "paint", self.xl + lg * .5, x1, s * (s0 - .006), s * (s0 - .016), .03, .085, .001)
                for x in (x0 + .06, x1 - .06):
                    b.rod("LEVEL FOOT", "rubber", (x, s * (s0 - .045), 0), (x, s * (s0 - .045), .008), .026)
        for x in (x0, x1 - .06, self.xl + lg * .30 - .03):
            b.box("BASE TIE", "paint", x, x + .06, -s0 + .05, s0 - .05, .005, .030, .003)
        b.scissor("s", lg, s0 - .03, .045, .014, 1, "paint")
        b.cylinder("cyl", self.shortest("cyl"), .034, paint="dark")
        if b.near:
            with b.on("roll"):
                for s in (1, -1):
                    b.rod("ROLLER", "steel_worn", (0, s * (s0 - .022), 0), (0, s * (s0 - .008), 0), .022)
        with b.on("top"):
            self._table(b, n["long"], w, s0)
        with b.on("ramp"):
            R = self.ramp
            b.plate("RAMP", "paint", [(0, -.001), (0, -.016), (R, -.006), (R, -.001)], K.SIDE, -min(w, .30), min(w, .30), .0005)
            if b.near:
                for i in range(5):
                    b.box("RAMP GRIP", "paint", .1 + i * .11, .108 + i * .11, -min(w, .30) + .03, min(w, .30) - .03, -.002, .003, .001)
        self._pump(b, x0)

    def _table(self, b, L, w, s0):
        t = .005
        if b.light:
            b.box("TABLE", "paint", -L / 2, L / 2, -w, w, -.05, 0)
        else:
            o = [(-w, -.05), (-w + t, -.05), (-w + t, -t), (w - t, -t), (w - t, -.05), (w, -.05), (w, 0), (-w, 0)]
            b.plate("TABLE", "paint", o, K.FRONT, -L / 2, L / 2, .0015)
            b.box("TABLE END", "paint", L / 2 - .006, L / 2, -w + t, w - t, -.05, -t, .001)
            for x in (-.6, 0, .6):
                b.box("TABLE RIB", "paint", x - .02, x + .02, -w + t, w - t, -.03, -t, 0)
            b.tread(-L / 2 + .06, L / 2 - .42, -w + .05, w - .05, 0, .075)
            b.box("DROP PLATE", "steel_worn", -L / 2 + .10, -L / 2 + .60, -.13, .13, -.001, .0025, .001)     # lifted out to take the rear wheel off
        if self.n["wide"] < 1.0:                                                                 # the wheel vice, its two cheeks and the screw
            x = L / 2 - .34
            for s in (1, -1):
                b.plate("VICE CHEEK", "dark", K.rounded([(x - .12, 0), (x + .22, 0), (x + .22, .16), (x + .08, .34), (x - .12, .16)], [.01, .01, .04, .04, .04], 3 if b.close else 1),
                        K.SIDE, s * .072, s * .080, .001)
                if b.near:
                    b.box("VICE RUBBER", "rubber", x - .09, x + .19, s * .062, s * .072, .06, .15, .002)
            b.box("WHEEL STOP", "dark", x + .22, x + .23, -.10, .10, 0, .26, .002)
            if b.near:
                b.thread("VICE SCREW", "zinc", (x + .05, .08, .10), (x + .05, w - .06, .10), .010, .006)
                b.box("VICE BLOCK", "dark", x + .02, x + .08, w - .10, w - .075, 0, .13, .003)
                b.rod("VICE HANDLE", "zinc", (x + .05, w - .06, .03), (x + .05, w - .06, .17), .006)
        else:                                                                                     # a quad's four wheels stand between edges, straps hold it
            for s in (1, -1):
                b.box("TABLE EDGE", "yellow", -L / 2 + .05, L / 2 - .05, s * (w - .002), s * (w - .03), 0, .035, .003)
            b.box("WHEEL STOP", "yellow", L / 2 - .04, L / 2 - .01, -w + .05, w - .05, 0, .10, .004)
        if b.near:
            for sx in (-.25, .33):
                for s in (1, -1):
                    b.tube("STRAP EYE", "zinc", [(sx * L - .035, s * (w + .001), -.022), (sx * L - .03, s * (w + .035), -.022), (sx * L + .03, s * (w + .035), -.022), (sx * L + .035, s * (w + .001), -.022)], .005, spline=2)

    def _pump(self, b, x0):
        y = -(min(self.n["wide"] / 2, .34)) - .16
        x = .15
        b.box("PUMP FOOT", "paint", x - .16, x + .16, y - .07, y + .13, .004, .012, .002)
        if self.sp["drive"] == "foot":
            b.rod("PUMP", "dark", (x - .13, y, .060), (x + .10, y, .060), .038)
            if b.near:
                b.box("PUMP HEAD", "zinc", x + .08, x + .15, y - .04, y + .04, .02, .11, .006)
                b.box("PEDAL ARM", "paint", x + .11, x + .33, y - .012, y + .012, .10, .125, .003)
                b.box("PEDAL", "rubber", x + .29, x + .39, y - .045, y + .045, .118, .135, .005)
                b.box("PEDAL ARM", "paint", x - .30, x - .10, y - .010, y + .010, .10, .12, .003)
                b.box("PEDAL", "red", x - .36, x - .28, y - .035, y + .035, .112, .127, .005)
        else:
            b.box("OIL TANK", "dark", x - .15, x + .06, y - .07, y + .07, .012, .20, .012)
            b.rod("MOTOR", "grey", (x - .04, y, .20), (x - .04, y, .42), .062)
            if b.near:
                b.box("SWITCH BOX", "light_grey", x + .06, x + .15, y - .05, y + .05, .10, .26, .008)
                b.rod("SWITCH", "red", (x + .15, y, .21), (x + .164, y, .21), .014)
        if b.near:
            b.tube("OIL HOSE", "hose", [(x - .08, y + .03, .03), (x - .12, y + .10, .02), (x - .22, y + .22, .016), (self.xl - .10, .08, .012), (self.xl - .03, .10, self.zp)], .007, spline=4)
            b.words(f"{self.load}", (self.xl + self.n["leg"] * .5, -min(self.n["wide"] / 2, .34) + .0145, .0195), (1, 0, 0), (0, 0, 1), .020)

    def takes(self):
        n = self.n
        w = n["wide"] < 1.0
        return {"how": "tracks", "load": self.load, "width": None, "length": n["long"] + .35, "height": None, "low": self.low, "high": self.high,
                "tracks": [{"y": 0.0, "width": n["wide"] - (.45 if w else .06), "x0": -n["long"] / 2 + .05, "x1": n["long"] / 2 - (.30 if w else .10)}],
                "way": {"heading": 0.0, "enter": ("forward",), "width": None, "sill": self.low, "ramp": self.ramp, "slope": math.degrees(math.asin((self.low - .01) / self.ramp))}}


KIND = Kind("moto", "Motorcycle and quad lift", "lift", SIZES, Moto, "moto", (Choice("drive", "Lifts by", (("foot", "a foot pump"), ("motor", "a motor"))),), (), (), "RAL 3020")
