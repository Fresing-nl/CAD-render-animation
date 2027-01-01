"""The V8, 16 l (task 0896a): two banks at 90 degrees, a cover on each cylinder, the exhaust below them, the air box in the V.

What it shares with the engines in line – oil pan, flywheel's housing, belts, fan, feet, starter, air compressor – is drawn by ``inline.py``; the
numbers come from a ``Kind`` here. Read on Scania's leaflet of its 16 l V8 (``tasks/0896/REF-engines.md``): 1,405 long, 955 high, 1,106 wide.
"""
from __future__ import annotations

import math

import numpy as np

from .. import kit
from ..chassis import _steel as S
from ..chassis._steel import rbox
from ..kit import TOP, plate, rounded, tube
from . import _draw as D
from . import inline as I

V8 = I.Kind("V8, 16 l", 8, .130, 1.02, .300, .10, .560, .238, .330, .335, 1.425, "low", 1.45, sump="flat")
PITCH, FIRST, DECK, HEAD, COVER = .188, .905, .305, .100, .105          # cylinders of one bank; its deck above the crankshaft, along the bank
_c = math.sqrt(.5)
LEAN = np.array([[1., 0, 0], [0, _c, _c], [0, -_c, _c]])                # an upright bank, laid over to the left


def bank(v, paint, left) -> list:
    """One bank, drawn upright: y + is its outer side (it ends up below), y − the V."""
    b = D.Drive(v)
    b.paint = paint
    c, near = b.c, b.near
    dx = .0 if left else -.034                                         # the rods stand side by side on the crankshaft
    cyl = [FIRST - PITCH * q + dx for q in range(4)]
    x0, x1 = cyl[-1] - PITCH * .52, cyl[0] + PITCH * .52
    R = lambda y, zs: np.array([(y, zs[0]), (y, zs[1]), (y + .008 * c, zs[1] + .004), (y + .008 * c, zs[2]), (-y - .008 * c, zs[2]), (-y - .008 * c, zs[1] + .004), (-y, zs[1]), (-y, zs[0])])        # noqa: E731
    b.add(S.loft("ENGINE BLOCK", paint, [(x0, R(.096, (.10, DECK - .025, DECK))), (x1, R(.096, (.10, DECK - .025, DECK)))], "x", 30))
    n = 24 if c else 8
    for q, x in enumerate(cyl):                                       # every cylinder has a head of its own
        b.add(rbox("CYLINDER HEAD", paint, (PITCH - .014, .200, HEAD), (x, 0, DECK + HEAD / 2 + .003), .010, 2 if c else 0))
        if not v._got.get("under", False):
            z0 = DECK + HEAD
            r = lambda g, z: (z, S.ring(PITCH / 2 - .013 - g, .100 - g, 4.6, n, x, 0))                 # noqa: E731
            lift = COVER
            b.add(S.loft("VALVE COVER", paint, [r(-.003, z0 + .004), r(-.003, z0 + .014), r(.003, z0 + .017), r(.004, z0 + lift * .62), r(.012, z0 + lift * .86), r(.028, z0 + lift * .98), r(.050, z0 + lift)] if c else [r(0, z0 + .004), r(.004, z0 + lift * .7), r(.030, z0 + lift)], "z", 40))
        if not c:
            continue
        if not v._got.get("under", False):
            b.add(S.turned("VALVE COVER NUT", "black", [(.016, 0), (.017, .003), (.017, .010), (.010, .014), (0, .014)], (x, .030, z0 + COVER - .002), (x, .030, 9), 12), rbox("VALVE COVER GASKET", "rubber", (PITCH - .020, .196, .004), (x, 0, z0 + .003), .002, 1))
        b.add(S.bolts("HEAD BOLT", "steel", [(x + s * .070, .100, DECK + .018 + w) for s in (1, -1) for w in (0, .058)], (0, 1, 0), .015, .011), S.turned("CORE PLUG", "zinc", [(.026, 0), (.026, .004), (.020, .004), (.018, .001), (0, .001)], (x, .096, DECK - .10), (x, 9, DECK - .10), 16),
              *[rbox("BLOCK WEB", paint, (.010, .020, .17), (x + PITCH / 2, .098, DECK - .105), .004, 1)], rbox("HEAD RIB", paint, (.010, .012, .07), (x, .100, DECK + HEAD * .5), .003, 1))
    if near:                                                          # exhaust on the outer side: a flange, a branch, one pipe along
        ym, zm = .150, DECK + .215
        b.add(tube("EXHAUST MANIFOLD", "hot", [(x0 + .02, ym, zm), (x0 + .04, ym, zm), (x1 - .05, ym, zm), (x1 - .03, ym, zm)], [.018, .035, .035, .018], 14 if c else 6))
        b.add(*[tube("EXHAUST BRANCH", "hot", [(x, .092, DECK + .066), (x, .112, DECK + .078), (x - .008, .134, DECK + .135), (x - .020, ym - .002, zm - .006)], [.022, .022, .026, .030], 12 if c else 5) for x in cyl])
    if c:
        b.add(*[plate("EXHAUST FLANGE", "hot", rounded([(x - .062, DECK + .042), (x + .062, DECK + .042), (x + .062, DECK + .092), (x - .062, DECK + .092)], .016, 3), kit.SIDE, .099, .111, .002) for x in cyl],
              S.bolts("EXHAUST NUT", "zinc", [(x + s * .050, .111, DECK + .067 + s * .013) for x in cyl for s in (1, -1)], (0, 1, 0), .017, .014))
        for x in ((cyl[0] + cyl[1]) / 2, (cyl[2] + cyl[3]) / 2):
            b.add(S.turned("EXHAUST JOINT", "hot", [(.035, 0), (.042, .004), (.042, .012), (.038, .016), (.042, .020), (.042, .028), (.035, .032)], (x - .016, ym, zm), (9, ym, zm), 16))
        if not v._got.get("under", False):                            # the injectors' leads and pipes come out of the V over each head
            for x in cyl:
                b.add(tube("FUEL PIPE", "steel", [(x + .03, -.108, DECK + HEAD * .7), (x + .03, -.135, DECK + HEAD * .75), (x + .025, -.150, DECK + HEAD * .3), (x + .02, -.150, DECK - .04)], .0042, 6, spline=4))
                D.plug(b, (x - .03, -.108, DECK + HEAD * .7), (0, -1, 0), (.024, .030, .018))
    return b.out


