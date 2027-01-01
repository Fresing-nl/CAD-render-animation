"""Gearboxes and what is bolted to them (task 0896a): automated with twelve gears, the same with a retarder, automatic, manual with its lever; a
power take-off with a pump; the transfer box of a truck with a driven front axle.

x = 0 the joint to the engine's flywheel housing; the box lies behind it (x negative), its flange turns round z = 0. ``LENGTH`` = where that flange
ends. What turns: ``flange`` (the shafts of ``shafts.py`` turn with it). Sizes: ``tasks/0896/REF-engines.md``.
"""
from __future__ import annotations

import math

import numpy as np

from .. import kit
from ..chassis import _steel as S
from ..chassis._steel import rbox
from ..kit import SIDE, plate, rounded, tube
from . import _draw as D

LENGTH = {"auto_12": .84, "auto_12_retarder": .90, "automatic": .76, "manual": .86}
MASS = {"auto_12": .278, "auto_12_retarder": .383, "automatic": .261, "manual": .319}      # t, dry (Volvo's sheets; the manual one: ZF's, from a search)
LABEL = {"auto_12": "Automated, twelve gears", "auto_12_retarder": "Automated, with a retarder", "automatic": "Automatic, with a converter", "manual": "Manual, sixteen gears"}
R0 = .262                                                             # the bell's rim


def web(name, mat, skin, high, a):
    """A cast rib that follows a housing: ``skin`` = its (x, ring)s, ``high`` = how far the rib stands out at each, ``a`` = where round it."""
    u, t, out = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)]), []
    for (x, R), h in zip(skin, high):
        q = np.r_[R, R[:1]] - R.mean(0)
        s = [q[i] + (q[i + 1] - q[i]) * f for i in range(len(R)) if (d := q[i] @ t - q[i + 1] @ t) and 0 <= (f := q[i] @ t / d) <= 1]
        p = max(s, key=lambda w: w @ u) + R.mean(0)
        out.append((x, np.array([p - u * .006 - t * .005, p - u * .006 + t * .005, p + u * h + t * .0035, p + u * h - t * .0035])))
    return S.loft(name, mat, out, "x", 30)


def bell(b, mat, x1, y, top, low, p=3.2, r0=R0):
    """The clutch's housing: a round flange that narrows to the box' section (half width ``y``, from ``low`` to ``top``)."""
    c = b.c
    n = b.sides(44, 14)
    ring = lambda f: S.ring(r0 + (y - r0) * f, r0 + ((top - low) / 2 - r0) * f, 2 + (p - 2) * f, n, 0, (top + low) / 2 * f)    # noqa: E731
    xc = -.112                                                        # round as far as the clutch reaches, then narrower
    hollow = [(xc - .004, S.ring(.09, .09, 2, n)), (xc, S.ring(r0 - .050, r0 - .050, 2, n)), (-.050, S.ring(r0 - .034, r0 - .034, 2, n)), (0, S.ring(r0 - .024, r0 - .024, 2, n))]
    skin = [(0, ring(0)), (-.018, ring(0)), (-.022, ring(.05)), (-.060, ring(.10)), (xc, ring(.22)), (x1 * .90, ring(.94)), (x1, ring(1))]
    b.add(S.loft("BELL HOUSING", mat, [*(hollow if b.v._got.get("open", True) and b.near else []), *skin], "x", 36))
    if not c:
        return
    D.flange_bolts(b, "BELL BOLT", -.018, 0, 0, r0 - .010, 18, -1)
    for a in np.radians(np.arange(12) * 30 + 15):                      # webs from the flange down to the box
        b.add(web("BELL RIB", mat, skin[2:6], (.010, .011, .010, .003), a))


