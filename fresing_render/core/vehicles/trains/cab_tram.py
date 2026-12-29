"""The cabs of trams (task 0905d2): ``cab_rail``'s way of drawing with sheets of their own and what a tram carries besides – a large bent screen that begins low, lamps with an indicator
beside them, mirrors or cameras on arms, a flap over the coupling; and the round end of an old tram, a screen of two panes, one large lamp in the middle, a bumper round it.
Sizes and links: ``tasks/0905/REF-looks.md``; the faces are ours. x = 0 where the body ends, z from the rail."""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from .. import machine_kit as M
from ..kit import bar, rbox, revolve, rounded, tube
from ..parts import Lamp, both_sides, front_line, side_line, tagged
from ..train_frame import Field, Head, Option
from .body_tram import shape
from .cab_rail import SHEETS, SIGNS, Sheet, head


def indicator(s, q, v, y, z, half, tall):
    """An amber lamp that blinks, lying in the front beside the head lamp; left and right each its own."""
    P, N = front_line(q.S, [(y - half, z), (y - half * .3, z), (y + half * .3, z), (y + half, z)])
    n = v.pick(10, 6, 4)
    body = bar("INDICATOR", "lens_amber", P + N * .001, [(-.012, -tall), (.007, -tall * .8), (.010, 0), (.007, tall * .8), (-.012, tall)], N)
    rim = tube("INDICATOR RING", "bezel", [*(P + N * .002 + [0, 0, tall]), *(P + N * .002 - [0, 0, tall])[::-1]], .006, n, closed=True)
    ls = [Lamp("turn.L", "indicator", tuple(float(k) for k in P.mean(0)), tuple(float(k) for k in N.mean(0)), 2 * half, 2 * tall, round=False, function="left")]
    out, ls = both_sides([tagged(body, "turn.L", "face"), *([rim] if v.near else [])], ls)
    ls = [replace(p, function="left" if p.at[1] > 0 else "right") for p in ls]
    s.out += out
    s.lamps += ls


def eyes(s, q, c, v, x, z):
    """Mirrors on bent arms, or cameras: what looks back along the car."""
    P, N = side_line(q.S, [(x, c.z(z)), (x, c.z(z) - .16)])
    a, b = P + N * .0
    if v.eyes == "cameras":
        e = a + [.10, .16, -.01]
        s.both(M.slab("CAMERA ARM", "blackpaint", rounded([(a[0] - .06, a[1] - .02), (a[0] + .05, a[1] - .02), (e[0] + .05, e[1] + .02), (e[0] - .05, e[1] + .02)], .02, v.pick(4, 2, 1)), M.TOP, a[2] - .022, a[2] + .022, v.pick(.010, 0, 0), seg=2))
        if v.near:
            s.both(revolve("CAMERA LENS", "gloss", [(0, .006), (.014, .004), (.018, 0), (.018, -.02), (0, -.02)], v.pick(16, 9, 6), "x").moved(np.diag([-1.0, -1, 1]), e + [-.052, 0, 0]))
        return
    e = a + [.24, .15, -.06]
    n = v.pick(10, 6, 4)
    for p, d in ((a, .10), (b, -.12)) if v.near else ((a, 0),):
        s.both(tube("MIRROR ARM", "blackpaint", [p, p + [.10, .10, 0], e + [-.02, 0, d]], .010, n, spline=v.pick(4, 0, 0)))
    w, h = .085, .20
    o = rounded([(-w, -h), (w, -h), (w, h), (-w, h)], .045, v.pick(6, 3, 1))
    s.both(M.slab("MIRROR HOUSING", "blackpaint", [(e[1] + y, e[2] - .02 + z) for y, z in o], M.FRONT, e[0] - .035, e[0] + .035, v.pick(.022, .012, 0), seg=v.pick(3, 1, 1)))
    if v.near:
        s.both(M.slab("MIRROR GLASS", "mirror", [(e[1] + y * .86, e[2] - .02 + z * .93) for y, z in o], M.FRONT, e[0] - .037, e[0] - .0355, 0))


