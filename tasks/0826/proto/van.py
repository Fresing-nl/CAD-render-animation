"""An invented large delivery van (way A). 5.95 m long, 2.02 m wide, 2.55 m high, wheelbase 3.66 m."""
import math
import numpy as np
from kit import *

WB, R = 3.66, 0.345
RX = -WB


def lerp(x, xs, ys):
    return float(np.interp(x, xs, ys))


# side view: the line of the top edge (bonnet edge, A-pillar, roof edge) and the half width along the length
TOPX = [-4.95, -4.80, -3.6, -1.6, -0.62, -0.45, 0.10, 0.42, 0.52, 0.80, 0.94]
TOPZ = [2.40, 2.46, 2.49, 2.49, 2.43, 2.36, 1.72, 1.33, 1.235, 1.10, 0.98]
XS = [-4.95, -4.88, -4.55, -3.6, -2.6, -1.6, -1.05, -0.62, -0.30, 0.06, 0.40, 0.58, 0.78, 0.92, 0.965]
YF = [0.0, 0.40, 0.74, 0.93, 1.0]                        # across: middle … corner
ROW = [0.30, 0.36, 0.55, 0.80, 1.02]                     # fixed rows; above them the rows share what is left
UP = [0.12, 0.45, 0.80, 0.955, 1.0]


FLAT = [False]                                           # the "without body curve" test: straight panels


def half(x, z, zt):
    if FLAT[0]:
        return 1.0
    plan = lerp(x, [-4.95, -4.88, -4.5, -3, -0.5, 0.2, 0.6, 0.85, 0.965], [0.945, .985, 1.0, 1.01, 1.01, .99, .945, .85, .77])
    s = np.interp(z, [0.30, 0.36, 0.55, 0.80, 1.05, 1.30, 1.9, 2.3, 2.5], [.955, .985, 1.0, 1.0, .992, .975, .93, .895, .86])
    if x > -0.62:                                        # the pillar leans in with the screen
        k = (zt - z) / max(zt - 1.02, 1e-3)
        s -= 0.05 * lerp(x, [-0.62, -0.2, 0.4], [0, .5, 1]) * float(np.clip(1 - k, 0, 1)) * (z > 1.02)
    return plan * float(s)


def cage():
    J = [-f for f in YF[::-1]][:-1] + YF
    ni, nj, nk = len(XS), len(J), len(ROW) + len(UP)

    def pos(i, j, k):
        x, f = XS[i], J[j]
        zt = lerp(x, TOPX, TOPZ)
        if k < len(ROW):
            z = min(ROW[k], ROW[0] + (zt - ROW[0]) * (0.02 + 0.9 * (ROW[k] - ROW[0]) / (ROW[-1] - ROW[0]))) if x > 0.7 else ROW[k]
        else:
            z0 = ROW[-1] if x <= 0.7 else ROW[0] + (zt - ROW[0]) * 0.92
            z = z0 + (zt - z0) * UP[k - len(ROW)]
        a = 1.0 if FLAT[0] else abs(f)
        y = f * half(x, z, zt)
        if i == ni - 1:                                   # the front: bowed in plan, leaning back above the bumper
            x = 0.965 + 0.0 + 0.20 * (1 - a ** 2.2) - 0.24 * max(0, (z - 0.62)) ** 1.35 + 0.015 * (z < 0.34)
            if z < 0.36:
                x -= 0.05
        elif i == 0:
            x = -4.95 - 0.04 * (1 - a ** 3) + 0.05 * max(0, z - 1.1) ** 1.5
        if k == nk - 1:                                   # the lid: bonnet, screen, roof
            crown = lerp(XS[i], [-4.95, -4.5, -1, -0.5, 0.0, 0.42, 0.6, 0.97], [.05, .07, .07, .06, .0, .02, .055, .05])
            bow = lerp(XS[i], [-1.0, -0.62, -0.3, 0.3, 0.45, 0.6, 0.97], [0, .05, .13, .19, .15, .06, .0])
            z = z + crown * (1 - a ** 2.2)
            if i < ni - 1 and i > 0:
                x += bow * (1 - a ** 2.2)
        return x, y, z
    V, F, idx = box_cage(ni, nj, nk, pos)
    return V, F, idx, (ni, nj, nk)


