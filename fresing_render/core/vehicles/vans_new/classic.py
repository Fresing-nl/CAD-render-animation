"""The classic van with its engine at the rear (task 0887i): two faces – the windscreen in two halves (built until 1967) and one curved screen (until 1979) –, as van, bus, camper and pick-up.
Drawn from points measured in photos of real ones (``_classic_form.py``). Our own badge, lamp rings and dividing line."""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from .. import van_full, van_kit
from ..slots import Slot, corners
from ..spec import Field, Option, Rule
from ..van_frame import OPEN, Mount, Roof, Step, VanSeam
from ..van_frame import Van as VanType
from ..van_kit import (FRONT, SIDE, TOP, Cut, Pressed, Sheet, Van, bar, cross, cutter, dress, far_off, grown, lamp_over, number_plate, piece, plate, poly_sd, prism, rbox, rect, resample, revolve, rounded, smoothstep, solid, sym, tagged,
                       through, tube)
from . import _classic_form as F
from . import _classic_things as X

RIDE = .012                                                                                     # the empty van stands this much higher than the photos show the used ones
WB = F.WB
# --------------------------------------------------------------------------------------------- outlines read from the photos
V_LINE = {"split": [(0, .478), *[tuple(float(w) for w in q[:2]) for q in through([(.016, .481), (.034, .494), (.060, .528), (.105, .605), (.180, .705), (.297, .834), (.432, .955), (.567, 1.055), (.668, 1.121), (.735, 1.160)], .035)], (.80, 1.178)],
          "curved": [(-9.0, 1.225), *[(float(x), 1.225 - .035 * float(q * q * (3 - 2 * q))) for x, q in zip(np.linspace(.30, .72, 9), np.linspace(0, 1, 9))], (9.0, 1.190)]}     # (the later one from the side: x, z)
# 14-inch front wheel at full lock and 45 mm bump, with a folded return inside the opening.
ARCH_F = [(.392, .10), (.390, .395), (.362, .475), (.318, .545), (.255, .610), (.180, .657),
          (.085, .691), (-.020, .702), (-.125, .684), (-.214, .641), (-.291, .570),
          (-.338, .485), (-.356, .395), (-.358, .10)]
ARCH_R = [(.402, .10), (.400, .395), (.386, .470), (.350, .535), (.295, .575), (.220, .588), (-.200, .586), (-.275, .572), (-.330, .530), (-.366, .465), (-.384, .395), (-.386, .10)]
ARCH_F2 = [(.402, .10), (.400, .410), (.380, .500), (.338, .580), (.272, .645), (.180, .690), (.075, .708), (-.050, .706), (-.150, .688), (-.225, .642), (-.280, .575), (-.312, .490), (-.325, .410), (-.328, .10)]
ARCH_R2 = [(.420, .10), (.418, .420), (.400, .500), (.360, .570), (.300, .612), (.210, .628), (-.200, .626), (-.290, .608), (-.350, .560), (-.388, .490), (-.402, .420), (-.404, .10)]
SCREEN = {"split": rounded([(.024, 1.300), (.632, 1.290), (.577, 1.668), (.021, 1.673)], [.045, .070, .062, .045], 7),
          "curved": sym(np.concatenate([through([(0, 1.234), (.35, 1.238), (.55, 1.240), (.675, 1.243)], .04), through([(.702, 1.262), (.709, 1.312), (.703, 1.380), (.691, 1.425), (.678, 1.485), (.660, 1.545), (.640, 1.595), (.621, 1.630)], .03),
                                        through([(.582, 1.660), (.520, 1.681), (.440, 1.694), (0, 1.706)], .04)]))}
QUARTER = {"split": rounded([(.302, 1.288), (.492, 1.282), (.350, 1.632), (.222, 1.634)], [.012, .035, .030, .012], 5), "curved": rounded([(.402, 1.286), (.594, 1.280), (.444, 1.662), (.402, 1.670)], [.012, .035, .016, .008], 5)}
PANE = {"split": rounded([(-.370, 1.284), (.290, 1.288), (.211, 1.634), (-.342, 1.636)], [.055, .012, .012, .055], 6), "curved": rounded([(-.270, 1.298), (.390, 1.288), (.390, 1.674), (-.250, 1.678)], [.055, .012, .012, .060], 6)}
FRONT_DOOR = {"split": rounded([(-.400, .716), (.045, .722), (.170, .698), (.285, .620), (.372, .520), (.412, .420), (1.2, .420), (1.2, 1.262), (.509, 1.262), (.366, 1.680), (-.400, 1.682)], [.03, .10, .12, .16, .14, .02, 0, 0, 0, .05, .045], 5),
              "curved": rounded([(-.342, .758), (.040, .762), (.200, .736), (.330, .668), (.410, .575), (.450, .490), (.462, .425), (.724, .425), (.736, .510), (.743, .640), (.741, .860), (.728, 1.070), (.686, 1.180), (.612, 1.250), (.460, 1.712), (-.342, 1.714)],
                                [.03, .10, .12, .12, .12, .08, .012, .03, .1, .3, .3, .2, .12, .05, .05, .045], 6)}     # (its front edge seen from the side)
DOOR_FRONT = {"split": [(.688, -1), (.688, 1.300), (0, 1.3001), (0, 3)]}      # its front edge below the screen, seen from the front (y, z)
WINDOWS = {"split": ((-.512, -.972, 1.274, 1.632), (-1.102, -1.562, 1.274, 1.630), (-1.692, -2.152, 1.274, 1.626), (-2.252, -2.690, 1.274, 1.620)), "curved": ((-.452, -1.518, 1.306, 1.688), (-1.666, -2.800, 1.306, 1.690))}
SIDE_DOOR = {"split": (-.436, -1.030, -1.685), "curved": (-.384, None, -1.600)}                 # from x, the joint between two leaves, to x
bow = lambda y, z, up: [(y * math.sin(a), z + up * math.cos(a) ** 2) for a in np.linspace(1.25, .12, 7)]                 # noqa: E731 – an upper edge a little higher in the middle
TAILGATE = {"split": rounded([(0, .912), (.628, .908), (.634, 1.15), (.566, 1.655), *bow(.42, 1.658, .012), (0, 1.670)], [0, .06, .3, .07, *[0] * 8], 6),
            "curved": rounded([(0, 1.006), (.645, 1.002), (.650, 1.20), (.606, 1.688), *bow(.46, 1.691, .010), (0, 1.701)], [0, .06, .3, .07, *[0] * 8], 6)}
REAR_GLASS = {"split": sym(rounded([(0, 1.262), (.555, 1.262), (.518, 1.600), (0, 1.606)], [0, .070, .070, 0], 7)), "curved": sym(rounded([(0, 1.338), (.572, 1.341), (.556, 1.664), (0, 1.673)], [0, .075, .075, 0], 7))}
ENGINE_LID = {"split": sym(rounded([(0, .438), (.472, .440), (.482, .858), *bow(.36, .859, .003), (0, .862)], [0, .022, .024, *[0] * 8], 5)), "curved": sym(rounded([(0, .505), (.482, .507), (.486, .956), *bow(.36, .957, .004), (0, .961)], [0, .022, .024, *[0] * 8], 5))}
HEAD = {"split": (.508, .765, .108), "curved": (.522, .790, .090)}                              # y, z, radius of the glass
DECK = .955                                                                                     # the pick-up's flat floor, over the engine
CAB = {"chassis": -.440, "chassis_crew": -1.330}                                                # where the pick-up's bed begins
LOUVRES = (-2.460, -2.745)


