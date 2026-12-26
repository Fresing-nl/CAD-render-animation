"""The hatch under the windscreen (task 0903b): the painted panel round the upper grille with the badge. Smooth, folded, or closed without a grille."""
from __future__ import annotations

import numpy as np

from ..slots import Part
from ._draw import Draw, added, badge_at, colours, cross, inset, rounded, slab, smoothstep, soft, sym, upright, PAINT                                   # noqa: F401
from ..spec import Field, Option

ASKS = ("outline", "bow", "lean", "holes")
FACE = Field("band", "Upper band", (Option("body", "As the cab", 3), Option("gloss", "Shiny black"), Option("grey", "Plastic grey")))


def top(d):
    """The height of the grille's upper edge."""
    return max((float(np.asarray(o, float)[:, 1].max()) for i, o in d.v.holes if i == "grille"), default=d.b0 + .5 * d.high)


def smooth(v):
    """One calm shell; a soft hollow runs across it over the grille, a thin shadow line under the screen."""
    d = Draw(v)
    d.deepest = -.10
    t = top(d)
    line = d.b1 - .045
    m = (t + line) / 2
    over = lambda a, b: -.009 * np.exp(-((b - m) / (.30 * (line - t))) ** 2) * smoothstep((1.05 - np.abs(a)) / .25)                 # noqa: E731
    reg = inset(d.region(d.holes(.004)), -.003)
    d.put(soft("HATCH", "body", reg ^ slab(-9, line - .003), .0, .08, .010), over=over)
    d.put(soft("HATCH BAND", v.band, reg ^ slab(line + .003, 9), -.002, .08, .008))
    room = line - t
    badge_at(d, 0, m, min(.12, .72 * room), .0, over)
    return d.done()


def folded(v):
    """Folded: two lines run up and out from the grille's corners, the middle between them stands forward; a band over the whole width carries the badge."""
    d = Draw(v)
    d.deepest = -.10
    t = top(d)
    band = d.b1 - min(.15, .55 * (d.b1 - t))
    w = lambda b: .60 * d.a1 + .22 * d.a1 * (b - d.b0) / d.high                                                        # noqa: E731
    over = lambda a, b: .016 * smoothstep((w(b) - np.abs(a)) / .035 + .5) - .012 * smoothstep((b - band) / .012 + .5)     # noqa: E731
    reg = inset(d.region(d.holes(.004)), -.003)
    d.put(soft("HATCH", "body", reg ^ slab(-9, band - .002), .0, .09, .010), over=over)
    d.put(soft("HATCH BAND", v.band, reg ^ slab(band + .002, 9), .002, .09, .008), over=over)
    badge_at(d, 0, (band + d.b1) / 2, min(.12, .74 * (d.b1 - band)), .002, over)
    return d.done()


def shut(v):
    """Without an upper grille: a smooth shield from side to side with one long pressed blade, for the electric truck."""
    d = Draw(v)
    d.deepest = -.10
    z = d.b0 + .50 * d.high
    shield = sym(rounded([(0, d.b0 + .07), (.74 * d.a1, d.b0 + .07), (.80 * d.a1, z + .02), (.76 * d.a1, d.b1 - .10), (0, d.b1 - .10)], [0, .06, .06, .06, 0], 5))
    from .bumpers_long import _in
    over = lambda a, b: -.014 * smoothstep(_in(shield, a, b) / .020)                                                   # noqa: E731
    d.put(soft("HATCH", "body", inset(d.region(), -.003), .0, .08, .010), over=over)
    d.put(soft("HATCH SHIELD", v.band if v.band != "body" else "body", inset(cross(shield), -.030), .002, .012, .005), over=over)
    b = d.b0 + .30 * d.high
    d.put(soft("HATCH BLADE", "alu", sym(rounded([(0, b), (.60 * d.a1, b), (.63 * d.a1, b + .016), (0, b + .016)], [0, .004, .004, 0], 3)), .010, .02, .004), over=over)
    badge_at(d, 0, d.b0 + .62 * d.high, .13, .002, over)
    return d.done()


HATCH = dict(slot="hatch", asks=ASKS, fits=("truck",), wide=(2.1, 2.6), high=(.5, 1.1), fields=(FACE,))
MODULES = (
    Part("hatch_smooth", "Smooth", smooth, **HATCH, weight=2),
    Part("hatch_folded", "Folded", folded, **HATCH, weight=2),
    Part("hatch_shut", "Closed, without a grille", shut, **HATCH, weight=.4, openings={"grille": None}),
)
