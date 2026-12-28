"""The frame (task 0883e): two channel rails with their holes, the cross members, engine and gearbox (or electric motor), pipes and cables,
the air tanks between the rails, and what carries the cab. x = 0 the front axle, z = 0 the rails' upper edge.

Sizes: rail 8 mm thick (Volvo model range sheets: 266 or 300 mm deep, web and flange 7 or 8 mm), 850 mm wide over the rails; body holes 50 mm
apart, 60 mm under the upper edge (Scania bodybuilder's guide). ``tasks/0883/REF-chassis.md``.
"""
from __future__ import annotations

import math

import numpy as np

from ..kit import SIDE, bar, plate, revolve, rounded, tube
from ..truck_frame import Shape
from . import _steel as S
from ._steel import rbox
from ._kit import Bench

HIGH, WIDE, WEB, FLANGE = .27, .425, .008, .080                        # the rail's depth, half the frame's width, its web and flange
BAG, MID = .44, .685                                                  # an axle's air springs stand this far before and behind it; the middle of two axles
SHAFT = (-1.47, -.27)                                                 # where the propeller shaft begins: the gearbox' flange (x, z)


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
        h = .20 if sort == "deep" else .155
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


def engine(b):
    """Six cylinders in line with its gearbox, low between the rails: what one sees through the wheel arch and from below."""
    v, c = b.v, b.v.close
    n = 20 if c else 10
    R = lambda hy, hz, z, p=6.0: S.ring(hy, hz, p, n, 0, z)                                            # noqa: E731
    b.add(S.loft("ENGINE BLOCK", "castiron", [(.56, R(.17, .20, -.20)), (.54, R(.19, .23, -.20)), (-.52, R(.19, .23, -.20)), (-.55, R(.20, .24, -.20))]),
          S.loft("SUMP", "castiron", [(.50, R(.13, .06, -.46)), (.48, R(.17, .09, -.46)), (.16, R(.17, .09, -.46)), (.09, R(.17, .06, -.44)), (-.10, R(.17, .06, -.44)), (-.17, R(.17, .14, -.49)), (-.50, R(.17, .14, -.49)), (-.52, R(.13, .10, -.48))]),
          S.loft("ENGINE HEAD", "castiron", [(.53, R(.13, .06, .07)), (-.53, R(.13, .06, .07))]),
          S.loft("VALVE COVER", "black", [(.52, R(.10, .045, .14)), (.50, R(.125, .06, .14)), (-.50, R(.125, .06, .14)), (-.52, R(.10, .045, .14))]))
    # bell housing, gearbox, its output flange
    G = [(-.55, .27, .27, -.21), (-.60, .27, .27, -.21), (-.74, .19, .21, -.23), (-.76, .185, .205, -.23), (-1.24, .175, .195, -.235), (-1.27, .16, .18, -.24), (-1.38, .11, .13, -.26), (-1.40, .10, .11, -.265)]
    b.add(S.loft("GEARBOX", "alu", [(x, S.ring(y, h, 2.6 if x > -.7 else 3.6, n, 0, z)) for x, y, h, z in G]))
    b.add(S.turned("GEARBOX FLANGE", "castiron", [(.055, 0), (.055, .03), (.080, .035), (.080, .05), (0, .05)], (-1.40, 0, SHAFT[1]), (-1.47, 0, SHAFT[1]), n))
    if not c:
        return
    b.add(*[rbox("GEARBOX RIB", "alu", (.010, .37, .40), (x, 0, -.235), .05, 1) for x in (-.86, -.98, -1.10)],
          rbox("GEAR ACTUATOR", "black", (.34, .17, .075), (-1.0, .03, -.02), .02, 1), S.turned("CLUTCH CYLINDER", "black", [(0, 0), (.05, 0), (.055, .01), (.055, .10), (0, .11)], (-.70, -.19, -.16), (-.86, -.19, -.16), 12),
          S.turned("STARTER", "castiron", [(0, 0), (.05, 0), (.055, .01), (.055, .20), (.04, .22), (0, .22)], (-.52, .235, -.32), (-.25, .235, -.32), 12),
          S.loft("INTAKE", "grey", [(.46, S.ring(.022, .035, 3, 12, .262, .05)), (.44, S.ring(.036, .05, 3, 12, .262, .05)), (-.44, S.ring(.036, .05, 3, 12, .262, .05)), (-.46, S.ring(.022, .035, 3, 12, .262, .05))]),
          *[rbox("INTAKE RUNNER", "grey", (.070, .11, .050), (x, .185, .058), .010, 1) for x in np.linspace(.40, -.40, 6)], S.hose("CHARGE AIR PIPE", "grey", [(.40, .262, .06), (.52, .262, .06), (.60, .25, .02), (.64, .20, -.10)], .034, 12, 3),
          *[rbox("VALVE COVER RIB", "black", (.012, .215, .010), (x, 0, .201), .004, 1) for x in np.linspace(.42, -.42, 7)], rbox("VALVE COVER EDGE", "castiron", (1.03, .262, .012), (0, 0, .094), .004, 1),
          S.turned("OIL CAP", "black", [(.034, 0), (.036, .004), (.036, .024), (.028, .030), (0, .030)], (.34, .05, .198), (.34, .05, 9), 14),
          S.bolts("VALVE COVER BOLT", "steel", [(x, s * .126, .100) for s in (1, -1) for x in np.linspace(.46, -.46, 7)], (0, 0, 1), .014, .010),
          *[rbox("ENGINE RIB", "castiron", (.016, .398, .30), (x, 0, -.21), .004, 1) for x in np.linspace(.36, -.36, 5)],
          rbox("CONTROL UNIT", "black", (.26, .030, .16), (-.28, .212, -.13), .008, 1), S.hose("ENGINE LOOM", "black", [(.45, .15, .115), (.10, .150, .125), (-.30, .150, .125), (-.44, .18, .02), (-.34, .235, -.05)], .012),
          S.turned("ALTERNATOR", "alu", [(0, 0), (.05, 0), (.068, .012), (.068, .10), (.05, .115), (0, .115)], (.50, .235, -.03 - .05), (0, .235, -.08), 16),
          tube("EXHAUST MANIFOLD", "castiron", [(.40, -.235, .02), (-.36, -.235, .02)], .035, 10),
          S.turned("TURBO", "castiron", [(0, 0), (.04, 0), (.085, .02), (.092, .05), (.075, .08), (.045, .09), (.045, .12), (.08, .13), (.085, .17), (.04, .19), (0, .19)], (.06, -.30, -.04), (-.13, -.30, -.04), 16),
          S.turned("OIL FILTER", "black", [(0, 0), (.045, 0), (.05, .01), (.05, .17), (.035, .185), (0, .185)], (-.10, .25, -.18), (-.10, .25, -.37), 12),
          S.turned("OIL FILTER", "black", [(0, 0), (.045, 0), (.05, .01), (.05, .17), (.035, .185), (0, .185)], (.02, .25, -.18), (.02, .25, -.37), 12))
    b.add(S.bolts("SUMP BOLT", "steel", [(x, s * .182, -.395) for s in (1, -1) for x in np.linspace(.42, -.46, 8)], (0, 0, -1), .013, .010),
          S.bolts("BELL BOLT", "steel", [(-.60, .255 * math.cos(a), -.21 + .255 * math.sin(a)) for a in np.radians(np.arange(12) * 30 + 15)], (-1, 0, 0), .015, .012))
    for r, y, z in ((.095, 0, -.22), (.06, .17, -.03), (.05, -.16, -.08), (.045, .05, -.02)):               # the belt drive before the block
        b.add(S.turned("PULLEY", "steel", [(0, 0), (r * .4, 0), (r * .4, .02), (r, .02), (r, .045), (r * .4, .045), (0, .05)], (.565, y, z), (.70, y, z), 18))
    b.add(tube("BELT", "rubber", [(.597, .0, -.318), (.597, -.21, -.09), (.597, -.14, -.03), (.597, .05, .026), (.597, .20, .022), (.597, .232, -.04)], .006, 5, closed=True))
    for x in (.42, -.62):                                             # the engine's feet on the rails
        for s in (1, -1):
            o = [(x - .06, -.22), (x + .06, -.22), (x + .08, -.06), (x - .08, -.06)]
            y0, y1 = sorted((s * (WIDE - WEB), s * (WIDE - WEB - .012)))
            b.add(S.bracket("ENGINE FOOT", "castiron", o, y0, y1, bevel=0), rbox("ENGINE FOOT", "castiron", (.09, .22, .035), (x, s * .30, -.205), .01, 1),
                  S.turned("ENGINE MOUNT", "rubber", [(0, 0), (.05, 0), (.055, .02), (.05, .045), (0, .045)], (x, s * .335, -.187), (x, s * .335, -.1), 12))


