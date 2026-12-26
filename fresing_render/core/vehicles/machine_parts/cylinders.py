"""Hydraulic cylinders and hoses for every machine (task 0908b; the plain ones of 0891a under the same ids): a barrel with its welded foot, a bolted gland,
its pipe and ports; a bright rod with a forged eye; a hose with pressed ends that has no corners."""
from __future__ import annotations

import math

import numpy as np

from .. import excavator_kit as X
from ..excavator_kit import drawn, few, pick, tube
from ..kit import Model, SIDE, rbox
from ._kit import Shape


def eye(name, r, half, back, stem, mat) -> list:
    """The eye of a cylinder at 0 with its bush, tapering back to ``stem`` (half its height there) at x = ``back``."""
    n = pick(14, 5, 4)
    k = 1 if back > 0 else -1
    a = X.arc(0, 0, r, 62 if k > 0 else -118, 298 if k > 0 else 118, n)
    o = np.concatenate([a, [(back, -stem), (back, stem)] if k > 0 else [(back, stem), (back, -stem)]])
    out = [X.slab(name, mat, o, SIDE, -half, half, .10 * r if X.near() else 0, seg=1)]
    if X.K.close():
        for q in (1, -1):
            prof = [(0, half - .001), (.66 * r, half - .001), (.66 * r, half + .0025), (0, half + .0025)]
            out += few(X.turned("WEAR RING", "greased", prof if q > 0 else [(a_, -b) for a_, b in prof[::-1]], 8))
    return out


@drawn
def ram_tube(v):
    """A cylinder's tube along x from 0 to ``long``; with ``foot`` it is the barrel with its eye at 0."""
    r, L, b, n = v.r, v.long, v.bore, pick(18, 9, 5)
    if not X.near():
        return Model([tube("CYLINDER", "blackpaint" if v.foot else "steel", [(r * .8 if v.foot else 0, 0, 0), (L, 0, 0)], r, 5)])
    if not v.foot:                                                    # the middle tube of a telescopic one
        return Model([X.revolve("CYLINDER", "steel", [(0, 0), (r, 0), (r, L - r * .5), (r, L - .004), (r * .98, L), (b, L), (b, max(L - 3 * r, r * .4)), (0, max(L - 3 * r, r * .4))], n, "x", 35)])
    s, m = 1.02 * r, "blackpaint"
    g = L - 1.15 * r                                                  # where the gland's flange begins
    out = [X.revolve("CYLINDER", m, [(0, s), (r * .80, s), (r, s + .28 * r), (r, g), (r * 1.13, g + .003), (r * 1.16, g + .012 * r / .08), (r * 1.16, g + .52 * r), (r * 1.13, g + .56 * r), (r * 1.03, g + .57 * r), (r * 1.03, L - .08 * r), (r * .97, L),
                                     (b + .003, L), (b, L - r), (0, L - r)] if X.K.close() else [(0, s), (r, s + .2 * r), (r, g), (r * 1.16, g), (r * 1.16, g + .55 * r), (r * 1.03, g + .57 * r), (r * 1.03, L), (0, L)], n, "x", 32)]
    out += eye("CYLINDER EYE", 1.06 * r, r, 1.12 * r, .80 * r, m)
    if X.K.close():
        out += [X.revolve("WELD", "blackweld", [(rr - .001, q0 - .11 * r), (rr + .045 * r, q0 - .02 * r), (rr + .028 * r, q0 + .08 * r), (r - .001, q0 + .10 * r)], 18, "x", 60) for q0, rr in ((s + .32 * r, .99 * r), (g - .30 * r, .99 * r))] if r > .04 else []
        out += X.nipple((-1.04 * r * .5, 0, 1.06 * r * .866 - .002), (-.5, 0, .866)) if r > .05 else []
        out.append(X.revolve("WIPER", "rubber", [(b + .0075, L - .002), (b + .005, L + .005), (b - .001, L + .007)], 14, "x", 40))
        for a in np.arange(6) * math.pi / 3 + .52:                    # the gland's screws, looking forward
            out += X.screw((g + .56 * r, 1.085 * r * math.cos(a), 1.085 * r * math.sin(a)), (1, 0, 0), .22 * r, "blackpaint", washer=False) if r > .055 else []
    if r > .035 and L > 9 * r:                                        # the pipe that takes the oil to its front end
        p, z = .105 * r + .003, 1.0 * r
        out.append(rbox("CYLINDER PORT", m, (.52 * r, .46 * r, .30 * r), (g - .42 * r, 0, z + .08 * r), 0, 0))
        out.append(rbox("CYLINDER PORT", m, (.60 * r, .62 * r, .30 * r), (s + .85 * r, 0, z + .08 * r), 0, 0))
        y = .15 * r
        out.append(tube("CYLINDER PIPE", m, [(s + .90 * r, y, z + .20 * r), (s + 1.30 * r, y, z + .24 * r), (s + 1.7 * r, y * .5, z + 1.6 * p), (g - 1.6 * r, 0, z + 1.6 * p), (g - .9 * r, 0, z + 1.8 * p), (g - .42 * r, 0, z + .20 * r)], p, pick(7, 4, 3)))
        for q in (.28, .72):
            x = s + 1.7 * r + q * (g - s - 3.4 * r)
            out += few(X.revolve("CYLINDER BAND", m, [(r - .001, -.016), (r + .0035, -.015), (r + .0035, .015), (r - .001, .016)], 10, "x").moved(t=(x, 0, 0)), rbox("CYLINDER BAND", m, (.032, 4.6 * p, 1.6 * p), (x, 0, z + 1.8 * p), 0, 0))
        out += few(tube("CYLINDER PORT", "zinc", [(s + .78 * r, -.14 * r, z + .10 * r), (s + .78 * r, -.14 * r, z + .52 * r)], .13 * r, 6))
    else:
        out.append(rbox("CYLINDER PORT", "steel", (r * .7, r * .5, r * .7), (s + r * .9, 0, r * 1.15), .003, 1))
    return Model(out)