# ------------------------------------------------------------------------------------------------- the panels
ARCH, AZ = .425, .345
SWAGE = 1.215
PRESS = [(-2.28, 1.28, -1.24, 2.10), (-4.70, 1.28, -2.46, 2.10)]          # pressed-in fields of the cargo side (x0, z0, x1, z1)
RIBS = [-.54, -.18, .18, .54]


def height(P):
    h = np.zeros(len(P))
    side = np.abs(P[:, 1]) > .7
    for x0, z0, x1, z1 in PRESS:
        d = rect_sd(P[:, 0], P[:, 2], x0, z0, x1, z1, .09)
        h -= np.where(side, .009 * smoothstep(-d / .032), 0)
    h += np.where(side & (P[:, 0] < .5), .007 * smoothstep((SWAGE - P[:, 2]) / .045) * smoothstep((P[:, 2] - .70) / .3), 0)      # the waist line
    roof = (P[:, 2] > 2.44) & (P[:, 0] < -1.0)
    for y in RIBS:
        d = rect_sd(P[:, 0], P[:, 1], -4.72, y - .045, -1.15, y + .045, .044)
        h += np.where(roof, .010 * smoothstep(-d / .022), 0)
    return h


def scores():
    out = []
    for x0, z0, x1, z1 in PRESS:
        o = rect(x0, z0, x1, z1, .09, 5)
        for off in (0, -.012, -.022, -.032):
            for s in (1, -1):
                out.append(cutter(o, SIDE, .7 if s > 0 else -1.2, 1.2 if s > 0 else -.7)(off))
    for z0, z1 in ((SWAGE - .045, SWAGE), (SWAGE - .03, SWAGE - .015)):
        out.append(cutter(rect(-5.2, z0, .5, z1, 0), SIDE, -1.3, 1.3)(0))
    for y in RIBS:
        o = rect(-4.72, y - .045, -1.15, y + .045, .044, 4)
        for off in (0, -.011, -.022):
            out.append(cutter(o, TOP, 2.42, 2.8)(off))
    return out


def arch(x, r, down=.0):
    a = np.radians(np.linspace(-0, 180, 40))
    return np.concatenate([np.stack([x + r * np.cos(a), AZ + r * np.sin(a)], 1), [(x - r, down), (x + r, down)]])


def build(near=True, **kw):
    LEVEL[0] = "near" if near else "light"
    out, S = make(near, **kw)
    LEVEL[0] = "near"
    return (within(out, 60000) if near else within(light_only(out), 6000)), S


