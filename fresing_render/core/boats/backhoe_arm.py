"""0890e4 · Slewing upper works, articulated stick and toothed bucket."""

import math

import numpy as np

from . import fit as F
from . import plain as P
from . import ship_kit as K
from .backhoe import BITE, BITE_AREA, vector
from .dredge_gear import about, beam

Y = np.array([0.0, 1.0, 0.0])
Z = np.array([0.0, 0.0, 1.0])


def _pin(parts, name, centre, half, r=0.14):
    parts.append(P.cyl(name + " PIN", "steel", centre - half * Y, centre + half * Y, r, 24))
    for sign in (-1, 1):
        a = centre + sign * half * Y
        parts += [
            P.cyl(name + " BUSH", "bronze", a, a - sign * 0.095 * Y, r * 1.35),
            P.cyl(name + " CAP", "workgear", a, a + sign * 0.042 * Y, r * 0.88),
        ]


def _ram(parts, v, name, a, b, barrel, radius, feed):
    axis = (b - a) / np.linalg.norm(b - a)
    end = a + barrel * axis
    parts.extend([P.cyl(name + " BARREL", "crane", a + 0.2 * axis, end, radius, 28), P.cyl(name + " ROD", "chrome", end, b, 0.61 * radius, 24)])
    if not v.near:
        return
    for q in (a, b):
        parts.append(P.cyl(name + " EYE", "workgear", q - 0.16 * Y, q + 0.16 * Y, radius * 1.22, 24))
    for q in (a + 0.28 * axis, end - 0.09 * axis):
        parts.append(P.cyl(name + " GLAND", "black", q, q + 0.09 * axis, radius * 1.06, 24))
    # Two hoses to the port block, with a steel line to the rod end.
    side = (1 if a[1] >= 0 else -1) * Y
    for i, dist in enumerate((0.42, 0.65)):
        port = a + axis * dist + radius * side
        root = feed + i * 0.12 * Z
        # Keep a reserve loop perpendicular to the actual span, even at full curl.
        span = port - root
        normal = np.cross(span, axis)
        normal /= np.linalg.norm(normal)
        if normal[2] < 0:
            normal *= -1
        loop = [root + span * t + normal * (0.42 + 0.08 * i) * math.sin(math.pi * t) for t in np.linspace(0, 1, 11)]
        parts.append(P.tube(name + " WHIP", "rubber", loop, 0.033, 8))
        parts.append(P.cyl(name + " UNION", "steel", port - side * 0.03, port + side * 0.1, 0.063))
    far = end - 0.25 * axis + radius * side
    parts.append(P.cyl(name + " RETURN", "steel", port + 0.08 * side, far + 0.08 * side, 0.026))
    parts.append(P.cyl(name + " PORT", "steel", far, far + 0.11 * side, 0.043))


