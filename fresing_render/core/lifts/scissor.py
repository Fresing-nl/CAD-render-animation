"""Scissor lifts for cars and vans: ``low`` (tyres and brakes, 1 m), ``middle`` (one frame between the wheels, 1.3 m), ``full`` (two narrow platforms, 2 m) and
``tracks`` (long tracks to drive on). On the floor, or let into it so that nothing stands up when it is down."""
from __future__ import annotations

import math

from . import Choice, Kind, Lift
from . import _kit as K


def _size(label, load, form, high, low, long, wide, gap, leg, stages):
    return {"label": label, "load": load, "form": form, "high": high, "low": low, "long": long, "wide": wide, "gap": gap, "leg": leg, "stages": stages}


SIZES = {  # platform: length, width, gap; leg length, scissors on top of each other
    "low3": _size("low, 3 t", 3000, "low", 1.00, .110, 1.45, .48, .82, 1.32, 1),
    "mid3": _size("middle, 3 t", 3000, "middle", 1.25, .115, 1.86, .52, 0.0, 1.70, 1),
    "full3.5": _size("full height, 3.5 t", 3500, "full", 2.00, .115, 1.48, .565, .80, 1.42, 2),
    "full5": _size("full height, 5 t", 5000, "full", 2.00, .130, 1.90, .62, .85, 1.62, 2),
    "track4": _size("with tracks, 4 t", 4000, "tracks", 1.85, .260, 4.60, .61, .86, 1.95, 2),
    "track5": _size("with tracks, 5.5 t", 5500, "tracks", 1.90, .280, 5.40, .65, .90, 2.10, 2),
}


