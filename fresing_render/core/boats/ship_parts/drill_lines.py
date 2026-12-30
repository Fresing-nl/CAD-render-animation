"""The lines of a drilling platform (task 0890c round 3), wheel by wheel: the drill line from its winch over seven wheels in the crown and under six in the block to its anchor on the floor; what hangs
on it down to the pipe in the turn table; and the wires that hold the great pipe to the sea bed, each over a wheel that swivels to a ram on deck that keeps it tight while the ship heaves.

The tower at (0, 0), the drill floor at ``p.z``; every wheel's axle lies along y (``core/boats/reeve.py``).
"""
import math

import numpy as np

from ...vehicles import kit
from .. import plain as PL, reeve as RV
from ..reeve import W

E = np.array
ROPE, PITCH, UP, LOW = .022, .36, .80, .62                             # the drill line, its lanes, the wheels of the crown and of the block
ABOVE = .95                                                            # the crown's axle over its deck
BLOCK = 1.9                                                            # the block's axle over its zero
LANES_UP, LANES_LOW = [PITCH * (3 - i) for i in range(7)], [PITCH * (2.5 - i) for i in range(6)]
OPEN = (-1.10, 1.10, -1.28, 1.28)                                      # the opening in the crown's deck
WIRE, TURN = .0255, .62                                                # the riser's wires and their wheels


def works(p) -> tuple:
    """(x of the winch, radius of the rope on it, x of the dead line's anchor)"""
    return -p.legs + 1.2, .65, p.legs - .95


def crown(p, parts, top, zt, c) -> None:
    """The head of the tower: a deck round the opening the lines go through, two girders, seven wheels on one axle."""
    x0, x1, y0, y1 = OPEN
    for q in ((-c, x0, -c, c), (x1, c, -c, c), (x0, x1, -c, y0), (x0, x1, y1, c)):
        parts.append(PL.slab("CROWN DECK", "gear", *q, zt + .12, zt + .19, 0))
    parts += [PL.slab("CROWN DECK EDGE", "yellow", *q, zt + .05, zt + .30, 0) for q in ((-c - .04, c + .04, -c - .04, -c), (-c - .04, c + .04, c, c + .04), (-c - .04, -c, -c, c), (c, c + .04, -c, c))]
    parts += [PL.slab("CROWN DECK EDGE", "yellow", *q, zt + .19, zt + .31, 0) for q in ((x0 - .04, x0, y0, y1), (x1, x1 + .04, y0, y1))]
    for y in (y0 - .16, y1):
        parts += [PL.slab("CROWN GIRDER", top, -1.98, 1.98, y, y + .16, zt - .50, zt + .12, 0), PL.slab("CROWN CHEEK", top, -.62, .62, y, y + .16, zt + .12, zt + ABOVE + .32, .02)]
    for y in LANES_UP:
        parts += RV.wheel("CROWN SHEAVE", W((0, zt + ABOVE), UP, 1, y), .085, ROPE, "body")
    if not PL.plain():
        parts.append(PL.cyl("CROWN AXLE", "winch", (0, y0 - .22, zt + ABOVE), (0, y1 + .22, zt + ABOVE), .15, 16))
        parts += [PL.tube("CROWN GUARD", "yellow", [(s * .5, y0 - .08, zt + ABOVE + .30), (s * .42, y0 - .08, zt + ABOVE + .98), (s * .42, y1 + .08, zt + ABOVE + .98), (s * .5, y1 + .08, zt + ABOVE + .30)], .035, 6) for s in (-1, 1)]      # bars that keep the lines in their wheels


