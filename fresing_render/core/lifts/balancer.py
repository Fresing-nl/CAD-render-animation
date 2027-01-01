"""Wheel balancer: a cabinet with a shaft, cone and quick nut, a hood that swings over the wheel, a screen and trays for the weights."""
from __future__ import annotations

import math

from . import Kind, Lift, Number
from . import _kit as K

SIZES = {"car": {"label": "cars and vans", "load": 75, "k": 1.0}, "truck": {"label": "trucks", "load": 200, "k": 1.25}}


class Balancer(Lift):
    def setup(self):
        self.k = self.n["k"]
        self.low = self.high = .86

    def nodes(self, h):
        return {"hood": K.at(-.10, .34, .90, K.rx(math.radians(-self.sp["hood"]) * 1.0))}

    def shapes(self, b):
        k = self.k
        b.box("CABINET", "paint", -.42, .42, -.02, .40, .08, .92, .025)
        b.box("CABINET FOOT", "dark", -.40, .40, .0, .38, 0, .08, .006)
        b.box("WEIGHT TRAY", "plastic", -.44, .44, -.04, .42, .92, .945, .008)
        if b.near:
            for i in range(6):
                x = -.38 + i * .13
                b.box("TRAY BOX", "black", x, x + .11, .02, .13, .9452, .946, 0)
                if b.close:
                    for j in range(5):
                        b.box("WHEEL WEIGHT", "zinc", x + .012 + j * .018, x + .024 + j * .018, .035 + (j * 37 % 5) * .008, .07 + (j * 37 % 5) * .008, .946, .953, .002)
            for i, m in enumerate(("steel_worn", "steel_worn", "dark")):                                                    # cones hang at the side
                b.rod("CONE PIN", "zinc", (.42, .10 + i * .11, .62), (.50, .10 + i * .11, .62), .009)
                b.turn("CONE", m, [(.020, 0), (.052 - i * .008, 0), (.030, .045), (.020, .045)], (.425, .10 + i * .11, .62), (1, 0, 0), closed=True)
            b.box("LABEL", "label", -.30, -.02, -.0212, -.020, .70, .80, 0)
        z = .86 - .10
        b.rod("SHAFT HOUSING", "dark", (0, -.02, z), (0, -.10, z), .085)
        b.rod("SHAFT", "steel_worn", (0, -.10, z), (0, -.42 * k, z), .019)
        b.rod("FLANGE", "steel_worn", (0, -.10, z), (0, -.125, z), .115)
        if b.near:
            b.turn("CONE", "steel_worn", [(.020, 0), (.045, 0), (.030, .05), (.020, .05)], (0, -.20, z), (0, 1, 0), closed=True)
            b.rod("QUICK NUT", "plastic", (0, -.30, z), (0, -.35, z), .050)
            for s in (1, -1):
                b.box("NUT WING", "plastic", s * .04, s * .10, -.345, -.305, z - .014, z + .014, .006)
            b.rod("MEASURE ARM", "zinc", (-.24, -.02, z + .02), (-.24, -.14, z + .02), .007)
            b.rod("MEASURE KNOB", "black", (-.24, -.14, z + .02), (-.24, -.165, z + .02), .016)
        # screen on its post
        b.box("SCREEN POST", "dark", -.05, .05, .30, .36, .94, 1.32, .006)
        b.turned(K.at(0, .30, 1.45, K.rx(-.18)), lambda: (b.box("SCREEN", "dark", -.27, .27, -.0, .05, -.18, .18, .012), b.box("SCREEN GLASS", "screen", -.245, .245, -.002, .0, -.135, .160, 0),
                                                          b.box("KEYS", "light_grey", -.10, .10, -.003, .0, -.17, -.145, 0) if b.near else None))
        with b.on("hood"):                                                                                                   # a quarter shell over the wheel
            R, w = .50 * k, .17 * k
            n = 12 if b.close else 7 if b.near else 4
            a = [math.radians(10 + 150 * i / n) for i in range(n + 1)]
            cx, cy, cz = .10, -.34 - .24, z - .90
            o = [(cx + R * math.cos(t), cz + R * math.sin(t)) for t in a]
            o += [(cx + (R - .008) * math.cos(t), cz + (R - .008) * math.sin(t)) for t in reversed(a)]
            b.plate("HOOD", "plastic", o, K.SIDE, cy - w, cy + w, .001)
            for s in (1, -1):
                q = [(cx + (R - .001) * math.cos(t), cz + (R - .001) * math.sin(t)) for t in a] + [(cx + (R - .07) * math.cos(t), cz + (R - .07) * math.sin(t)) for t in reversed(a)]
                b.plate("HOOD RIM", "plastic", q, K.SIDE, cy + s * (w + .001), cy + s * (w - .006), .001)
            b.tube("HOOD BAR", "steel_worn", K.rounded_line([(0, 0, 0), (-.34, 0, .02), (-.40, cy + w, .05)], .08), .016)
            b.rod("HOOD HINGE", "dark", (-.06, 0, 0), (.06, 0, 0), .03)


KIND = Kind("balancer", "Wheel balancer", "beside", SIZES, Balancer, "car", (), (Number("hood", "Hood open", 70.0, 0.0, 80.0, "°"),), (), "RAL 3020")
