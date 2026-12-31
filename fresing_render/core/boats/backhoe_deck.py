"""0890e4 · House, survey desk, stores and services of the working pontoon."""

import math

import numpy as np

from . import fit as F
from . import plain as P
from . import ship_kit as K
from . import steel_house as S


def survey(p, out, x, y, z, k=1):
    """Same bed and actual tip as in the section on the review page."""

    def face(name, mat, w, h, u, v, d):
        out.append(P.rbox(name, mat, (0.007 * k, w * k, h * k), (x - d * k, y + u * k, z + v * k)))

    face("SURVEY", "console", 0.82, 0.54, 0, 0, 0)
    face("SURVEY GLASS", "screen", 0.75, 0.44, 0, 0, 0.005)
    face("GRADE", "lit_green", 0.67, 0.008, 0, -0.17, 0.012)
    face("SEA LEVEL", "lit_white", 0.67, 0.005, 0, -0.17 + 0.012 * (p.water - p.bed) / p.k, 0.012)

    def place(pin):
        a, b, h = p.point(pin) / p.k
        return (x - 0.019 * k, y + k * (0.31 - 0.023 * math.hypot(a, b)), z + k * (-0.17 + 0.012 * (h - p.bed / p.k)))

    joints = [place(i) for i in ("heel", "elbow", "wrist", "tooth")]
    out.append(P.tube("SURVEY ARM", "lit_amber", joints, 0.007 * k, 8))
    out.append(P.rbox("TIP", "lit_red", np.array([0.012, 0.025, 0.025]) * k, joints[-1]))
    above = p.point("tooth")[2] - p.bed
    out.extend(
        F.letters(
            f"{above:.2f} M",
            0.046 * k,
            lambda a, b: ((x - 0.022 * k, y - 0.22 * k - a, z + 0.125 * k + b), (-1, 0, 0)),
            mat="lit_green",
            name="ABOVE GRADE",
        )
    )


def _house(p, v, out, many, lamps):
    x = -0.58 * p.length
    w = min(4.5, p.beam * 0.28)
    h = 2.6 if p.length >= 42 else 0
    if h:
        wall = S.Walls([(x - 2.7, -w), (x + 2.7, -w), (x + 2.7, w), (x - 2.7, w)], 0, h, r=0.26)
        wall.door(1, w, 0)
        for i in (0, 2):
            for d in (1, 2.7, 4.4):
                wall.window(i, d, 1.56, 0.62, 0.75)
        out.extend(wall.parts())
        many.extend(wall.many)
        out.append(P.rbox("LANDING", "upper", (6.3, 2 * w + 0.8, 0.14), (x, 0, h - 0.065)))
        many += K.guard([(x + 3.1, -w - 0.32, h), (x + 3.1, w + 0.32, h), (x - 3.1, w + 0.32, h), (x - 3.1, -w - 0.32, h)])
        out.extend(K.stair((x + 3.24, -w - 0.96, 0), (x - 0.56, -w - 0.96, h), 0.82))
        out.append(P.rbox("STAIR LANDING", "grating", (1.6, 1.38, 0.13), (x - 1.36, -w - 0.69, h - 0.06)))
        many += K.guard([(x - 0.56, -w - 1.35, h), (x - 2.1, -w - 1.35, h), (x - 2.1, -w - 0.32, h)])
    b = w * 0.74
    room = S.Walls([(x - 2.2, -b), (x + 2.2, -b), (x + 2.2, b), (x - 2.2, b)], h, h + 2.58, r=0.14, back=1.48)
    room.door(0, 0.91, h)
    n = 6 if b > 3 else 4
    for i in (1, 3):
        for d in np.linspace(0.59, 2 * b - 0.59, n):
            room.window(i, d, h + 1.49, (2 * b - 0.42) / n - 0.115, 1.33, 0.065)
    for i in (0, 2):
        for d in (2.24, 3.54) if i == 0 else (0.86, 2.2, 3.54):
            room.window(i, d, h + 1.49, 1.10, 1.33, 0.065)
    # The occupied bridge needs a clear sight line from the seats through the panes.
    out.extend(part for part in room.parts() if part.name != "ROOM")
    many.extend(room.many)
    z = h + 2.58
    out.extend(
        [
            P.rbox("VISOR", "upper", (5.06, 2 * b + 0.66, 0.17), (x, 0, z + 0.065), 0.08),
            P.cyl("MAST", "upper", (x - 1, 0, z), (x - 1, 0, z + 4.5), 0.107, 14, r2=0.061),
        ]
    )
    if v.near:
        out.append(P.cyl("MAST STOOL", "upper", (x - 1, 0, z), (x - 1, 0, z + 0.72), 0.34, r2=0.14))
        for dz in (2.0, 3.45):
            out.append(P.cyl("YARD", "upper", (x - 1, -1.25, z + dz), (x - 1, 1.25, z + dz), 0.057))
            for s in (-1, 1):
                out.extend(F.whip((x - 1, s * 1.12, z + dz), 1.25))
        out.extend(F.dome((x + 0.86, 0, z + 0.15), 0.3))
        out.extend(F.helm(x + 1.44, 0, h + 0.075, w=2 * b - 1.2, seats=(-0.82, 0.82)))
        lamps.append(S.rooms_lit(out, (x, 0, h + 2.25)))
        for s in (-1, 1):
            lamps.append(F.nav(out, "side" + str(s), "side_red" if s > 0 else "side_green", (x + 1, s * b, z + 0.28), board=True))
            for i in (-1, 1):
                at = (x + i * 2.35, s * (b + 0.16), z + 0.34)
                out.append(P.cyl("WORK BRACKET", "steel", (at[0], at[1], z + 0.14), at, 0.04))
                lamps.append(F.flood(out, f"house{s}_{i}", at, (i, s * 0.65, -0.7)))
        lamps.append(F.nav(out, "mast", "masthead", (x - 1, 0, z + 4.62)))
        for i in range(2):
            out.extend(F.raft((x - 1.6 + 1.85 * i, w + 0.86, 0), l=1.6, r=0.37))
        out.extend(F.lifebuoy((x + 2.28, b - 0.5, h + 0.53), (1, 0, 0), 0.34))
        out.extend(F.lifebuoy((x - 2.28, b - 0.5, h + 0.53), (-1, 0, 0), 0.34))
        for s in (-1, 1):
            out.extend(S.cabinet((x + 2.77, s * 1.32, 0.82), (0.2, 0.62, 0.78)))
    else:
        out.append(P.rbox("WINDOW BAND", "glass", (4.45, 2 * b + 0.04, 1.22), (x, 0, h + 1.5)))
    if v.close:
        out.append(P.rbox("DESK", "console", (0.18, 1.66, 0.47), (x + 1.5, 0.32, h + 1.26)))
        survey(p, out, x + 1.40, 0, h + 1.47)
        for i in range(3):
            y = 0.62 + i * 0.19
            out.append(P.cyl("GAUGE", "white", (x + 1.4, y, h + 1.22), (x + 1.45, y, h + 1.22), 0.067))
            locked = p.jack(i == 2)[2]
            for dz, on in ((1.32, not locked), (1.39, locked)):
                out.append(P.rbox("PIN LIGHT", "lit_green" if on else "black", (0.05, 0.04, 0.04), (x + 1.4, y, h + dz)))


