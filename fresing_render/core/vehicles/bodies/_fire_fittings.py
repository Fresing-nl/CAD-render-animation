"""Close fittings for fire appliances. Metres back from the body front, left and up from frame.
Tank size is net water volume. Fitting sizes are estimates per tasks/1037/d/REF.md.
"""
import math

from ..kit import tube

SHAFT_Z = .24
TANK_BOTTOM = .37
TANK_HALF = .504
DELIVERY = -.576
ROLLER = .029


def rod(b, name, mat, pts, radius, sides=8):
    """Short runs, pins and wires where the extra rings of a large pipe cost too much."""
    b.add(tube(name, mat, [(-d, y, z) for d, y, z in pts], radius, sides))


def pump_drive(b, g, volume, monitor, bumper=False):
    """PTO up beside the transmission, shaft above crossmembers, then the back of the impeller.
    Water takes a separate route round the tank. The pump remains behind a shut curtain.
    """
    if not b.close:
        return
    p, z = g.L - .388, SHAFT_Z
    # Driven socket on the transmission's side, with a step-up to clear the chassis.
    # The day cab's gearbox shell ends 956 mm behind axle 1. Take
    # power from the case, ahead of the optional transfer box.
    drive = .86 + (b.v.cab_back or -.6) - (b.v.gap or .10)
    b.box("PUMP PTO", "castiron", (drive - .090, drive + .12), (.175, .29), (-.26, .297), .022)
    rod(b, "PTO INPUT", "steel", [(drive, .12, -.225), (drive, .22, -.225)], .062, 12)
    start, joint, end = (drive + .11, .185, z), (1.66, 0, z), (p - .19, 0, z)
    for a, e in ((start, joint), (joint, end)):
        rod(b, "PUMP SHAFT", "steel", [a, e], .041, 12)
    for d, y, h in (start, joint, end):
        rod(b, "PUMP FLANGE", "castiron", [(d - .045, y, h), (d + .045, y, h)], .074, 12)
        rod(b, "CARDAN CROSS", "steel", [(d, y - .082, h), (d, y + .082, h)], .026)
    b.box("SHAFT BEARING", "black", (1.63, 1.69), (-.11, .11), (.08, .20), .008)
    b.box("SHAFT BRIDGE", "chassis", (1.61, 1.71), (-.45, .45), (.01, .09), .006)
    a, e = g.D + .04, g.L - .90
    top = TANK_BOTTOM + volume / ((e - a) * 2 * TANK_HALF)
    b.box("WATER CELL", "light_grey", (a, e), (-TANK_HALF, TANK_HALF), (TANK_BOTTOM, top), .035, 2)
    for d in (a + .15, e - .15):
        for s in (-1, 1):
            b.box("TANK SADDLE", "chassis", (d - .06, d + .06), (s * .415 - .05, s * .415 + .05), (.10, TANK_BOTTOM), .005)
    b.pipe("TANK SUCTION", "castiron", [(e - .18, .29, TANK_BOTTOM + .04), (e - .18, .29, z),
                                       (p - .08, .29, z), (p - .08, .12, z)], .066, 8, bend=.085)
    rod(b, "SUCTION VALVE", "steel", [(e, .29, z), (e + .10, .29, z)], .091, 12)
    b.pipe("DELIVERY TEE", "castiron", [(p - .075, -.12, z), (p - .075, -.34, z), (p - .28, DELIVERY, z)], .051, 8, bend=.09)
    if monitor:
        d, y, h = monitor
        b.pipe("DELIVERY MAIN", "red_hose", [(p - .28, DELIVERY, z), (d, DELIVERY, z), (d, DELIVERY, 2.005),
                                             (d, y, 2.005), (d, y, h)], .048, 8, bend=.095)
    if bumper:
        d, h = -((b.v.nose or 2.10) + .13), 1.02 - (b.v.frame_z or .95) - .16
        b.pipe("BUMPER MAIN", "red_hose", [(p - .28, DELIVERY, z), (p - .37, DELIVERY, .155),
                                           (.28, DELIVERY, .155), (.10, -.31, .155), (.10, -.31, h),
                                           (d + .32, -.31, h), (d + .32, 0, h), (d + .19, 0, h)], .038, 8, bend=.08)


