"""The large delivery van (task 0836b; study 0826's, its nose and bumper corrected against a drawing; 0836e adds more vans).

Our own design. 5.98 m long, 2.04 m wide, 2.50 m high, wheelbase 3.64 m: the sizes of a common large van with a long wheelbase and a
high roof (``tasks/0826/REFERENCES.md``).
"""
from __future__ import annotations

import math

import numpy as np

from ..lamps import mirrored
from . import wheels
from .kit import *  # noqa: F401,F403
from .kit import LEVEL, Part, m3
from .parts import *  # noqa: F401,F403
from .parts import Lamp
from .spec import Field, Kind, Option, Size
from .wheels import fender_liner

WB, R = 3.64, 0.345
RX = -WB


def lerp(x, xs, ys):
    return float(np.interp(x, xs, ys))


# side view: the line of the top edge (bonnet edge, A-pillar, roof edge) and the half width along the length
TOPX = [-4.88, -4.72, -3.6, -1.75, -1.30, -0.97, -0.70, -0.35, -0.05, 0.03, 0.20, 0.42, 0.60, 0.72]
TOPZ = [2.35, 2.40, 2.425, 2.445, 2.41, 2.27, 2.05, 1.72, 1.43, 1.39, 1.285, 1.158, 1.075, 1.005]
XS = [-4.88, -4.81, -4.50, -3.6, -2.6, -1.75, -1.30, -0.97, -0.70, -0.35, -0.05, 0.03, 0.20, 0.42, 0.60, 0.72]
BOW = [0, 0, 0, 0, 0, 0, .04, .08, .12, .15, .18, .18, .20, .22, .25, 0]                  # how far the middle stands ahead of the edge
CROWN = [.05, .06, .06, .06, .06, .06, .05, .035, .03, .02, .005, .015, .06, .08, .045, .045]      # … and above it
YF = [0.0, 0.40, 0.74, 0.93, 1.0]                        # across: middle … corner
ROW = [0.26, 0.32, 0.55, 0.80, 1.02]                     # fixed rows; above them the rows share what is left
UP = [0.12, 0.45, 0.80, 0.955, 1.0]


def half(x, z, zt):
    plan = lerp(x, [-4.88, -4.81, -4.45, -3, -0.7, -0.05, 0.3, 0.6, 0.72], [.905, .945, .995, 1.018, 1.018, 1.01, .985, .945, .915])
    s = np.interp(z, [.26, .32, .55, .80, 1.05, 1.30, 1.7, 2.05, 2.34, 2.5], [.955, .985, 1.0, 1.0, .993, .966, .914, .873, .828, .78])
    if x > -0.70:                                        # the pillar leans in with the screen
        k = (zt - z) / max(zt - 1.02, 1e-3)
        s -= 0.04 * lerp(x, [-0.70, -0.4, 0.1], [0, .5, 1]) * float(np.clip(1 - k, 0, 1)) * (z > 1.02)
    return plan * float(s)


def cage():
    J = [-f for f in YF[::-1]][:-1] + YF
    ni, nj, nk = len(XS), len(J), len(ROW) + len(UP)

    def pos(i, j, k):
        x, f = XS[i], J[j]
        zt = lerp(x, TOPX, TOPZ)
        if k < len(ROW):
            z = min(ROW[k], ROW[0] + (zt - ROW[0]) * (0.02 + 0.9 * (ROW[k] - ROW[0]) / (ROW[-1] - ROW[0]))) if x > 0.5 else ROW[k]
        else:
            z0 = ROW[-1] if x <= 0.5 else ROW[0] + (zt - ROW[0]) * 0.92
            z = z0 + (zt - z0) * UP[k - len(ROW)]
        a = abs(f)
        y = f * half(x, z, zt)
        if i == ni - 1:                                   # the front: bowed in plan, leaning back above the bumper
            x = 0.718 + 0.28 * (1 - a ** 2.6) - 1.5 * max(0, z - 0.80) ** 1.9 + 0.040 * min(1, max(0, .52 - z) / .10)
        elif i == 0:
            x = -4.88 - 0.04 * (1 - a ** 3) + 0.05 * max(0, z - 1.1) ** 1.5 - .055 * float(np.clip((.62 - z) / .15, 0, 1))
        if k == nk - 1:                                   # the lid: bonnet, screen, roof
            z = z + CROWN[i] * (1 - a ** 2.4)
            if 0 < i < ni - 1:
                x += BOW[i] * (1 - a ** 2.2)
        return x, y, z
    V, F, idx = box_cage(ni, nj, nk, pos)
    return V, F, idx, (ni, nj, nk)


