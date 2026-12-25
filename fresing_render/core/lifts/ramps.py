"""A pair of drive-on ramps: pressed steel with a stop at the top."""
from __future__ import annotations

from . import Kind, Lift, Number
from . import _kit as K

SIZES = {"2": {"label": "a pair, 2 t", "load": 2000, "long": .915, "wide": .35, "high": .23}, "low": {"label": "a pair, long and low, 2.5 t", "load": 2500, "long": 1.45, "wide": .32, "high": .19}}


class Ramps(Lift):
    def setup(self):
        self.low = self.high = self.n["high"]
        self.y = self.sp["track"] / 2

    def shapes(self, b):
        n = self.n
        L, w, H = n["long"], n["wide"] / 2, n["high"]
        flat = .30
        x0, x1, x2 = -L / 2, L / 2 - flat, L / 2
        for sy in (1, -1):
            def one():
                for s in (1, -1):                                                        # side cheeks
                    b.plate("RAMP SIDE", "paint", [(x0, 0), (x0 + .03, 0), (x0 + .03, .012), (x1 - .10, H - .10), (x1 - .10, 0), (x1 - .06, 0), (x1 - .02, H - .07), (x2 - .06, H - .07), (x2 - .06, 0), (x2, 0), (x2, H), (x1, H), (x0, .012)],
                            K.SIDE, s * w, s * (w - .004), .0005)
                m = 14 if b.close else 7 if b.near else 3
                for i in range(m):                                                       # rungs: bent strips with gaps between
                    u, v = i / m, (i + .62) / m
                    a, c = (x0 + (x1 - x0) * u, .010 + (H - .010) * u), (x0 + (x1 - x0) * v, .010 + (H - .010) * v)
                    b.plate("RUNG", "paint", [a, c, (c[0], c[1] - .006), (a[0], a[1] - .006)], K.SIDE, -w + .004, w - .004, 0)
                b.box("TOP PLATE", "paint", x1, x2, -w + .004, w - .004, H - .005, H, .001)
                b.box("RAMP STOP", "paint", x2 - .012, x2, -w + .02, w - .02, H, H + .05, .003)
                if b.near:
                    b.box("CROSS TIE", "paint", x1 - .09, x1 - .07, -w, w, .02, .05, .001)
                    b.box("RUBBER FOOT", "rubber", x0, x0 + .05, -w, w, 0, .006, .001)
            b.turned(K.at(0, sy * self.y, 0), one)

    def takes(self):
        n = self.n
        return {"how": "stand", "load": self.load, "width": None, "length": None, "height": None, "low": self.low, "high": self.high,
                "stand": [{"y": s * self.y, "width": n["wide"] - .05, "x0": n["long"] / 2 - .28, "x1": n["long"] / 2 - .05} for s in (1, -1)],
                "way": {"heading": 0.0, "enter": ("forward",), "sill": n["high"], "ramp": n["long"] - .3, "width": None}}


KIND = Kind("ramps", "Drive-on ramps", "beside", SIZES, Ramps, "2", (), (Number("track", "From middle to middle", 1.50, 1.0, 2.1),), (), "RAL 3020")