def hoist(p, parts, zt, zb, run) -> None:
    """The drill line from winch to anchor, the block, the drive under it on its rails, the pipe through the turn table (``run``) or only its short end."""
    z0, (xw, rw, xa) = p.z, works(p)
    far, plain = PL.plain(), 5 if PL.plain() else 0
    C, T, D = W((0, zt + ABOVE), UP, 1), W((0, zb + BLOCK), LOW, 1), W((xw, z0 + 1.15), rw + ROPE, 1, 1.12)
    # the fast line: off the winch at its back, up behind the racks
    first = W(C.c, UP, 1, LANES_UP[0])
    n, a, b = RV.tangent(D, first)
    down, e, _f = RV.tangent(C, T)
    parts.append(RV.leg("DRILL LINE", a, D.y, b, first.y, ROPE, "body"))
    turn = RV.bend(n, down, 1)
    # to and fro; the last way up ends on the seventh wheel, not in a socket
    parts += [q for q in RV.purchase("DRILL LINE", C, T, LANES_UP, LANES_LOW, ROPE, ("body",) * 3, turn, plain) if q.name == "DRILL LINE"]
    last = W(C.c, UP, 1, LANES_UP[6])
    A = W((xa, z0 + 1.05), .50 + ROPE, -1, -1.52)
    up, _g, _h = RV.tangent(T, C)
    m, a, b = RV.tangent(last, A)
    parts += RV.lay("DRILL LINE", last, up, RV.bend(up, m, 1), ROPE, "body") + [RV.leg("DRILL LINE", a, last.y, b, A.y, ROPE, "body")]
    # the winch: rope between two flanges, its bed, brake and motor; the guide on it
    parts += RV.coil("DRAW WORKS ROPE", xw, D.c[1], .45, 1.80, rw, ROPE, "body")
    parts += [PL.cyl("DRAW WORKS", "winch", (xw, y - .06, D.c[1]), (xw, y + .06, D.c[1]), 1.0, 14 if far else 30) for y in (.39, 1.86)]
    parts += [PL.slab("DRAW WORKS BED", "winch", xw - 1.0, xw + .95, .05, 3.35, z0, z0 + .14, .02), PL.rbox("DRAW WORKS MOTOR", "winch", (1.55, 1.15, 1.45), (xw - .1, 2.68, z0 + .86), .06, 1)]
    parts += [PL.slab("DRAW WORKS STAND", "winch", xw - .55, xw + .55, y - .07, y + .07, z0 + .14, z0 + 1.25, .02) for y in (.24, 2.02)]
    if not far:
        parts += [PL.cyl("DRAW WORKS AXLE", "steel", (xw, .10, D.c[1]), (xw, 2.12, D.c[1]), .13, 14), PL.rbox("DRAW WORKS BRAKE", "red", (.34, .20, .62), (xw + .92, .39, z0 + .75), .03, 1), PL.slab("DRAW WORKS BRAKE", "winch", xw + .76, xw + .94, .28, .50, z0 + .14, z0 + .5, 0)]
        parts += [PL.tube("DRAW WORKS GUARD", "yellow", [(xw + .85, y, z0 + .14), (xw + .85, y, z0 + 1.9), (xw - .10, y, z0 + 2.35)], .04, 6) for y in (.10, 2.12)] + [PL.tube("DRAW WORKS GUARD", "yellow", [(xw + dx, .10, z0 + z), (xw + dx, 2.12, z0 + z)], .04, 6) for dx, z in ((.85, 1.9), (.37, 2.13), (-.10, 2.35))]
    # the dead line's anchor: a wheel on two feet, three turns, a clamp; its tail to the reel that holds the spare
    x, z = A.c
    parts += [PL.cyl("LINE ANCHOR", "red", (x, A.y - .13, z), (x, A.y - .09, z), .60, 14 if far else 26), PL.cyl("LINE ANCHOR", "red", (x, A.y + .09, z), (x, A.y + .13, z), .60, 14 if far else 26), PL.slab("LINE ANCHOR FOOT", "red", x - .45, x + .45, A.y - .20, A.y - .13, z0, z + .2, .01), PL.slab("LINE ANCHOR FOOT", "red", x - .45, x + .45, A.y + .13, A.y + .20, z0, z + .2, .01)]
    if not far:
        parts += [PL.cyl("LINE ANCHOR ROPE", "wire", (x, A.y - .09, z), (x, A.y + .09, z), .50, 28), PL.cyl("LINE ANCHOR AXLE", "steel", (x, A.y - .26, z), (x, A.y + .26, z), .10, 12), PL.slab("LINE ANCHOR FOOT", "red", x - .6, x + .6, A.y - .28, A.y + .28, z0, z0 + .05, 0)]
        parts += RV.lay("DRILL LINE", A, m, 40, ROPE, "body")
    # the block: cheeks, a skirt before and behind the wheels, the lines between open above
    zw, cheek = zb + BLOCK, LANES_LOW[0] + .15
    for y in LANES_LOW if not far else ():
        parts += RV.wheel("TRAVELLING BLOCK SHEAVE", W((0, zw), LOW, 1, y), .085, ROPE, "body", "steel")
    parts += [PL.slab("TRAVELLING BLOCK", "orange", -.74, .74, *sorted((s * cheek, s * (cheek + .12))), zw - 1.0, zw + .62, .06) for s in (-1, 1)]
    parts += [PL.slab("TRAVELLING BLOCK", "orange", *sorted((s * .70, s * .76)), -cheek, cheek, zw - .95, zw + .10, 0) for s in (-1, 1)] + [PL.slab("TRAVELLING BLOCK", "orange", -.70, .70, -cheek, cheek, zw - 1.0, zw - .74, 0)]
    if not far:
        parts += [PL.slab("TRAVELLING BLOCK", "yellow", *sorted((s * .75, s * .765)), y - .13, y + .13, zw - .85, zw - .05, 0) for s in (-1, 1) for y in (-.72, -.24, .24, .72)]
        parts += [PL.cyl("TRAVELLING BLOCK AXLE", "winch", (0, -cheek - .2, zw), (0, cheek + .2, zw), .15, 16), PL.tube("TRAVELLING BLOCK GUARD", "orange", [(0, -cheek - .05, zw + .60), (0, -cheek - .05, zw + .78), (0, cheek + .05, zw + .78), (0, cheek + .05, zw + .60)], .04, 6)]
    # two links down to the drive, the drive on its carriage, its short end with the arms that take the pipe
    parts += [PL.tube("DRIVE LINK", "steel", [(0, s * .52, zw - .86), (0, s * .52, zb - .45)], .07, 6 if far else 10) for s in (-1, 1)]
    parts += [PL.rbox("TOP DRIVE", "hull", (1.3, 1.5, 3.1), (0, 0, zb - 2.0), .08, 1), PL.rbox("TOP DRIVE", "yellow", (1.1, 2.2, .8), (0, 0, zb - 1.1), .05, 1), PL.cyl("TOP DRIVE", "steel", (0, 0, zb - 4.3), (0, 0, zb - 3.5), .24, 8 if far else 16)]
    if not far:
        parts += [PL.cyl("TOP DRIVE MOTOR", "gear", (.05, s * .42, zb - .72), (.05, s * .42, zb - .20), .30, 18) for s in (-1, 1)] + [PL.rbox("TOP DRIVE GEAR", "gear", (1.5, 1.6, .5), (0, 0, zb - 3.2), .05, 1)]
        parts += [PL.tube("PIPE LINK", "steel", [(0, s * .30, zb - 3.75), (.05, s * .34, zb - 5.2), (.05, s * .22, zb - 6.0)], .045, 7) for s in (-1, 1)] + [PL.tube("PIPE LINK", "steel", [(0, s * .20, zb - 3.75), (0, s * .32, zb - 3.75)], .09, 8) for s in (-1, 1)]
        parts.append(kit.revolve("ELEVATOR", "yellow", [(.10, -.16), (.30, -.16), (.30, .16), (.10, .16)], 30, "z", 20, "body", closed=True).moved(t=(0, 0, zb - 6.05), node="body"))
    parts += [PL.slab("DRIVE CARRIAGE", "gear", -1.24, -.62, *sorted((s * .34, s * .76)), zb - 2.9 + e, zb - 2.5 + e, .02) for s in (-1, 1) for e in (0, 1.7)]
    if not far:                                                        # on both rails, above and below, a roller before and one behind it, on a plate outside
        for s in (-1, 1):
            for e in (0, 1.7):
                parts += [PL.cyl("DRIVE GUIDE ROLLER", "rubber", (x, s * .49, zb - 2.7 + e), (x, s * .62, zb - 2.7 + e), .13, 14) for x in (-1.755, -1.245)] + [PL.cyl("DRIVE GUIDE PIN", "steel", (x, s * .47, zb - 2.7 + e), (x, s * .73, zb - 2.7 + e), .045, 8) for x in (-1.755, -1.245)]
                parts.append(PL.slab("DRIVE GUIDE PLATE", "yellow", -1.86, -1.13, *sorted((s * .66, s * .70)), zb - 2.84 + e, zb - 2.56 + e, 0))
            parts.append(PL.cyl("DRIVE STOP", "rubber", (-1.5, s * .55, z0 + 2.2), (-1.5, s * .55, z0 + 2.6), .19, 14))
    parts += [PL.tube("DRIVE RAIL", "steel", [(-1.5, y, z0), (-1.5, y, zt - .12)], .12, 6 if far else 8) for y in (-.55, .55)]
    if not far:
        parts += [PL.slab("DRIVE RAIL STAY", "steel", -1.56, -1.44, -.46, .46, z, z + .16, 0) for z in np.arange(z0 + 5, zt - 1, 6.5)]
    # the pipe
    end = z0 - 1.0 if run else zb - 8.2
    parts.append(PL.cyl("DRILL PIPE", "steel", (0, 0, end), (0, 0, zb - 4.25), .085, 6 if far else 12))
    if not far:
        parts += [kit.revolve("DRILL PIPE JOINT", "steel", [(0, -.42), (.085, -.42), (.125, -.32), (.125, .32), (.085, .42), (0, .42)], 20, "z", 14, "body", closed=False).moved(t=(0, 0, z), node="body") for z in np.arange(end + 2.2, zb - 6.4, 9.3)]


