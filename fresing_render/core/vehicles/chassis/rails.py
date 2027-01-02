"""The frame (task 0883e): two channel rails with their holes, the cross members, pipes and cables, the air tanks between the
rails, and what carries the cab. What drives it: ``drivelines/``. x = 0 the front axle, z = 0 the rails' upper edge.

Sizes: rail 8 mm thick (Volvo model range sheets: 266 or 300 mm deep, web and flange 7 or 8 mm), 850 mm wide over the rails; body holes 50 mm
apart, 60 mm under the upper edge (Scania bodybuilder's guide). ``tasks/0883/REF-chassis.md``.
"""
from __future__ import annotations

import math

import numpy as np

from .. import lines
from ..kit import SIDE, bar, plate, revolve, rounded, tube
from ..truck_frame import Shape
from . import _steel as S
from ._steel import rbox
from ._kit import Bench

HIGH, WIDE, WEB, FLANGE = .27, .425, .008, .080                        # the rail's depth, half the frame's width, its web and flange
BAG, MID = .44, .685                                                  # an axle's air springs stand this far before and behind it; the middle of two axles


def members(v) -> list:
    """Where the cross members stand, front to back: [(x, sort)]."""
    end, ax = -v.length, list(v.axles_x)
    fixed = [(ax[0] + .80, "open")]
    for k, x in enumerate(ax):
        fixed.append((x + BAG, "tube") if k == 0 else ((ax[k - 1] + x) / 2, "deep"))
        if k == len(ax) - 1 and x - BAG > end + .2:
            fixed.append((x - BAG, "tube"))
    out = [(x, s) for x, s in fixed if x < -1.62]
    a = -1.62                                                         # behind the gearbox, then no more than 1.15 m free
    if not out or a - out[0][0] > .35:
        out.insert(0, (a, "open"))
    k = 0
    while k < len(out) - 1:
        gap = out[k][0] - out[k + 1][0]
        n = math.ceil(gap / 1.15)
        if n > 1:
            out[k + 1:k + 1] = [(out[k][0] - gap * q / n, "open") for q in range(1, n)]
            k += n - 1
        k += 1
    gap = out[-1][0] - end
    n = math.ceil(gap / 1.0)
    out += [(out[-1][0] - gap * q / n, "open") for q in range(1, n)]
    return [(round(x, 3), s) for x, s in out]


def cross_member(b, x, sort):
    """One cross member between the rails, bolted through their webs."""
    near, close = b.near, b.v.close
    inn = WIDE - WEB
    if sort == "tube":
        b.add(tube("CROSS TUBE", "chassis", [(x, -inn, -.135), (x, inn, -.135)], .057, 18 if close else 8))
    else:
        # Only the separate drive needs room over its transfer shaft.
        shallow = x > -2.35 and "motor" not in b.v._got
        h = .20 if sort == "deep" else .078 if shallow else .155
        w = .10 if sort == "deep" else .075
        P = np.array([(x + w / 2, -inn + .012, -.030), (x + w / 2, inn - .012, -.030)])
        b.add(bar("CROSS MEMBER", "chassis", P, S.cee(w, h, .007, .010, 3 if close else 2), [1.0, 0, 0], angle=30))
        if close and sort == "deep":                                   # a web across it, or it would look empty from behind
            b.add(*[rbox("CROSS MEMBER RIB", "chassis", (w - .012, .006, h - .016), (x - .001, s * .20, -.030 - h / 2), 0, 0) for s in (1, -1)])
    if not near:
        return
    for s in (1, -1):                                                 # its foot on the rail's web, and the bolts' heads outside
        wide, z, dz = (.20, -.135, .15) if sort != "open" else (.17, -.115, .13)
        if close:
            foot = rounded([(x - wide / 2, z - dz / 2 - .02), (x + wide / 2, z - dz / 2 - .02), (x + wide / 2, z + dz / 2 + .01), (x - wide / 2, z + dz / 2 + .01)], .025, 2)
            y0, y1 = sorted((s * inn, s * (inn - .012)))
            b.add(S.bracket("CROSS MEMBER FOOT", "chassis", foot, y0, y1, bevel=0))
            if sort != "tube":                                        # gussets above and below
                for z1 in (-.034, -.026 - (h if sort != "tube" else 0)):
                    o = [(x - wide / 2, s * (inn - .01)), (x + wide / 2, s * (inn - .01)), (x + .035, s * (inn - .11)), (x - .035, s * (inn - .11))]
                    b.add(plate("GUSSET", "chassis", o, np.eye(3), z1 - .006, z1))
            else:
                b.add(revolve("CROSS TUBE FLANGE", "chassis", [(.057, 0), (.085, 0), (.085, .014), (.062, .022), (.057, .022)], 18, "y").moved(np.diag([1., -s, 1.]), (x, s * (inn - .012), -.135)))
            at = S.pattern(x, z, wide - .05, dz - .03, s * WIDE)
            if sort == "deep":
                at += [(x, s * WIDE, z + .06), (x, s * WIDE, z - .06)]
            b.add(S.bolts("FRAME BOLT", "chassis", at, (0, s, 0), .024, .015))


