"""Hay, silage and field irrigation."""

from math import cos, sin, tau

import numpy as np

from .base import BOTH, HAY, WOOD, access, land


def bale(d, a):
    wrapped = a.id == "wrapped_bale"
    mat = "plastic" if wrapped else "soil"
    if a.id == "square_bale" or a["style"] == "pack":
        w, b, h = a.w, a.d, a.h
        layers = 1 if d.far or wrapped else 6
        for i in range(layers):
            d.soft(mat, (w, b, h / layers), (0, 0, (i + 0.5) * h / layers), 0.08 if wrapped else 0.015, puff=0.004 if d.close else 0)
        if not d.far:
            for x in np.linspace(-w * 0.4, w * 0.4, 5 if not wrapped else 12):
                d.tube(
                    "cloth#6b4722" if not wrapped else mat,
                    [
                        (x, y * (b * 0.5 + 0.005), z * (h + 0.008) - 0.004)
                        for y, z in [(-1, 0.015), (-1, 0.985), (-0.98, 1), (0.98, 1), (1, 0.985), (1, 0.015), (0.98, 0), (-0.98, 0)]
                    ],
                    0.006,
                    closed=True,
                    n=5,
                )
        if d.close and not wrapped:
            for _ in range(1400):
                x = a.rnd.uniform(-w / 2, w / 2 - 0.08)
                y, z = a.rnd.choice(BOTH) * b / 2, a.rnd.uniform(0.02, h - 0.02)
                d.stick(HAY, (x, y, z), (x + 0.08, y * 1.024, z + a.rnd.uniform(-0.03, 0.03)), 0.002, n=3)
        return
    r, L = a.h / 2, a.d / 2
    upright = a["style"] == "upright"
    if upright:
        r, L = a.w / 2, a.h / 2
    with d.at((0, 0, a.h / 2), rx=0 if upright else 90):
        d.turned(
            mat,
            [
                (0, -L),
                (0.86 * r, -L),
                (0.98 * r, -L + 0.035),
                (r, -L + 0.08),
                (r, L - 0.08),
                (0.98 * r, L - 0.035),
                (0.86 * r, L),
                (0, L),
            ],
            n=d.n(72, 30, 9),
            angle=55,
        )
        if d.far:
            return
        if wrapped:
            for z in np.linspace(-L + 0.12, L - 0.12, 8):
                d.turned(mat, [(r - 0.002, z - 0.04), (r + 0.004, z - 0.038), (r + 0.004, z + 0.04), (r - 0.002, z + 0.042)])
        else:
            for s in BOTH:
                if d.close:
                    for _ in range(1700):
                        u, t = r * 0.85 * a.rnd.random() ** 0.5, a.rnd.random() * tau
                        d.stick(
                            HAY, (u * cos(t), u * sin(t), s * L), (u * cos(t + 0.13), u * sin(t + 0.13), s * (L + 0.015)), 0.002, n=3
                        )
                for k in range(d.n(14, 6)):
                    t = np.linspace(k, k + 1, d.n(48, 22))
                    p = [
                        (cos(q * tau) * r * (0.035 + 0.82 * q / d.n(14, 6)), sin(q * tau) * r * (0.035 + 0.82 * q / d.n(14, 6)), s * L)
                        for q in t
                    ]
                    d.tube("straw#ae8a47", p, 0.003, n=4)
            if d.close:
                for _ in range(500):
                    q, z = a.rnd.random() * tau, a.rnd.uniform(-L + 0.07, L - 0.07)
                    d.stick(
                        HAY,
                        (r * cos(q), r * sin(q), z),
                        ((r + 0.025) * cos(q + 0.10), (r + 0.025) * sin(q + 0.10), z + 0.025),
                        0.002,
                        n=3,
                    )
            for z in (-L * 0.68, L * 0.68):
                d.turned("cloth#996c33", [(r, z - 0.005), (r + 0.004, z), (r, z + 0.005)])


