"""Axle stands: three or four legs, a toothed post held by a lever (cars), a pinned post (trucks)."""
from __future__ import annotations

import math

import numpy as np

from . import Choice, Kind, Lift
from . import _kit as K


def _size(label, load, low, high, foot, body):
    return {"label": label, "load": load, "low": low, "high": high, "foot": foot, "body": body}


SIZES = {"3": _size("3 t", 3000, .295, .425, .105, .255), "6": _size("6 t", 6000, .400, .610, .135, .345), "12": _size("12 t", 12000, .480, .760, .170, .410)}


class JackStand(Lift):
    def setup(self):
        self.low, self.high = self.n["low"], self.n["high"]
        self.pitch = .022

    def clamp(self, h):
        """It rests on a tooth: the nearest one."""
        k = round((min(self.high, max(self.low, float(h))) - self.low) / self.pitch)
        return min(self.high, self.low + k * self.pitch)

    def nodes(self, h):
        out = {}
        for i, y in self.pair():
            out["post" + i] = K.at(0, y, h - self.low)
        return out

    def pair(self):
        return (("a", .33), ("b", -.33)) if self.sp["count"] == "two" else (("a", 0.0),)

    def shapes(self, b):
        for i, y in self.pair():
            b.turned(K.at(0, y, 0), lambda: self._foot(b))
            with b.on("post" + i):
                self._post(b)

    def _foot(self, b):
        f, H = self.n["foot"], self.n["body"]
        r, t = .032 + self.load * 1e-6, .005
        b.rod("SLEEVE", "paint", (0, 0, H * .45), (0, 0, H), r, None, .002, hole=0 if b.light else r - .006)
        for k in range(4):                                                                       # four angle-iron legs, joined by a frame below
            M = K.at(0, 0, 0, K.rz(math.pi / 4 + k * math.pi / 2))
            R = f * math.sqrt(2)

            def leg():
                o = [(r * .8, H * .95), (R - .02, .004), (R + .004, .004), (R + .004, .016), (r * .8 + .035, H * .98), (r * .8, H * .98)]
                b.plate("LEG", "paint", o, K.SIDE, -.016, -.016 + t, .001)
                b.plate("LEG", "paint", o, K.SIDE, .016 - t, .016, .001)
                if b.near:
                    b.box("FOOT", "paint", R - .035, R + .014, -.022, .022, 0, .006, .001)
            b.turned(M, leg)
        if b.near:
            g = f * .74
            for s in (1, -1):
                b.box("LEG TIE", "paint", -g, g, s * g - .003, s * g + .003, H * .28, H * .28 + .022, .001)
                b.box("LEG TIE", "paint", s * g - .003, s * g + .003, -g, g, H * .28, H * .28 + .022, .001)
            b.rod("PAWL PIN", "zinc", (-r * .4, -r - .012, H - .03), (-r * .4, r + .012, H - .03), .006)
            b.tube("PAWL LEVER", "zinc", [(-r * .4, r + .010, H - .03), (-r - .05, r + .012, H - .05), (-r - .07, r + .012, H - .11)], .006, spline=3)

    def _post(self, b):
        lo, H, w = self.low, self.n["body"], .017 + self.load * 8e-7
        z0 = H - (self.high - lo) - .055
        if b.near:                                                                                 # a flat bar with teeth on one side
            o, z = [(w, z0), (w, lo - .02)], lo - .045
            o += [(-w, lo - .02)]
            while z > z0 + self.pitch:
                o += [(-w, z), (-w + .006, z - .001), (-w, z - self.pitch + .002)]
                z -= self.pitch
            o += [(-w, z0)]
            b.plate("TOOTHED POST", "steel_worn", o, K.SIDE, -.012, .012, .001)
        else:
            b.box("TOOTHED POST", "steel_worn", -w, w, -.012, .012, z0, lo - .02)
        q = np.array([(-.050, .014), (-.050, 0), (-.040, 0), (-.025, -.010), (.025, -.010), (.040, 0), (.050, 0), (.050, .014), (.028, .004), (-.028, .004)]) * (1 + self.load * 4e-5) + [0, lo - .004]
        b.plate("SADDLE", "steel_worn", q, K.FRONT, -.026, .026, .002)

    def takes(self):
        return {"how": "point", "load": self.load, "low": self.low, "high": self.high, "at": (0.0, 0.0)}


KIND = Kind("jack_stand", "Axle stands", "beside", SIZES, JackStand, "6", (Choice("count", "How many", (("two", "a pair"), ("one", "one"))),), (), (), "RAL 3020")