def arches(face):
    a, b = (ARCH_F, ARCH_R) if face.id == "split" else (ARCH_F2, ARCH_R2)
    done = lambda o, x: np.concatenate([[o[0]], through(o[1:-1], .025), [o[-1]]]) + [x, 0]                  # noqa: E731
    return done(a, 0), done(b, -WB)


def above(P, face):
    """Metres a point lies above the dividing line (below it: negative), along the line's own way round the nose."""
    P = np.asarray(P, float)
    out = P[:, 2] - face.belt
    on = (P[:, 0] > 0) & (np.abs(P[:, 1]) < .84)
    if face.id == "split" and on.any():
        o = sym([(0, 9.0)] + [(9.0, 9.0), (9.0, 1.178)] + V_LINE["split"][::-1])
        out[on] = -poly_sd(np.stack([np.abs(P[on, 1]), P[on, 2]], 1), o[np.r_[True, np.linalg.norm(np.diff(o, axis=0), axis=1) > 1e-9]])
    elif face.id == "curved":
        out = P[:, 2] - np.interp(P[:, 0], *np.array(V_LINE["curved"]).T)
    return out


def pressed(face, van):
    """The rolled edge over the dividing line, the lids' fields."""
    p = Pressed()
    if face.id == "split":
        def edge(P):
            s = above(P, face)
            nose = smoothstep((P[:, 0] - .52) / .16)                                             # on the nose the whole field stands out a little, on the sides only the edge
            return .0125 * smoothstep((s + .008) / .020) * (1 - smoothstep((s - .016) / (.030 + .145 * nose)) * (1 - .25 * nose)) * (P[:, 2] < 1.62)
        rows = (-.008, 0, .005, .012, .018, .031, .046)
        v = np.array(V_LINE["split"])
        L = [cutter(sym(np.concatenate([v + [0, 0], [(1.6, 1.178), (1.6, 1.62), (0, 1.62)]])), FRONT, 0.0, 1.6)(-q) for q in (-.008, 0, .005, .012, .070)]
        L += [cutter(rect(-9, face.belt + q, 0.0, 3.0, 0, 1), SIDE, -1.7, 1.7)(0) for q in rows]
        p.more(edge, *L)
    else:                                                                                        # a broad shoulder under the windows, its lower edge sharp
        def edge(P):
            q = above(P, face)
            fade = 1 - smoothstep((P[:, 0] - .55) / .25)
            return fade * (.0100 * smoothstep((q + .004) / .012) * (1 - smoothstep((q - .044) / .032)))
        line = np.array(V_LINE["curved"])
        p.more(edge, *[cutter(np.concatenate([line + [0, q], [(9.0, 2.6), (-9.0, 2.6)]]), SIDE, -1.7, 1.7)(0) for q in (-.004, 0, .002, .008, .044, .060, .076)])
    for a in arches(face):                                                                       # the lip rolled out round each wheel
        def lip(P, a=a):
            on = (np.abs(P[:, 1]) > .62) & (P[:, 2] < .85) & (np.abs(P[:, 0] - a[:, 0].mean()) < .55)
            h = np.zeros(len(P))
            if on.any():
                d = poly_sd(P[on][:, [0, 2]], a)
                h[on] = .009 * np.exp(-np.maximum(d - .004, 0) / .014)
            return h
        for q in (.010, .022, .046):
            c = cutter(a, SIDE, .55, 1.6)(q)
            p.scores += [c, c.mirror([0, 1, 0])]
        p.of.append(lip)
    lo, hi = ENGINE_LID[face.id][:, 1].min(), ENGINE_LID[face.id][:, 1].max()                       # the lid: a wide arch pressed in round the number plate, open at the bottom
    arch = sym(rounded([(0, lo - .20), (.350, lo - .20), (.338, lo + .10), (.300, hi - .060), (0, hi - .046)], [0, 0, .30, .085, 0], 7))

    def recess(P):
        on = (P[:, 0] < face.tail + .30) & (np.abs(P[:, 1]) < .46)
        h = np.zeros(len(P))
        h[on] = -.020 * smoothstep(-poly_sd(P[on][:, 1:], arch) / .026) * smoothstep((P[on][:, 2] - lo - .010) / .06)
        return h
    p.more(recess, *[cutter(arch, FRONT, face.tail - .4, face.tail + .3)(-q) for q in (-.014, 0, .013, .026)])
    if face.id == "curved":                                                                      # the nose stands out a little under a ledge that turns down beside the doors
        ledge = sym(rounded([(0, .30), (.700, .30), (.690, .80), (.640, 1.060), (.545, 1.158), (0, 1.166)], [0, 0, .4, .14, .10, 0], 7))

        def shelf(P):
            on = P[:, 0] > .55
            h = np.zeros(len(P))
            h[on] = .009 * smoothstep(-poly_sd(P[on][:, 1:], ledge) / .022) * smoothstep((P[on][:, 2] - .62) / .25)
            return h
        p.more(shelf, *[cutter(ledge, FRONT, .55, 1.6)(-q) for q in (0, .007, .015, .022)])
    if van.form in OPEN:
        return p
    if face.id == "split" and van.form == "closed" and van.side_door != "none":
        a, m, b = SIDE_DOOR["split"]
        for x0, x1 in ((a - .06, m + .06), (m - .06, b + .06)):                                   # a flat field in each door
            p.field(rounded([(x1, 1.265), (x0, 1.265), (x0, 1.610), (x1, 1.610)], .05, 5), -.007, .018, side=-1)
    return p