def silage(d, a):
    clamp = a.id == "silage_clamp"
    w, b, h = a.w, a.d, a.h - 0.19
    if clamp:
        for s in BOTH:
            for y in range(4):
                d.box("concrete#a7a39a", (0.16, b / 4 - 0.008, h), (s * (w / 2 - 0.08), b * ((y + 0.5) / 4 - 0.5), h / 2))
                d.box("concrete#85827a", (0.32, b / 4 - 0.008, 0.32), (s * (w / 2 - 0.16), b * ((y + 0.5) / 4 - 0.5), 0.16))
        w -= 0.36
    cut = a["style"] == "cut"

    def surface(x, y):
        edge = max(abs(x) ** 4 * (0.15 if clamp else 1), abs(y) ** 4 if y > 0 or not cut else 0)
        return 0.045 + (h - 0.08) * (1 - edge) + 0.028 * sin(19 * x + 6 * y) * cos(14 * y) + 0.01 * cos(44 * y + 25 * x)

    n = d.n(65, 19, 4)
    xy = np.linspace(-1, 1, n)
    P = np.array([[(w * x / 2, b * y / 2, surface(x, y)) for y in xy] for x in xy])
    if not d.far:
        # Folds pull down the slopes from the outer weights. Leave the crown under the tyres alone.
        X, Y = np.meshgrid(xy, xy, indexing="ij")
        for u, v in ((X, Y), (Y, X)):
            skirt = np.clip((abs(v) - 0.58) * 4, 0, 1)
            phase = 22 * u + 1.6 * np.sin(7 * u + v * 3) + 1.2 * v
            P[:, :, 2] += skirt * (0.058 * np.cos(phase) ** 10 + 0.013 * np.sin(3 * phase + 2 * v))
        for i in (n // 3, n * 2 // 3):
            # The raised edge of the overlap follows the same vertices as the sheet.
            d.tube("plastic", P[i] + [0, 0, 0.008], 0.014, n=5)
    for edge in (P[0], P[-1], P[:, 0], P[:, -1]):
        d.grid(
            "soil#99713e",
            [
                [
                    (x, y + 0.018 * sin(19 * x + 9 * t) * sin(51 * t) * sin(t * tau / 2), z * t)
                    for t in np.linspace(0, 1, d.n(48, 9, 2))
                ]
                for x, y, z in edge
            ],
        )
    d.grid("plastic", P, 0.008)
    for y in [-0.47, 0, 0.47] if a["style"] != "strips" else [-0.51, 0.51]:
        if a["style"] == "strips":
            d.tube("rubber", [(w * x / 2, b * y / 2, surface(x, y) + 0.015) for x in xy], 0.037, n=6, flat=0.38)
        for x in np.linspace(-0.54, 0.54, 4 if a["style"] != "strips" else 3):
            slope = (surface(x + 0.01, y) - surface(x - 0.01, y)) / (w * 0.01)
            tilt = (surface(x, y + 0.01) - surface(x, y - 0.01)) / (b * 0.01)
            with d.at((x * w / 2, y * b / 2, surface(x, y) - 0.01), rx=np.degrees(np.arctan(tilt)), ry=-np.degrees(np.arctan(slope))):
                d.turned(
                    "rubber",
                    [(0.16, 0), (0.28, 0), (0.31, 0.035), (0.31, 0.132), (0.28, 0.164), (0.16, 0.164), (0.15, 0.14), (0.15, 0.02)],
                    closed=True,
                    n=d.n(40, 12, 6),
                )
                if d.close:
                    for angle in range(0, 360, 12):
                        with d.at(rz=angle):
                            d.box("rubber", (0.012, 0.046, 0.092), (0.312, 0, 0.082), rx=12, r=0)
                    d.turned("rubber", [(0.19, 0.162), (0.19, 0.168), (0.194, 0.168), (0.194, 0.162)], closed=True)


def tank(d, a):
    r = 0.85
    h = a.h - 0.12
    profile = [(0, 0.01), (0.77, 0), (r, 0.08)]
    for z in np.linspace(0.2, h - 0.25, 6 if a["style"] == "ribbed" else 2):
        profile.extend([(r, z - 0.04), (r - 0.035, z - 0.018), (r - 0.035, z + 0.018), (r, z + 0.04)])
    d.turned("plastic", profile + [(r, h - 0.16), (0.78, h - 0.07), (0.5, h), (0.24, h + 0.01), (0, h + 0.01)])
    d.turned("plastic#232925", [(0, h), (0.245, h), (0.245, h + 0.08), (0.22, h + 0.11), (0, h + 0.11)])
    if d.close:
        for t in np.arange(16) * tau / 16:
            d.box("plastic#262a25", (0.025, 0.034, 0.08), (0.244 * cos(t), 0.244 * sin(t), h + 0.04), rz=np.degrees(t))
    d.tube("steel", [(0, -0.8, 0.17), (0, -0.98, 0.17), (0, -1.03, 0.12), (0, -1.03, 0.084)], 0.026, spline=3)
    d.stick("steel", (0, -0.94, 0.17), (0, -0.94, 0.27), 0.009)
    d.box("paint#b7351c", (0.135, 0.021, 0.015), (0, -0.94, 0.27))


def pipe(d, a):
    for x in (-1.24, 1.24):
        d.box("steel", (0.11, 0.23, 0.022), (x, 0, 0.011))
        d.stick("alu", (x - 0.08, 0, 0.09), (x + 0.08, 0, 0.09), 0.073)
        d.bolt("steel", (x, 0, 0.163), 0.012)
    d.turned("plastic", [(0.045, -1.5), (0.055, -1.5), (0.055, 1.5), (0.045, 1.5)], (0, 0, 0.09), axis="x", closed=True)
    if a["style"] == "lateral":
        return
    d.stick("zinc", (0, 0, 0.1), (0, 0, a.h - 0.064), 0.019)
    d.stick("steel", (-0.09, 0, a.h - 0.09), (0.145, 0, a.h - 0.02), 0.018, 0.011)
    d.stick("paint#bd7029", (-0.09, 0, a.h - 0.11), (-0.09, 0, a.h), 0.022)


def reel(d, a):
    z = 1.44
    d.box("paint", (1.74, 2, 0.14), (0, 0, 0.44))
    d.stick_square("steel", (0, 0, 0.42), (0, -1.55, 0.42), 0.095)
    d.stand("zinc", (0.08, 0.08, 0.42), (0, -1.42, 0))
    for s in BOTH:
        for y in [0.22] if a["style"] != "tandem" else [-0.39, 0.39]:
            d.wheel(0.36, (s * 0.96, y, 0.36), "x", 0.24)
        for y in (-0.58, 0.58):
            d.stick_square("paint", (s * 0.79, y, 0.51), (s * 0.79, 0, z), 0.093)
        for t in np.arange(8) * tau / 8:
            d.stick_square("paint", (s * 0.65, 0, z), (s * 0.65, 0.89 * cos(t), z + 0.89 * sin(t)), 0.046)
        d.turned("paint", [(0.84, -0.03), (0.9, -0.03), (0.9, 0.03), (0.84, 0.03)], (s * 0.65, 0, z), axis="x", closed=True)
    d.stick("steel", (-0.9, 0, z), (0.9, 0, z), 0.135)
    d.stick("rubber", (-0.62, 0, z), (0.62, 0, z), 0.725, n=d.n(64, 28, 8))
    if not d.far:
        for x in np.linspace(-0.58, 0.58, 16):
            d.turned(
                "rubber",
                [(0.722 + 0.041 * cos(t), 0.041 * sin(t)) for t in np.arange(d.n(12, 5)) * tau / d.n(12, 5)],
                (x, 0, z),
                axis="x",
                closed=True,
                n=d.n(60, 22),
            )
        d.tube("rubber", [(0.56, 0, z - 0.76), (0.56, -0.52, 0.66), (0.56, -1, 0.49), (0.56, -1.3, 0.14)], 0.04, spline=4)
        for s in BOTH:
            d.bolt("steel", (s * 0.9, 0, z), 0.052, "x" if s > 0 else "-x")
    if a["style"] == "shield":
        d.stand("paint", (0.22, 0.62, 0.77), (-0.92, 0, 0.94))
        d.box("plastic#202834", (0.15, 0.025, 0.25), (-0.92, -0.31, 1.39))


def logs(d, a):
    rows = {"pyramid": 6, "stack": 5, "split": 4}[a["style"]]
    if d.far:
        for j in range(rows):
            count = 11 - (j if rows == 6 else j % 2)
            d.box(WOOD, (count * 0.186, 0.76, 0.17), (0, 0, 0.085 + j * 0.16))
        return
    for j in range(rows):
        count = 11 - (j if rows == 6 else j % 2)
        for i in range(count):
            x = (i - (count - 1) / 2) * 0.186
            z = 0.094 + j * 0.16
            b = a.rnd.uniform(0.33, 0.4)
            r = a.rnd.uniform(0.088, 0.098)
            d.stick("log#61442d", (x, -b, z), (x, b, z), r, n=d.n(21, 8, 5))
            if not d.far:
                for s in BOTH:
                    d.stick(WOOD, (x, s * b, z), (x, s * (b + 0.003), z), r * 0.86, n=d.n(20, 8))
                if d.close:
                    for m in (0.33, 0.57, 0.72):
                        d.turned(
                            "wood#87603f", [(m * r, -0.001), (m * r + 0.002, 0), (m * r, 0.001)], (x, -b - 0.003, z), axis="y", n=18
                        )
    if rows != 6:
        for x in (-1.08, 1.08):
            d.stand(WOOD, (0.08, 0.12, 0.91 if rows == 5 else 0.82), (x, 0, 0))


THINGS = (
    land(
        "round_bale",
        bale,
        (1.4, 1.2, 1.4),
        "roll upright wide",
        ("#ad8e46", "#b6984b"),
        on="grass",
        fits=lambda q: q | {"size": {"upright": (1.4, 1.4, 1.2), "wide": (1.6, 1.55, 1.6)}.get(q["style"], q["size"])},
    ),
    land(
        "square_bale",
        bale,
        (2.74, 1.22, 0.91),
        "large small narrow",
        ("#ad8e46", "#b6984b"),
        on="grass",
        fits=lambda q: q | {"size": {"small": (0.88, 0.46, 0.36), "narrow": (2.74, 0.91, 0.91)}.get(q["style"], q["size"])},
    ),
    land("wrapped_bale", bale, (1.3, 1.3, 1.3), "roll upright pack", ("sage", "white", "black"), on="grass"),
    land(
        "silage_heap",
        silage,
        (6.2, 4.4, 1.85),
        "covered cut strips",
        ("anthracite", "dark_green"),
        on="grass",
        group="large",
        free=access(3),
    ),
    land(
        "silage_clamp",
        silage,
        (6, 4.8, 2.1),
        "cut covered strips",
        ("anthracite", "dark_green"),
        on="hard",
        group="large",
        free=access(3),
    ),
    land(
        "water_tank",
        tank,
        (1.72, 2.14, 1.75),
        "ribbed low tall",
        ("dark_green", "teal", "black"),
        on="hard",
        free=access(0.8),
        tall=lambda a: {"ribbed": 1.75, "low": 1.26, "tall": 2.24}[a["style"]],
        fits=lambda q: q | {"size": (1.72, 2.14, {"ribbed": 1.75, "low": 1.26, "tall": 2.24}[q["style"]])},
    ),
    land(
        "irrigation_pipe",
        pipe,
        (3, 0.25, 0.96),
        "sprinkler lateral tall",
        ("black", "blue"),
        on="soil",
        fits=lambda q: q | {"size": (3, 0.25, {"sprinkler": 0.96, "lateral": 0.18, "tall": 1.66}[q["style"]])},
    ),
    land("irrigation_reel", reel, (2.22, 3.2, 2.34), "tow tandem shield", group="large", free=access(2)),
    land(
        "log_pile",
        logs,
        (2.26, 0.84, 1.0),
        "pyramid stack split",
        group="large",
        free=access(0.8),
        tall=lambda a: {"pyramid": 1, "stack": 0.91, "split": 0.82}[a["style"]],
    ),
)
