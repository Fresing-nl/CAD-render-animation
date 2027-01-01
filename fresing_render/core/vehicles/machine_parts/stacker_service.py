"""1042d · Sliding cab and diesel compartment under the reach stacker's walkway."""
from __future__ import annotations

from ..kit import Model, rbox, tube
from ..machine_arm import Move, Node, Put, Ram
from ..machine_frame import Shape
from ._service import panel

MOVES = (Move("service", "Engine covers (Full)", 0, 100, "%"), Move("cab", "Cab forward", 0, 100, "%"))
HINGE = 1.86


def fit(r, v, base):
    n = dict(v.n)
    half = n["rear_half"] + v.rear_w / 2 - .012
    rear, front = -v.wheelbase + v.rear_r + .24, -v.tyre_r - 1.59
    x, _, z = v.arm
    sx = v.seat[0]
    r.moves.extend(MOVES)
    r.groups.append(("service", "cab"))
    r.nodes["cab_slide"] = Node("cab_slide", "Cab carriage", base, (sx, 0, v.floor), "slide", lambda p, at: p["cab"] * .0055, (1, 0, 0))
    for sign, side in ((1, "l"), (-1, "r")):
        name = "hood_" + side
        r.nodes[name] = Node(name, "Engine cover " + side, base, (rear, sign*half, HINGE), "x", lambda p, at, s=sign: s*p["service"]*.96)
        r.rams.append(Ram("stay_" + side, "Cover stay " + side, (base, (rear+.06, sign*(half-.13), .89)),
                          (name, (rear+.06, sign*(half-.045), 1.52)), .016, (1, 0, 0), full_only=True))
    for node, a, half_bore in (("boom", x+.27, .438), ("boom_2", v.face-.91, .363)):
        r.puts.append(Put("stacker_service", {"part": node, "sizes": (a, z+.85, half_bore)}, node, kind="body", full_only=True))
    for node in (base, "cab_slide", "hood_l", "hood_r"):
        r.puts.append(Put("stacker_service", {"part": node, "sizes": (rear, front, half, sx, v.floor)}, node, kind="body", full_only=True))
    r.rams += [Ram("cab_travel", "Slide cylinder", (base, (sx-.79, 0, v.floor-.077)), ("cab_slide", (sx+.12, 0, v.floor-.077)), .033, full_only=True),
               Ram("telescope", "Boom extension", ("boom", (x+.27, 0, z+.85)), ("boom_2", (v.face-.91, 0, z+.85)), .121, full_only=True)]


