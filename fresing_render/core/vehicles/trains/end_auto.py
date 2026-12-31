"""The automatic coupler (task 0905b): a cast head with a cone and a cup, the turning lock between them, air pipes above, the box with the electric contacts under it, a shaft in a
sprung bearing on the headstock. Drawn after photographs of the common pattern, no maker's. x = 0 the coupling's face, ``v.reach`` behind it the headstock; z from the rail."""
from __future__ import annotations

import numpy as np

from .. import machine_kit as M
from ..kit import FRONT, SIDE, TOP, rect, rounded, tube
from ..train_frame import End
from ..trains_plain.ends import MAIN
from ._look import LIMITS, Look, drawn
from .end_screw import _x, buffer


def coupler(s, v, z, X, under=True):
    """``under`` False: a small one for a city train, its contacts in a box on each side. The head on its shaft. The cone is on its right as it looks, the cup on its left: two of them fit."""
    n = v.pick(28, 14, 6)
    G = "castiron"
    if not v.near:
        s.box("COUPLER HEAD", G, (-.16, 0), (-.20, .20), (z - .17, z + .17), 0, 0)
        if under:
            s.box("COUPLER CONTACTS", "chassis", (-.20, -.02), (-.18, .18), (z - .36, z - .20), 0, 0)
        s.put(tube("COUPLER SHAFT", G, [(X, 0, z), (-.15, 0, z)], .07, 5))
        return
    corners = [(-.205, z - .125), (-.150, z - .175), (.150, z - .175), (.205, z - .125), (.205, z + .125), (.150, z + .175), (-.150, z + .175), (-.205, z + .125)]
    o = rounded(corners, .022, v.pick(4, 2, 0))
    cup = M.arc(.092, z, .074, 0, 360, v.pick(33, 17, 9))[:-1]
    s.put(M.slab("COUPLER HEAD", G, o, FRONT, -.040, -.002, v.pick(.006, 0, 0), holes=[cup]), M.slab("COUPLER HEAD", G, rounded([(a * .93, z + (b - z) * .93) for a, b in corners], .02, 2), FRONT, -.150, -.040, 0, holes=[cup]))
    s.put(M.slab("COUPLER CUP", "dark", cup, FRONT, -.145, -.140, 0), M.turned("COUPLER CONE", "worn", [(0, -.03), (.070, -.03), (.068, .012), (.052, .072), (.034, .102), (.016, .112), (0, .114)], n).moved(_x(), (0, -.092, z)))
    # the lock: a plate that turns, its link reaches forward beside the cone
    s.put(M.slab("COUPLER LINK", "worn", rounded([(-.03, -.030), (.090, -.024), (.106, 0), (.090, .024), (-.03, .030)], .012, 2), TOP, z - .014, z + .014, v.pick(.003, 0, 0), seg=1),
          M.slab("COUPLER LIP", "worn", rect(-.012, z - .160, .012, z + .160, .006, 1), FRONT, -.002, .003, 0))
    # behind the face the head narrows to the shaft
    ring = lambda x, a, b, k: [(x, a * np.sign(np.cos(t)) * abs(np.cos(t)) ** k, z + b * np.sign(np.sin(t)) * abs(np.sin(t)) ** k) for t in np.linspace(0, 2 * np.pi, v.pick(33, 17, 9))[:-1]]      # noqa: E731
    s.put(M.loft("COUPLER BACK", G, [ring(-.148, .170, .145, .5), ring(-.200, .150, .130, .6), ring(-.255, .092, .092, .9), ring(-.290, .078, .078, 1)]))
    s.put(tube("COUPLER SHAFT", G, [(X + .02, 0, z), (-.27, 0, z)], .070, n), M.turned("COUPLER RING", "chassis", [(0, 0), (.098, 0), (.098, .045), (0, .045)], n).moved(_x(), (X + .115, 0, z)))
    # the bearing on the headstock: a plate with its bolts, two cheeks, rubber between
    s.put(M.slab("COUPLER BEARING", "chassis", rect(-.27, z - .20, .27, z + .20, .03, 3), FRONT, X - .004, X + .022, v.pick(.004, 0, 0), seg=1), M.turned("COUPLER RUBBER", "rubber", [(0, .02), (.135, .02), (.140, .035), (.140, .070), (.128, .085), (0, .085)], n).moved(_x(), (X, 0, z)))
    s.close(*[M.bolt((X + .022, a, z + b), (1, 0, 0), .024) for a in (-.225, .225) for b in (-.15, 0, .15)])
    s.put(M.slab("COUPLER STAY", "chassis", rounded([(X, z - .28), (X + .05, z - .28), (X + .17, z - .115), (X + .17, z - .085), (X, z - .085)], .015, 2), SIDE, -.045, .045, v.pick(.004, 0, 0), seg=1))
    # above: two air pipes with their rubber rings; below: the contacts' box behind a flap, on two rods
    for y, r in ((-.055, .026), (.055, .020)):
        s.put(tube("AIR PIPE", "zinc", [(X + .012, y, z + .175), (-.24, y, z + .175), (-.10, y, z + .205), (-.002, y, z + .205)], r, v.pick(16, 9, 5)), M.turned("AIR RING", "rubber", [(r * .5, -.01), (r * 1.3, -.01), (r * 1.3, .006), (r * .5, .006)], v.pick(18, 10, 6)).moved(_x(), (0, y, z + .205)))
    s.put(M.slab("AIR HOLDER", G, rounded([(-.10, z + .165), (.10, z + .165), (.09, z + .245), (-.09, z + .245)], .02, 2), FRONT, -.050, -.018, v.pick(.004, 0, 0), seg=1))
    if not under:
        s.both(M.slab("COUPLER CONTACTS", "chassis", rounded([(.215, z - .115), (.325, z - .115), (.325, z + .115), (.215, z + .115)], .018, 3), FRONT, -.230, -.045, v.pick(.005, 0, 0), seg=1),
               M.slab("CONTACTS FLAP", "alu", rounded([(.225, z - .105), (.315, z - .105), (.315, z + .105), (.225, z + .105)], .014, 2), FRONT, -.045, -.030, v.pick(.003, 0, 0), seg=1))
        s.both(M.hose([(-.232, .27, z - .04), (-.29, .28, z - .10), (X + .08, .22, z - .12), (X + .02, .16, z - .10)], .015))
        return
    s.put(M.slab("COUPLER CONTACTS", "chassis", rounded([(-.195, z - .385), (.195, z - .385), (.195, z - .215), (-.195, z - .215)], .022, 3), FRONT, -.260, -.050, v.pick(.005, 0, 0), seg=1),
          M.slab("CONTACTS FLAP", "alu", rounded([(-.180, z - .372), (.180, z - .372), (.180, z - .228), (-.180, z - .228)], .018, 2), FRONT, -.050, -.034, v.pick(.003, 0, 0), seg=1), tube("FLAP HINGE", "zinc", [(-.185, 0, 0), (.185, 0, 0)], .010, v.pick(8, 5, 4)).moved(np.array([[0, -1.0, 0], [1.0, 0, 0], [0, 0, 1.0]]), (-.040, 0, z - .218)))
    s.both(tube("CONTACTS ROD", "zinc", [(-.24, .130, z - .290), (X + .06, .130, z - .255)], .012, v.pick(8, 5, 4)))
    s.both(M.hose([(-.262, .080, z - .30), (-.33, .095, z - .39), (X + .12, .11, z - .40), (X + .02, .12, z - .24)], .017))
    s.put(tube("HAND LEVER", "tap_red", [(-.20, -.150, z + .02), (-.20, -.245, z + .02), (-.215, -.262, z - .02), (-.215, -.262, z - .15)], .010, v.pick(8, 5, 4)))