def flange(b, x, z=0.0, y=0.0, node="flange", look=-1, r=.075):
    """The output: a neck, a seal and the flange with its eight bolts' holes. ``x`` = its face."""
    b.spin(node, (x, y, z))
    n = b.sides(28, 10)
    face = b.c and b.v._got.get("open", True) and not b.v._got.get("tilt")        # nothing bolted to it: one sees its cross teeth, its holes, the nut in its middle
    b.add(S.turned("OUTPUT FLANGE", "castiron", [(.030, .010), (r, .010), (r, .015), (r * .68, .020), (r * .60, .055), (0, .055), (0, .022), (.030, .022)] if face else [(0, 0), (r, 0), (r, .015), (r * .68, .020), (r * .60, .055), (0, .055)],
                   (x, y, z), (x - look, y, z), n, node=node))
    if face:
        ring = lambda R, k, o=(0, 0): [(o[0] + R * math.cos(t), o[1] + R * math.sin(t)) for t in np.arange(k) * 2 * math.pi / k]                # noqa: E731
        b.add(plate("OUTPUT FLANGE FACE", "steel", ring(r * .97, 40), kit.FRONT, 0 if look < 0 else -.0105, .0105 if look < 0 else 0, .001, node, [ring(.034, 24), *[ring(.0085, 14, (s * r * .52, u * r * .52)) for s in (1, -1) for u in (1, -1)]]).moved(t=(x, y, z)))
        teeth = []
        for t in np.radians((0, 90, 180, 270)):
            d, e = np.array([0, math.cos(t), math.sin(t)]), np.array([0, -math.sin(t), math.cos(t)])
            for k in range(-3, 4):
                q = rbox("OUTPUT FLANGE TEETH", "steel", (.005, .022, .0034), (0, 0, 0), .0012, 1, node)
                teeth.append(q.moved(np.array([[1.0, 0, 0], d, e]).T, np.array([x, y, z]) + d * r * .72 + e * k * .0062))
        b.add(kit.join(teeth), S.bolts("OUTPUT NUT", "zinc", [(x - look * .022, y, z)], (look, 0, 0), .036, .014, node))
    if b.c:
        b.add(S.turned("OUTPUT SEAL", "steel", [(r * .60, 0), (r * .86, 0), (r * .86, .010), (r * .60, .010)], (x - look * .052, y, z), (x - look * 9, y, z), n),
              S.bolts("OUTPUT NUT", "zinc", [(x - look * .015, y + r * .82 * math.cos(t), z + r * .82 * math.sin(t)) for t in np.radians(np.arange(8) * 45 + 22)], (-look, 0, 0), .015, .010, node))


def clutch(b, x=-.012):
    """What one sees in an open bell: the plate with its springs, the splines of the input shaft."""
    b.spin("crank", (0, 0, 0))
    b.add(S.turned("CLUTCH COVER", "castiron", [(.10, .055), (.196, .050), (.204, .044), (.204, .012), (.196, .004), (.10, .010)], (x - .026, 0, 0), (-9, 0, 0), 48, node="crank"),
          S.turned("CLUTCH LINING", "dark", [(.118, 0), (.190, 0), (.190, .0035), (.118, .0035)], (x + .004, 0, 0), (-9, 0, 0), 48, node="crank"), S.turned("CLUTCH PLATE", "steel", [(0, .004), (.194, .004), (.194, .010), (0, .010)], (x + .004, 0, 0), (-9, 0, 0), 48, node="crank"),
          S.turned("CLUTCH HUB", "steel", [(.026, -.012), (.040, -.012), (.040, 0), (.056, .001), (.056, .008), (.026, .008)], (x + .004, 0, 0), (-9, 0, 0), 28, node="crank"),
          S.turned("INPUT SHAFT", "steel", [(0, 0), (.021, 0), (.025, .006), (.025, .10), (0, .10)], (x + .055, 0, 0), (-9, 0, 0), 18, node="crank"),
          S.bolts("CLUTCH RIVET", "copper", [(x + .0042, r * math.cos(t), r * math.sin(t)) for r in (.134, .174) for t in np.radians(np.arange(12) * 30 + (0 if r > .15 else 15))], (1, 0, 0), .010, .0015, "crank"))
    for t in np.radians(np.arange(6) * 60):                           # the springs that take up the engine's beat, each in its window
        u = np.array([0, -math.sin(t), math.cos(t)])
        q = np.array([x + .004, .078 * math.cos(t), .078 * math.sin(t)])
        w = np.array([0, math.cos(t), math.sin(t)])
        b.add(kit.join([rbox("CLUTCH WINDOW", "castiron", (.005, a, e), (0, 0, 0), .001, 1, "crank").moved(np.array([[1.0, 0, 0], w, u]).T, q + w * i + u * j) for a, e, i, j in ((.006, .058, .018, 0), (.006, .058, -.018, 0), (.030, .006, 0, .026), (.030, .006, 0, -.026))]),
              S.coil("CLUTCH SPRING", "steel", q - u * .023, q + u * .023, .0095, .0026, 6, 4, 8, "crank"))
    b.add(kit.join([rbox("INPUT SPLINE", "steel", (.040, .004, .005), (x + .030, .026 * math.cos(t), .026 * math.sin(t)), 0, 0, "crank") for t in np.radians(np.arange(12) * 30)]))


