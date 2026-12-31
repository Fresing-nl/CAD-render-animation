"""A tractor's "body": the fifth wheel, the catwalk before it and the trailer's hoses (task 0883e). x = 0 its middle, z = 0 the frame.

The plate is a casting with its rim turned down, open to the rear, the jaw deep in its throat; it stands on two pins. Fixed, or on
a slide with toothed bars. Sizes: ``tasks/0883/REF-chassis.md``.
"""
from __future__ import annotations

import math

import numpy as np

from ..chassis import _steel as S
from ..chassis._kit import Bench
from ..kit import TOP, bar, plate, rbox, rect, rounded, tube
from ..truck_frame import Body, Field, Option

TILT = .085                                                           # the pins it rocks on, above the frame
HOR = [(-.42, -.46), (-.300, -.4375), (.18, -.40), (.44, -.24), (.44, .24), (.18, .40), (-.300, .4375), (-.42, .46), (-.55, .33), (-.52, .16), (-.30, .055), (-.02, .055), (.028, .0), (-.02, -.055), (-.30, -.055), (-.52, -.16), (-.55, -.33)]


FLAT = [p for p in HOR if p[0] >= -.3001]


def coupling(b, v):
    """The plate with its jaw, lever and stands."""
    c, node = v.close, "plate"
    o = rounded(FLAT, .035, 5 if c else 3 if b.near else 1)            # the flat part …
    if not b.near:
        b.add(plate("FIFTH WHEEL", "grease", rounded(HOR, .035, 1), TOP, .11, .175))
        return
    for s in (1, -1):                                                 # … and its two horns, that slope down to the rear: ramps for the trailer
        h = rounded([(-.300, s * .055), (-.300, s * .4375), (-.42, s * .46), (-.56, s * .33), (-.53, s * .16)][::s], [.001, .001, .03, .04, .04][::s], 4 if c else 2)
        for nm, mat, z0, z1, e in (("FIFTH WHEEL RAMP", "grease", .160, .175, .003), ("FIFTH WHEEL RAMP RIM", "castiron", .118, .160, .003)):
            q = plate(nm, mat, h, TOP, z0, z1, e if c else 0, node)
            t = math.radians(12)
            b.add(q.moved(np.array([[math.cos(t), 0, -math.sin(t)], [0, 1, 0], [math.sin(t), 0, math.cos(t)]]), np.array([-.300, 0, z1]) - np.array([[math.cos(t), 0, -math.sin(t)], [0, 1, 0], [math.sin(t), 0, math.cos(t)]]) @ np.array([-.300, 0, z1])))
    grooves = [rounded([(x0, y - .005), (x1, y - .005), (x1, y + .005), (x0, y + .005)], .004, 2) for x0, x1, y in ((-.27, .20, .20), (-.27, .20, -.20), (-.27, .10, .33), (-.27, .10, -.33), (.12, .36, .09), (.12, .36, -.09))] if c else ()
    b.add(plate("FIFTH WHEEL", "grease", o, TOP, .160, .175, .003, node, grooves))
    if c:
        b.add(plate("FIFTH WHEEL GROOVE", "dark", o, TOP, .1595, .1600, 0, node))
    b.add(plate("FIFTH WHEEL RIM", "castiron", o, TOP, .100, .160, .004 if c else 0, node, [rounded([(-.27, s * .13), (.06, s * .13), (.06, s * .36), (-.27, s * .36)], .04, 3) for s in (1, -1)] if c else ()))
    b.add(plate("FIFTH WHEEL JAW", "steel", rounded([(-.02, -.085), (.095, -.075), (.12, 0), (.095, .075), (-.02, .085), (-.02, .036), (.022, .026), (.032, 0), (.022, -.026), (-.02, -.036)], .008, 3), TOP, .118, .152, .003, node))
    for s in (1, -1):                                                 # the ears it rocks on, and the stands under them
        b.add(rbox("FIFTH WHEEL EAR", "castiron", (.13, .035, .085), (-.0, s * .325, .095), .012, 1, node), rbox("FIFTH WHEEL EAR", "castiron", (.13, .035, .085), (-.0, s * .425, .095), .012, 1, node),
              S.bracket("FIFTH WHEEL STAND", "castiron", rounded([(-.20, .012), (.20, .012), (.10, .060), (.055, .118), (-.055, .118), (-.10, .060)], [.004, .004, .03, .05, .05, .03], 3 if c else 2), *sorted((s * .348, s * .402)), bevel=.004 if c else 0),
              rbox("FIFTH WHEEL STAND", "castiron", (.44, .15, .016), (0, s * .375, .028), .004, 1), tube("FIFTH WHEEL PIN", "steel", [(0, s * .295, TILT), (0, s * .455, TILT)], .022, 14 if c else 7))
        if c:
            b.add(S.bolts("FIFTH WHEEL BOLT", "steel", [(x, s * y, .036) for x in (-.18, -.13, .13, .18) for y in (.325, .425)], (0, 0, 1), .026, .016), S.bolts("FIFTH WHEEL PIN BOLT", "steel", [(0, s * .455, TILT)], (0, s, 0), .024, .012))
    # the release lever comes out on the left
    b.add(tube("RELEASE LEVER", "steel", [(-.10, .10, .125), (-.12, .44, .120), (-.14, .50, .118), (-.14, .72, .110), (-.12, .75, .110), (-.08, .75, .110), (-.06, .72, .110), (-.06, .66, .112)], .009, 8 if c else 4, node))
    if c:
        b.add(tube("LOCK SPRING", "steel", [(-.02 - .010 * t, .11 + .010 * t, .110 + .010 * math.sin(t * 2.1)) for t in np.arange(0, 12, .5)], .003, 4, node), tube("GREASE LINE", "black", [(.36, .05, .112), (.44, .12, .10), (.46, .20, .06), (.45, .30, .03)], .004, 5, node))


