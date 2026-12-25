"""Gearbox jack: a slim ram on four castors with a foot pump and a tilting plate with arms and chains; the low one lies on wheels under a car on stands."""
from __future__ import annotations

import math

from . import Kind, Lift
from . import _kit as K


def _size(label, load, low, high, foot):
    return {"label": label, "load": load, "low": low, "high": high, "foot": foot}


SIZES = {"300": _size("300 kg", 300, 1.12, 1.95, .29), "600": _size("600 kg", 600, 1.13, 1.94, .33), "1500": _size("trucks, 1.5 t", 1500, .90, 1.80, .42)}


class GearboxJack(Lift):
    def setup(self):
        self.low, self.high = self.n["low"], self.n["high"]

    def nodes(self, h):
        d = h - self.low
        s = (self.high - self.low) / 2
        return {"mid": K.at(0, 0, min(d, s)), "top": K.at(0, 0, d)}

    def shapes(self, b):
        f, lo = self.n["foot"], self.low
        r = .036 + self.load * 8e-6
        z = .16
        for k in range(4):
            def leg():
                b.box("LEG", "paint", .03, f * 1.30, -.022, .022, z - .02, z + .025, .004)
                b.castor(f * 1.26, 0, .045, .026, z - .02)
                if b.near:
                    b.plate("LEG BRACE", "paint", [(r, z + .02), (r + .11, z + .02), (r, z + .16)], K.SIDE, -.004, .004, .001)
            b.turned(K.at(0, 0, 0, K.rz(math.pi / 4 + k * math.pi / 2)), leg)
        top = lo - .16
        b.rod("BARREL", "paint", (0, 0, z - .02), (0, 0, top), r)
        b.rod("GLAND", "dark", (0, 0, top - .05), (0, 0, top), r + .008)
        with b.on("mid"):
            b.rod("RAM", "chrome", (0, 0, top - (self.high - lo) / 2 - .02), (0, 0, top + .015), r * .78)
        with b.on("top"):
            b.rod("RAM", "chrome", (0, 0, top - (self.high - lo) / 2), (0, 0, lo - .07), r * .56)
            self._plate(b, lo)
        b.box("FOOT PUMP", "dark", r + .005, r + .10, -.035, .035, z + .03, z + .17, .008)
        if b.near:
            b.box("PEDAL ARM", "paint", r + .06, r + .26, -.010, .010, z + .13, z + .15, .003)
            b.box("PEDAL", "rubber", r + .20, r + .28, -.04, .04, z + .145, z + .16, .004)
            b.box("RELEASE PEDAL", "red", r + .05, r + .09, .05, .11, z + .06, z + .072, .003)
            b.tube("PUSH HANDLE", "zinc", K.rounded_line([(-r, .04, top - .30), (-r - .10, .16, top - .22), (-r - .10, -.16, top - .22), (-r, -.04, top - .30)], .05), .010)
            b.box("LABEL", "label", -.02, .02, -r - .001, -r + .012, .62, .74, 0)

    def _plate(self, b, lo):
        b.box("TILT HEAD", "dark", -.05, .05, -.05, .05, lo - .075, lo - .030, .008)
        b.plate("PLATE", "paint", K.rounded([(-.15, -.11), (.15, -.11), (.15, .11), (-.15, .11)], [.03] * 4, 4), K.TOP, lo - .032, lo - .022, .002)
        for x in (-1, 1):
            for y in (-1, 1):
                b.turned(K.at(x * .12, y * .085, 0, K.rz(math.atan2(y * .8, x))), lambda: (b.box("ARM", "steel_worn", -.03, .13, -.013, .013, lo - .022, lo - .010, .002),
                                                                                              b.box("ARM TIP", "rubber", .10, .13, -.014, .014, lo - .012, lo, .003)))
        if b.near:
            b.rod("TILT SCREW", "zinc", (-.10, -.13, lo - .055), (.10, -.13, lo - .055), .007)
            b.rod("TILT KNOB", "black", (.10, -.13, lo - .055), (.125, -.13, lo - .055), .020)

    def takes(self):
        return {"how": "point", "load": self.load, "low": self.low, "high": self.high, "at": (0.0, 0.0)}


KIND = Kind("gearbox_jack", "Gearbox jack", "beside", SIZES, GearboxJack, "600", (), (), (), "RAL 3020")