# ------------------------------------------------------------------------------------------------- the panels
ARCH, AZ = .425, .345
SWAGE = 1.215
PRESS = [(-2.70, 1.32, -1.60, 2.03), (-4.58, 1.32, -2.95, 2.03)]          # pressed-in fields of the cargo side (x0, z0, x1, z1)
RIBS = [-.54, -.18, .18, .54]


def height(P):
    h = np.zeros(len(P))
    side = np.abs(P[:, 1]) > .7
    for x0, z0, x1, z1 in PRESS:
        d = rect_sd(P[:, 0], P[:, 2], x0, z0, x1, z1, .09)
        h -= np.where(side, .009 * smoothstep(-d / .032), 0)
    h += np.where(side, .007 * smoothstep((SWAGE - P[:, 2]) / .045) * smoothstep((P[:, 2] - .70) / .3) * smoothstep((.42 - P[:, 0]) / .6), 0)      # the waist line
    roof = (P[:, 2] > 2.36) & (P[:, 0] < -1.3)
    for y in RIBS:
        d = rect_sd(P[:, 0], P[:, 1], -4.62, y - .045, -1.50, y + .045, .044)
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
        o = rect(-4.62, y - .045, -1.50, y + .045, .044, 4)
        for off in (0, -.011, -.022):
            out.append(cutter(o, TOP, 2.30, 2.8)(off))
    return out


def arch(x, r, down=.0):
    a = np.radians(np.linspace(-0, 180, 40))
    return np.concatenate([np.stack([x + r * np.cos(a), AZ + r * np.sin(a)], 1), [(x - r, down), (x + r, down)]])


