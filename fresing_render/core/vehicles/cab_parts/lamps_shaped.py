"""Headlamps for any opening from 0.3 to 0.6 m wide (task 0883c): round lamps in a housing, square blocks with a line of light."""
from __future__ import annotations

import numpy as np

from ..slots import Part
from ..truck_frame import Field, Option
from ._shaped import Face, cross, rect

ASKS = ("outline", "bow", "lean")


def _inside(outline, d):
    return max(cross(outline).offset(-d).to_polygons(), key=len)


def _housing(f, depth, floor, rim="black"):
    f.well("HEAD LAMP", f.v.outline, depth, floor, "bezel", shrink=.08)
    if f.near:
        f.rim("HEAD LAMP RIM", rim, _inside(f.v.outline, .006), [(-.030, -.006), (.001, -.006), (.004, .000), (.001, .006), (-.030, .006)])
        p = f.plate("HEAD LAMP COVER", "clear", _inside(f.v.outline, .008), out=.001, thick=.004, r=0)
        p.T = p.T[p.N[p.T].mean(1)[:, 0] > .02]                               # its outer face only: looked at along it, two faces go black


def _box(outline):
    """The largest upright box round the outline's middle that lies in it, nearly."""
    P = np.asarray(outline)
    (a0, b0), (a1, b1) = P.min(0), P.max(0)
    return a0, b0, a1, b1


def rounds(v):
    """Two round lamps, each in a ring of its own, the indicator beside or under them."""
    f = Face(v)
    a0, b0, a1, b1 = _box(v.outline)
    w, h = a1 - a0, b1 - b0
    bright = v.housing == "bright"
    _housing(f, .080, "chrome" if bright else "dark", "chrome" if bright else "black")
    if w > 1.7 * h:                                                          # all in a row
        r = min(h * .38, w * .125)
        x = [a0 + w * q for q in (.18, .47, .74)]
        spots = (("main.L", "main", x[0], (b0 + b1) / 2, r, False), ("dipped.L", "dipped", x[1], (b0 + b1) / 2, r, True), ("turn_front.L", "indicator", x[2], (b0 + b1) / 2, r * .80, False))
        ring = [(a0 + w * .47 + 1.20 * r * np.cos(t), (b0 + b1) / 2 + 1.20 * r * np.sin(t)) for t in np.linspace(.75 * np.pi, 2.25 * np.pi, f.v.pick(17, 9, 3))]
        rods = (("position.L", "front_position", ring, .005, .012, "white_lamp"),)
    else:
        r = min(h * .23, w * .23)
        spots = (("dipped.L", "dipped", a0 + w * .29, b0 + h * .62, r, True), ("main.L", "main", a0 + w * .29 + 2.25 * r, b0 + h * .64, r * .86, False))
        ring = [(a0 + w * .29 + 1.22 * r * np.cos(t), b0 + h * .62 + 1.22 * r * np.sin(t)) for t in np.linspace(.65 * np.pi, 2.0 * np.pi, f.v.pick(17, 9, 3))]
        rods = (("position.L", "front_position", ring, .005, .012, "white_lamp"), ("turn_front.L", "indicator", [(a0 + w * .16, b0 + h * .15), (a0 + w * .50, b0 + h * .13), (a1 - w * .18, b0 + h * .13)], .012, .016, "lens_amber"))
    for name, kind, a, b, q, lens in spots:
        f.round("INDICATOR" if kind == "indicator" else "HEAD LAMP", name, kind, a, b, q, .034, lens)
        if f.near:
            t = np.linspace(0, 2 * np.pi, f.v.pick(25, 13, 8))[:-1]
            f.rim("HEAD LAMP RING", "gloss" if not bright else "bezel", np.stack([a + (q + .010) * np.cos(t), b + (q + .010) * np.sin(t)], 1), [(-.060, -.005), (.002, -.005), (.005, .000), (.002, .005), (-.060, .005)], -.018)
    for name, kind, line, q, back, mat in rods:
        f.rod(name, kind, line, q, back, mat)
    return f.done()


def blocks(v):
    """Four square lenses in a row on a dark ground, a line of light under them, the indicator over them."""
    f = Face(v)
    a0, b0, a1, b1 = _box(v.outline)
    w, h = a1 - a0, b1 - b0
    _housing(f, .052, "dark", "gloss")
    n, x0, x1 = 4, a0 + w * .09, a1 - w * .12
    s = min((x1 - x0) / n, h * .52)
    mid = b0 + h * .52
    for k in range(n):
        y = x0 + (x1 - x0) * (k + .5) / n
        name, kind = (("main.L", "main"), ("main.L", "main"), ("dipped.L", "dipped"), ("dipped.L", "dipped"))[k]
        q = s * .42
        o = rect(y - q, mid - q, y + q, mid + q, q * .30, 3)
        if f.near:
            f.rim("HEAD LAMP BLOCK", "bezel", o, [(-.036, -.004), (.000, -.004), (.004, .000), (.000, .004), (-.036, .004)], -.008)
        from ..parts import lamp_over, tagged
        lens = f.plate("HEAD LAMP LENS", "lens_glass" if f.near else "reflector", [(y + (c - y) * .90, mid + (d - mid) * .90) for c, d in o], out=-.018, thick=.010, r=.005)
        tagged(lens, name, "lens" if f.near else "face")
        if f.near:
            src = f.plate("HEAD LAMP SOURCE", "white_lamp", rect(y - q * .55, mid - q * .28, y + q * .55, mid + q * .28, 0), out=-.029, thick=.004, r=0)
            tagged(src, name, "source")
        if k in (0, 2):
            got = [lens]
        else:
            f.lamps.append(lamp_over(name, kind, got + [lens]))
    f.rod("drl.L", "daytime", [(x0, b0 + h * .15), ((x0 + x1) / 2, b0 + h * .13), (x1, b0 + h * .16)], .008, .012)
    f.rod("position.L", "front_position", [(a1 - w * .06, b0 + h * .26), (a1 - w * .06, b1 - h * .26)], .006, .010, name="POSITION LIGHT")
    f.rod("turn_front.L", "indicator", [(x0 + w * .05, b1 - h * .15), (x1, b1 - h * .16)], .009, .013, "lens_amber", "INDICATOR LINE")
    return f.done()


MODULES = (
    Part("twin_rounds", "Round lamps", rounds, slot="headlamps", asks=ASKS, wide=(.30, .62), high=(.17, .5), fits=("truck",), weight=3,
         fields=(Field("housing", "Housing", (Option("dark", "Dark"), Option("bright", "Bright"))),)),
    Part("lamp_blocks", "Four square blocks", blocks, slot="headlamps", asks=ASKS, wide=(.30, .62), high=(.17, .5), fits=("truck",), weight=3, ages=("now", "new")),
)
