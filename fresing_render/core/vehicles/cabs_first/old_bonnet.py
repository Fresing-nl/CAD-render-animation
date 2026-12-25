"""An old one: a short bonnet between two round wings, round lamps in them, an upright grille, a small cab behind, drum tank, tube mirrors (task 0836c1).

Our own design in the manner of the 1960s and 70s. 4 x 2 tractor, wheelbase 3.60 m. No measured drawing was found: the wheelbase is from sellers' lists, the
rest is judged by eye (``tasks/0836-vehicles-build.md``).
"""
from __future__ import annotations

import numpy as np

from ..kit import SIDE, bar, box_cage, cutter, rbox, revolve, rounded
from ..parts import bowl, dress, facing, number_plate, on_line, round_lamp, side_line, tagged
from ..spec import Design, Size
from ..truck_kit import Both, CabShape, Truck, curve, less, sym, wheel_round

RX, END = -3.60, -4.45
CAB = CabShape(
    back=-1.72,
    front=[(.7, -.04), (1.62, -.03), (1.74, -.05), (2.3, -.20), (2.5, -.32)],
    bow=[(.7, .10), (1.7, .12), (2.4, .12)],
    plan=[(-1.75, 1.01), (-1.6, 1.06), (-.6, 1.07), (-.3, 1.05), (0, 1.00)],
    tuck=[(.7, .97), (.95, 1.0), (1.55, .995), (2.0, .95), (2.35, .90), (2.6, .80)],
    roof=[(-1.75, 2.44), (-1.45, 2.56), (-.9, 2.58), (-.5, 2.53), (-.25, 2.42), (0, 2.30)],
    lean=[(1.6, 0), (2.5, .10)], rows=[.72, .79, 1.0, 1.25, 1.50, 1.68], rc=.13, rb=.09, rt=.20, ry=.15, crown=.09, power=2.4, mids=(-1.25, -.85), gap=.18)
HOOD = CabShape(
    back=-.14,
    front=[(.70, 1.02), (.80, 1.05), (1.1, 1.06), (1.35, 1.03), (1.5, .96)], bow=[(.7, .07), (1.5, .10)],
    plan=[(-.2, .64), (.4, .58), (.9, .52), (1.1, .49)], tuck=[(.7, .98), (1.0, 1.0), (1.3, .97), (1.7, .88)],
    roof=[(-.2, 1.68), (.4, 1.635), (.75, 1.585), (.95, 1.52), (1.1, 1.44)], rows=[.72, .78, .95, 1.15, 1.32], rc=.08, rt=.09, ry=.10, crown=.05, power=2.6, mids=(.12, .40), gap=.16)


def wing():
    """One round wing over the wheel (left)."""
    X = [-.80, -.74, -.52, -.18, .18, .52, .82, .99, 1.05]
    top = curve([(-.80, .80), (-.70, .93), (-.45, 1.10), (-.1, 1.205), (.2, 1.215), (.55, 1.17), (.85, 1.06), (1.0, .95), (1.05, .90)])
    low = curve([(-.80, .62), (-.6, .60), (.6, .56), (1.05, .60)])
    out = curve([(-.8, 1.04), (-.5, 1.12), (0, 1.185), (.5, 1.18), (.85, 1.13), (1.05, 1.06)])
    Y = [0, .10, .5, .86, 1.0]

    def pos(i, j, k):
        x = X[i]
        a, b = .44, out(x)
        zt, zb = top(x), low(x)
        f = Y[j]
        y = a + (b - a) * f
        drop = .10 * max(0, f - .5) ** 2 * 4 * .55
        z = (zb, zb + (zt - zb) * .30, zb + (zt - zb) * .78, zt - drop)[k]
        if k == 3 and j == 4:
            y -= .015
        if i == len(X) - 1:
            x -= .10 * max(0, f - .6) / .4 + (.05 if k == 3 else 0)
        return x, y, z
    V, F, _ = box_cage(len(X), len(Y), 4, pos)
    return V, F


