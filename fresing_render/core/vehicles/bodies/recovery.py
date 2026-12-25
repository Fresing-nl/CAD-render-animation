"""Recovery: a sliding bed that comes down to the road, and the heavy recovery truck with its boom and underlift (task 0883i)."""
from __future__ import annotations

from ..truck_frame import Body, Field, Option
from ._special import SUB, Shop, floor, math, np, rails_strong, rounded

Z = SUB + .20                                                            # the bed's floor
CAR = [(0, .62), (.05, .78), (.22, .92), (.36, 1.36), (.62, 1.44), (.80, 1.20), (.96, 1.02), (1.0, .60)]


def bed(v):
    b, L = Shop(v), v.length
    W = 2.48
    y, n = W / 2, 4 if v.close else 2
    work = v.pose != "road"
    slide = min(3.4, .55 * L) if work else 0.0
    reach, drop = L - .06 + slide - (L - 1.35), v.frame_z + SUB + .04 + (Z - .13 - SUB - .04)          # from the hinge to the nose, down to the road
    now = math.degrees(math.asin(min(.35, drop / reach))) if work else 0.0
    b.subframe(.0, L - .7)
    # ---- the frame that tips under the bed
    piv = (L - 1.35, 0, SUB + .04)
    with b.move("tip_frame", piv, "y", 17.0, -now):
        b.box("TIP FRAME", "chassis", (.5, L - .95), (.30, .38), (SUB + .01, SUB + .10), .006, both=True)
        for d in (.7, L * .5, L - 1.1):
            b.box("TIP FRAME CROSS", "chassis", (d - .04, d + .04), (-.32, .32), (SUB + .02, SUB + .09), 0)
        b.ram((.8, 0, SUB + .05), (L - 1.6, 0, SUB + .05), .045, .5)
        with b.move("bed", (0, 0, 0), "slide", (-3.4, 0, 0), slide / 3.4):
            b.box("BED FLOOR", "alu" if v.style == "alu" else "body", (.03, L - .12), (-y + .05, y - .05), (Z - .022, Z), 0)
            for s in (1, -1):                                              # its edge: a hollow profile with a slot for the straps
                b.sheet("BED EDGE", "alu" if v.style == "alu" else "body", [(s * (y - .11), Z - .13), (s * y, Z - .13), (s * y, Z - .075), (s * (y - .035), Z - .065), (s * (y - .035), Z - .040), (s * y, Z - .030), (s * y, Z + .055), (s * (y - .045), Z + .055), (s * (y - .05), Z), (s * (y - .11), Z)],
                        "front", .0, L - .30)
                b.box("BED LONGITUDINAL", "chassis", (.05, L - .35), (s * .42 - .035, s * .42 + .035), (SUB + .105, Z - .02), 0)
            for d in np.arange(.25, L - .4, .42) if b.near else ():
                b.box("BED BEARER", "chassis", (d - .02, d + .02), (-y + .09, y - .09), (Z - .085, Z - .022), 0)
            step = .11 if b.close else .33
            for q in np.arange(-y + .14, y - .12, step) if b.near else ():       # grooves: planks laid lengthwise with a rib on each joint
                b.box("BED RIB", "alu" if v.style == "alu" else "body", (.04, L - .34), (q - .006, q + .006), (Z, Z + .006), 0)
            for s in (1, -1):                                              # wheel lanes with holes for the lashing hooks
                for d in np.arange(.55, L - .5, .22 if b.close else 9) if b.close else ():
                    b.lathe("LASHING HOLE", "dark", [(0, .0075), (.032, .0075), (.032, .004), (0, .004)], (d, s * .78, Z), "z", 10)
                    b.lathe("LASHING HOLE RIM", "galv", [(.032, .009), (.042, .009), (.042, .004), (.032, .004)], (d, s * .78, Z), "z", 10)
            # the rear: a knife edge that lies on the road, the ramp plate
            b.sheet("BED NOSE", "alu" if v.style == "alu" else "body", [(L - .36, Z), (L - .06, Z - .10), (L - .03, Z - .13), (L - .30, Z - .13), (L - .36, Z - .13)], "side", -y, y, .004)
            for s in (1, -1):
                b.box("REAR LAMP HOUSING", "black", (L - .27, L - .235), (s * .95 - .16, s * .95 + .16), (Z - .125, Z - .06), 0) if False else None
            b.pipe("NOSE ROLLER", "steel", [(L - .10, .55, Z - .15), (L - .10, 1.05, Z - .15)], .03, 12, both=True)
            # the front: a frame with mesh, the winch behind it, lamps on top
            H = 1.02
            for q in (-y + .05, -.42, .42, y - .05):
                b.beam("HEADBOARD POST", "alu" if v.style == "alu" else "body", (.05, q, Z), (.05, q, Z + H), .06, .06)
            for z in (Z + .46, Z + H):
                b.beam("HEADBOARD BAR", "alu" if v.style == "alu" else "body", (.05, -y + .02, z), (.05, y - .02, z), .06, .06)
            if b.near:
                for q in np.arange(-y + .16, y - .1, .10 if b.close else .20):
                    b.pipe("HEADBOARD GRID", "galv", [(.05, q, Z + .48), (.05, q, Z + H - .02)], .006, 5)
            winch(b, .30, 0, Z, .30)
            b.pipe("WINCH ROPE", "galv", [(.38, .04, Z + .16), (L * (.55 if v.carries == "none" else .30), .0, Z + (.03 if v.carries == "none" else .40))], .007, 6)
            b.beam("LIGHT BAR", "black", (.05, -.72, Z + H + .06), (.05, .72, Z + H + .06), .11, .05)
            if v.carries == "car":
                b.wrapped("COVERED CAR", "plate_white", .75, min(L - .45, 5.15), 0, Z, CAR, 1.82)
                car_wheels(b, .75, min(L - .45, 5.15), 0, Z, 1.82)
                for d in (1.60, 4.25):
                    for s in (1, -1):
                        b.box("WHEEL STRAP", "yellow_hose", (d - .30, d + .30), (s * .80 - .03, s * .80 + .03), (Z + .02, Z + .026), 0)
            elif v.carries == "crate":
                load_crate(b, .9, .9 + min(2.6, L - 2.0), Z)
    for s in (1, -1):
        b.lathe("TIP HINGE", "steel", [(0, -.05), (.05, -.05), (.05, .05), (0, .05)], (piv[0], s * .46, piv[2]), "y", 14)
        b.sheet("HINGE PLATE", "chassis", [(piv[0] - .18, -.10), (piv[0] + .18, -.10), (piv[0] + .07, SUB + .11), (piv[0] - .07, SUB + .11)], "side", s * .50 - .01, s * .50 + .01)
    if work:
        t = math.radians(-now)
        q = np.array([-1.3 + piv[0], SUB + .04 - piv[2]])
        b.ram((2.6, 0, .02), (piv[0] - (q[0] * math.cos(t) + q[1] * math.sin(t)), 0, piv[2] - q[0] * math.sin(t) + q[1] * math.cos(t)), .05, .5)
    # ---- on the frame: controls, lockers low at the sides, the stabiliser at the rear
    b.box("REAR BEAM", "chassis", (L - .42, L - .32), (-1.15, 1.15), (-.16, .02), .012)
    for s in (1, -1):
        b.panel(L - .37, s * 1.16, -.07, "y" if s > 0 else "-y", .24, .15)
    b.side_markers(y + .002, Z - .10, .4, L - .7)if not work else None
    b.tape(.2, L - .4, y + .002, Z + .02, .03) if not work else None
    if not work:
        b.beacon(.05, .52, Z + 1.02 + .085, "body_beacon", both=True)
        b.boxes = [((L, W, .16), (-L / 2, 0, Z - .05)), ((.06, W, 1.0), (-.05, 0, Z + .5)), *([((4.3, 1.7, 1.1), (-2.95, 0, Z + .75))] if v.carries == "car" else [])]
    _ = (n, rounded)
    return b.done(1)


