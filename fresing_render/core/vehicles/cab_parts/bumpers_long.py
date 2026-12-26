"""Bumpers of long-distance cabs (task 0903b): ``MODULES`` for slots with the tag ``long``. Each follows the round nose, leaves the lamps' and grilles' openings where the cab has them, and
carries the number plate. Built after real ones (``tasks/0903/REF-parts.md``); the lines are ours."""
from __future__ import annotations

import numpy as np

from ..slots import Part
from ..truck_frame import Mount
from ._draw import FORE, Draw, added, bars, colours, inset, m3, plate_at, rect, room_for, rounded, shoulder, slab, smoothstep, soft, studs, sym, upright, cross

ASKS = ("outline", "bow", "lean", "holes")
FINISH = colours("body", "half", "grey", "black")
SIDE = .20                                                                      # how far its ends go back along the cab


def tones(v):
    """(the upper part, the lower part, the lip) of a finish."""
    return {"body": ("body", "body", "black"), "half": ("body", "black", "black"), "grey": ("grey", "grey", "black"), "black": ("black", "black", "black")}[v.colour]


def rims(d, over=None, w=.012, out=.006, mat="black", only=("intake", "foglamps")):
    """A thin frame round the openings: the edge a moulding ends in."""
    for i, o in d.v.holes:
        if i in only:
            d.put(soft("BUMPER RIM", mat, inset(o, w) - inset(o, .0005), out, .05, .003), over=over)


def smooth(v):
    """One quiet shell: an upper face over the whole width, a lower one that stands a hand's breadth forward under a shadow line, a black lip."""
    d = Draw(v)
    d.deepest = -SIDE
    up, low, lip = tones(v)
    line = d.b0 + .47 * d.high
    over = added(shoulder(line - .010, .020, .016, False), lambda a, b: -.05 * smoothstep((d.b0 + .10 - b) / .14))
    open_ = d.holes(.004)
    d.put(soft("BUMPER", up, d.region(open_) ^ slab(line + .003, 9), .0, SIDE, .016), over=over)
    d.put(soft("BUMPER LOWER", low, d.region(open_) ^ slab(d.b0 + .075, line - .003), .0, SIDE, .013), over=over)
    d.put(soft("LOWER LIP", lip, d.region(open_) ^ slab(-9, d.b0 + .070), -.010, SIDE, .012), over=over)
    rims(d, over)
    b = room_for(d, .54, .13, d.b0 + .09, d.b1)
    d.put(soft("PLATE RECESS", low, rounded(rect(-.29, b - .075, .29, b + .075, 0), .02, 4), .004, .01, .003), over=over)
    plate_at(d, 0, b, .004, over)
    return d.done()


def deep(v):
    """A deep lip with a spoiler's edge under it: the lower face runs forward to a blade that stands free at its ends on upright fins."""
    d = Draw(v)
    d.deepest = -SIDE
    up, low, lip = tones(v)
    open_ = d.holes(.004)
    z = d.b0 + .20
    ends = lambda a: 1 - .75 * smoothstep((np.abs(a) - .62 * d.a1) / (.30 * d.a1))                                        # noqa: E731
    over = lambda a, b: .055 * ends(a) * smoothstep((z + .03 - b) / .14) - .012 * smoothstep((b - z - .16) / .03)          # noqa: E731
    d.put(soft("BUMPER", up, d.region(open_) ^ slab(z + .003, 9), .0, SIDE, .016), over=over)
    d.put(soft("BUMPER LOWER", low, d.region(open_) ^ slab(d.b0 + .058, z - .003), .0, SIDE, .012), over=over)
    blade = d.region() ^ slab(-9, d.b0 + .050)
    d.put(soft("LOWER LIP", lip, blade, .022, SIDE + .02, .010), over=over)
    d.put(soft("LOWER LIP EDGE", up if v.colour != "black" else "gloss", d.region() ^ slab(d.b0 + .018, d.b0 + .034), .026, .02, .003), over=over)
    for a in (.36, .60, .84):
        q = a * d.a1
        d.put(*(soft("BUMPER FIN", lip, rect(k * q - .007, d.b0 + .045, k * q + .007, z - .02, 0), .034, .05, .005) for k in (1, -1)), over=over)
    rims(d, over, .014, .010, "gloss")
    b = room_for(d, .54, .13, d.b0 + .07, d.b1)
    plate_at(d, 0, b, .003, over)
    return d.done()


