"""What hangs on the frame's sides (task 0883e). Drawn for the left side: x = 0 the front end, the thing reaches back to −room; z = 0 the
frame's upper edge; y from the vehicle's middle (the rail's outside is at 0.425).

Every one stands on brackets bolted to the rail, with its straps, hoses, lids and latches. Sizes and where they were read: ``tasks/0883/REF-chassis.md``.
"""
from __future__ import annotations

import math

import numpy as np

from ..kit import SIDE, bar, plate, rbox, rect, revolve, rounded, tube
from ..truck_frame import Field, Number, Option, Thing
from . import _steel as S
from ._kit import Bench, markers

WIDE, HIGH = .64, .62                       # a tank across and upright: 0.39 m2, so 600 litres are 1.5 m long
FULL = {"alu": .385, "drum": .3265, "box": .39, "plastic": .375}      # m2 inside: superellipse, circle of 0.645 m, box
FRONT = np.array([[0., 0, 1], [1, 0, 0], [0, 1, 0]])


def tank_room(v):
    return round((v.litres or 0) / 1000 / FULL.get(v.style, .39), 3)


def filler(b, x, y, z, mat="black", r=.052):
    """Neck, cap with its grip and lock, and the chain that keeps it."""
    b.add(S.turned("TANK NECK", "alu", [(r * .86, 0), (r * .86, .028), (r * .95, .030), (r * .95, .036), (0, .036)], (x, y, z - .012), (x, y, 9), 20 if b.v.close else 10),
          S.turned("TANK CAP", mat, [(r, 0), (r * 1.05, .004), (r * 1.05, .022), (r * .96, .030), (0, .031)], (x, y, z + .020), (x, y, 9), 20 if b.v.close else 10))
    if b.v.close:
        b.add(rbox("TANK CAP GRIP", mat, (r * 1.7, .016, .016), (x, y, z + .056), .004, 1), S.turned("TANK LOCK", "steel", [(.011, 0), (.011, .006), (0, .006)], (x, y, z + .062), (x, y, 9), 10),
              tube("TANK CAP CHAIN", "steel", [(x - r, y, z + .028), (x - r - .03, y - .01, z + .006), (x - r - .075, y - .02, z + .010)], .0025, 4))


def tank(v):
    b, L, c = Bench(v), tank_room(v), v.close
    z, y, style = -.38, .86, v.style
    n = v.pick(36, 16, 8)
    if style == "drum":
        r = .3225
        hy, hz, p, mat = r, r, 2.0, "alu"
    else:
        hy, hz, p, mat = WIDE / 2, HIGH / 2, {"alu": 4.6, "plastic": 6.0}.get(style, 14.0), {"alu": "alu", "plastic": "black"}.get(style, "chassis")
    sec = lambda k=0.0: S.ring(hy + k, hz + k, p, n, y, z, math.pi / n if p > 3 else 0)                # noqa: E731
    b.boxes.append(((L, 2 * hy, 2 * hz), (-L / 2, y, z)))
    if not v.near:
        b.add(S.loft("FUEL TANK", mat, [(0, sec()), (-L, sec())]))
        return b.done()
    # the body; its ends are pressed in and stand back behind the seam
    e = [(0, sec(-.006)), (0, sec()), (-.018, sec()), (-.020, sec(-.003))]
    mid = []
    if style != "drum" or L > .7:
        for q in range(1, max(2, round(L / .48))):                     # the seams of the walls inside
            x = -L * q / max(2, round(L / .48))
            mid += [(x + .012, sec(-.003)), (x + .006, sec(-.0005 if style != "plastic" else -.014)), (x - .006, sec(-.0005 if style != "plastic" else -.014)), (x - .012, sec(-.003))]
    back = [(-L - x, s) for x, s in e[::-1]]
    b.add(S.loft("FUEL TANK", mat, [(-.028, sec(-.012)), *e, *(mid if c else ()), *back, (-L + .028, sec(-.012))], angle=32, caps=False))
    for x0, d in ((-.028, 1), (-L + .028, -1)):                        # the pressed end: a dish with a flat middle
        b.add(S.loft("FUEL TANK END", mat, [(x0, sec(-.011)), (x0 + d * .008, sec(-.035)), (x0 + d * .010, sec(-.075)), (x0 + d * .002, sec(-.095)), (x0 + d * .002, sec(-.20))], angle=35))
    k = 2 if L < 1.35 else 3
    at = [-(L * (q + .5) / k + (.0 if k > 2 else (q - .5) * -.10 * L)) for q in range(k)]
    S.arms(b, at, z - hz - .012, y + hy * (.55 if style != "drum" else .2))
    for x in at:
        if c:
            b.add(S.strap("TANK STRAP RUBBER", "rubber", sec(.0005), x, .058, .003))
        b.add(S.strap("TANK STRAP", "stainless", sec(.0035), x, .046, .003))
        if c:                                                         # the strap's tensioner under its outer edge
            ty = y + hy * (.75 if style != "drum" else 0)
            b.add(tube("TANK STRAP SCREW", "steel", [(x, ty, z - hz - .055), (x, ty, z - hz + .01)], .007, 8), rbox("TANK STRAP LUG", "stainless", (.046, .040, .010), (x, ty, z - hz - .010), .002, 1),
                  S.bolts("TANK STRAP NUT", "steel", [(x, ty, z - hz - .016)], (0, 0, -1), .020, .014))
    fx = -min(.24, L * .36)
    top = z + hz * (1.0 if style != "drum" else .90)
    filler(b, fx, y + hy * (.42 if style != "drum" else .43), top)
    if c:
        b.add(S.turned("LEVEL SENDER", "black", [(0, 0), (.036, 0), (.036, .010), (.022, .012), (.022, .028), (0, .030)][::-1], (-L * .55, y - .08, z + hz - .004), (-L * .55, y - .08, 9), 16),
              S.hose("FUEL HOSE", "black", [(-L * .55 + .012, y - .10, z + hz + .012), (-L * .55 + .05, y - .22, z + hz + .05), (-L * .55 + .03, .50, -.05), (-L * .55 - .10, .44, -.10)], .009),
              S.hose("FUEL HOSE", "black", [(-L * .55 - .012, y - .10, z + hz + .012), (-L * .55 - .05, y - .20, z + hz + .045), (-L * .55 - .06, .50, -.07), (-L * .55 - .16, .44, -.12)], .007),
              S.turned("DRAIN PLUG", "steel", [(.020, 0), (.020, .010), (.012, .012), (.012, .020), (0, .020)], (-L * .5, y, z - hz), (-L * .5, y, -9), 6))
        if style in ("alu", "drum") and L > .75:                       # a step on top of it, tread plate on two feet
            w = min(.62, L - .5)
            x = -L + .10 + w / 2
            t = z + hz + .022
            b.add(rbox("TANK STEP", "alu", (w, .22, .006), (x, y + .10, t), .002, 1), rbox("TANK STEP EDGE", "alu", (w, .005, .030), (x, y + .21, t - .012), 0, 0), S.tread("TANK STEP TREAD", "alu", x - w / 2, x + w / 2, y, y + .20, t + .003))
    return b.done()


