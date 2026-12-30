"""Public play equipment. Safety surfaces are scenery, not certified fall zones."""

from math import cos, sin, tau

import numpy as np

from .base import BOTH, WOOD, access, land


def floor(d, a):
    d.stand("rubber#733e31", (a.w, a.d, 0.052), r=0.012)
    if d.close:
        for i in range(1, round(a.w * 2)):
            d.box("rubber#392921", (0.003, a.d, 0.002), (-a.w / 2 + i * a.w / round(2 * a.w), 0, 0.052))
        for i in range(1, round(a.d * 2)):
            d.box("rubber#392921", (a.w, 0.003, 0.002), (0, -a.d / 2 + i * a.d / round(2 * a.d), 0.052))


def swing(d, a):
    floor(d, a)
    n = {"double": 2, "single": 1, "trapeze": 3}[a["style"]]
    frame = WOOD if n == 1 else "paint"
    d.stick(frame, (-1.75, 0, 2.50), (1.75, 0, 2.50), 0.06)
    for x in (-1.71, 1.71):
        for y in (-1.1, 1.1):
            d.stick(frame, (x, y, 0.06), (x, 0, 2.5), 0.05)
        d.stick(frame, (x, -0.68, 1.0), (x, 0.68, 1.0), 0.035)
    for i in range(n):
        x = (i - (n - 1) / 2) * 1.0
        z = 0.93 if i == 2 else 0.48
        for dx in (-0.21, 0.21):
            d.turned(
                "steel",
                [(0.056, -0.021), (0.074, -0.021), (0.074, 0.021), (0.056, 0.021)],
                (x + dx, 0, 2.5),
                axis="x",
                closed=True,
                n=d.n(24, 10, 5),
            )
            d.stick("zinc", (x + dx, 0, 2.44), (x + dx, 0, 2.35), 0.014)
            if d.close:
                for j in range(25):
                    with d.at((x + dx, 0, 2.35 - j * 0.026), rz=(j % 2) * 90):
                        d.tube(
                            "zinc", [(0.007 * cos(t), 0, 0.017 * sin(t)) for t in np.arange(10) * tau / 10], 0.0025, n=5, closed=True
                        )
            d.stick("cloth#bca272", (x + dx, 0, 1.72 if d.close else 2.36), (x + dx, 0, z), 0.008)
            d.bolt("steel", (x + dx, 0, z + 0.022), 0.013)
        if i == 2:
            d.stick(WOOD, (x - 0.28, 0, z), (x + 0.28, 0, z), 0.024)
        else:
            d.soft("rubber", (0.47, 0.19, 0.047), (x, 0, z), 0.021)
    for x in (-1.71, 1.71):
        for y in (-1.1, 1.1):
            d.stick("zinc", (x, y, 0.05), (x, y * 0.95, 0.18), 0.061)
            d.bolt("steel", (x, y, 0.16), 0.011, "y" if y > 0 else "-y")


def slide(d, a):
    floor(d, a)
    twin = a["style"] == "twin"
    for x in [-0.35, 0.35] if twin else [0]:
        size = (0.56, 2, 1.32) if a["style"] == "low" else (0.56, 3.2, 1.91)
        d.other("slide", (x, 0, 0.052), size=size, colour="yellow" if x >= 0 else "red")
        end = -size[1] / 2
        # A horizontal runout with the same rolled lips as the inclined bed.
        for y in (-0.162, 0.162):
            d.stick("zinc", (x + y, end - 0.18, 0.05), (x + y, end - 0.18, 0.203), 0.021)
        d.grid(
            "plastic#dfad1f" if x >= 0 else "plastic#a8261d",
            [
                [(x + u, end - v, 0.212 + lip * (1 - v) + 0.003 - 0.022 * v) for v in (0, 0.12, 0.32, 0.49)]
                for u, lip in ((-0.24, 0.14), (-0.19, 0.02), (-0.15, 0), (0.15, 0), (0.19, 0.02), (0.24, 0.14))
            ],
            0.012,
        )
        for y in (-0.216, 0.216):
            d.bolt("steel", (x + y, size[1] / 2 - 0.26, size[2] - 0.084), 0.01)


def sandpit(d, a):
    floor(d, a)
    style = a["style"]
    d.other(
        "sandpit",
        (0, 0, 0.052),
        size=(2.2, 1.44 if style == "long" else 2.2),
        style="shell" if style == "round" else "frame",
        colour="teal" if style == "round" else "pine",
        toys="yes",
    )