def end_member(b, x):
    """The last one: a pressed plate with large holes and a folded edge; the drawbar coupling is bolted to it."""
    o = [(-.415, -.262), (.415, -.262), (.415, -.008), (-.415, -.008)]
    if not b.near:
        b.block("CROSS MEMBER", "chassis", (.03, 2 * WIDE, .20), (x + .02, 0, -.135), .01, 1)
        return
    f = np.array([[0., 0, 1], [1, 0, 0], [0, 1, 0]])
    from ..kit import circle
    holes = [circle(s * .295, -.135, .048, 16) for s in (1, -1)] + [rounded([(-.055, -.175), (.055, -.175), (.055, -.095), (-.055, -.095)], .02, 3)]
    if b.v.close:
        holes += [circle(s * y, z, .009, 8) for s in (1, -1) for y in (.10, .16, .215) for z in (-.055, -.215)]
    b.add(plate("END MEMBER", "chassis", rounded(o, .02, 2), f, x + .004, x + .014, holes=holes))
    b.add(*[rbox("END MEMBER EDGE", "chassis", (.055, .80, .008), (x + .038, 0, z), .003, 1) for z in (-.012, -.258)])
    if b.v.close:
        b.add(S.bolts("FRAME BOLT", "chassis", [(x + .004, s * .385, z) for s in (1, -1) for z in (-.05, -.135, -.22)], (-1, 0, 0), .024, .015))


def pipes(b, end):
    """Brake pipes and cables in bundles on the inside of the rails, held every 60 cm."""
    a, e, c = -.95, end + .16, b.v.close
    if not c:
        for s in (1, -1):
            b.add(rbox("PIPES", "black", (a - e, .03, .045), ((a + e) / 2, s * .392, -.085), 0, 0))
        return
    a = lines.BUNDLE_START
    b.add(*(line.draw(6) for line in lines.backbone(b.v).lines.values()))
    if "installation" in b.v._got:
        return
    for s in (1, -1):
        for x in (a+.030, e-.030):
            b.add(rbox("DISTRIBUTION BLOCK", "black", (.060, .084, .054), (x, s*.301, -.245), .004, 1))
        for x in np.arange(a-.15, e, -.55):
            b.add(rbox("CLAMP STRAP", "steel", (.024, .158, .005), (float(x), s*.335, -.2675), 0, 0),
                  rbox("PIPE CLAMP", "black", (.024, .085, .036), (float(x), s*.301, -.247), .004, 1),
                  S.bolts("CLAMP BOLT", "zinc", [(x, s*.301, -.270)], (0, 0, -1), .010, .006))


def tanks(b):
    """Two compressed-air tanks between the rails, on their straps."""
    from ..frame_room import reservoirs
    a, L, offset = reservoirs(b.v)
    r = .108
    full = "installation" in b.v._got
    hanger, y, z = (.05, .105, .020), .335, -.285
    if full:
        hanger = (.05, .124, .039)
        if offset < .15:
            hanger, y, z = (.05, .276, .018), .266, -.279
    for s in (1, -1):
        p = [(0, 0), (r * .55, .006), (r * .88, .030), (r, .062), (r, L - .062), (r * .88, L - .030), (r * .55, L - .006), (0, L)]
        b.add(S.turned("AIR TANK", "chassis", p, (a, s * offset, -.385), (a - 1, s * offset, -.385), 20 if b.v.close else 10))
        if b.v.close:
            if "installation" in b.v._got:
                from ._circuits import dryer
                dryer(b, a-L-.10, s, offset)
            else:
                b.add(rbox("DRYER VALVE", "alu", (.085, .084, .061), (a-L-.19, s*.315, -.3005), .009, 1),
                  S.bolts("VALVE STUD", "steel", [(a-L-.19, s*.34, -.331)], (0,0,-1), .016, .009))
            for q in (min(.17,L*.2), L-min(.17,L*.2)-.028) if "installation" in b.v._got else (.17, L-.17):
                b.add(S.turned("AIR TANK STRAP", "steel", [(r, 0), (r + .004, 0), (r + .004, .028), (r, .028)], (a - q, s * offset, -.385), (a - q - 1, s * offset, -.385), 20),
                      rbox("AIR TANK HANGER", "chassis", hanger, (a - q - .014, s * y, z), .005, 1))
            b.add(S.turned("DRAIN VALVE", "steel", [(0, 0), (.010, 0), (.010, .02), (.018, .022), (.018, .028), (0, .028)], (a - L / 2, s * offset, -.49), (a - L / 2, s * offset, -1), 8))