def make(sp: dict, level: str = "near", split: bool = False) -> Model:
    """The van of ``sp`` (a whole spec). ``split``: every door is a part of its own, closed; else the doors of ``sp`` stand open."""
    near = level == "near"
    is_open = () if split else OPEN[sp["doors"]]
    V, F, idx, n = cage()
    S = Skin(V, F, solid=3 if near else 2, master=4, tol=.003 if near else .008, height=height if near else None, scores=scores() if near else (), keep=.60 if near else .4, lips=near)
    out = S.parts
    r = .0025
    S.doors, S.door = bool(is_open) or split, None
    m = Model(out, S)
    # ---- wheel arches: open, with a black flared trim
    for x in (0, RX):
        S.cut("ARCH", both(arch(x, ARCH), SIDE, .45, 1.3), "body", gap=0, keep=False, lip=False)
    for x in (0, RX):
        S.cut("ARCH TRIM", both(arch(x, ARCH + .055), SIDE, .45, 1.3), "black", gap=.002, r=.004, depth=.02, lift=.009)
    # ---- glass: a clear middle in a black-edged pane
    ws = rounded([(-.885, 1.455), (0, 1.430), (.885, 1.455), (.83, 1.93), (.73, 2.025), (0, 2.060), (-.73, 2.025), (-.83, 1.93)], [.07, 0, .07, .05, .08, 0, .08, .05], 6)
    wi = rounded([(-.825, 1.525), (0, 1.500), (.825, 1.525), (.775, 1.90), (.68, 1.970), (0, 2.000), (-.68, 1.970), (-.775, 1.90)], [.08, 0, .08, .05, .1, 0, .1, .05], 6)
    fw = (-.86, 1.3)
    S.cut("WINDSCREEN", cutter(wi, FRONT, *fw), "glass", gap=0, lip=False, lift=-.002)
    S.cut("WINDSCREEN EDGE", cutter(ws, FRONT, *fw), "frit", gap=.005, r=.0012, depth=.004, lift=-.002)
    dg = rounded([(-1.375, 1.355), (-.25, 1.335), (-.25, 1.415), (-.835, 1.985), (-1.375, 2.040)], [.05, .02, .03, .10, .05], 6)
    di = rounded([(-1.34, 1.390), (-.33, 1.375), (-.855, 1.945), (-1.34, 2.000)], [.05, .02, .10, .05], 6)
    S.cut("DOOR GLASS", both(di, SIDE, .5, 1.3), "glass", gap=0, lip=False, lift=-.003)
    S.cut("DOOR GLASS EDGE", both(dg, SIDE, .5, 1.3), "frit", gap=.005, r=.0012, depth=.004, lift=-.003)
    # ---- the front door follows the wheel arch
    a = np.radians(np.linspace(115.2, 172, 12))
    ra = ARCH + .078
    door = [(-.214, 1.05), (-.214, 1.30), (-.222, 1.455), (-.82, 2.040), (-1.445, 2.100), (-1.445, .37), (-.505, .37)]
    door = np.concatenate([rounded(door + [(ra * math.cos(math.radians(172)), AZ + ra * math.sin(math.radians(172)))], [.0, .04, .05, .12, .06, .05, 0, 0], 6),
                           [(ra * math.cos(t), AZ + ra * math.sin(t)) for t in a[::-1]]])
    strip = [rect(-1.439, .575, -.40, .665, .012, 2), rect(RX + ARCH + .06, .575, -1.451, .665, .012, 2), rect(-4.72, .575, RX - ARCH - .065, .665, .012, 2)]
    for q, s in enumerate(strip):
        S.cut("RUB STRIP", both(s, SIDE, .5, 1.3), "black", gap=0, r=.004, depth=.012, lift=.012)
    S.door = door
    S.cut("FRONT DOOR", both(door, SIDE, .45, 1.3), "body", gap=.005, r=r, depth=.016)
    # ---- sliding door on the right, its rail; fuel flap on the left
    S.cut("SLIDING DOOR", cutter(rounded([(-2.82, .37), (-1.46, .37), (-1.46, 2.16), (-2.82, 2.16)], .07, 5), SIDE, -1.3, -.45), "body", gap=.005, r=r, depth=.016)
    S.cut("DOOR RAIL", cutter(rect(-4.50, 1.150, -2.86, 1.185, .008, 2), SIDE, -1.3, -.45), "dark", gap=.003, r=.002, depth=.012, lift=-.010)
    S.cut("FUEL FLAP", cutter(rect(-1.80, .86, -1.62, 1.06, .03, 4), SIDE, .45, 1.3), "body", gap=.004, r=.002, depth=.012)
    # ---- the back: two doors, windows, lamps round the corner, bumper
    fr = (-5.3, -4.66)
    for s in (1, -1):
        g = rounded([(s * .12, 1.36), (s * .70, 1.36), (s * .665, 1.99), (s * .12, 1.99)], .06, 6)
        gi = rounded([(s * .155, 1.395), (s * .660, 1.395), (s * .627, 1.955), (s * .155, 1.955)], .06, 6)
        S.cut("REAR GLASS", cutter(gi, FRONT, *fr), "glass", gap=0, lip=False, lift=-.002)
        S.cut("REAR GLASS EDGE", cutter(g, FRONT, *fr), "frit", gap=.004, r=.0012, depth=.004, lift=-.002)
    tl = rounded([(.868, .82), (1.2, .82), (1.2, 1.50), (.838, 1.50)], [.03, 0, 0, .03], 4)
    lens = [("TAIL LAMP", "lens_red", .82, 1.04), ("REVERSING LAMP", "lens_white", 1.04, 1.15), ("TAIL INDICATOR", "lens_amber", 1.15, 1.27), ("TAIL STOP", "lens_red", 1.27, 1.50)]
    fl = (-5.3, -4.765)
    tcut = lambda o: (lambda off=0.0, c=cutter(o, FRONT, *fl): c(off) + c(off).mirror([0, 1, 0]))
    for nm, mat, z0, z1 in lens:
        o = np.array([(.80, z0), (1.2, z0), (1.2, z1), (.80, z1)])
        cs = cross(o) ^ cross(tl).offset(-.012, m3.JoinType.Round, 2.0, 24)
        o2 = np.asarray(cs.to_polygons()[0])
        S.cut(nm, tcut(o2), mat, gap=.0015, r=.0015, depth=.01, lift=.003)
    S.cut("TAIL LAMP RIM", tcut(tl), "gloss", gap=.004, r=.002, depth=.01)
    for s in (1, -1):
        S.cut("REAR DOOR", cutter(rounded([(0 + s * .0025, .56), (s * .835, .56), (s * .795, 2.17), (s * .60, 2.265), (s * .0025, 2.29)], [.01, .05, .07, .10, .01], 5), FRONT, *fr), "body", gap=.005, r=r, depth=.016)
    S.cut("REAR BUMPER", cutter(np.array([(-1.2, .1), (1.2, .1), (1.2, .545), (-1.2, .545)]), FRONT, -5.3, RX - ARCH - .05), "black", gap=.005, r=.006, depth=.02, lift=.012)
    # ---- the front: lamps, grille, bonnet, bumper
    hl = rounded([(.555, .885), (.80, .820), (1.05, .835), (1.05, 1.035), (.90, 1.040), (.625, .990)], [.03, .06, .02, .02, .05, .06], 6)
    ff = (.44, 1.4)
    S.cut("HEAD LAMP COVER", both2(hl, *ff), "clear", gap=.005, r=.0018, depth=.008)
    gr = rounded([(-.515, .800), (.515, .800), (.590, .972), (0, .992), (-.590, .972)], [.05, .05, .04, 0, .04], 6)
    S.cut("GRILLE", cutter(gr, FRONT, *ff), "gloss", gap=.004, keep=False)
    lo = rounded([(-.56, .375), (.56, .375), (.62, .515), (-.62, .515)], .035, 5)
    S.cut("INTAKE", cutter(lo, FRONT, *ff), "gloss", gap=.004, keep=False)
    fg = rounded([(.71, .40), (.90, .42), (.90, .51), (.71, .515)], .025, 5)
    S.cut("FOG LAMP", both2(fg, *ff), "gloss", gap=.004, keep=False)
    bt = [(0.60, -.82), (.60, .82), (.95, .83), (1.3, .70), (1.3, -.70), (.95, -.83)]
    bonnet = rounded([(.085, -.80), (.175, -.45), (.205, 0), (.175, .45), (.085, .80), (1.3, .735), (1.3, -.735)], [.03, 0, 0, 0, .03, 0, 0], 6)
    S.cut("BONNET", cutter(bonnet, TOP, 1.010, 1.6), "body", gap=.005, r=r, depth=.016)
    cowl = rounded([(-.09, -.90), (.075, -.45), (.115, 0), (.075, .45), (-.09, .90), (.075, .86), (.170, .45), (.200, 0), (.170, -.45), (.075, -.86)], [.02, 0, 0, 0, .02, .02, 0, 0, 0, .02], 4)
    S.cut("COWL", cutter(cowl, TOP, 1.25, 1.6), "black", gap=.004, r=.002, depth=.012, lift=-.004)
    bump = np.array([(-1.2, .1), (1.2, .1), (1.2, .665), (.60, .665), (.52, .690), (-.52, .690), (-.60, .665), (-1.2, .665)])
    S.cut("FRONT BUMPER", cutter(rounded(bump, [0, 0, 0, .04, .04, .04, .04, 0], 4), FRONT, ARCH + .05, 1.4), "black", gap=.005, r=.004, depth=.02, lift=.003)
    S.rest("BODY", "body", r=r, depth=.022)
    if near:
        inside(S, out)
        if sp["load"] == "pallets":
            out += pallets((-3.0, -4.05), .67)
    for nm, kind, stem, fn in (("TAIL LAMP", "tail", "tail", ("", "")), ("REVERSING LAMP", "reversing", "reverse", ("", "")),
                               ("TAIL INDICATOR", "indicator", "turn_rear", ("left", "right")), ("TAIL STOP", "stop", "stop", ("", ""))):
        out[:], more = lamp_pair(out, (nm,), kind, stem, "face", (-1, 0, 0), fn)
        m.lamps += more
    fit(S, m, near, hl, gr, lo, fg)
    if sp["extra"] == "beacons":
        beacon_bar(m)
    if S.doors:
        out[:] = split_doors(out, WITH)
        out[:] = opened(out, DOORS, {k: 1.0 for k in is_open})
    out += wheels_of(near)
    m.parts, m.doors, m.steer = out, DOORS, ((-.57, .46, 1.32), (-math.cos(.75), 0, math.sin(.75)))
    m.axles = [Axle(0, .872, .356, .235, {"L": "wheel_fl", "R": "wheel_fr"}, steered=True), Axle(RX, .872, .356, .235, {"L": "wheel_rl", "R": "wheel_rr"}, driven=True)]
    for p in m.parts:
        if p.name == "REAR DOOR":
            p.zone = 2
    m.logo = [(s, -3.05, 1.68, 1.9, .55, None) for s in (1, -1)]
    return m