def _below(p, v, out):
    d = v.depth
    z = 0.15 - d
    # Full depth webs stop short of the through wells.
    for f in (0.25, 0.51, 0.65, 0.90):
        x = p.stern * f
        if all(not a - 0.1 < x < b + 0.1 for a, b, _, _ in p.wells):
            out.append(P.rbox("BULKHEAD", "lining", (0.018, p.beam - 0.12, d - 0.08), (x, 0, -d / 2)))
    for y in (-2.4, -0.92, 0.92, 2.4):
        out.append(P.rbox("RING GIRDER", "lining", (14 * p.g, 0.06, 0.88), (-5 * p.g, y, -0.47)))
        out.append(P.rbox("GIRDER CAP", "steel", (14 * p.g, 0.35, 0.04), (-5 * p.g, y, -0.92)))
    for x in np.arange(p.stern + 1, p.bow - 1, 2):
        if all(not a - 0.08 < x < b + 0.08 for a, b, _, _ in p.wells):
            out.append(P.rbox("FLOOR FRAME", "lining", (0.06, p.beam - 0.1, 0.4), (x, 0, 0.24 - d)))
    for s in (-1, 1):
        for x in (p.rail, p.rail + 4.8 * p.g):
            out.append(P.rbox("TRIM CELL", "grating", (4.6 * p.g, 1.6, d - 0.68), (x, s * (p.beam / 2 - 1), -d / 2)))
        for i in range(2):
            out.append(P.rbox("DAY TANK", "lining", (2.4, 1.5, 1.6), (-0.39 * p.length + 3 * i, s * (p.beam / 2 - 1.2), z + 1)))
        x = -0.375 * p.length
        y = s * 1.5
        out.append(P.rbox("ENGINE BED", "steel", (3.65, 1.38, 0.25), (x, y, z + 0.13)))
        out.append(P.rbox("GENSET", "grating", (2.32, 1.3, 1.46), (x - 0.64, y, z + 1)))
        out.append(P.cyl("ALTERNATOR", "steel", (x + 0.55, y, z + 1), (x + 1.76, y, z + 1), 0.6))
        out.append(P.tube("EXHAUST", "steel", [(x, y, z + 1.6), (x, s * 3, z + 1.6), (x, s * 3, 0.86)], 0.113))
        out.append(P.cyl("PUMP MOTOR", "box", (x - 3, s * 0.53, z + 0.52), (x - 4.4, s * 0.53, z + 0.52), 0.28))
    out.append(P.rbox("OIL SKID", "steel", (1.8, 1, 0.41), (x - 3.7, 0, z + 0.21)))
    out.append(P.rbox("SWITCHBOARD", "lining", (0.45, 2, 1.8), (x + 2.65, 0, z + 1)))
    for s in (-1, 1):
        out.append(P.rbox("SEA CHEST", "grating", (0.60, 0.17, 0.60), (x + 2, s * (p.beam / 2 - 0.095), z + 0.5)))
        out.append(P.tube("EXCHANGER", "bronze", [(x + 2, s * 1.5, z + 0.5), (x + 2, s * 1.5, z + 1), (x + 1.5, s * 1.5, z + 1)], 0.067))
        out.append(P.cyl("BALLAST PUMP", "bronze", (x - 3.7, s * 1.5, z + 0.27), (x - 3.7, s * 1.5, z + 0.88), 0.34))
        for end in (p.rail, p.rail + 4.8 * p.g):
            out.append(
                P.tube(
                    "BALLAST BRANCH",
                    "steel",
                    [(x - 3.7, s * 1.5, z + 0.6), (x - 3.7, s * 2.7, z + 0.6), (end, s * 2.7, z + 0.6), (end, s * (p.beam / 2 - 1), z + 0.6)],
                    0.05,
                )
            )
        # Two separate sumps. The wash water discharges into a settling box.
        yy = s * 3.35 * p.k
        out.append(P.rbox("SETTLER", "steel", (1.25, 0.84, 0.83), (-2 * p.k, yy, z + 0.92)))
        out.append(
            P.tube("SCUPPER", "steel", [(1.82 * p.k, yy, 0), (1.82 * p.k, yy, -0.41), (-2 * p.k, yy, -0.57), (-2 * p.k, yy, z + 1.24)], 0.05)
        )
        out.append(P.rbox("OILY DRAIN", "engine", (1.27, 0.55, 0.44), (x, s * 2.5, z + 0.33)))
        out.append(P.tube("BUND DRAIN", "steel", [(x, s * 1.5, z + 0.21), (x, s * 2.5, z + 0.21)], 0.0375))
        for i in range(3):
            y = s * (2.58 + 0.1 * i)
            r = 0.014 if i == 2 else 0.03
            feed = (x - 3.7, s * 0.52, z + 0.47)
            fx, fy = p.front
            out.append(
                P.tube(
                    "TOWER SUPPLY",
                    "steel",
                    [feed, (x - 3.7, y, -0.33), (fx + 1.2 * p.g, y, -0.33), (fx + 1.2 * p.g, s * fy, -0.33), (fx + 1.2 * p.g, s * fy, 0)],
                    r,
                )
            )
            if s < 0:
                out.append(
                    P.tube(
                        "CARRIER SUPPLY",
                        "steel",
                        [
                            (x - 3.7, y, -0.33),
                            (p.rail + p.travel, y, -0.33),
                            (p.rail + p.travel, -2.04 * p.g + 0.11 * (i - 1), -0.33),
                            (p.rail + p.travel, -2.04 * p.g + 0.11 * (i - 1), 0.17),
                        ],
                        r,
                    )
                )
    out.append(P.tube("COOLING MAIN", "bronze", [(x + 2, -p.beam / 2, z + 0.5), (x + 2, 0, z + 0.5), (x + 2, p.beam / 2, z + 0.5)], 0.06))