def motor(b):
    """An electric truck: an axle motor with its gearbox, the inverters above it, and the orange cables."""
    n = 24 if b.v.close else 12
    b.add(S.turned("E-MOTOR", "alu", [(0, 0), (.15, 0), (.19, .02), (.19, .45), (.175, .47), (.14, .50), (.14, .56), (.10, .62), (0, .62)], (-.78, 0, -.24), (-1.42, 0, -.24), n),
          S.turned("GEARBOX FLANGE", "castiron", [(.055, 0), (.055, .03), (.080, .035), (.080, .05), (0, .05)], (-1.40, 0, SHAFT[1]), (-1.47, 0, SHAFT[1]), n),
          rbox("INVERTER", "alu", (.62, .56, .16), (.10, 0, .02), .02, 1), rbox("INVERTER", "alu", (.50, .50, .14), (.10, 0, -.16), .02, 1), rbox("COOLING PUMP", "black", (.22, .20, .16), (-.40, .16, -.14), .03, 1))
    if not b.v.close:
        return
    b.add(*[S.turned("E-MOTOR RIB", "alu", [(.188, 0), (.200, .002), (.200, .008), (.188, .010)], (x, 0, -.24), (x - 1, 0, -.24), n) for x in np.linspace(-.83, -1.18, 8)],
          *[S.hose("HIGH-VOLTAGE CABLE", "orange_plate", [(-.20, y, .03), (-.42, y, .06), (-.72, y * .8, .02), (-.95, y * .6, -.035)], .013, 7) for y in (-.10, 0.0, .10)],
          *[rbox("INVERTER RIB", "alu", (.56, .008, .014), (.10, y, .105), 0, 0) for y in np.linspace(-.24, .24, 9)],
          S.bolts("INVERTER BOLT", "steel", [(x, y, .10) for x in (-.18, .38) for y in (-.255, .255)], (0, 0, 1), .013, .010))