def both2(outline, w0, w1):
    one = cutter(outline, FRONT, w0, w1)
    return lambda off=0.0: one(off) + one(off).mirror([0, 1, 0])


# doors: the names that go with each, its side, where along the van
_CAB = ("FRONT DOOR", "DOOR GLASS", "DOOR HANDLE", "HANDLE POCKET", "MIRROR", "DOOR LINING")
WITH = {"door_fl": (_CAB, 1, (-1.447, .5)), "door_fr": (_CAB, -1, (-1.447, .5)),
        "door_slide": (("SLIDING DOOR", "HANDLE POCKET", "DOOR HANDLE"), -1, (-2.84, -1.455)),
        "door_rl": (("REAR DOOR", "REAR GLASS", "HINGE", "NUMBER PLATE", "PLATE LAMP", "BADGE"), 1, (-9, -4)),
        "door_rr": (("REAR DOOR", "REAR GLASS", "HINGE", "DOOR HANDLE", "HANDLE POCKET"), -1, (-9, -4))}
DOORS = {"door_fl": Door((-.225, .965, 0), "z", -62), "door_fr": Door((-.225, -.965, 0), "z", 62), "door_slide": Door((-2.14, -.98, 0), "slide", (-1.33, -.085, 0)),
         "door_rl": Door((-4.865, .845, 0), "z", -100), "door_rr": Door((-4.865, -.845, 0), "z", 100)}
