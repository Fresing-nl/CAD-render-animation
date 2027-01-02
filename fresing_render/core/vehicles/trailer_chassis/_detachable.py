"""Hydraulic detachable neck and the well it carries. Positive d points aft.

Cylinder strokes and the folded ramp are measured from pin centres. The well
stands on its parking shoes before the safety bolts withdraw. Both tractor
circuits separate at dry-breaks, then the lifting shoe clears the bed trunnion.
"""
from __future__ import annotations

import math

from ..kit import Door


def cylinder(base, tip, barrel, rod):
    """Gland and inner end of the piston, in plan. A measured overlap at both locks."""
    length = math.dist(base, tip)
    along = lambda r: tuple(a + (b - a) * r / length for a, b in zip(base, tip))  # noqa: E731
    return along(barrel), along(length - rod)


def slave(k, degrees):
    """Equal length steering arms and parallel track rod. Dimensions in d, y."""
    a = math.radians(degrees)
    base = (-.090, -.310)
    end = (-.31 * math.cos(a), k + .31 * math.sin(a))
    return base, end, *cylinder(base, end, .675, .656)


def steering(s, v, k, z):
    base, end, gland, rod = slave(k, v.deflection)
    h = z - .110
    d, y = end
    for side in (-1, 1):
        a = side * k
        b = a + y - k
        s.tube("STEERING ARM", "castiron", [(0, a, h), (d, b, h)], .026, 12)
        s.tube("ROD END", "castiron", [(d, b, h - .026), (d, b, h + .026)], .035, 14)
        s.tube("CLEVIS PIN", "steel", [(d, b, h - .078), (d, b, h + .039)], .015, 12)
    s.tube("TRACK ROD", "steel", [(d, y - 2 * k, h), (d, y, h)], .021, 14)
    h -= .052
    s.box("RAM EYE", "castiron", (-.127, -.030), (-.34, -.28), (h - .032, z - .034), .006)
    s.tube("STEERING RAM", "black", [(*p, h) for p in (base, gland)], .040, 18)
    s.tube("STEERING RAM ROD", "chrome", [(*p, h) for p in (rod, end)], .018, 14)
    for sign, f in ((-1, .10), (1, .88)):
        u, t = (a + f * (b - a) for a, b in zip(base, gland))
        s.tube("OIL HOSE", "black", [(u, t, h + .035), (u - .058, t, h + .097), (-.35, sign * .15, z + .07),
               (-.41, sign * .16, .51), (-.44, sign * .16, .56)], .008, 9)


def phase(t, start, end):
    return min(1., max(0., (t - start) / (end - start)))


def travel(t, service=0.):
    return {"support": phase(t, 0, .10), "safety": phase(t, .10, .18), "disconnect": phase(t, .18, .24),
            "pickup": phase(t, .24, .38), "neck": phase(t, .38, .68), "loading": phase(t, .68, 1),
            "controls": service, "toolbox": service}


