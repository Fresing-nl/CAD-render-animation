"""Steps to the door (task 0903b): the well and its treads – plastic, aluminium, chequer plate – and light in it if wanted."""
from __future__ import annotations

import numpy as np

from ..slots import Part
from ..spec import Field, Option
from ._draw import Draw, blocks, cross, cup, inset, m3, rbox, rect, ring, rounded, soft, span, studs, tube

ASKS = ("outline", "bow", "lean")
LIT = Field("lit", "Light", (Option("no", "None", 3), Option("yes", "Lit")))
TRIM = Field("trim", "Frame", (Option("black", "Black", 3), Option("body", "As the cab"), Option("alu", "Aluminium")))


def stairs(kind):
    def make(v):
        d = Draw(v, "side")
        reg = d.region()
        d.put(cup("STEP WELL", "black", reg, .30, .006, "black", .002))
        d.put(soft("STEP FRAME", v.trim, ring(reg, .018), .014, .04, .005))
        w, mid = d.wide - .036, (d.a0 + d.a1) / 2
        for i, b in enumerate((d.b0 + .060, d.b0 + .56 * d.high)):
            deep = .235 - .03 * i
            x = -.012 - deep / 2 - .018 * i
            if kind == "plastic":
                d.put(blocks("STEP", "grey", [(mid, b)], (deep, w, .034), x, .010, 2))
                if v.near:
                    d.put([rbox("STEP GRIP", "black", (deep - .04, .010, .008), (x, a, b + .019), .003 if v.close else 0, 1) for a in np.linspace(mid - w / 2 + .03, mid + w / 2 - .03, v.pick(9, 6, 2))])
            elif kind == "alu":
                d.put(blocks("STEP", "alu", [(mid, b)], (.014, w, .040), x + deep / 2, .004, 1), blocks("STEP", "alu", [(mid, b)], (.010, w, .036), x - deep / 2, .003, 1))
                d.put([rbox("STEP", "alu", (deep, .007, .030), (x, a, b), 0, 0) for a in np.linspace(mid - w / 2 + .01, mid + w / 2 - .01, v.pick(11, 8, 3))])
                if v.near:
                    d.put([rbox("STEP", "alu", (.010, w, .008), (x + k * deep, mid, b + .017), 0, 0) for k in (-.22, .04, .28)])
            else:
                d.put(blocks("STEP", "alu", [(mid, b)], (deep, w, .008), x, .002, 1), blocks("STEP", "alu", [(mid, b - .014)], (.008, w, .036), x + deep / 2, .002, 1))
                if v.near:                                                     # the raised lozenges, every other one turned
                    n, m = v.pick(8, 5, 0), v.pick(5, 3, 0)
                    c, s = np.cos(np.radians(45)), np.sin(np.radians(45))
                    for i_ in range(n):
                        for j in range(m):
                            k = 1 if (i_ + j) % 2 else -1
                            R = np.array([[c, -k * s, 0], [k * s, c, 0], [0, 0, 1.0]])
                            d.put(rbox("STEP TREAD", "steel", (.034, .009, .005), (0, 0, 0), 0, 0).moved(R, (x + (j - (m - 1) / 2) * deep / (m + .4), mid + (i_ - (n - 1) / 2) * w / (n + .4), b + .006)))
            if v.close:
                tabs = [(mid+k*(w/2-.024), b-.019) for k in (-1, 1)]
                d.put(blocks("STEP ANGLE", "chassis", tabs, (.297-deep/2, .034, .012),
                             (-.299+x)/2, .003, 1),
                      blocks("STEP FLANGE", "steel", tabs, (.011, .046, .066), -.29, .004, 1))
                d.put([p.moved(t=(-.285, 0, 0)) for p in studs("STEP BOLT", "steel",
                       [(a, h-.019) for a, h in tabs], .007, .006)])
            if v.lit == "yes" and i == 0:
                if v.close:
                    d.put(tube("STEP LIGHT LEAD", "rubber", [(-.285, mid, d.b1-.045),
                              (-.291, mid+.08, d.b1-.06), (-.316, mid+.08, d.b1-.06)], .003, 6))
                a = mid
                g = d.put(rbox("STEP LAMP", "white_lamp", (.006, .60 * w, .012), (-.285, a, d.b1 - .045), .002, 1))
                d.glow("step.L", "cab", g)
                d.lamps[-1] = _aimed(d.lamps[-1])
        return d.done()
    return make


def _aimed(p):
    from dataclasses import replace
    return replace(p, aim=(0.0, .5, -.87))


STEP = dict(version=2, slot="steps", asks=ASKS, fits=("truck", "now"), wide=(.24, .60), high=(.35, .60), fields=(LIT, TRIM))
MODULES = (
    Part("step_plastic", "Plastic", stairs("plastic"), **STEP, weight=2),
    Part("step_alu", "Aluminium grating", stairs("alu"), **STEP, weight=2),
    Part("step_chequer", "Chequer plate", stairs("chequer"), **STEP, weight=1.5),
)