# --------------------------------------------------------------------------------------------- the van
def make(v):
    van, v = v, Van(v)
    face = F.FACES[van.face]
    open_, split, f = van.form in OPEN, face.id == "split", F.form(face.id)
    v.full = v.full and split and van.form == "closed"
    if v.full:
        v.openings = {"FRONT DOOR", "SIDE DOOR", "TAILGATE", "ENGINE LID", "FUEL FLAP"}
    s = Sheet(v, f, pressed(face, van))
    near = v.near
    back = CAB.get(van.form)
    full = lambda o: Cut(cutter(np.asarray(o, float), SIDE, -1.7, 1.7))                                   # noqa: E731
    s.gone(Cut(cutter(rect(-9, -3, 9, 3, 0, 1), TOP, -4, face.low)))
    if open_:                                                                                    # over the bed nothing stands
        s.gone(full([(back, DECK), (-9, DECK), (-9, 4), (back, 4)]))
    for x, o in zip((0, -WB), arches(face)):
        k = len(v.out)
        v.arch(s, o, x, .322, .388 if split else .408, (.50, .775 if split or x < 0 else .745), trim=0)
        for p in v.out[k:]:
            if p.name == "WHEEL ARCH LINER":
                p.V[:, 2] = np.maximum(p.V[:, 2], .385)
    glass(s, van, face)
    front(s, v, face)
    doors(s, v, van, face, back)
    rear(s, v, van, face)
    if near:                                                                                     # the joint of the roof's sheet under the rail, the nose's beside the doors
        s.cut("ROOF", full([(3, face.rail - .012), (-9, face.rail - .012), (-9, 4), (3, 4)]), "body", gap=.0025, r=.002, depth=.012)
    s.rest("BODY")
    rail(s, v, face, van, back)
    things(s, v, van, face, back)
    v.lining(s, 1.20, .46)
    wall = (back if open_ else BACK) + .015
    X.cab_inside(v, s, face, wall if van.form != "chassis_crew" else BACK + .015, van.wall if not open_ else "none" if van.form == "chassis_crew" else "solid")
    if open_:
        cab_back(s, v, van, face, back)
    else:
        X.behind_seats(v, van, face, BACK, FLOOR - RIDE, camper(van))
        if van.curtains != "none" and rows(van, face):
            X.curtains(v, s, rows(van, face), "van_linen" if van.curtains == "orange" else "cream")
        if van.roof != "low":
            X.camper_roof(v, s, {"medium": "down", "extra_high": "up", "high": "high"}[van.roof], van.roof == "extra_high")
        if van.awning != "none":
            X.awning(v, s, face, van.awning)
    X.below(v, s, face, WB, .322, TRACK)
    two_tone(v, face, van)
    m = v.done(s, RIDE, False, None, () if open_ or rows(van, face) else [(k, -1.55, 1.44, 1.5, .26, None) for k in (1, -1)])
    for p in m.parts:
        if p.name == "CORE":                                                                     # Traffic's sheet along the middle ends where the van does
            p.V[:, 2] = np.maximum(p.V[:, 2], face.low + RIDE)
    return van_full.fit(m, van, True) if v.full else m


def camper(van):
    """A camper inside: with a lifting or a high roof, or an awning."""
    return van.roof != "low" or van.awning != "none"


def rows(van, face):
    """The windows behind the front doors."""
    w = WINDOWS[face.id]
    if van.form == "crew":
        return w[:1] if face.id == "curved" else w[:2]
    return w if van.form == "glazed" else w[:3] if van.form == "half" and face.id == "split" else w[:1] if van.form == "half" else ()


def rubbered(s, name, look, o, wide=.005, mat="pane", bright=False, deep=None):
    """A pane in thick rubber: the clear glass behind, the rubber standing a little before the sheet."""
    o = np.asarray(o, float)
    s.pane(name, look, o, band=wide, mat=mat, back=.010, gap=.0025, edge="rubber", rubber=False, deep=deep)
    if s.near:
        s.seam(name + " RIM", grown(o, -.001), look, out=.0055, w=.0058, deep=.012, n=200 if s.van.close else 72 if name == "ROOF WINDOW" else 110)
        if bright:
            s.seam(name + " TRIM", grown(o, -.004), look, out=.0072, w=.0030, mat="chrome", deep=.003)


def glass(s, van, face):
    i = face.id
    rubbered(s, "WINDSCREEN", "pair" if i == "split" else "front", SCREEN[i], .006)
    s.pane("QUARTER GLASS", "side", QUARTER[i], band=.007, back=.012, gap=.004, edge="rubber", rubber=False, deep=.40)
    s.pane("DOOR GLASS", "side", PANE[i], band=.006, back=.014, gap=.004, edge="rubber", rubber=False, deep=.40)
    if s.near:
        q, d = QUARTER[i], PANE[i]
        s.seam("QUARTER GLASS FRAME", grown(q, .003), "side", out=.004, w=.0046, mat="chrome", deep=.014)
        s.seam("DOOR GLASS RIM", grown(d, -.002), "side", out=.001, w=.006, deep=.014)
        x = (d[:, 0].min() + d[:, 0].max()) / 2 - .02
        if i == "split":                                                                         # the pane slides: two halves, a bright post between them
            s.strip("WINDOW GUIDE", "chrome", [(x, 1.296), (x + .004, 1.46), (x + .008, 1.625)], [(-.012, -.008), (-.004, -.008), (-.003, 0), (-.004, .008), (-.012, .008)], "side")
    for x0, x1, z0, z1 in rows(van, face) if van.form not in OPEN else ():
        rubbered(s, "SIDE GLASS", "side", rounded([(x1, z0), (x0, z0), (x0, z1), (x1, z1)], .062 if i == "split" else .070, 6))
    if van.form == "chassis_crew":
        a, b = (-.512, -1.120) if i == "split" else (-.452, -1.130)
        rubbered(s, "SIDE GLASS", "side", rounded([(b, 1.284), (a, 1.284), (a, 1.632 if i == "split" else 1.676), (b, 1.632 if i == "split" else 1.676)], .062, 6))
    if van.sky == "windows" and van.form == "glazed" and i == "split":                             # eight small windows in the roof's slope
        for x0, x1 in ((.105, -.375), (-.480, -.960), (-1.068, -1.548), (-1.655, -2.135)):
            for look in ("left", "right"):
                rubbered(s, "ROOF WINDOW", look, rounded([(x1, 1.735), (x0, 1.735), (x0 - .030, 1.832), (x1 + .030, 1.832)], [.036, .036, .034, .034], 5), .005, deep=.30)


def front(s, v, face):
    """The nose: lamps, badge, and on the later face the air slot; the seams beside the doors."""
    out, near, i = v.out, v.near, face.id
    y, z, r = HEAD[i]
    L, lamps = [], []
    inner = s.line([(y - r - .012, z)], "front")[0][0][0]
    c = np.array([inner - (.038 if i == "split" else .020), y, z])                                  # turned half as far as the sheet there: nearly flush all round
    s.gone(s.by("pair", circle_at(y, z, r + .014)), hole=True)
    a, b = X.round_head(c, r, ("dipped.L", "main.L"), housing=.09 if i == "split" else .17, look=(1, .30, .05) if i == "split" else (1, .16, .03), fine=v.close)
    L += a
    lamps += b
    p = tagged(revolve("POSITION LAMP", "white_lamp", [(0, .004), (.010, .0), (.011, -.012)], 10, "x").moved(t=c + [-.045, 0, -r * .62]), "position.L", "face")
    L.append(p), lamps.append(lamp_over("position.L", "front_position", [p]))
    if i == "split":
        P, N = s.line([(.600, .982)], "front")
        n = N[0] * [1, .75, .4]
        a, b = X.small_round("INDICATOR", "turn_front.L", "indicator", P[0] - n / np.linalg.norm(n) * .002, n, .060, .040, fine=v.close, function="left")
        L += a
        lamps += b
        P, N = s.line([(0, .985)], "front")
        out.extend(X.badge(P[0], N[0], .160, "chrome", near, v.close))
    else:
        P, N = s.line([(.622, .553)], "front")
        p = tagged(dress(s.S, "INDICATOR", "lens_amber", P[0] + N[0] * .010, N[0], (.150, .058, .026), .010), "turn_front.L", "face")
        L.append(p), lamps.append(lamp_over("turn_front.L", "indicator", [p], (1, 0, 0), function="left"))
        if near:
            L.append(dress(s.S, "INDICATOR RING", "chrome", P[0] + N[0] * .002, N[0], (.166, .074, .014), .006))
        slot = rounded([(-.432, .998), (.432, .998), (.432, 1.100), (-.432, 1.100)], .022, 5)
        s.sunk("GRILLE", s.by("front", slot), .050, "black", "dark", gap=.002, r=.006)
        s.upright("GRILLE FIN", "body", grown(slot, -.004), [k * .0165 for k in range(-25, 26) if k], [(-.020, -.0035), (.0, -.0028), (.0, .0028), (-.020, .0035)], .008)
        if near:
            s.upright("GRILLE FIN", "body", grown(slot, .004), [0], [(-.03, -.012), (.0, -.010), (.0, .010), (-.03, .012)], .002)
        P, N = s.line([(0, .800)], "front")
        out.extend(X.badge(P[0], N[0], .130, "chrome", near, v.close))
    v.pair(L, lamps)