def feet(b, x, half):
    """Two arms to the rails when it hangs in a frame."""
    if b.v._got.get("rail"):
        for s in (1, -1):
            D.foot(b, "GEARBOX", x, s, half)


def plugs(b, at, look, r=.016):
    b.add(*[S.turned("GEARBOX PLUG", "zinc", [(0, 0), (r, 0), (r, .007), (r * .62, .008), (r * .62, .014), (0, .014)], q, np.asarray(q, float) + look, 10) for q in at])


def auto_12(b, retarder):
    """A light case with crossing ribs, the range gears in a bare one behind it, the unit that shifts on top."""
    c, P, L = b.c, b.paint, LENGTH["auto_12_retarder" if retarder else "auto_12"]
    y, top, low, x1, x2 = .176, .128, -.232, -.165, -.560
    n = b.sides(36, 12)
    sec = lambda g: S.ring(y - g, (top - low) / 2 - g, 7.0, n, 0, (top + low) / 2)                     # noqa: E731
    bell(b, "cast_alu", x1, y, top, low, 7.0)
    if b.v._got.get("open", True) and c:
        clutch(b)
    b.add(S.loft("GEARBOX", P, [(x1, sec(-.010)), (x1 - .018, sec(-.010)), (x1 - .022, sec(.008)), (x2 + .022, sec(.008)), (x2 + .018, sec(-.010)), (x2, sec(-.010))], "x", 36))
    if c:
        for s in (1, -1):
            b.add(D.lattice("GEARBOX RIB", P, x2 + .030, x1 - .030, low + .055, top - .055, y - .009, s, .078, .011, .008))
        pts = D.along(sec(.003), .085)
        b.add(S.bolts("GEARBOX BOLT", "steel", [(x1 - .018, u, w) for u, w in pts], (-1, 0, 0), .014, .010), S.bolts("GEARBOX BOLT", "steel", [(x2 + .018, u, w) for u, w in pts], (1, 0, 0), .014, .010))
        plugs(b, [(x1 - .09, -y + .008, low + .075), (x2 + .10, -y + .008, .02)], (0, -1, 0), .020), plugs(b, [(x1 - .16, y - .008, low + .070)], (0, 1, 0), .020), plugs(b, [(-.36, .03, low + .008)], (0, 0, -1), .018)
        b.add(plate("BADGE", "dark", rounded([(-.41, -.045), (-.31, -.045), (-.31, -.010), (-.41, -.010)], .004, 2), SIDE, -y - .006, -y - .002))
    # the range gears' case: lower and round, ribbed lengthwise
    ry, rt, rl, x3 = .150, .150, -.165, x2 - .175
    q = lambda g: S.ring(ry - g, (rt - rl) / 2 - g, 3.0, n, 0, (rt + rl) / 2)                          # noqa: E731
    b.add(S.loft("RANGE GEARS", "cast_alu", [(x2 - .001, sec(-.010)), (x2 - .020, sec(-.010)), (x2 - .024, q(-.012)), (x3 + .04, q(0)), (x3 + .015, q(.02)), (x3, q(.06))], "x", 36))
    if c:
        for t in np.radians((28, 62, 118, 152, 205, 245, 295, 335)):
            b.add(web("RANGE GEARS RIB", "cast_alu", [(x2 - .024, q(-.012)), (x3 + .04, q(0)), (x3 + .015, q(.02)), (x3 + .002, q(.056))], (.004, .009, .008, .002), t))
    # what shifts it: valves and electronics under one black lid
    zt = top - .004
    b.add(rbox("GEAR CONTROL", "cast_alu", (.34, .250, .032), (-.355, .0, zt + .014), .010, 1), rbox("GEAR CONTROL", "black", (.325, .235, .044), (-.355, 0, zt + .052), .014, 2 if c else 0))
    if c:
        b.add(*[rbox("GEAR CONTROL RIB", "black", (.200, .006, .008), (-.385, w, zt + .076), 0, 0) for w in np.linspace(-.085, .085, 9)], S.bolts("GEAR CONTROL BOLT", "steel", [(-.355 + u, w, zt + .030) for u in (-.158, -.05, .05, .158) for w in (-.119, .119)], (0, 0, 1), .012, .010))
        for w in (-.055, .0, .055):
            b.add(rbox("PLUG", "black", (.040, .036, .030), (-.185, w, zt + .050), .005, 1), rbox("PLUG LOCK", "yellow_hose", (.007, .040, .034), (-.178, w, zt + .050), .002, 1))
        D.loom(b, [(-.165, -.055, zt + .050), (-.135, -.075, zt + .050), (-.14, -.15, zt + .02), (-.18, -.196, .10), (-.30, -.205, .075), (-.50, -.200, .080), (x2 - .04, -.170, .06)], .009)
        D.loom(b, [(-.165, .055, zt + .050), (-.135, .070, zt + .050), (-.135, .130, zt + .030), (-.17, .186, .10), (-.24, .196, .075), (-.36, .196, .072)], .010)
        D.plug(b, (-.36, .196, .072), (-1, 0, 0), (.034, .040, .026))
        b.add(S.turned("AIR FITTING", "copper", [(0, 0), (.012, 0), (.012, .02), (.016, .021), (.016, .03), (0, .03)], (-.42, .12, zt + .02), (-.42, 9, zt + .02), 8))
    if retarder:
        r, x4 = .178, x3 - .012
        b.add(S.turned("RETARDER", "cast_alu", [(0, 0), (r * .8, 0), (r, .014), (r, .062), (r * .92, .076), (.09, .092), (0, .092)], (x4 + .030, 0, -.010), (-9, 0, -.010), b.sides(40, 14)))
        b.add(rbox("RETARDER COOLER", "cast_alu", (.205, .115, .175), (x3 + .035, .215, -.040), .014, 2 if c else 0), rbox("RETARDER VALVE", "cast_alu", (.10, .085, .105), (x3 + .02, -.195, -.03), .012, 1))
        if c:
            b.add(*[rbox("RETARDER COOLER RIB", "cast_alu", (.190, .006, .006), (x3 + .035, .274, z), 0, 0) for z in np.linspace(-.105, .025, 7)], S.bolts("RETARDER BOLT", "steel", [(x4 - .032, r * .955 * math.cos(t), -.010 + r * .955 * math.sin(t)) for t in np.radians(np.arange(14) * 360 / 14)], (-1, 0, 0), .014, .010))
            for z in (.010, -.085):                                   # water for the cooler, from the engine and back
                D.pipe(b, "WATER HOSE", "rubber", [(x3 + .13, .215, z), (x3 + .19, .232, z), (-.40, .262, z + .02), (-.15, .300, z + .03), (-.04, .315, z + .06)], .022, 12, 4, True)
            D.plug(b, (x3 + .02, -.237, -.01), (0, -1, 0))
    flange(b, -L)
    b.add(S.turned("OUTPUT HOUSING", "cast_alu", [(.045, 0), (.098, 0), (.104, .012), (.118, .05 if not retarder else .045), (0, .05 if not retarder else .045)], (-L + .050, 0, 0), (9, 0, 0), b.sides(26, 10)))
    feet(b, x2 + .10, y - .01)