def _locker(s, side, p):
    name = "controls" if side < 0 else "toolbox"
    z, h = p + .04, p + (.525 if side < 0 else .445)
    y = side * 1.18
    s.m.doors[name] = Door((s.x(.35), y, h), "x", side * 104, on="neck")
    for d in (.35, 1.434):
        s.box("LOCKER END", "chassis", (d, d + .016), (side * .8, y), (z, h), .004, node="neck")
    for a in (z, h - .016):
        s.box("LOCKER RETURN", "chassis", (.366, 1.434), (side * .80, y), (a, a + .016), .003, node="neck")
    s.box("LOCKER BACK", "chassis", (.366, 1.434), (side * .80, side * .812), (z + .016, h - .016), .002, node="neck")
    s.box("LOCKER GASKET", "black", (.372, 1.428), (y, y + side * .006), (z + .022, h - .022), .003, node=name)
    s.box("BOX LID", "body", (.358, 1.442), (y + side * .006, y + side * .018), (z + .008, h - .008), .006, node=name)
    for d in (.49, 1.31):
        s.tube("LID PIN", "steel", [(d + a, y, h) for a in (-.075, .075)], .012, 12, node="neck")
        s.box("LID HINGE", "galv", (d - .042, d + .042), (y, y + side * .022), (h - .05, h), .003, node=name)
        s.box("BOX CATCH", "galv", (d - .023, d + .023), (y + side * .018, y + side * .035), (z + .04, z + .099), .003, node=name)
        s.tube("HINGE STOP", "black", [(d, y - side * .074, h - .020), (d, y, h)], .018, 10, node="neck")
    if side > 0:
        for i in range(3):
            s.box("CHOCK", "wood", (.48 + .31 * i, .75 + .31 * i), (.84, 1.12), (z + .016, z + .161), .007, node="neck")
        return
    s.box("OIL RESERVOIR", "steel", (.40, .72), (-1.10, -.834), (z + .016, h - .07), .018, node="neck")
    s.tube("FILLER", "black", [(.54, -.96, h - .07), (.54, -.96, h - .025)], .038, 14, node="neck")
    s.box("VALVE BANK", "castiron", (.78, 1.38), (-1.038, -.814), (z + .075, z + .28), .006, node="neck")
    s.tube("OIL FEED", "black", [(.72, -.95, z + .13), (.78, -.95, z + .13)], .014, 10, node="neck")
    for i in range(4):
        d = .87 + i * .12
        s.box("SPOOL BODY", "steel", (d - .052, d + .052), (-1.048, -1.036), (z + .082, z + .27), .004, node="neck")
        for h in (.11, .248):
            s.tube("VALVE STUD", "galv", [(d, -1.053, z + h), (d, -1.048, z + h)], .008, 6, node="neck")
        s.tube("LEVER BOOT", "black", [(d, -1.044, z + .184), (d, -1.067, z + .234)], .024, 10, node="neck")
        s.tube("SPOOL LEVER", "chrome", [(d, -1.03, z + .16), (d, -1.12, z + .34)], .009, 10, node="neck")
        s.tube("LEVER KNOB", "black", [(d, -1.12, z + .34), (d, -1.13, z + .36)], .022, 12, node="neck")
    for d in (.89, 1.19):
        s.tube("PRESSURE GAUGE", "steel", [(d, -.9, z + .357), (d, -.996, z + .357)], .054, 24, node="neck")
        s.tube("GAUGE FACE", "plate_white", [(d, -.996, z + .357), (d, -.999, z + .357)], .046, 22, node="neck")
        for i in range(25):
            a = math.radians(-135 + i * 11.25)
            s.tube("DIAL MARK", "lens_red" if i >= 21 else "black",
                   [(d + r * math.sin(a), -1., z + .357 + r * math.cos(a)) for r in (.032 if i % 4 == 0 else .037, .042)], .0011, 6, node="neck")
        s.tube("DIAL HUB", "black", [(d, -1.004, z + .357), (d, -.997, z + .357)], .005, 10, node="neck")
        s.tube("NEEDLE", "black", [(d, -1., z + .357), (d + .022, -1., z + .379)], .002, 6, node="neck")
        s.tube("GAUGE PIPE", "steel", [(d, -.95, z + .28), (d, -.95, z + .307)], .007, 8, node="neck")