# --------------------------------------------------------------------------------------------- boxes
def shell(b, name, mat, L, y0, y1, z0, z1, r=.03):
    b.add(rbox(name, mat, (L, y1 - y0, z1 - z0), (-L / 2, (y0 + y1) / 2, (z0 + z1) / 2), r, 2 if b.v.close else 1 if b.near else 0))
    b.boxes.append(((L, y1 - y0, z1 - z0), (-L / 2, (y0 + y1) / 2, (z0 + z1) / 2)))


def battery(v):
    """A plastic lid over two batteries on a steel tray; two latches, ribs pressed in, a step below."""
    b, L, c = Bench(v), v.length, v.close
    y0, y1, z0, z1 = .56, 1.12, -.50, -.03
    if not v.near:
        shell(b, "BATTERY BOX", "black", L, y0, y1, z0, z1)
        return b.done()
    S.arms(b, (-.10, -L + .10), z0 + .02, y1 - .10)
    b.add(rbox("BATTERY TRAY", "chassis", (L - .02, y1 - y0 - .02, .10), (-L / 2, (y0 + y1) / 2, z0 + .06), .010, 1), rbox("BATTERY TRAY EDGE", "chassis", (L + .004, y1 - y0 + .01, .012), (-L / 2, (y0 + y1) / 2, z0 + .112), .003, 1 if c else 0))
    n = 24 if c else 12                                               # the lid: narrower to the top, its skirt over the tray
    lid = lambda k, z: (z, S.ring((L - .012) / 2 - k, (y1 - y0) / 2 - k, 9, n, -L / 2, (y0 + y1) / 2, math.pi / n))          # noqa: E731
    b.add(S.loft("BATTERY BOX", "black", [lid(-.006, z0 + .100), lid(-.006, z0 + .135), lid(.004, z0 + .139), lid(.012, z1 - .035), lid(.024, z1 - .010), lid(.050, z1), lid(.16, z1 + .001)], "z", 32))
    b.boxes.append(((L, y1 - y0, z1 - z0), (-L / 2, (y0 + y1) / 2, (z0 + z1) / 2)))
    if c:
        for q in range(4):
            z = z0 + .175 + q * .058
            b.add(rbox("BATTERY BOX RIB", "black", (L - .22, .012, .022), (-L / 2, y1 - .010, z), .005, 1))
        for x in (-.075, -L + .075):
            S.latch(b, x, y1 - .002, z0 + .13)
        for q in np.linspace(-.10, -L + .10, 4):
            b.add(rbox("BATTERY BOX RIB", "black", (.020, y1 - y0 - .16, .010), (float(q), (y0 + y1) / 2, z1 + .002), .003, 1))
        b.add(S.hose("BATTERY CABLE", "red_hose", [(-.14, y0 + .02, z0 + .16), (-.14, .50, z0 + .24), (-.20, .45, -.16)], .012), S.hose("BATTERY CABLE", "black", [(-.20, y0 + .02, z0 + .16), (-.21, .50, z0 + .22), (-.28, .45, -.18)], .012))
    else:
        b.add(*[rbox("BATTERY BOX RIB", "black", (L - .22, .012, .030), (-L / 2, y1 - .010, z0 + .175 + q * .087), 0, 0) for q in range(3)], *[rbox("CATCH", "steel", (.030, .020, .10), (x, y1 + .006, z0 + .13), 0, 0) for x in (-.075, -L + .075)])
    b.add(rbox("BATTERY STEP", "alu", (L - .06, .16, .008), (-L / 2, y1 + .015, z0 - .02), .002, 1 if c else 0), *[rbox("BATTERY STEP ARM", "chassis", (.03, .30, .020), (x, y1 - .06, z0 - .034), .004, 1 if c else 0) for x in (-.12, -L + .12)])
    if c:
        b.add(S.tread("BATTERY STEP TREAD", "alu", -L + .03, -.03, y1 - .06, y1 + .09, z0 - .016))
    return b.done()