def automatic(b):
    """A converter in a smooth cone, planetary gears in a drum with rings, a deep pan with the valves in it."""
    c, L = b.c, LENGTH["automatic"]
    n = b.sides(44, 14)
    P = "cast_alu"
    bell(b, P, -.190, .205, .205, -.205, 2.2)
    q = lambda g, p=3.4, dz=0.0: S.ring(.204 - g, .200 - g, p, n, 0, dz)                               # noqa: E731
    plate_ = lambda x, r: [(x + .008, q(r + .006)), (x + .007, q(r)), (x - .007, q(r)), (x - .008, q(r + .006))]                   # noqa: E731
    b.add(S.loft("GEARBOX", P, [(-.186, q(.010)), (-.205, q(.010)), (-.300, q(.012)), (-.520, q(.014)), (-.545, q(.010))], "x", 36), *[S.loft("GEARBOX FLANGE", P, plate_(x, -.012), "x", 30) for x in (-.194, -.212, -.528, -.546)],
          S.loft("GEARBOX END", P, [(-.552, q(-.006)), (-.566, q(-.004)), (-.574, q(.010)), (-.600, q(.050, 2.8)), (-.640, q(.085, 2.4)), (-.680, q(.095, 2))], "x", 34))
    if c:
        for x, look in ((-.220, -1), (-.520, 1)):                     # both joints bolted all round
            b.add(S.bolts("GEARBOX BOLT", "zinc", [(x, u, w) for u, w in D.along(q(-.002), .072)], (look, 0, 0), .016, .012))
        for x in np.linspace(-.245, -.500, 16):                       # fine rings round the case
            b.add(S.loft("GEARBOX RING", P, [(x + .0032, q(.013)), (x + .0020, q(.0085)), (x - .0020, q(.0085)), (x - .0032, q(.013))], "x", 30))
        for t in np.radians(np.arange(8) * 45 + 22):                  # webs on the rear cover
            u = np.array([math.cos(t), math.sin(t)])
            o = [(-.572, .188), (-.572, .120), (-.676, .100), (-.676, .112), (-.640, .128), (-.600, .164)]
            b.add(plate("GEARBOX RIB", P, o, SIDE, -.004, .004, .001).moved(np.array([[1.0, 0, 0], [0, -u[1], u[0]], [0, u[0], u[1]]]).T))
        # the valves' housing low on the left, stepped and bolted
        b.add(rbox("VALVE HOUSING", P, (.275, .050, .105), (-.372, .206, -.118), .012, 2), rbox("VALVE HOUSING", P, (.085, .060, .190), (-.470, .204, -.072), .014, 2), *D.ribs_x("VALVE HOUSING RIB", P, np.linspace(-.290, -.390, 6), .230, 1, -.160, -.080, .010, .007),
              S.bolts("VALVE HOUSING BOLT", "zinc", [(u, .236, w) for u, w in ((-.500, .008), (-.440, .008), (-.500, -.150), (-.440, -.150))], (0, 1, 0), .015, .010))
    b.add(rbox("GEARBOX PAN FLANGE", P, (.42, .372, .026), (-.375, 0, -.196), .010, 1), rbox("GEARBOX PAN", "steel" if b.paint == "cast_alu" else b.paint, (.395, .340, .088), (-.375, 0, -.246), .020, 2 if c else 0))
    if b.v._got.get("open", True) and c:                              # the converter's face in the open bell
        b.spin("crank", (0, 0, 0))
        b.add(S.turned("CONVERTER", "steel", [(0, 0), (.060, 0), (.066, .012), (.13, .016), (.182, .036), (.198, .060), (.198, .088), (0, .090)], (-.014, 0, 0), (-9, 0, 0), 48, node="crank"),
              S.bolts("CONVERTER BOLT", "zinc", [(-.040, .165 * math.cos(t), .165 * math.sin(t)) for t in np.radians(np.arange(6) * 60)], (1, 0, 0), .018, .016, "crank"))
    if c:
        b.add(S.bolts("GEARBOX PAN BOLT", "steel", [(x, s * .176, -.209) for x in np.linspace(-.56, -.19, 7) for s in (1, -1)] + [(x, y, -.209) for x in (-.575, -.175) for y in (-.11, 0, .11)], (0, 0, -1), .013, .010))
        for s in (1, -1):                                             # the covers over the openings for a power take-off, oval, with eight bolts
            o = rounded([(-.180, -.075), (-.095, -.075), (-.095, .075), (-.180, .075)], .018, 4)
            y0 = .200
            b.add(plate("TAKE-OFF COVER", P, o, SIDE, *sorted((s * y0, s * (y0 + .060))), bevel=.002), plate("TAKE-OFF COVER", "steel", D.shrink(o, .010), SIDE, *sorted((s * (y0 + .060), s * (y0 + .067))), bevel=.0015),
                  S.bolts("TAKE-OFF COVER BOLT", "steel", [(u, s * (y0 + .067), w) for u, w in D.along(D.shrink(o, .022), .058)], (0, s, 0), .014, .008))
        plugs(b, [(-.40, .10, -.290), (-.52, -.08, -.290)], (0, 0, -1)), plugs(b, [(-.30, -.192, .08)], (0, -1, 0))
        b.add(tube("OIL FILLER", "black", [(-.30, -.150, -.170), (-.30, -.215, -.130), (-.26, -.245, .05), (-.20, -.235, .28)], .016, 10, spline=5), S.turned("OIL FILLER CAP", "yellow_hose", [(0, 0), (.022, 0), (.022, .03), (0, .034)], (-.20, -.235, .28), (-.17, -.235, 9), 12))
        D.loom(b, [(-.48, .150, .150), (-.36, .150, .165), (-.20, .150, .180), (-.08, .16, .24)], .010)
        D.plug(b, (-.50, .150, .148), (0, .7, .7))
        for z in (-.03, -.10):
            D.pipe(b, "OIL HOSE", "rubber", [(-.52, .186, z), (-.52, .235, z), (-.46, .270, z + .01), (-.20, .285, z + .02), (-.03, .305, z + .03)], .015, 10, 4, True)
    b.add(rbox("GEAR CONTROL", "black", (.17, .11, .05), (-.40, 0, .215), .010, 1))
    flange(b, -L)
    b.add(S.turned("OUTPUT HOUSING", P, [(.050, 0), (.095, 0), (.100, .012), (.116, .085), (0, .085)], (-L + .050, 0, 0), (9, 0, 0), b.sides(26, 10)))
    feet(b, -.565, .15)