def circle_at(y, z, r, n=40):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    return np.stack([y + r * np.cos(a), z + r * np.sin(a)], 1)


def doors(s, v, van, face, back):
    """The doors, the air slots behind the rear wheels' top, the fuel flap."""
    near, i, open_ = v.near, face.id, van.form in OPEN
    fine = dict(gap=.0055, r=.004, depth=.026)
    side = cutter(FRONT_DOOR[i], SIDE, .40, 1.7)
    if i == "split":
        nose = np.array(DOOR_FRONT[i] + [(2.0, 3.0), (2.0, -1.0)])
        ahead = lambda off: cutter(nose - [.55 * off, 0] * np.array([[1.0]] * (len(nose) - 2) + [[0.0]] * 2), FRONT, -.60, 1.6)(0)      # noqa: E731
        s.cut("FRONT DOOR", Cut(lambda off=0.0: side(off) ^ ahead(off), True), "body", **fine)
    else:
        s.cut("FRONT DOOR", Cut(side, True), "body", **fine)
    low = .392 if i == "split" else .420
    top = 1.682 if i == "split" else 1.716
    if van.form == "chassis_crew":
        a = SIDE_DOOR[i][0]
        s.panel("CREW DOOR", "right", rounded([(-1.215, .60), (a, .60), (a, top), (-1.215, top)], .045, 5), **fine)
    if not open_ and van.side_door != "none":
        a, m, b = SIDE_DOOR[i]
        for look in ("right", "left") if van.side_door == "both" else ("right",):
            for x0, x1 in ((a, m + .003), (m - .003, b)) if m else ((a, b),):
                s.panel("SIDE DOOR" if m else "SLIDING DOOR", look, rounded([(x1, low), (x0, low), (x0, top), (x1, top)], .045, 5), **fine)
            if m and v.full and look == "right":
                # Both leaves share one aperture. The meeting strip belongs to the rear leaf.
                s.gone(s.by(look, rect(m - .07, low + .022, m + .07, top - .022, .012, 3)))
            if not m:                                                                            # the rail of the sliding door lies in the shoulder
                s.sunk("DOOR RAIL", s.by(look, rounded([(-2.800, 1.252), (b - .012, 1.252), (b - .012, 1.276), (-2.800, 1.276)], .005, 2)), .020, "black", "black", (0, -1 if look == "left" else 1, 0), gap=.002, r=.003)
    if open_:                                                                                    # the low room under the bed: a lid on the right
        a = back - .16
        s.panel("LOCKER LID", "right", rounded([(-1.90, .455), (a, .455), (a, .880), (-1.90, .880)], .04, 5), **fine)
        slots(s, v, [(LOUVRES[0] + .22, LOUVRES[1], z) for z in (.735, .775, .815, .855)])
    elif i == "split":
        slots(s, v, [(*LOUVRES, z) for z in np.linspace(.832, 1.126, 9)])
    else:                                                                                        # a slender sickle beside the last window
        o = through([(-2.872, 1.703), (-2.925, 1.640), (-2.962, 1.540), (-2.976, 1.440), (-2.972, 1.352), (-2.900, 1.348), (-2.876, 1.450), (-2.862, 1.580), (-2.846, 1.698)], .02, closed=True)
        s.sunk("AIR SLOT", s.by("side", o), .045, "black", "dark", (0, -1, 0), gap=.002, r=.005)
        if near:
            for z in np.linspace(1.375, 1.665, 9):
                x = [q for q in cross_x(o, z)]
                if len(x) > 1:
                    s.strip("AIR SLOT FIN", "body", [(x[0] - .002, z), ((x[0] + x[-1]) / 2, z + .004), (x[-1] + .002, z + .008)], [(-.030, -.016), (-.004, -.012), (-.001, -.006), (-.001, .004), (-.028, .001)], "side")
    s.panel("FUEL FLAP", "right", rect(-2.432, .908, -2.290, 1.052, .030, 5) if i == "split" and not open_ else rect(-2.140, .700, -1.990, .860, .030, 5) if open_ else rect(-2.460, .965, -2.300, 1.105, .030, 5), gap=.004, r=.003, depth=.014)


def cross_x(o, z):
    P, Q = o, np.roll(o, -1, 0)
    on = (P[:, 1] - z) * (Q[:, 1] - z) < 0
    return sorted(P[on, 0] + (Q[on, 0] - P[on, 0]) * (z - P[on, 1]) / (Q[on, 1] - P[on, 1]))


def slots(s, v, where):
    """Pressed louvres: a dark slit under each lip of the sheet."""
    L = []
    for x0, x1, z in where:
        s.cut("AIR SLOT", s.by("side", rounded([(x1, z - .006), (x0, z - .006), (x0, z + .006), (x1, z + .006)], .0055, 3)), "dark", gap=.001, r=.0015, depth=.012, lift=-.006)
        xs = np.linspace(x0 + .004, x1 - .004, 9 if v.near else 2)
        P, N = s.line([(x, z + .010) for x in xs], "side")
        e = np.clip(1 - (np.abs(np.linspace(-1, 1, len(xs)))) ** 6, .12, 1)
        P = P - N * (.009 * (1 - e))[:, None]
        L.append(bar("AIR SLOT LIP", "body", P, [(-.004, .012), (.004, .008), (.0095, -.002), (.0095, -.010), (.0070, -.011), (.0050, -.004), (-.004, .002)], N, angle=60))
    v.pair(L)


def rear(s, v, van, face):
    i, near, open_ = face.id, v.near, van.form in OPEN
    fine = dict(gap=.0055, r=.004, depth=.026)
    if not open_:
        rubbered(s, "REAR GLASS", "back", REAR_GLASS[i], .010)
        s.panel("TAILGATE", "back", sym(TAILGATE[i]), **fine)
    lid = ENGINE_LID[i]
    if open_:
        lid = np.minimum(lid, [9, .905])
    s.panel("ENGINE LID", "back", lid, **fine)


