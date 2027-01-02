"""Rear tipper equipment on the shared three-way bed. Coordinates here measure aft from the headboard, in metres."""
from __future__ import annotations

import math

import numpy as np

from ..bodies._open import tipped
from ..kit import Door

STROKE = 1.468
DIAMETERS = (.105, .090, .075, .060, .045)
ANGLE = 48.


def centres(length, share):
    """Trunnion on the subframe and thrust eye carried by the bridge."""
    axis = (length - .35, .24)
    crown = (max(.46, axis[0] - 1.88), .228)
    heel = (crown[0] + .105, -.245)
    return heel, crown, tipped(crown, axis, ANGLE * share)


def press(s, share):
    heel, crown, eye = centres(s.L, share)
    span, shut = math.dist(heel, eye), math.dist(heel, crown)
    if span - shut > STROKE + 1e-6:
        raise ValueError("Tipper hoist beyond its stroke")
    u = (np.array(eye) - heel) / span

    def along(q):
        d, z = np.array(heel) + q * u
        return float(d), 0., float(z)

    def sleeve(name, mat, a, b, r):
        s.tube(name, mat, [along(a), along(b)], r, 24)

    for (d, z), node, r in ((heel, "body", .022), (crown, "tip", .013)):
        low, high = (z - .039, .107) if node == "body" else (z - .029, .297)
        y = .095 if node == "body" else .042
        s.box("HOIST FORK", "chassis", (d - .052, d + .052), (y, y + .014), (low, high), .008, node=node, both=True)
        # Leave the barrel a clear throat between the frame cheeks.
        on_frame = node == "body"
        s.box("HOIST CROSSMEMBER", "chassis", (d - .055, d + .055), (.095 if on_frame else -.395, .395),
              (high - .04, high), .004, node=node, both=on_frame)
        if on_frame:
            s.box("FORK TIE", "chassis", (d - .205, d - .165), (-.395, .395), (.014, .094), .004)
        s.pin("HOIST PIN", d, (-y - .026, y + .026), z, r, node=node)
        s.pin("HOIST BUSH", d, (-y + .002, y - .002), z, r + .016, "chassis", node)
        s.pin("HOIST CIRCLIP", d, (y + .015, y + .019), z, r + .006, node=node, both=True)
    sleeve("HOIST BARREL", "chassis", .012, .350, .066)
    for q in (.028, .322):
        sleeve("HOIST BAND", "steel", q, q + .024, .071)
    for i, diameter in enumerate(DIAMETERS):
        end = .35 + (i + 1) * (shut - .35 - .025) / 5 + min((i + 1) * STROKE / 5, span - shut)
        sleeve("HOIST STAGE", "steel", end - .331, end, diameter / 2)
        sleeve("WIPER SEAL", "rubber", end - .011, end, diameter / 2 + .003)
    sleeve("ROD EYE", "steel", span - .032, span, .022)
    # 7.5 litre reservoir, reversible motor, solenoid block, pressure hose on the fixed side of the trunnion.
    d = heel[0]
    s.box("PACK CRADLE", "chassis", (d - .38, d + .045), (.43, .69), (-.211, -.193))
    s.box("OIL TANK", "black", (d - .37, d - .145), (.45, .66), (-.193, -.034), .012)
    s.tube("FILLER CAP", "rubber", [(d - .29, .59, -.034), (d - .29, .59, -.009)], .033, 14)
    s.tube("PUMP MOTOR", "steel", [(d - .145, .54, -.108), (d + .034, .54, -.108)], .059, 18)
    s.box("VALVE BLOCK", "alu", (d - .107, d - .018), (.452, .52), (-.09, -.016))
    a, _, b = along(.072)
    route = [(d - .058, .456, -.056), (d - .058, .319, -.056), (d - .058, .21, -.056), (d - .094, .161, -.101),
             (d - .12, .133, -.168), (a - .081, .097, b), (a, .065, b)]
    s.tube("PRESSURE HOSE", "rubber", route, .009, 10)
    s.tube("HOSE UNION", "steel", [(a, .05, b), (a, .091, b)], .014, 6)
    for y in (.212, .355, .451):
        s.tube("PIPE CLIP", "steel", [(d - .058, y, -.056), (d - .058, y + .012, -.056)], .012, 10)
    for q in (-.009, .009):
        s.tube("PUMP LEAD", "black", [(d + .02, .54 + q, -.105), (d, .491 + q, -.175), (d - .06, .48 + q, -.211),
               (d - .17, .308 + q, -.215), (.15, .311 + q, -.155), (.05, .352 + q, -.1)], .006, 8)
    for a in (.27, .61, .94):
        if a < d - .18:
            s.box("LOOM CLIP", "rubber", (a, a + .012), (.285, .331), (-.178, -.139), .003)
    s.box("FUSED SUPPLY", "black", (.01, .115), (.32, .45), (-.141, -.037))


