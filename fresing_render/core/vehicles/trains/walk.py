"""The end of a locomotive with a hood (task 0905c1): the walkway goes round it, steps go down at both corners between two bent rails, the lamps stand in a housing on each side, the beam below
with a guard in slanting stripes. x = 0 where the hood ends, forward; z from the rail. Sizes: ``tasks/0905/REF-looks.md``."""
from __future__ import annotations

import numpy as np

from .. import machine_kit as M, words
from ..kit import FRONT, SIDE, TOP, rect, revolve, rounded, tube
from ..parts import Lamp, both_sides, bowl, tagged
from ..train_frame import Head
from ._look import LIMITS, Look, drawn, train_lamp
from .body_hood import RAIL, _soft

LONG = .90
WELL = (.050, .680, .560)                        # the steps' room: from, to, how deep into the walkway


@drawn
def walkway(v):
    return _walkway(v)


def striped(outline, name="GUARD", wide=.115, lean=.62):
    """A plate in slanting stripes, yellow and black, in the plane (u, v)."""
    m = M.cross(outline)
    lo, hi = np.min(outline, 0), np.max(outline, 0)
    d = (hi[1] - lo[1]) * lean
    out = []
    for i, x in enumerate(np.arange(lo[0] - d - wide, hi[0] + wide, wide)):
        q = M.cross([(x, lo[1]), (x + wide, lo[1]), (x + wide + d, hi[1]), (x + d, hi[1])]) ^ m
        out += [(name, "tap_yellow" if i % 2 else "blackpaint", p) for p in q.to_polygons() if len(p) > 2]
    return out


def _walkway(v):
    s, w, f, X = Look(v, LIMITS["head"], 0), v.wide / 2, v.floor, LONG
    x0, x1, deep = WELL
    inner = w - deep
    s.boxes += [((X, 2 * w, .25), (X / 2, 0, f - .12)), ((.10, 2 * w, .62), (X - .05, 0, 1.02))]
    s.box("WALKWAY", "chassis", (0, X - .02), (-inner, inner), (f - .16, f - .008), 0, 0)
    s.put(M.slab("WALKWAY PLATE", "tread", rect(0, -inner, X - .015, inner, 0), TOP, f - .010, f, 0))
    s.box("BUFFER BEAM", "chassis", (X - .030, X), (-w + .03, w - .03), (.80, f - .04), .006, v.pick(1, 0, 0))
    s.box("BEAM BACK", "chassis", (.0, X - .03), (.36, .56), (.86, f - .15), 0, 0, both=True)
    n, r = v.pick(12, 7, 5), .0185
    y = w - .035
    hi = f + 1.05
    if v.near:
        steps(s, v, w, f)
        # the outer rail: up from the beam's end, over to the lamps' housing, down to it
        s.both(tube("STEP RAIL", RAIL, _soft([(X - .040, y, .84), (X - .040, y, f + .62), (X - .040, y - .20, hi + .03), (X - .040, .98, hi + .03), (X - .040, .98, f + .60)], .08), r, n))
        s.both(tube("STEP RAIL", RAIL, _soft([(-.045, y, f + .55), (.030, y, f + .55), (.030, y, .58)], .07), r, n), *[M.slab("RAIL CLAMP", RAIL, rect(-.004, z, .034, z + .035, 0), SIDE, w - .055, w - .020, .003, seg=1) for z in (.60, 1.02)],
               M.slab("RAIL FOOT", RAIL, rect(X - .075, y - .035, X - .005, y + .030, .006, 1), TOP, .83, .842, .002, seg=1))
        # along the front: two rails between the housings, a gate's gap in the middle closed by two chains
        for h in (hi, f + .55):
            s.both(tube("END RAIL", RAIL, _soft([(X - .040, .98, h), (X - .040, .34, h), (X - .040, .34, f)] if h == hi else [(X - .040, .62, h), (X - .040, .34, h)], .07), r if h == hi else r * .85, n))
            if h != hi:
                s.put(tube("GATE CHAIN", "chain", [(X - .040, q, h - .02 - .10 * (1 - (q / .32) ** 2)) for q in np.linspace(-.32, .32, v.pick(11, 7, 3))], .0075, v.pick(6, 4, 3)))
        s.put(M.slab("LAMP TRAY", "body", rounded([(X - .30, hi + .055), (X - .30, hi + .043), (X - .04, hi + .012), (X + .045, hi - .055), (X + .050, hi - .045), (X - .035, hi + .030)][::-1], .004, 1), SIDE, -.40, .40, 0))        # between the two rails, for the lamp in the middle
        s.both(M.slab("LAMP TRAY END", "body", [(X - .30, hi + .05), (X - .30, hi - .02), (X - .02, hi - .06), (X + .045, hi - .05), (X - .035, hi + .03)], SIDE, .385, .397, 0))
        lamps(s, v, f, X)
        beam(s, v, w, f, X)
    else:
        for k in (1, -1):
            s.box("STEP", "chassis", (x0, x1), sorted((k * (w - .05), k * (w - .33))), (.52, .56), 0, 0)
            s.box("END RAIL", RAIL, (X - .06, X - .03), sorted((k * .34, k * y)), (hi - .02, hi + .02), 0, 0)
            for q in (.34, y):                                    # its posts, or it hangs in the air
                s.box("END RAIL POST", RAIL, (X - .06, X - .03), sorted((k * q, k * (q - .03))), (f, hi - .02), 0, 0)
        s.box("LAMP TRAY", "body", (X - .30, X + .03), (-.40, .40), (hi - .02, hi + .03), 0, 0)
        s.box("TOP LAMP HOUSING", "body", (X - .16, X - .030), (-.15, .15), (hi + .03, f + 1.38), 0, 0)
        lamps(s, v, f, X)
    return s.ready()