def rough(v):
    """Higher off the ground: the painted face ends well above the road, under it a steel guard leans back towards the axle, held by bolts; a tow eye behind its flap."""
    d = Draw(v)
    d.deepest = -SIDE
    up, low, lip = tones(v)
    open_ = d.holes(.004)
    z = d.b0 + .19
    over = lambda a, b: -.17 * np.clip((z + .008 - b) / (z - d.b0), 0, 1) ** 1.15 + .010 * smoothstep((b - z - .20) / .02)             # noqa: E731
    d.put(soft("BUMPER", up, d.region(open_) ^ slab(z + .19, 9), .0, SIDE, .016), over=over)
    d.put(soft("BUMPER LOWER", "black" if v.colour != "grey" else "grey", d.region(open_) ^ slab(z + .004, z + .186), .0, SIDE, .014), over=over)
    guard = d.region() ^ slab(d.b0 + .004, z - .004)
    mid = guard ^ cross([(-.70, -9), (.70, -9), (.62, 9), (-.62, 9)])
    d.put(soft("SKID PLATE", "alu", mid - _slots(d.b0 + .06, .10), .008, .03, .005), over=over)
    d.put(soft("SKID PLATE BACK", "dark", inset(mid, .004), -.020, .001, 0), over=over)
    d.put(soft("BUMPER GUARD", "black", guard - inset(mid, .008), -.004, .05, .006), over=over)
    if v.close:
        d.put(studs("SKID BOLT", "steel", [(k * a, b) for a, b in ((.10, z - .03), (.34, z - .03), (.58, z - .03)) for k in (1, -1)], .013, .008), over=lambda a, b: over(a, b) + .008)
    rims(d, over, .016, .012, "black")
    b = room_for(d, .54, .13, z + .01, d.b1)
    plate_at(d, 0, b, .002, over)
    b = z + .07
    q = [rounded(rect(k * .40 - .055, b - .05, k * .40 + .055, b + .05, 0), .015, 4) for k in (1, -1)]
    d.put(*(soft("TOW EYE COVER", low if v.colour == "grey" else "black", o, .006, .01, .004) for o in q), over=over)
    return d.done()




def _slots(b, h):
    """Upright slots in a plate, for air."""
    return m3.CrossSection([np.asarray(rounded(rect(a - .02, b - h * .3, a + .02, b + h * .5, 0), .019, 4)) for a in np.linspace(-.42, .42, 7)])


def closed(v):
    """For the electric truck: no air through the bumper. Where the lower grille was one smooth panel with two folds, a slim blade of light grey under it."""
    d = Draw(v)
    d.deepest = -SIDE
    up, low, lip = tones(v)
    open_ = d.holes(.004)
    line, w = d.b0 + .24, .70 * d.a1
    field = sym(rounded([(0, line + .02), (w * .86, line + .02), (w, d.b1 - .10), (w * .97, d.b1 - .035), (0, d.b1 - .035)], [0, .05, .06, .03, 0], 5))
    dip = lambda a, b: -.020 * smoothstep((_in(field, a, b)) / .022)                                                    # noqa: E731
    over = added(dip, shoulder(line - .02, .03, .018, False), lambda a, b: -.04 * smoothstep((d.b0 + .09 - b) / .12))
    d.put(soft("BUMPER", up, d.region(open_) ^ slab(line, 9), .0, SIDE, .016), over=over)
    d.put(soft("BUMPER LOWER", low, d.region(open_) ^ slab(d.b0 + .070, line - .006), .0, SIDE, .013), over=over)
    d.put(soft("LOWER LIP", lip, d.region(open_) ^ slab(-9, d.b0 + .064), -.010, SIDE, .012), over=over)
    m = (line + d.b1) / 2
    for z in (m - .045, m + .055):
        d.put(soft("BUMPER BLADE", "gloss", sym([(0, z), (w * .80, z), (w * .83, z + .014), (0, z + .014)]), .006, .02, .003), over=over)
    rims(d, over, only=("foglamps",))
    b = room_for(d, .54, .13, d.b0 + .08, d.b1)
    plate_at(d, 0, b, .003, over)
    return d.done()


def _in(outline, a, b):
    from ..slots import _beyond
    s = np.broadcast(a, b).shape
    Q = np.stack(np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float)), -1).reshape(-1, 2)
    return -_beyond(outline, Q).reshape(s)


def mount(x, z=.11):
    return lambda v: {"bumper": Mount((x, 0.0, z), FORE, 1.05, .32)}


LONG = dict(slot="bumper", asks=ASKS, fits=("truck", "long"), wide=(2.2, 2.6), high=(.6, 1.05), fields=(FINISH,))
MODULES = (
    Part("smooth", "Smooth", smooth, **LONG, weight=4, mounts=mount(.0)),
    Part("deep_lip", "Deep lip and spoiler", deep, **LONG, weight=2, ahead=lambda v: .07, mounts=mount(.03)),
    Part("rough_road", "High, for rough roads", rough, **LONG, weight=1.5, mounts=mount(.01), gives=("towing_eye",), mass=.03),
    Part("closed_front", "Closed, for the electric truck", closed, **LONG, weight=.5, openings={"intake": None}, mounts=mount(.0)),
)