def make(sp, level="near", split=False):
    t = Truck(sp, level, split, CAB, az=.505, tyre_r=.520, tyre_w=.280, open_doors=("door_fl",) if sp["doors"] == "driver" else ())
    near = t.near
    t.arch(.62, .84, -1.72, trim=0)
    # ---- the cab: a low curved screen, small windows with round corners, one in the back wall's corner
    screen = sym(rounded([(0, 1.735), (.86, 1.75), (.845, 2.10), (.76, 2.235), (0, 2.26)], [0, .10, .1, .10, 0], 6))
    t.pane("WINDSCREEN", screen, "front", .028)
    glass = rounded([(-1.23, 1.64), (-.58, 1.64), (-.62, 1.95), (-.70, 2.20), (-1.23, 2.22)], [.07, .05, .1, .08, .08], 6)
    t.pane("DOOR GLASS", glass, "side", .022)
    vent = rounded([(-.535, 1.64), (-.36, 1.64), (-.50, 1.98), (-.575, 1.98)], [.03, .04, .04, .03], 5)
    t.pane("VENT WINDOW", vent, "side", .016)
    t.pane("SLEEPER WINDOW", rounded([(-1.60, 1.70), (-1.41, 1.70), (-1.41, 2.16), (-1.55, 2.16)], .05, 5), "side", .02)
    door = less(rounded([(-.29, 1.0), (-.29, 1.62), (-.45, 2.05), (-.60, 2.28), (-1.30, 2.29), (-1.30, .90)], [.05, .15, .3, .12, .10, .06], 6), wheel_round(t.az, .80))
    t.door(door, -.33, 1.03, 66)
    t.rest(mat="body")
    # ---- the bonnet: a lid with a middle line, louvres in its sides, the upright grille
    h = t.more(*HOOD.cage(), 1.06, .64)
    grille = sym(rounded([(0, .84), (.355, .84), (.375, 1.24), (.30, 1.36), (0, 1.38)], [0, .05, .10, .10, 0], 6))
    h.opening("GRILLE", grille, .07, deep=.4)
    lid = np.array([(-.09, 1.49), (.86, 1.41), (.93, 1.385), (1.5, 1.385), (1.5, 2), (-.09, 2)])
    h.panel("BONNET", cutter(lid, SIDE, -1, 1), "body", gap=.007, r=.004, depth=.02)
    h.rest("BONNET SIDE")
    h.across("GRILLE SLAT", "chrome", grille, np.linspace(.885, 1.335, 9), [(-.02, -.010), (.002, -.012), (.008, -.004), (.004, .008), (-.02, .012)], .010)
    h.upright("GRILLE BAR", "body", grille, (0.0,), [(-.02, -.018), (.010, -.016), (.014, 0), (.010, .016), (-.02, .018)], .0, n=6)
    h.rim_of("GRILLE FRAME", "chrome", grille, [(-.02, -.012), (.010, -.012), (.018, -.002), (.014, .012), (.0, .018), (-.02, .016)])
    P, N = on_line(h.S, [(x, 0, 4) for x in np.linspace(-.10, .93, 12 if near else 4)], (0, 0, -1), 0)
    t.out.append(bar("BONNET LINE", "chrome", P, [(-.004, -.011), (.008, -.009), (.011, 0), (.008, .009), (-.004, .011)], N))
    h.badge(1.445, .085)
    if near:
        slots = []
        for x in np.linspace(.18, .72, 8):
            Q, M = side_line(h.S, [(x, 1.335)])
            slots += [dress(h.S, "BONNET LOUVRE", "black", Q[0] + M[0] * .001, M[0], (.022, .125, .008), .003), dress(h.S, "BONNET LOUVRE", "body", Q[0] + M[0] * .006 + [.020, 0, 0], M[0], (.022, .135, .018), .008)]
        Q, M = side_line(h.S, [(.02, 1.485)])
        slots.append(dress(h.S, "BONNET CATCH", "chrome", Q[0] + M[0] * .008, M[0], (.05, .10, .02), .006))
        t.pair(slots)
    # ---- the wings, each with its round lamp in a chrome ring
    V, F = wing()
    w = t.more(V, F, 1.05, 1.185)
    ww = t.more(V * [1, -1, 1], F[:, ::-1], 1.05, 1.185)
    cut = np.concatenate([[(.625, .0)], [(.625 * np.cos(a), .505 + .625 * np.sin(a)) for a in np.radians(np.linspace(0, 180, 40))], [(-.625, .0)]])
    for q, s in ((w, 1), (ww, -1)):
        q.S.cut("ARCH", cutter(cut, SIDE, -1.5, 1.5), "body", gap=0, keep=False, lip=False)
        q.S.rest("WING", "body", r=.010, depth=.03)
    front = front_of(w, .80, .835)
    c, r = front + [.022, 0, 0], .100
    ring = revolve("HEAD LAMP RING", "chrome", [(r - .004, .012), (r + .010, .014), (r + .020, .0), (r + .016, -.07), (r - .004, -.07)], 32, "x", 50, closed=True).moved(np.diag([-1., -1., 1.]), c)
    L = [ring] + bowl("HEAD LAMP", "dipped.L", c - [.004, 0, 0], r - .006, .042, 1, False)
    if near:
        dome = [(r * np.sin(a), .004 + .030 * (np.cos(a) - np.cos(.95)) / (1 - np.cos(.95))) for a in np.linspace(0, .95, 6)]
        dome = [(q * .98 / np.sin(.95), z) for q, z in dome]
        L.append(turned(revolve("HEAD LAMP GLASS", "clear", dome, 32, "x", 60), c))
    lamps = [round_lamp("dipped.L", "dipped", c, r)]
    # the position lamp on the wing, the indicator at its side
    P, N = on_line(w.S, [(.40, 1.02, 3)], (0, 0, -1), 0)
    pod = P[0]
    L += [revolve("WING LAMP", "chrome", [(0, -.05), (.022, -.045), (.034, -.01), (.034, .022)], 16, "x", 50).moved(t=pod + [0, 0, .045]), rbox("WING LAMP FOOT", "chrome", (.03, .02, .05), pod + [0, 0, .012], .004, 1),
          tagged(revolve("WING LAMP", "lens_white", [(.033, .022), (.026, .036), (.0, .042)], 16, "x", 50), "position.L", "face").moved(t=pod + [0, 0, .045])]
    lamps.append(round_lamp("position.L", "front_position", pod + [.04, 0, .045], .033))
    Q, M = side_line(w.S, [(.70, .98)])
    lens = tagged(dress(w.S, "INDICATOR", "lens_amber", Q[0] + M[0] * .022, M[0], (.13, .055, .045), .018), "turn_front.L", "face")
    L.append(lens)
    lamps.append(round_lamp("turn_front.L", "indicator", Q[0] + M[0] * .03 + [.05, 0, 0], .03, function="left"))
    # ---- the bumper: a stout painted channel, the driving lamps on it, the plate under them
    y = np.linspace(-1.17, 1.17, 19 if near else 7)
    P = np.stack([1.24 - .26 * np.abs(y / 1.17) ** 5, y, np.full(len(y), .50)], 1)
    sec = [(-.10, -.12), (-.012, -.13), (.0, -.12), (.0, -.045), (-.014, -.035), (-.014, .035), (.0, .045), (.0, .12), (-.012, .13), (-.10, .12), (-.10, .11), (-.02, .11), (-.02, -.11), (-.10, -.11)]
    t.out.append(bar("BUMPER", "plate_white", P, sec, [1.0, 0, 0], angle=30))
    for s in (1, -1):
        t.out.append(rbox("BUMPER ARM", "chassis", (.42, .08, .12), (.98, s * .425, .52), .01, 1))
    c2 = np.array([1.20, .56, .72])
    L += [turned(revolve("DRIVING LAMP", "chrome", [(0, -.075), (.04, -.07), (.070, -.035), (.080, .0), (.080, .012), (.072, .012)], 28, "x", 40), c2), rbox("DRIVING LAMP FOOT", "black", (.03, .03, .06), c2 + [-.03, 0, -.09], .004, 1)]
    L += bowl("DRIVING LAMP", "main.L", c2 + [.006, 0, 0], .072, .05, 1, False)
    lamps.append(round_lamp("main.L", "main", c2, .074))
    t.pair(L, lamps)
    t.out += number_plate(np.array([1.243, 0, .50]), np.array([1.0, 0, 0]))
    # ---- on the cab
    t.visor(2.285, .84, "body", reach=.12, drop=.085, sag=.03, feet=(.30, .76), off=.03)
    t.wipers(1.752, (.50, -.10), .42, .045)
    t.handle(-1.13, 1.50, "chrome", .15)
    t.rail(-1.385, 1.20, 1.85, "chrome", .011)
    at = np.array([-.10, 1.26, 1.93])
    t.mirrors(at, [(.30, .17, .05, 0)], "chrome", arms=((.19, -.2), (-.22, -.2)), r=.009, root=-.22)
    t.marker(-1.45, .95)
    t.roof_marker(-.56, .80)
    t.horns(-.85, (.0,), .50)
    if sp["extra"] == "beacons":
        t.beacons(-1.1, .55)
    t.inside(.98, 1.58, -.44, seats=(-1.14, .48), wheel=-.70, bow=.10, low=1.9)
    # the steps: a board under the door on two irons
    for s in (1, -1):
        for z, yy in ((.46, 1.00), (.72, .95)):
            t.out.append(rbox("STEP", "alu", (.62, .26, .03), (-1.03, s * yy, z), .006, 1))
        for x in (-1.32, -.74):
            t.out.append(rbox("STEP IRON", "chassis", (.05, .03, .42), (x, s * .83, .64), .004, 1))
    # ---- the chassis
    t.front_axle("old", 1.0)
    t.frame(END, .985, front=.92, members=(-1.0, -2.0, -2.9), deep=.24)
    t.axle(RX, wheel="old", bags=False, guard="steel", prop=-.6)
    t.tank(1, -2.22, .95, "round", .66, .29, y=.84)
    t.box("BATTERY BOX", "chassis", -1, -2.00, .56, .70, h=.40, ribs=0)
    t.catwalk(-2.25, .80, 1.3)
    t.hoses(-1.74, 1.50, -2.35)
    t.fifth(RX + .50)
    t.air_tanks(-2.7, -2.0)
    t.flap(END + .22, h=.34)
    t.tail(.72, "round")
    return t.done(boxes=[((3.6, .95, .28), (-2.65, 0, .86)), ((.95, 2.2, .55), (-2.1, 0, .68)), ((1.0, 2.4, .05), (RX, 0, 1.08))],
                  logo=[(s, -.85, 1.27, .55, .20, None) for s in (1, -1)], skin=Both([t.S, h.S, w.S, ww.S]))


def turned(p, c):
    """A turned shape whose profile runs from the back to the front, both its sides seen from in front."""
    return facing(p, 1).moved(t=c)


def front_of(w, y, z):
    P, _N = on_line(w.S, [(3, y, z)], (-1, 0, 0), 0)
    return P[0]


def size(sp):
    return Size(END - .08, 1.25, 2.44, 2.72)


DESIGN = Design("truck_old_bonnet", "Old, with a short bonnet", "truck", size, make, colour="RAL 5024", only={"body": ("tractor",), "cab": ("day",)},
                waist=lambda sp: 1.22, couplings=lambda sp: {"fifth_wheel": (RX + .50, 0.0, 1.16)})