def car_wheels(b, d0, d1, y, z, w):
    b.box("CAR UNDERSIDE", "black", (d0 + .15, d1 - .15), (y - w / 2 + .30, y + w / 2 - .30), (z + .17, z + .40), .02)
    for u in (.19, .81):
        for s in (1, -1):
            d = d0 + (d1 - d0) * u
            b.lathe("CAR WHEEL", "rubber", [(0, -.10), (.20, -.10), (.30, -.10), (.32, -.08), (.32, .08), (.30, .10), (.20, .10), (0, .10)], (d, y + s * (w / 2 - .15), z + .32), "y", 26)
            b.lathe("CAR RIM", "rim", [(0, -.02), (.10, -.01), (.20, .0), (.21, -.02), (0, -.03)], (d, y + s * (w / 2 - .045), z + .32), "y", 18) if b.near else None


def winch(b, d, y, z, wide, r=.10, mat="body", drum=None):
    """A small winch: base, two cheeks, the drum with its rope, gearbox and motor in line."""
    b.box("WINCH BASE", "chassis", (d - .20, d + .20), (y - wide / 2 - .16, y + wide / 2 + .30), (z, z + .02), 0)
    for s in (-1, 1):
        q = y + s * wide / 2
        b.sheet("WINCH CHEEK", mat, rounded([(d - .17, z + .02), (d + .17, z + .02), (d + .13, z + .30), (d - .13, z + .30)], .05, 4), "side", q - .015, q + .015, .004)
    b.lathe("WINCH ROPE DRUM", "galv", [(0, -wide / 2 + .018), (r * 1.1, -wide / 2 + .018), (r * 1.1, wide / 2 - .018), (0, wide / 2 - .018)], (d, y, z + .17), "y", 24)
    if b.close:
        for q in np.arange(y - wide / 2 + .026, y + wide / 2 - .02, .014):
            b.lathe("ROPE TURN", "galv", [(r * 1.08, -.007), (r * 1.17, 0), (r * 1.08, .007)], (d, float(q), z + .17), "y", 14)
    b.lathe("WINCH GEAR", "castiron", [(0, 0), (.13, 0), (.13, .04), (.11, .06), (.11, .12), (0, .12)], (d, y + wide / 2 + .016, z + .17), "y", 20)
    b.lathe("WINCH MOTOR", "black", [(0, 0), (.055, 0), (.055, .14), (0, .14)], (d, y + wide / 2 + .13, z + .17), "y", 14)