def table(p, parts, run) -> None:
    """The turn table round its opening: the pipe goes through it, held by three wedges when it does not hang on the block."""
    z = p.z
    P = [(.36, -.34), (.50, -.34), (.50, .001), (1.05, .001), (1.05, .12), (.56, .12), (.52, .20), (.36, .20)]
    parts.append(kit.revolve("TURN TABLE", "gear", P, 18 if PL.plain() else 36, "z", 25, "body", closed=True).moved(t=(0, 0, z), node="body"))
    if not run:
        parts.append(PL.cyl("TABLE COVER", "yellow", (0, 0, z + .20), (0, 0, z + .24), .50, 20))
        return
    if PL.plain():
        return
    for a in (90, 210, 330):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        parts.append(PL.slab("PIPE WEDGE", "steel", -.12, .12, .09, .34, 0, .26, .03).moved(E([[s, c, 0], [-c, s, 0], [0, 0, 1.0]]), (0, 0, z)))
        parts.append(PL.tube("PIPE WEDGE HANDLE", "yellow", [(c * .25 - s * .08, s * .25 + c * .08, z + .24), (c * .33 - s * .08, s * .33 + c * .08, z + .74), (c * .33 + s * .08, s * .33 - c * .08, z + .74), (c * .25 + s * .08, s * .25 - c * .08, z + .24)], .018, 5))