def adblue(v):
    """Black plastic, blown in one piece: a waist for its strap, a blue cap on a slanting neck, heated hoses."""
    b, L, c = Bench(v), v.length, v.close
    y0, y1, z0, z1 = .56, 1.02, -.54, -.04
    if not v.near:
        shell(b, "ADBLUE TANK", "black", L, y0, y1, z0, z1)
        return b.done()
    n, ym, zm = 28 if c else 14, (y0 + y1) / 2, (z0 + z1) / 2
    R = lambda k: S.ring((y1 - y0) / 2 - k, (z1 - z0) / 2 - k, 6, n, ym, zm, math.pi / n)              # noqa: E731
    m = L / 2
    b.add(S.loft("ADBLUE TANK", "black", [(-.004, R(.10)), (0, R(.03)), (-.014, R(.008)), (-.035, R(0)), (-m + .045, R(0)), (-m + .034, R(.012)), (-m - .034, R(.012)), (-m - .045, R(0)), (-L + .035, R(0)), (-L + .014, R(.008)), (-L, R(.03)), (-L + .004, R(.10))]),
          S.strap("TANK STRAP", "stainless", R(.0115), -m, .046, .004))
    b.boxes.append(((L, y1 - y0, z1 - z0), (-L / 2, ym, zm)))
    S.arms(b, (-m,) if L < .36 else (-.09, -L + .09), z0 - .004, y1 - .06)
    p, d = np.array([-L * .5 + .08, y1 - .075, z1 - .035]), np.array([0, .5, .87])
    b.add(S.turned("ADBLUE NECK", "black", [(.045, 0), (.045, .05), (0, .05)], p, p + d, 16 if c else 8), S.turned("ADBLUE CAP", "mark_blue", [(.050, 0), (.053, .004), (.053, .024), (.046, .032), (0, .033)], p + d * .045, p + d, 16 if c else 8))
    if c:
        b.add(rbox("ADBLUE CAP GRIP", "mark_blue", (.075, .014, .014), (0, 0, 0), .003, 1).moved(S.turn_to(d) @ np.array([[1., 0, 0], [0, 0, 1], [0, -1, 0]]), p + d * .082),
              S.turned("LEVEL SENDER", "black", [(.045, 0), (.045, .012), (.028, .015), (.028, .035), (0, .037)], (-L + .11, ym - .06, z1 - .004), (-L + .11, ym - .06, 9), 16),
              S.hose("ADBLUE HOSE", "black", [(-L + .12, ym - .06, z1 + .03), (-L + .10, .52, z1 + .05), (-L + .04, .45, -.08)], .009), S.hose("ADBLUE HOSE", "black", [(-L + .09, ym - .06, z1 + .03), (-L + .06, .53, z1 + .035), (-L + .02, .45, -.10)], .009))
    return b.done()