def vee(v):
    k, b = V8, D.Drive(v)
    c, P, under = b.c, b.paint, v._got.get("under", False)
    if not v.near:
        b.add(rbox("ENGINE", P, (k.L, .50, .45), (k.L / 2, 0, -.06), 0, 0), S.turned("ENGINE", "fan", [(0, 0), (k.fan, 0), (k.fan, .06), (0, .06)], (k.L + .12, 0, .30), (9, 0, .30), 8))
        q = rbox("ENGINE", P, (.76, .21, .33 if under else .43), (.62, 0, .30 if under else .35), 0, 0)
        b.add(q.moved(LEAN), q.moved(LEAN).mirrored())
        if not under:
            b.add(rbox("ENGINE", "cast_alu", (.52, .30, .16), (.60, 0, .48), 0, 0))
        b.boxes.append(((k.L, 1.0, .95), (k.L / 2, 0, .12)))
        return b.done()
    if under and not c:
        I.below(b, k)
        for s in (1, -1):                                             # the heads over the rails, the exhaust along them
            b.add(tube("EXHAUST MANIFOLD", "hot", [(.95, s * .470, .258), (.27, s * .470, .258), (.10, s * .30, .33)], .035, 5), rbox("CYLINDER HEAD", P, (.76, .20, .11), (.60, 0, DECK + .05), 0, 0).moved(LEAN if s > 0 else LEAN.T))
        return b.done()
    # the crankcase: straight sides below, shoulders the banks stand on, a floor in the V
    w, r = k.wide, -k.wide * .92
    sec = [(w, r), (w, -.03), (w * .985, .055), (.30, .115), (.215, .215), (.075, .115)]
    sec = np.array([*sec, *[(-y, z) for y, z in sec[::-1]]])
    b.add(S.loft("ENGINE BLOCK", P, [(.150, sec), (k.L, sec)], "x", 32))
    b.add(*[q.moved(LEAN) for q in bank(v, P, True)], *[q.moved(LEAN).mirrored() for q in bank(v, P, False)])
    if c:
        xs = np.linspace(.24, k.L - .07, 6)
        for s in (1, -1):
            b.add(*[plate("BLOCK WEB", P, [(s * (w + .001), r + .012), (s * (w + .014), r + .02), (s * (w + .012), -.02), (s * .288, .098), (s * .26, .09), (s * (w - .02), .0)], D.ACROSS, x - .005, x + .005, .0015) for x in xs],
                  rbox("BLOCK RIB", P, (k.L - .22, .020, .010), (k.L / 2 + .07, s * (w + .002), -.045), .004, 1),
                  *[S.turned("BLOCK BOSS", P, [(.013, 0), (.012, .016), (.004, .017), (0, .017)], (x + .07, s * (w - .006), -.115), (x + .07, s * 9, -.115), 10) for x in xs[:-1]])
    I.pan(b, k)
    I.housing(b, k)
    I.compressor_and_pumps(b, k)
    low(b, k, under)
    if not under:
        above(b, k)
    I.front(b, k)
    I.mounts(b, k)
    vee.ports = b.ports
    b.boxes.append(((k.L, 1.0, .95), (k.L / 2, 0, .12)))
    return b.done()