def guard(s):
    v = s.v
    d = v.wheelbase + v.rear + v.length
    z = v.axle_z - v.frame_z
    radius = v.tyre_r + .102

    def arc(r):
        return [(d + r * math.sin(t), z + r * math.cos(t)) for t in np.linspace(-1.43, 1.43, 29)]
    for y, t in (((.644, 1.025), .009), ((1.014, 1.026), .033), ((.64, .65), .033)):
        s.side_plate("REAR MUDGUARD", "black", arc(radius) + arc(radius + t)[::-1], y)
    for sign in (-1, 1):
        a = d + sign * .34
        s.pin("GUARD STAY", a, (.414, 1.005), z + .348, .014, "galv", both=True)
        s.box("GUARD CLAMP", "galv", (a - .023, a + .023), (.91, .973), (z + .307, z + .369), both=True)
    s.box("MUD FLAP", "rubber", (d + radius, d + radius + .008), (.665, 1.024), (.135 - v.frame_z, z + .08), 0, both=True)
    s.box("FLAP RETAINER", "steel", (d + radius + .008, d + radius + .013), (.672, 1.012), (z + .024, z + .05), .001, both=True)
    for a in np.linspace(.70, .985, 4):
        s.bolts([(d + radius + .014, a, z + .037)], "-x", .007)


def fittings(s, w, floor):
    """Headboard with a screened opening, three pairs of rings and positive retention at the rear pivots."""
    y = w / 2
    for a in (.28, s.L / 2, s.L - .28):
        s.box("TIE POCKET", "dark", (a - .075, a + .075), (y - .158, y - .06), (floor - .019, floor + .001), .007, both=True, node="tip")
        s.pin("TIE ANCHOR", a - .04, (y - .154, y - .064), floor + .003, .008, node="tip", both=True)
        s.tube("LASHING RING", "steel", [(a - .04, y - .14, floor + .005), (a + .03, y - .14, floor + .005),
               (a + .053, y - .11, floor + .005), (a + .03, y - .08, floor + .005), (a - .04, y - .08, floor + .005)], .006, both=True, node="tip")
    s.box("FRONT SHIELD", "body", (.054, .068), (-y + .045, y - .045), (floor, floor + .60), .004, node="tip")
    for q in np.arange(-y + .16, y - .08, .206):
        s.box("PRESSED FLUTE", "body", (.068, .081), (q - .044, q + .044), (floor + .04, floor + .55), .006, node="tip")
    for q in np.linspace(-y + .09, y - .09, 28):
        s.box("RACK BAR", "body", (.049, .064), (q - .007, q + .007), (floor + .60, floor + 1.18), .003, node="tip")
    for q in (.60, .87, 1.16):
        s.box("RACK RAIL", "body", (.026, .071), (-y + .04, y - .04), (floor + q, floor + q + .035), .006, node="tip")
    s.box("LADDER REST", "rubber", (.025, .074), (-y + .09, y - .09), (floor + 1.195, floor + 1.208), .004, node="tip")
    s.box("RACK POST", "body", (.023, .10), (y - .08, y - .015), (floor, floor + 1.26), .009, both=True, node="tip")
    s.side_plate("RACK BRACE", "body", [(.10, floor), (.32, floor), (.10, floor + .40)], (y - .10, y - .089), node="tip")


def leaf(s, since, side, y, z):
    s.m.parts[since:] = [p for p in s.m.parts[since:] if not p.name.startswith("DROP HINGE")]
    node = "board_l" if side == 1 else "board_r"
    for p in s.m.parts[since:]:
        p.node = node
    s.m.doors[node] = Door((0., side * y, z), "x", -side * 106., "tip")
    for d in np.linspace(.29, s.L - .28, 4):
        for a, b, r, which in ((-.106, .106, .009, "tip"), (-.09, -.054, .015, "tip"), (-.05, .05, .017, node), (.054, .09, .015, "tip")):
            s.tube("BOARD HINGE", "steel", [(d + a, side * y, z), (d + b, side * y, z)], r, 12, node=which)
        s.box("HINGE LEAF", "galv", (d - .045, d + .045), (side * (y - .008), side * y), (z, z + .064), .003, node=node)