def neck(v, s):
    n, p, deck = v.neck, v.pin + .025, v.floor
    s.m.doors["neck"] = Door((-n, 0, .6), "slide", (4., 0, 0))
    s.m.doors["pickup"] = Door((-n, 0, deck), "slide", (0, 0, .178), on="neck")
    s.m.doors["safety"] = Door((-n, 0, deck), "slide", (.17, 0, 0), on="neck")
    s.m.doors["disconnect"] = Door((-n, 0, deck), "slide", (.06, 0, 0), on="neck")
    for side in (-1, 1):
        _locker(s, side, p)
    # Guided crosshead, two barrels bolted to a bridge and a common lifting shoe.
    s.box("LIFT BRIDGE", s.frame, (n - .455, n - .16), (-.50, .50), (p + .035, p + .123), .009, node="neck")
    s.box("LIFT SHOE", s.frame, (n - .435, n - .117), (-.47, .47), (deck - .015, deck + .082), .012, node="pickup")
    s.tube("NECK CYLINDER", "chassis", [(n - .30, .30, p + .04), (n - .30, .30, deck + .39)], .085, 24, both=True, node="neck")
    s.tube("GLAND", "steel", [(n - .30, .30, deck + .39), (n - .30, .30, deck + .43)], .089, 24, both=True, node="neck")
    s.tube("LIFT PISTON", "chrome", [(n - .30, .30, deck + .08), (n - .30, .30, deck + .48)], .047, 18, both=True, node="pickup")
    s.tube("LIFT PIN", "steel", [(n - .30, .21, deck + .08), (n - .30, .39, deck + .08)], .031, 16, both=True, node="pickup")
    # Open underside, 100 mm wide throat around an 80 mm trunnion.
    u = n + .068
    z = deck + .108
    outline = [(n - .23, z - .095), (u - .05, z - .095), (u - .05, z + .042), (u + .05, z + .042),
               (u + .05, z - .078), (u + .11, z - .078), (u + .11, z + .112), (n - .23, z + .112)]
    s.side_plate("NECK HOOK", "steel", outline, (.36, .404), node="pickup", bevel=.003)
    s.tube("SAFETY BOLT", "steel", [(n - .24, .382, z - .058), (u + .10, .382, z - .058)], .013, 12, both=True, node="safety")
    s.tube("HOOK SHAFT", "steel", [(u, .313, z), (u, .452, z)], .040, 18, both=True)
    for q in (.313, .418):
        s.box("SHAFT PEDESTAL", s.frame, (u - .054, u + .054), (q, q + .031), (deck, z + .038), .007, both=True)
    # Input on the fifth wheel. Pressure acts on opposed master cylinders.
    s.tube("STEERING RACE", "steel", [(0, 0, v.pin + .011), (0, 0, v.pin + .056)], .326, 40, node="neck")
    angle = -math.radians(v.deflection)
    c, t = math.cos(angle), math.sin(angle)
    s.tube("STEERING WEDGE", "castiron", [(d * c, -d * t, v.pin - .040) for d in (.135, .37)], .058, 6, node="neck")
    s.tube("STEERING YOKE", "galv", [(y * t, y * c, p + .05) for y in (-.355, .355)], .032, 12, node="neck")
    for i, side in enumerate((-1, 1)):
        y = side * .335
        joint = (y * t, y * c)
        end = (1.13, y)
        barrel, rod = cylinder(end, joint, .70, .77)
        s.tube("MASTER ROD", "chrome", [(*q, p + .05) for q in (joint, rod)], .024, 14, node="neck")
        s.tube("STEERING MASTER", "black", [(*q, p + .05) for q in (end, barrel)], .055, 18, node="neck")
        for d, e in (joint, end):
            s.tube("MASTER PIN", "steel", [(d, e, p + a) for a in (.013, .106)], .021, 12, node="neck")
        s.box("MASTER FOOT", s.frame, (1.07, 1.19), (y - .044, y + .044), (p + .072, p + .445), .004, node="neck")
        for k in (0, 1):
            d = n - .30 + k * .044
            s.tube("HOIST HOSE", "black", [(1.26 + k * .05, -.862, p + .205), (1.62, -.895, p + .21 + i * .055),
                    (n - .12, -.80, p + .15), (n - .12, y, p + .155), (d, y, p + .155), (d, y, p + .019)], .011, 8, node="neck")
        a = side * .23
        s.tube("MASTER HOSE", "black", [(1.036, y, p + .092), (1.19, y - side * .082, p + .12), (1.73, a, p + .065),
               (n - .56, a, p - .205), (n - .55, a, .51), (n - .42, a, .27), (n - .14, a, .27)], .012, 9, node="neck")
        s.tube("DRY BREAK", "galv", [(n - .154, a, .27), (n - .032, a, .27)], .026, 14, node="disconnect")
    return s.ready(shares=None if v.split else travel(*v.unhook))