def load_crate(b, d0, d1, z):
    """A wooden crate with its battens."""
    w, h = 1.9, 1.35
    b.box("CRATE", "wood", (d0 + .02, d1 - .02), (-w / 2 + .02, w / 2 - .02), (z + .10, z + h), 0)
    for q in (-.7, 0, .7):
        b.box("CRATE RUNNER", "wood", (d0, d1), (q - .05, q + .05), (z, z + .10), .004)
    for d in np.linspace(d0 + .05, d1 - .05, 4):
        b.box("CRATE BATTEN", "wood", (d - .05, d + .05), (-w / 2, w / 2), (z + .10, z + h + .02), .004)
    for d in (d0 + .5, d1 - .5):
        b.pipe("CRATE STRAP", "yellow_hose", [(d + .1, -1.18, z + .0), (d + .1, -w / 2 - .02, z + h + .02), (d + .1, w / 2 + .02, z + h + .02), (d + .1, 1.18, z)], .022, 6, flat=.12)


def heavy(v):
    b, L = Shop(v), v.length
    W = 2.50
    y = W / 2
    work = v.pose == "work"
    b.subframe(0, L - .6)
    dk = SUB + .10
    # ---- lockers the whole length, a deck of checker plate on them
    zt = 1.12
    front = .85
    for s in (1, -1):
        b.lockers("LOCKER", "body", .02, front, SUB + .0, 1.92, y, .62, 1, s, v.doors == "open", "tall_locker", hinge="front", inside=tools)
        b.lockers("LOCKER", "body", front + .01, L - 1.55, SUB + .0, zt, y, .62, None, s, v.doors == "open", "locker", inside=tools)
    b.box("LOCKER ROOF", "alu", (.0, front + .01), (-y - .008, y + .008), (1.92, 1.955), .012)
    b.box("TOP DECK", "alu", (front + .01, L - 1.53), (y - .66, y + .012), (zt, zt + .012), 0, both=True)
    b.box("MIDDLE DECK", "alu", (front, L - 1.0), (-y + .64, y - .64), (dk, dk + .012), 0)
    b.box("MIDDLE WALL", "body", (front - .03, front - .01), (-.62, .62), (dk, 1.92), 0)
    if b.close:
        for d in np.arange(front + .06, L - 1.56, .07):
            b.box("TREAD BAR", "alu", (d - .004, d + .004), (y - .62, y - .04), (zt + .012, zt + .016), 0, both=True)
    # ---- the boom: a turret plate, the main box, two sections, sheaves at the tip
    p = np.array([front + .42, 0, 1.18])
    for s in (1, -1):
        b.sheet("BOOM TOWER", "body", rounded([(p[0] - .40, dk), (p[0] + .62, dk), (p[0] + .22, p[2] + .16), (p[0] - .18, p[2] + .16)], .06, 4), "side", s * .30 - .014, s * .30 + .014, .004, holes=[rounded([(p[0] - .12, dk + .22), (p[0] + .30, dk + .22), (p[0] + .10, p[2] - .16), (p[0] - .06, p[2] - .16)], .06, 4)])
        winch(b, p[0] + .10, s * .30 * 0 + s * .0, dk + .012, .30) if s > 0 else None
    ang, out = (28.0, 1.5) if work else (4.0, 0.0)
    BL = L - p[0] - 1.05
    with b.move("boom", tuple(p), "y", 50.0, ang):
        d0 = p[0] - .18
        b.beam("BOOM", "body", (d0, 0, p[2] + .06), (d0 + BL, 0, p[2] + .06), .40, .44, .03, wall=.014)
        for s in (1, -1):
            b.box("BOOM LIP", "body", (d0 + BL - .10, d0 + BL), (s * .205 - .012, s * .205 + .012), (p[2] - .19, p[2] + .31), .004)
        with b.move("boom_2", (0, 0, 0), "slide", (-1.6, 0, 0), out / 1.6 + .10):
            b.beam("BOOM INNER", "yellow_hose", (d0 + .5, 0, p[2] + .06), (d0 + BL + .05, 0, p[2] + .06), .34, .37, .025)
            e = d0 + BL + .05
            for s in (1, -1):
                b.sheet("BOOM HEAD", "yellow_hose", rounded([(e - .10, p[2] - .14), (e + .20, p[2] - .20), (e + .30, p[2] + .10), (e + .10, p[2] + .32), (e - .10, p[2] + .24)], .06, 4), "side", s * .175 - .012, s * .175 + .012, .004)
                b.lathe("SHEAVE", "castiron", [(0, -.030), (.15, -.030), (.16, -.026), (.135, 0), (.16, .026), (.15, .030), (0, .030)], (e + .12, s * .09, p[2] + .06), "y", 24)
            b.pipe("SHEAVE PIN", "steel", [(e + .12, -.21, p[2] + .06), (e + .12, .21, p[2] + .06)], .035, 14)
            hook_at = (e + .28, .09, p[2] + .06)
            tip_ = hook_at
        b.pipe("BOOM ROPE", "galv", [(p[0] + .10, .09, p[2] - .20), (d0 + BL - .2, .09, p[2] + .29), (d0 + BL + out + .15, .09, p[2] + .215)], .009, 6)
    t = math.radians(ang)

    def on(d, z):                                                           # a point of the boom where it stands now
        q = np.array([-d + p[0], z - p[2]])
        return p[0] - (q[0] * math.cos(t) + q[1] * math.sin(t)), p[2] - q[0] * math.sin(t) + q[1] * math.cos(t)
    for s in (1, -1):
        d, z = on(p[0] + 1.35, p[2] - .16)
        b.ram((p[0] + .62, s * .19, dk + .12), (d, s * .19, z), .07, .5 if work else .15)
    b.pipe("BOOM PIN", "steel", [(p[0], -.35, p[2]), (p[0], .35, p[2])], .06, 18)
    d, z = on(tip_[0] + out + .16, tip_[2] - .02)
    drop = .9 if work else .34
    for s in (1,):
        b.pipe("HOOK ROPE", "galv", [(d, .09, z), (d, .09, z - drop)], .009, 6)
        hook(b, (d, .09, z - drop))
    # ---- the underlift: the folded L behind, its crossbar with forks
    r = L - .62
    g = -.72
    if work:
        b.beam("UNDERLIFT TOWER", "body", (r - .10, 0, .10), (r - .10, 0, g + .10), .34, .26, .02)
        with b.move("underlift", (r - .10, 0, g + .12), "y", 95.0, 0.0):
            b.beam("UNDERLIFT", "body", (r - .1, 0, g + .16), (r + 1.5, 0, g + .10), .26, .20, .015)
            b.beam("UNDERLIFT INNER", "yellow_hose", (r + 1.2, 0, g + .11), (r + 2.4, 0, g + .07), .20, .15, .012)
            cross_bar(b, r + 2.42, g + .07, 1)
    else:
        b.beam("UNDERLIFT TOWER", "body", (r - .10, 0, .10), (r - .10, 0, g + .30), .34, .26, .02)
        with b.move("underlift", (r - .10, 0, g + .12), "y", -95.0, 0.0):
            b.beam("UNDERLIFT", "body", (r + .10, 0, g + .22), (r + .30, 0, .82), .26, .20, .015)
            b.beam("UNDERLIFT INNER", "yellow_hose", (r + .28, 0, .70), (r + .36, 0, 1.06), .20, .15, .012)
            cross_bar(b, r + .38, 1.08, 0)
        b.sheet("UNDERLIFT KNEE", "body", rounded([(r - .22, g + .10), (r + .20, g + .10), (r + .24, g + .34), (r - .22, g + .46)], .05, 4), "side", -.16, .16, .01)
    for s in (1, -1):
        b.ram((r - .30, s * .26, .02), (r + (.02 if not work else .4), s * .22, g + (.42 if not work else .16)), .055, .35)
        b.lathe("DOUBLE WINCH", "galv", [(0, -.14), (.13, -.14), (.13, .14), (0, .14)], (L - 1.25, s * .26, dk + .30), "y", 22)
        b.sheet("WINCH CHEEK", "body", rounded([(L - 1.46, dk), (L - 1.04, dk), (L - 1.12, dk + .48), (L - 1.38, dk + .48)], .05, 4), "side", s * .42 - .012, s * .42 + .012)
        # stabilisers
        zz = -.985 if work else -.30
        b.box("STABILISER", "body", (L - .50, L - .32), (s * .78 - .08, s * .78 + .08), (-.30, SUB + .35), .012)
        b.box("STABILISER LEG", "steel", (L - .47, L - .35), (s * .78 - .055, s * .78 + .055), (zz + .06, -.28), .006)
        b.box("STABILISER FOOT", "steel", (L - .58, L - .24), (s * .78 - .16, s * .78 + .16), (zz, zz + .05), .012)
    b.sheet("WINCH CHEEK", "body", rounded([(L - 1.46, dk), (L - 1.04, dk), (L - 1.12, dk + .48), (L - 1.38, dk + .48)], .05, 4), "side", -.012, .012)
    b.box("REAR BEAM", "body", (L - .84, L - .72), (-y, y), (SUB - .12, SUB + .10), .015)
    for s in (1, -1):
        b.stripes("front", (min(s * .50, s * 1.22), max(s * .50, s * 1.22)), (SUB - .10, SUB + .08), L - .72, step=.10, lean=-s, out=-1)
        b.panel(L - 1.50, s * (y - .02), .46, "y" if s > 0 else "-y", .30, .44)
        b.box("PANEL POST", "body", (L - 1.60, L - 1.40), (s * (y - .30), s * (y - .10)) if s > 0 else (s * (y - .10), s * (y - .30)), (SUB, .68), .012)
    b.beam("LIGHT MAST", "alu", (front - .10, -1.0, 2.02), (front - .10, 1.0, 2.02), .10, .06)
    b.beam("LIGHT MAST FOOT", "alu", (front - .10, .8, 1.94), (front - .10, .8, 2.0), .06, .06, both=True)
    b.beacon(front - .10, .98, 2.05, "body_beacon", both=True)
    b.work_lamp(front - .02, .55, 2.0 + .16, "deck_work", both=True)
    b.side_markers(y + .024, SUB - .0 + .014, .5, L - 1.8)
    b.tape(.1, L - 1.6, y + .023, zt + .005, .014)
    b.tape_rear(L - .714, .3, .48, SUB)
    b.boxes = [((L - 1.55, W, zt - SUB), (-(L - 1.55) / 2, 0, (zt + SUB) / 2)), ((front, W, 1.86), (-front / 2, 0, SUB + .93)), ((BL, .4, .44), (-(p[0] + BL / 2), 0, 1.4)) if not work else ((.4, .34, .9), (-(L - .7), 0, -.3))]
    b.logo = [(s, -(front + L - 1.55) / 2, (SUB + zt) / 2, .4 * (L - 2.4), .4, y - .002) for s in (1, -1)]
    return b.done(1)