def holders(p) -> list:
    """Where the rams stand that hold the riser: [(x, side)], in opposed pairs."""
    return [(s * x, s) for s in (-1, 1) for x in np.linspace(-.9, p.f - 3.2, 4)]


def riser(p, v, parts) -> None:
    """The great pipe down to the sea bed: its sliding joint, the ring round it, eight wires up over wheels that swivel, down round the packs of eight rams, into their anchors."""
    z, far = p.z, PL.plain()
    low = -v.tall - 14.0
    h = min(0.0, z - 9.0)                                               # a low floor: all of it lower
    zr = 4.10 + h
    parts.append(PL.cyl("RISER", "steel", (0, 0, low), (0, 0, 1.6 + h), .27, 16))
    for a in np.arange(-15.0 - v.tall % 1, low + 1, -14.0):             # its joints, wrapped to float
        parts.append(PL.cyl("RISER FLOAT", "orange", (0, 0, max(low, a - 12.6)), (0, 0, a), .56, 20))
        parts += [PL.cyl("RISER FLOAT BAND", "gear", (0, 0, a - q - .1), (0, 0, a - q), .60, 20) for q in (.5, 6.3, 12.0) if a - q - .1 > low and not far]
    parts += [PL.cyl("RISER BARREL", "white", (0, 0, 1.2 + h), (0, 0, 4.7 + h), .50, 14 if far else 24), PL.cyl("RISER BARREL", "gear", (0, 0, 4.7 + h), (0, 0, 4.95 + h), .62, 14 if far else 24), PL.cyl("RISER INNER PIPE", "steel", (0, 0, 4.9 + h), (0, 0, z - 2.3), .30, 12 if far else 20), PL.cyl("DIVERTER", "gear", (0, 0, z - 2.4), (0, 0, z - .36), .8, 14 if far else 24)]
    parts.append(PL.cyl("RISER RING", "yellow", (0, 0, zr - .16), (0, 0, zr + .16), .84, 16 if far else 32))
    side = min(6.0, p.f - 2.0)
    lo, hi, zi = .98, min(z - 3.0, 6.4), z - 2.15                       # the rams' lower and upper wheels, the wheel that swivels
    for x, s in holders(p):
        i = E([x, s * (side - 2 * TURN)])                               # the swivelling wheel's middle, over the drop
        drop = E([x, s * (side - TURN)])
        a = math.atan2(i[1], i[0])
        ear = E([math.cos(a), math.sin(a)]) * .98
        # up from its ear on the ring, over the wheel, down: a plane of its own through ear and drop
        d = drop - ear
        L = float(np.linalg.norm(d))
        d = d / L
        R = E([[d[0], -d[1], 0], [d[1], d[0], 0], [0, 0, 1.0]])
        O, I = W((0, zr + .16), 0.0, 1), W((L - TURN, zi), TURN, 1)
        n, q0, q1 = RV.tangent(O, I)
        own = [RV.leg("RISER WIRE", q0, 0, q1, 0, WIRE, "body")] + RV.lay("RISER WIRE", I, n, RV.bend(n, E([1.0, 0]), 1), WIRE, "body") + [RV.leg("RISER WIRE", (L, zi), 0, (L, lo), 0, WIRE, "body")]
        own += RV.wheel("RISER WHEEL", I, .10, WIRE, "body")
        if not far:
            own += [PL.slab("RISER WHEEL FORK", "yellow", I.c[0] - .13, I.c[0] + .13, *sorted((e * .14, e * .18)), zi - .16, zi + TURN + .22, .01) for e in (-1, 1)] + [PL.slab("RISER WHEEL FORK", "yellow", I.c[0] - .13, I.c[0] + .13, -.18, .18, zi + TURN + .20, zi + TURN + .28, .01)]
            own += [PL.slab("RISER RING EAR", "yellow", -.20, .10, e * .055 - .02, e * .055 + .02, zr - .14, zr + .22, 0) for e in (-1, 1)]
        own.append(PL.cyl("RISER WHEEL PIN", "winch", (I.c[0], 0, zi + TURN + .26), (I.c[0], 0, z - .34), .11, 8 if far else 12))
        parts += [q.moved(R, (*ear, 0)) for q in own]
        # the ram: wheels at its foot and on its rod; the wire goes to and fro twice and ends at the foot
        M = E([[0, -s, 0], [s, 0, 0], [0, 0, 1.0]])                      # local x = outward, local y = along the deck
        Y = [0.0, .24, .48]
        A, B = W((0, lo), TURN, -1), W((0, hi), TURN, -1)
        unit = [q for q in RV.purchase("RISER WIRE", A, B, Y, Y[:2], WIRE, ("body",) * 3, 180.0)]
        for w, m in ((A, .10), (B, .10)):
            unit += [q for y in Y[:2] for q in RV.wheel("RISER WHEEL", W(w.c, w.r, w.s, y), m, WIRE, "body")]
        unit += [PL.slab("RISER RAM FOOT", "hull", -.45, .45, y - .03, y + .03, 0, lo + TURN + .26, .02) for y in (-.16, .38)] + [PL.slab("RISER RAM FOOT", "hull", -.45, .45, -.19, .41, lo + TURN + .20, lo + TURN + .30, 0)]
        mid = lo + TURN + .30 + .55 * (hi - lo - 2 * TURN - .5)
        unit += [PL.cyl("RISER RAM", "hull", (0, .12, lo + TURN + .30), (0, .12, mid), .21, 10 if far else 18), PL.cyl("RISER RAM ROD", "steel", (0, .12, mid), (0, .12, hi - TURN - .18), .13, 8 if far else 14)]
        if not far:
            unit += [PL.slab("RISER RAM HEAD", "yellow", -.20, .20, y - .03, y + .03, hi - TURN - .20, hi + .20, .01) for y in (-.16, .38)] + [PL.slab("RISER RAM HEAD", "yellow", -.20, .20, -.19, .41, hi - TURN - .26, hi - TURN - .16, 0), PL.slab("RISER RAM BASE", "hull", -.85, .75, -.32, .72, 0, .06, 0)]
            unit += [PL.cyl("RISER RAM NECK", "gear", (0, .12, mid - .12), (0, .12, mid + .05), .26, 18), PL.slab("RISER WIRE FOOT", "hull", -TURN - .16, -TURN + .16, .40, .60, .06, .58, 0)]
            unit += [PL.cyl("GAS BOTTLE", "white", (.30, .98, .10), (.30, .98, 3.6), .20, 14), PL.cyl("GAS BOTTLE", "gear", (.30, .98, 3.6), (.30, .98, 3.75), .09, 10), PL.slab("GAS BOTTLE FOOT", "hull", .05, .55, .74, 1.22, 0, .10, 0), PL.slab("GAS BOTTLE BAND", "hull", .06, .54, .36, 1.20, 2.05, 2.13, 0),
                     PL.tube("GAS PIPE", "gear", [(.30, .98, 3.70), (.30, .98, 4.0), (.10, .30, 4.0), (.10, .20, mid - .25)], .03, 6)]
        parts += [q.moved(M, (x, s * side, 0)) for q in unit]
    # two small lines beside it, out to the floor on the free quarters
    for s in (-1, 1):
        c = .47
        parts += [PL.tube("KILL LINE", "red", [(-s * c, s * c, low), (-s * c, s * c, h)], .07, 5 if far else 8), PL.tube("KILL LINE", "red", [(-s * c, s * c, h - .02), (-s * .56, s * .56, .9 + h), (-s * 1.1, s * .95, 2.3 + h), (-s * 2.1, s * 1.5, 4.0 + h), (-s * 3.2, s * 2.0, z - 3.2), (-s * 3.4, s * 2.05, z - 1.7), (-s * 3.4, s * 2.05, z - .34)], .07, 5 if far else 8, spline=0 if far else 3)]