def traction(v):
    """Traction batteries: packs in an aluminium tray between crash bars, an orange cable and two coolant hoses on each."""
    b, L, c = Bench(v), v.length, v.close
    y0, y1, z0, z1 = .53, 1.13, -.66, -.03
    if not v.near:
        shell(b, "BATTERY", "chassis", L, y0, y1, z0, z1)
        return b.done()
    k = max(1, round(L / .62))
    S.arms(b, [-L * (q + .5) / k for q in range(k)], z0 + .03, y1 - .08)
    w = L / k
    for q in range(k):
        x = -w * (q + .5)
        b.add(rbox("BATTERY PACK", "alu", (w - .016, y1 - y0 - .09, z1 - z0 - .10), (x, (y0 + y1) / 2 - .01, (z0 + z1) / 2 + .02), .018, 2 if c else 1), rbox("BATTERY PACK LID", "alu", (w - .006, y1 - y0 - .076, .012), (x, (y0 + y1) / 2 - .01, z1 - .060), .004, 1 if c else 0))
        if c:
            for z in np.linspace(z0 + .13, z1 - .13, 5):
                b.add(rbox("BATTERY PACK RIB", "alu", (w - .10, .010, .040), (x, y1 - .052, float(z)), .004, 1))
            b.add(S.bolts("BATTERY PACK BOLT", "steel", [(x + e, y1 - .058, z1 - .054) for e in np.linspace(-w / 2 + .05, w / 2 - .05, 6)], (0, 0, 1), .012, .008),
                  rbox("PLUG", "orange_plate", (.11, .05, .07), (x + .08, y0 + .06, z1 - .02), .010, 1), S.hose("HIGH-VOLTAGE CABLE", "orange_plate", [(x + .06, y0 + .06, z1), (x + .02, y0 - .02, z1 + .01), (x - .06, .45, -.06), (x - .20, .44, -.09)], .015),
                  S.hose("COOLANT HOSE", "black", [(x - .10, y0 + .08, z1 - .04), (x - .12, y0, z1), (x - .22, .455, -.13)], .013), S.hose("COOLANT HOSE", "black", [(x - .15, y0 + .08, z1 - .04), (x - .17, y0, z1 - .02), (x - .28, .455, -.17)], .013),
                  plate("WARNING SIGN", "yellow_hose", rounded([(x - .045, -.26), (x + .045, -.26), (x, -.18)], .008, 2), SIDE, y1 - .054, y1 - .0515))
    for z in (z0 + .075, z1 - .165):                                  # the crash bars in front of the packs, on spacers
        b.add(bar("CRASH BAR", "chassis", [(0, y1 - .028, z + .05), (-L, y1 - .028, z + .05)], [(.028, -.10), (.022, -.106), (-.010, -.106), (-.010, .006), (.022, .006), (.028, 0), (.028, -.036), (.012, -.042), (.012, -.058), (.028, -.064)], [0, 1.0, 0], angle=25))
    for x in (-.006, -L + .006):
        b.add(plate("BATTERY FRAME END", "chassis", rounded([(y0, z0 + .02), (y1 - .02, z0 + .02), (y1 - .02, z1 - .03), (y0, z1 - .03)], .03, 2), FRONT, x - .006, x + .006, holes=[rounded([(y0 + .10, z0 + .14), (y1 - .14, z0 + .14), (y1 - .14, z1 - .18), (y0 + .10, z1 - .18)], .05, 3)] if c else ()))
    b.boxes.append(((L, y1 - y0, z1 - z0), (-L / 2, (y0 + y1) / 2, (z0 + z1) / 2)))
    return b.done()


def toolbox(v):
    """Stainless steel: a door set in its frame, hinged below, two turning latches, a rain edge above."""
    b, L, c = Bench(v), v.length, v.close
    y0, y1, z0, z1 = .56, 1.12, -.50, -.03
    shell(b, "TOOL BOX", "stainless", L, y0, y1, z0, z1, .012)
    if not v.near:
        return b.done()
    S.lipped(b, "TOOL BOX DOOR", "stainless", -L + .035, -.035, y1, z0 + .035, z1 - .045, .005, .012, r=.012)
    b.add(bar("TOOL BOX EDGE", "stainless", [(-.005, y1, z1 - .012), (-L + .005, y1, z1 - .012)], [(0, 0), (.026, -.004), (.026, -.014), (.022, -.014), (.022, -.008), (0, -.004)], [0, 1.0, 0], angle=20))
    S.arms(b, (-.12, -L + .12) if L > .5 else (-L / 2,), z0 - .004, y1 - .10)
    if c:
        o = rounded([(-L + .11, z0 + .10), (-.11, z0 + .10), (-.11, z1 - .11), (-L + .11, z1 - .11)], .03, 3)
        b.add(plate("TOOL BOX PANEL", "stainless", o, SIDE, y1 + .012, y1 + .016, .0015))
        for x in ((-.17, -L + .17) if L > .6 else (-L / 2,)):
            b.add(revolve("TOOL BOX LATCH", "stainless", [(.036, 0), (.036, .004), (.030, .007), (.012, .007), (.012, .016), (0, .017)], 20).moved(t=(x, y1 + .012, z1 - .085)), rbox("TOOL BOX LATCH", "stainless", (.072, .012, .016), (x, y1 + .031, z1 - .085), .004, 1))
        for x in np.linspace(-.14, -L + .14, max(2, round(L / .45))):
            b.add(tube("TOOL BOX HINGE", "stainless", [(float(x) - .04, y1 + .010, z0 + .032), (float(x) + .04, y1 + .010, z0 + .032)], .007, 8))
    return b.done()


