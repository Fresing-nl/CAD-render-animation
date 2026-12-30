"""Fog lamps and what stands in their place (task 0903b): round, square, a row of LEDs, one that also lights the bend, a cover without a lamp. Each fills the outline the bumper leaves."""
from __future__ import annotations

import numpy as np

from ..slots import Part
from ..spec import Field, Option
from ._draw import FORE, Draw, bars, blocks, circle, cross, cup, inset, rbox, revolve, ring, rounded, rect, soft

ASKS = ("outline", "bow", "lean")
RIM = Field("rim", "Edge", (Option("black", "Black", 3), Option("chrome", "Chrome"), Option("body", "As the cab")))


def pocket(v, deep=.075, floor="gloss"):
    d = Draw(v)
    reg = d.region()
    d.put(cup("FOG LAMP POCKET", "black", reg, deep, .006, floor, .003))
    d.put(soft("FOG LAMP EDGE", v.rim, ring(reg, .012), .009, .03, .004))
    return d


def lens(d, a, b, r, out):
    """The bulged glass over a round lamp."""
    if d.v.near:
        d.fix(revolve("FOG LAMP GLASS", "lens_glass", [(0, .012), (r * .55, .009), (r * .9, .001), (r * .9, -.004)], 20, "x"), at=(a, b), out=out, lamp=("fog.L", "lens"))


def round_(v):
    """One round lamp with its reflector, two short blades beside it."""
    d = pocket(v)
    r = .40 * d.high
    a, b = d.share(.60, .5)
    d.bowl("fog.L", "front_fog", (a, b), r, False, -.020, .6, "FOG LAMP")
    lens(d, a, b, r, -.018)
    a0 = d.share(.06, .5)[0]
    d.put(blocks("FOG LAMP BLADE", "black", [((a0 + a - r - .012) / 2, b + k * .26 * d.high) for k in (-1, 0, 1)], (.030, max(.02, a - r - .012 - a0), .008), -.025, .002))
    return d.done()


def square(v):
    """Two square lamps side by side, each with its ribbed glass."""
    d = pocket(v)
    s = min(.72 * d.high, .40 * d.wide)
    at = [d.share(u, .5) for u in (.27, .73)]
    d.put(blocks("FOG LAMP HOUSING", "chassis", at, (.045, s, s), -.046, .008, 2))
    d.glow("fog.L", "front_fog", d.put(blocks("FOG LAMP SOURCE", "reflector" if v.near else "white_lamp", at, (.006, s * .84, s * .84), -.022, .002, 1)))
    if v.near:
        d.put([blocks("FOG LAMP GLASS", "lens_glass", [(a, b + k * s * .20)], (.010, s * .82, s * .17), -.016, .004, 1) for a, b in at for k in (-2, -1, 0, 1, 2)], lamp=("fog.L", "lens"))
    return d.done()


def row(v):
    """A slim row of LEDs behind one clear bar."""
    d = pocket(v, floor="black")
    s = min(.42 * d.high, .145 * d.wide)
    at = [d.share(u, .5) for u in (.14, .32, .50, .68, .86)]
    d.put(blocks("FOG LAMP CELL", "gloss", at, (.040, s * 1.16, s * 1.16), -.044, .005, 1))
    d.glow("fog.L", "front_fog", d.put(blocks("FOG LAMP SOURCE", "white_lamp", at, (.006, s * .74, s * .74), -.022, .002, 1)))
    d.put(soft("FOG LAMP GLASS", "clear", inset(d.region(), -.016), -.006, .008, .003))
    d.put(bars("FOG LAMP BLADE", v.rim if v.rim != "body" else "black", d.outline, [d.b0 + q * d.high for q in (.16, .84)], [(-.03, -.003), (.0, -.003), (.0, .003), (-.03, .003)], short=.018))
    return d.done()


def corner(v):
    """A fog lamp and, at its outer end, a lamp turned to the side that lights the bend."""
    d = pocket(v)
    r = .36 * d.high
    a, b = d.share(.27, .5)
    d.bowl("fog.L", "front_fog", (a, b), r, True, -.018, .7, "FOG LAMP")
    p, w = d.share(.72, .5), min(.36 * d.wide, .10)
    c, s = np.cos(np.radians(38)), np.sin(np.radians(38))
    T = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
    d.fix(rbox("FOG LAMP CORNER HOUSING", "chassis", (.040, w, .66 * d.high), (-.018, 0, 0), .006, 1), at=p, out=-.034, turn=T)
    g = d.fix(rbox("FOG LAMP CORNER SOURCE", "reflector" if v.near else "white_lamp", (.006, w * .86, .54 * d.high), (.004, 0, 0), .002, 1), at=p, out=-.034, turn=T)
    from ._draw import lamp_over, tagged
    tagged(g, "bend.L", "source" if v.near else "face")
    d.lamps.append(lamp_over("bend.L", "front_fog", g, aim=(c, s, 0)))
    if v.near:
        d.fix([rbox("FOG LAMP GLASS", "lens_glass", (.008, w * .20, .54 * d.high), (.010, k * w * .22, 0), .003, 1) for k in (-1.5, -.5, .5, 1.5)], at=p, out=-.034, turn=T)
    return d.done()


def blank(v):
    """No lamp: a cover with three pressed lines in its place."""
    d = Draw(v)
    reg = d.region()
    d.put(soft("FOG LAMP COVER", "black" if v.rim == "chrome" else "grey" if v.rim == "black" else "body", inset(reg, -.002), -.004, .03, .006))
    d.put(bars("FOG LAMP COVER RIB", "chrome" if v.rim == "chrome" else "black", d.outline, [d.b0 + q * d.high for q in (.3, .5, .7)], [(-.008, -.004), (.002, -.002), (.002, .002), (-.008, .004)], short=.022))
    return d.done()


FOG = dict(slot="foglamps", asks=ASKS, fits=("truck", "now"), wide=(.16, .45), high=(.08, .26), fields=(RIM,))
MODULES = (
    Part("fog_round", "Round", round_, **FOG, weight=2),
    Part("fog_square", "Square", square, **FOG, weight=1.5),
    Part("fog_row", "Row of LEDs", row, **FOG, weight=2, ages=("now", "new")),
    Part("fog_corner", "With cornering lamp", corner, **FOG, weight=1.5, ages=("now", "new")),
    Part("fog_blank", "Cover, no lamp", blank, **FOG, weight=1),
)