def rail(s, v, face, van, back):
    """The drip rail: a small gutter all round the roof, further out over the screen."""
    M = (getattr(s.S, "whole", None) or s.S.solid).slice(face.rail).to_polygons()
    o = max((np.asarray(q) for q in M), key=len)
    n = 150 if v.close else 72 if v.near else 24
    o = resample(o, n)
    if np.sum(o[:, 0] * np.roll(o[:, 1], -1) - o[:, 1] * np.roll(o[:, 0], -1)) < 0:
        o = o[::-1]
    d = np.roll(o, -1, 0) - np.roll(o, 1, 0)
    N = np.stack([d[:, 1], -d[:, 0], 0 * d[:, 0]], 1)
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    P = np.column_stack([o, np.full(len(o), face.rail)]) + N * (.004 + (.016 if face.id == "split" else .003) * np.clip(N[:, 0], 0, 1) ** 2)[:, None]
    P[:, 2] += -.004 * np.clip(N[:, 0], 0, 1)
    closed = True
    if van.form in OPEN:                                                                         # it ends at the cab's back wall
        on = P[:, 0] > back + .004
        k = int(np.flatnonzero(~np.roll(on, 1) & on)[0])
        P, N = np.roll(P, -k, 0)[:on.sum()], np.roll(N, -k, 0)[:on.sum()]
        closed = False
    sec = [(-.022, -.012), (.004, -.012), (.016, -.008), (.021, .000), (.021, .007), (.0175, .008), (.0165, .001), (.012, -.003), (.002, -.004), (-.006, .006), (-.022, .016)]
    v.out.append(bar("DRIP RAIL", "body", P, sec, N, closed=closed, angle=50))


def things(s, v, van, face, back):
    """What sits on the sheet: bumpers, handles, hinges, mirrors, wipers, rear lamps, plates."""
    out, near, i, open_ = v.out, v.near, face.id, van.form in OPEN
    # ---- bumpers
    if i == "split":
        out += X.bumper(s, "FRONT BUMPER", .355, .46, .104, "cream", high=.112)
        out += X.bumper(s, "REAR BUMPER", .382, -2.86, .106, "cream", True, high=.112)
    else:
        out += X.bumper(s, "FRONT BUMPER", .432, .52, .068, "cream", high=.130)
        out += X.bumper(s, "REAR BUMPER", .452, -2.96, .072, "cream", True, high=.128, near=-.005)
    # ---- handles, hinges, lock
    L, R = [], []
    L += X.lever_handle(s, -.345 if i == "split" else -.275, 1.030 if i == "split" else 1.055, "side", 1)
    if near:
        for z in (.545, 1.085) if i == "split" else ():
            P, N = s.line([(DOOR_FRONT["split"][0][0], z)], "front")
            L += X.hinge(s, P[0], N[0] * .5 + [0, .5, 0])
    if not open_ and van.side_door != "none":
        a, m, b = SIDE_DOOR[i]
        q = X.lever_handle(s, (m + .045) if m else a - .075, 1.030 if m else 1.055, "side", 1 if m else -1)
        if m and near:
            for x in (a + .012, b - .012):
                for z in (.62, 1.12):
                    P, N = s.line([(x, z)], "side")
                    q += X.hinge(s, P[0], N[0])
        R += q
        if van.side_door == "both":
            L += [p.moved() for p in q]
    if van.form == "chassis_crew":
        R += X.lever_handle(s, -1.150, 1.030, "side", 1)
    if near and open_:
        for x in (back - .30, -1.76):
            P, N = s.line([(x, .868)], "side")
            R.append(revolve("LOCKER LOCK", "chrome", [(0, .012), (.012, .010), (.014, 0)], 14, "x").moved(X.turned(N[0]), P[0]))
    out += [p.mirrored() for p in R]
    # ---- mirrors
    L += X.arm_mirror(s, v, (.560, 1.215) if i == "split" else (.650, 1.225), 12, (.490, .850, 1.300) if i == "split" else (.560, .840, 1.330), (.058, .092) if i == "split" else (.066, .100))
    v.pair(L)
    if near:
        out += X.wipers(s, 1.262, 1.352, ((.470, .100), (-.190, -.560))) if i == "split" else X.wipers(s, 1.192, 1.300, ((.560, .050), (-.040, -.560)))
        x = .66
        P, N = s.line([(x, 1.20)], "right")
        out.append(tube("AERIAL", "chrome", [P[0], P[0] + N[0] * .05 + [0, 0, .06], P[0] + N[0] * .05 + [-.02, 0, .85]], [.007, .004, .0018], 6))
        top = float(SCREEN[i][:, 1].max())
        for y0, y1 in ((-.52, -.03), (.03, .52)):                                                # the sun shades, folded up behind the glass's upper edge
            P, N = s.line([(y, top - .018 * abs(y)) for y in np.linspace(y0, y1, 9)], "front")
            out.append(bar("SUN SHADE", "cream", P - N * .055, [(-.006, -.068), (.006, -.068), (.006, .030), (-.006, .030)], N, angle=40))
        P, N = s.line([(0, top - .055)], "front")                                                # the driver's mirror
        c = P[0] - N[0] * .10
        out += [rbox("CAB MIRROR", "black", (.016, .200, .052), c, .012, 2), tube("CAB MIRROR FOOT", "chrome", [P[0] - N[0] * .035 + [0, 0, .010], c + [.006, 0, 0]], .006, 8)]
    # ---- rear lamps, plate, lock
    L, lamps = [], []
    if i == "split":
        for y, z, r, nm, kind, mat, fn in ((.588, .650, .046, "tail", "tail", "lens_red", {}),):
            P, N = s.line([(y, z)], "back")
            n = N[0] * [1, .55, 0]
            a, b = X.small_round("TAIL LAMP", nm + ".L", kind, P[0], n, r, .026, mat, tall=1.42, fine=v.close, **fn)
            q = tagged(revolve("STOP LAMP DOME", "lens_red", [(0, .026), (r * .45, .026 * .93), (r * .45, .010)], 24 if near else 8, "x", 60), "stop.L", "face")      # the brake light: the middle of the same glass
            q.V = q.V * [1, 1, 1.42] + [.0008, 0, 0]
            q = q.moved(X.turned(n), P[0])
            L += [*a, q]
            lamps += [*b, lamp_over("stop.L", "stop", [q], (-1, 0, 0))]
        P, N = s.line([(.592, .765)], "back")
        p = tagged(dress(s.S, "INDICATOR REAR", "lens_amber", P[0] + N[0] * .010, N[0], (.070, .034, .020), .008), "turn_rear.L", "face")
        L.append(p), lamps.append(lamp_over("turn_rear.L", "indicator", [p], (-1, 0, 0), function="left"))
    else:
        P, N = s.line([(.602, .735)], "back")
        n = N[0]
        o = rounded([(-.054, -.098), (.054, -.098), (.054, .098), (-.054, .098)], .046, 6 if near else 2)
        M = np.stack([X.turned(n)[:, 1], X.turned(n)[:, 2], X.turned(n)[:, 0]], 1)
        L.append(plate("TAIL LAMP BEZEL", "chrome", grown(o, .008), TOP, -.012, .012, .005).moved(M, P[0]))
        for z0, z1, nm, kind, mat, fn in ((.030, .098, "turn_rear", "indicator", "lens_amber", {"function": "left"}), (-.026, .030, "tail", "tail", "lens_red", {}), (-.098, -.026, "stop", "stop", "lens_red", {})):
            q = np.asarray(max((cross(grown(o, -.002)) ^ cross(rect(-.2, z0 + .001, .2, z1 - .001, 0, 1))).to_polygons(), key=len))
            p = tagged(plate("TAIL LAMP DOME", mat, q, TOP, 0, .024, .009).moved(M, P[0]), nm + ".L", "face")
            L.append(p), lamps.append(lamp_over(nm + ".L", kind, [p], (-1, 0, 0), **fn))
        P, N = s.line([(.602, .895)], "back")
        p = tagged(dress(s.S, "REVERSING LAMP", "lens_white", P[0] + N[0] * .010, N[0], (.096, .046, .022), .008), "reversing.L", "face")
        L.append(p), lamps.append(lamp_over("reversing.L", "reversing", [p], (-1, 0, 0)))
        if near:
            L.append(dress(s.S, "REVERSING LAMP RING", "chrome", P[0] + N[0] * .003, N[0], (.108, .058, .014), .005))
        for x, z, mat, tag, kind in ((.655, .560, "reflex_amber", "side_1", "side_marker"), (-3.000, .600, "lens_red", "side_2", "side_marker")):
            P, N = s.line([(x, z)], "side")
            p = tagged(dress(s.S, "SIDE MARKER", mat, P[0] + N[0] * .008, N[0], (.092, .036, .016), .005), tag + ".L", "face")
            L.append(p), lamps.append(lamp_over(tag + ".L", kind, [p], (0, 1, 0)))
            if near:
                L.append(dress(s.S, "SIDE MARKER RING", "chrome", P[0] + N[0] * .002, N[0], (.104, .048, .010), .004))
    P, N = s.line([(.590, .607) if i == "split" else (.602, .664)], "back")                       # the reflector, set in the lamp's lower end
    p = tagged(revolve("REFLECTOR DISC", "lens_red", [(0, .004), (.013, .003), (.015, -.004)], 16 if near else 6, "x").moved(X.turned(N[0]), P[0] + N[0] * (.018 if i == "split" else .024)), "reflector.L", "face")
    L.append(p), lamps.append(lamp_over("reflector.L", "reflector_red", [p], (-1, 0, 0)))
    v.pair(L, lamps)
    z = .632 if i == "split" else .735
    P, N = s.line([(0, z)], "back")
    n = np.array([-1.0, 0, 0])
    out.extend(number_plate(P[0] + n * .012, n))
    P, N = s.line([(0, z + .125)], "back")
    out.append(X.soft_box("PLATE HOOD", "chrome", (.045, .115, .034), P[0] + n * .016, near, 0, .012))
    p = tagged(rbox("PLATE LAMP", "white_lamp", (.020, .080, .004), P[0] + n * .022 - [0, 0, .018], .001, 1), "plate", "face")
    out.append(p), v.lamps.append(lamp_over("plate", "plate", [p], (0, 0, -1)))
    x = float(s.front_x(0, .50)) + (.104 if i == "split" else .068) + .030
    out.extend(number_plate(np.array([x + .010, 0, .358 if i == "split" else .435]), np.array([1.0, 0, 0])))
    if near:
        for q in ((0, 1.010 if i == "split" else 1.060),) * (not open_) + ((0, .487 if i == "split" else .553),):
            P, N = s.line([q], "back")
            out += [revolve("LID LOCK", "chrome", [(0, .024), (.013, .022), (.016, .012), (.024, .005), (.026, 0)], 22, "x").moved(X.turned(N[0]), P[0]), dress(s.S, "LID LOCK", "chrome", P[0] + N[0] * .026, N[0], (.018, .058, .012), .005)]
        for y in (.330, -.330):
            zt = float(ENGINE_LID[i][:, 1].max()) - .008 if not open_ else .905
            P, N = s.line([(y, zt)], "back")
            out.append(rbox("LID HINGE", "body", (.016, .044, .020), P[0] + N[0] * .005, .005, 1))