@drawn
def auto(v):
    s = Look(v, LIMITS["end"])
    coupler(s, v, v.end_z, -v.reach)
    return s.ready()


@drawn
def both(v):
    s, z, X = Look(v, LIMITS["end"]), v.end_z, -v.reach
    if v.near:
        buffer(s, v, z, X, v.pick(28, 14, 6))
    else:
        s.box("BUFFER HEAD", "castiron", (-.035, 0), (.65, 1.10), (z - .17, z + .17), 0, 0, both=True)
        s.both(tube("BUFFER", "chassis", [(X, .875, z), (-.03, .875, z)], .09, 5))
    coupler(s, v, z, X)
    return s.ready()


A = dict(asks=("end_z", "reach"))
MODULES = (
    End("auto", "Automatic coupler", auto, version=2, weight=3, kinds=("rail_loco", "rail_wagon", "rail_coach"), joins=("type10",), height=(1.02, 1.04, 1.025), apart=.02, reach=.45, mass=.5, **A),
    End("both", "Buffers and an automatic coupler", both, version=2, weight=.3, kinds=MAIN, joins=("screw", "type10"), height=(.94, 1.065, 1.03), heads=.55, mass=1.0, **A),
)


@drawn
def metro(v):
    s = Look(v, LIMITS["end"])
    z = v.end_z
    coupler(s, v, z, -v.reach, under=False)
    if v.near:                                                                     # on top the box with the electric contacts, its flap, plates; cables back into the car
        s.put(M.slab("CONTACT BOX", "greypaint", rounded([(-.20, z + .19), (.20, z + .19), (.20, z + .30), (-.20, z + .30)], .012, 2), FRONT, -.26, -.03, v.pick(.006, 0, 0), seg=1),
              M.slab("CONTACT FLAP", "zinc", rounded([(-.185, z + .20), (.185, z + .20), (.185, z + .29), (-.185, z + .29)], .008, 1), FRONT, -.03, -.018, 0))
    if v.close:
        s.put(M.slab("CONTACT PLATE", "plate_white", rect(-.10, z + .215, .10, z + .275, .004, 1), FRONT, -.018, -.0165, 0), M.slab("CONTACT PLATE", "tap_yellow", [(.12, z + .222), (.17, z + .222), (.145, z + .268)], FRONT, -.018, -.016, 0))
        for y in (-.14, -.05, .05, .14):
            s.put(M.hose([(-.25, y, z + .25), (-.31, y * 1.1, z + .24), (-v.reach + .01, y * 1.5, z + .13)], .013))
    return s.ready()