def make(v):
    b, c = Bench(v), v.close
    b.boxes = [((1.0, .95, .18), (-.05, 0, .09))]
    coupling(b, v)
    slide = v.slide == "slide"
    if not v.near:
        b.add(rbox("MOUNTING PLATE", "chassis", (.95, .98, .10), (-.05, 0, .05), 0, 0))
    elif slide:                                                       # two rails with teeth, a carriage with its locking wedge
        for s in (1, -1):
            y = s * .375
            b.add(rbox("SLIDE RAIL", "chassis", (1.50, .028, .020), (-.05, y + s * .075, .012), .003, 1), rbox("SLIDE RAIL", "chassis", (1.50, .028, .020), (-.05, y - s * .075, .012), .003, 1), rbox("SLIDE BASE", "chassis", (1.54, .20, .005), (-.05, y, .0025), 0, 0),
                  *[rbox("SLIDE STOP", "castiron", (.03, .16, .035), (x, y, .020), .004, 1) for x in (-.79, .69)])
            if c:
                b.add(*[rbox("SLIDE TOOTH", "chassis", (.020, .020, .016), (float(x), y - s * .053, .013), 0, 0) for x in np.arange(-.74, .66, .040)])
        b.add(rbox("SLIDE LOCK", "castiron", (.16, .62, .030), (0, 0, .030), .008, 1), S.turned("SLIDE CYLINDER", "black", [(0, 0), (.032, 0), (.032, .16), (.012, .162), (.012, .22), (0, .22)], (.10, -.10, .055), (.10, .9, .055), 14 if c else 7))
        plates = [(-.05, 1.54)]
    else:                                                             # a pressed plate with waves, on angles along the rails
        W = [(-.50, 0.0), (-.42, 0.0), (-.395, .012), (.395, .012), (.42, 0.0), (.50, 0.0), (.50, .008), (.415, .008), (.39, .020), (-.39, .020), (-.415, .008), (-.50, .008)]
        b.add(bar("MOUNTING PLATE", "chassis", [(-.55, 0, 0), (.45, 0, 0)], W, [0, 1.0, 0], angle=30) if not c else plate("MOUNTING PLATE", "chassis", rect(-.55, -.49, .45, .49, .03, 3), TOP, .004, .016, .002, holes=[rounded([(-.42, -.20), (.32, -.20), (.32, .20), (-.42, .20)], .06, 4)]))
        plates = [(-.05, 1.0)]
    if v.near:
        for x, L in plates:                                           # the angles that hold it to the rails
            for s in (1, -1):
                b.add(rbox("MOUNTING ANGLE", "chassis", (L, .010, .14), (x, s * .431, -.070), .002, 1), rbox("MOUNTING ANGLE", "chassis", (L, .075, .010), (x, s * .463, -.004), .002, 1))
                if c:
                    b.add(S.bolts("FRAME BOLT", "chassis", [(x + float(q), s * .436, z) for q in np.linspace(-L / 2 + .06, L / 2 - .06, 6) for z in (-.045, -.110)], (0, s, 0), .024, .015))
    catwalk(b, v, .60 if not slide else .80)
    return b.done()