def _upper(parts, v, p):
    k = p.k
    arc = np.linspace(-0.6, 0.6, v.pick(30, 14, 6))

    def back(r):
        return [(-r * math.cos(a), -r * math.sin(a)) for a in arc]

    parts.extend(
        [
            K.plate("TURNING FLOOR", "workgear", [(3.1, -3.4), (3.1, 3.4), *back(5.65)], 1.15, 1.5),
            K.plate("TAIL WEIGHT", "workgear", back(5.65) + back(4.3)[::-1], 1.5, 3.60),
            P.slab("ENGINE BAY", "crane", -4.04, -0.38, -1.3, 1.3, 1.5, 3.7, 0.08),
            P.slab("CAB RISER", "workgear", -0.4, 1.6, 1.65, 3.35, 1.5, 2.7),
        ]
    )
    # Keep a man-sized seat and headroom on every machine.
    h = 2.4 / k
    floor = 2.7
    roof = floor + h
    parts += [
        P.slab("CAB PAN", "upper", -0.54, 1.83, 1.58, 3.44, 2.67, 3.02),
        P.slab("CAB ROOF", "upper", -0.66, 2.27, 1.46, 3.56, roof, roof + 0.14),
        K.side("CAB GLASS", "glass", [(-0.5, 3), (1.8, 3), (2.14, roof), (-0.5, roof)], 1.61, 3.41),
    ]
    if not v.near:
        return
    for y in (1.59, 3.43):
        for x, dx in ((-0.53, 0), (0.23, 0), (1.8, 0.34)):
            parts.append(beam("CAB POST", "upper", (x, y, 3), (x + dx, y, roof), 0.092, 0.1, Y))
        parts.append(
            P.tube(
                "GLASS SEAL", "frit", [(-0.46, y, 3.04), (1.75, y, 3.04), (2.08, y, roof - 0.045), (-0.46, y, roof - 0.045)], 0.04, closed=True
            )
        )
    for sign in (-1, 1):
        y = 1.32 * sign
        for x in (-3.48, -2.36, -1.24):
            parts.append(P.rbox("ENGINE DOOR", "workgear", (1.05, 0.08, 1.65), (x, y, 2.65), 0.034))
            for z in np.arange(2.35, 3.31, 0.10):
                parts.append(P.rbox("ENGINE SLOTS", "engine", (0.82, 0.025, 0.052), (x, y + sign * 0.05, z)))
    for x in (-2.85, -1.18):
        parts.append(P.rbox("RESERVOIR", "workgear", (1.52, 0.88, 1.28), (x, -1.98, 2.14), 0.07))
        parts.append(P.cyl("FILLER", "black", (x, -2, 2.78), (x, -2, 2.9), 0.12))
        for dx in (-0.58, 0.58):
            parts.append(P.rbox("TANK STRAP", "steel", (0.08, 0.9, 1.31), (x + dx, -1.98, 2.14)))
    for y in (-1.32, 1.32):
        parts.append(P.cyl("SLEW MOTOR", "steel", (-0.08, y, 1.5), (-0.08, y, 2.18), 0.27))
        parts.append(P.cyl("SLEW BRAKE", "engine", (-0.08, y, 2.18), (-0.08, y, 2.37), 0.24))
    parts += [
        P.tube("STACK", "engine", [(-3.7, -0.85, 3.7), (-3.7, -0.85, 4.59), (-3.95, -0.85, 4.76)], 0.096),
        P.cyl("SILENCER", "steel", (-3.7, -0.85, 3.7), (-3.7, -0.85, 4.38), 0.175),
        P.slab("CAB LANDING", "grating", -1.36, -0.54, 1.65, 3.4, 2.62, 2.7),
    ]
    parts += K.stair((-3.15, 2.7, 1.5), (-1.36, 2.7, 2.7))
    parts += F.rail([(*a, 3.6) for a in back(5.5)[:: max(1, len(arc) // 5)]], h=1.05 / k, mat="yellow")
    parts += F.rail([(-1.34, 3.37, 2.7), (-0.55, 3.37, 2.7)], h=1.02 / k, mat="yellow")
    for x in (0, 1.46):
        parts.append(P.tube("CAB GRAB", "yellow", [(x, 3.44, 3.1), (x, 3.57, 3.24), (x, 3.57, roof - 0.3), (x, 3.44, roof - 0.25)], 0.033))
    parts.append(P.tube("GNSS YARD", "white", [(-2, -1.25, 4.3), (-2, 1.25, 4.3)], 0.048))
    for y in (-1.2, 1.2):
        parts += [P.cyl("GNSS POST", "steel", (-2, y, 3.7), (-2, y, 4.42), 0.038), P.cyl("GNSS", "white", (-2, y, 4.42), (-2, y, 4.52), 0.145)]
    if v.close:
        parts += F.seat((0.38, 2.54, 3.02), k=1 / k)
        for y in (2.12, 2.96):
            parts.append(P.tube("JOYSTICK", "black", [(0.72, y, 3.02), (0.72, y, 3.66), (0.86, y, 3.85)], 0.035))
            parts.append(P.rbox("PEDAL", "rubber", (0.32, 0.18, 0.05), (1.33, y, 3.05)))
        from .backhoe_deck import survey

        survey(p, parts, 1.48, 2.0, 3.95, 0.58)
        parts.append(P.cyl("CAB DISPLAY POST", "steel", (1.5, 2.0, 3), (1.5, 2.0, 3.95), 0.038))
        parts.append(P.tube("CAB WIPER", "black", [(2.2, 2.5, roof), (2.01, 2.98, 3.97), (1.92, 2.46, 3.57)], 0.023))


def _bucket(parts, p, v):
    # Local x points to the cutting edge. Rolled back, open mouth and five wedge teeth.
    q = p.pins
    a = p.angles[3]
    curve = [(-0.12, 0.05), (-0.35, 0.58), (-0.33, 1.05), (-0.08, 1.41), (0.42, 1.66), (1.0, 1.61), (1.54, 1.02), (2.0, 0.12)]
    cheek = curve + [(1.94, -0.06), (0.17, -0.16)]
    shell = curve + [(x, y - 0.068) for x, y in reversed(curve)]
    out = [K.side("SCOOP BACK", "workpipe", shell, -1.19, 1.19), P.slab("CUTTING EDGE", "steel", 1.86, 2.04, -1.25, 1.25, -0.05, 0.14)]
    for sign in (-1, 1):
        y = sign * 1.22
        out.append(K.side("SCOOP CHEEK", "worn", cheek, y - 0.035, y + 0.035))
        y = sign * 0.47
        out.append(K.side("EAR", "workpipe", [(-0.73, 1.11), (-0.56, 1.35), (0.44, 1.56), (0.27, -0.11), (-0.21, -0.19)], y - 0.045, y + 0.045))
    for y in np.arange(-0.96, 1, 0.48):
        out.append(K.side("TOOTH", "steel", [(1.91, -0.085), (2.4, 0), (2.4, 0.035), (1.94, 0.18)], y - 0.135, y + 0.135))
        if v.close:
            out.append(P.cyl("TOOTH LOCK", "engine", (2.06, y - 0.15, 0.05), (2.06, y + 0.15, 0.05), 0.038))
            out.append(P.tube("WEAR BAR", "steel", [(x, y, z + 0.015) for x, z in curve[2:]], 0.052))
    if p.retained:
        width = p.retained / (BITE_AREA * p.k**3)
        out.append(K.side("WET BITE", "sand", BITE, -width / 2, width / 2))
    parts.extend(t.moved(about((0, 1, 0), -a), q["wrist"]) for t in out)


def draw(p, v, out, lamps):
    k, q = p.k, p.pins
    # Fixed foundation, twelve gussets, turning ring.
    for name, mat, z, h, r, r2 in (
        ("FLARE", "workpipe", 0, 0.85, 2.8, 2.1),
        ("SLEW RACE", "steel", 0.85, 1.05, 2.16, 2.16),
        ("SLEW SEAL", "black", 1.05, 1.15, 2.12, 2.12),
    ):
        out.append(P.cyl(name, mat, (0, 0, z * k), (0, 0, h * k), r * k, v.pick(64, 36, 14), r2=r2 * k))
    if v.near:
        for i in range(12):
            web = K.side("RING WEB", "workpipe", np.array([(2.69, 0), (3.12, 0), (2.19, 0.85), (2.06, 0.85)]) * k, -0.035, 0.035)
            out.append(web.moved(about(Z, i * 30)))
    if v.close:
        for angle in np.linspace(0, 2 * math.pi, 48, endpoint=False):
            x, y = 2.11 * k * math.cos(angle), 2.11 * k * math.sin(angle)
            out.append(P.cyl("RACE BOLT", "chrome", (x, y, 1.05 * k), (x, y, 1.11 * k), 0.038, 6))
    turning = len(out)
    parts = []
    _upper(parts, v, p)
    _, a, s, _c = p.angles

    def boom(d, n=0, y=0):
        return q["heel"] + vector(a, d, n, y)

    def stick(d, n=0, y=0):
        return q["elbow"] + vector(s, d, n, y)

    # Dog-leg box, with a fork straddling the stick.
    side = [(0, 0.45), (4.2, 2.08), (7, 1.05), (10.95, 0.58), (10.95, -0.35), (7, -0.18), (4.2, 0.46), (0, -0.52)]
    parts.append(K.side("BOOM", "workgear", side, -0.55, 0.55).moved(about(Y, -a), q["heel"]))
    for sign in (-1, 1):
        y = sign * 0.52
        cheek = [(10.95, 0.58), (12.16, 0.29), (12.25, 0), (12.16, -0.29), (10.95, -0.35)]
        parts.append(K.side("ELBOW FORK", "workgear", cheek, y - 0.105, y + 0.105).moved(about(Y, -a), q["heel"]))
        parts.append(
            K.side("HEEL FORK", "crane", [(0.1, 1.5), (2.15, 1.5), (1.28, 3.04), (0.8, 3.04)], sign * 0.69 - 0.064, sign * 0.69 + 0.064)
        )
    for sign in (-1, 1):
        parts.append(beam("TAIL FORK", "workgear", q["tail"] + sign * 0.29 * Y, stick(-0.87, 0, sign * 0.29), 0.17, 0.54, Y, h1=0.99))
    parts.append(beam("STICK", "workgear", stick(-0.9), stick(4), 0.76, 1.05, Y, h1=0.88))
    parts.append(beam("DIPPED STICK", "ochre", stick(4), q["wrist"], 0.76, 0.88, Y, h1=0.58))
    for sign in (-1, 1):
        y = sign * 0.91
        drive = np.array([2.7, y, 1.75])
        parts.append(P.rbox("LIFT STOOL", "workgear", (0.56, 0.44, 0.27), (2.7, y, 1.63)))
        _ram(parts, v, "LIFT", drive, q["lift"] + y * Y, 3.38, 0.21, np.array([2.27, y, 1.78]))
        for a1, b1, yy in (("rocker", "knee", 0.54), ("knee", "lug", 0.71)):
            parts.append(beam("CURL LINK", "workpipe", q[a1] + sign * yy * Y, q[b1] + sign * yy * Y, 0.10, 0.245, Y))
    parts.append(beam("CROWD SADDLE", "workgear", boom(7, 0.85), q["saddle"], 0.5, 0.51, Y))
    parts.append(beam("CURL STOOL", "workgear", stick(0.8, 0.35), q["curl"], 0.45, 0.38, Y))
    _ram(parts, v, "CROWD", q["saddle"], q["tail"], 3.23, 0.215, boom(6.5, 1.44, 0.52))
    _ram(parts, v, "CURL", q["curl"], q["knee"], 6.02, 0.16, stick(0.51, 0.68, -0.54))
    parts.append(beam("CURL MANIFOLD", "steel", stick(0.51, 0.68, -0.6), stick(0.51, 0.68, 0), 0.15, 0.22, Z))
    _bucket(parts, p, v)
    if v.near:
        for key, d in (
            ("heel", 0.82),
            ("elbow", 0.76),
            ("wrist", 0.64),
            ("lift", 1.15),
            ("rocker", 0.65),
            ("knee", 0.84),
            ("lug", 0.84),
            ("tail", 0.47),
            ("saddle", 0.36),
            ("curl", 0.36),
        ):
            _pin(parts, key.upper(), q[key], d, 0.115 if key in ("rocker", "knee", "lug") else 0.156)
    # Straight clamped pipes and separate flexible loops across the pins.
    parts.append(P.rbox("CONTROL BANK", "steel", (1, 0.62, 0.7), (0.75, -1.97, 1.85)))
    for i in range(4 if v.near else 1):
        y = -0.44 + i * 0.13
        path = [boom(d, h, y) for d, h in ((0.6, 0.84), (4.2, 2.22), (6.6, 1.39))]
        if i >= 2 or not v.near:
            path.extend([boom(7.1, 1.19, y), boom(10.75, 0.78, y)])
            lane = -0.9 - (i % 2) * 0.17
            arc = [
                path[-1],
                boom(11.05, 1.26, lane),
                boom(11.94, 1.82, lane),
                stick(-0.31, 1.46, lane),
                stick(0.32, 0.85, lane),
                stick(0.51, 0.68, -0.54),
            ]
            parts.append(P.tube("ELBOW LOOP", "rubber", arc, 0.057 if v.near else 0.098, 10, spline=4))
        else:
            path.append(boom(6.5, 1.44, 0.52))
        parts.append(P.tube("HARD LINE", "steel", path, 0.031 if v.near else 0.078, 8))
        parts.append(
            P.tube(
                "ROOT LOOP", "rubber", [(0.48 + i * 0.13, -1.95, 2.16), (0.27, -1.54, 3.26), boom(0.02, 1.22, y), path[0]], 0.042, 8, spline=4
            )
        )
    if v.near:
        for sign in (-1, 1):
            y = sign * 0.91
            parts.append(P.rbox("LIFT VALVE", "steel", (0.23, 0.36, 0.48), (2.27, y, 1.75)))
            for i in range(2):
                x = 2.26 + i * 0.09
                parts.append(
                    P.tube(
                        "LIFT FEED",
                        "steel",
                        [(1.18, -1.89 + 0.14 * i, 1.59), (x, -1.89 + 0.14 * i, 1.59), (x, y, 1.59), (x, y, 1.78 + i * 0.12)],
                        0.036,
                        8,
                    )
                )
        for d in np.arange(1, 10.6, 0.65):
            h = np.interp(d, [0.6, 4.2, 6.6, 7.1, 10.75], [0.84, 2.22, 1.39, 1.19, 0.78])
            parts.append(beam("CLAMP", "workgear", boom(d, h - 0.01, -0.53), boom(d, h - 0.01, 0.19), 0.08, 0.12, Z))
        for sign in (-1, 1):
            at = p.rotation @ boom(11.1, 0.14, 0.82 * sign) * k
            lamps.append(F.flood(out, "elbow" + str(sign), at, tuple(p.rotation @ vector(s, 1))))
            parts.append(beam("FLOOD ARM", "black", boom(11.1, 0.14, 0.62 * sign), boom(11.1, 0.14, 0.82 * sign), 0.09, 0.09, Z))
    if v.close:
        for key in ("heel", "elbow", "wrist"):
            parts.append(P.rbox("ANGLE PICKUP", "steel", (0.15, 0.08, 0.14), q[key] + Y * ({"heel": 0.9, "elbow": 0.84, "wrist": 0.72}[key])))
        parts.append(P.cyl("SLIP RING", "steel", (0, 0, 0.88), (0, 0, 1.62), 0.175))
        parts.append(P.tube("DATA LEAD", "black", [(0, 0, 1.61), (-0.28, 1.75, 1.61), (-0.28, 1.75, 2.85)], 0.032))
        parts.append(
            P.tube(
                "SENSOR LEAD",
                "black",
                [
                    q["heel"] + 0.9 * Y,
                    boom(4.2, 2.18, 0.54),
                    boom(10.75, 0.75, 0.54),
                    q["elbow"] + 0.84 * Y,
                    stick(0.98, 0.26, 0.43),
                    stick(6, 0.25, 0.43),
                    q["wrist"] + 0.72 * Y,
                ],
                0.022,
            )
        )
        parts.append(P.tube("GREASE FEED", "black", [(1, -2, 2.37), (0.57, -1.47, 2.64), q["heel"] - 0.82 * Y], 0.023, 8, spline=4))
        parts.append(P.cyl("GREASE POT", "white", (1, -2, 2.2), (1, -2, 2.68), 0.15))
    for t in parts:
        t.V *= k
        out.append(t.moved(p.rotation))
    for part in out[turning:]:
        part.node = "backhoe_slew"