def make(near=True, doors_open=False, plate="FR-826-V", light_bar_on=False):
    V, F, idx, n = cage()
    S = Skin(V, F, solid=3 if near else 2, master=4, tol=.003 if near else .012, height=height if near else None, scores=scores() if near else (), ratio=.34 if near else .25, lips=near)
    out = S.parts
    r = .0025
    S.doors, S.door = doors_open, None
    # ---- wheel arches: open, with a black flared trim
    for x in (0, RX):
        S.cut("ARCH", both(arch(x, ARCH), SIDE, .45, 1.3), "body", gap=0, keep=False, lip=False)
    for x in (0, RX):
        S.cut("ARCH TRIM", both(arch(x, ARCH + .055), SIDE, .45, 1.3), "black", gap=.002, r=.004, depth=.02, lift=.009)
    # ---- glass: a clear middle in a black-edged pane
    ws = rounded([(-.845, 1.335), (0, 1.300), (.845, 1.335), (.775, 2.21), (.66, 2.315), (0, 2.355), (-.66, 2.315), (-.775, 2.21)], [.07, 0, .07, .05, .08, 0, .08, .05], 6)
    wi = rounded([(-.785, 1.425), (0, 1.395), (.785, 1.425), (.715, 2.17), (.60, 2.245), (0, 2.285), (-.60, 2.245), (-.715, 2.17)], [.08, 0, .08, .05, .1, 0, .1, .05], 6)
    fw = (-1.05, 1.3)
    S.cut("WINDSCREEN", cutter(wi, FRONT, *fw), "glass", gap=0, lip=False, lift=-.002)
    S.cut("WINDSCREEN EDGE", cutter(ws, FRONT, *fw), "frit", gap=.005, r=.0012, depth=.004, lift=-.002)
    dg = rounded([(-1.03, 1.30), (.12, 1.255), (.115, 1.335), (-.505, 2.085), (-1.03, 2.115)], [.05, .02, .03, .10, .05], 6)
    di = rounded([(-.995, 1.335), (-.02, 1.300), (-.525, 2.045), (-.995, 2.075)], [.05, .02, .10, .05], 6)
    S.cut("DOOR GLASS", both(di, SIDE, .5, 1.3), "glass", gap=0, lip=False, lift=-.003)
    S.cut("DOOR GLASS EDGE", both(dg, SIDE, .5, 1.3), "frit", gap=.005, r=.0012, depth=.004, lift=-.003)
    # ---- the front door follows the wheel arch
    a = np.radians(np.linspace(62, 172, 16))
    ra = ARCH + .078
    door = [(.215, 1.05), (.215, 1.235), (.165, 1.395), (-.475, 2.165), (-1.085, 2.195), (-1.085, .42), (-.497, .42)]
    door = np.concatenate([rounded(door + [(ra * math.cos(math.radians(172)), AZ + ra * math.sin(math.radians(172)))], [.0, .04, .05, .12, .06, .05, 0, 0], 6),
                           [(ra * math.cos(t), AZ + ra * math.sin(t)) for t in a[::-1]]])
    strip = [rect(-1.079, .575, -.40, .665, .012, 2), rect(-RX * -1 + ARCH + .06 + .0, .575, -1.091, .665, .012, 2), rect(-4.80, .575, RX - ARCH - .065, .665, .012, 2)]
    for q, s in enumerate(strip):
        S.cut("RUB STRIP", both(s, SIDE, .5, 1.3), "black", gap=0, r=.004, depth=.012, lift=.012)
    S.door = door
    S.cut("FRONT DOOR", both(door, SIDE, .45, 1.3), "body", gap=.005, r=r, depth=.016)
    # ---- sliding door on the right, its rail; fuel flap on the left
    S.cut("SLIDING DOOR", cutter(rounded([(-2.40, .43), (-1.10, .43), (-1.10, 2.235), (-2.40, 2.235)], .07, 5), SIDE, -1.3, -.45), "body", gap=.005, r=r, depth=.016, ratio=.62)
    S.cut("DOOR RAIL", cutter(rect(-4.55, 1.150, -2.44, 1.185, .008, 2), SIDE, -1.3, -.45), "dark", gap=.003, r=.002, depth=.012, lift=-.010)
    S.cut("FUEL FLAP", cutter(rect(-1.40, .86, -1.22, 1.06, .03, 4), SIDE, .45, 1.3), "body", gap=.004, r=.002, depth=.012)
    # ---- the back: two doors, windows, lamps round the corner, bumper
    fr = (-5.3, -4.72)
    for s in (1, -1):
        g = rounded([(s * .12, 1.36), (s * .70, 1.36), (s * .66, 2.06), (s * .12, 2.06)], .06, 6)
        gi = rounded([(s * .155, 1.395), (s * .660, 1.395), (s * .622, 2.025), (s * .155, 2.025)], .06, 6)
        S.cut("REAR GLASS", cutter(gi, FRONT, *fr), "glass", gap=0, lip=False, lift=-.002)
        S.cut("REAR GLASS EDGE", cutter(g, FRONT, *fr), "frit", gap=.004, r=.0012, depth=.004, lift=-.002)
    tl = rounded([(.868, .82), (1.2, .82), (1.2, 1.50), (.838, 1.50)], [.03, 0, 0, .03], 4)
    lens = [("lens_red", .82, 1.04), ("lens_white", 1.04, 1.15), ("lens_amber", 1.15, 1.27), ("lens_red", 1.27, 1.50)]
    fl = (-5.3, -4.835)
    tcut = lambda o: (lambda off=0.0, c=cutter(o, FRONT, *fl): c(off) + c(off).mirror([0, 1, 0]))
    for m, z0, z1 in lens:
        o = np.array([(.80, z0), (1.2, z0), (1.2, z1), (.80, z1)])
        cs = cross(o) ^ cross(tl).offset(-.012, m3.JoinType.Round, 2.0, 24)
        o2 = np.asarray(cs.to_polygons()[0])
        S.cut("TAIL LAMP", tcut(o2), m, gap=.0015, r=.0015, depth=.01, lift=.003)
    S.cut("TAIL LAMP RIM", tcut(tl), "gloss", gap=.004, r=.002, depth=.01)
    for s in (1, -1):
        S.cut("REAR DOOR", cutter(rounded([(0 + s * .0025, .56), (s * .835, .56), (s * .805, 2.27), (s * .60, 2.36), (s * .0025, 2.38)], [.01, .05, .07, .10, .01], 5), FRONT, *fr), "body", gap=.005, r=r, depth=.016)
    S.cut("REAR BUMPER", cutter(np.array([(-1.2, .1), (1.2, .1), (1.2, .545), (-1.2, .545)]), FRONT, -5.3, RX - ARCH - .05), "black", gap=.005, r=.006, depth=.02, lift=.012)
    # ---- the front: lamps, grille, bonnet, bumper
    hl = rounded([(.520, .800), (.80, .725), (1.03, .735), (1.03, .925), (.905, .938), (.60, .900)], [.03, .06, .02, .02, .05, .06], 6)
    ff = (.52, 1.4)
    S.cut("HEAD LAMP COVER", both2(hl, *ff), "clear", gap=.005, r=.0018, depth=.008)
    gr = rounded([(-.485, .725), (.485, .725), (.565, .890), (0, .912), (-.565, .890)], [.05, .05, .04, 0, .04], 6)
    S.cut("GRILLE", cutter(gr, FRONT, *ff), "gloss", gap=.004, keep=False)
    lo = rounded([(-.56, .375), (.56, .375), (.62, .515), (-.62, .515)], .035, 5)
    S.cut("INTAKE", cutter(lo, FRONT, *ff), "gloss", gap=.004, keep=False)
    fg = rounded([(.71, .40), (.90, .42), (.90, .51), (.71, .515)], .025, 5)
    S.cut("FOG LAMP", both2(fg, *ff), "gloss", gap=.004, keep=False)
    bt = [(0.60, -.82), (.60, .82), (.95, .83), (1.3, .70), (1.3, -.70), (.95, -.83)]
    bonnet = rounded([(.525, -.80), (.60, -.45), (.625, 0), (.60, .45), (.525, .80), (1.3, .74), (1.3, -.74)], [.03, 0, 0, 0, .03, 0, 0], 6)
    S.cut("BONNET", cutter(bonnet, TOP, .950, 1.6), "body", gap=.005, r=r, depth=.016)
    cowl = rounded([(.33, -.86), (.50, -.45), (.545, 0), (.50, .45), (.33, .86), (.515, .84), (.60, .45), (.62, 0), (.60, -.45), (.515, -.84)], [.02, 0, 0, 0, .02, .02, 0, 0, 0, .02], 4)
    S.cut("COWL", cutter(cowl, TOP, 1.12, 1.6), "black", gap=.004, r=.002, depth=.012, lift=-.004)
    bump = np.array([(-1.2, .1), (1.2, .1), (1.2, .665), (.60, .665), (.52, .690), (-.52, .690), (-.60, .665), (-1.2, .665)])
    S.cut("FRONT BUMPER", cutter(rounded(bump, [0, 0, 0, .04, .04, .04, .04, 0], 4), FRONT, ARCH + .05, 1.4), "black", gap=.005, r=.004, depth=.02, lift=.003)
    S.rest("BODY", "body", r=r, depth=.022, ratio=.62)
    if near:
        inside(S, out)
    fit(S, out, near, hl, gr, lo, fg, plate)
    out += wheels_of(near)
    if light_bar_on:
        out += beacon_bar(S)
    if doors_open:
        out[:] = split_doors(out, DOORS)
    return out, S