def flap(s, q, c, v, half, z0, z1):
    """The flap over the folded coupling: its joint, two locks, a grip."""
    if not v.near:
        return
    o = rounded([(-half, z0), (half, z0), (half * .92, z1), (-half * .92, z1)], .07, v.pick(6, 3, 1))
    P, N = q.ring(o, "front", v.pick(110, 50, 20))
    s.put(bar("FLAP JOINT", "dark", P + N * .0010, [(0, -.0045), (.0006, 0), (0, .0045)], N, closed=True))
    P, N = front_line(q.S, [(-half * .72, z1 - .07), (half * .72, z1 - .07)])
    for p, n in zip(P, N):
        s.put(M.laid(M.turned("FLAP LOCK", "zinc", [(0, .005), (.013, .004), (.017, 0), (0, 0)], v.pick(18, 9, 6)), M.against(p, n)))


def modern(s, q, c, v, sh):
    indicator(s, q, v, sh.lamp[2][0] * c.k + .045, sh.lamp[2][1] - .085, .030, .042)
    eyes(s, q, c, v, .72, 2.36)
    flap(s, q, c, v, .46, .40, .80)
    S = shape(v.wide, v.floor, v.high)                                                 # a rim as high as the car: it closes the roof's trough and the seam in the corners
    edge = [(float(S.half(z)), z) for z in np.linspace(v.high - .32, v.high - .004, v.pick(24, 9, 4))]
    s.put(M.slab("ROOF RIM", "body", [*edge, *[(-y, z) for y, z in edge[::-1]]], M.FRONT, -.002, .035, v.pick(.008, 0, 0), seg=2))


def bygone(s, q, c, v, sh):
    """The old one: the post between the panes, the bumper, a red lamp's hood, a rail to hold on to below the screen, a rope's hook."""
    zs, zt = min(h for _y, h in sh.screen), max(h for _y, h in sh.screen)
    P, N = front_line(q.S, [(0, c.z(z)) for z in np.linspace(zs - .02, zt + .02, v.pick(9, 5, 2))])
    s.put(bar("SCREEN POST", "body", P, [(-.01, -.032), (.010, -.026), (.014, 0), (.010, .026), (-.01, .032)], N))
    ys = np.linspace(-1.05, 1.05, v.pick(41, 17, 7)) * c.k
    P, N = front_line(q.S, [(y, .60) for y in ys])
    n = [(-.02, -.075), (.030, -.070), (.055, -.045), (.060, 0), (.055, .045), (.030, .070), (-.02, .075)]
    s.put(bar("BUMPER", "chassis", P, n if v.near else n[::3], N))
    if v.near:
        s.put(bar("BUMPER TRIM", "alu", P + N * .058, [(0, -.012), (.006, 0), (0, .012)], N))
        ys = np.linspace(-.55, .55, 9) * c.k
        P, N = front_line(q.S, [(y, zs - .10) for y in ys])
        rail = P + N * np.array([0, .045, .055, .055, .055, .055, .055, .045, 0])[:, None]
        s.put(tube("FRONT RAIL", "stainless", rail, .011, v.pick(9, 5, 4), spline=v.pick(3, 0, 0)))
    indicator(s, q, v, sh.lamp[1][0] * c.k + .115, .99, .040, .040)
    eyes(s, q, c, v, .55, 2.30)