OPEN = {"closed": (), "driver": ("door_fl",), "slide": ("door_slide",), "rear": ("door_rl", "door_rr"), "work": ("door_slide", "door_rl", "door_rr")}


def linings_of(S, C, M):
    d = S.door
    return linings(C, M, {"door_fl": cutter(d, SIDE, .45, 1.3), "door_fr": cutter(d, SIDE, -1.3, -.45), "door_slide": cutter(rect(-2.82, .37, -1.46, 2.16, .07), SIDE, -1.3, -.45),
                          "rear": cutter(rect(-.82, .58, .82, 2.17, .05), FRONT, -5.3, -4.66)}, .042)


def inside(S, out):
    """What shows through gaps and glass: a dark inner shell 20 mm in, floor, dash, seats, bulkhead."""
    win = [both(rect(-1.41, 1.36, -.24, 2.02, .05), SIDE, .4, 1.3)(), cutter(rounded([(-.90, 1.44), (.90, 1.44), (.80, 2.07), (-.80, 2.07)], .05), FRONT, -.90, 1.3)(),
           both(rounded([(.10, 1.33), (.72, 1.33), (.68, 2.02), (.10, 2.02)], .05), FRONT, -5.3, -4.66)()] + [both(arch(x, ARCH - .002), SIDE, .45, 1.3)() for x in (0, RX)]
    win += [cutter(np.array([(-1.2, .1), (1.2, .1), (1.2, 1.06), (-1.2, 1.06)]), FRONT, .32, 1.5)()]
    C = S.coarse(.012 if S.lips else .05)
    M = C.solid
    for w in win:
        M = M - w
    if S.doors:
        M, more = linings_of(S, C, M)
        out += more
        out.append(rbox("CARGO FLOOR", "wood", (3.20, 1.72, .03), (-3.19, 0, .60), .004, 1))
    V, T = C.surface(M)
    N = S.normals(V)
    out.append(Part("INNER SHELL", "interior", V - N * .026, T, N))
    out += inside_shared(out)


