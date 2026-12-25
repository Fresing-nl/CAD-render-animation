"""Trolley jack: a low car jack, a workshop one, a long one for vans. Four wheels, an arm on a short cylinder, a level saddle (a parallel rod), a long lever."""
from __future__ import annotations

import math

from . import Kind, Lift, Number
from . import _kit as K


def _size(label, load, long, wide, low, high, arm):
    return {"label": label, "load": load, "long": long, "wide": wide, "low": low, "high": high, "arm": arm}


SIZES = {"3low": _size("3 t, low", 3000, .73, .36, .080, .510, .43), "3": _size("3 t", 3000, .72, .34, .135, .520, .42),
         "3long": _size("3 t, long", 3000, 1.39, .37, .140, .620, .62)}


class TrolleyJack(Lift):
    def setup(self):
        n = self.n
        self.low, self.high = n["low"], n["high"]
        self.pz, self.sad = .105, .035
        self.x0 = n["long"] / 2 - n["arm"] - .03                                          # the arm's pin
        lo, hi = (self.low - self.sad - self.pz) / n["arm"], (self.high - self.sad - self.pz) / n["arm"]
        if hi > .99:
            raise ValueError("arm too short")
        self.lo, self.hi = math.asin(lo), math.asin(hi)

    def a(self, h):
        return math.asin((h - self.sad - self.pz) / self.n["arm"])

    def nodes(self, h):
        a, R = self.a(h), self.n["arm"]
        top = (self.x0 + R * math.cos(a), 0, self.pz + R * math.sin(a))
        out = {"arm": K.at(self.x0, 0, self.pz, K.ry(a)), "saddle": K.at(*top), "lever": K.at(-self.n["long"] / 2 + .13, 0, .12, K.rz(math.pi) @ K.ry(math.radians(self.sp["lever"])))}
        out.update(K.between("rod", (self.x0, 0, self.pz + .035), (top[0], 0, top[2] + .035)))
        return out

    def shapes(self, b):
        n = self.n
        L, W, R = n["long"], n["wide"] / 2, n["arm"]
        w = .085                                                                            # the side plates stand this far out
        for s in (1, -1):
            o = [(-L / 2 + .02, .050), (L / 2 - .12, .030), (L / 2 - .02, .030), (L / 2 - .02, .062), (L / 2 - .14, .072), (self.x0 + .09, .118), (self.x0 - .05, .140), (-L / 2 + .06, .125), (-L / 2 + .02, .10)]
            b.plate("SIDE PLATE", "paint", o, K.SIDE, s * w, s * (w + .006), .001)
            b.wheel("FRONT WHEEL", (L / 2 - .045, s * (W - .05), .036), .036, .055, mat="steel_worn")
            b.castor(-L / 2 + .06, s * (W - .035), .034, .026, .095, "steel_worn")
            if b.near:
                b.box("CASTOR ARM", "paint", -L / 2 + .02, -L / 2 + .11, s * w, s * (W - .01), .095, .102, .002)
        b.rod("FRONT AXLE", "zinc", (L / 2 - .045, -W + .02, .036), (L / 2 - .045, W - .02, .036), .010)
        b.box("PUMP BLOCK", "dark", -L / 2 + .05, -L / 2 + .17, -.055, .055, .055, .135, .008)
        b.rod("CYLINDER", "dark", (-L / 2 + .17, 0, .094), (min(self.x0 - .04, -L / 2 + .36), 0, .094), .032)
        if b.near:
            b.rod("ROD", "chrome", (min(self.x0 - .04, -L / 2 + .36), 0, .094), (self.x0 - .005, 0, .094), .015)
            b.rod("ARM PIN", "zinc", (self.x0, -w - .012, self.pz), (self.x0, w + .012, self.pz), .013)
            b.box("LEVER SOCKET", "paint", -L / 2 + .10, -L / 2 + .16, -.028, .028, .10, .155, .005)
            b.box("FRONT TIE", "paint", L / 2 - .10, L / 2 - .075, -w, w, .034, .050, .002)
            b.box("NAME PLATE", "label", -L / 2 + .16, -L / 2 + .24, -w - .0065, -w - .006, .085, .112, 0)
        with b.on("arm"):
            for s in (1, -1):
                b.plate("ARM", "paint", [(-.045, -.028), (R * .5, -.030), (R + .018, -.018), (R + .018, .018), (R * .55, .030), (-.03, .045)], K.SIDE, s * .060, s * .066, .001)
            if b.near:
                b.box("ARM WEB", "paint", .08, R * .80, -.060, .060, .008, .014, .001)
                b.rod("ARM TIE", "zinc", (R, -.072, 0), (R, .072, 0), .009)
        with b.on("rod.barrel"):
            if b.near:
                b.rod("LEVEL ROD", "zinc", (0, 0, 0), (R, 0, 0), .007)
        with b.on("saddle"):
            b.rod("SADDLE CUP", "steel_worn", (0, 0, -.020), (0, 0, .018), .034)
            b.turn("SADDLE", "steel_worn", [(0, .015), (.050, .015), (.056, .022), (.056, self.sad - .006), (.048, self.sad - .006), (.046, .025), (0, .025)])
            b.rod("SADDLE RUBBER", "rubber", (0, 0, .024), (0, 0, self.sad), .044)
        with b.on("lever"):
            b.rod("LEVER", "dark", (0, 0, 0), (1.15, 0, 0), .014)
            if b.near:
                b.rod("LEVER GRIP", "black", (.95, 0, 0), (1.16, 0, 0), .018)
                b.rod("LEVER GUARD", "rubber", (.38, 0, 0), (.62, 0, 0), .020)

    def takes(self):
        return {"how": "point", "load": self.load, "low": self.low, "high": self.high, "at": (self.x0 + self.n["arm"], 0.0)}


KIND = Kind("trolley_jack", "Trolley jack", "beside", SIZES, TrolleyJack, "3", (), (Number("lever", "Lever stands up", 52.0, 8.0, 85.0, "°"),), (), "RAL 3020")