# --------------------------------------------------------------------------------------------- exhaust
def exhaust(v):
    """The box that cleans the exhaust: welded steel with a heat shield standing off it, straps, probes, the pipe from the engine, the outlet."""
    b, c = Bench(v), v.close
    if not v.near:
        b.block("SIDE BOX", "steel", (.62, .60, .56), (-.31, .86, -.32), 0, 0, far=True)
        return b.done()
    n = 32 if c else 16
    R = lambda k: S.ring(.29 - k, .27 - k, 5.0, n, .86, -.33, math.pi / n)                             # noqa: E731
    b.add(S.loft("SILENCER", "steel", [(-.032, R(.10)), (-.026, R(.03)), (-.020, R(.006)), (-.010, R(0)), (-.030, R(-.001)), (-.040, R(.006)), (-.28, R(.006)), (-.29, R(.001)), (-.33, R(.001)), (-.34, R(.006)), (-.58, R(.006)), (-.59, R(-.001)), (-.61, R(0)), (-.60, R(.006)), (-.594, R(.03)), (-.588, R(.10))], angle=30))
    b.boxes.append(((.62, .58, .54), (-.31, .86, -.33)))
    S.arms(b, (-.12, -.50), -.615, 1.06)
    for x in (-.12, -.50):
        b.add(S.strap("SILENCER STRAP", "stainless", R(.004), x, .040, .005))
    # the shield: 1.5 mm sheet, 15 mm before the box, with rows of slots
    o = rounded([(-.565, -.545), (-.055, -.545), (-.055, -.115), (-.565, -.115)], .04, 3)
    holes = [rounded([(x - .026, z - .006), (x + .026, z - .006), (x + .026, z + .006), (x - .026, z + .006)], .0055, 2) for x in np.linspace(-.50, -.12, 6) for z in np.linspace(-.49, -.17, 9)] if c else ()
    b.add(plate("HEAT SHIELD", "stainless", o, SIDE, 1.166, 1.1685, holes=holes))
    b.add(S.hose("EXHAUST", "steel", [(-.30, 1.02, -.56), (-.30, 1.03, -.66), (-.33, 1.06, -.71), (-.40, 1.14, -.735), (-.46, 1.20, -.745)], .058, 16 if c else 8, 3 if c else 1),
          S.hose("EXHAUST", "steel", [(-.03, .72, -.24), (-.005, .66, -.22), (-.03, .56, -.20), (-.10, .47, -.20)], .050, 14 if c else 7, 3 if c else 1))
    if c:
        b.add(revolve("EXHAUST END", "dark", [(0, 0), (.050, 0)], 16).moved(S.turn_to((-.06, .06, -.01)), (-.4605, 1.2005, -.7451)),
              S.bolts("HEAT SHIELD BOLT", "steel", [(x, 1.168, z) for x in (-.535, -.085) for z in (-.515, -.145)], (0, 1, 0), .014, .008), *[S.turned("HEAT SHIELD FOOT", "steel", [(.008, 0), (.008, .03), (0, .03)], (x, 1.139, z), (x, 9, z), 6) for x in (-.535, -.085) for z in (-.515, -.145)],
              *[S.turned("PROBE", "steel", [(.014, 0), (.014, .012), (.009, .014), (.009, .045), (.012, .046), (.012, .065), (0, .065)], (x, .80, -.062), (x, .80, 9), 8) for x in (-.18, -.31, -.45)],
              *[S.hose("PROBE CABLE", "black", [(x, .80, .0), (x - .02, .72, .03), (x - .05, .52, -.02), (x - .10, .44, -.09)], .004, 5) for x in (-.18, -.31, -.45)])
    return b.done()


# --------------------------------------------------------------------------------------------- spare wheel, air, gas, chocks
def loose_wheel(v, near, close):
    """A wheel that is carried: the tyre and its steel rim."""
    from .wheel import wheel

    class W:
        tyre_r, tyre_w, rim_r, rim, tread, twin, driven, hubs, hub_drive, level = v.tyre_r, v.tyre_w, v.rim_r, "steel", "road", False, False, "plain", "", v.level

        @staticmethod
        def pick(*a):
            return v.pick(*a)
    W.near, W.close = near, False
    del close
    return [p for p in wheel(W).parts if p.name in ("TYRE", "RIM")]


def spare(v):
    """A carrier under the frame's edge: two arms, a plate on a winch chain, the wheel lying flat on it."""
    b, r, c = Bench(v), v.tyre_r, v.close
    flat = [[1, 0, 0], [0, 0, -1], [0, 1, 0]]
    y, z = 1.262 - r, -.300 - v.tyre_w / 2                             # flat under the rail's lower edge
    b.boxes.append(((2 * r, 1.0, .3), (-r, y, z)))
    for p in loose_wheel(v, v.near, c):
        b.add(p.moved(flat, (-r, y, z)))
    if not v.near:
        return b.done()
    d = v.tyre_w / 2
    for x in (-r - .22, -r + .22):
        o = [(.427, -.02), (.50, -.02), (1.06, z + d + .075), (1.06, z + d + .030), (.52, z + d + .030), (.427, z + d + .030 - .02)]
        b.add(plate("SPARE CARRIER ARM", "chassis", o, FRONT, x - .005, x + .005), rbox("SPARE CARRIER ARM", "chassis", (.06, .66, .008), (x, .76, z + d + .028), 0, 0), rbox("SPARE CARRIER FOOT", "chassis", (.10, .012, .20), (x, .431, -.12), .003, 1))
        if c:
            b.add(S.bolts("FRAME BOLT", "chassis", [(x + e, .437, q) for e in (-.03, .03) for q in (-.05, -.19)], (0, 1, 0), .022, .014))
    b.add(rbox("SPARE CARRIER BEAM", "chassis", (.50, .06, .05), (-r, y, z + d + .055), .006, 1), rbox("SPARE CARRIER PLATE", "chassis", (.34, .09, .012), (-r, y, z - .075), .004, 1), tube("SPARE CARRIER SCREW", "steel", [(-r, y, z - .11), (-r, y, z + d + .10)], .012, 8))
    if c:
        b.add(S.turned("SPARE WINCH", "chassis", [(.055, 0), (.055, .09), (0, .09)], (-r - .05, y, z + d + .10), (-r + 9, y, z + d + .10), 16), tube("SPARE WINCH CRANK", "steel", [(-r + .04, y, z + d + .10), (-r + .08, y, z + d + .10), (-r + .08, 1.02, z + d + .10)], .010, 8),
              S.bolts("SPARE CARRIER NUT", "steel", [(-r, y, z - .082)], (0, 0, -1), .04, .03))
    return b.done()