def inside_shared(out):
    P = [rbox("FLOOR", "interior", (2.1, 1.8, .03), (-.60, 0, .60), .005, 1), rbox("BULKHEAD", "headliner", (.03, 1.74, 1.24), (-1.56, 0, 1.23), .005, 1), rbox("BULKHEAD", "headliner", (.03, 1.56, .46), (-1.56, 0, 2.07), .005, 1)]

    def bend(V):
        V = V.copy()
        V[:, 0] += .16 * (1 - (V[:, 1] / .88) ** 2) + np.where(V[:, 2] > 0, -.10 * (V[:, 2] > .05), 0)
        return V
    P.append(rbox("DASHBOARD", "interior", (.50, 1.76, .34), (-.20, 0, 1.20), .06, 3, taper=None))
    P.append(rbox("INSTRUMENTS", "dark", (.20, .42, .12), (-.40, .46, 1.38), .04, 2))
    P.append(rbox("CONSOLE", "dark", (.16, .34, .30), (-.47, 0, 1.18), .04, 2))
    for y in (.46, -.24, -.62):
        P += [p.moved(t=(-1.08, y, .66)) for p in seat(w=.50 if y > 0 else .40)]
    c, s = math.cos(-.75), math.sin(-.75)
    P += [p.moved([[c, 0, s], [0, 1, 0], [-s, 0, c]], (-.57, .46, 1.32)) for p in steering(.19)]
    P.append(tube("STEERING COLUMN", "dark", [(-.54, .46, 1.29), (-.27, .46, 1.08)], .035, 8))
    return P


