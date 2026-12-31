"""Engine stand: a frame on wheels with a turning head whose four arms hold an engine or a gearbox (``turned`` = how far)."""
from __future__ import annotations

import math

import numpy as np

from . import Choice, Kind, Lift, Number
from . import _kit as K

SIZES = {"450": {"label": "450 kg", "load": 450, "long": .92, "wide": .82, "tall": .86}, "900": {"label": "900 kg", "load": 900, "long": 1.10, "wide": .92, "tall": .95}}


class EngineStand(Lift):
    def setup(self):
        self.low = self.high = self.n["tall"]

    def nodes(self, h):
        return {"head": K.at(-self.n["long"] / 2 + .16, 0, self.n["tall"], K.rx(math.radians(self.sp["turned"])))}

    def shapes(self, b):
        n = self.n
        L, W, H, z = n["long"], n["wide"] / 2, n["tall"], .115
        x0 = -L / 2 + .10
        two = n["load"] > 500
        for y in ((-W + .10, W - .10) if two else (0.0,)):
            b.box("BASE BEAM", "paint", x0, L / 2, y - .030, y + .030, z, z + .055, .005)
        b.box("BASE BEAM", "paint", x0 - .03, x0 + .03, -W + .03, W - .03, z, z + .055, .005)
        b.box("BASE BEAM", "paint", L / 2 - .03, L / 2 + .03, -(W - .03 if two else .16), (W - .03 if two else .16), z, z + .055, .005)
        for x, w in ((x0, W - .05), (L / 2, W - .05 if two else .14)):
            for s in (1, -1):
                b.castor(x, s * w, .045, .028, z)
        b.box("POST", "paint", x0 - .035, x0 + .035, -.035, .035, z + .05, H - .055, .005)
        b.rod("HEAD TUBE", "paint", (x0 - .10, 0, H), (x0 + .055, 0, H), .050, None, .002)
        if b.near:
            b.plate("POST BRACE", "paint", [(x0 + .035, z + .055), (x0 + .32, z + .055), (x0 + .035, H - .22)], K.SIDE, -.005, .005, .001)
            b.rod("LOCK PIN", "zinc", (x0 - .06, 0, H + .045), (x0 - .06, 0, H + .10), .008)
            b.box("DRIP TRAY", "steel_worn", x0 + .22, L / 2 - .06, -.16, .16, z + .056, z + .066, .002)
        with b.on("head"):
            b.rod("HEAD PLATE", "dark", (.0, 0, 0), (.012, 0, 0), .105)
            b.rod("HEAD SHAFT", "steel_worn", (-.20, 0, 0), (0, 0, 0), .040)
            for k in range(4):
                a = math.radians(45 + 90 * k)

                def arm():
                    b.box("HOLD ARM", "steel_worn", .012, .022, -.017, .017, .045, .215, .002)
                    b.rod("HOLD SLEEVE", "dark", (.012, 0, .20), (.135, 0, .20), .015)
                    if b.near:
                        b.rod("HOLD BOLT", "zinc", (.0, 0, .08), (.036, 0, .08), .009, 6)
                        b.rod("ENGINE BOLT", "zinc", (.135, 0, .20), (.165, 0, .20), .006)
                b.turned(K.at(0, 0, 0, K.rx(a)), arm)
            if self.sp["engine"] == "block":
                self._engine(b)
            if b.near:
                b.rod("TURN HANDLE", "zinc", (-.17, -.24, 0), (-.17, .24, 0), .010)

    def _engine(self, b):
        """A plain four-cylinder engine, held at its flywheel end; the gearbox's flange looks to the stand."""
        x0, x1 = .165, .63
        b.rod("BELL FLANGE", "cast", (x0, 0, .02), (x0 + .025, 0, .02), .205, None, .002)
        b.box("BLOCK", "cast", x0 + .02, x1, -.125, .125, -.10, .16, .012)
        b.box("HEAD", "alu", x0 + .03, x1 - .01, -.115, .115, .163, .255, .008)
        b.box("VALVE COVER", "dark", x0 + .04, x1 - .02, -.085, .085, .257, .315, .022)
        b.box("SUMP", "dark", x0 + .03, x1 - .015, -.105, .105, -.20, -.103, .025)
        if not b.near:
            return
        b.box("SUMP RIM", "cast", x0 + .022, x1 - .005, -.120, .120, -.106, -.098, .002)
        b.rod("FLYWHEEL", "steel_worn", (x0 - .012, 0, 0), (x0, 0, 0), .115)
        for k in range(4):
            x = x0 + .085 + k * .105
            b.tube("EXHAUST", "cast", [(x, .11, .205), (x, .165, .195), (x + (1.5 - k) * .03, .19, .12), (x0 + .24, .19, .02)], .017, 8 if b.close else 6, spline=4)
            b.rod("INLET", "alu", (x, -.11, .215), (x, -.20, .245), .022, 14 if b.close else 7)
        b.rod("PLENUM", "alu", (x0 + .05, -.215, .25), (x1 - .03, -.215, .25), .038, 18 if b.close else 9, .006)
        for (y, z, r, m) in ((0, -.02, .078, "steel_worn"), (.075, .115, .045, "alu"), (-.085, .09, .038, "steel_worn")):
            b.turn("PULLEY", m, [(0, -.014), (r, -.014), (r, -.009), (r * .9, -.004), (r * .9, .004), (r, .009), (r, .014), (0, .014)], (x1 + .032, y, z), (1, 0, 0), 28 if b.close else 14)
        b.rod("OIL FILTER", "red", (x0 + .27, -.12, -.03), (x0 + .27, -.215, -.045), .038, 18 if b.close else 9, .005)
        b.rod("OIL CAP", "black", (x1 - .10, 0, .314), (x1 - .10, 0, .335), .024, 12 if b.close else 7)
        if b.close:
            for x in np.linspace(x0 + .07, x1 - .05, 5):
                for y in (-.10, .10):
                    b.bolts([(x, y * .72, .315 - .012)], "z", .006, .008)
            for x in np.linspace(x0 + .06, x1 - .06, 3):
                b.rod("CORE PLUG", "zinc", (x, .124, .02), (x, .127, .02), .022, 16)

    def takes(self):
        return {"how": "point", "load": self.load, "low": self.low, "high": self.high, "at": (-self.n["long"] / 2 + .33, 0.0)}


KIND = Kind("engine_stand", "Engine stand", "beside", SIZES, EngineStand, "450", (Choice("engine", "On it", (("none", "Nothing"), ("block", "An engine"))),), (Number("turned", "Head turned", 0.0, -180.0, 180.0, "°"),), (), "RAL 3020")