class Scissor(Lift):
    def setup(self):
        n = self.n
        self.deep = n["low"] if self.sp["mount"] == "in" else 0.0
        self.low, self.high = n["low"] - self.deep, n["high"] - self.deep
        self.leg = {"low": .056, "middle": .060, "full": .054, "tracks": .10}[n["form"]]
        self.t = {"low": .016, "middle": .016, "full": .012, "tracks": .020}[n["form"]]
        self.top = .012 if n["form"] != "tracks" else .10                                # platform's thickness over the legs' upper pins
        self.zp = self.leg / 2 + .010
        self.sides = (("m", 0.0),) if n["form"] == "middle" else (("l", n["gap"] / 2 + n["wide"] / 2), ("r", -n["gap"] / 2 - n["wide"] / 2))
        self.xl = -n["leg"] / 2

    def rise(self, h):
        """The height between the legs' lowest and highest pins, and the legs' angle."""
        H = max(.004, h + self.deep - self.zp - self.leg / 2 - self.top)
        return H, math.asin(min(.999, H / (self.n["stages"] * self.n["leg"])))

    def nodes(self, h):
        H, a = self.rise(h)
        out, L, st = {}, self.n["leg"], self.n["stages"]
        for s, y in self.sides:
            legs, _ = K.scissor(s, self.xl, self.zp - self.deep, L, a, st, y)
            out.update(legs)
            out["top_" + s] = K.at(0, y, h)
            for k in range(st):                                                          # the rollers of the loose side
                out[f"roll_{s}{k}"] = K.at(self.xl + L * math.cos(a), y, self.zp - self.deep + k * H)
            if st == 2:
                p, q = K.on(legs[s + "1a"], (L * .05, 0, 0)), K.on(legs[s + "2a"], (L * .72, 0, 0))
            else:
                p, q = (self.xl + L * .22, y, self.zp - self.deep + .002), K.on(legs[s + "1a"], (L * .72, 0, .006))
            out.update(K.between("cyl_" + s, p, q))
        if self.n["form"] == "tracks":
            g = min(1.0, max(0.0, h - self.low) / .3)
            down = -math.asin(min(1, (self.low - .01) / 1.05)) if not self.deep else 0.0
            for s, y in self.sides:
                out["ramp_" + s] = K.at(-self.n["long"] / 2, y, h - .006, K.rz(math.pi) @ K.ry(down + g * (math.radians(24) - down)))
        return out

    def lines(self, h):
        H, a = self.rise(h)
        L, out = self.n["leg"], []
        for s, y in self.sides:
            legs, _ = K.scissor(s, self.xl, self.zp - self.deep, L, a, self.n["stages"], y)
            # from the floor along the first leg: it hangs loose only at the pin
            q = K.on(legs[s + "1a"], (.22, .06, -.0))
            p = (self.xl - .02, y + .06, self.zp - self.deep - .008)
            out.append(K.Line("LEG HOSE " + s, "hose", .007, K.sag(p, q, .262, 7)))
        return out

    def holes(self):
        if not self.deep:
            return []
        n, out = self.n, []
        for _s, y in self.sides:
            out.append((-n["long"] / 2 - .03, y - n["wide"] / 2 - .02, n["long"] / 2 + .03, y + n["wide"] / 2 + .02, self.deep + .01))
        return out

    def shapes(self, b):
        n = self.n
        L, w, lg, form, z = n["long"], n["wide"] / 2, n["leg"], n["form"], -self.deep
        for s, y in self.sides:
            # the frame on the floor
            fx0, fx1 = self.xl - .06, self.xl + lg + .06
            for k in (-1, 1):
                b.box("BASE RAIL", "paint", fx0, fx1, y + k * (w - .012), y + k * (w - .075), z, z + .010, .002)
                if b.near:
                    b.box("BASE LIP", "paint", fx0, fx1, y + k * (w - .004), y + k * (w - .012), z, z + self.zp * .9, .001)
            for x in (fx0, fx1 - .10):
                b.box("BASE PLATE", "paint", x, x + .10, y - w + .07, y + w - .07, z, z + .008, .002)
            if n["stages"] == 1 and b.near:                                               # what the cylinder's foot stands on
                xf = self.xl + lg * .22
                b.box("CYLINDER FOOT", "paint", xf - .05, xf + .05, y - w + .07, y + w - .07, z, z + .008, .002)
                for k in (-1, 1):
                    b.box("CYLINDER LUG", "paint", xf - .03, xf + .03, y + k * .038 - .005, y + k * .038 + .005, z, z + .035, .002)
            b.bolts([(x, y + k * (w - .10), z + .008) for x in (fx0 + .05, fx1 - .05) for k in (-1, 1)], "z", .009, .010)
            b.scissor(s, lg, w - .045, self.leg, self.t, n["stages"], "paint")
            for leg, x in ((("1a", .05), ("2a", .72)) if n["stages"] == 2 else (("1a", .72),)) if b.near else ():        # the shafts the cylinder pushes on
                with b.on(s + leg):
                    b.rod("CYLINDER SHAFT", "zinc", (n["leg"] * x, -n["wide"] / 2 + .09, 0), (n["leg"] * x, n["wide"] / 2 - .09, 0), .013, 12 if b.close else 6)
            r = .032 if form != "tracks" else .05
            b.cylinder("cyl_" + s, self.shortest("cyl_" + s), min(r, self.leg * .56), paint="dark")
            if b.near:
                for k in range(n["stages"]):
                    with b.on(f"roll_{s}{k}"):
                        for q in (-1, 1):
                            b.rod("ROLLER", "steel_worn", (0, q * (w - .030), 0), (0, q * (w - .014), 0), self.leg * .42)
            with b.on("top_" + s):
                self._platform(b, L, w, form, 1 if y >= 0 else -1)
            if form == "tracks" and not (self.deep and b.light):
                with b.on("ramp_" + s):
                    b.plate("RAMP", "paint", [(0, -.002), (0, -.04), (.5, -.024), (1.05, -.010), (1.05, -.002)], K.SIDE, -w + .01, w - .01, .001)
                    if b.near:
                        b.rod("RAMP HINGE", "zinc", (0, -w, -.006), (0, w, -.006), .010)
        if self.deep and b.near:                                                              # the frame round each opening
            for x0, y0, x1, y1, d in self.holes():
                for a0, a1, c0, c1 in ((x0 - .03, x1 + .03, y0 - .03, y0), (x0 - .03, x1 + .03, y1, y1 + .03), (x0 - .03, x0, y0, y1), (x1, x1 + .03, y0, y1)):
                    b.box("FLOOR FRAME", "galv", a0, a1, c0, c1, -.03, .002, .001)
                b.box("RECESS FLOOR", "concrete", x0, x1, y0, y1, -d - .02, -d, 0)
                for a0, a1, c0, c1 in ((x0 - .02, x1 + .02, y0 - .02, y0), (x0 - .02, x1 + .02, y1, y1 + .02), (x0 - .02, x0, y0, y1), (x1, x1 + .02, y0, y1)):
                    b.box("RECESS WALL", "concrete", a0, a1, c0, c1, -d - .02, -.03, 0)
        self._desk(b)

    def _platform(self, b, L, w, form, side):
        t = .010
        if form == "tracks":
            z0 = -.085
            o = [(-w, z0), (-w + t, z0), (-w + t, -t), (w - t, -t), (w - t, z0), (w, z0), (w, 0), (-w, 0)]
            if b.light:
                b.box("TRACK", "paint", -L / 2, L / 2, -w, w, z0, 0)
            else:
                b.plate("TRACK", "paint", o, K.FRONT, -L / 2, L / 2, .002)
                b.tread(-L / 2 + .05, L / 2 - .05, -w + .03, w - .03, 0, .125)
                b.box("WHEEL STOP", "yellow", L / 2 - .09, L / 2 - .078, -w + .02, w - .02, 0, .11, .004)
                b.box("EDGE MARK", "yellow", -L / 2 + .02, L / 2 - .1, side * (w - .03), side * (w - .003), 0, .0012, 0)
                b.box("JACK RAIL", "steel_worn", -L / 2 + .1, L / 2 - .1, -side * w, -side * (w + .03), -.05, -.042, .001)
            return
        if form == "middle":
            for k in (-1, 1):
                b.box("PLATFORM", "paint", -L / 2, L / 2, k * (w - .004), k * (w - .09), -.012, 0, .002)
                b.box("PLATFORM LIP", "paint", -L / 2, L / 2, k * w, k * (w - .008), -.050, -.004, .002)
            for x in (-L / 2 + .06, 0, L / 2 - .06):
                b.box("PLATFORM TIE", "paint", x - .05, x + .05, -w + .09, w - .09, -.012, -.001, .002)
            for sx in (-1, 1):
                for sy in (-1, 1):                                                           # four short arms that swing out with their pads
                    x, y = sx * (L / 2 - .22), sy * (w - .05)
                    M = K.at(x, y, .001, K.rz(math.radians(sy * (90 if sx > 0 else 90) - sx * sy * 28)))
                    b.turned(M, lambda: (b.box("PAD ARM", "steel_worn", -.04, .34, -.032, .032, 0, .022, .004), b.rod("PAD", "rubber", (.30, 0, .022), (.30, 0, .050), .052)))
            return
        # two loose ends lengthen the platform; rubber blocks carry the car
        b.box("PLATFORM", "paint", -L / 2, L / 2, -w, w, -t, 0, .003)
        if b.near:
            for k in (-1, 1):
                b.box("PLATFORM LIP", "paint", -L / 2, L / 2, k * w, k * (w - .008), -.048, -.004, .002)
                b.box("PLATFORM END", "steel_worn", k * L / 2, k * (L / 2 + .24), -w + .02, w - .02, -.012, -.003, .003)
                b.rod("END HINGE", "zinc", (k * (L / 2 + .002), -w + .02, -.008), (k * (L / 2 + .002), w - .02, -.008), .008)
            b.tread(-L / 2 + .04, L / 2 - .04, -w + .03, w - .03, 0, .11)
            b.box("EDGE MARK", "yellow", -L / 2 + .02, L / 2 - .02, side * (w - .03), side * (w - .003), 0, .0012, 0)
        for k in (-1, 1):
            b.box("RUBBER BLOCK", "rubber", k * (L / 2 - .10), k * (L / 2 - .32), -side * (w - .10) - .06, -side * (w - .10) + .06, 0, .040, .008)

    def _desk(self, b):
        """The desk with its switches, beside the left platform."""
        x, y = self.n["long"] / 2 + .35, (self.n["gap"] / 2 + self.n["wide"]) + .45
        b.box("DESK", "paint", x - .16, x + .16, y - .14, y + .14, .03, .92, .012)
        b.box("DESK FOOT", "dark", x - .17, x + .17, y - .15, y + .15, 0, .03, .004)
        if b.near:
            F = K.at(x, y, .92, K.rx(.45))
            b.turned(F, lambda: self._panel(b))
            if not self.deep:
                b.box("HOSE COVER", "yellow", self.xl, self.xl + .16, self.n["gap"] / 2 + self.n["wide"] + .01, y + .05, 0, .018, .006)
                b.box("HOSE COVER", "yellow", self.xl, x + .02, y - .08, y + .08, 0, .018, .006)

    def _panel(self, b):
        b.box("DESK TOP", "light_grey", -.16, .16, -.13, .16, -.05, .06, .012)
        b.rod("MAIN SWITCH", "red", (.10, 0, .06), (.10, 0, .085), .024)
        for k, m in enumerate(("label", "black", "black", "green_lamp")):
            b.rod("SWITCH", m, (-.11 + .055 * k, -.01, .06), (-.11 + .055 * k, -.01, .074), .014)
        b.box("LABEL", "label", -.12, .12, .06, .12, .06, .061, 0)

    def takes(self):
        n = self.n
        t = {"load": self.load, "low": self.low, "high": self.high, "height": None, "width": None, "length": None,
             "way": {"heading": 0.0, "enter": ("forward", "backward"), "sill": self.low, "width": None}}
        if n["form"] == "tracks":
            return {**t, "how": "tracks", "length": n["long"] + 1.2, "tracks": [{"y": y, "width": n["wide"], "x0": -n["long"] / 2 + .1, "x1": n["long"] / 2 - .12} for _s, y in self.sides]}
        if n["form"] == "middle":
            x, y = n["long"] / 2 - .22 + .14, n["wide"] / 2 - .05 + .26
            return {**t, "how": "blocks", "between": n["wide"] + .1, "blocks": [(sx * x, sy * y, .05) for sx in (1, -1) for sy in (1, -1)]}
        return {**t, "how": "blocks", "between": n["gap"] + 2 * n["wide"],
                "blocks": [(sx * (n["long"] / 2 - .21), sy * (n["gap"] / 2 + .10), .04) for sx in (1, -1) for sy in (1, -1)]}

    def aim(self, _points):
        return {}


KIND = Kind("scissor", "Scissor lift", "lift", SIZES, Scissor, "full3.5", (Choice("mount", "Stands", (("on", "on the floor"), ("in", "let into the floor"))),), (), (), "RAL 5010",
            lambda sp: "The middle one is moved about on the floor: it is not let in" if sp["mount"] == "in" and sp["size"] == "mid3" else "")