def manual(b):
    """A long case in three pieces with upright ribs, the shifting tower on top, a rod to the lever."""
    c, P, L = b.c, b.paint, LENGTH["manual"]
    n = b.sides(32, 12)
    y, top, low = .165, .150, -.225
    sec = lambda g, h=0.0: S.ring(y - g, (top - low) / 2 - g - h, 5.0, n, 0, (top + low) / 2)          # noqa: E731
    bell(b, P, -.180, y, top, low, 5.0)
    if b.v._got.get("open", True) and c:
        clutch(b)
    cuts = (-.180, -.40, -.60, -.755)
    for q in range(3):
        a, e, h = cuts[q], cuts[q + 1], .016 * q
        b.add(S.loft("GEARBOX", P if q < 2 else "cast_alu", [(a, sec(-.010, h)), (a - .015, sec(-.010, h)), (a - .019, sec(.006, h)), (e + .019, sec(.006 + .008 * (q == 2), h)), (e + .015, sec(-.010 + .03 * (q == 2), h)), (e, sec(-.010 + .045 * (q == 2), h))], "x", 36))
        if c:
            b.add(S.bolts("GEARBOX BOLT", "steel", [(a - .015, u, w) for u, w in D.along(sec(.002, h), .080)], (-1, 0, 0), .014, .010))
            for s in (1, -1):
                b.add(*D.ribs_x("GEARBOX RIB", P if q < 2 else "cast_alu", np.linspace(a - .050, e + .045, 4), y - .007, s, low + .055 + h, top - .045 - h, .009, .008))
    held = not b.v._got.get("lever")
    h = .042 if held else .085
    b.add(rbox("SHIFTING HOUSING", "cast_alu", (.26, .20, .050), (-.36, 0, top + .016), .012, 2 if c else 0), S.turned("SHIFTING TOWER", "cast_alu", [(0, 0), (.062, 0), (.062, .012), (.046, .016), (.040, h - .010), (0, h)], (-.33, 0, top + .038), (-.33, 0, 9), b.sides(20, 8)))
    # the lever: a rod runs forward over the bell to a joint, the lever stands there
    z = top + .015 + h
    b.add(tube("SHIFTING ROD", "steel", [(-.33, 0, z), (-.33, -.07, z), (-.26, -.15, z - .01), (-.14, -.24, z - .02), (-.10, -.30, z - .02)] if held else [(-.33, 0, z), (-.33, -.07, z), (-.24, -.09, z + .02), (.02, -.10, .330), (.10, -.10, .345)], .010, 10 if c else 5, spline=4 if c else 0))
    if not held:                                      # in a truck the lever stands in the cab, and that is the cab's
        b.add(tube("GEAR LEVER", "chrome", [(.10, -.10, .345), (.10, -.10, .42), (.075, -.10, .60), (.07, -.10, .73)], .009, 12 if c else 6, spline=4 if c else 0),
              S.turned("GEAR KNOB", "black", [(0, 0), (.014, 0), (.026, .02), (.029, .045), (.022, .068), (0, .076)], (.07, -.10, .725), (.07, -.10, 9), b.sides(20, 8)), rbox("LEVER FOOT", "castiron", (.09, .08, .035), (.10, -.10, .340), .008, 1))
        if c:
            b.add(S.turned("LEVER BOOT", "rubber", [(.044, 0), (.047, .008), (.036, .018), (.039, .026), (.028, .036), (.031, .044), (.020, .054), (.022, .062), (.012, .074), (0, .074)], (.10, -.10, .357), (.099, -.10, 9), 18))
    if c:
        plugs(b, [(-.29, -y, -.10), (-.50, -y, -.12)], (0, -1, 0), .019), plugs(b, [(-.30, .02, low), (-.50, .02, low + .012)], (0, 0, -1), .018)
        b.add(S.turned("CLUTCH CYLINDER", "black", [(0, 0), (.040, 0), (.046, .010), (.046, .100), (.030, .115), (0, .118)], (-.186, y + .052, .06), (-9, y + .052, .06), 18), S.turned("AIR FITTING", "copper", [(0, 0), (.010, 0), (.010, .02), (.014, .021), (.014, .03), (0, .03)], (-.262, y + .096, .06), (-.262, 9, .06), 8),
              rbox("RANGE VALVE", "cast_alu", (.10, .05, .07), (-.690, -.160, .06), .008, 1), tube("AIR PIPE", "mark_blue", [(-.67, -.185, .075), (-.62, -.215, .13), (-.42, -.16, .19), (-.38, -.09, .205)], .005, 7, spline=4), tube("AIR PIPE", "red_hose", [(-.71, -.185, .075), (-.63, -.225, .145), (-.42, -.17, .20), (-.36, -.09, .215)], .005, 7, spline=4))
        D.badge(b, -.50, -.02, y + .002, 1, .12, .030, "dark")
    flange(b, -L)
    b.add(S.turned("OUTPUT HOUSING", "cast_alu", [(.050, 0), (.095, 0), (.100, .012), (.116, .065), (0, .065)], (-L + .050, 0, 0), (9, 0, 0), b.sides(26, 10)))
    feet(b, -.56, y - .01)