def well(s, v):
    n, end, z, w = v.neck, v.neck + v.bed, v.floor, v.wide / 2
    # Cover strips stop at the pockets. Timber bolts land on a bearer below.
    for i in range(10):
        d = n + .15 + (v.bed - .30) * i / 10
        b = d + (v.bed - .30) / 10
        s.box("BED FLOOR", "wood", (d + .002, b - .002), (.64, w - .14), (z - .05, z), .003, both=True)
        s.box("BED FLOOR", "wood", (d + .002, b - .002), (-.29, .29), (z - .05, z - .01), .002)
        for q in (d + .055, b - .055):
            s.box("BED BEARER", s.frame, (q - .036, q + .036), (.60, w - .04), (.16, z - .05), .004, both=True)
            s.box("CENTRE TIE", s.frame, (q - .024, q + .024), (-.32, .32), (.301, z - .05), .003)
            for y in (.70, w - .20):
                s.tube("DECK BOLT", "galv", [(q, y, z - .054), (q, y, z + .001)], .012, 8, both=True)
    for i in range(6):
        a = n + .16 + (v.bed - .32) * i / 6
        b = a + (v.bed - .32) / 6
        d = (a + b) / 2
        for u, t, lo, hi in ((a, d - .085, .30, .63), (d + .085, b, .30, .63), (d - .085, d + .085, .30, .38), (d - .085, d + .085, .53, .63)):
            s.box("WEAR PLATE", "steel", (u, t), (lo, hi), (z - .026, z), .002, both=True)
        s.box("RING WELL", "dark", (d - .085, d + .085), (.38, .53), (z - .026, z - .024), .002, both=True)
        s.tube("LASHING LUG", "galv", [(d + u, y, z - .012) for u, y in ((-.056, .41), (-.056, .485), (-.045, .505), (.045, .505), (.056, .485), (.056, .41), (-.056, .41))], .011, 10, both=True)
        s.box("RING KEEPER", "steel", (d - .034, d + .034), (.39, .43), (z - .024, z + .001), .002, both=True)
    # Recessed swivel landing shoes carry the front after uncoupling.
    s.m.doors["support"] = Door((-n, 0, .13), "slide", (0, 0, -.098))
    s.box("PARKING FOOT", "steel", (n + .14, n + .52), (.315, .61), (.098, .125), .006, both=True, node="support")
    s.tube("SHOE STEM", "chrome", [(n + .33, .47, h) for h in (.119, .257)], .052, 14, both=True, node="support")
    s.tube("SHOE GUIDE", s.frame, [(n + .33, .47, h) for h in (.129, .274)], .075, 14, both=True)
    # Cleats face down when folded onto the outer timber strips.
    run, h = 1.94, z + .046
    angle = 180 + math.degrees(math.asin((h - .026) / run))
    s.m.doors["loading"] = Door((-n, 0, h), "y", -angle)
    s.tube("RAMP PIN", "steel", [(n, y, h) for y in (.72, 1.22)], .025, 16, both=True)
    for y in (.72, 1.19):
        s.box("RAMP LUG", s.frame, (n - .018, n + .09), (y, y + .03), (z - .024, h + .028), .004, both=True)
    s.box("LOADING RAMP", "galv", (n, n + run), (.76, 1.18), (h - .026, h + .026), .005, both=True, node="loading")
    for j in range(13):
        d = n + .095 + j * .146
        s.box("CLEAT", "steel", (d - .017, d + .017), (.76, 1.18), (h - .046, h - .026), .003, both=True, node="loading")
    # Two pilot lines on the inside faces, with room for the suspended axles.
    last = v.axles[-1] - .44
    for side in (-1, 1):
        y = side * .23
        s.tube("COUPLER", "steel", [(n - .032, y, .27), (n + .158, y, .27)], .021, 12)
        s.tube("OIL PIPE", "steel", [(n + .14, y, .27), (end, y, .27), (end + .22, y, .32),
               (end + .48, y, .545), (end + .60, y, .565), (last, y, .565)], .010, 10)
        for i in range(10):
            d = n + .25 + i * (v.bed - .50) / 9
            s.box("PIPE CLAMP", "black", (d - .014, d + .014), (side * .215, side * .304), (.252, .287), .003)
        for d in v.axles:
            s.box("STEERING TEE", "galv", (d - .469, d - .411), (side * .14, side * .25), (.544, .585), .004)