def extensions(b, feet):
    """Dropped box extensions and paired triangulated step brackets.
    Use separate web seats, keeping the diagonal in front of the wheel.
    """
    from ..cab_behind._frame import section
    f = b.v.front
    for s in (-1, 1):
        for x, y, z in feet.get("behind_bumper", ()):
            end = (x+.004, s*y, z)
            root = (f-.056, s*(WIDE-.014), -.137)
            b.add(section("DROPPED EXTENSION", root, end, .074, .089, .006, "chassis"),
                  rbox("EXTENSION SOCKET", "steel", (.143, .024, .176), (f-.071, s*(WIDE+.008), -.14), .005, 1),
                  rbox("RECOVERY FLANGE", "steel", (.015, .110, .092), (x-.006, s*y, z), .003, 1))
            for dz in (-.19, -.084):
                b.add(S.bolts("EXTENSION BOLT", "steel", [(f-t, s*(WIDE+.020), dz) for t in (.034, .108)],
                              (0, s, 0), .024, .016))
        for x, y, z in feet.get("behind_steps", ()):
            # An outlying toe (low-entry cab) picks up the dropped extension.
            a = min(x, f-.067)
            h = -.075
            if x > f and feet.get("behind_bumper"):
                end, _, bottom = feet["behind_bumper"][0]
                a = min(x, end-.052)
                h = -.137 + (bottom+.137)*(a-f+.056)/(end-f+.056) + .038
            b.add(rbox("OUTRIGGER SEAT", "chassis", (.085, .024, .167), (a, s*(WIDE+.009), h-.058), .005, 1),
                  rbox("OUTRIGGER TOE PLATE", "steel", (.055, .013, .060), (x, s*(y-.006), z-.008), .003, 1))
            for dz in (0., -.115):
                b.add(section("STEP OUTRIGGER", (a, s*(WIDE+.015), h+dz), (x, s*(y-.009), z+dz*.15),
                              .033, .031, .003, "chassis"),
                      S.bolts("OUTRIGGER BOLT", "steel", [(a+dx, s*(WIDE+.021), h+dz) for dx in (-.026,.026)],
                              (0, s, 0), .018, .014))


def cab_feet(b):
    """What carries the cab: the tilting bearings at the front, the foot of the tilt cylinder, and the bearers for the springs behind."""
    v, c = b.v, b.v.close
    if v.full:  # The Full cab supplies the two forks and spring brackets.
        from .services import panel_bearer
        panel_bearer(b)
        return extensions(b, v._got.get("cab_feet", {}))
    f, r = v.front - .14, v.cab_back - .04
    for s in (1, -1):
        y0, y1 = sorted((s * WIDE, s * (WIDE + .030)))
        o = rounded([(f - .16, -.20), (f + .10, -.20), (f + .11, -.02), (f + .05, .13), (f - .05, .13), (f - .15, -.02)], [.02, .02, .03, .04, .04, .03], 3 if c else 1)
        b.add(S.bracket("CAB BEARING", "castiron", o, y0, y1, holes=[(f - .02, -.05, .028)] if c else ()))
        if c:
            b.add(*S.eye("CAB BEARING EYE", "castiron", (f, s * (WIDE + .045), .10), .042, .075), S.bolts("FRAME BOLT", "chassis", [(f + dx, s * (WIDE + .030), z) for dx in (-.11, .06) for z in (-.16, -.09)], (0, s, 0), .026, .016),
                  rbox("CAB BEARING RIB", "castiron", (.014, .05, .16), (f - .09, s * (WIDE + .05), -.09), .003, 1))
        # behind: an arm out from the rail to y = 0.60 and a foot for damper and spring
        o = rounded([(r - .085, -.22), (r + .085, -.22), (r + .085, -.03), (r - .085, -.03)], .02, 2)
        b.add(S.bracket("CAB BEARER FOOT", "castiron", o, *sorted((s * WIDE, s * (WIDE + .014)))),
              rbox("CAB BEARER", "castiron", (.11, .20, .030), (r, s * .525, -.055), .008, 1))
        if c:
            b.add(plate("CAB BEARER RIB", "castiron", [(s * (WIDE + .012), -.21), (s * (WIDE + .012), -.068), (s * .61, -.068), (s * .60, -.085)], np.array([[0., 0, 1], [1, 0, 0], [0, 1, 0]]), r - .008, r + .008),
                  S.bolts("FRAME BOLT", "chassis", S.pattern(r, -.125, .11, .13, s * (WIDE + .014)), (0, s, 0), .024, .015),
                  S.bolts("CAB BEARER BOLT", "steel", [(r + q, s * .575, -.040) for q in (-.038, .038)], (0, 0, 1), .019, .014))
    if c:                                                           # the tilt cylinder's foot, on the right behind the front axle
        x = v.front - .75
        b.add(*[S.bracket("TILT CYLINDER FOOT", "castiron", rounded([(x - .08, -.17), (x + .08, -.17), (x + .04, .035), (x - .04, .035)], .02, 2), -WIDE - q - .010, -WIDE - q) for q in (.012, .066)],
              rbox("TILT CYLINDER FOOT", "castiron", (.17, .012, .15), (x, -WIDE - .006, -.10), .003, 1),
              tube("TILT CYLINDER PIN", "steel", [(x, -WIDE - .002, .005), (x, -WIDE - .086, .005)], .014, 10))