def steps(s, v, w, f):
    """Three treads of grating in the corner, a cheek on either side, the walls of the room they stand in."""
    x0, x1, deep = WELL
    y0 = w - deep
    s.both(M.slab("STEP WALL", "chassis", rect(x0 - .05, .62, x1 + .15, f - .01, 0), SIDE, y0 - .006, y0, 0),
           M.slab("STEP CHEEK", "chassis", rounded([(y0, .80), (w - .10, .48), (w - .03, .48), (w - .03, f - .01), (y0, f - .01)], .03, 3), FRONT, x1 + .020, x1 + .032, .002, seg=1),
           M.slab("STEP CHEEK", "chassis", rounded([(y0, .80), (w - .10, .48), (w - .03, .48), (w - .03, f - .01), (y0, f - .01)], .03, 3), FRONT, x0 - .032, x0 - .020, .002, seg=1))
    for z, a, b in ((.520, w - .30, w - .045), (.815, w - .36, w - .075), (1.125, w - .50, w - .16)):
        s.both(M.slab("STEP", "galv", rect(x0 - .02, a, x1 + .02, b, 0), TOP, z - .004, z, 0), M.slab("STEP NOSE", "tap_yellow", rect(x0 - .02, z - .035, x1 + .02, z + .004, 0), SIDE, b, b + .005, .001, seg=1))
        if v.close:                                               # the grating: bars on edge
            for x in np.linspace(x0, x1, 15):
                s.both(M.slab("STEP BAR", "galv", rect(x - .0025, a + .004, x + .0025, b - .002, 0), TOP, z, z + .014, 0))
            for q in np.linspace(a + .03, b - .03, 5):
                s.box("STEP BAR", "galv", (x0, x1), (q - .0025, q + .0025), (z + .004, z + .012), 0, 0, both=True)


