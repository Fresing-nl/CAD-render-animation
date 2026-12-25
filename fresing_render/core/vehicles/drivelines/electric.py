"""Electric drives (task 0896a): the motor with its gearbox in the frame, motors at the driven axle, what stands under the cab instead of an engine
(inverters, pumps, the box that shares out the current), and a fuel cell.

Same coordinates as the engines: x = 0 where an engine would end, z = 0 the line its crankshaft would have; the motor lies behind (x negative) and
its flange ends at −``MOTOR``. The motors of an axle: x = 0 the axle, z = 0 the wheels' middle. High voltage is orange, always.
"""
from __future__ import annotations

import math

import numpy as np

from ..chassis import _steel as S
from ..chassis._steel import rbox
from ..kit import SIDE, plate, rounded, tube
from . import _draw as D

MOTOR, LOW = .84, .115                                                 # its length; how far its shaft lies below the crankshaft's line: the inverter stays under the frame's edge
HV = "orange_plate"


def cable(b, pts, r=.0135, ends=(1, 1)):
    """A high-voltage cable with its glands."""
    if not b.near:
        return
    b.add(tube("HIGH-VOLTAGE CABLE", HV, pts, r, 9 if b.c else 5, spline=5 if b.c else 1))
    if b.c:
        P = np.asarray(pts, float)
        for on, a, e in ((ends[0], P[0], P[1]), (ends[1], P[-1], P[-2])):
            if on:
                b.add(S.turned("CABLE GLAND", "zinc", [(0, 0), (r * 1.7, 0), (r * 1.7, .010), (r * 1.35, .012), (r * 1.35, .026), (0, .026)], a, e, 8))


def warning(b, x, z, y, side=1, s=.034):
    """The yellow triangle with its flash."""
    if not b.c:
        return
    y0 = side * y
    b.add(plate("WARNING SIGN", "yellow_hose", rounded([(x - s, z - s * .8), (x + s, z - s * .8), (x, z + s * .9)], s * .15, 2), SIDE, *sorted((y0, y0 + side * .0015))),
          plate("WARNING SIGN", "dark", [(x + s * .10, z + s * .42), (x - s * .30, z - s * .16), (x - s * .02, z - s * .12), (x - s * .10, z - s * .62), (x + s * .30, z - s * .02), (x + s * .02, z - s * .06)], SIDE, *sorted((y0, y0 + side * .0022))))


def finned(b, name, mat, x0, L, y, z, r, node="body", rings=9):
    """A motor's drum: a jacket with rings, a flange at each end."""
    n = 40 if b.c else 12
    p = [(0, 0), (r * .80, 0), (r + .012, .004), (r + .012, .022), (r, .026)]
    if b.c:
        for x in np.linspace(.045, L - .050, rings):
            p += [(r, x), (r + .008, x + .003), (r + .008, x + .010), (r, x + .013)]
    p += [(r, L - .026), (r + .012, L - .022), (r + .012, L - .004), (r * .80, L), (0, L)]
    return S.turned(name, mat, p, (x0, y, z), (x0 - 1, y, z), n, node=node)