def fit(S, m, near, hl, gr, lo, fg):
    """Everything screwed on."""
    out = m.parts
    # ---- lamps: dipped beam outside, main beam inside, the indicator beside them, a light guide above (daytime) and one below (position)
    L, lamps = [lamp_well(S, "HEAD LAMP", hl, 1, .10)], []
    for nm, kind, y, z, rr, lens in (("main.L", "main", .690, .925, .046, True), ("dipped.L", "dipped", .820, .925, .052, True), ("turn_front.L", "indicator", .930, .913, .030, False)):
        P, N = front_line(S, [(y, z)])
        c = P[0] + [-.065 if lens else -.05, 0, 0]
        L += bowl("INDICATOR" if kind == "indicator" else "HEAD LAMP", nm, c, rr, .045 if lens else .03, 1, lens)
        lamps.append(round_lamp(nm, kind, c, rr, function="left" if kind == "indicator" else ""))
    for nm, kind, yz, rr, back in (("drl.L", "daytime", [(.615, .945), (.68, .970), (.78, .992), (.87, 1.002), (.935, .998), (.955, .965), (.958, .905)], .0075, .016),
                                   ("position.L", "front_position", [(.60, .890), (.70, .862), (.80, .842)], .0055, .018)):
        g = tagged(light_bar(S, "DAY LIGHT", yz if near else yz[::2], rr if near else .011, back if near else .006), nm, "source" if near else "face")
        L.append(g)
        lamps.append(lamp_over(nm, kind, [g]))
    L.append(lamp_well(S, "FOG LAMP", fg, 1, .05, inset=.0))
    P, N = front_line(S, [(.79, .46)])
    L += bowl("FOG LAMP", "fog.L", P[0] + [-.03, 0, 0], .034, .035)
    lamps.append(round_lamp("fog.L", "front_fog", P[0] + [-.03, 0, 0], .034))
    # reflectors and the rear fog lamp in the rear bumper, the lower edge of the doors' plate lamp
    P, N = back_line(S, [(.72, .47)])
    p, q = lamp_box("REAR REFLECTOR", "reflex.L", "reflector_red", (.014, .15, .045), P[0] + N[0] * .016, (-1, 0, 0))
    L.append(p), lamps.append(q)
    L, lamps = both_sides(L, lamps)
    P, N = back_line(S, [(.50, .47)])
    p, q = lamp_box("REAR FOG LAMP", "rear_fog", "rear_fog", (.016, .13, .055), P[0] + N[0] * .016, (-1, 0, 0))
    out += L + [p]
    m.lamps += lamps + [q]
    # ---- grille: a dark box, slats that follow the front
    for nm, o, zs, d in (("GRILLE", gr, np.linspace(.828, .962, 5), .05), ("INTAKE", lo, np.linspace(.402, .492, 4), .05)):
        out.append(lamp_well(S, nm, o, 1, d, "dark", inset=0, back=.98))
        ring, nn = front_line(S, resample(inset_loop(o, -.001), 72 if near else 20))
        out.append(bar(nm + " FRAME", "gloss" if nm == "GRILLE" else "black", ring, [(-.012, -.006), (.004, -.006), (.006, 0), (.002, .010), (-.012, .012)], nn, closed=True))
        ins = cross(o)
        for z in zs:
            w = 0
            for y in np.linspace(0, .7, 141):
                if not (ins ^ cross(rect(y - .001, z - .001, y + .001, z + .001, 0))).is_empty():
                    w = y
            P, N = front_line(S, [(y, z) for y in np.linspace(-w, w, 15 if near else 3)])
            out.append(bar(nm + " SLAT", "gloss" if nm == "GRILLE" else "black", P - N * .012, [(-.018, -.0065), (.002, -.0085), (.006, -.003), (.006, .003), (.002, .0085), (-.018, .0065)], N))
    # the badge: the owner's Fr mark, on the grille and on the left rear door
    P, N = front_line(S, [(0, .898)])
    out += fr_badge(P[0], N[0], .084, near)
    P, N = back_line(S, [(.50, 1.27)])
    out += fr_badge(P[0], N[0], .095, near)
    # ---- plates and their lamp
    P, N = front_line(S, [(0, .595)])
    out += number_plate(P[0] + N[0] * .012, N[0])
    P, N = back_line(S, [(.42, .92)])
    out += number_plate(P[0] + N[0] * .004, N[0])
    P, N = back_line(S, [(.42, 1.0)])
    out.append(rbox("PLATE LAMP", "black", (.03, .56, .035), P[0] + N[0] * .012, .01, 2))
    if near:
        p, q = lamp_box("PLATE LAMP", "plate", "plate", (.014, .10, .006), P[0] + N[0] * .016 + [0, 0, -.018], (0, 0, -1), .002, "white_lamp")
        out.append(p), m.lamps.append(q)
    # ---- door handles in their pockets, hinges, rail, mirrors
    H = []
    for x, z, side in ((-1.28, 1.13, 1), (-1.28, 1.13, -1), (-1.62, 1.13, -1)):
        P, N = side_line(S, [(x, z), (x - .07, z), (x + .07, z)], 3 * side)
        H.append(bar("DOOR HANDLE", "black", [P[1] + N[1] * .004, P[1] * .7 + P[0] * .3 + N[0] * .030, P[0] * .5 + P[1] * .5 + N[0] * .036, P[0] + N[0] * .038, P[0] * .5 + P[2] * .5 + N[0] * .036, P[2] * .7 + P[0] * .3 + N[0] * .030, P[2] + N[2] * .004],
                     [(-.007, -.014), (.005, -.014), (.008, -.006), (.008, .006), (.005, .014), (-.007, .014)], N[0]))
        H.append(dress(S, "HANDLE POCKET", "gloss", P[0] - N[0] * .002, N[0], (.135, .046, .006), .003))
    P, N = back_line(S, [(-.06, 1.12)])
    H.append(dress(S, "DOOR HANDLE", "black", P[0] + N[0] * .012, N[0], (.05, .22, .03), .012))
    for s in (1, -1):
        for z in (.78, 1.62, 2.03):
            P, N = back_line(S, [(s * (.812 - .03 * (z > 1.4) - .025 * (z > 2)), z)])
            H.append(rbox("HINGE", "body", (.05, .06, .075), P[0] + [-.006, 0, 0], .012, 1))
    out += H
    for s in (1, -1):
        M = [p.moved(t=(-.40, .975, 1.42)) for p in mirror(.36, .235, .15, "black", near)]
        M.append(bar("MIRROR ARM", "black", [(-.40, .88, 1.28), (-.41, .97, 1.285), (-.40, 1.05, 1.30)], rounded([(-.045, -.022), (.045, -.022), (.045, .022), (-.045, .022)], .018, 3), [0, 0, 1.0]))
        p, q = lamp_box("MIRROR INDICATOR", "turn_mirror.L", "indicator", (.006, .12, .018), (-.302, 1.095, 1.47), (1, 0, 0), .003, "reflex_amber", function="left")
        out += M + [p] if s > 0 else [a.mirrored() for a in M + [p]]
        m.lamps.append(q if s > 0 else mirrored(q))
    # ---- wipers, washers, aerial, roof lamps, mud flaps
    if near:
        out += wiper(S, (.62, 1.440), (.20, 1.510), ((.54, 1.515), (-.12, 1.500))) + wiper(S, (-.08, 1.432), (-.50, 1.512), ((-.20, 1.508), (-.80, 1.560)))
        out.append(tube("AERIAL", "black", [(-1.36, .0, 2.445), (-1.41, 0, 2.50), (-1.56, 0, 2.62)], [.012, .005, .003], 6))
        for y in (-.45, .45):
            P, N = front_line(S, [(y, .62)])
            out.append(dress(S, "PARK SENSOR", "gloss", P[0] + N[0] * .003, N[0], (.020, .020, .004), .002))
    P, N = back_line(S, [(0, 2.345)])
    if len(P):
        p, q = lamp_box("STOP LAMP", "stop_high", "stop", (.02, .30, .022), P[0], (-1, 0, 0), .006)
        out.append(p), m.lamps.append(q)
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
    w = wheels.steel_van(.2032, .235, near)
    t = wheels.tyre(.356, .235, .2032 + .012, 32 if near else 12, near)
    out = []
    for nm, x, s in (("wheel_fl", 0, 1), ("wheel_fr", 0, -1), ("wheel_rl", RX, 1), ("wheel_rr", RX, -1)):
        for p in [t] + w:
            q = p.moved(t=(x, .872, AZ), node=nm)
            out.append(q if s > 0 else q.mirrored(node=nm))
    return out


