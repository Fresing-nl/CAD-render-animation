"""Upper and lower grilles (task 0903b): what fills the mouth of the hatch and of the bumper. Blades, honeycomb, uprights, a punched steel plate; closed for the electric truck; a winter
cover. Every pattern is ours. One drawing fills whatever outline the cab has."""
from __future__ import annotations

import math

import numpy as np

from ..slots import Part
from ..spec import Field, Option
from ._draw import Draw, bars, cup, honeycomb, inset, posts, rect, ring, rod, rounded, slab, slotted, soft, studs

ASKS = ("outline", "bow", "lean")
COLOUR = Field("colour", "Colour", (Option("black", "Black", 3), Option("chrome", "Chrome edges"), Option("body", "As the cab")))
WING = [(-.050, -.006), (-.010, -.011), (.004, -.008), (.008, .0), (.004, .008), (-.010, .010), (-.050, .004)]          # a blade: (out, up)


def mouth(v, name, deep=.095, frame=.020, out=.012):
    """The recess, its dark floor and the frame round it."""
    d = Draw(v)
    reg = d.region()
    d.tint = {"black": "black", "chrome": "chrome", "body": "body"}[v.colour]
    d.put(cup(name, "black", reg, deep, .006, "dark", .002))
    d.put(soft(name + " FRAME", "body" if v.colour == "body" else "gloss", ring(reg, frame), out, .035, .006))
    if v.colour == "chrome":
        d.put(soft(name + " EDGE", "chrome", ring(reg, .007, frame - .002), out + .003, .02, .003))
    return d, inset(reg, -frame + .002)


def core(d, name, at=-.085):
    """The radiator behind: fine fins."""
    if d.v.close:
        d.put(bars(name + " RADIATOR", "steel", d.outline, np.arange(d.b0 + .03, d.b1 - .02, .022), [(-.003, -.002), (.003, -.002), (.003, .002), (-.003, .002)], short=.03), over=lambda a, b: at)


def blades(name, n, w=1.0):
    """Wide lying blades of an aerofoil's section, further apart towards the top."""
    def make(v):
        d, _r = mouth(v, name)
        core(d, name)
        q = np.linspace(0, 1, n + 2)[1:-1] ** .92
        sec = np.asarray(WING) * [1, w * (1 if v.near else .8)]
        d.put(bars(name + " BLADE", "black" if v.colour == "body" else "gloss", d.outline, d.b0 + q * d.high, sec, short=.010))
        if v.colour == "chrome":
            d.put(bars(name + " BLADE EDGE", "chrome", d.outline, d.b0 + q * d.high, [(.004, -.003 * w), (.010, -.003 * w), (.010, .003 * w), (.004, .003 * w)], short=.022))
        d.put([posts(name + " STAY", "black", d.outline, [k * .30 * d.wide for k in (-1, 1)], [(-.060, -.005), (-.03, -.005), (-.03, .005), (-.060, .005)], .01)] if v.near else [])
        return d.done()
    return make


def pitch(v, region, share):
    """How big a cell may be so that all of them stay within the level's triangles: ``share`` = a cell's area by its size squared."""
    return max(.050, math.sqrt(region.area() / (share * v.pick(250, 105, 40))))


def thick(v, deep, r):
    """(how deep, how round) a plate of cells is at this level: from 5 m on its holes have no walls to be seen."""
    return (deep, r) if v.close else (0.0, 0.0)


def comb(name, flat=.72):
    """A pressed honeycomb, its cells wider than high."""
    def make(v):
        d, r = mouth(v, name)
        cell = pitch(v, r, .866 * flat)
        d.put(soft(name + " COMB", "black" if v.colour != "body" else "gloss", honeycomb(r, cell, .16 * cell, flat), -.006, *thick(v, .022, .002)))
        core(d, name)
        z = d.b0 + .5 * d.high
        d.put(bars(name + " BAR", d.tint if v.colour != "black" else "gloss", d.outline, [z], [(-.012, -.013), (.004, -.012), (.009, 0), (.004, .012), (-.012, .013)], short=.012))
        return d.done()
    return make


def uprights(name, pitch=.082):
    """Stout upright slats that lean out from the middle, a bar across them."""
    def make(v):
        d, _r = mouth(v, name)
        core(d, name)
        n = int(d.wide / pitch / 2) if v.near else 5
        ys = [(i + .5) * d.wide / 2 / n for i in range(n)]
        sec = [(-.060, -.006), (.0, -.012), (.006, -.006), (.006, .006), (.0, .012), (-.060, .006)]
        d.put(posts(name + " SLAT", "black", d.outline, [k * y for y in ys for k in (1, -1)], sec, .008))
        d.put(bars(name + " BAR", d.tint if v.colour != "black" else "gloss", d.outline, [d.b0 + q * d.high for q in (.30, .70)], [(-.02, -.007), (.010, -.006), (.012, .0), (.010, .006), (-.02, .007)], short=.012))
        return d.done()
    return make