def motor(v):
    """The motor and its gearbox in the frame, the inverter on top of them; the flange is where a gearbox' would be."""
    b = D.Drive(v)
    b.tilt = 0
    c, P, L = b.c, b.paint, MOTOR
    if not b.near:
        b.add(S.turned("E-MOTOR", "cast_alu", [(0, 0), (.20, 0), (.20, .50), (.08, L), (0, L)], (-.10, 0, 0), (-9, 0, 0), 8), rbox("INVERTER", "alu", (.44, .40, .09), (-.32, 0, .27), 0, 0))
        return _lower(b).done()
    n = 40 if c else 12
    b.add(finned(b, "E-MOTOR", P, -.10, .36, 0, .010, .190), finned(b, "E-MOTOR", "cast_alu", -.08, .04, 0, .010, .150, rings=0))
    r = lambda hy, hz, z, p=4.0: S.ring(hy, hz, p, n, 0, z)                                            # noqa: E731
    b.add(S.loft("REDUCTION GEAR", "cast_alu", [(-.462, r(.205, .205, .010, 2.4)), (-.478, r(.205, .205, .010, 2.4)), (-.482, r(.188, .205, -.010)), (-.60, r(.182, .200, -.012)), (-.604, r(.196, .214, -.012)), (-.620, r(.196, .214, -.012)), (-.624, r(.170, .180, -.010, 3)), (-.700, r(.125, .130, 0, 2.4)), (-.790, r(.102, .102, 0, 2))], "x", 36))
    b.spin("flange", (-L, 0, -LOW))
    b.add(S.turned("OUTPUT FLANGE", "castiron", [(0, 0), (.075, 0), (.075, .015), (.050, .020), (.045, .055), (0, .055)], (-L, 0, 0), (9, 0, 0), n, node="flange"))
    # the inverter: a flat box with ribs on feet, its lid screwed down all round
    zi = .262
    b.add(rbox("INVERTER", "alu", (.47, .43, .085), (-.335, 0, zi + .010), .016, 2 if c else 0), rbox("INVERTER LID", "alu", (.45, .41, .012), (-.335, 0, zi + .056), .004, 1), rbox("COOLING PUMP", "black", (.13, .10, .10), (-.045, .13, .10), .02, 1))
    if not c:
        _feet(_lower(b))
        motor.ports = b.ports
        return b.done()
    b.add(*[rbox("INVERTER RIB", "alu", (.40, .007, .014), (-.335, y, zi + .066), 0, 0) for y in np.linspace(-.17, .17, 11)], S.bolts("INVERTER BOLT", "steel", [(-.335 + u, w, zi + .050) for u, w in D.along(rounded([(-.218, -.198), (.218, -.198), (.218, .198), (-.218, .198)], .01, 2), .11)], (0, 0, 1), .012, .010),
          *[rbox("INVERTER FOOT", "cast_alu", (.040, .035, .075), (x, s * .150, .190), .006, 1) for x in (-.16, -.50) for s in (1, -1)],
          S.bolts("REDUCTION GEAR BOLT", "steel", [(-.478, u, w) for u, w in D.along(S.ring(.196, .196, 2.4, 40, 0, .010), .085)], (-1, 0, 0), .014, .010), S.bolts("REDUCTION GEAR BOLT", "steel", [(-.604, u, w) for u, w in D.along(S.ring(.187, .204, 4, 40, 0, -.012), .080)], (1, 0, 0), .014, .010))
    for s in (1, -1):
        b.add(*D.ribs_x("REDUCTION GEAR RIB", "cast_alu", (-.51, -.54, -.57), .184, s, -.13, .11, .008), rbox("REDUCTION GEAR RIB", "cast_alu", (.11, .016, .008), (-.54, s * .184, .0), .003, 1))
        warning(b, -.335, zi + .015, .216, s)
    b.add(S.turned("E-MOTOR COVER", "cast_alu", [(0, 0), (.095, 0), (.100, .005), (.100, .012), (0, .012)], (-.081, 0, .010), (9, 0, .010), 36), S.bolts("E-MOTOR BOLT", "steel", [(-.069, .088 * math.cos(t), .010 + .088 * math.sin(t)) for t in np.radians(np.arange(8) * 45)], (1, 0, 0), .012, .008))
    for k, y in enumerate((-.060, 0, .060)):                          # three phases down to the motor
        cable(b, [(-.100, y, zi + .02), (-.055, y, zi + .015), (-.030, y * .95, zi - .03), (-.040, y * .9, .150), (-.075, y * .85, .115)], .012)
    cable(b, [(-.570, .10, zi + .02), (-.625, .12, zi + .02), (-.66, .19, zi - .02), (-.62, .255, .19), (-.45, .275, .20), (-.12, .285, .20), (.0, .285, .185)], ends=(1, 0))
    cable(b, [(-.570, .05, zi + .02), (-.640, .07, zi + .02), (-.69, .17, zi - .03), (-.65, .265, .15), (-.45, .280, .165), (-.12, .285, .165), (.0, .285, .150)], ends=(1, 0))
    for z, y in ((.215, -.216), (.165, -.205)):
        D.pipe(b, "COOLANT HOSE", "rubber", [(-.45, y + .03, z + .04), (-.45, y - .035, z + .04), (-.42, y - .065, z + .02), (-.25, y - .075, z), (-.08, y - .07, z - .03), (.02, -.17, .02)], .014, 10, 4, True)
    D.loom(b, [(-.560, -.12, zi + .03), (-.62, -.14, zi + .02), (-.67, -.18, .18), (-.64, -.19, .10)], .008)
    _feet(_lower(b))
    motor.ports = b.ports
    return b.done()