TRAM = Sheet(
    1.70, front=[(.20, .20), (.32, .09), (.50, .02), (.70, .0), (.95, .02), (1.20, .085), (1.6, .235), (2.0, .40), (2.4, .585), (2.75, .775), (3.05, .96), (3.30, 1.12), (3.45, 1.22), (3.55, 1.30)],
    roof=[(-.3, 0), (.10, 0), (.30, .012), (.55, .075), (.85, .20), (1.2, .40), (1.7, .75)], draw=[(-.3, 1), (.30, 1), (.70, .985), (1.05, .940), (1.4, .860), (1.8, .75)],
    bow=[(.2, .23), (1.0, .22), (2.0, .19), (3.5, .17)], corner=[(.2, .40), (1.0, .40), (2.0, .37), (3.5, .36)],
    screen=[(0, 1.010), (.930, 1.090), (.925, 1.70), (.790, 2.610), (0, 2.680)], cap=(.790, .600, 2.705, 3.9, 1.50),
    lamp=[(.560, .560), (.930, .600), (1.000, .850), (.690, .770)], lamps=((.845, .715, .058), (.690, .665, .036), (.768, .690, .034)), top=(),
    glass=[(.12, 1.110), (.960, 1.080), (.700, 1.860), (.400, 2.420), (.12, 2.470)], door=(), apron=[(-.4, .285), (3, .285)], mouth=[],
    wide=2.40, high=3.55, low=.20, seat=.55, display=2.500, board=(.56, .080, .100), wipers=1, deep=1.05, guard=False, shape=shape, extra=modern, number=.915, up=.10)
ROUND = Sheet(
    1.40, front=[(.34, .12), (.50, .04), (.75, .0), (1.15, .0), (1.55, .035), (1.9, .10), (2.3, .20), (2.6, .305), (2.8, .42), (2.95, .56), (3.05, .74), (3.10, .92)],
    roof=[(-.3, 0), (.10, 0), (.35, .015), (.60, .055), (.85, .13), (1.1, .25), (1.4, .44)], draw=[(-.3, 1), (.0, 1), (.35, .975), (.70, .905), (1.0, .805), (1.4, .64)],
    bow=[(.4, .28), (1.5, .27), (3.1, .24)], corner=[(.4, .48), (1.5, .48), (3.1, .46)],
    screen=[(0, 1.610), (.760, 1.640), (.735, 2.10), (.690, 2.560), (0, 2.590)], cap=(.70, .60, 2.62, 3.5, 1.2),
    lamp=[(.480, .895), (.660, .895), (.660, 1.085), (.480, 1.085)], lamps=(None, (.570, .990, .055), None), top=(1.130, .150, .150),
    glass=[(.12, 1.660), (.640, 1.650), (.600, 2.450), (.12, 2.480)], door=(), apron=[], mouth=[],
    wide=2.50, high=3.10, low=.36, seat=.42, display=2.465, board=(.50, .070, .088), wipers=2, dark="chassis", deep=.80, guard=False, shape=shape, extra=bygone, number=1.385, round_top=True)
SHEETS.update(cab_tram=TRAM, cab_round=ROUND)

SIGNS.update(tram=("Line 5", "5 HARBOUR"), tram2=("Line 11", "11 UNIVERSITY"))
SIGN = Field("sign", "Sign over the screen", tuple(Option(k, SIGNS[k][0]) for k in ("tram", "tram2", "ring", "school", "off")))
EYES = Field("eyes", "Looks back with", (Option("mirrors", "Mirrors"), Option("cameras", "Cameras")))
LAMPS = Field("lamps", "Its lamps", (Option("round", "Round lamps"), Option("slim", "Lines of light")))
MASK = Field("mask", "Round the screen", (Option("cap", "A dark cap up to the roof"), Option("slim", "Only the screen dark")))


def one(id_, label, mass, weight, fields, **kw):
    return Head(id_, label, head, version=2, weight=weight, kinds=("rail_tram",), long=lambda v, L=SHEETS[id_].long: L, mass=mass,
                asks=("wide", "floor", "high", "end", "reach", "front_x", "rear_x", "length", "gear_half"), says=("number",), fields=fields, close=True, **kw)


MODULES = (one("cab_tram", "Cab, tram", .7, 5, (LAMPS, MASK, EYES, SIGN)), one("cab_round", "Round end, old tram", .6, 1, (EYES, SIGN)))