def cab_back(s, v, van, face, back):
    """The pick-up's back wall with its window, and the flat floor behind it."""
    M = (getattr(s.S, "whole", None) or s.S.solid).rotate((0.0, -90.0, 0.0)).slice(back + .002).to_polygons()
    o = max((np.asarray(q)[:, ::-1] * [1, -1] for q in M), key=lambda q: np.ptp(q[:, 0]) * np.ptp(q[:, 1]))
    o = resample(o, 90 if s.near else 22)
    z0 = DECK - .02
    wall = cross(o) ^ cross(rect(-2, z0, 2, 4, 0, 1))
    hole = rounded([(-.480, 1.305), (.480, 1.305), (.440, 1.625), (-.440, 1.625)], .07, 6 if s.near else 2)
    wall = wall - cross(hole) if s.near else wall
    for z, z2 in ((0, face.belt), (face.belt, 4)):                                               # in two colours as the sides
        v.out.append(solid("CAB BACK", "body", prism(wall ^ cross(rect(-2, z, 2, z2, 0, 1)), FRONT, back, back + .014), 30))
    if s.near:
        v.out += [plate("CAB BACK WINDOW", "pane", hole, FRONT, back + .004, back + .008, 0), bar("CAB BACK RIM", "rubber", np.column_stack([np.full(len(hole), back), hole]), [(-.004, -.008), (.008, -.008), (.010, 0), (.008, .008), (-.004, .008)], [-1.0, 0, 0], closed=True)]
    else:
        v.out.append(plate("CAB BACK WINDOW", "gloss", hole, FRONT, back - .004, back + .002, 0))
    q = max((np.asarray(p) for p in (getattr(s.S, "whole", None) or s.S.solid).slice(DECK - .004).to_polygons()), key=len)
    deck = cross(resample(q, 120 if s.near else 30)).offset(-.004) ^ cross(rect(-9, -2, back + .006, 2, 0, 1))
    v.out.append(solid("DECK", "body", prism(deck, TOP, DECK - .020, DECK - .001), 30))


def two_tone(v, face, van):
    """Every painted piece in two along the dividing line: below it zone 0, above it zone 1."""
    got = []
    for p in v.out:
        if p.mat != "body" or p.lamp or p.name in ("HEAD LAMP BARREL", "DASHBOARD"):
            got.append(p)
            continue
        up = above(p.V[p.T].mean(1), face) > 0
        if up.all() or not up.any() or not v.near and p.name != "BODY" and "DOOR" not in p.name and p.name != "TAILGATE":
            got.append(replace(p, zone=1 if up.mean() > .5 else 0))
            continue
        got += [replace(piece(p, p.T[~up], p.node), zone=0), replace(piece(p, p.T[up], p.node), zone=1)]
    v.out[:] = got


BACK, FLOOR, TRACK = -.430, .480, (.6875, .680)