def _lower(b):
    b.out = [p.moved(t=(0, 0, -LOW)) for p in b.out]
    return b


def _feet(b):
    if b.v._got.get("rail"):
        for x in (-.15, -.54):
            for s in (1, -1):
                D.foot(b, "E-MOTOR", x, s, .155)


def box(b, name, size, at, mat="alu", ribs=0, bolts=True):
    """A closed case of electronics: a lid with its bolts, ribs on it."""
    (sx, sy, sz), (x, y, z) = size, at
    b.add(rbox(name, mat, size, at, .012, 2 if b.c else 0))
    if not b.c:
        return
    b.add(rbox(name + " LID", mat, (sx - .014, sy - .014, .008), (x, y, z + sz / 2 + .003), .003, 1))
    if ribs:
        b.add(*[rbox(name + " RIB", mat, (sx * .84, .006, .010), (x, y + w, z + sz / 2 + .010), 0, 0) for w in np.linspace(-sy * .38, sy * .38, ribs)])
    if bolts:
        b.add(S.bolts(name + " BOLT", "steel", [(x + u, y + w, z + sz / 2 + .006) for u, w in D.along(rounded([(-sx / 2 + .016, -sy / 2 + .016), (sx / 2 - .016, -sy / 2 + .016), (sx / 2 - .016, sy / 2 - .016), (-sx / 2 + .016, sy / 2 - .016)], .004, 1), .14)], (0, 0, 1), .010, .007))


def _radiator(b):
    """The fan of the cooling rounds, driven by a motor of its own, and where their hoses end."""
    x, y, z = FAN
    D.fan(b, "fan", x, y, z, .235, 7, False, 1.0, hub=.075)
    b.add(S.turned("FAN MOTOR", "black", [(0, 0), (.055, 0), (.060, .006), (.060, .075), (.040, .085), (0, .085)], (x - .125, y, z), (9, y, z), 24 if b.c else 8), *[tube("FAN MOTOR ARM", "black", [(x - .075, .05 * math.cos(t), z + .05 * math.sin(t)), (x - .055, .262 * math.cos(t), z + .262 * math.sin(t))], .009, 6 if b.c else 4) for t in np.radians((30, 150, 270))])
    b.ports.update(fan=FAN, water_in=(1.13, -.205, -.08), water_out=(1.13, -.225, .10))


FAN = (1.27, 0.0, .075)