def draw(p, v, out, many, lamps):
    _house(p, v, out, many, lamps)
    w = p.beam / 2
    g = p.g
    if v.close:
        _below(p, v, out)
    if p.beam > 13:
        out.extend(F.container((p.stern + 5, -w + 1.92, 0), 6, mat="box_blue"))
        if v.near:
            parts, _, _ = F.crane((p.stern + 5, w - 2.38, 0), 1.18, mat="upper")
            for part in parts:
                part.node = "body"
            out.extend(parts)
            # Hose terminals seated on the tapered upper face of the stores boom.
            for f in (0.05, 0.95):
                a = math.radians(68)
                r = 1.18
                u = 2.35 * f
                out.append(
                    P.rbox(
                        "HOSE BLOCK",
                        "steel",
                        (0.135, 0.19, 0.15),
                        (
                            p.stern + 5 - r * (u * math.cos(a) - 0.132 * math.sin(a)),
                            w - 2.38,
                            0.62 + r * (1.05 + u * math.sin(a) + 0.132 * math.cos(a)),
                        ),
                    )
                )
    for s in (-1, 1):
        x = -0.375 * p.length
        y = s * 1.5
        out.append(P.rbox("LIFT PANEL", "laydeck", (4, 1.8, 0.12), (x, y, 0.06)))
        out.append(P.rbox("VENT TRUNK", "upper", (0.9, 0.7, 1.36), (x, 3 * s, 0.68), 0.07))
        out.append(P.tube("EXHAUST ELBOW", "engine", [(x, s * 3, 1.32), (x, s * 3, 1.97), (x - 0.38, s * 3, 2.23)], 0.12, 12))
        if v.near:
            out.extend(F.louvre((x + 0.46, 3 * s, 0.84), 0.5, 0.71))
            for xx in (x - 1.7, x + 1.7):
                for yy in (y - 0.64, y + 0.64):
                    out.append(P.rbox("PANEL DOG", "steel", (0.2, 0.08, 0.05), (xx, yy, 0.14)))
            for xx in np.linspace(p.stern + 1.8, p.stern + 9 * g, 4):
                out.extend(F.vent((xx, s * (w - 0.58), 0), h=0.71, r=0.065))
            out.extend(F.ladder((p.stern - 0.1, s * 1.66, p.water - 0.9), (p.stern - 0.1, s * 1.66, 0.48)))
            out.extend(F.lifebuoy((p.stern - 0.09, s * 2.8, 0.72), (-1, 0, 0), 0.36))
            many += K.guard([(p.stern + 0.16, s * 2.15, 0), (p.stern + 0.16, s * (w - 1.12), 0)])
            many += K.guard([(p.stern + 1.22, s * (w - 0.16), 0), (-26 * g, s * (w - 0.16), 0)])
            if s < 0 or p.walking:
                many += K.guard([(-26 * g, s * (w - 0.16), 0), (p.front[0] - 2 * g, s * (w - 0.16), 0)])
    if not v.near:
        return
    for sign in (-1, 1):
        x, y = -0.58 * p.length + 2.99, sign * 1.35
        out.append(P.rbox("FIRE BOX", "red", (0.26, 0.65, 0.71), (x, y, 0.85), 0.03))
        out.append(P.cyl("HYDRANT", "bronze", (x + 0.36, y, 0), (x + 0.36, y, 0.78), 0.065))
        out.append(P.cyl("WASH COUPLING", "bronze", (x + 0.36, y, 0.66), (x + 0.55, y, 0.66), 0.056))
        out.append(
            P.tube(
                "WASH HOSE",
                "rubber",
                [(x + 0.55, y, 0.66), (x + 0.78, y, 0.4), (x + 0.64, y, 0.15), (x + 0.18, y, 0.21), (x + 0.13, y, 0.71)],
                0.027,
                8,
                spline=4,
            )
        )
        for u in (-2.32, 2.32):
            out.append(P.cyl("SOUNDING PIPE", "steel", (p.rail + u * g, sign * (w - 0.94), 0), (p.rail + u * g, sign * (w - 0.94), 0.41), 0.042))
            out.append(
                P.cyl("SOUNDING CAP", "bronze", (p.rail + u * g, sign * (w - 0.94), 0.41), (p.rail + u * g, sign * (w - 0.94), 0.48), 0.063)
            )
    for x in (-13 * g, -23.5 * g):
        out.extend(F.winch((x, w - 1.85, 0), k=1.12))
    out.extend(F.hatch((-0.29 * p.length, -2.38, 0), 0.9, 1, "upper"))
    for x in np.linspace(p.stern + 2, p.front[0] - 2 * g, 10):
        out.extend(F.tyre((x, -w, p.water + 0.11), (0, -1, 0), 0.59, 0.32))
        for t in (-1, 1):
            out.append(
                P.tube(
                    "TYRE LASHING",
                    "rope",
                    [(x + 0.26 * t, -w - 0.18, p.water + 0.5), (x + 0.36 * t, -w, 0), (x + 0.36 * t, -w + 0.14, 0.12)],
                    0.02,
                )
            )
    for s in (-1, 1):
        y = s * 3.35 * p.k
        out.append(P.rbox("GUTTER", "engine", (4.8 * p.k, 0.22, 0.038), (-0.32 * p.k, y, 0.02)))
        for i in range(9):
            out.append(P.rbox("GRATE", "steel", (0.024, 0.27, 0.02), ((1.62 + 0.05 * i) * p.k, y, 0.05)))
