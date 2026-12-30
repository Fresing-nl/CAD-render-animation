"""Mobile columns, 4 – 8 of them: each is wheeled to a wheel of a truck or bus and takes the tyre between its forks. ``axles`` = where the axles are along the
vehicle (its middle at 0), ``outside`` = how wide the vehicle is over its tyres."""
from __future__ import annotations

import math

import numpy as np

from . import Choice, Kind, Lift, Number, axles_wrong
from . import _kit as K


def _size(label, each, count, high, axles, mast=2.46):
    return {"label": label, "load": each * count, "each": each, "count": count, "high": high, "axles": axles, "mast": mast}


SIZES = {
    "4x5.5": _size("4 columns, 5.5 t each", 5500, 4, 1.75, (1.9, -1.9), 2.35),
    "4x7.5": _size("4 columns, 7.5 t each", 7500, 4, 1.75, (2.4, -2.4)),
    "6x7.5": _size("6 columns, 7.5 t each", 7500, 6, 1.75, (3.0, -1.6, -2.95)),
    "6x8.5": _size("6 columns, 8.5 t each", 8500, 6, 1.85, (3.0, -1.6, -2.95), 2.56),
    "8x7.5": _size("8 columns, 7.5 t each", 7500, 8, 1.75, (3.6, 1.75, -1.65, -3.0)),
}