def power(v):
    """What stands in the engine's place on an electric truck: a frame with the boxes that charge, share out and turn the current, the air
    compressor, the pumps with the hoses of three cooling rounds, a fan before its radiator."""
    b = D.Drive(v)
    c = b.c
    if not b.near:
        b.add(rbox("POWER ELECTRONICS", "alu", (.95, .52, .42), (.62, 0, .04), 0, 0))
        return b.done()
    _tray(b, .02, 1.12)
    box(b, "CURRENT BOX", (.50, .50, .17), (.84, 0, -.05), ribs=9)
    box(b, "CHARGER", (.40, .50, .17), (.33, 0, -.05), ribs=9)
    box(b, "INVERTER", (.44, .34, .13), (.84, .09, .14), ribs=7), box(b, "CONVERTER", (.28, .30, .11), (.32, .11, .13), "black", 6)
    D.compressor(b, .17, -.20, .13, -1)
    b.add(S.turned("COMPRESSOR MOTOR", "cast_alu", [(0, 0), (.072, 0), (.076, .006), (.076, .17), (.060, .184), (0, .184)], (.375, -.20, .13), (9, -.20, .13), 24 if c else 8))
    for q, x in enumerate((.70, .84, .98)):
        b.add(S.turned("COOLING PUMP", "black", [(0, 0), (.036, 0), (.040, .006), (.040, .075), (.030, .085), (0, .085)], (x, -.20, .040), (x, -.20, 9), 18 if c else 7), S.turned("COOLING PUMP", "cast_alu", [(.030, 0), (.048, .002), (.048, .030), (.030, .034), (0, .034)], (x, -.20, .122), (x, -.20, 9), 18 if c else 7))
        if c:
            D.pipe(b, "COOLANT HOSE", "rubber", [(x, -.20, .15), (x, -.20, .20), (x + .02, -.235, .225 + .012 * q), (x + .10, -.245, .215), (1.12, -.250 + .012 * q, .15 - .05 * q)], .015, 10, 5, True)
            D.plug(b, (x - .03, -.225, .09), (0, -1, 0), (.022, .026, .018))
    if c:
        for q, y in enumerate((.02, .08, .16, .22)):
            cable(b, [(.62, y, .14), (.565, y, .145), (.53, y * .9 + .01, .16), (.47, y * .8 + .02, .15)], .0125)
        cable(b, [(1.095, .20, -.05), (1.13, .21, -.05), (1.145, .26, -.01), (1.10, .282, .05), (.90, .284, .058), (.40, .284, .058), (.10, .284, .062), (.0, .285, .070)], ends=(1, 0))
        cable(b, [(1.095, .14, -.05), (1.14, .15, -.05), (1.165, .24, -.03), (1.12, .278, .015), (.90, .284, .022), (.40, .284, .022), (.10, .284, .027), (.0, .285, .035)], ends=(1, 0))
        cable(b, [(.54, -.18, .19), (.60, -.17, .19), (.625, -.08, .17), (.66, -.04, .16)], .010)
        for x, y, z in ((.84, .2515, -.05), (.33, .2515, -.05), (.84, .261, .14)):
            warning(b, x, z, y)
        warning(b, .84, -.05, .2515, -1), warning(b, .33, -.05, .2515, -1)
        D.loom(b, [(.60, -.262, .03), (.45, -.264, .035), (.30, -.264, .035), (.12, -.262, .0)], .009)
        for x in (.86, 1.0):
            D.plug(b, (x, -.2515, -.05), (0, -1, 0), (.040, .034, .028)), D.loom(b, [(x, -.283, -.05), (x - .02, -.292, -.03), (x - .06, -.275, .03), (.60, -.264, .030)], .007, clip=False)
    _radiator(b)
    power.ports = b.ports
    return b.done()


def _tray(b, x0, x1):
    """The welded frame the boxes stand on, with its four feet."""
    m, L = (x0 + x1) / 2, x1 - x0
    for s in (1, -1):
        b.add(rbox("TRAY", "chassis", (L, .050, .050), (m, s * .222, -.135), .006, 1))
        for x in (x0 + .06, x1 - .10):
            D.foot(b, "TRAY", x, s, .235)
    b.add(*[rbox("TRAY", "chassis", (.045, .44, .040), (x, 0, -.135), .005, 1) for x in np.linspace(x0 + .03, x1 - .03, 4)])