def cross_bar(b, d, z, flat):
    """The bar across with its two sleeves and forks."""
    b.beam("CROSS BAR", "yellow_hose", (d, -.92, z), (d, .92, z), .14, .13, .012)
    for s in (1, -1):
        b.box("FORK SLEEVE", "body", (d - .10, d + .10), (s * .70 - .10, s * .70 + .10), (z - .09, z + .09), .012)
        if flat:
            b.beam("FORK", "steel", (d + .08, s * .70, z), (d + .46, s * .70, z), .09, .05)
            b.box("FORK END", "steel", (d + .40, d + .47), (s * .70 - .045, s * .70 + .045), (z, z + .14), .006)
        else:
            b.beam("FORK", "steel", (d, s * .70, z + .08), (d, s * .70, z + .34), .05, .09)


def hook(b, at):
    """A swivel hook with its latch, hanging from ``at``."""
    d, y, z = at
    b.lathe("HOOK SHANK", "red_hose", [(0, 0), (.035, 0), (.05, -.05), (.05, -.10), (.028, -.12), (.028, -.17), (0, -.17)], at, "z", 14)
    a = np.radians(np.linspace(80, -205, 14 if b.close else 9))
    P = [(d + .085 * math.cos(q) * 1.0, y, z - .27 + .085 * math.sin(q)) for q in a]
    r = np.interp(np.linspace(0, 1, len(P)), [0, .5, 1], [.024, .036, .012])
    b.pipe("HOOK", "red_hose", P, r if b.near else .03, 12)
    b.beam("HOOK LATCH", "galv", (d + .03, y, z - .19), (d - .075, y, z - .245), .02, .008) if b.near else None