def for_far(v):
    """The van without what is too small to be seen from there: its triangles are worth more in the outline."""
    m = make(v)
    m.parts = [p for p in m.parts if not p.name.startswith(("DRIP RAIL", "AIR SLOT LIP", "ENGINE", "PLATE HOOD", "PLATE LAMP", "INDICATOR BEZEL", "TAIL LAMP BEZEL")) or p.name == "ENGINE LID"]
    return m


def distant(v):
    """Further away than Traffic, in its two colours: the thin skin is cut along the dividing line (a white roof that turned red far away would show)."""
    face, limit = F.FACES[v.face], van_kit.MOST["distant"]
    for less in range(70, 400, 30):
        m = far_off(for_far, v, limit - less)
        m.parts = [q for p in m.parts for q in (cut_in_two(p, face) if p.mat == "body" and not p.lamp else [p])]
        if van_kit.triangles(m.parts) <= limit:
            break
    return m


def cut_in_two(p, face):
    """A coarse piece in two along the dividing line itself: every triangle it runs through is cut there (those of the nose in four first, so the V keeps its shape)."""
    V, T = [tuple(q) for q in p.V - [0, 0, RIDE]], p.T
    off = lambda P: (lambda s: np.where(np.abs(s) < .025, 0, s))(above(P, face))                          # noqa: E731 – a corner nearly on the line counts as on it: no slivers
    s = off(np.array(V))
    split = lambda s, T: (s[T].min(1) < 0) & (s[T].max(1) > 0)                                                 # noqa: E731
    N = np.array(V)[T]
    more = (N[:, :, 0].min(1) > .55) & (split(s, T) | (off(N.mean(1)) * s[T].mean(1) < 0)) if face.id == "split" else np.zeros(len(T), bool)
    if more.any():
        P = N[more]
        M = (P + np.roll(P, -1, 1)) / 2
        at = len(V) + 3 * np.arange(len(P))[:, None] + np.arange(3)
        V += [tuple(q) for q in M.reshape(-1, 3)]
        a, b, c = T[more].T
        x, y, z = at.T
        T = np.concatenate([T[~more], np.stack([a, x, z], 1), np.stack([x, b, y], 1), np.stack([z, y, c], 1), np.stack([x, y, z], 1)])
        s = off(np.array(V))
    out = {0: [], 1: []}
    met = {}

    def between(a, b):
        k = (min(a, b), max(a, b))
        if k not in met:
            lo, hi = (np.array(V[q]) for q in (k if s[k[0]] < s[k[1]] else k[::-1]))
            for _ in range(12):
                q = (lo + hi) / 2
                lo, hi = (q, hi) if above(q[None], face)[0] < 0 else (lo, q)
            met[k] = len(V)
            V.append(tuple((lo + hi) / 2))
        return met[k]
    for t in T.tolist():
        up = [bool(s[q] > 0) for q in t]
        if s[t].min() >= 0 or s[t].max() <= 0:
            out[int(s[t].sum() > 0)].append(t)
            continue
        i = up.index(sum(up) == 1)                                                                # the corner that is alone on its side
        a, b, c = t[i], t[(i + 1) % 3], t[(i + 2) % 3]
        d, e = between(a, b), between(a, c)
        out[int(up[i])].append([a, d, e])
        out[int(not up[i])] += [[d, b, c], [d, c, e]]
    W = np.array(V) + [0, 0, RIDE]
    return [replace(van_kit.part(p.name, p.mat, W, np.array(t), 35, p.node), zone=z) for z, t in out.items() if t]


def seam(v):
    face, open_ = F.FACES[v.face], v.form in OPEN
    back = CAB.get(v.form, BACK)
    long = round(face.front - face.rear, 4)
    d = SIDE_DOOR[face.id]
    wheel = (.20, .42, 1.045 + RIDE, 1.02, .22) if face.id == "split" else (.27, .42, 1.030 + RIDE, .98, .22)
    return VanSeam(driver=(-.18, .42, .802 + RIDE), wheel=wheel, beside=(0., -.42), front=face.front, width=1.75 if face.id == "split" else 1.76, back=back, floor=DECK + RIDE if open_ else FLOOR, half=.74, half_top=.62, tail=-2.02, side=(d[0], d[2]), boxes=(.52, .52), arch=.36, ceiling=.07,
                   top=(-.35, -2.55, .56) if not open_ else (-.05, round(back + .05, 4), .50), dip=.02, bed={("split", "chassis"): 2.65, ("curved", "chassis"): 2.80, ("split", "chassis_crew"): 1.75, ("curved", "chassis_crew"): 1.90}.get((face.id, v.form), 0.0), mounts={"bumper": Mount((face.front, 0.0, .45), (1.0, 0.0, 0.0), .70, .11)}, long=long)


# --------------------------------------------------------------------------------------------- what can be changed for another part (``van_parts/classic.py``)
def by_face(split, curved):
    return lambda v: split if v.face == "split" else curved


_T = ("classic", "old")
_LAMP = {"split": {"at": (.800, .508, .770), "outline": ((-.145, -.130), (.130, -.130), (.170, .0), (.172, .292), (.012, .292), (-.030, .130), (-.145, .130)), "bow": ((-.140, .055), (0, 0), (.120, -.070), (.162, -.120)), "lean": ((-.120, .003), (0, 0), (.120, -.016), (.210, -.035), (.280, -.060))},
         "curved": {"at": (.930, .522, .788), "outline": ((-.125, -.115), (.010, -.275), (.200, -.275), (.200, -.170), (.125, -.100), (.125, .125), (-.125, .125)), "bow": ((-.120, .025), (0, 0), (.120, -.045), (.148, -.062), (.228, -.260)), "lean": ((-.260, -.018), (-.120, -.005), (0, 0), (.120, -.004))}}
_BUMP = {"split": {"at": (.902, 0, .355), "outline": ((-.880, -.085), (.880, -.085), (.880, .135), (-.880, .135)), "bow": ((-.853, -.600), (-.80, -.484), (-.75, -.354), (-.70, -.263), (-.60, -.156), (-.45, -.074), (-.25, -.028), (.25, -.028), (.45, -.074), (.60, -.156), (.70, -.263), (.75, -.354), (.80, -.484), (.853, -.600))},
         "curved": {"at": (.962, 0, .432), "outline": ((-.845, -.085), (.845, -.085), (.845, .085), (.500, .085), (.460, .165), (-.460, .165), (-.500, .085), (-.845, .085)), "bow": ((-.826, -.620), (-.800, -.560), (-.780, -.500), (-.750, -.354), (-.700, -.180), (-.600, -.092), (-.450, -.050), (-.250, -.028), (.250, -.028), (.450, -.050), (.600, -.092), (.700, -.180), (.750, -.354), (.780, -.500), (.800, -.560), (.826, -.620))}}