def climb(d, a):
    floor(d, a)
    arch = a["style"] == "arch"
    for y in (-0.73, 0.73):
        if arch:
            pts = [(1.05 * cos(t), y, 0.055 + 1.91 * sin(t)) for t in np.linspace(0, tau / 2, 13)]
            d.tube("paint", pts, 0.038, spline=2)
            if y > 0:
                for x, _, z in pts[1:-1]:
                    d.stick("zinc", (x, -0.73, z), (x, 0.73, z), 0.023)
        else:
            for x in (-0.96, 0, 0.96):
                top = 1.94 if x <= 0 or a["style"] == "cube" else 1.16
                d.stick("paint", (x, y, 0.05), (x, y, top), 0.038)
                for z in np.linspace(0.29, top, round(top / 0.28)):
                    if y > 0:
                        d.stick("zinc", (x, -0.73, z), (x, 0.73, z), 0.022)
                    if x != 0:
                        d.stick("paint", (x, y, z), (0, y, z), 0.022)
                        d.bolt("steel", (x, y - 0.036, z), 0.008, "-y")
        for x in (-1.05, 1.05) if arch else (-0.96, 0, 0.96):
            d.stick("zinc", (x, y, 0.05), (x, y, 0.14), 0.054)


def seesaw(d, a):
    floor(d, a)
    twin = a["style"] == "twin"
    for y in [-0.43, 0.43] if twin else [0]:
        d.stick("zinc", (0, y - 0.095, 0.482), (0, y + 0.095, 0.482), 0.034)
        d.other("see_saw", (0, y, 0.052), size=(1.9 if a["style"] == "short" else 3, 0.36), colour="larch")
        for s in BOTH:
            d.stick("zinc", (0, y + 0.15 * s, 0.482), (0, y + 0.175 * s, 0.482), 0.028)
            d.bolt("steel", (0, y + 0.175 * s, 0.482), 0.012, "y" if s > 0 else "-y")


def horse(d, a):
    floor(d, a)
    d.stand("zinc", (0.34, 0.32, 0.034), (0, 0, 0.052))
    for x in (-0.13, 0.13):
        for y in (-0.12, 0.12):
            d.bolt("steel", (x, y, 0.086), 0.012)
    ts = np.linspace(0, tau * 5, d.n(201, 81, 12))
    d.tube("paint#d8a926", [(0.102 * cos(t), 0.102 * sin(t), 0.1 + 0.36 * t / (5 * tau)) for t in ts], 0.021, n=d.n(16, 7, 3))
    d.box("zinc", (0.37, 0.23, 0.033), (0, 0, 0.47))
    nose, ear = {"pony": (0.48, 1.06), "donkey": (0.45, 1.18), "foal": (0.405, 0.97)}[a["style"]]
    for s in BOTH:
        y = s * 0.125
        profile = [
            (-0.37, 0.46),
            (-0.32, 0.37),
            (-0.19, 0.41),
            (-0.13, 0.48),
            (0.09, 0.48),
            (0.28, 0.29),
            (0.34, 0.36),
            (0.24, 0.57),
            (0.27, 0.8),
            (nose, 0.73),
            (nose + 0.035, 0.82),
            (0.32, 0.96),
            (0.225, ear),
            (0.20, 0.93),
            (0.122, 0.87),
            (0.067, 0.62),
            (-0.23, 0.62),
            (-0.32, 0.75),
            (-0.448, 0.73),
            (-0.49, 0.56),
            (-0.395, 0.65),
        ]
        d.plate("painted", profile, 0.032, (0, y, 0), "front", 0.006)
        for z, r, mat in [(0.869, 0.035, "plastic#efede2"), (0.868, 0.015, "rubber")]:
            d.stick(mat, (0.28, y, z), (0.28, y + s * (0.019 if r > 0.02 else 0.022), z), r)
        for x in (-0.21, 0.04):
            d.bolt("zinc", (x, y + s * 0.016, 0.52), 0.013, "y" if s > 0 else "-y")
    d.soft("plastic#2e3946", (0.30, 0.23, 0.047), (-0.081, 0, 0.63), 0.018)
    for x, z in [(0.19, 0.81), (0.25, 0.39)]:
        d.stick("zinc", (x, -0.29, z), (x, 0.29, z), 0.018)
        for s in BOTH:
            d.stick("rubber", (x, s * 0.16, z), (x, s * 0.30, z), 0.026)


THINGS = (
    land("play_swing", swing, (4.3, 5.4, 2.57), "double single trapeze", group="large", on="hard", free=access(1.5, True)),
    land(
        "play_slide",
        slide,
        (2.6, 5.4, 2.02),
        "high twin low",
        on="hard",
        free=access(1.1, True),
        group="large",
        tall=lambda a: 1.43 if a["style"] == "low" else 2.02,
    ),
    land("sand_pit", sandpit, (3, 3, 0.34), "square round long", on="hard", free=access(0.8), group="large"),
    land("climbing_frame", climb, (3.8, 3.5, 2.02), "cube step arch", on="hard", free=access(0.8, True)),
    land(
        "seesaw",
        seesaw,
        (4.6, 2.7, 1.01),
        "long short twin",
        on="hard",
        free=access(0.8, True),
        tall=lambda a: 0.9 if a["style"] == "short" else 1.01,
    ),
    land(
        "spring_horse",
        horse,
        (2.2, 1.7, 1.06),
        "pony donkey foal",
        on="hard",
        free=access(0.7, True),
        tall=lambda a: {"pony": 1.06, "donkey": 1.18, "foal": 0.97}[a["style"]],
    ),
)