def tools(b, k, d0, d1, z0, z1, y0, y1):
    """What lies in a recovery truck's locker: chains on hooks, shackles, blocks, a light."""
    zs = [z0 + .02] if z1 - z0 < 1.2 else [z0 + .02, z0 + .60, z0 + 1.15]
    for q, z in enumerate(zs):
        if q:
            b.box("SHELF", "galv", (d0, d1), (y0 + .02, y1 - .02), (z - .025, z - .005), 0)
        n = max(2, int((d1 - d0) / .28))
        for j in range(n):
            d = d0 + (j + .5) * (d1 - d0) / n
            c = (j + k + q) % 4
            if c == 0:
                b.box("BLOCK", "wood", (d - .10, d + .10), (y1 - .40, y1 - .08), (z, z + .18), .008)
            elif c == 1:
                b.lathe("CHAIN", "galv", [(.03, 0), (.10, .01), (.11, .06), (.07, .11), (.03, .08)], (d, y1 - .24, z), "z", 14)
            elif c == 2:
                b.box("TOOL CASE", "red_hose", (d - .11, d + .11), (y1 - .36, y1 - .08), (z, z + .16), .02)
            else:
                b.lathe("STRAP ROLL", "yellow_hose", [(0, 0), (.09, 0), (.09, .09), (0, .09)], (d, y1 - .22, z), "z", 14)
    b.box("LOCKER LAMP", "white_lamp", (d0 + .05, d1 - .05), (y1 - .06, y1 - .04), (z1 - .03, z1 - .015), 0)