def bottle(name, mat, L, r, at, c, d=(-1.0, 0, 0), valve="steel"):
    """A pressure bottle from ``at`` along ``d``: round shoulders, a neck with its valve."""
    a = np.linspace(0, math.pi / 2, 5 if c else 3)
    e = [(max(.028, r * math.sin(t)), r * .62 * (1 - math.cos(t))) for t in a]
    p = [(0, -.022), (.026, -.022), *e, *[(q, L - w) for q, w in e[::-1]], (.026, L + .022), (0, L + .022)]
    at, d = np.asarray(at, float), np.asarray(d, float)
    out = [S.turned(name, mat, p, at, at + d, 26 if c else 12)]
    if c:
        out.append(S.turned(name + " VALVE", valve, [(.018, 0), (.018, .03), (.024, .032), (.024, .055), (0, .055)], at - d * .020, at - d * 9, 8))
    return out


def air_tanks(v):
    """Two compressed-air tanks one above the other on two straps, their pipes and drain valves."""
    b, L, c = Bench(v), v.length, v.close
    r, y = .125, .60
    b.boxes.append(((L, .25, .52), (-L / 2, y, -.27)))
    if not v.near:
        b.add(rbox("SIDE BOX", "black", (L, .25, .51), (-L / 2, y, -.28), 0, 0))
        return b.done()
    for z in (-.15, -.41):
        k = [(0, 0), (r * .55, .006), (r * .88, .032), (r, .066), (r, L - .066), (r * .88, L - .032), (r * .55, L - .006), (0, L)]
        b.add(S.turned("AIR TANK", "black", k, (0, y, z), (-1, y, z), 26 if c else 12))
        if c:
            b.add(*[S.turned("AIR TANK SEAM", "black", [(r, 0), (r + .003, .004), (r + .003, .012), (r, .016)], (x, y, z), (x - 1, y, z), 26) for x in (-.060, -L + .076)],
                  S.turned("DRAIN VALVE", "steel", [(.010, 0), (.010, .02), (.018, .022), (.018, .028), (0, .028)], (-L / 2, y, z - r), (-L / 2, y, -9), 8), S.turned("AIR FITTING", "steel", [(.013, 0), (.013, .025), (0, .025)], (-.10, y - .05, z + r * .9), (-.10, y - .05, 9), 8),
                  S.hose("AIR HOSE", "black", [(-.10, y - .05, z + r * .9 + .02), (-.12, y - .10, z + r + .045), (-.18, .45, z + r + .02)], .007))
    for x in (-.16, -L + .16):
        b.add(rbox("AIR TANK CRADLE", "chassis", (.05, .012, .52), (x, .433, -.27), .003, 1 if c else 0), *[rbox("AIR TANK CRADLE", "chassis", (.05, .06, .05), (x, .462, z), .004, 1 if c else 0) for z in (-.15, -.41)])
        b.add(*[S.turned("AIR TANK STRAP", "stainless", [(r, 0), (r + .004, 0), (r + .004, .034), (r, .034)], (x + .017, y, z), (x - 1, y, z), 26 if c else 12) for z in (-.15, -.41)])
        if c:
            b.add(S.bolts("FRAME BOLT", "chassis", [(x, .439, z) for z in (-.03, -.23)], (0, 1, 0), .020, .013))
    return b.done()


def gas(v):
    """Gas bottles lying along the frame, two rows of two in a steel cradle, with the pipe that joins them and the valve box."""
    b, L, c = Bench(v), v.length, v.close
    r = .150
    mats = "grey"
    b.boxes.append(((L, .62, .62), (-L / 2, .84, -.34)))
    if not v.near:
        b.add(rbox("GAS BOTTLES", mats, (L, .62, .62), (-L / 2, .84, -.34), 0, 0))
        return b.done()
    at = [(y, z) for y in (.685, 1.000) for z in (-.185, -.500)]
    for y, z in at:
        b.add(*bottle("GAS BOTTLE", mats, L - .13, r, (-.065, y, z), c))
    ks = (-.22, -L + .22) if L < 1.7 else (-.22, -L / 2, -L + .22)
    S.arms(b, ks, -.672, 1.10)
    for x in ks:
        for y, z in at:
            b.add(S.turned("GAS BOTTLE STRAP", "stainless", [(r, 0), (r + .0045, 0), (r + .0045, .040), (r, .040)], (x + .02, y, z), (x - 1, y, z), 26 if c else 12))
        b.add(rbox("GAS BOTTLE CRADLE", "chassis", (.05, .62, .012), (x, .843, -.3425), .003, 1 if c else 0), rbox("GAS BOTTLE CRADLE", "chassis", (.05, .010, .64), (x, 1.158, -.3425), .003, 1 if c else 0))
    if c:
        b.add(*[S.hose("GAS PIPE", "steel", [(-.012, y, z), (.004, y, z + .02), (.004, .84, z + .06), (.004, .84, -.3425)], .005, 5, 3) for y, z in at], rbox("GAS VALVE BOX", "stainless", (.03, .16, .12), (-.005, .84, -.3425), .006, 1),
              rbox("GAS SIGN PLATE", "chassis", (.16, .004, .16), (ks[-1], 1.165, -.3425), .001, 1), plate("GAS SIGN", "mark_green", [(ks[-1] - .068, -.3425), (ks[-1], -.4105), (ks[-1] + .068, -.3425), (ks[-1], -.2745)], SIDE, 1.167, 1.1685))
    return b.done()


