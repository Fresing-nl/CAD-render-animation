"""Exterior details fitted to the pressed skins of Linde and Kade."""

import numpy as np
from . import kit, parts


def belt(m, v, d, sign, node, key, window):
    # Split the bright strip at both shut lines so no trim stays across an open door.
    a, b = window[0], window[-1]
    x0, z0 = a
    x1, z1 = b
    if key == "f":
        x1 = -1.533 if d.pickup else -1.60
    else:
        x0 = -1.623 if d.pickup else -1.698
        x1 = -2.482 if d.pickup else -2.682
    path = [(x0 + (x1 - x0) * t, z0 + (z1 - z0) * t - 0.023) for t in np.linspace(0, 1, 13)]
    p, n = parts.side_line(m.skin, path, sign * 2)
    m.parts.append(kit.tube("WAIST MOULDING", "gloss" if d.pickup else "chrome", p + n * 0.005, 0.008, 8, node))
    if v.close:
        top = kit.rounded(window, 0.044, 5)
        p, n = parts.side_line(m.skin, parts.resample(top, 74), sign * 2)
        m.parts.append(kit.tube("GLASS RUN", "gloss", p + n * 0.004, 0.005, 7, node, closed=True))
        if not d.pickup:
            path = (
                [(-0.667, 0.971), (-1.178, 1.304), (-1.307, 1.346), (-1.427, 1.369), (-1.662, 1.387)]
                if key == "f"
                else [(-1.713, 1.39), (-2.10, 1.399), (-2.669, 1.383)]
            )
            p, n = parts.side_line(m.skin, parts.resample(path, 24, False), sign * 2)
            m.parts.append(kit.tube("CANTRAIL BRIGHTWORK", "chrome", p + n * 0.005, 0.007, 8, node))


def quarter(m, v, sign):
    if v.close:
        arc = [
            (-2.723, 1.38),
            (-3.23, 1.35),
            (-3.294, 1.335),
            (-3.557, 1.156),
            (-3.569, 1.137),
            (-3.542, 1.116),
            (-3.407, 1.085),
            (-2.728, 1.021),
        ]
        p, n = parts.side_line(m.skin, parts.resample(arc, 46, False), sign * 2)
        m.parts.append(kit.tube("QUARTER SURROUND", "chrome", p + n * 0.005, 0.008, 8))
        p, n = parts.side_line(
            m.skin, [(x, 0.231 - 0.006 * (x + 0.48)) for x in np.linspace(-2.385, -0.482, 25)], sign * 2
        )
        m.parts.append(kit.tube("ROCKER BLADE", "rim", p + n * 0.006, 0.008, 8))


def line(m, name, path, material, r, depth=0, look=1, node="body", count=24):
    points = parts.resample(path, count, False)
    p, n = (parts.front_line if look > 0 else parts.back_line)(m.skin, points)
    m.parts.append(kit.tube(name, material, p + n * depth, r, 8, node))