def both2(outline, w0, w1):
    one = cutter(outline, FRONT, w0, w1)
    return lambda off=0.0: one(off) + one(off).mirror([0, 1, 0])


# doors: the parts that go with each, its side, where along the van, the hinge's place and axis, how far it opens
DOOR = ["FRONT DOOR", "DOOR GLASS", "DOOR HANDLE", "HANDLE POCKET", "MIRROR", "DOOR LINING"]
DOORS = {"door_fl": (DOOR, 1, (-1.09, .5), (.195, .955, 0), "z", 62), "door_fr": (DOOR, -1, (-1.09, .5), (.195, -.955, 0), "z", -62),
         "door_slide": (["SLIDING DOOR", "HANDLE POCKET", "DOOR HANDLE"], -1, (-2.5, -1.1), (-1.75, -.98, 0), "slide", (-1.22, -.085, 0)),
         "door_rl": (["REAR DOOR", "REAR GLASS", "HINGE", "NUMBER PLATE", "PLATE LAMP", "LETTERS", "DOOR LINING"], 1, (-9, -4), (-4.935, .845, 0), "z", -100), "door_rr": (["REAR DOOR", "REAR GLASS", "HINGE", "DOOR HANDLE", "HANDLE POCKET", "DOOR LINING"], -1, (-9, -4), (-4.935, -.845, 0), "z", 100)}