def chocks(v):
    """Two wheel chocks on their holder."""
    b, c = Bench(v), v.close
    for k in range(2):
        y = .50 + k * .19
        o = [(-.02, -.40), (-.34, -.40), (-.34, -.37), (-.30, -.33), (-.24, -.24), (-.18, -.18), (-.13, -.165), (-.10, -.18), (-.02, -.37)]
        h = [[(-.10, -.37), (-.24, -.37), (-.20, -.27), (-.15, -.22), (-.13, -.23)]] if c else ()
        b.add(plate("WHEEL CHOCK", "yellow_hose", o, SIDE, y, y + .16, .006 if c else 0, holes=h))
        if c:
            b.add(*[rbox("WHEEL CHOCK RIB", "yellow_hose", (.020, .15, .014), (x, y + .08, z), .003, 1) for x, z in ((-.29, -.312), (-.255, -.262), (-.215, -.212))])
    if v.near:
        b.add(rbox("CHOCK HOLDER", "chassis", (.36, .42, .010), (-.18, .64, -.406), .003, 1), rbox("CHOCK HOLDER", "chassis", (.05, .010, .36), (-.18, .431, -.23), .003, 1), tube("CHOCK HOLDER BAR", "steel", [(-.07, .44, -.30), (-.07, .87, -.30)], .008, 8))
        if c:
            b.add(S.bolts("FRAME BOLT", "chassis", [(-.18, .436, z) for z in (-.08, -.19)], (0, 1, 0), .022, .014))
    b.boxes.append(((.34, .40, .25), (-.18, .66, -.29)))
    return b.done()


# --------------------------------------------------------------------------------------------- the sides
def guard(v):
    """The side guard of a truck: two rails 0.35 … 0.95 m above the road, at most 0.12 m inside the body (UN R73)."""
    b, L, d, c = Bench(v), v.length, -v.frame_z, v.close
    b.boxes.append(((L, .03, .40), (-L / 2, 1.215, .64 + d)))
    if not v.near:
        for z in (.50, .77):
            b.add(rbox("SIDE GUARD", "alu", (L, .03, .10), (-L / 2, 1.215, z + d), 0, 0))
        return b.done()
    # an extruded rail: a hollow face with two ribs, open behind, round at its edges
    sec = [(0, -.050), (.022, -.052), (.029, -.044), (.029, -.018), (.024, -.014), (.024, -.004), (.029, 0), (.029, .018), (.024, .022), (.024, .030), (.029, .034), (.029, .044), (.022, .052), (0, .050), (0, .046), (.020, .046), (.020, -.046), (0, -.046)]
    if not c:
        sec = [(0, -.05), (.022, -.052), (.029, -.044), (.029, .044), (.022, .052), (0, .05), (0, .046), (.020, .046), (.020, -.046), (0, -.046)]
    for z in (.50, .77):
        b.add(bar("SIDE GUARD", "alu", [(-.010, 1.201, z + d), (-L + .010, 1.201, z + d)], sec, [0, 1.0, 0], angle=25))
        if c:
            b.add(*[rbox("SIDE GUARD CAP", "black", (.012, .033, .106), (x, 1.2155, z + d), .004, 1) for x in (-.005, -L + .005)])
    for x in np.linspace(-.16, -L + .16, max(2, round(L / 1.1))) if L > .7 else (-L / 2,):
        x = float(x)
        b.add(plate("GUARD POST", "chassis", rounded([(x - .035, .43 + d), (x + .035, .43 + d), (x + .035, .90 + d), (x - .035, .90 + d)], .01, 2), SIDE, 1.192, 1.198, holes=[[(x - .015, .58 + d), (x + .015, .58 + d), (x + .015, .69 + d), (x - .015, .69 + d)]] if c else ()),
              rbox("GUARD POST", "chassis", (.006, .045, .46), (x - .032, 1.172, .665 + d), 0, 0),
              tube("GUARD ARM", "chassis", [(x, 1.180, .84 + d), (x, 1.00, .86 + d), (x, .60, -.15), (x, .428, -.15)], .021, 10 if c else 5), rbox("GUARD ARM FOOT", "chassis", (.09, .010, .11), (x, .431, -.15), .003, 1 if c else 0))
        if c:
            b.add(S.bolts("SIDE GUARD BOLT", "steel", [(x, 1.225, z + d - .009) for z in (.50, .77)], (0, 1, 0), .016, .006), S.bolts("FRAME BOLT", "chassis", S.pattern(x, -.15, .055, .070, .436), (0, 1, 0), .018, .012))
    if L > .9:
        markers(b, (-L / 2,), 1.237, .77 + d, 2, side=1)
    return b.done()