def catwalk(b, v, a):
    """Tread plate from the mounting plate to the cab, on three beams; the post with the hoses, their panel on the cab."""
    c, e = v.close, v.gap - .06
    if e - a <= .15:
        return
    m = (a + e) / 2
    b.add(rbox("CATWALK", "alu", (e - a, 1.55, .004 if v.near else .025), (m, 0, .042 if v.near else .02), 0, 0))
    if not v.near:
        return
    b.add(*[rbox("CATWALK EDGE", "alu", (e - a, .005, .040), (m, s * .7725, .024), 0, 0) for s in (1, -1)], *[rbox("CATWALK EDGE", "alu", (.005, 1.55, .040), (x, 0, .024), 0, 0) for x in (a, e)], *[rbox("CATWALK BEAM", "chassis", (.05, 1.50, .038), (x, 0, .020), .004, 1 if c else 0) for x in (a + .08, e - .08)])
    if c:
        b.add(S.tread("CATWALK TREAD", "alu", a, e, -.77, .77, .044, .050), S.bolts("CATWALK BOLT", "steel", [(x, y, .044) for x in (a + .08, e - .08) for y in (-.70, -.25, .25, .70)], (0, 0, 1), .016, .006))
    post = min(e - .15, a + .35)
    b.add(tube("HOSE POST", "chassis", [(post, -.36, .04), (post, -.36, .52), (post, -.33, .56), (post, .25, .56), (post, .28, .52), (post, .28, .04)], .018, 10 if c else 5), *[rbox("HOSE POST FOOT", "chassis", (.09, .07, .008), (post, y, .048), .002, 1) for y in (-.36, .28)])
    x, z = v.gap - .03, .72
    b.add(rbox("HOSE PANEL", "chassis", (.012, .66, .17), (x + .012, -.04, z), .004, 1), rbox("HOSE PANEL EDGE", "chassis", (.05, .66, .006), (x - .008, -.04, z + .086), 0, 0),
          *[rbox("HOSE PANEL STAY", "chassis", (.030, .040, z - .10), (x + .032, q, (z + .10) / 2 - .008), .003, 1) for q in (-.32, .24)])      # it stands on the frame: a cab tilts away from it
    for y, mat, kind in ((-.30, "red_hose", "air"), (-.15, "yellow_hose", "air"), (.01, "black", "cable"), (.17, "black", "cable")):
        n, k = (110, 11) if c else (34, 0)
        t = np.linspace(0, 1, n)
        axis = np.stack([x - .05 + (post + .02 - x + .05) * t, y + .05 * np.sin(3 * t), z - (z - .60) * t - .30 * np.sin(math.pi * t)], 1)
        ang, w = 2 * math.pi * k * t, np.clip(np.minimum(t, 1 - t) / .06, 0, 1) * (.034 if k else 0)
        b.add(tube("AIR HOSE" if kind == "air" else "TRAILER CABLE", mat, axis + np.stack([w * np.cos(ang) * .5, w * np.cos(ang + 1.57), w * np.sin(ang)], 1), .0065, 5 if c else 4))
        if kind == "air":                                             # the coupling heads: a claw with its cap
            b.add(S.turned("COUPLING HEAD", mat, [(0, 0), (.028, 0), (.036, .008), (.036, .030), (.022, .036), (.022, .05), (0, .05)], (x + .006, y, z), (x - 9, y, z), 16 if c else 8))
        else:
            b.add(rbox("SOCKET", "black", (.055, .085, .085), (x - .020, y, z), .010, 1), rbox("SOCKET LID", "black", (.012, .078, .07), (x - .050, y, z + .022), .005, 1))
        if c:
            b.add(S.turned("HOSE END", "steel", [(.009, 0), (.013, .004), (.013, .030), (.009, .034)], (post + .02, y + .007, .60), (post + .02, y + .007, .5), 8), rbox("HOSE HOLDER", "black", (.05, .035, .045), (post, y + .007, .575), .006, 1))
    if c:
        b.add(tube("WORK LAMP STAY", "chassis", [(x + .012, -.04, z + .06), (x + .012, -.04, z + .16)], .010, 6), S.bolts("HOSE PANEL BOLT", "steel", [(x + .006, q, z + w) for q in (-.35, .27) for w in (-.06, .06)], (-1, 0, 0), .014, .008))


SLIDE = Field("slide", "Fifth wheel", (Option("fixed", "Fixed", 5), Option("slide", "On a slide", 2)))
MODULE = Body("tractor", "Tractor for a semi-trailer", make, weight=5, asks=("gap",), fields=(SLIDE,), length=None, gives=("fifth",), high=lambda v: .2, usual={"rear": ("lamps",)})