def service(v):
    if v.part in ("boom", "boom_2"):
        a, z, half_bore = v.sizes
        crosshead = [tube("EXTENSION PIN", "steel", [(a, -half_bore, z), (a, half_bore, z)], .046, 32)]
        for s in (-1, 1):
            crosshead.append(tube("PIN BUSH", "castiron", [(a, s*.12, z), (a, s*half_bore, z)], .098, 32))
            crosshead.append(rbox("DOUBLER", "greypaint", (.33, .024, .32), (a, s*(half_bore-.013), z), .008, 2))
        return Model(crosshead)
    rear, front, y, sx, floor = v.sizes
    mid = (rear + front) / 2
    span = front - rear
    out = []

    def box(name, mat, at, size, r=.007):
        out.append(rbox(name, mat, size, at, r, 2))

    def pipe(name, mat, r, *points):
        out.append(tube(name, mat, points, r, 20))

    if v.part.startswith("hood"):
        s = 1 if v.part == "hood_l" else -1
        for sign in (-1, 1):
            cx = mid + sign * span / 4
            out.extend(panel(cx, s*y, 1.29, span/2-.012, 1.126, s, 2.8, sign < 0))
            for q in (-1, 1):
                a = cx + q*(span/4-.18)
                pipe("HINGE BARREL", "greypaint", .028, (a-.073, s*y, HINGE), (a+.073, s*y, HINGE))
                box("HINGE LEAF", "greypaint", (a, s*(y+.01), HINGE-.057), (.14, .016, .096))
        box("STAY EAR", "zinc", (rear+.06, s*(y-.045), 1.52), (.068, .08, .08))
    elif v.part == "cab_slide":
        for s in (-1, 1):
            box("SLIDE BEAM", "greypaint", (sx, s*.55, floor-.017), (1.43, .125, .042))
            for q in (-1, 1):
                cx = sx+q*.56
                pipe("CAB ROLLER", "greased", .037, (cx, s*.51, floor-.062), (cx, s*.59, floor-.062))
                pipe("ROLLER PIN", "zinc", .016, (cx, s*.472, floor-.062), (cx, s*.63, floor-.062))
                for k in (-1, 1):
                    box("SLIDE EAR", "chassis", (cx, s*.55+k*.054, floor-.047), (.11, .016, .072))
        box("SLIDE CROSS TIE", "greypaint", (sx+.12, 0, floor-.038), (.11, 1.10, .058))
    else:
        for s in (-1, 1):
            box("CAB TRACK", "worn", (sx+.27, s*.55, floor-.126), (2.12, .17, .054))
            box("CATWALK", "greypaint", (sx+.18, s*1.22, floor-.034), (2.02, .83, .035))
            for j in range(24):
                box("TREAD", "zinc", (sx-.785+j*.084, s*1.24, floor-.012), (.021, .70, .01), .003)
            box("HINGE RAIL", "chassis", (mid, s*(y-.055), HINGE+.025), (span+.08, .114, .06))
            pipe("HOOD PIN", "zinc", .014, (rear, s*y, HINGE), (front, s*y, HINGE))
            box("STAY FOOT", "chassis", (rear+.038, s*(y-.13), .89), (.092, .15, .12))
            box("ENGINE BED", "chassis", (mid, s*.42, 1.078), (span, .13, .075))
        # Inline six, transmission and accessory drive.
        ex = rear + 1.06
        box("CRANKCASE", "castiron", (ex, 0, 1.30), (1.38, .77, .39), .064)
        box("CYLINDER HEAD", "greypaint", (ex, 0, 1.55), (1.32, .72, .15), .032)
        for i in range(6):
            cx = ex-.55+i*.22
            box("ROCKER COVER", "blackpaint", (cx, 0, 1.666), (.206, .56, .103), .026)
            pipe("EXHAUST BRANCH", "castiron", .043, (cx, -.28, 1.53), (cx, -.45, 1.50), (cx, -.56, 1.42))
        pipe("EXHAUST MANIFOLD", "castiron", .075, (ex-.56, -.56, 1.42), (ex+.56, -.56, 1.42))
        pipe("BELL HOUSING", "castiron", .26, (ex+.68, 0, 1.29), (ex+.96, 0, 1.29))
        pipe("OUTPUT", "steel", .081, (ex+.96, 0, 1.29), (-1.63, 0, .72))
        pipe("TANDEM PUMP", "castiron", .147, (ex+.53, .48, 1.31), (ex+1.01, .48, 1.31))
        for i in range(4):
            cx = ex+.57+i*.135
            pipe("PUMP FLANGE", "greypaint", .158, (cx, .48, 1.31), (cx+.02, .48, 1.31))
        box("RESERVOIR", "blackpaint", (front-.53, 1.134, 1.24), (.94, .59, .87), .055)
        box("DIESEL TANK", "greypaint", (front-.56, -1.11, 1.24), (1.02, .62, .87), .069)
        for s in (-1, 1):
            for q in (-1, 1):
                box("TANK STRAP", "chassis", (front-.55+q*.32, s*1.436, 1.24), (.058, .026, .855))
            box("TANK CRADLE", "chassis", (front-.52, s*.98, .777), (1.092, .99, .057))
            pipe("FILL NECK", "steel", .059, (front-.53, s*1.28, 1.65), (front-.53, s*1.39, 1.748))
            pipe("FILL CAP", "plastic", .077, (front-.53, s*1.39, 1.741), (front-.53, s*1.39, 1.773))
        for i in range(2):
            cx = ex+.65+i*.23
            tx = front-.80+i*.23
            pipe("OIL LINE", "rubber", .026, (cx, .57, 1.32), (cx, .72, 1.42), (tx, .82, 1.42), (tx, .86, 1.42))
            pipe("OIL UNION", "zinc", .041, (tx, .81, 1.42), (tx, .86, 1.42))
            box("LINE CLAMP", "zinc", (cx, .724, 1.42), (.083, .032, .086))
        # Cooler and fan immediately behind the louvred door.
        cx = rear+.71
        box("RADIATOR", "dark", (cx, 1.17, 1.28), (1.04, .117, .86))
        for i in range(41):
            box("COOLER FIN", "greypaint", (cx-.48+.024*i, 1.24, 1.28), (.008, .034, .80), .001)
        for s in (-1, 1):
            a = cx + s*.528
            box("HEADER", "blackpaint", (a, 1.17, 1.28), (.099, .18, .89))
            box("COOLER FOOT", "chassis", (a, .88, .82), (.11, .70, .073))
            pipe("COOLANT", "rubber", .034, (a, 1.12, 1.28+s*.22), (a, .82, 1.28+s*.22), (ex+s*.40, .32, 1.38))
        pipe("FAN HUB", "blackpaint", .111, (cx, .92, 1.28), (cx, 1, 1.28))
        pipe("FAN MOTOR", "castiron", .087, (cx, .995, 1.28), (cx, 1.12, 1.28))
        from ..machine_arm import turn
        for angle in range(0, 360, 45):
            out.append(rbox("FAN BLADE", "plastic", (.092, .035, .258), (0, 0, .227), .012, 2).moved(turn((0, 1, 0), angle), (cx, .96, 1.28)))
        box("VALVE BANK", "castiron", (cx, -1.02, 1.39), (1.02, .35, .50))
        for i in range(6):
            a = cx-.40+i*.16
            pipe("SPOOL", "zinc", .052, (a, -1.15, 1.39), (a, -1.29, 1.39))
            pipe("RETURN PIPE", "steel", .019, (a, -1.26, 1.39), (a, -1.32, 1.31), (a, -1.32, .97))
        box("RETURN HEADER", "greypaint", (cx, -1.32, .97), (1.04, .11, .12))
        for s in (-1, 1):
            box("VALVE SUPPORT", "chassis", (cx+s*.431, -1.04, 1.071), (.075, .68, .18))
    return Model(out)


MODULES = (Shape("stacker_service", "Stacker service bay", service, asks=("part", "sizes"), full=True),)