def skirt(v):
    """Panels in the truck's colour, 3 cm thick at their edges, on hinges from the frame; a rubber strip below."""
    b, L, d, c = Bench(v), v.length, -v.frame_z, v.close
    n = max(1, round(L / 1.1))
    b.boxes.append(((L, .03, -.33 - d), (-L / 2, 1.20, (.30 + d) / 2)))
    lo, hi = .36 + d, -.03
    for k in range(n):
        a, e = -L * k / n - .004, -L * (k + 1) / n + .004
        b.add(plate("SKIRT PANEL", "body", np.asarray(rect(e, lo, a, hi, .014, 3 if c else 1) if v.near else [(e, lo), (a, lo), (a, hi), (e, hi)]), SIDE, 1.190, 1.215, .006 if v.near else 0))
        if v.near:                                                    # a pressed step along the panel, and a grip to swing it up
            m, w = (a + e) / 2, a - e
            b.add(plate("SKIRT RAIL", "black", rounded([(e + .02, lo - .055), (a - .02, lo - .055), (a - .02, lo + .008), (e + .02, lo + .008)], .008, 2), SIDE, 1.178, 1.206, .003 if c else 0))
            b.add(*[rbox("SKIRT FRAME", "chassis", (.035, .025, hi - lo - .06), (x, 1.176, (lo + hi) / 2), 0, 0) for x in (e + .08, a - .08)], tube("SKIRT ARM", "chassis", [(m, 1.176, hi - .10), (m, .80, hi - .08), (m, .43, -.12)], .016, 8 if c else 5))
            if c:
                g = rounded([(m - .055, lo + .035), (m + .055, lo + .035), (m + .055, lo + .075), (m - .055, lo + .075)], .018, 3)
                b.add(plate("SKIRT GRIP", "dark", g, SIDE, 1.2150, 1.2158), plate("SKIRT GRIP", "black", rounded([(m - .064, lo + .068), (m + .064, lo + .068), (m + .064, lo + .086), (m - .064, lo + .086)], .008, 2), SIDE, 1.214, 1.221, .002))
                b.add(S.bolts("SKIRT BOLT", "steel", [(x, 1.206, lo - .024) for x in (e + .10, a - .10)], (0, 1, 0), .012, .005))
            del w
    if L > .9:
        markers(b, (-L / 2,), 1.219, .62 + d, 2, side=1)
    return b.done()


long_ = lambda lo, hi, step=.05: Number("length", "Length", lo, hi, step, "m")                      # noqa: E731
room = lambda v: v.length or 0.0                                                                # noqa: E731
STYLES = Field("style", "Shape", (Option("alu", "Aluminium, round edges"), Option("drum", "Aluminium, round"), Option("box", "Steel box"), Option("plastic", "Plastic")))
MODULES = (
    Thing("tank", "Fuel tank", tank, weight=5, where="side", room=tank_room, grow="litres", likes=600, most=2, mass=lambda v: .1 + .00085 * v.litres, fields=(Number("litres", "Litres", 150, 1000, 50, "l"), STYLES), shuts=True),
    Thing("battery", "Battery box", battery, weight=4, room=room, grow="length", likes=.55, fields=(long_(.40, .90),), mass=.15, shuts=True),
    Thing("traction", "Traction batteries", traction, weight=0, room=room, grow="length", likes=2.2, most=2, fields=(long_(.70, 2.40, .1),), gives=("traction",), mass=lambda v: .55 * v.length, shuts=True),
    Thing("adblue", "AdBlue tank", adblue, weight=3, room=room, grow="length", likes=.40, fields=(long_(.30, .60),), mass=.08, shuts=True),
    Thing("toolbox", "Tool box", toolbox, weight=2, room=room, grow="length", likes=.70, most=4, fields=(long_(.40, 1.50),), mass=.05, shuts=True),
    Thing("silencer", "Exhaust box, outlet low", exhaust, weight=2, room=lambda v: .64, mass=.12, shuts=True),
    Thing("spare", "Spare wheel", spare, weight=1, asks=("tyre_r", "tyre_w", "rim_r"), room=lambda v: 2 * v.tyre_r + .02, mass=.10),
    Thing("air_tanks", "Air tanks", air_tanks, weight=2, room=room, grow="length", likes=.80, most=2, fields=(long_(.50, 1.20, .1),), mass=.04),
    Thing("gas", "Gas bottles", gas, weight=0, room=room, grow="length", likes=1.6, most=2, fields=(long_(.90, 2.40, .1),), gives=("gas",), mass=lambda v: .30 * v.length),
    Thing("chocks", "Wheel chocks", chocks, weight=1.5, room=lambda v: .36, mass=.01),
    Thing("side_guard", "Side guard", guard, weight=5, asks=("length", "frame_z"), fills=True, around=True, mass=.04),
    Thing("skirts", "Side skirts", skirt, weight=2, asks=("length", "frame_z"), fills=True, mass=.05),
)
