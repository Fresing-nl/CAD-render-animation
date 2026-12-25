"""The heavy platform lift: two long tracks on scissors, 20 – 35 t, for trucks, buses and trailers. On the floor with long ramps, or let in and flush."""
from __future__ import annotations

import math

from . import Choice, Kind, Lift, Number
from . import _kit as K


def _size(label, load, long, units, leg=2.75):
    return {"label": label, "load": load, "long": long, "units": units, "leg": leg, "high": 1.75, "track": .75, "gap": 1.00}


SIZES = {
    "20": _size("20 t, 8 m", 20000, 8.0, 2), "25": _size("25 t, 10 m", 25000, 10.0, 2), "35": _size("35 t, 14.5 m", 35000, 14.5, 3),
    "35short": _size("35 t, 12 m", 35000, 12.0, 3, 2.60),
}
H, T, TD = .15, .030, .11                                                              # a leg's height and thickness, the track's depth
ZP = .095


class Platform(Lift):
    def setup(self):
        n = self.n
        self.L = float(self.sp.get("length") or n["long"])
        self.deep = .30 if self.sp["mount"] == "in" else 0.0
        self.low, self.high = .30 - self.deep, n["high"] - self.deep * .3
        u, lg = n["units"], n["leg"]
        pitch = (self.L - 1.0) / u
        self.units = [(-(u - 1) / 2 + k) * pitch for k in range(u)]
        self.turn = [1 if x <= 0 else -1 for x in self.units]                            # the outer ones stand with their fixed feet outside
        self.sides = (("l", n["gap"] / 2 + n["track"] / 2), ("r", -n["gap"] / 2 - n["track"] / 2))
        self.ramp = 2.1
        del lg

    def angle(self, h):
        up = max(.012, h + self.deep - ZP - TD)
        return up, math.asin(min(.98, up / self.n["leg"]))

    def nodes(self, h):
        up, a = self.angle(h)
        lg, out = self.n["leg"], {}
        for s, y in self.sides:
            for k, (x, t) in enumerate(zip(self.units, self.turn)):
                M = K.at(x - t * lg / 2, y, -self.deep, K.rz(0 if t > 0 else math.pi))
                legs, _ = K.scissor(f"{s}{k}.", 0, ZP, lg, a, 1)
                out.update({n: M @ P for n, P in legs.items()})
                out[f"roll_{s}{k}"] = M @ K.at(lg * math.cos(a), 0, ZP)
                for q, c in ((1, "a"), (-1, "b")):
                    p0, p1 = (lg * .30, q * .10, ZP - .02), K.on(legs[f"{s}{k}.1a"], (lg * .76, q * .10, .02))
                    out.update({n: M @ P for n, P in K.between(f"cyl_{s}{k}{c}", p0, p1).items()})
            out["top_" + s] = K.at(0, y, h)
            g = min(1.0, max(0.0, h - self.low) / .35)
            down = -math.asin(min(1, max(.0, self.low - .014) / self.ramp))
            out["ramp_" + s] = K.at(-self.L / 2, y, h - .008, K.rz(math.pi) @ K.ry(down + g * (math.radians(16) - down)))
        return out

    def lines(self, h):
        up, a = self.angle(h)
        out = []
        for s, y in self.sides:
            x, t = self.units[0], self.turn[0]
            legs, _ = K.scissor("", 0, ZP, self.n["leg"], a, 1)
            M = K.at(x - t * self.n["leg"] / 2, y, -self.deep, K.rz(0 if t > 0 else math.pi))
            out.append(K.Line("LEG HOSE " + s, "hose", .011, K.sag(K.on(M, (-.05, .18, ZP)), K.on(M, K.on(legs["1a"], (.55, .18, .0))), .604, 9)))
        return out

    def holes(self):
        w = self.n["track"] / 2 + .025
        return [(-self.L / 2 - .03, y - w, self.L / 2 + .03, y + w, self.deep + .01) for _s, y in self.sides] if self.deep else []

    def shapes(self, b):
        n, lg, w = self.n, self.n["leg"], self.n["track"] / 2
        for s, y in self.sides:
            for k, (x, t) in enumerate(zip(self.units, self.turn)):
                b.turned(K.at(x - t * lg / 2, y, -self.deep, K.rz(0 if t > 0 else math.pi)), lambda: self._base(b, lg, w))
                b.scissor(f"{s}{k}.", lg, w - .075, H, T, 1, "paint")
                for c in "ab" if b.near else "a":
                    b.cylinder(f"cyl_{s}{k}{c}", self.shortest(f"cyl_{s}{k}{c}"), .055, paint="dark")
                if b.near:
                    with b.on(f"roll_{s}{k}"):
                        for q in (-1, 1):
                            b.rod("ROLLER", "steel_worn", (0, q * (w - .062), 0), (0, q * (w - .022), 0), .062, None if b.close else 8, .002 if b.close else 0)
            with b.on("top_" + s):
                self._track(b, w, 1 if y > 0 else -1)
            with b.on("ramp_" + s):
                R = self.ramp if not self.deep else .9
                form = [(0, .012), (0, 0), (R, 0), (R, .004)] if self.deep else [(0, -.002), (0, -.07), (R * .5, -.045), (R, -.012), (R, -.002)]    # let in: a flap on the floor
                b.plate("RAMP", "paint", form, K.SIDE, -w + .012, w - .012, .002)
                if b.near:
                    b.rod("RAMP HINGE", "zinc", (0, -w, -.008), (0, w, -.008), .016)
                    for i in range(int(R / (.15 if b.close else .42))):
                        xx = .12 + i * (.15 if b.close else .42)
                        b.box("RAMP GRIP", "paint", xx - .008, xx + .008, -w + .05, w - .05, -.003, .006, .001)
        for x0, y0, x1, y1, d in self.holes():
            for a0, a1, c0, c1 in ((x0 - .05, x1 + .05, y0 - .05, y0), (x0 - .05, x1 + .05, y1, y1 + .05), (x0 - .05, x0, y0, y1), (x1, x1 + .05, y0, y1)):
                b.box("FLOOR FRAME", "galv", a0, a1, c0, c1, -.05, .002, .001)
                if b.near:
                    b.box("RECESS WALL", "concrete", a0 + .012, a1 - .012, c0 + .012, c1 - .012, -d, -.05, 0)
            b.box("RECESS FLOOR", "concrete", x0 - .03, x1 + .03, y0 - .03, y1 + .03, -d - .02, -d, 0)
        self._desk(b)

    def _base(self, b, lg, w):
        if b.light:
            b.box("BASE", "paint", -.12, lg + .12, -w + .02, w - .02, 0, .014)
            return
        for q in (-1, 1):
            b.box("BASE RAIL", "paint", -.12, lg + .12, q * (w - .012), q * (w - .10), 0, .014, .002)
            if b.close:
                b.box("BASE LIP", "paint", -.12, lg + .12, q * (w - .004), q * (w - .014), 0, .075, .002)
            if b.close or b.near and self.n["units"] < 3:
                b.box("FOOT EYE", "paint", -.06, .06, q * (w - .050), q * (w - .022), .014, .155, .008)
        for x in (-.12, lg * .30 - .12, lg - .08):
            b.box("BASE PLATE", "paint", x, x + .22, -w + .10, w - .10, 0, .014, .002)
        if b.near:
            b.box("CYLINDER FOOT", "dark", lg * .30 - .05, lg * .30 + .05, -.17, .17, .012, .045, .004)
        b.bolts([(x, q * (w - .13), .014) for x in (-.02, lg + .02) for q in (-1, 1)], "z", .013, .014)

    def _track(self, b, w, side):
        L, t = self.L, .012
        if b.light:
            b.box("TRACK", "paint", -L / 2, L / 2, -w, w, -TD, 0)
            return
        o = [(-w, -TD), (-w + .07, -TD), (-w + .07, -TD + t), (-w + t, -TD + t), (-w + t, -t), (w - t, -t), (w - t, -TD + t), (w - .07, -TD + t), (w - .07, -TD), (w, -TD), (w, 0), (-w, 0)]
        b.plate("TRACK", "paint", o, K.FRONT, -L / 2, L / 2, .002)
        n = int(L / (.8 if b.close else 2.4))
        for i in range(n):
            x = -L / 2 + (i + .5) * L / n
            b.box("TRACK RIB", "paint", x - .005, x + .005, -w + t, w - t, -.055, -t, 0)
        b.tread(-L / 2 + .06, L / 2 - .06, -w + .04, w - .04, 0, .20 if L < 11 else .24)
        b.box("WHEEL STOP", "yellow", L / 2 - .08, L / 2 - .06, -w + .02, w - .02, 0, .17, .005)
        b.box("EDGE BAR", "yellow", -L / 2 + .05, L / 2 - .1, side * w, side * (w - .022), 0, .035, .003)
        b.box("JACK RAIL", "steel_worn", -L / 2 + .1, L / 2 - .1, -side * w, -side * (w + .045), -.075, -.060, .002)
        if self.sp["lamps"] == "on":
            k = int((L - 1) / (1.6 if L < 11 or b.close else 3.2))
            for i in range(k):
                x = -L / 2 + .9 + i * (1.6 if L < 11 or b.close else 3.2)
                b.box("TRACK LAMP", "lamp", x, x + .80, -side * (w + .001), -side * (w + .018), -.045, -.016, .003)

    def _desk(self, b):
        x, y = self.L / 2 + .5, self.n["gap"] / 2 + self.n["track"] + .7
        b.box("DESK", "paint", x - .28, x + .28, y - .20, y + .20, .05, 1.05, .015)
        b.box("DESK FOOT", "dark", x - .27, x + .27, y - .19, y + .19, 0, .05, .004)
        if b.near:
            b.box("DESK TOP", "light_grey", x - .28, x + .28, y - .20, y + .20, 1.05, 1.09, .012)
            b.box("DISPLAY", "screen", x - .20, x + .02, y - .10, y + .08, 1.09, 1.094, 0)
            b.rod("MAIN SWITCH", "red", (x + .18, y + .05, 1.09), (x + .18, y + .05, 1.118), .026)
            for k, m in enumerate(("label", "black", "green_lamp")[:3 if b.close else 1]):
                b.rod("SWITCH", m, (x + .09 + k * .05, y - .09, 1.09), (x + .09 + k * .05, y - .09, 1.105), .014, 6)
            b.words(self.n["label"].split(",")[0].replace(" ", ""), (x, y - .2005, .75), (1, 0, 0), (0, 0, 1), .13)
            if not self.deep:
                b.box("HOSE COVER", "yellow", self.L / 2 - .35, x + .05, y - .10, y + .06, 0, .022, .006)
                b.box("HOSE COVER", "yellow", self.L / 2 - .35, self.L / 2 - .19, self.n["gap"] / 2 + self.n["track"] + .01, y - .10, 0, .022, .006)

    def takes(self):
        n = self.n
        return {"how": "tracks", "load": self.load, "width": None, "length": self.L + 1.5, "height": None, "low": self.low, "high": self.high,
                "tracks": [{"y": y, "width": n["track"], "x0": -self.L / 2 + .15, "x1": self.L / 2 - .2} for _s, y in self.sides],
                "way": {"heading": 0.0, "enter": ("forward", "backward"), "width": None, "sill": self.low, "ramp": self.ramp,
                        "slope": math.degrees(math.asin(max(0.0, self.low - .014) / self.ramp))}}


KIND = Kind("platform", "Heavy platform lift", "lift", SIZES, Platform, "25", (Choice("mount", "Stands", (("on", "on the floor"), ("in", "let into the floor"))),
            Choice("lamps", "Lamps along the tracks", (("on", "Yes"), ("off", "No")))), (Number("length", "Track length", None, 7.0, 14.5),), (), "RAL 5010")