def fuel_cell(v):
    """The stack between its end plates in a case, the air compressor with its filter pipe, humidifier, hydrogen valves, pumps."""
    b = D.Drive(v)
    c = b.c
    if not b.near:
        b.add(rbox("FUEL CELL", "alu", (.98, .52, .50), (.62, 0, .07), 0, 0))
        return b.done()
    _tray(b, .02, 1.14)
    b.add(rbox("FUEL CELL", "alu", (.66, .49, .245), (.68, 0, -.010), .014, 2 if c else 0), *[rbox("FUEL CELL END", "cast_alu", (.030, .51, .270), (.68 + s * .345, 0, -.010), .010, 1) for s in (1, -1)])
    b.add(S.turned("HUMIDIFIER", "black", [(0, 0), (.070, 0), (.084, .012), (.084, .05), (.076, .054), (.076, .37), (.084, .374), (.084, .412), (.070, .424), (0, .424)], (.98, -.16, .225), (-9, -.16, .225), 28 if c else 10))
    b.add(S.turned("AIR COMPRESSOR", "cast_alu", [(0, 0), (.060, 0), (.064, .006), (.064, .19), (.092, .196), (.100, .210), (.096, .250), (.050, .270), (.048, .310), (0, .310)], (.80, .13, .225), (9, .13, .225), 32 if c else 10))
    box(b, "CONVERTER", (.32, .33, .13), (.60, .115, .19), ribs=7), box(b, "CURRENT BOX", (.17, .48, .22), (.215, 0, -.02), "black")
    b.add(rbox("CONTROL UNIT", "black", (.20, .16, .035), (.27, -.12, .13), .006, 1))
    D.pipe(b, "AIR PIPE", "black", [(1.10, .13, .225), (1.16, .13, .235), (1.20, .10, .30), (1.18, -.02, .36), (1.06, -.12, .38)], .046, 16, 5, True)
    D.pipe(b, "AIR PIPE", "cast_alu", [(1.03, .205, .20), (1.07, .23, .16), (1.08, .17, .12), (1.07, .0, .135), (1.06, -.10, .19), (.985, -.16, .225)], .032, 14, 5)
    if c:
        b.add(*[rbox("FUEL CELL RIB", "alu", (.012, .500, .010), (x, 0, .118), 0, 0) for x in np.linspace(.40, .96, 9)], *[rbox("FUEL CELL RIB", "alu", (.012, .010, .20), (x, s * .248, -.010), .003, 1) for x in np.linspace(.40, .96, 9) for s in (1, -1)],
              S.bolts("FUEL CELL BOLT", "steel", [(1.04, y, z) for y in np.linspace(-.24, .24, 6) for z in (-.125, .105)], (1, 0, 0), .017, .012), S.bolts("AIR COMPRESSOR BOLT", "steel", [(1.006, .13 + .088 * math.cos(t), .225 + .088 * math.sin(t)) for t in np.radians(np.arange(8) * 45)], (1, 0, 0), .011, .008))
        for y in (-.19, -.13):                                        # hydrogen: thin steel pipes with their valves
            b.add(tube("HYDROGEN PIPE", "stainless", [(1.055, y, -.05), (1.10, y, -.05), (1.115, y, -.02), (1.115, y, .06)], .008, 9, spline=4), S.turned("HYDROGEN VALVE", "black", [(0, 0), (.022, 0), (.022, .05), (.014, .055), (0, .055)], (1.115, y, .04), (1.115, y, 9), 14))
        b.add(tube("HYDROGEN PIPE", "stainless", [(1.115, -.13, .02), (1.13, -.05, .0), (1.13, .15, -.02), (1.10, .255, .06), (.90, .268, .080), (.40, .268, .080), (.12, .268, .070), (.0, .275, .0)], .008, 9, spline=4))
        for y, z in ((.06, -.09), (.16, -.09)):
            D.pipe(b, "COOLANT HOSE", "rubber", [(1.055, y, z), (1.10, y, z), (1.16, y - .01, z + .01), (1.21, y - .02, z + .05)], .026, 14, 4, True)
        for q, y in enumerate((.02, .10, .20)):
            cable(b, [(.445, y, .19), (.40, y, .19), (.36, y, .17), (.31, y, .11), (.285, y, .080)], .0125)
        cable(b, [(.13, .16, -.02), (.09, .17, -.02), (.05, .24, .0), (.03, .280, .04), (.0, .285, .070)], ends=(1, 0)), cable(b, [(.13, .10, -.02), (.08, .12, -.02), (.03, .24, -.02), (.02, .280, .01), (.0, .285, .035)], ends=(1, 0))
        for x in (.22, .32):
            D.plug(b, (x, -.20, .13), (0, -1, 0), (.045, .036, .024)), D.loom(b, [(x, -.235, .13), (x + .03, -.245, .12), (x + .12, -.266, .07), (.55, -.268, .050), (.80, -.268, .050)], .007, clip=False)
        for s in (1, -1):
            warning(b, .68, -.01, .2545, s, .042)
        warning(b, .60, .19, .2545)
        D.badge(b, .68, .06, .2545, -1, .20, .036, "dark")
    _radiator(b)
    fuel_cell.ports = b.ports
    return b.done()