def beacon_bar(m):
    out = m.parts
    out.append(rbox("LIGHT BAR", "black", (.24, 1.30, .05), (-1.45, 0, 2.55), .02, 2))
    for s, side in ((1, "L"), (-1, "R")):
        p = tagged(rbox("LIGHT BAR", "lens_amber", (.22, .42, .075), (-1.45, s * .42, 2.605), .03, 3), f"beacon.{side}", "lens" if LEVEL[0] == "near" else "face")
        out.append(p)
        if LEVEL[0] == "near":
            out.append(tagged(rbox("LIGHT BAR", "white_lamp", (.05, .30, .04), (-1.45, s * .42, 2.60), .01, 1), f"beacon.{side}", "source"))
        m.lamps.append(Lamp(f"beacon.{side}", "beacon", (-1.45, s * .42, 2.605), (1.0, 0.0, 0.0), .42, .075, round=False))
        out.append(rbox("LIGHT BAR FOOT", "black", (.10, .08, .08), (-1.45, s * .5, 2.505), .015, 1))


def pallets(places, z):
    """Two euro pallets: one half full, one stacked with cartons."""
    o = []
    for n, x in enumerate(places):
        for q in (-.33, 0, .33):
            o.append(rbox("PALLET", "wood", (.8, .10, .10), (x, q, z + .05), .004, 1))
        for q in np.linspace(-.52, .52, 7):
            o.append(rbox("PALLET", "wood", (.8, .13, .022), (x, q, z + .115), .003, 1))
        for i in range(2):
            for j in range(3):
                for k in range(2 if n else 3):
                    at = (x - .195 + .39 * i, -.39 + .39 * j, z + .28 + .305 * k)
                    o += [rbox("CARTON", "carton", (.375, .375, .30), at, .006, 1), rbox("CARTON TAPE", "tape", (.377, .05, .302), at, .006, 1)]
    return o


KINDS = (Kind(
    "van", "Large van", "van",
    (Field("doors", "Doors", (Option("closed", "Closed", 1), Option("driver", "Driver's door open", 0), Option("slide", "Sliding door open", 0),
                              Option("rear", "Rear doors open", 0), Option("work", "Sliding and rear doors open", 0))),
     Field("load", "Load", (Option("none", "Empty", 1), Option("pallets", "Pallets with cartons", 0))),
     Field("extra", "Extras", (Option("none", "None", 14), Option("beacons", "Light bar on the roof", 1)))),
    lambda sp: Size(-4.96, 1.03, 2.05, 2.65 if sp["extra"] == "beacons" else 2.52), make, weight=2.0, waist=lambda sp: 1.0),)