_REAR = {"split": {"at": (-3.110, 0, .382), "outline": ((-.900, -.130), (.900, -.130), (.900, .150), (-.900, .150)), "bow": ((-.880, -.400), (-.80, -.226), (-.75, -.161), (-.70, -.125), (-.60, -.040), (0, 0), (.60, -.040), (.70, -.125), (.75, -.161), (.80, -.226), (.880, -.400))},
         "curved": {"at": (-3.248, 0, .452), "outline": ((-.910, -.130), (.910, -.130), (.910, .160), (-.910, .160)), "bow": ((-.876, -.400), (-.788, -.161), (-.742, -.094), (-.70, -.057), (-.60, -.022), (0, 0), (.60, -.022), (.70, -.057), (.742, -.094), (.788, -.161), (.876, -.400))}}
_NOSE = {"split": {"at": (.864, 0, .985), "outline": tuple((round(float(y), 3), round(float(z), 3)) for y, z in circle_at(0, 0, .335, 16)), "bow": ((-.35, -.030), (-.25, -.013), (0, 0), (.25, -.013), (.35, -.030)), "lean": ((-.33, -.010), (-.10, .020), (0, 0), (.10, -.027), (.20, -.066), (.30, -.112))},
         "curved": {"at": (.983, 0, .800), "outline": tuple((round(float(y), 3), round(float(z), 3)) for y, z in circle_at(0, 0, .150, 16)), "bow": ((-.15, -.003), (0, 0), (.15, -.003))}}
_ARM = {"split": {"at": (.566, .678, 1.218), "outline": corners(-.160, -.055, .050, .200), "bow": ((-.160, .085), (-.100, .055), (-.060, .035), (0, 0), (.060, -.070)), "lean": ((0, 0), (.100, -.050), (.180, -.130))},
        "curved": {"at": (.654, .718, 1.225), "outline": corners(-.170, -.055, .050, .210), "bow": ((-.254, .068), (-.154, .058), (-.054, .030), (0, 0), (.046, -.049)), "lean": ((-.055, .016), (0, 0), (.095, -.004), (.175, -.150))}}
SLOTS = (
    Slot("bumper", _BUMP["split"]["at"], _BUMP["split"]["outline"], drawn=("FRONT BUMPER", "NUMBER PLATE@front"), open=False, room=(.12, .30), tags=_T, sized=by_face(_BUMP["split"], _BUMP["curved"])),
    Slot("headlamps", _LAMP["split"]["at"], _LAMP["split"]["outline"], drawn=("HEAD LAMP", "POSITION LAMP", "INDICATOR@front"), pair=True, open=False, room=(.20, .14), form="classic", tags=_T, sized=by_face(_LAMP["split"], _LAMP["curved"])),
    Slot("badge", _NOSE["split"]["at"], _NOSE["split"]["outline"], drawn=("BADGE",), open=False, room=(.03, .25), tags=_T, bare=True, sized=by_face(_NOSE["split"], _NOSE["curved"])),
    Slot("grille", (.972, 0, 1.049), corners(-.436, -.056, .436, .056), drawn=("GRILLE",), room=(.10, .05), tags=_T, bow=((-.436, -.030), (-.25, -.009), (0, 0), (.25, -.009), (.436, -.030)), lean=((-.056, .006), (0, 0), (.056, -.008)), only={"face": ("curved",), "van_face": ("curved",)}),
    Slot("mirrors", _ARM["split"]["at"], _ARM["split"]["outline"], look="side", drawn=("MIRROR",), pair=True, open=False, room=(.05, .47), tags=_T, sized=by_face(_ARM["split"], _ARM["curved"])),
    Slot("rearbumper", _REAR["split"]["at"], _REAR["split"]["outline"], "rear", drawn=("REAR BUMPER", "REFLECTOR"), open=False, room=(.12, .30), tags=_T, must=("reflector_red",), sized=by_face(_REAR["split"], _REAR["curved"])),
)
FIELDS = (Field("age", "Condition", (Option("kept", "Well kept", 5), Option("restored", "Restored, shining", 3), Option("faded", "Faded", 2), Option("rusty", "Rusty", 1)), False, "Condition"),
          Field("face", "Front", (Option("split", "Windscreen in two halves (until 1967)", 1), Option("curved", "One curved windscreen (until 1979)", 1)), True, "Van"),
          Field("sky", "Roof windows", (Option("none", "None", 5), Option("windows", "Small windows along the roof", 1)), True, "Van"),
          Field("curtains", "Curtains", (Option("none", "None", 3), Option("orange", "Orange", 1), Option("cream", "Cream", 1)), True, "Van"),
          Field("awning", "Awning", (Option("none", "None", 8), Option("rolled", "Rolled up", 1.5), Option("out", "Out, on two poles", .4)), True, "Van"))
van_kit.RIMS.update(classic=X.painted_wheel, whitewall=X.painted_wheel)
MODULE = VanType("classic", "Classic van", make, seam=seam, waist=lambda v: F.FACES[v.face].belt + RIDE, fields=(*FIELDS, *van_full.CLASSIC), full=True,
                 steps=(Step("l1", WB, 4.280, ("low", "medium", "high", "extra_high"), ("closed", "crew", "half", "glazed", "chassis", "chassis_crew")),),
                 roofs={"low": Roof(1.940, .08), "medium": Roof(2.045, 0.0), "high": Roof(2.300, 0.0), "extra_high": Roof(2.950, 0.0)}, forms={"closed": 2, "crew": 1, "half": 1, "glazed": 4, "chassis": 1, "chassis_crew": .6},
                 sides=("right", "none", "both"), rears=("gate",), drives=("rear",), powers=("engine_rear",), tyre=(.332, .165, .1778), track=TRACK, rims=("classic", "whitewall", "steel_old", "slots"), gross={"rear": 2.07}, kerb=1.070, behind=(.50, .37),
                 seats=3, usual={"rear_doors": "gate", "wall": "none", "body": "classic_bed"}, colour="RAL 5024", often=.15, belt=True, slots=SLOTS, gives=("classic", "own_frame"),
                 words={"length": {"l1": "4.28 m, or 4.42 m with the curved windscreen"}, "roof": {"low": "Steel roof", "medium": "Lifting roof, down", "high": "High roof", "extra_high": "Lifting roof, up"},
                        "side_door": {"right": "Side door on the right", "both": "Side doors on both sides"}, "form": {"chassis": "Pick-up", "chassis_crew": "Pick-up with crew cab"}},
                 odds={"roof": {"low": 6, "medium": 1.5, "high": .5, "extra_high": .5}, "wall": {"none": 4, "solid": 2, "window": 1}},
                 rules=(Rule({"van_sky": "windows"}, {"form": ("closed", "crew", "half", "chassis", "chassis_crew")}, "The small roof windows belong to the bus with windows all round"),
                        Rule({"van_sky": "windows"}, {"van_face": "curved"}, "The small roof windows ended with the windscreen in two halves"),
                        Rule({"van_sky": "windows"}, {"roof": ("medium", "high", "extra_high")}, "A camper's roof leaves no place for the small roof windows"),
                        Rule({"form": ("chassis", "chassis_crew")}, {"van_awning": ("rolled", "out")}, "A pick-up has no side to hang an awning on"),
                        Rule({"form": ("chassis", "chassis_crew")}, {"body": "none"}, "The classic pick-up always has its own bed")),
                 about="The classic bus with its engine at the rear, two faces: van, bus, camper and pick-up")