def face(m, v, d, grille, inlet):
    s = m.skin
    truck = d.pickup
    for name, outline in (("GRILLE", grille), ("INTAKE", inlet)):
        upper = name == "GRILLE"
        shape = kit.rounded(outline, 0.028 if upper else 0.017)
        cut = kit.cutter(shape, kit.FRONT, 0.31, 1.3)
        s.cut(name, cut, "dark", lift=-0.038 if v.near else 0.0, lip=False, gap=0)
        s.cut(
            name + " SURROUND",
            lambda off: cut(off + (0.024 if truck else 0.014)),
            "gloss" if truck or not upper else "chrome",
            depth=0.041,
            r=0.002,
            gap=0.001,
        )
        if not v.near:
            continue
        z0, z1 = min(z for y, z in outline), max(z for y, z in outline)
        if upper and not truck:
            # Thin waterfall vanes with a bright leading edge and a deep black core.
            for y in np.linspace(-0.355, 0.355, 25 if v.close else 15):
                low = max(z0 + 0.004, z0 + (abs(y) - 0.298) * 1.69)
                path = [(y, low), (y, z1 - 0.005)]
                line(m, "GRILLE FIN", path, "gloss", 0.011, -0.012, count=6)
                if v.close:
                    line(m, "FIN EDGE", path, "rim", 0.0035, -0.001, count=6)
        else:
            for z in np.arange(z0 + 0.024, z1 - 0.008, 0.054 if truck else 0.033):
                half = np.interp(z, [z0, z1], [abs(outline[0][0]), abs(outline[2][0])]) - 0.018
                line(
                    m, name + " VANE", [(-half, z), (half, z)], "gloss", 0.014 if truck else 0.008, -0.014, count=16
                )
        if v.close:
            for y in np.arange(-0.28, 0.281, 0.038):
                line(m, "INTAKE MESH", [(y, z0 + 0.006), (y, z1 - 0.006)], "black", 0.004, -0.026, count=4)
    if truck:
        work_front(m, v)
        return
    for sign in (-1, 1):
        yz = [
            (sign * y, z)
            for y, z in ((0.497, 0.366), (0.784, 0.389), (0.817, 0.274), (0.763, 0.227), (0.634, 0.238))
        ]
        cut = kit.cutter(kit.rounded(yz, 0.016), kit.FRONT, 0.38, 1.24)
        s.cut("AIR CURTAIN", cut, "gloss", gap=0.002, depth=0.009)
        if v.near:
            for z in (0.274, 0.305, 0.336):
                line(
                    m,
                    "CORNER VANE",
                    [(sign * (0.626 - (z - 0.274)), z), (sign * 0.776, z + 0.012)],
                    "black",
                    0.009,
                    0.008,
                    count=9,
                )
            line(
                m,
                "BUMPER WING",
                [(sign * 0.470, 0.373), (sign * 0.778, 0.394), (sign * 0.795, 0.383), (sign * 0.827, 0.274)],
                "rim",
                0.009,
                0.008,
            )
    if v.close:
        line(
            m,
            "SPLITTER",
            [(-0.775, 0.222), (-0.52, 0.213), (0, 0.205), (0.52, 0.213), (0.775, 0.222)],
            "gloss",
            0.018,
            0.007,
            count=49,
        )
        line(
            m,
            "LOWER STRIP",
            [(-0.751, 0.228), (-0.46, 0.221), (0, 0.218), (0.46, 0.221), (0.751, 0.228)],
            "rim",
            0.005,
            0.023,
            count=49,
        )


def tail(m, v, d):
    if not v.near:
        return
    # Inner blades belong to the liftgate. The outer light clusters stay on the wings.
    for sign in (-1, 1):
        for z, r, mat in ((0.931, 0.021, "lens_red"), (0.908, 0.009, "gloss")):
            line(
                m,
                "HATCH BLADE",
                [(sign * 0.458, z), (sign * 0.347, z + 0.004), (sign * 0.218, z + 0.014)],
                mat,
                r,
                0.011,
                -1,
                "gate",
                14,
            )
        line(
            m,
            "BUMPER REFLECTOR",
            [(sign * 0.557, 0.431), (sign * 0.813, 0.459)],
            "lens_red",
            0.014,
            0.007,
            -1,
            count=14,
        )
    line(m, "HATCH FILLET", [(-0.468, 0.881), (0, 0.894), (0.468, 0.881)], "rim", 0.008, 0.009, -1, "gate")
    line(m, "VALANCE FINISHER", [(-0.767, 0.303), (0, 0.266), (0.767, 0.303)], "rim", 0.009, 0.009, -1, count=43)
    p, n = m.skin.on((-5.0, 0, 0.957), (1.0, 0.0, 0.0))
    m.parts.extend(q.moved(node="gate") for q in parts.fr_badge(p, n, 0.068, v.close))