def linings_of(S, C, M):
    d = S.door
    return linings(C, M, {"door_fl": cutter(d, SIDE, .45, 1.3), "door_fr": cutter(d, SIDE, -1.3, -.45), "door_slide": cutter(rect(-2.40, .43, -1.10, 2.235, .07), SIDE, -1.3, -.45),
                          "rear": cutter(rect(-.83, .58, .83, 2.26, .05), FRONT, -5.3, -4.72)}, .042)


def inside(S, out):
    """What shows through gaps and glass: a dark inner shell 20 mm in, floor, dash, seats, bulkhead."""
    win = [both(rect(-1.06, 1.27, .16, 2.12, .05), SIDE, .4, 1.3)(), cutter(rounded([(-.87, 1.31), (.87, 1.31), (.72, 2.36), (-.72, 2.36)], .05), FRONT, -1.05, 1.3)(),
           both(rounded([(.10, 1.33), (.72, 1.33), (.68, 2.09), (.10, 2.09)], .05), FRONT, -5.3, -4.72)()] + [both(arch(x, ARCH - .002), SIDE, .45, 1.3)() for x in (0, RX)]
    win += [cutter(np.array([(-1.2, .1), (1.2, .1), (1.2, 1.02), (-1.2, 1.02)]), FRONT, .40, 1.5)()]
    C = S.coarse(.012 if S.lips else .05)
    M = C.solid
    for w in win:
        M = M - w
    if S.doors:
        M, more = linings_of(S, C, M)
        out += more
        out.append(rbox("CARGO FLOOR", "wood", (3.62, 1.72, .03), (-3.05, 0, .60), .004, 1))
    V, T = C.surface(M)
    N = S.normals(V)
    out.append(Part("INNER SHELL", "interior", V - N * .026, T, N))
    out += inside_shared(out)


def inside_shared(out):
    P = [rbox("FLOOR", "interior", (2.1, 1.8, .03), (-.25, 0, .60), .005, 1), rbox("BULKHEAD", "headliner", (.03, 1.78, 1.70), (-1.20, 0, 1.45), .005, 1)]

    def bend(V):
        V = V.copy()
        V[:, 0] += .16 * (1 - (V[:, 1] / .88) ** 2) + np.where(V[:, 2] > 0, -.10 * (V[:, 2] > .05), 0)
        return V
    P.append(rbox("DASHBOARD", "interior", (.50, 1.76, .34), (.18, 0, 1.10), .06, 3, taper=None))
    P.append(rbox("INSTRUMENTS", "dark", (.20, .42, .12), (-.02, .46, 1.28), .04, 2))
    P.append(rbox("CONSOLE", "dark", (.16, .34, .30), (-.09, 0, 1.08), .04, 2))
    for y in (.46, -.24, -.62):
        P += [p.moved(t=(-.72, y, .62)) for p in seat(w=.50 if y > 0 else .40)]
    c, s = math.cos(-.75), math.sin(-.75)
    P += [p.moved([[c, 0, s], [0, 1, 0], [-s, 0, c]], (-.20, .46, 1.24)) for p in steering(.19)]
    P.append(tube("STEERING COLUMN", "dark", [(-.17, .46, 1.21), (.10, .46, 1.0)], .035, 8))
    return P