def pump_face(b, p, z, yb):
    """Gauges crimped into the fascia and a guide that feeds the first line to its branch."""
    for y in (-.42, -.29, .29, .42):
        b.lathe("DIAL BEZEL", "chrome", [(.049, 0), (.058, 0), (.058, .009), (.049, .012), (.049, 0)],
                (p + .030, y, z + .95), (-1, 0, 0), 16)
        rod(b, "DIAL HUB", "black", [(p + .028, y, z + .95), (p + .034, y, z + .95)], .006)
    for row in range(3):
        q = z + .84 + row * .052
        b.box("LCD SCALE", "light_grey", (p + .032, p + .033), (-.113, -.068), (q, q + .013), 0)
        b.box("LCD BAR", ("mark_blue", "mark_green", "yellow_hose")[row], (p + .032, p + .033), (-.053, .095 - .044 * row), (q, q + .013), 0)
    for i in range(6):
        y = -.125 + .05 * i
        b.box("SOFT KEY", "light_grey", (p + .03, p + .035), (y - .016, y + .016), (z + .766, z + .782), 0)
    for y in (-.505, .505):
        for h in (.56, 1.08):
            rod(b, "PANEL SCREW", "steel", [(p, y, z + h), (p + .006, y, z + h)], .009, 6)
    b.lathe("STOP COLLAR", "yellow_hose", [(0, 0), (.055, 0), (.055, .018), (0, .018)], (p, .31, z + .80), (-1, 0, 0), 8)
    b.lathe("PUMP STOP", "red_hose", [(0, 0), (.02, 0), (.02, .03), (.042, .04), (.042, .06), (0, .06)], (p + .014, .31, z + .80), (-1, 0, 0), 8)
    for s in (-1, 1):
        rod(b, "REEL BEARING", "steel", [(p - .16, s * .437, z + 1.42), (p - .16, s * .59, z + 1.42)], .046)
    # Pass a 32 mm line between the two 28 mm rollers and clip its free end at the right.
    b.pipe("REEL LEAD", "red_hose", [(p - .16, .32, z + 1.215), (p - .035, .32, z + 1.163),
                                     (p + .20, .32, z + 1.163), (p + .20, yb, z + 1.163), (p + .1, yb, z + 1.163)], .016, 5, bend=.055)
    for y, h in [(0, .28)] + [(s * y, h) for s in (1, -1) for y, h in ((.43, .16), (.27, .38))]:
        c = p + (.14 if not y else .11)
        h += z - (.03 if y else 0)
        path = [(c + .009 * math.sin(2 * t) - (c - p - .06) * t ** 3, y + .055 * t,
                 h - .091 * math.sin(math.pi * t)) for t in (0, .18, .32, .42, .5, .58, .68, .82, 1)]
        rod(b, "CAP TETHER", "steel", path, .003, 5)
        rod(b, "CAP EYE", "steel", [(c - .012, y, h), (c + .006, y, h)], .008)


def gantry(b, a, e, y, z, half):
    """Folding links pivot on the deck. Rollers sit just below the two stiles."""
    for s in (-1, 1):
        side = y + s * (half + .04)
        b.box("GANTRY CHANNEL", "steel", (a, e), (side - .012, side + .012), (z - .042, z + .024), 0)
        for d in (a + .44, e - .18):
            b.box("GANTRY SHOE", "black", (d - .38, d + .05), (side - .04, side + .04), (z - .097, z - .063), 0)
            b.beam("GANTRY LINK", "alu", (d - .32, side, z - .066), (d, side, z - .01), .036, .032, 0)
            rod(b, "GANTRY ROLLER", "rubber", [(d, side, z - ROLLER), (d, side - s * .086, z - ROLLER)], ROLLER, 12)
            for x, h in ((d - .32, z - .066), (d, z - ROLLER)):
                rod(b, "GANTRY PIN", "chrome", [(x, side - .035, h), (x, side + .035, h)], .011, 6)
        rod(b, "GANTRY RAM", "black", [(e - .97, side + s * .032, z - .068), (e - .51, side + s * .032, z - .048)], .020)
        rod(b, "GANTRY ROD", "chrome", [(e - .51, side + s * .032, z - .048), (e - .24, side, z - .023)], .011)
        rod(b, "GANTRY CATCH", "red_hose", [(e - .08, side, z), (e - .08, side, z + .08),
                                            (e - .08, side - s * .072, z + .08)], .012)