def take_off(b, L, side=-1):
    """The power take-off low at the rear of the case, a piston pump on it: for a tipper, a crane, a mixer; on the left with a transfer box, whose shaft runs on the right. Its suction hose and the pressure one."""
    c = b.c
    x, y, z = -L + .175, side * .165, -.155
    n = b.sides(22, 8)
    b.add(rbox("POWER TAKE-OFF", "castiron", (.12, .125, .15), (x + .055, y + side * .012, z), .014, 2 if c else 0))
    b.add(S.turned("HYDRAULIC PUMP", "castiron", [(0, 0), (.060, 0), (.060, .016), (.048, .020), (.056, .040), (.056, .125), (.046, .150), (0, .154)], (x - .005, y + side * .020, z), (-9, y + side * .020, z), n))
    if not c:
        return
    b.add(S.turned("POWER TAKE-OFF", "castiron", [(0, 0), (.040, 0), (.044, .008), (.044, .030), (0, .034)], (x + .115, y + side * .020, z), (9, y + side * .020, z), n), S.bolts("POWER TAKE-OFF BOLT", "steel", [(x + .055 + u, y + side * .0745, z + w) for u in (-.045, .045) for w in (-.055, .055)], (0, side, 0), .015, .010),
          S.bolts("HYDRAULIC PUMP BOLT", "steel", [(x - .021, y + side * .020 + .052 * math.cos(t), z + .052 * math.sin(t)) for t in np.radians((45, 135, 225, 315))], (-1, 0, 0), .015, .012))
    D.pipe(b, "HYDRAULIC HOSE", "rubber", [(x - .10, y + side * .070, z), (x - .10, y + side * .115, z), (x - .15, y + side * .150, z + .02), (x - .30, y + side * .175, z + .06), (x - .46, y + side * .180, z + .07)], .023, 12, 4, True)
    D.pipe(b, "HYDRAULIC HOSE", "rubber", [(x - .155, y + side * .020, z), (x - .20, y + side * .022, z), (x - .26, y + side * .06, z + .03), (x - .36, y + side * .120, z + .075), (x - .46, y + side * .125, z + .08)], .013, 10, 4, True)


