"""A lift for a car with its driver between two floors: a platform with rails on two masts, a mesh fence round it below and barriers that open where it stands."""
from __future__ import annotations

import math

import numpy as np

from . import Kind, Lift, Number
from . import _kit as K


def _size(label, load, long, wide):
    return {"label": label, "load": load, "long": long, "wide": wide}


SIZES = {"3": _size("3 t, 5.5 x 2.5 m", 3000, 5.50, 2.50), "4": _size("4 t, 6 x 2.7 m", 4000, 6.00, 2.70)}
TD = .16


class CarElevator(Lift):
    def setup(self):
        n = self.n
        self.deep = TD + .04
        self.low, self.high = 0.0, float(self.sp.get("rise", 3.2))
        self.L, self.W = n["long"] / 2, n["wide"] / 2
        self.ym = self.W + .20                                                          # the masts' middle
        self.H = self.high + 1.75
        self.xg = .60                                                                   # a mast's two guides stand this far apart (half)

    def nodes(self, h):
        out = {"top": K.at(0, 0, h)}
        for s, sy in (("l", 1), ("r", -1)):
            out["ram_" + s] = K.at(0, sy * self.ym, h / 2)
        # below: the barrier opens while the platform is there; above: the same for the other floor
        a, c = max(0.0, 1 - h / .4), max(0.0, 1 - (self.high - h) / .4)
        y = self.W + .10
        for i, x, z, g in (("a", -1, 0, a), ("b", 1, self.high, c)):
            out["gate_" + i] = K.at(x * (self.L + .22), -y, z + .95, K.rx(g * math.radians(84)))
        return out

    @property
    def rod_top(self):
        return self.high / 2 + 1.05

    def lines(self, h):
        out, r = [], .05
        for s, sy in (("l", 1), ("r", -1)):
            y, zc = sy * self.ym, self.rod_top + h / 2
            for k, x in (("a", -.055), ("b", .055)):
                P = np.concatenate([[[x, y - sy * r, .75 + h]], K._arc((x, y, zc), (0, -sy, 0), (0, 0, 1), r, 0, math.pi, 9), [[x, y + sy * r, .10]]])
                out.append(K.Line(f"CHAIN {s}{k}", "chain", .012, P))
        L = self.high / 2 + 1.0                                                         # the platform's cable hangs from half height
        a = (-self.xg - .16, self.ym - .02, self.high / 2 + .9)
        out.append(K.Line("PLATFORM CABLE", "hose", .010, K.loop(a, (-self.xg - .16, self.ym - .16, .85 + h), L + .75, 9)))
        return out

    def holes(self):
        return [(-self.L - .02, -self.W - .02, self.L + .02, self.W + .02, self.deep)]

    def shapes(self, b):
        L, W, H = self.L, self.W, self.H
        for s in (1, -1):
            b.turned(K.at(0, s * self.ym, 0, np.diag([1., s, 1])), lambda: self._mast(b, H))
        for s in "lr":
            with b.on("ram_" + s):
                b.rod("RAM", "chrome", (0, 0, .5), (0, 0, self.rod_top - .06), .032)
                if b.near:
                    b.box("CHAIN HEAD", "dark", -.09, .09, -.024, .024, self.rod_top - .06, self.rod_top + .01, .005)
                    for x in (-.055, .055):
                        b.rod("CHAIN WHEEL", "steel_worn", (x - .016, 0, self.rod_top), (x + .016, 0, self.rod_top), .041)
        b.box("CROSS HEAD", "paint", -.10, .10, -self.ym - .06, self.ym + .06, H, H + .16, .008)
        with b.on("top"):
            self._platform(b)
        (x0, y0, x1, y1, d), = self.holes()
        b.box("PIT FLOOR", "concrete", x0 - .02, x1 + .02, y0 - .02, y1 + .02, -d - .02, -d, 0)
        for a0, a1, c0, c1 in ((x0 - .05, x1 + .05, y0 - .05, y0), (x0 - .05, x1 + .05, y1, y1 + .05), (x0 - .05, x0, y0, y1), (x1, x1 + .05, y0, y1)):
            b.box("FLOOR FRAME", "galv", a0, a1, c0, c1, -.05, .002, .001)
            if b.near:
                b.box("PIT WALL", "concrete", a0 + .012, a1 - .012, c0 + .012, c1 - .012, -d, -.05, 0)
        self._fence(b)
        for i, x, z in (("a", -1, 0.0), ("b", 1, self.high)):
            self._gate(b, i, x * (L + .22), z)

    def _mast(self, b, H):
        """The left mast: two guides, the cylinder between them."""
        for s in (1, -1):
            x = s * self.xg
            if b.near:
                o = [(x - s * .0, -.06), (x + s * .10, -.06), (x + s * .10, -.048), (x + s * .012, -.048), (x + s * .012, .048), (x + s * .10, .048), (x + s * .10, .06), (x, .06)]
                b.plate("GUIDE", "paint", o, K.TOP, .012, H, .0)
                b.box("MAST FOOT", "paint", x - .10, x + .14 * 1, -.10, .16, 0, .014, .003)
            else:
                b.box("GUIDE", "paint", x, x + s * .1, -.06, .06, 0, H)
            b.bolts([(x - .06, .12, .014), (x + .10, .12, .014)], "z", .012, .014)
        for z in np.arange(.9, H, 1.15 if b.near else 9):
            b.box("MAST TIE", "paint", -self.xg, self.xg, .066, .090, z, z + .10, .003)
        b.box("MAST HEAD", "paint", -self.xg - .1, self.xg + .1, -.05, .10, H, H + .10, .005)
        b.rod("CYLINDER", "dark", (0, 0, .02), (0, 0, self.rod_top - .12), .048)
        if b.near:
            b.rod("GLAND", "zinc", (0, 0, self.rod_top - .14), (0, 0, self.rod_top - .10), .053)
            b.box("CYLINDER FOOT", "dark", -.12, .12, -.09, .12, 0, .02, .004)

    def _platform(self, b):
        L, W = self.L, self.W
        b.box("PLATFORM", "dark", -L, L, -W, W, -TD, -.006, .006)
        b.box("PLATFORM PLATE", "alu", -L + .002, L - .002, -W + .002, W - .002, -.006, 0, 0)
        b.tread(-L + .1, L - .1, -W + .1, W - .1, 0, .18)
        for s in (1, -1):
            y = s * (W - .05)
            if b.near:
                b.box("WHEEL GUIDE", "yellow", -L + .1, L - .1, s * (W - .22), s * (W - .16), 0, .09, .008)
                for x in np.linspace(-L + .1, L - .1, 5):
                    b.box("RAIL POST", "paint", x - .02, x + .02, y - .02, y + .02, 0, 1.08, .003)
                for z in (.55, 1.08):
                    b.rod("HANDRAIL", "paint", (-L + .1, y, z), (L - .1, y, z), .021)
                b.box("FOOT BOARD", "paint", -L + .1, L - .1, y + s * .012, y + s * .020, 0, .15, .001)
            else:
                b.box("HANDRAIL", "paint", -L + .1, L - .1, y - .02, y + .02, 1.0, 1.08)
            # the frame that runs in the guides
            for x in (-self.xg, self.xg):
                b.box("SLING", "paint", x - .05, x + .05, s * (W + .02), s * (W + .10), -TD + .02, 1.45, .005)
                if b.near:
                    b.box("SLING ARM", "paint", x - .05, x + .05, s * (W - .15), s * (W + .10), -TD - .01, -TD + .05, .004)
                    for z in (-.02, 1.38):
                        b.rod("GUIDE ROLLER", "steel_worn", (x + math.copysign(.03, x), s * (W + .12), z), (x + math.copysign(.03, x), s * (W + .20), z), .036)
            b.box("SLING BEAM", "paint", -self.xg, self.xg, s * (W + .03), s * (W + .09), .68, .80, .005)
        if b.near:
            b.box("CONTROL POST", "light_grey", .35, .47, W - .16, W - .06, 0, 1.15, .006)
            b.box("PANEL", "dark", .345, .475, W - .165, W - .16, .88, 1.12, .001)
            for k, m in enumerate(("red", "label", "label")):
                b.rod("SWITCH", m, (.41, W - .165, 1.07 - k * .06), (.41, W - .185, 1.07 - k * .06), .018)

    def _fence(self, b):
        """Mesh panels along both sides at the lower floor."""
        L, y = self.L + .22, self.W + .46
        for s in (1, -1):
            n = 4
            for i in range(n):
                x0, x1 = -L + 2 * L * i / n + .02, -L + 2 * L * (i + 1) / n - .02
                b.box("FENCE POST", "dark", x0 - .045, x0 + .005, s * y - .025, s * y + .025, 0, 2.05, .003)
                if b.near:
                    for z in (.12, 1.97):
                        b.box("FENCE FRAME", "yellow", x0 + .01, x1, s * y - .012, s * y + .012, z, z + .025, .002)
                    k = int((x1 - x0) / (.08 if b.close else .24))
                    for j in range(k + 1):
                        x = x0 + .01 + (x1 - x0 - .01) * j / k
                        b.box("FENCE WIRE", "yellow", x - .002, x + .002, s * y - .002, s * y + .002, .14, 1.98, 0)
                    for z in np.arange(.3, 1.95, .15 if b.close else .55):
                        b.box("FENCE WIRE", "yellow", x0 + .01, x1, s * y + .002, s * y + .006, z - .002, z + .002, 0)
                else:
                    b.box("FENCE FRAME", "yellow", x0, x1, s * y - .01, s * y + .01, 1.95, 2.0)
            b.box("FENCE POST", "dark", L - .02, L + .03, s * y - .025, s * y + .025, 0, 2.05, .003)

    def _gate(self, b, i, x, z):
        """A barrier at one end that swings up; the upper one stands on the upper floor."""
        y = self.W + .10
        for s in (1, -1):
            b.box("BARRIER POST", "yellow", x - .05, x + .05, s * y - .05, s * y + .05, z, z + 1.02, .006)
        if b.near:
            b.box("BARRIER DRIVE", "dark", x - .08, x + .08, -y - .20, -y - .05, z + .75, z + 1.10, .012)
            b.rod("SIGNAL LAMP", "green_lamp", (x, -y - .12, z + 1.10), (x, -y - .12, z + 1.17), .045)
        with b.on("gate_" + i):
            b.box("BARRIER", "label", -.025, .025, -.02, 2 * y + .02, -.04, .04, .005)
            if b.near:
                n = 5
                for k in range(n):
                    c = .15 + k * (2 * y - .1) / n
                    b.box("BARRIER RED", "red", -.0256, .0256, c, c + .24, -.0406, .0406, .005)

    def takes(self):
        n = self.n
        return {"how": "park", "load": self.load, "width": n["wide"] - .45, "length": n["long"] - .15, "height": None, "low": self.low, "high": self.high,
                "places": [{"on": "top", "z": self.high, "x0": -self.L, "x1": self.L, "width": n["wide"] - .45}],
                "way": {"heading": 0.0, "enter": ("forward", "backward"), "leave": self.high, "width": n["wide"] - .45, "sill": 0.0}}


KIND = Kind("car_elevator", "Car lift between floors", "lift", SIZES, CarElevator, "3", (), (Number("rise", "From floor to floor", 3.2, 2.4, 6.0),), (), "RAL 7016")