def tail(s, since, w, floor, top):
    y = w / 2 - .10
    for p in s.m.parts[since:]:
        if p.name not in ("TAILGATE PIN", "TAILGATE HOOK"):
            p.node = "gate"
    s.m.doors["gate"] = Door((s.x(s.L - .07), 0., top + .095), "y", -95., "tip")
    for q in range(6):
        a = -.84 + .28 * q
        s.box("REAR CHEVRON", "lens_red" if q % 2 else "reflector", (s.L + .056, s.L + .059), (a, a + .27), (top - .01, top + .04), .001, node="gate")
    for a in (s.L - .352, .35):
        s.bolts([(a, y + .086, floor - .045)], node="tip")


def support(s, share):
    """Prop clipped down on the left rail until the raised bridge can receive it."""
    d, z = s.L - 1.52, .163
    pivot = (s.L - .35, .24)
    shoe = (d - .055, .258)
    high = tipped(shoe, pivot, ANGLE)
    stop = math.degrees(math.atan2(high[1] - z, d - high[0]))
    length = math.dist((d, z), high)
    s.pin("PROP PIN", d, (-.525, -.421), z, .014)
    s.box("PROP FORK", "chassis", (d - .04, d + .04), (-.457, -.396), (.058, .187), .005)
    s.box("PROP RECEIVER", "steel", (shoe[0] - .044, shoe[0] + .044), (-.515, -.435), (.25, .293), .005, node="tip")
    s.box("SERVICE PROP", "yellow_hose", (d - length, d), (-.497, -.46), (z - .023, z + .023), node="stay")
    s.m.doors["stay"] = Door((s.x(d), 0., z), "y", stop)
    s.box("PROP CLIP", "steel", (d - length + .05, d - length + .095), (-.502, -.425), (.11, .143), .002)
    s.box("LIMIT SWITCH", "black", (.195, .273), (.311, .375), (.096, .175))
    s.pin("SWITCH ROLLER", .234, (.341, .369), .187, .015)
    s.tube("SWITCH CABLE", "rubber", [(.211, .337, .123), (.186, .34, .077), (.12, .34, .077), (.05, .34, -.055)], .005)
    return 1. if share == 1 and s.v.prop == "up" else 0.


def build(s, w, floor):
    v = s.v
    share = (100 if v.raise_by is None else v.raise_by) / 100 if v.pose == "rear" else 0.
    s.m.doors["tip"] = Door((s.x(s.L - .35), 0., .24), "y", ANGLE)
    press(s, share)
    fittings(s, w, floor)
    guard(s)
    return {"tip": share, "gate": (share * ANGLE / 95 if v.tail is None else v.tail / 100),
            "board_l": (v.drop_l or 0.) / 100, "board_r": (v.drop_r or 0.) / 100, "stay": support(s, share)}


def load(s, y, floor):
    from ..bodies import _loads
    v = s.v
    density = {"sand": 1600, "gravel": 1750, "soil": 1450}[v.cargo]
    mass = 1000 * min(1.16, v.load) if v.load else 1000
    a, b = .13, v.length - .08
    depth = mass / (density * (b - a) * (2 * y - .15))
    _loads.heap(s, a, b, y - .075, floor + .58 * depth, floor + 1.4 * depth, v.cargo, "tip", lumps=.10 * depth)


def pivots(s, half, floor):
    """Fixed rear clevises, bronze sleeves carried by the bridge and open front saddles."""
    x = s.L - .35
    y = half - .475
    for a in (.35, x):
        s.box("PIVOT BEAM", "chassis", (a - .055, a + .055), (-y - .076, y + .076), (.096, .172), .006)
    s.box("FRONT BUFFER", "rubber", (.29, .41), (y - .055, y + .055), (.172, floor - .10), .008, both=True)
    s.box("BRIDGE GUIDE", "galv", (.30, .40), (y + .064, y + .076), (.167, .296), .005, both=True)
    for a in (-.066, .052):
        s.box("PIVOT CHEEK", "chassis", (x - .046, x + .046), (y + a, y + a + .014), (.17, .277), .008, both=True)
    s.pin("PIVOT PIN", x, (y - .086, y + .091), .24, .017, both=True)
    s.pin("PIVOT SLEEVE", x, (y - .049, y + .049), .24, .033, "steel", "tip", both=True)
    s.pin("KEEPER HEAD", x, (y + .068, y + .084), .24, .025, both=True)
    s.tube("RETAINING CLIP", "steel", [(x, y - .076, z) for z in (.206, .275)], .004, both=True)