def low(b, k, under):
    """Beside the crankcase, below the banks."""
    c, w, P_ = b.c, k.wide, b.paint
    D.starter(b, .150, -(w + .035), -.005)
    if not b.near:
        return
    # the control unit on the left, on rubber feet, its looms up into the V
    xe, ye, ze = .53, w + .010, .046
    b.add(rbox("CONTROL UNIT", "black", (.24, .036, .125), (xe, ye + .018, ze), .008, 1), rbox("OIL COOLER", "cast_alu", (.37, .080, .145), (.665, -(w + .034), .000), .020, 2 if c else 0))
    # the exhaust of both sides goes back along the banks and up to the turbo
    for s in (1, -1):
        D.pipe(b, "EXHAUST PIPE", "hot", [(.27, s * .470, .258), (.20, s * .465, .262), (.13, s * .41, .29), (.095, s * .27, .350), (.115, s * .14, .40)], .036, 14, 5)
    if not c:
        return
    b.add(*[rbox("CONTROL UNIT RIB", "black", (.0045, .010, .10), (xe + q, ye + .038, ze), 0, 0) for q in np.linspace(-.10, .02, 10)], S.bolts("OIL COOLER BOLT", "steel", [(x, -(w + .074), q) for x in np.linspace(.50, .83, 6) for q in (-.060, .060)], (0, -1, 0), .013, .009),
          *D.ribs_x("OIL COOLER RIB", "cast_alu", np.linspace(.520, .810, 9), w + .074, -1, -.047, .047, .009), *D.ribs_z("OIL COOLER RIB", "cast_alu", (-.026, .026), w + .074, -1, .490, .840, .007))
    # its water comes from the pump in front, low round under the belts, in red sleeves
    D.pipe(b, "WATER PIPE", P_, [(.805, -(w + .036), -.062), (.808, -(w + .036), -.090), (.835, -(w + .040), -.130), (.88, -(w + .044), -.140), (.97, -(w + .044), -.146), (k.L + .02, -(w + .034), -.152), (k.L + .062, -.205, -.170), (k.L + .066, -.10, -.192), (k.L + .066, .05, -.192), (k.L + .062, .145, -.160), (k.L + .040, .165, -.100), (k.L + .012, .165, -.075)], .036, 18, 6)
    for a, e in (((.895, -(w + .044), -.141), (.955, -(w + .044), -.145)), ((k.L + .066, -.02, -.192), (k.L + .066, .04, -.192))):
        a, e = np.array(a), np.array(e)
        b.add(S.turned("WATER SLEEVE", "red_hose", [(.036, 0), (.041, 0), (.041, float(np.linalg.norm(e - a))), (.036, float(np.linalg.norm(e - a)))], a, e, 20))
        D.clamp(b, a + (e - a) * .15, e - a, .041), D.clamp(b, a + (e - a) * .85, e - a, .041)
    for q in (-.040, 0, .040):
        b.add(rbox("PLUG", "black", (.050, .050, .034), (xe + .075, ye + .048, ze + q), .006, 1), rbox("PLUG LOCK", "yellow_hose", (.008, .054, .038), (xe + .056, ye + .049, ze + q), .002, 1))
        D.loom(b, [(xe + .10, ye + .056, ze + q), (xe + .15, ye + .05, ze + q + .01), (xe + .19, ye + .03, ze + .04), (xe + .25, ye + .012, .0), (k.L - .06, ye + .008, .03)], .010, clip=False)
    b.add(tube("STARTER CABLE", "red_hose", [(.34, -(w + .060), .082), (.42, -(w + .045), .088), (.60, -(w + .020), .089), (.80, -(w + .020), .087), (.88, -(w + .010), .04)], .009, 7, spline=4),
          tube("OIL DIPSTICK", "steel", [(.47, -(w + .01), -.20), (.465, -(w + .035), -.08), (.462, -(w + .050), .05)], .0055, 7, spline=4), rbox("OIL DIPSTICK GRIP", "yellow_hose", (.012, .012, .050), (.462, -(w + .052), .075), .004, 1))