def rails(v):
    b = Bench(v)
    end, h = -v.length, HIGH / 2
    b.boxes = [((v.length - .5, .95, .30), ((-.5 - v.length) / 2, 0, -.14))]
    if not v.near:
        for s in (1, -1):
            b.add(rbox("CHASSIS RAIL", "chassis", (v.front - end, .06, HIGH), ((v.front + end) / 2, s * .40, -h), 0, 0))
        if "motor" in v._got:
            b.add(rbox("UNDER THE CAB", "castiron", (1.9, .60, .50), (-.35, 0, -.25), 0, 0))
        return b.done()
    ms = members(v)
    holes, taken = [], [x for x, _s in ms] + [v.cab_back - .04, v.front - .14]
    free = lambda x, w: all(abs(x - t) > w for t in taken)                                             # noqa: E731
    if v.close:                                                       # the row for the body, 50 mm apart, and the larger ones pipes go through
        holes += [(float(x), -.060, .0068) for x in np.arange(-1.10, end + .10, -.05) if free(x, .11)]
        holes += [(float(x), -.215, .0068) for x in np.arange(-1.15, end + .10, -.10) if free(x, .13)]
    big = [(float(x), -.140, .021) for x in np.arange(-1.30, end + .15, -.45) if free(x, .13)]
    holes += big
    from . import _circuits
    net = _circuits.network(v) if "installation" in v._got else None
    if net:
        _circuits.fit(b, net)
    for s in (1, -1):
        drill = list(_circuits.ports(net, s)) if net else []
        b.add(*S.channel("CHASSIS RAIL", "chassis", v.front, end, s * WIDE, s, HIGH, FLANGE, WEB, holes+drill, 4 if v.close else 2))
    for x, sort in ms:
        cross_member(b, x, sort)
    end_member(b, end)
    if "motor" in v._got:
        from . import _previous
        b.add(tube("FRONT CROSS TUBE", "chassis", [(v.front - .06, -.417, -.13), (v.front - .06, .417, -.13)], .05, 14 if v.close else 6))
        (_previous.motor if v.motor == "electric" else _previous.engine)(b)
    else:
        f = v.front - .06                                                 # the front cross member hangs below the rails: the coolers stand over it
        b.add(tube("FRONT CROSS TUBE", "chassis", [(f, -.425, -.462), (f, .425, -.462)], .042, 14 if v.close else 6),
              *[S.bracket("FRONT CROSS TUBE BRACKET", "chassis", rounded([(f - .07, -.514), (f + .05, -.514), (f + .055, -.10), (f - .09, -.10)], .02, 2), *sorted((s * WIDE, s * (WIDE + .010)))) for s in (1, -1)])
        if v.close:
            for s in (1, -1):
                b.add(S.bolts("CROSS TUBE BOLT", "steel", S.pattern(f-.02, -.179, .082, .09, s*.435), (0, s, 0), .024, .014))
    pipes(b, end)
    tanks(b)
    cab_feet(b)
    return b.done()


MODULE = Shape("rails", "Frame", rails, version=3, full=True, asks=("length", "front", "axles_x", "cab_back", "panel_x", "power_source"))