@drawn
def ram_rod(v):
    """A cylinder's rod: its eye at 0, the rod back to -``long``."""
    r, e = v.r, v.eye
    if not X.near():
        return Model([tube("CYLINDER ROD", "chrome", [(-v.long, 0, 0), (0, 0, 0)], r, 5)])
    out = [tube("CYLINDER ROD", "chrome", [(-v.long, 0, 0), (-e * 1.45, 0, 0)], r, pick(28, 14, 5))]
    out.append(X.revolve("ROD EYE", "blackpaint", [(0, -1.62 * e), (r * .98, -1.62 * e), (r * 1.10, -1.50 * e), (max(r * 1.20, .74 * e), -1.0 * e), (max(r * 1.1, .70 * e), -.55 * e), (0, -.55 * e)] if e > 1.2 * r else [(0, -1.6 * e), (r, -1.6 * e), (1.1 * r, -.6 * e), (0, -.6 * e)], pick(28, 14, 5), "x", 35))
    return Model(out + eye("ROD EYE", 1.06 * e, .9 * e, -.98 * e, .72 * e, "blackpaint"))


@drawn
def hose(v):
    n = pick(9 if v.r > .015 else 7, 5, 3)
    P = np.array(v.points)
    if X.near():
        P = X.straighter(X.K.through(P, .068)) if X.K.close() and len(P) > 2 else X.K.through(P, .12) if len(P) > 2 else P
    else:
        P = P[[k for k in range(len(P)) if k % 4 == 0 or k == len(P) - 1]]
    out = [tube("HOSE", "hose", P, v.r, n)]
    if v.r > .012:                                                    # a spiral against chafing over the bend
        out += X.sleeve(P, v.r, .24, .76)
    if X.K.close():
        for a, c in ((P[0], P[1]), (P[-1], P[-2])):
            d = (c - a) / np.linalg.norm(c - a)
            out += [tube("HOSE END", "zinc", [a, a + d * v.r * 3.6, a + d * v.r * 3.7], [v.r * 1.28, v.r * 1.28, v.r * 1.05], 8), tube("HOSE END", "zinc", [a - d * v.r * 1.3, a], v.r * 1.55, 6)]
    return Model(out)


MODULES = (
    Shape("ram_tube", "Cylinder", ram_tube, version=2, asks=("long", "r", "bore", "foot")), Shape("ram_rod", "Cylinder rod", ram_rod, version=2, asks=("long", "r", "eye")),
    Shape("hose", "Hose", hose, version=2, asks=("points", "r")))
