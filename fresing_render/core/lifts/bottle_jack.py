"""Bottle jack, 5 – 50 t: a base, the reservoir, a ram with a screw in it."""
from __future__ import annotations

from . import Kind, Lift
from . import _kit as K


def _size(label, load, low, high, r):
    return {"label": label, "load": load, "low": low, "high": high, "r": r}


SIZES = {"5": _size("5 t", 5000, .212, .468, .042), "20": _size("20 t", 20000, .240, .450, .066), "50": _size("50 t", 50000, .280, .470, .092)}


class BottleJack(Lift):
    def setup(self):
        self.low, self.high = self.n["low"], self.n["high"]

    def nodes(self, h):
        return {"ram": K.at(0, 0, h - self.low)}

    def shapes(self, b):
        r, lo = self.n["r"], self.low
        b.plate("BASE", "paint", K.rounded([(-r * 1.35, -r * 1.25), (r * 2.1, -r * 1.25), (r * 2.1, r * 1.25), (-r * 1.35, r * 1.25)], [.02] * 4, 4), K.TOP, 0, .022, .004)
        b.turn("RESERVOIR", "paint", [(0, .02), (r, .02), (r, lo * .70), (r * .92, lo * .76), (r * .70, lo * .80), (0, lo * .80)])
        b.rod("COLLAR", "dark", (0, 0, lo * .79), (0, 0, lo * .85), r * .66)
        x = r * 1.55
        b.rod("PUMP", "dark", (x, 0, .02), (x, 0, lo * .44), r * .27)
        if b.near:
            b.box("PUMP YOKE", "zinc", x - .012, x + .055, -.010, .010, lo * .44, lo * .50, .002)
            b.rod("LEVER SOCKET", "dark", (x + .01, 0, lo * .47), (x + .13, 0, lo * .60), .011)
            b.rod("VALVE", "zinc", (r * 1.2, -r * 1.25, .012), (r * 1.2, -r * 1.25 - .02, .012), .008)
            b.box("LABEL", "label", -r * .5, r * .5, -r - .0008, -r * .86, lo * .28, lo * .56, 0)
        with b.on("ram"):
            R = r * .50
            b.rod("RAM", "chrome", (0, 0, .03 - (self.high - lo) * 0), (0, 0, lo * .90), R)
            b.thread("SCREW", "zinc", (0, 0, lo * .80), (0, 0, lo - .012), R * .62, .006)
            b.turn("SADDLE", "dark", [(0, lo - .014), (R * .92, lo - .014), (R * .92, lo - .003), (R * .75, lo), (R * .6, lo - .004), (0, lo - .004)])

    def takes(self):
        return {"how": "point", "load": self.load, "low": self.low, "high": self.high, "at": (0.0, 0.0)}


KIND = Kind("bottle_jack", "Bottle jack", "beside", SIZES, BottleJack, "20", (), (), (), "RAL 3020")