DROP, ASIDE = .225, -.270                                             # the transfer box' lower shaft below and beside the upper one


def transfer(b, L, only=False):
    """The transfer box right behind the gearbox: a flange behind for the rear axles, one below in front for the driven front axle."""
    c = b.c
    n = b.sides(26, 10)
    x0, x1 = -L, -L - .15
    A, B_ = np.array([0.0, 0.0]), np.array([ASIDE, -DROP])
    d = (B_ - A) / np.linalg.norm(B_ - A)
    a0, m = math.atan2(d[1], d[0]), n // 2
    arc = lambda M, r, a, e: [M + r * np.array([math.cos(a0 + t), math.sin(a0 + t)]) for t in np.linspace(a, e, m)]        # noqa: E731
    o = lambda g: np.array([*arc(B_, .098 - g, -math.pi / 2, math.pi / 2), *arc(A, .112 - g, math.pi / 2, 1.5 * math.pi)])        # noqa: E731
    P = b.paint
    b.add(S.loft("TRANSFER BOX", P, [(x0 - .004, o(.030)), (x0 - .016, o(.010)), (x0 - .062, o(.006)), (x0 - .066, o(-.010)), (x0 - .086, o(-.010)), (x0 - .090, o(.006)), (x1 + .012, o(.010)), (x1, o(.030))], "x", 36))
    if c:
        b.add(S.bolts("TRANSFER BOX BOLT", "steel", [(x0 - .066, u, w) for u, w in D.along(o(-.001), .075)], (1, 0, 0), .014, .010))
        for s, xx in ((1, x0 - .016), (-1, x1 + .012)):
            b.add(*[rbox("TRANSFER BOX RIB", P, (.012, .006, .075), (0, 0, 0), 0, 0).moved(np.array([[1., 0, 0], [0, math.cos(t), -math.sin(t)], [0, math.sin(t), math.cos(t)]]), (xx + s * .002, *(m + .062 * np.array([-math.sin(t), math.cos(t)])))) for m in (A, B_) for t in np.radians(np.arange(8) * 45 + 10)])
        plugs(b, [(x0 - .10, *(B_ + np.array([0, -.095])))], (0, 0, -1)), D.plug(b, (x0 - .045, ASIDE - .10, -DROP + .03), (0, -1, 0), (.026, .034, .020))
    flange(b, x1 - .045, node="flange")
    flange(b, x0 + .040, -DROP, ASIDE, "flange_front", 1, .068)


def gearbox(kind):
    def make(v):
        b = D.Drive(v)
        L, got = LENGTH[kind], v._got
        if not v.near:
            b.add(S.turned("GEARBOX", "cast_alu", [(0, 0), (.25, 0), (.17, .17), (.17, L - .15), (.07, L), (0, L)], (0, 0, 0), (-9, 0, 0), 8))
            b.boxes.append(((L, .40, .42), (-L / 2, 0, -.02)))
            return b.done()
        {"automatic": automatic, "manual": manual}[kind](b) if kind in ("automatic", "manual") else auto_12(b, kind.endswith("retarder"))
        if got.get("transfer"):                                       # the flange is the transfer box' now
            b.out = [p for p in b.out if p.node != "flange"]
            transfer(b, L)
        if got.get("pump"):
            take_off(b, L, 1 if got.get("transfer") else -1)
        make.ports = b.ports
        b.boxes.append(((L, .40, .42), (-L / 2, 0, -.02)))
        return b.done()
    return make