def fit(S, out, near, hl, gr, lo, fg, plate_text):
    """Everything screwed on."""
    # ---- lamps
    L = [lamp_well(S, "HEAD LAMP", hl, 1, .10)]
    for y, z, rr in ((.655, .828, .046), (.785, .820, .050)):
        P, N = front_line(S, [(y, z)])
        L += bowl("HEAD LAMP", P[0] + [-.045 - .02, 0, 0], rr, .045, 1, True, near)
    P, N = front_line(S, [(.895, .800)])
    L += [facing(p, 1) for p in bowl("INDICATOR", P[0] + [-.05, -.012, 0], .030, .03, 1, False, near)]
    if near:
        L.append(light_bar(S, "DAY LIGHT", [(y, z - .020) for y, z in [(.585, .868), (.65, .894), (.75, .908), (.85, .917), (.915, .912), (.935, .88), (.938, .82)]], .0075, .016))
        L.append(light_bar(S, "DAY LIGHT", [(y, z) for y, z in [(.56, .803), (.68, .772), (.78, .752)]], .0045, .02, "chrome"))
    L.append(lamp_well(S, "FOG LAMP", fg, 1, .05, inset=.0))
    P, N = front_line(S, [(.79, .46)])
    L += bowl("FOG LAMP", P[0] + [-.03, 0, 0], .034, .035, 1, True, near)
    out += L + [p.mirrored() for p in L]
    # ---- grille: a dark box, slats that follow the front
    from common import inset_loop
    for nm, o, zs, d in (("GRILLE", gr, np.linspace(.752, .880, 5), .05), ("INTAKE", lo, np.linspace(.402, .492, 4), .05)):
        out.append(lamp_well(S, nm, o, 1, d, "dark", inset=0, back=.98))
        ring, nn = front_line(S, resample(inset_loop(o, -.001), 72 if near else 20))
        out.append(bar(nm + " FRAME", "gloss" if nm == "GRILLE" else "black", ring, [(-.012, -.006), (.004, -.006), (.006, 0), (.002, .010), (-.012, .012)], nn, closed=True))
        ins = cross(o)
        for z in zs:
            w = 0
            for y in np.linspace(0, .7, 141):
                if not (ins ^ cross(rect(y - .001, z - .001, y + .001, z + .001, 0))).is_empty():
                    w = y
            P, N = front_line(S, [(y, z) for y in np.linspace(-w, w, 15 if near else 5)])
            out.append(bar(nm + " SLAT", "gloss" if nm == "GRILLE" else "black", P - N * .012, [(-.018, -.0065), (.002, -.0085), (.006, -.003), (.006, .003), (.002, .0085), (-.018, .0065)], N))
    # an invented mark: two bars in a ring – no maker's
    P, N = front_line(S, [(0, .822)])
    x, z = np.array([0, 1., 0]), np.cross(N[0], [0, 1., 0])
    Rm = np.stack([x, -z if z[2] < 0 else z, N[0]], 1)
    out.append(plate("BADGE", "chrome", rounded([(-.058, -.030), (.058, -.030), (.075, 0), (.058, .030), (-.058, .030), (-.075, 0)], .008, 3), TOP, .0, .016, .003, holes=[rect(-.040, -.014, .040, -.003, .002, 2), rect(-.040, .003, .040, .014, .002, 2)]).moved(Rm, P[0]))
    out.append(plate("BADGE", "gloss", rounded([(-.056, -.028), (.056, -.028), (.072, 0), (.056, .028), (-.056, .028), (-.072, 0)], .008, 3), TOP, -.004, .008).moved(Rm, P[0]))
    # ---- plates
    P, N = front_line(S, [(0, .595)])
    out += number_plate(P[0] + N[0] * .012, N[0], plate_text, near)
    P, N = back_line(S, [(.42, .92)])
    out += number_plate(P[0] + N[0] * .004, N[0], plate_text, near)
    P, N = back_line(S, [(.42, 1.0)])
    out.append(rbox("PLATE LAMP", "black", (.03, .56, .035), P[0] + N[0] * .012, .01, 2))
    # ---- door handles in their pockets, hinges, rail, mirrors
    H = []
    for x, z, side in ((-.96, 1.13, 1), (-.96, 1.13, -1), (-1.24, 1.13, -1)):
        P, N = side_line(S, [(x, z), (x - .07, z), (x + .07, z)], 3 * side)
        H.append(bar("DOOR HANDLE", "black", [P[1] + N[1] * .004, P[1] * .7 + P[0] * .3 + N[0] * .030, P[0] * .5 + P[1] * .5 + N[0] * .036, P[0] + N[0] * .038, P[0] * .5 + P[2] * .5 + N[0] * .036, P[2] * .7 + P[0] * .3 + N[0] * .030, P[2] + N[2] * .004],
                     [(-.007, -.014), (.005, -.014), (.008, -.006), (.008, .006), (.005, .014), (-.007, .014)], N[0]))
        H.append(dress(S, "HANDLE POCKET", "gloss", P[0] - N[0] * .002, N[0], (.135, .046, .006), .003))
    P, N = back_line(S, [(-.06, 1.12)])
    H.append(dress(S, "DOOR HANDLE", "black", P[0] + N[0] * .012, N[0], (.05, .22, .03), .012))
    for s in (1, -1):
        for z in (.78, 1.62, 2.12):
            P, N = back_line(S, [(s * (.842 - .02 * (z > 2)), z)])
            H.append(rbox("HINGE", "body", (.05, .06, .075), P[0] + [-.006, 0, 0], .012, 1))
    out += H
    for s in (1, -1):
        m = [p.moved(np.diag([1, 1, 1]), (.10, .985, 1.45)) for p in mirror(.36, .235, .15, "black", near)]
        m.append(bar("MIRROR ARM", "black", [(.06, .90, 1.30), (.075, .97, 1.31), (.10, 1.06, 1.33)], rounded([(-.045, -.022), (.045, -.022), (.045, .022), (-.045, .022)], .018, 3), [0, 0, 1.0]))
        P, N = side_line(S, [(.10, 1.45)])
        a = (P[0] if len(P) else np.array([.1, 1.12, 1.45]))
        m.append(rbox("MIRROR INDICATOR", "reflex_amber", (.006, .12, .018), (.198, 1.105, 1.50), .003, 1))
        out += m if s > 0 else [p.mirrored() for p in m]
    # ---- wipers, washers, aerial, roof lamps, mud flaps
    if near:
        out += wiper(S, (.60, 1.315), (.18, 1.392), ((.52, 1.40), (-.14, 1.385))) + wiper(S, (-.10, 1.300), (-.50, 1.395), ((-.20, 1.392), (-.80, 1.445)))
        out.append(tube("AERIAL", "black", [(-.75, .0, 2.545), (-.80, 0, 2.60), (-.95, 0, 2.72)], [.012, .005, .003], 6))
        for y in (-.45, .45):
            P, N = front_line(S, [(y, .62)])
            out.append(dress(S, "PARK SENSOR", "gloss", P[0] + N[0] * .003, N[0], (.020, .020, .004), .002))
    P, N = back_line(S, [(0, 2.44)])
    if len(P):
        out.append(rbox("STOP LAMP", "lens_red", (.02, .30, .022), P[0], .006, 1))
    for x in (0, RX):
        for s in (1, -1):
            f = fender_liner(x, AZ, ARCH + .004, .56, .975, n=28 if near else 10)
            out.append(f if s > 0 else f.mirrored())
            out.append(rbox("MUD FLAP", "black", (.008, .24, .27), (x - ARCH + .015, s * .86, .30), .003, 1))
    under(out, near)