def floors_bed(v):
    return [floor(Z, .55, v.length - .36, 2.24, rails_strong(.55, v.length, 2.5, .42), 2.5)]


FLOORS = {"slide_bed": floors_bed}
LOCK = Field("doors", "Lockers", (Option("shut", "Shut", 9), Option("open", "Open", 0)))
MODULES = (
    Body("slide_bed", "Recovery, sliding bed", bed, weight=2, length=(5.0, 7.0, .05, 6.0), high=lambda v: Z + (1.52 if v.carries == "car" else 1.40), width=lambda v: 2.50, usual={"rear": ("lamps",), "left": ("side_locker",), "right": ("side_locker",)}, gives=("open", "recovery"), least=lambda v: 2.5,
         fields=(Field("carries", "Load", (Option("car", "A covered car", 5), Option("crate", "A machine in its crate", 2), Option("none", "Empty", 4))), Field("style", "Bed", (Option("alu", "Aluminium", 6), Option("steel", "Steel, painted", 4))),
                 Field("pose", "Bed stands", (Option("road", "On the truck", 9), Option("down", "Down to the road", 0)))), mass=lambda v: 1.0 + .22 * v.bed, asks=("bed", "frame_z")),
    Body("heavy_recovery", "Recovery, boom and underlift", heavy, weight=1, length=(5.6, 7.4, .05, 6.4), high=lambda v: 2.05 + .17, width=lambda v: 2.50, usual={"rear": ("lamps",)}, gives=("open", "recovery"), least=lambda v: 3.0,
         fields=(Field("pose", "Stands", (Option("road", "On the road", 9), Option("work", "At work", 0))), LOCK), mass=lambda v: 4.0 + .75 * v.bed, asks=("bed",)),
)
