"""Driveline and suspension below the passenger cell. Metres, x towards the nose."""

import math

import numpy as np

from . import kit


def lock(wheelbase, track, diameter, tyre):
    """Inner and outer Ackermann steer from the outside tyre's kerb circle."""
    outer = math.sqrt(((diameter - tyre) / 2) ** 2 - wheelbase**2)
    return tuple(math.degrees(math.atan2(wheelbase, y)) for y in (outer - track, outer))


def loads(d, cargo):
    """Static reactions (kg) and lateral tip threshold (g) on level ground.
    The added load is centred laterally. See REF.md for assumed centres.
    """
    mass, front, cg, station, height = (
        (2124, 1091, 0.765, 3.54, 1.098) if d.pickup else (1575, 945, 0.54, 2.38, 0.798)
    )
    rear = mass - front + cargo * station / d.wheelbase
    total = mass + cargo
    return total - rear, rear, min(d.tracks) * 0.5 * total / (mass * cg + cargo * height)


def running(v):
    truck = v.pickup
    z = 0.394 if truck else 0.334
    wheelbase = v.wheelbase
    rail = 0.434 if truck else 0.285
    top = 1.035 if truck else 0.745
    out = []

    def block(name, mat, at, size, r=0.012):
        out.append(kit.rbox(name, mat, size, at, r, 2))

    def pipe(name, mat, path, r, segments=12):
        out.append(kit.tube(name, mat, path, r, segments))

    def clipped(name, mat, path, r):
        pipe(name, mat, path, r)
        for i in range(1, len(path) - 1):
            t = np.subtract(path[i + 1], path[i - 1])
            t *= 0.008 / np.linalg.norm(t)
            pipe(name + " CLIP", "steel", [path[i] - t, path[i] + t], r + 0.003)

    # A boxed ladder with a kick over the live axle, or the estate's
    # subframes and sill channels. Pick-up body mounts bridge the air gap.
    for sign in (-1, 1):
        y = sign * 0.375
        if truck:
            path = [
                (0.69, y, 0.465),
                (-0.39, y, 0.44),
                (-0.65, y, 0.335),
                (-2.41, y, 0.335),
                (-2.96, y, 0.644),
                (-3.59, y, 0.644),
                (-4.04, y, 0.43),
                (-4.355, y, 0.43),
            ]
            out.append(
                kit.bar("FRAME RAIL", "chassis", path, kit.rect(-0.052, -0.083, 0.052, 0.083, 0.01), up=(0, 0, 1))
            )
            for x, h in [(-2.89, 0.622), (-3.31, 0.662), (-3.805, 0.567), (-4.172, 0.442)]:
                block("BED MOUNT", "chassis", (x, y, (h + 0.832) / 2), (0.079, 0.093, 0.832 - h))
        else:
            block("FLOOR CHANNEL", "chassis", (-1.45, sign * 0.59, 0.186), (1.98, 0.092, 0.073))
        for x in (0, -wheelbase):
            rear = x != 0
            hub = (x, sign * (0.81 if truck else 0.783 if rear else 0.790), z)
            pipe("STUB AXLE", "castiron", [(x, sign * 0.673, z), (x, hub[1] - sign * 0.046, z)], 0.032)
            # The carrier steers without spinning. The bridge clears the disc
            # radially, with a pad on either face and room inside the rim.
            carrier = ("rear_" if rear else "") + ("knuckle.L" if sign > 0 else "knuckle.R")
            for dx, dy, w, b in (
                (-0.143, -0.016, 0.070, 0.031),
                (-0.143, 0.047, 0.070, 0.033),
                (-0.179, 0.015, 0.017, 0.089),
            ):
                out.append(
                    kit.rbox(
                        "CALIPER", "castiron", (w, b, 0.094), (x + dx, hub[1] + sign * dy, z), 0.005, 2, carrier
                    )
                )
            out.append(
                kit.tube(
                    "HUB CARRIER",
                    "steel",
                    [(x, hub[1] - sign * 0.063, z), (x, hub[1] + sign * 0.002, z)],
                    0.04,
                    16,
                    carrier,
                )
            )
            for dx in () if truck and rear else (-0.118, 0.118):
                pipe(
                    "WISHBONE",
                    "chassis",
                    [
                        (x + dx, y, z - 0.047),
                        (x + dx * 0.22, sign * 0.523, z - 0.040),
                        (x, sign * 0.691, z - 0.038),
                    ],
                    0.016,
                )
            coil_x = x + (0.094 if rear else 0.082)
            if truck and rear:
                for layer in range(4):
                    a = np.linspace(-0.658 + layer * 0.085, 0.658 - layer * 0.085, 15)
                    path = [(x + t, sign * 0.466, z - 0.069 - 0.011 * layer + 0.198 * t * t) for t in a]
                    out.append(
                        kit.bar(
                            "LEAF SPRING",
                            "castiron",
                            path,
                            kit.rect(-0.033, -0.005, 0.033, 0.005, 0.002),
                            up=(0, 0, 1),
                        )
                    )
                for t in (-0.658, 0.658):
                    block("SPRING HANGER", "chassis", (x + t, sign * 0.426, 0.427), (0.071, 0.151, 0.117))
                block("AXLE SADDLE", "steel", (x, sign * 0.466, z - 0.061), (0.13, 0.085, 0.089))
            else:
                h = 0.387 if truck else 0.285
                foot = np.array([coil_x, sign * 0.461, z - 0.04])
                path = [
                    foot + [0.048 * math.cos(t), 0.048 * math.sin(t), h * t / (12 * math.pi)]
                    for t in np.linspace(0, 12 * math.pi, 109)
                ]
                pipe("COIL SPRING", "castiron", path, 0.009, 7)
                for dz in (0, h):
                    pipe(
                        "SPRING SEAT", "chassis", [foot + [0, 0, dz - 0.009], foot + [0, 0, dz + 0.009]], 0.059, 24
                    )
                block("STRUT TOWER", "body", (coil_x, sign * 0.452, z + h), (0.139, 0.146, 0.086), 0.036)
            pipe("DAMPER", "chassis", [(coil_x, sign * 0.461, z - 0.062), (coil_x, sign * 0.461, z + 0.118)], 0.029)
            upper = z + (0.250 if rear and truck else h - 0.04)
            pipe("PISTON ROD", "chrome", [(coil_x, sign * 0.461, z + 0.053), (coil_x, sign * 0.461, upper)], 0.017)
            if truck and rear:
                block("DAMPER BRACKET", "chassis", (coil_x, sign * 0.416, upper), (0.083, 0.218, 0.048))
        pipe(
            "TIE ROD",
            "steel",
            [(-0.349, sign * 0.334, z - 0.128), (-0.038, sign * 0.494, z - 0.016), (-0.035, sign * 0.694, z)],
            0.013,
        )
        pipe("KNUCKLE", "castiron", [(-0.035, sign * 0.694, z), (0, sign * 0.714, z - 0.034)], 0.023)
        block("ENGINE MOUNT", "chassis", (0.078, sign * 0.334, z + 0.121), (0.198, 0.19, 0.156))
        block("COOLER BRACKET", "chassis", (0.562, sign * 0.344, z + 0.021), (0.136, 0.102, 0.164))
    for x in (0.46, -0.154, -wheelbase + (0.225 if truck else 0.145), -wheelbase - 0.242):
        block("CROSSMEMBER", "chassis", (x, 0, 0.62 if truck and x < -1 else z - 0.035), (0.089, 0.826, 0.080))
    pipe("STEERING RACK", "castiron", [(-0.349, -0.334, z - 0.128), (-0.349, 0.334, z - 0.128)], 0.045)
    pipe(
        "STEERING COLUMN",
        "steel",
        [
            (-0.349, 0.255 * v.hand, z - 0.128),
            (-0.427, 0.260 * v.hand, z + 0.316),
            (-0.779, 0.402 * v.hand, 0.711 if not truck else 1.00),
        ],
        0.018,
    )
    # The long half shaft on the estate runs behind the oil pan.
    base = z if truck else z + 0.064
    block("ENGINE", "castiron", (0.035, 0, (base + top) / 2), (0.618, 0.573, top - base), 0.041)
    block("SUMP", "castiron", (0.183, 0, base - 0.063), (0.259, 0.389, 0.15), 0.041)
    block("CAM COVER", "black", (0.035, 0, top), (0.499, 0.416, 0.092), 0.038)
    for i in range(4):
        block("COIL PACK", "grey", (0.186 - i * 0.103, 0, top + 0.051), (0.059, 0.217, 0.024))
    pipe("FILLER CAP", "yellow_hose", [(0.184, -0.138, top + 0.025), (0.184, -0.138, top + 0.061)], 0.032, 22)
    if truck:
        block("GEARBOX", "castiron", (-0.539, 0, 0.443), (0.557, 0.31, 0.248), 0.053)
        pipe("PROPELLER SHAFT", "steel", [(-0.798, 0, 0.409), (-wheelbase + 0.091, 0, z)], 0.041, 24)
        block("DIFFERENTIAL", "castiron", (-wheelbase, 0, z), (0.306, 0.26, 0.293), 0.112)
        pipe("LIVE AXLE", "chassis", [(-wheelbase, -0.761, z), (-wheelbase, 0.761, z)], 0.07)
    else:
        block("TRANSAXLE", "castiron", (-0.033, -0.313, z + 0.084), (0.408, 0.147, 0.261), 0.047)
        pipe("DRIVE SHAFT", "steel", [(0, -0.361, z), (0, 0.701, z)], 0.021)
        pipe("DRIVE SHAFT", "steel", [(0, -0.361, z), (0, -0.701, z)], 0.021)
    # Cooling, intake, battery and their supported runs.
    block("RADIATOR", "castiron", (0.566, 0, top - 0.182), (0.062, 0.771, 0.394))
    for i in range(-13, 14):
        block("COOLER FIN", "steel", (0.598, i * 0.026, top - 0.182), (0.009, 0.004, 0.358), 0.001)
    for y in (-0.191, 0.191):
        pipe("FAN MOTOR", "black", [(0.49, y, top - 0.178), (0.537, y, top - 0.178)], 0.051)
        out.append(
            kit.revolve(
                "IMPELLER HUB", "black", [(0, -0.013), (0.052, -0.013), (0.052, 0.025), (0, 0.025)], 24, "x"
            ).moved(t=(0.468, y, top - 0.178))
        )
        for a in np.arange(7) * math.tau / 7:
            centre = np.array([0.468, y, top - 0.178])
            blade = kit.plate(
                "FAN BLADE",
                "chassis",
                [(0.046, -0.016), (0.049, 0.016), (0.147, 0.049), (0.155, -0.008)],
                kit.FRONT,
                -0.008,
                0.008,
                0.003,
            )
            c, s = math.cos(a), math.sin(a)
            out.append(blade.moved(((1, 0, 0), (0, c, -s), (0, s, c)), centre))
    for sign in (-1, 1):
        h = top - (0.043 if sign > 0 else 0.312)
        clipped(
            "COOLANT HOSE",
            "rubber",
            [
                (0.554, 0.347 * sign, h),
                (0.426, 0.359 * sign, h + 0.027),
                (0.253, 0.323 * sign, h + 0.039),
                (0.185, 0.262 * sign, h),
            ],
            0.021,
        )
    block("AIR BOX", "black", (0.354, 0.536, top - 0.015), (0.178, 0.256, 0.138), 0.022)
    clipped(
        "INTAKE PIPE",
        "rubber",
        [
            (0.288, 0.49, top - 0.015),
            (0.208, 0.354, top + 0.029),
            (-0.126, 0.348, top + 0.027),
            (-0.126, 0.142, top + 0.021),
        ],
        0.044,
    )
    block("BATTERY", "black", (0.364, -0.544, top - 0.030), (0.146, 0.251, 0.108))
    for sign, mat in ((1, "red_hose"), (-1, "black")):
        y = -0.527 + sign * 0.087
        block("TERMINAL", mat, (0.302, y, top + 0.024), (0.038, 0.038, 0.024))
        clipped(
            "BATTERY CABLE",
            mat,
            [
                (0.302, y, top + 0.024),
                (0.189, y, top + 0.027),
                (0.132, -0.37, top + 0.037),
                (0.09, -0.26, top - 0.045),
            ],
            0.007,
        )
    tank_x = -2.104 if truck else -2.036
    block("FUEL TANK", "castiron", (tank_x, 0.205, rail - 0.102), (0.632, 0.339, 0.086), 0.033)
    for x in (tank_x - 0.196, tank_x + 0.196):
        block("TANK STRAP", "steel", (x, 0.205, rail - 0.146), (0.035, 0.353, 0.014), 0.005)
    clipped(
        "FUEL PIPE",
        "black",
        [
            (tank_x + 0.303, 0.21, rail - 0.103),
            (-1.55, 0.242, rail - 0.109),
            (-0.471, 0.242, rail - 0.119),
            (-0.351, 0.231, z + 0.036),
            (-0.213, 0.21, base + 0.053),
        ],
        0.006,
    )
    tail = -4.46 if truck else -3.917
    clipped(
        "EXHAUST",
        "steel",
        [
            (-0.251, -0.206, base + 0.057),
            (-0.244, -0.213, z - 0.101),
            (-0.263, -0.214, z - 0.214),
            (-0.416, -0.215, z - 0.214),
            (-0.555, -0.218, rail - 0.123),
            (-1.448, -0.216, rail - 0.123),
            (-wheelbase + (0.32 if truck else 0.39), -0.220, rail - 0.123),
            (-wheelbase + 0.165, -0.237, z + 0.127),
            (-wheelbase - 0.185, -0.237, z + 0.127),
            (tail + 0.412, -0.248, rail - 0.105),
            (tail, -0.327, 0.311 if truck else 0.126),
        ],
        0.024,
    )
    block("SILENCER", "steel", (tail + 0.552, -0.246, rail - 0.063), (0.454, 0.238, 0.137), 0.051)
    return kit.Model(out)