def under(out, near):
    out.append(rbox("UNDERSIDE", "dark", (5.55, 1.10, .02), (-1.98, 0, .355), .004, 1))
    out.append(rbox("UNDERSIDE", "dark", (.40, 1.50, .02), (.62, 0, .335), .004, 1).moved(t=(0, 0, 0)))
    out.append(rbox("UNDERSIDE", "dark", (2.70, 1.84, .02), (-1.83, 0, .335), .004, 1))
    out.append(rbox("UNDERSIDE", "dark", (.78, 1.84, .02), (-4.50, 0, .335), .004, 1))
    out.append(tube("REAR AXLE", "chassis", [(RX, -.72, AZ), (RX, .72, AZ)], .042, 10))
    out.append(tube("FRONT AXLE", "chassis", [(0, -.72, AZ - .06), (0, .72, AZ - .06)], .035, 8))
    if near:
        out.append(revolve("DIFFERENTIAL", "castiron", [(0, -.15), (.09, -.12), (.14, 0), (.09, .12), (0, .15)], 16).moved(t=(RX, 0, AZ)))
        out.append(tube("DRIVE SHAFT", "chassis", [(-.9, 0, .30), (RX + .1, 0, AZ)], .035, 10))
        out.append(tube("EXHAUST", "steel", [(-.6, -.35, .27), (-2.3, -.38, .27), (-2.9, -.42, .30), (-3.2, -.45, .42), (-4.0, -.45, .42), (-4.4, -.55, .29), (-4.93, -.60, .28)], .030, 10, spline=5))
        out.append(rbox("SILENCER", "steel", (.62, .26, .15), (-2.0, -.38, .26), .06, 3))
        for s in (1, -1):
            out.append(bar("LEAF SPRING", "chassis", [(RX + d, s * .52, AZ - .08 + .10 * (d / .7) ** 2) for d in np.linspace(-.7, .7, 9)], [(-.012, -.035), (.012, -.035), (.012, .035), (-.012, .035)], [0, 0, 1.0]))
        out.append(rbox("TANK", "dark", (.85, .50, .16), (-1.75, .50, .27), .05, 2))