def pipes(b, end):
    """Brake pipes and cables in bundles on the inside of the rails, held every 60 cm."""
    a, e, c = -.95, end + .16, b.v.close
    if not c:
        for s in (1, -1):
            b.add(rbox("PIPES", "black", (a - e, .03, .045), ((a + e) / 2, s * .392, -.085), 0, 0))
        return
    for s, rows in ((1, ((.402, -.060, .0065, "black"), (.402, -.078, .0065, "yellow_hose"), (.402, -.096, .0065, "red_hose"), (.387, -.069, .0065, "black"), (.385, -.092, .012, "black"))),
                    (-1, ((.398, -.070, .016, "black"), (.402, -.100, .009, "black"), (.383, -.094, .009, "black")))):
        for y, z, r, mat in rows:
            b.add(tube("PIPE", mat, [(a, s * y, z), (e, s * y, z)], r, 6))
        for x in np.arange(a - .15, e, -.60):
            b.add(rbox("PIPE CLAMP", "black", (.024, .050, .066), (float(x), s * .392, -.080), 0, 0))
    # brake valves on the frame, their pipes going down to the axles
    for k, x in enumerate(b.v.axles_x):
        b.add(rbox("BRAKE VALVE", "alu", (.13, .10, .085), (x + .28, .29, -.16), .015, 1), S.turned("BRAKE VALVE", "black", [(0, 0), (.036, 0), (.04, .008), (.04, .05), (0, .055)], (x + .28, .29, -.11), (x + .28, .29, 0), 12))
        b.add(S.hose("BRAKE HOSE", "black", [(x + .28, .24, -.17), (x + .20, .18, -.24), (x + .05, .16, -.27), (x - .02, .22, -.36)], .008))


def tanks(b):
    """Two compressed-air tanks between the rails, on their straps."""
    a = min(-1.75, b.v.axles_x[0] + 1.62)
    L, r = .72, .108
    for s in (1, -1):
        p = [(0, 0), (r * .55, .006), (r * .88, .030), (r, .062), (r, L - .062), (r * .88, L - .030), (r * .55, L - .006), (0, L)]
        b.add(S.turned("AIR TANK", "chassis", p, (a, s * .178, -.385), (a - 1, s * .178, -.385), 20 if b.v.close else 10))
        if b.v.close:
            for q in (.17, L - .17):
                b.add(S.turned("AIR TANK STRAP", "steel", [(r, 0), (r + .004, 0), (r + .004, .028), (r, .028)], (a - q, s * .178, -.385), (a - q - 1, s * .178, -.385), 20),
                      rbox("AIR TANK HANGER", "chassis", (.05, .105, .020), (a - q - .014, s * .335, -.285), .005, 1))
            b.add(S.turned("DRAIN VALVE", "steel", [(0, 0), (.010, 0), (.010, .02), (.018, .022), (.018, .028), (0, .028)], (a - L / 2, s * .178, -.49), (a - L / 2, s * .178, -1), 8))


def cab_feet(b):
    """What carries the cab: the tilting bearings at the front, the foot of the tilt cylinder, and the bearers for the springs behind."""
    v, c = b.v, b.v.close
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
    if c:                                                             # the tilt cylinder's foot, on the right behind the front axle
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
    for s in (1, -1):
        b.add(*S.channel("CHASSIS RAIL", "chassis", v.front, end, s * WIDE, s, HIGH, FLANGE, WEB, holes, 4 if v.close else 2))
    for x, sort in ms:
        cross_member(b, x, sort)
    end_member(b, end)
    b.add(tube("FRONT CROSS TUBE", "chassis", [(v.front - .06, -.417, -.13), (v.front - .06, .417, -.13)], .05, 14 if v.close else 6))
    if v.motor != "axle":                                             # (motors on the axle itself: nothing between the rails)
        (motor if v.motor == "electric" else engine)(b)
    pipes(b, end)
    tanks(b)
    cab_feet(b)
    return b.done()


MODULE = Shape("rails", "Frame", rails, asks=("length", "front", "axles_x", "cab_back", "motor"))