def above(b, k):
    """In the V and over it: the air box with its lid, two turbos' worth of pipes, filters at the front."""
    c, n = b.c, 32 if b.c else 12
    x0, x1 = .30, .86
    m, h = (x0 + x1) / 2, (x1 - x0) / 2
    r = lambda g, z, w=.150: (z, S.ring(h - g, w - g, 6.0, n, m, 0))                                   # noqa: E731
    b.add(S.loft("INTAKE MANIFOLD", "cast_alu", [r(.03, .270, .11), r(.01, .300, .12), r(.0, .345), r(.0, .435), r(-.012, .440), r(-.012, .456)], "z", 36))
    b.add(plate("INTAKE LID", "black", rounded([(x0 + .012, -.138), (x1 - .012, -.138), (x1 - .012, .138), (x0 + .012, .138)], .04, 5 if c else 2), TOP, .456, .474, .005 if c else 0))
    if c:
        pts = D.along(rounded([(x0 + .0, -.150), (x1 - .0, -.150), (x1 - .0, .150), (x0 + .0, .150)], .04, 5), .085)
        b.add(S.bolts("INTAKE BOLT", "steel", [(x, y, .456) for x, y in pts], (0, 0, 1), .012, .010))
        b.add(*[rbox("INTAKE RIB", "cast_alu", (.008, .312, .085), (x, 0, .392), .008, 1) for x in np.linspace(x0 + .08, x1 - .08, 6)])
        for s in (1, -1):                                             # looms along both sides of the box, a branch to each cylinder
            D.loom(b, [(x0 - .02, s * .165, .445), (x0 + .10, s * .172, .462), (m, s * .172, .462), (x1 - .05, s * .172, .462), (x1 + .02, s * .150, .440)], .011)
            for q in range(4):
                x = FIRST - PITCH * q - .02
                b.add(tube("LOOM", "black", [(x - .05, s * .172, .462), (x - .03, s * .190, .470), (x - .02, s * .202, .448), (x - .028, s * .218, .425)], .0055, 6, spline=4))
        D.badge(b, m, .392, .152, 1, .22, .040, "cast_alu"), D.badge(b, m, .392, .152, -1, .22, .040, "cast_alu")
    # the turbo at the rear, over the flywheel's housing; the exhaust leaves it backwards and down
    t = D.turbo(b, .140, 0, .455, 1.22, 1, oil=False)
    g = t["gas_in"]
    b.add(tube("EXHAUST MANIFOLD", "hot", [(.115, .15, .395), (.09, .10, .415), (float(g[0]), float(g[1]), float(g[2]) - .01)], .036, 14 if c else 6), tube("EXHAUST MANIFOLD", "hot", [(.115, -.15, .395), (.08, -.09, .400), (float(g[0]), float(g[1]) - .03, float(g[2]) - .015)], .036, 14 if c else 6))
    o = t["gas_out"]
    D.pipe(b, "EXHAUST PIPE", "hot", [tuple(o), tuple(o + [-.04, 0, -.006]), tuple(o + [-.09, -.06, -.03]), (o[0] - .11, -.24, .40), (o[0] - .12, -.42, .33), (o[0] - .12, -.500, .20), (o[0] - .12, -.500, .10)], .062, 18, 6)
    if c:
        q = np.array([o[0] - .12, -.500, .10])
        b.add(S.turned("EXHAUST BELLOWS", "stainless", [(.058 + (.010 if a % 2 else 0), a * .010) for a in range(10)], q, q + [0, 0, -9], 20))
    # air: through a black pipe to the turbo's mouth; from the turbo to the cooler over the right-hand bank; from the cooler into the box
    a, e = t["air_in"], t["air_out"]
    b.ports.update(charge_in=(x1 + .205, .24, .33), charge_out=(k.L + .10, -.365, .32), air=a + [-.03, .18, .135], exhaust=(o[0] - .12, -.500, .0))
    D.pipe(b, "CHARGE AIR PIPE", "cast_alu", [(x1 - .01, 0, .385), (x1 + .06, .0, .385), (x1 + .13, .03, .37), (x1 + .19, .13, .35), (x1 + .205, .24, .33)], .052, 18, 6, True)
    D.pipe(b, "AIR INTAKE PIPE", "black", [tuple(a), tuple(a + [.025, 0, .010]), tuple(a + [.055, .03, .075]), tuple(a + [.030, .10, .125]), tuple(a + [-.03, .18, .135])], .060, 18, 6, True)
    D.pipe(b, "CHARGE AIR PIPE", "cast_alu", [tuple(e), tuple(e + [.005, -.03, .030]), tuple(e + [.03, -.10, .045]), (.31, -.215, .560), (.45, -.262, .560), (.75, -.275, .545), (.95, -.300, .50), (k.L + .05, -.345, .42), (k.L + .10, -.365, .32)], .044, 18, 5, True)
    # ahead of the block on the left: the fuel filter stands on their head, the oil filter hangs from it
    q = np.array([k.L + .058, .284, -.052])
    D.filters(b, "FUEL FILTER", q + [0, 0, .010], .225, .048, "cast_alu" if b.paint == "cast_alu" else b.paint, "black", False)
    D.filters(b, "OIL FILTER", q - [0, 0, .030], .205, .046, "plate_white", "black")
    if b.near:
        b.add(rbox("FILTER HEAD", "cast_alu", (.125, .112, .044), q - [0, 0, .010], .012, 1), rbox("FILTER HEAD", "cast_alu", (.070, .060, .038), q + [-.075, -.045, -.010], .008, 1))
    D.lifting_eye(b, x0 + .06, -.1555, .405), D.lifting_eye(b, x1 - .06, .1555, .405)