class Columns(Lift):
    def setup(self):
        n, sp = self.n, self.sp
        self.low, self.high = .06, n["high"]
        self.ax = [float(x) for x in (sp.get("axles") or n["axles"])][:n["count"] // 2]
        self.share = len(self.ax) / 2
        self.load = 2 * len(self.ax) * n["each"]                              # what the columns that stand there carry
        self.out = float(sp.get("outside", 2.50)) / 2
        self.big = n["each"] > 6000
        self.m = .13 if self.big else .115                                    # half a mast's width
        self.places = [(f"{k}{s}", x, sy) for k, x in enumerate(self.ax) for s, sy in (("l", 1), ("r", -1))]

    def nodes(self, h):
        d = h - self.low
        out = {}
        for i, x, sy in self.places:
            M = K.at(x, sy * self.out, 0, K.rz(0 if sy > 0 else math.pi))
            out["col_" + i] = M
            out["carriage_" + i] = M @ K.at(0, 0, d)
            out["ram_" + i] = M @ K.at(0, 0, d / 2)
            out["catch_" + i] = M @ K.at(-self.m - .012, .36, .95, K.ry(.24 * K.smooth_saw(d, .08)))
        return out

    def lines(self, h):
        d, r, out = h - self.low, .045, []
        for i, x, sy in self.places:
            M = K.at(x, sy * self.out, 0, K.rz(0 if sy > 0 else math.pi))
            zc = self.rod_top + d / 2
            P = np.concatenate([[[0, .30, .34 + d]], K._arc((0, .30 + r, zc), (0, -1, 0), (0, 0, 1), r, 0, math.pi, 9), [[0, .30 + 2 * r, .22]]])
            out.append(K.Line("CHAIN " + i, "chain", .013, P @ M[:3, :3].T + M[:3, 3]))
        return out

    @property
    def rod_top(self):
        return (self.high - self.low) / 2 + .48

    def shapes(self, b):
        for i, _x, _sy in self.places:
            with b.on("col_" + i):
                self._column(b, i)
            with b.on("carriage_" + i):
                self._carriage(b)
            with b.on("ram_" + i):
                zc = self.rod_top
                b.rod("RAM", "chrome", (0, .345, .30), (0, .345, zc - .05), .024)
                if b.near:
                    b.rod("CHAIN WHEEL", "steel_worn", (-.018, .345, zc), (.018, .345, zc), .036)
            if b.near:
                with b.on("catch_" + i):
                    b.box("SAFETY CATCH", "red", -.03, .012, -.02, .02, -.07, .05, .004)
        if self.sp["power"] == "cable":
            self._cables(b)

    def _column(self, b, i):
        """The left column: the tyre's outside is at y = 0, the mast stands at y ~ 0.4, forks reach to −y."""
        m, H, y0, y1 = self.m, self.n["mast"], .235, .235 + .23
        t = .010
        if b.light:
            b.box("MAST", "paint", -m, m, y0, y1, .02, H)
        else:
            o = [(-m, y0), (-m, y1), (m, y1), (m, y0), (m * .5, y0), (m * .5, y0 + t), (m - t, y0 + t), (m - t, y1 - t), (-m + t, y1 - t), (-m + t, y0 + t), (-m * .5, y0 + t), (-m * .5, y0)]
            b.plate("MAST", "paint", K.rounded(o, [.012, .016, .016, .012, 0, 0, .006, .008, .008, .006, 0, 0], 3 if b.close else 1), K.TOP, .02, H, 0)
            b.box("MAST CAP", "dark", -m - .005, m + .005, y0 - .005, y1 + .005, H - .002, H + .02, .006)
        # the U on the floor
        for s in (-1, 1):
            b.box("CHASSIS LEG", "paint", s * .33, s * .43, -.42, y1 + .02, .012, .10, .005)
            if b.near:
                b.box("SHOE", "steel_worn", s * .325, s * .435, -.42, -.30, 0, .012, .002)
                b.plate("CHASSIS BRACE", "paint", [(y1 - .02, .10), (y1 - .02, .62), (y1 - .05, .62), (y0 - .10, .10)], np.array([[0., 0, 1], [1, 0, 0], [0, 1, 0]]), s * (m + .004), s * (m + .016), .002)
                b.wheel("FRONT WHEEL", (s * .38, -.24, .05), .05, .055, (1, 0, 0), "steel_worn")
        b.box("CHASSIS", "paint", -.33, .33, y0 + .01, y1 + .02, .012, .10, .005)
        b.rod("CYLINDER", "dark", (0, .345, .06), (0, .345, self.rod_top - .09), .042)
        # behind it: battery or cable reel box, switches, the drawbar with its two wheels
        b.box("DRIVE BOX", "dark", -.19, .19, y1 + .015, y1 + .24, .26, .86, .02)
        b.box("SWITCH BOX", "light_grey", -.15, .15, y1 + .01, y1 + .15, 1.12, 1.50, .016)
        if b.light:
            b.box("DRAWBAR", "black", -.13, .13, y1 + .39, y1 + .41, 1.10, 1.13)
        if b.near:
            y = y1 + .152
            b.box("DISPLAY", "screen", -.09, .09, y, y + .003, 1.36, 1.45, 0)
            b.rod("MAIN SWITCH", "red", (.09, y - .002, 1.22), (.09, y + .026, 1.22), .024)
            for k, mm in enumerate(("label", "black", "green_lamp")):
                b.rod("SWITCH", mm, (-.09 + k * .05, y - .002, 1.24), (-.09 + k * .05, y + .013, 1.24), .013, 5)
            for s in (-1, 1):
                b.wheel("REAR WHEEL", (s * .16, y1 + .19, .10), .10, .05, (1, 0, 0), "rubber")
                b.box("WHEEL ARM", "dark", s * .125, s * .115, y1, y1 + .22, .07, .16, .003)
            b.tube("DRAWBAR", "dark", K.rounded_line([(0, y1 + .19, .12), (0, y1 + .32, .24), (0, y1 + .40, 1.12)], .10, 4 if b.close else 2), .017, None if b.close else 5)
            b.rod("DRAWBAR HANDLE", "black", (-.15, y1 + .40, 1.12), (.15, y1 + .40, 1.12), .016)
            b.box("WARNING", "yellow", -m + .01, m - .01, y1, y1 + .0012, 1.62, 1.72, 0)
            b.turned(K.at(0, y1 + .0014, 1.67, np.array([[-1., 0, 0], [0, 0, 1], [0, 1, 0]])), lambda: b.stripes(-m + .01, m - .01, -.05, .05, 0, .045))
            b.words(f"{self.n['each'] / 1000:g}t" if b.close else f"{self.n['each'] / 1000:g}", (0, y1 + .0006, 1.93), (-1, 0, 0), (0, 0, 1), .10)
            k = int(i[0]) * 2 + (1 if i[1] == "l" else 2)
            if b.close:
                b.words(str(k), (0, y1 + .0006, 2.16), (-1, 0, 0), (0, 0, 1), .13)
            b.box("CATCH BAR", "zinc", -m - .010, -m - .001, .345, .375, .30, H - .12, .001)
            b.box("CATCH HOUSING", "dark", -m - .055, -m - .012, .325, .395, .985, 1.10, .004)
        if b.close:
            b.tube("OIL HOSE", "hose", [(.10, y1 + .04, .80), (.14, y1 + .03, .95), (.09, y1 + .008, .70), (.05, y1 + .004, .30)], .008, spline=4)
        if b.close:
            z = .34
            while z < H - .15:
                b.box("CATCH TOOTH", "black", -m - .0106, -m - .0098, .348, .372, z, z + .022, 0)
                z += .08
            b.bolts([(s * .38, y, .10) for s in (-1, 1) for y in (y0 + .05, y1 - .02)], "z", .009, .010)

    def _carriage(self, b):
        m, lo = self.m, self.low
        w = m * .5 - .008
        b.box("CARRIAGE NECK", "dark", -w, w, .19, .262, .05, .72, .004)
        b.box("CARRIAGE", "dark", -m + .02, m - .02, .256, .285, .05, .72, .004)
        b.box("FORK BACK", "paint", -.31, .31, .145, .195, .045, .30, .006)
        for s in (-1, 1):
            x = s * .235
            if b.near:
                for z in (.11, .66):
                    b.rod("GUIDE ROLLER", "steel_worn", (s * (m - .035), .268, z), (s * (m - .011), .268, z), .030, None if b.close else 6, .002 if b.close else 0)
                b.plate("FORK BRACE", "paint", [(.15, .30), (.19, .60), (.19, .30)], np.array([[0., 0, 1], [1, 0, 0], [0, 1, 0]]), s * .06, s * .072, .001)
                # a fork is a bent plate that lies against the tyre: it slopes away from the wheel's middle
                o = [(x - s * .10, .012), (x + s * .075, .012), (x + s * .075, .185), (x + s * .055, .185), (x - s * .02, lo + .014), (x - s * .10, .030)]
                b.plate("TYRE FORK", "steel_worn", o, np.array([[1., 0, 0], [0, 0, 1], [0, 1, 0]]), -.35, .150, .003)
            else:
                b.box("TYRE FORK", "steel_worn", x - .09, x + .07, -.35, .15, .012, .10)

    def _cables(self, b):
        """From column to column over the floor."""
        for s, sy in (("l", 1), ("r", -1)):
            y = sy * (self.out + .92)
            for x0, x1 in zip(self.ax, self.ax[1:]):
                g = x1 - x0
                if b.near:
                    P = [(x0 - .12, y - sy * .27, 1.14), (x0 - .14, y - sy * .20, .80), (x0 - .16, y, .06), (x0 + g * .3, y + sy * .14, .012), (x0 + g * .7, y + sy * .05, .012), (x1 + .16, y, .06),
                         (x1 + .14, y - sy * .20, .80), (x1 + .12, y - sy * .27, 1.14)]
                    b.tube("CABLE", "cable", P, .011, None if b.close else 4, spline=5 if b.close else 2)
        if b.near:
            x = max(self.ax)
            y = self.out + .92
            P = [(x + .12, y - .27, 1.14), (x + .14, y - .2, .8), (x + .2, y, .05), (x + 1.0, y * .6, .012), (x + 1.45, 0, .012), (x + 1.0, -y * .6, .012), (x + .2, -y, .05), (x + .14, -y + .2, .8), (x + .12, -y + .27, 1.14)]
            b.tube("CABLE", "cable", P, .011, None if b.close else 4, spline=5 if b.close else 2)

    def takes(self):
        return {"how": "wheels", "load": self.load, "each": self.n["each"], "width": None, "length": None, "height": None, "low": 0.0, "high": self.high - self.low,
                "wheels": [(x, sy * (self.out - .15)) for _i, x, sy in self.places], "tyre": (.80, 1.15),
                "way": {"heading": 0.0, "enter": ("forward", "backward"), "width": 2 * self.out + .5, "sill": 0.0}}


def _refuse(sp):
    n = SIZES[sp["size"]]["count"]
    return axles_wrong(sp, n // 2, f"{n} columns stand at")


KIND = Kind("columns", "Mobile columns", "lift", SIZES, Columns, "4x7.5", (Choice("power", "Power", (("cable", "from one column to the next"), ("battery", "batteries, no cables"))),),
            (Number("outside", "Vehicle's width over its tyres", 2.50, 1.7, 2.60),), ("axles",), "RAL 5010", _refuse)