def punched(name, tall=.40):
    """A steel plate with rows of slanted slots, bolted in: it takes a stone."""
    def make(v):
        d, r = mouth(v, name)
        w = pitch(v, r, tall)
        d.put(soft(name + " PLATE", {"black": "chassis", "chrome": "alu", "body": "body"}[v.colour], slotted(r, (w, tall * w), .13 * w, .7), -.002, *thick(v, .014, .002)))
        core(d, name)
        if v.near:
            at = [d.share(u, w) for u in (.04, .35, .65, .96) for w in (.10, .90)]
            d.put(studs(name + " BOLT", "steel", at, .008, .008))
        return d.done()
    return make


def closed(name):
    """No air: a smooth panel with a row of thin lines, one bright blade across. For the electric truck."""
    def make(v):
        d = Draw(v)
        r = inset(d.region(), -.003)
        mat = {"black": "gloss", "chrome": "gloss", "body": "body"}[v.colour]
        z = d.b0 + .62 * d.high
        d.put(soft(name + " PANEL", mat, r - slab(z - .014, z + .014), .0, .035, .008))
        d.put(soft(name + " GROOVE", "black", r ^ slab(z - .016, z + .016), -.014, .015, 0))
        d.put(bars(name + " BLADE", "chrome" if v.colour == "chrome" else "alu", d.outline, [z], [(-.014, -.006), (-.004, -.006), (.0, 0), (-.004, .006), (-.014, .006)], short=.012))
        if v.near:
            lines = [d.b0 + q * d.high for q in (.16, .27, .38)]
            d.put(bars(name + " LINE", "black" if mat == "body" else "chassis", d.outline, lines, [(-.004, -.003), (.0015, -.003), (.0015, .003), (-.004, .003)], short=.10))
        return d.done()
    return make


def winter(name):
    """A quilted cover over the grille against the cold, held by studs, a flap in the middle rolled half up."""
    def make(v):
        d, r = mouth(v, name)
        flap = rounded(rect(-.23 * d.wide, d.b0 + .18 * d.high, .23 * d.wide, d.b0 + .80 * d.high, 0), .02, 4)
        puff = lambda a, b: .007 * np.abs(np.sin(np.pi * a / .125)) * np.abs(np.sin(np.pi * (b - d.b0) / max(.09, d.high / 3)))         # noqa: E731
        d.put(soft(name + " COVER", "rubber" if v.colour != "body" else "body", r - m_(flap), .010, .018, .006), over=puff if v.near else None)
        z1 = d.b0 + .80 * d.high
        d.put(rod(name + " COVER ROLL", "rubber" if v.colour != "body" else "body", [(-.225 * d.wide, z1), (.225 * d.wide, z1)], .020, .016, 10))
        d.put(bars(name + " BLADE", "gloss", d.outline, [d.b0 + q * d.high for q in (.34, .56)], WING, short=.010))
        if v.near:
            d.put([soft(name + " COVER STRAP", "black", rect(k * .13 * d.wide - .010, z1 - .030, k * .13 * d.wide + .010, z1 + .032, 0), .040, .012, .003) for k in (1, -1)])
            at = [d.share(u, w) for u in (.03, .2, .8, .97) for w in (.12, .88)]
            d.put(studs(name + " COVER STUD", "chrome", at, .008, .024, 8))
        return d.done()
    return make


def m_(o):
    from ._draw import cross
    return cross(o)


UP = dict(slot="grille", asks=ASKS, fits=("truck", "now"), wide=(1.2, 2.2), high=(.2, .6), fields=(COLOUR,))
LOW = dict(slot="intake", asks=ASKS, fits=("truck", "now"), wide=(1.0, 2.0), high=(.2, .6), fields=(COLOUR,))
E_ = (Option("black", "Shiny black", 2), Option("chrome", "Chrome blade"), Option("body", "As the cab", 2))
SHUT = (Field("colour", "Colour", E_),)
MODULES = (
    Part("grille_blades", "Wide blades", blades("GRILLE", 4, 1.35), **UP, weight=2),
    Part("grille_comb", "Honeycomb", comb("GRILLE"), **UP, weight=2),
    Part("grille_upright", "Upright slats", uprights("GRILLE"), **UP, weight=1.5),
    Part("grille_punched", "Punched steel", punched("GRILLE"), **UP, weight=1),
    Part("grille_closed", "Closed, for the electric truck", closed("GRILLE"), **{**UP, "fields": SHUT}, weight=.4),
    Part("grille_winter", "Winter cover", winter("GRILLE"), **UP, weight=.2),
    Part("low_blades", "Wide blades", blades("INTAKE", 3, 1.6), **LOW, weight=2),
    Part("low_comb", "Honeycomb", comb("INTAKE", .66), **LOW, weight=2),
    Part("low_punched", "Punched steel", punched("INTAKE"), **LOW, weight=1.5),
    Part("low_closed", "Closed, for the electric truck", closed("INTAKE"), **{**LOW, "fields": SHUT}, weight=.4),
    Part("low_winter", "Winter cover", winter("INTAKE"), **LOW, weight=.2),
)