def work_front(m, v):
    """Moulded cheeks, lamp pockets, crossbars and folded protection plate."""
    s = m.skin
    for sign in (-1, 1):
        fog = [
            (sign * y, z)
            for y, z in ((0.529, 0.705), (0.829, 0.713), (0.829, 0.525), (0.674, 0.462), (0.568, 0.516))
        ]
        cut = kit.cutter(kit.rounded(fog, 0.036), kit.FRONT, 0.375, 1.3)
        s.cut("FOG POCKET", cut, "gloss", gap=0.003, depth=0.009)
        if v.near:
            line(
                m,
                "CHEEK INSERT",
                [(sign * 0.545, 0.694), (sign * 0.730, 0.703), (sign * 0.786, 0.676), (sign * 0.767, 0.533)],
                "grey",
                0.017,
                0.009,
            )
            line(
                m, "FOG STRIP", [(sign * 0.609, 0.607), (sign * 0.718, 0.616)], "white_lamp", 0.017, 0.013, count=8
            )
            line(m, "TOW COVER", [(sign * 0.349, 0.475), (sign * 0.390, 0.475)], "rim", 0.019, 0.008, count=5)
        if v.close:
            # A return behind the arch on the front wing.
            p, n = parts.side_line(s, [(-0.405, 0.975), (-0.324, 0.979), (-0.238, 0.987)], sign * 2)
            m.parts.append(kit.bar("FENDER VENT", "gloss", p, kit.rect(-0.003, -0.029, 0.009, 0.029, 0.005), up=n))
            m.parts.append(kit.tube("FENDER INSERT", "rim", p + n * 0.010, 0.004, 8))
    if v.near:
        for i, z in enumerate([0.859, 0.914]):
            line(
                m,
                "BRIDGE",
                [(-0.469, z + 0.044), (-0.325, z), (0, z), (0.325, z), (0.469, z + 0.044)],
                "black",
                0.033,
                0.001,
                count=27,
            )
            line(
                m,
                "BRIDGE LIP",
                [(-0.459, z + 0.04), (-0.322, z), (0, z), (0.322, z), (0.459, z + 0.04)],
                "rim",
                0.009,
                0.034,
                count=27,
            )
        line(
            m,
            "BASH PLATE",
            [(-0.545, 0.486), (-0.413, 0.414), (0, 0.393), (0.413, 0.414), (0.545, 0.486)],
            "grey",
            0.039,
            0.014,
            count=41,
        )
        line(m, "SKID EDGE", [(-0.405, 0.397), (0, 0.375), (0.405, 0.397)], "rim", 0.009, 0.053)
        for y in np.linspace(-0.258, 0.258, 7):
            line(m, "SKID SLOT", [(y, 0.394), (y, 0.418)], "black", 0.009, 0.053, count=3)


def bed_rails(m, v):
    """Bent sports bar bolted to the two bed caps. The gate is independent."""
    if not v.near:
        return
    top = [
        (-2.872, -0.815, 1.421),
        (-2.947, -0.815, 1.690),
        (-2.978, -0.781, 1.790),
        (-2.991, -0.701, 1.823),
        (-2.994, -0.601, 1.827),
    ]
    hoop = top + [(x, -y, z) for x, y, z in reversed(top)]
    m.parts.append(kit.tube("SPORT BAR", "gloss", hoop, 0.042, 16, spline=3))
    for sign in (-1, 1):
        y = sign * 0.817
        m.parts.append(
            kit.tube(
                "BAR STAY",
                "gloss",
                [(-2.965, y, 1.728), (-3.066, y, 1.693), (-3.479, y, 1.477), (-3.601, y, 1.437)],
                0.037,
                14,
                spline=3,
            )
        )
        for x in (-2.872, -3.596):
            m.parts.append(kit.rbox("RAIL FOOT", "black", (0.245, 0.134, 0.042), (x, y, 1.43), 0.014))
        if v.close:
            m.parts.append(
                kit.plate(
                    "SAIL INSERT",
                    "black",
                    [(-2.943, 1.468), (-3.0, 1.699), (-3.448, 1.47)],
                    kit.SIDE,
                    y - 0.01,
                    y + 0.01,
                    0.004,
                )
            )
            m.parts.append(
                kit.tube(
                    "SAIL EDGE",
                    "rim",
                    [(-3.042, y + sign * 0.012, 1.62), (-3.289, y + sign * 0.012, 1.495)],
                    0.009,
                    8,
                )
            )
    for z, mat, r in [(1.224, "gloss", 0.011), (0.940, "body", 0.017)]:
        line(
            m,
            "GATE SWAGE",
            [(-0.638, z + 0.038), (-0.496, z), (0, z), (0.496, z), (0.638, z + 0.038)],
            mat,
            r,
            0.005,
            -1,
            "gate",
        )
    p, n = m.skin.on((-6, 0, 1.105), (1, 0, 0))
    m.parts.extend(q.moved(node="gate") for q in parts.fr_badge(p, n, 0.10, v.close))