def lamps(s, v, f, X):
    """A housing with a white and a red lamp on each side, a third white one in the middle over the rail."""
    x = X + .012
    if v.near:
        prof = rounded([(.545, f - .11), (.985, f - .11), (.985, f + .48), (.925, f + .69), (.605, f + .69), (.545, f + .48)], [.02, .02, .05, .04, .04, .05], v.pick(5, 2, 1))
        ring = lambda y, z: M.arc(y, z, .098, 0, 360, v.pick(33, 17, 9))[:-1]                                                 # noqa: E731
        s.both(M.slab("LAMP HOUSING", "body", prof, FRONT, X - .27, x, .012, seg=v.pick(3, 1, 1), holes=[ring(.765, f + .49), ring(.765, f + .20)]), M.slab("LAMP HOUSING BACK", "body", rect(.60, f - .05, .93, f + .64, 0), FRONT, X - .262, X - .256, 0))
        for y in (.60, .93):
            s.close(M.bolt((x, y, f - .06), (1, 0, 0), .010, washer=False), both=True)
        s.put(M.slab("TOP LAMP HOUSING", "body", rounded([(-.15, f + 1.09), (.15, f + 1.09), (.15, f + 1.33), (.09, f + 1.40), (-.09, f + 1.40), (-.15, f + 1.33)], .03, 3), FRONT, X - .16, x - .030, .010, seg=v.pick(3, 1, 1), holes=[ring(0, f + 1.24)]), revolve("TOP LAMP BACK", "body", [(0, 0), (.11, 0), (.11, .006), (0, .006)], v.pick(24, 12, 6), "x").moved(t=(X - .155, 0, f + 1.24)),
              M.slab("LAMP FOOT", "body", rect(X - .15, -.10, X - .045, .10, 0), TOP, f + 1.06, f + 1.10, 0))
    else:
        s.box("LAMP HOUSING", "body", (X - .27, x), (.545, .985), (f - .11, f + .69), 0, 0, both=True)
    for name, colour, y, z, r in (("head", "white", .765, f + .49, .092), ("tail", "red", .765, f + .20, .092), ("top", "white", 0.0, f + 1.24, .088)):
        two = y > 0
        at = np.array([x + .004 - (0 if two else .030), y, z])
        side = ".L" if two else ""
        out = bowl("HEAD LAMP", name + side, at, r, .8 * r, 1, colour == "white")
        if colour == "red":
            for p in out:
                if p.mat in ("white_lamp", "lens_glass"):
                    p.mat = "lens_red"
            out.append(tagged(revolve("HEAD LAMP GLASS", "lens_red", [(0, .014), (r * .7, .010), (r, -.002)], v.pick(32, 16, 8), "x").moved(t=at), name + side, "face"))
        if v.near:                                                # a rubber collar that stands out of the housing
            out.append(revolve("HEAD LAMP RING", "blackpaint", [(r + .001, -.02), (r + .001, .010), (r + .008, .022), (r + .020, .022), (r + .027, .012), (r + .028, -.02)], v.pick(40, 18, 8), "x").moved(t=at))
        ls = [Lamp(name + side, "front_position" if colour == "white" else "tail", tuple(float(k) for k in at), (1.0, 0.0, 0.0), 2 * r, 2 * r, function=train_lamp(v.end, colour))]
        if two:
            out, ls = both_sides(out, ls)
        s.out += out
        s.lamps += ls


def beam(s, v, w, f, X):
    """The beam's face: plates the buffers are bolted to, the hook's box, below it the guard over the rails in stripes, a white grip for the man who couples, the number."""
    s.both(M.slab("BUFFER PLATE", "chassis", rounded(rect(.875 - .24, .84, .875 + .24, 1.27, 0), .03, 3), FRONT, X - .002, X + .016, .004), M.slab("BEAM RIB", "chassis", rect(.36, .82, .385, f - .06, 0), FRONT, X, X + .012, .002, seg=1))
    mouth = rounded(rect(-.22, .87, .22, 1.23, 0), .04, 4)
    s.put(M.slab("DRAW PLATE", "castiron", M.grown(mouth, .05), FRONT, X - .002, X + .014, .004), M.slab("DRAW DARK", "black", mouth, FRONT, X + .010, X + .0155, 0))
    for y in (-.255, .255):
        for h in (.90, 1.05, 1.20):
            s.close(M.bolt((X + .013, y, h), (1, 0, 0), .020))
    # the guard: a plate from the beam down to a hand over the rail, its lower corners cut off
    o = [(.38, .24), (.50, .16), (w - .34, .16), (w - .06, .46), (w - .06, .80), (.38, .80)]
    for name, mat, p in striped(o):
        s.put(M.slab(name, mat, p, FRONT, X - .050, X - .036, 0))
        s.put(M.slab(name, mat, [(-a, b) for a, b in p][::-1], FRONT, X - .050, X - .036, 0))
    s.both(M.slab("GUARD ARM", "chassis", [(X - .40, .80), (X - .05, .30), (X - .05, .44), (X - .22, .80)], SIDE, .60, .612, .002, seg=1), M.slab("GUARD ARM", "chassis", [(X - .40, .80), (X - .05, .30), (X - .05, .44), (X - .22, .80)], SIDE, 1.10, 1.112, .002, seg=1))
    n = v.pick(12, 7, 5)
    s.both(tube("BEAM GRIP", "white", _soft([(X, .44, .74), (X + .075, .44, .74), (X + .075, 1.02, .74), (X, 1.02, .74)], .04), .0135, n))
    s.box("GRIP FOOT", "chassis", (X - .04, X + .004), (.42, .46), (.72, .82), 0, 0, both=True)
    s.both(M.slab("SAND BOX", "chassis", rounded(rect(.40, .62, .46, 1.0, 0), .02, 2), FRONT, .06, X - .10, .006, seg=1))
    s.put(words.strip("number", .070, .60, (X + .001, 0, f - .075), (1, 0, 0), name="FRONT NUMBER", lift=.0015))


MODULES = (
    Head("balcony", "Walkway with rails", walkway, version=2, says=("number",), weight=4, kinds=("rail_loco",), long=lambda v: LONG, mass=.5, needs=(("hood", "A walkway goes with a locomotive with a hood"),), asks=("wide", "floor", "high", "end")),
)
