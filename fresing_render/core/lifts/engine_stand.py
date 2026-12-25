"""Engine stand: a frame on wheels with a turning head whose four arms hold an engine or a gearbox (``turned`` = how far)."""
from __future__ import annotations

import math

from . import Kind, Lift, Number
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
            if b.near:
                b.rod("TURN HANDLE", "zinc", (-.17, -.24, 0), (-.17, .24, 0), .010)

    def takes(self):
        return {"how": "point", "load": self.load, "low": self.low, "high": self.high, "at": (-self.n["long"] / 2 + .33, 0.0)}


KIND = Kind("engine_stand", "Engine stand", "beside", SIZES, EngineStand, "450", (), (Number("turned", "Head turned", 0.0, -180.0, 180.0, "°"),), (), "RAL 3020")