MODULES += (End("metro", "Metro coupler", metro, version=2, weight=3, kinds=("rail_metro",), joins=("metro",), height=(.6, .9, .75), apart=.03, reach=.35, mass=.3, **A),)


@drawn
def rod(v):
    """An old tram's: a bar on a pin under its floor, a flat head with a hole for the pin, the chain that holds it, the cable to the next car."""
    s, z, X = Look(v, LIMITS["end"]), v.end_z, -v.reach
    n = v.pick(14, 7, 4)
    s.put(tube("TRAM COUPLING", "castiron", [(X - .30, 0, z), (-.10, 0, z)], .034, n))
    s.box("TRAM COUPLING HEAD", "castiron", (-.14, 0), (-.085, .085), (z - .065, z + .065), .012 if v.close else 0, 1)
    if v.near:
        s.put(M.slab("COUPLING EAR", "castiron", M.arc(-.17, 0, .085, 0, 360, v.pick(25, 13, 7))[:-1], TOP, z - .035, z + .035, v.pick(.006, 0, 0), seg=1),
              tube("COUPLING PIN", "zinc", [(-.17, 0, z - .11), (-.17, 0, z + .13)], .015, v.pick(12, 6, 4)), tube("COUPLING PIN", "zinc", [(-.17, -.045, z + .125), (-.17, .045, z + .125)], .008, v.pick(8, 5, 3)))
    if v.close:
        s.put(M.hose([(-.17, .045, z + .125), (-.22, .10, z - .02), (-.30, .08, z - .05), (X - .1, .05, z + .06)], .005), M.hose([(X - .1, -.24, z + .10), (X + .10, -.24, z - .06), (X + .02, -.30, z - .12), (X - .1, -.33, z + .02)], .014))
        s.close(*[M.bolt((-.08, y, z + .065), (0, 0, 1), .014) for y in (-.05, .05)])
    return s.ready()


MODULES += (End("tram_rod", "Old tram coupler, a rod with a pin", rod, version=2, weight=0, kinds=("rail_tram",), joins=("tram_rod",), height=(.45, .6, .47), apart=.03, reach=.50, mass=.1, **A),)