def axle_motors(v):
    """Two motors on the driven axle, before and behind its housing, their common gear on the left, the inverters above."""
    b = D.Drive(v)
    b.tilt = 0
    c = b.c
    if not b.near:
        b.add(rbox("E-MOTOR", "cast_alu", (.62, .46, .30), (0, 0, .02), 0, 0))
        return b.done()
    n = 36 if c else 12
    for s in (1, -1):                                                 # drums lying across, in front of and behind the housing
        x, r = s * .300, .132
        p = [(0, 0), (r * .8, 0), (r + .010, .004), (r + .010, .020), (r, .024)]
        if c:
            for q in np.linspace(.045, .33, 8):
                p += [(r, q), (r + .007, q + .003), (r + .007, q + .010), (r, q + .013)]
        p += [(r, .376), (r + .010, .380), (r + .010, .396), (r * .8, .400), (0, .400)]
        b.add(S.turned("E-MOTOR", b.paint, p, (x, .185, .010), (x, -9, .010), n), rbox("E-MOTOR BOX", "alu", (.13, .15, .060), (x, -.06, .010 + r + .032), .010, 1))
        if c:
            b.add(S.bolts("E-MOTOR BOLT", "steel", [(x + .118 * math.cos(t), -.216, .010 + .118 * math.sin(t)) for t in np.radians(np.arange(8) * 45)], (0, -1, 0), .012, .009))
            for y in (-.10, -.06, -.02):
                if s > 0:                                             # the front one's phases run to the gear's side, below the axle's V-stay
                    cable(b, [(x, y, .205), (x, y + .03, .226), (x - .02 + y * .2, .13, .222), (x - .06 + y * .2, .20, .165)], .010)
                else:
                    cable(b, [(x - .05, y, .200), (x - .09, y, .215), (x - .105, y, .27), (x - .055, y, .300)], .010)
            for z in (.0, -.06):
                D.pipe(b, "COOLANT HOSE", "rubber", [(x + s * .10, -.12, z + .04), (x + s * .155, -.14, z + .05), (x + s * .15, -.20, z + .13), (x * .6, -.235, .26)], .012, 9, 4, True)
    o = S.ring(.43, .160, 5.0, n, 0, .005)
    b.add(S.loft("REDUCTION GEAR", "cast_alu", [(.185, o * .95), (.190, o), (.262, o), (.270, o * .95)], "y", 36))
    b.add(rbox("INVERTER", "alu", (.30, .34, .10), (-.205, -.02, .300), .014, 2 if c else 0), *[rbox("INVERTER FOOT", "castiron", (.05, .035, .12), (-.27, y, .200), .010, 1) for y in (-.15, .13)])
    if c:
        b.add(S.bolts("REDUCTION GEAR BOLT", "steel", [(u, .264, w) for u, w in D.along(S.ring(.408, .142, 5.0, 40, 0, .005), .095)], (0, 1, 0), .014, .010), *[rbox("REDUCTION GEAR RIB", "cast_alu", (.008, .014, .23), (x, .272, .005), .003, 1) for x in np.linspace(-.30, .30, 7)],
              *[rbox("INVERTER RIB", "alu", (.25, .006, .012), (-.205, y + .03, .356), 0, 0) for y in np.linspace(-.18, .08, 9)], S.turned("GEAR PLUG", "zinc", [(0, 0), (.018, 0), (.018, .010), (0, .012)], (.12, .270, -.09), (.12, 9, -.09), 10))
        warning(b, -.205, .300, .151), warning(b, -.205, .300, .191, -1)
        for y in (.02, .07):
            cable(b, [(-.26 + y, .150, .30), (-.26 + y, .20, .30), (-.20 + y, .235 + y * .5, .30), (-.10, .245 + y * .5, .30), *(() if b.v._got.get("open") else ((.45, .25 + y * .5, .295), (.80, .25 + y * .5, .295)))])
    return b.done()