def curtain(b, a, e, lo, w, face):
    """The hand bears on a tube, not on the thin curtain. Three saddles take it back to the bottom rail."""
    def at(u, q, z):
        return (u, w + q, z) if face == "side" else (w + q, u, z)

    h = lo + .044
    for x in (a + .034, (a + e) / 2, e - .034):
        b.on("SHUTTER LOCK", "black", (x - .026, x + .026), (.003, .041), (lo + .016, lo + .070), w, face, 0)
        if b.close:
            rod(b, "SHUTTER SOCKET", "rubber", [at(x - .03, .04, h), at(x + .03, .04, h)], .021)
            rod(b, "SHUTTER BUTTON", "chrome", [at(x, .054, h), at(x, .064, h)], .008)
    rod(b, "SHUTTER GRIP", "stainless", [at(a + .01, .04, h), at(e - .01, .04, h)], .013, 10 if b.close else 5)
    b.on("SHUTTER STRIP", "yellow_hose", (a, e), (.006, .008), (lo + .006, lo + .014), w, face, 0)


def stripe(b, marks, d0, d1, z0, z1, y, g, last):
    """Clip the film to each slat. A break across each groove keeps the highlights of the base metal."""
    z = g.waist + .04
    a, e = d0 + .005, d1 - .005
    k = a + .45 * (e - a)
    if marks == "line":
        lo, hi = z - .035, z + .035
    else:
        lo, hi = (z - .10, z + .18) if marks == "slant" else (z + .02, z + .62)
    rise = last and marks == "line" and z1 > hi + .33
    low, high = (z1 - .32, z1 - .20) if rise else (lo, hi)
    # The first slat starts 85 mm above the bar bottom. Film starts 2 mm in.
    base = z0 - .002
    n = max(1, round((z1 - base) / .0385))
    pitch = (z1 - base) / n
    vertices, triangles = [], []
    for i in range(n):
        start = base + i * pitch
        l, h = max(start + .001, lo), min(start + pitch - .001, high)
        if l >= h:
            continue
        levels = sorted({l, h, *(t for t in (hi, low, start + .004, start + pitch / 2, start + pitch - .004) if l < t < h)})
        for bottom, top in zip(levels, levels[1:]):
            j = len(vertices)
            for t in (bottom, top):
                left = k + (e - k) * (t - hi) / (high - hi) if rise and bottom >= hi else a
                right = min(e, k + (e - k) * (t - lo) / (low - lo)) if rise else e
                offset = .0012 - .0024 * abs(t - start - pitch / 2) / (pitch / 2 - .004)
                edge = min(t - start, start + pitch - t)
                if edge < .004:
                    offset = -.0075 + edge * .0063 / .004
                vertices.extend([(-left, y + offset, t), (-right, y + offset, t)])
            triangles.extend([(j, j + 1, j + 3), (j, j + 3, j + 2)])
    if triangles:
        b.lay("MARK" if marks == "line" else "MARK FILM", "body", vertices, [(0, 1, 0)] * len(vertices), triangles)


def lid_fittings(b, d0, d1, pivot, outer, h, sign, opened):
    """Fixed hinge axis, gas springs from box cheeks to underside of lid, in either end position."""
    for edge in (outer, pivot):
        b.box("LID SEAL", "black", (d0, d1), (edge - .009, edge + .009), (h - .008, h + .002), 0)
    for d, s in ((d0 + .12, 1), (d1 - .12, -1)):
        rod(b, "LID HINGE", "steel", [(d - .085, pivot, h), (d + .085, pivot, h)], .016)
        if opened:
            x = d - s * .09
            start = (x, pivot + sign * .46, h - .24)
            end = (x, pivot + sign * .42 * math.cos(math.radians(95)), h + .42 * math.sin(math.radians(95)))
            mid = tuple(a + .56 * (e - a) for a, e in zip(start, end))
            rod(b, "LID STAY", "black", [start, mid], .019)
            rod(b, "LID ROD", "chrome", [mid, end], .010)
            for point in (start, end):
                rod(b, "LID PIN", "steel", [(point[0] - .03, *point[1:]), (point[0] + .03, *point[1:])], .013)