def wheels_of(near):
    W = wheels
    w = W.steel_van(.2032, .235, near)
    t = W.tyre(.356, .235, .2032 + .012, 32 if near else 12, near)
    out = []
    for nm, x, s in (("wheel_fl", 0, 1), ("wheel_fr", 0, -1), ("wheel_rl", RX, 1), ("wheel_rr", RX, -1)):
        for p in [t] + w:
            q = p.moved(t=(x, .872, AZ), node=nm)
            out.append(q if s > 0 else q.mirrored(node=nm))
    return out


AXLES = [(0, .87, .356), (0, -.87, .356), (RX, .87, .356), (RX, -.87, .356)]


def beacon_bar(S):
    out = [rbox("LIGHT BAR", "black", (.24, 1.30, .05), (-.95, 0, 2.60), .02, 2)]
    for s in (1, -1):
        out.append(rbox("LIGHT BAR", "lens_amber", (.22, .42, .075), (-.95, s * .42, 2.655), .03, 3))
        out.append(rbox("LIGHT BAR FOOT", "black", (.10, .08, .08), (-.95, s * .5, 2.555), .015, 1))
    return out


from common import *  # noqa: E402
import wheels  # noqa: E402
from wheels import fender_liner  # noqa: E402
VIEWS = {"q": ((4.3, 3.6, 1.65), (-.9, 0.1, 1.05), 32), "s": ((-1.9, 13, 1.5), (-1.9, 0, 1.2), 70), "f": ((9, 0.6, 1.4), (0, 0, 1.2), 90),
         "r": ((-8.2, 4.2, 1.8), (-3.0, 0, 1.1), 36), "lamp": ((2.3, 1.5, 1.05), (.95, .62, .78), 60), "wheel": ((.9, 2.6, .8), (-.1, .9, .6), 50), "t": ((3, -5, 6), (-2, 0, 1.6), 38)}
FAR = ([], [(x, y * .872, .356, .22) for x in (0, RX) for y in (1, -1)])
