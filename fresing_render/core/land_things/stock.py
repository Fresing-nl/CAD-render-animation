"""Livestock water, feed and field boundaries."""

import numpy as np

from ..garden_things.base import disc, oblong
from .base import BOTH, HAY, WOOD, access, land


def trough(d, a):
    round_ = a["style"] == "round"
    if round_:
        d.turned(
            "plastic",
            [(0, 0), (0.76, 0), (0.79, 0.04), (0.83, 0.57), (0.85, 0.58), (0.85, 0.62), (0.80, 0.62), (0.77, 0.05), (0, 0.05)],
        )
        d.stick("water", (0, 0, 0.47), (0, 0, 0.49), 0.80, n=d.n(64, 24, 8))
        y = 0.68
    else:
        grey = a["style"] == "cast"
        mat, t = ("concrete#9e9d94", 0.07) if grey else ("zinc", 0.012)
        for x in (-0.77, 0.77):
            d.stand("concrete#9e9d94", (0.18, 0.73, 0.1), (x, 0, 0))
        d.stand(mat, (2.2, 0.8, t), (0, 0, 0.1))
        for s in BOTH:
            d.box(mat, (2.2, t, 0.50), (0, s * (0.4 - t / 2), 0.35))
            d.box(mat, (t, 0.8 - 2 * t, 0.50), (s * (1.1 - t / 2), 0, 0.35))
            if not grey:
                d.stick(mat, (-1.1, s * 0.394, 0.6), (1.1, s * 0.394, 0.6), 0.018)
                d.stick(mat, (s * 1.094, -0.4, 0.6), (s * 1.094, 0.4, 0.6), 0.018)
        d.box("water", (2.2 - 2 * t, 0.8 - 2 * t, 0.02), (0, 0, 0.485))
        y = 0.31
    d.soft("zinc", (0.34, 0.21, 0.16), (0, y, 0.57), 0.018)
    for x in (-0.13, 0.13):
        d.bolt("steel", (x, y, 0.65))
    if not d.far:
        d.tube("rubber", [(0, y, 0.57), (0, y + 0.14, 0.57), (0, y + 0.19, 0.45), (0, y + 0.2, 0)], 0.016, spline=3)


def manger(d, a):
    rack = a.id == "hay_rack"
    x = a.w / 2 - 0.09
    mat = WOOD if a["style"] == "timber" else "zinc"
    top = a.h - 0.04
    for side in BOTH:
        d.stick_square(mat, (-x, side * 0.4, top), (x, side * 0.4, top), 0.065)
        for end in (-x, x):
            d.stand(mat, (0.074, 0.074, top), (end, side * 0.4, 0))
            d.bolt("steel", (end, side * 0.432, top), 0.012, "y" if side > 0 else "-y")
        d.box(mat, (2 * x, 0.035, 0.22), (0, side * 0.38, 0.36))
        for pos in np.linspace(-x, x, d.n(12, 12, 5) if rack else 7):
            shift = 0.19 * (1 - abs(pos / x)) if a["style"] == "slant" else 0
            low = (pos, side * (0.09 if rack else 0.38), 0.43)
            high = (pos + shift, side * 0.4, top)
            if mat == WOOD:
                d.stick_square(mat, low, high, (0.042, 0.055))
            else:
                d.stick(mat, low, high, 0.019)
    d.box("zinc", (2 * x, 0.8, 0.045), (0, 0, 0.26))
    for end in (-x, x):
        d.box(mat, (0.035, 0.78, 0.23), (end, 0, 0.36))
        if rack:
            d.stick_square(mat, (end, -0.4, top), (end, 0.4, top), 0.056)
    if rack:
        for side in BOTH:
            d.box(mat, (2 * x, 0.055, 0.064), (0, side * 0.09, 0.43))
        d.box(
            "soil#b4984d",
            (2 * x - 0.05, 0.65, 0.71),
            (0, 0, 0.81),
            taper=lambda v: v * np.stack([np.ones(len(v)), 0.63 + v[:, 2], np.ones(len(v))], axis=1),
        )
        if not d.far:
            d.bits(HAY, [(a.rnd.uniform(-x + 0.09, x - 0.09), a.rnd.uniform(-0.24, 0.24), 1.16) for _ in range(d.n(230, 70))], 0.15)
        if d.close:
            for _ in range(270):
                p = a.rnd.uniform(-x, x)
                y = a.rnd.choice(BOTH) * 0.23
                z = a.rnd.uniform(0.79, 1.16)
                d.stick(HAY, (p, y * 0.86, z), (p + 0.07, y * 1.6, z - 0.12), 0.002, n=4)
    else:
        d.heap("soil#b09242", 2 * x - 0.06, 0.69, 0.18, (0, 0, 0.28))

    if not rack and not d.far:
        d.bits(HAY, [(a.rnd.uniform(-x * 0.85, x * 0.85), a.rnd.uniform(-0.24, 0.24), 0.4) for _ in range(d.n(270, 60))], 0.088)


def lick(d, a):
    d.stick(WOOD, (0, 0, 0), (0, 0, 0.68), 0.047)
    d.turned("plastic#474538", [(0, 0.51), (0.14, 0.55), (0.16, 0.6), (0.15, 0.6), (0.13, 0.565), (0, 0.565)])
    if a["style"] == "block":
        d.plate("stone", oblong(0.21, 0.21), 0.205, (0, 0, 0.665), holes=[disc(0.052)], bevel=0.012)
    else:
        d.turned("stone", [(0.052, 0.56), (0.12, 0.56), (0.13, 0.58), (0.11, 0.75), (0.09, 0.77), (0.052, 0.77)], closed=True)
    if a["style"] == "hood":
        d.stand(WOOD, (0.05, 0.06, 0.92), (0, 0.185, 0))
        d.box("zinc", (0.44, 0.45, 0.023), (0, 0, 0.945), rx=-10)
        d.bolt("steel", (0, 0.185, 0.926))


def fence(d, a):
    tape = a["style"] == "tape"
    levels = {"tape": [0.58, 1.08], "wire": [0.41, 0.74, 1.05], "low": [0.18, 0.36, 0.55, 0.81]}[a["style"]]
    for x in (-1.5, 1.5):
        d.stick("plastic" if tape else WOOD, (x, 0, 0), (x, 0, a.h), 0.042, 0.036)
        for z in levels:
            d.stick("steel", (x, 0, z), (x, -0.092, z), 0.006)
            if not d.far:
                d.turned(
                    "plastic#242320",
                    [
                        (0, -0.052),
                        (0.023, -0.052),
                        (0.023, -0.067),
                        (0.013, -0.072),
                        (0.013, -0.082),
                        (0.024, -0.087),
                        (0.024, -0.095),
                        (0, -0.095),
                    ],
                    (x, 0, z),
                    axis="y",
                    n=d.n(20, 8),
                )
    for z in levels:
        pts = [(x, -0.092, z - 0.032 * (1 - (x / 1.5) ** 2)) for x in np.linspace(-1.5, 1.5, d.n(15, 7, 3))]
        if tape:
            d.grid("cloth#ece8d8", [[(x, y, h + t) for t in (-0.02, 0.02)] for x, y, h in pts], 0.001)
        else:
            d.tube("zinc", pts, 0.0016, n=5)
    d.soft("plastic", (0.31, 0.19, 0.36), (-1.5, -0.15, 0.46), 0.023)
    d.box("plastic#ebe6d3", (0.29, 0.012, 0.12), (-1.5, -0.248, 0.536))
    d.tube("rubber", [(-1.57, -0.15, 0.63), (-1.57, -0.15, 0.73), (-1.43, -0.15, 0.73), (-1.43, -0.15, 0.63)], 0.012)
    d.stick("rubber", (-1.56, -0.25, 0.53), (-1.56, -0.28, 0.53), 0.026)
    d.stick("plastic#bd3211", (-1.42, -0.25, 0.53), (-1.42, -0.26, 0.53), 0.011)
    for x, mat, end in [(-1.6, "plastic#a3311e", (-1.5, -0.092, levels[-1])), (-1.4, "rubber", (-1.27, 0.08, 0.02))]:
        d.stick(mat, (x, -0.15, 0.64), (x, -0.15, 0.68), 0.018)
        d.tube("rubber", [(x, -0.15, 0.67), (x, -0.2, 0.72), (x, -0.29, 0.54), end], 0.005, spline=3)
    if not d.far:
        d.stick("zinc", (-1.27, 0.08, 0), (-1.27, 0.08, 0.18), 0.012)
        for z in levels[:1]:
            d.stick("zinc", (1.45, -0.094, z), (1.45, -0.094, levels[-1]), 0.002)


def gate(d, a):
    style = a["style"]
    wood = style in ("five_bar", "picket", "cross")
    mat = WOOD if wood else "zinc"
    for x in (-1.875, 1.875):
        d.stand(WOOD, (0.15, 0.15, 1.35), (x, 0, 0))
        d.box("zinc", (0.158, 0.158, 0.019), (x, 0, 1.35))
    for z in (0.22, 1.09):
        d.stick("steel", (-1.87, 0, z), (-1.755, 0, z), 0.019)
        d.stick("steel", (-1.755, 0, z - 0.05), (-1.755, 0, z + 0.09), 0.016)
    with d.at((-1.755, 0, 0), rz=-90 if a["door"] == "open" else 0):
        for x in (0.064, 3.47, 1.76):
            d.stand(mat, (0.071, 0.055, 1.04), (x, 0.018, 0.15))
        for z in np.linspace(0.2, 1.14, {"mesh": 2, "picket": 2, "five_bar": 5, "cross": 3, "rails": 6, "stock": 4}[style]):
            if wood:
                d.box(mat, (3.47, 0.036, 0.088), (1.77, -0.027, z))
            else:
                d.stick(mat, (0.038, 0, z), (3.5, 0, z), 0.027)
        if style in ("mesh", "stock"):
            d.net("net#999b8b", (0.05, 0.051, 0.18), (3.42, 0, 0), (0, 0, 0.60 if style == "stock" else 0.95))
        if style == "picket":
            for x in np.linspace(0.08, 3.46, d.n(27, 27, 12)):
                d.stand(WOOD, (0.091, 0.026, 1.08), (x, -0.057, 0.15))
                d.bolt("zinc", (x, -0.07, 1.14), out="-y")
        else:
            d.stick_square(mat, (0.05, 0.069, 0.19), (3.46, 0.069, 1.14), (0.055, 0.077))
            if style == "cross":
                d.stick_square(mat, (0.05, 0.125, 1.14), (3.46, 0.125, 0.19), (0.055, 0.077))
        for z in (0.22, 1.09):
            d.box("steel", (0.09, 0.055, 0.06), (0.027, -0.032, z + 0.02))
            d.box("steel", (0.40, 0.014, 0.055), (0.20, -0.052, z))
            d.stick("steel", (0, 0, z + 0.02), (0, 0, z + 0.079), 0.031)
            for x in (0.07, 0.32):
                d.bolt("zinc", (x, -0.059, z), 0.012, "-y")
        d.box("steel", (0.065, 0.067, 0.088), (3.47, -0.035, 0.96))
        d.stick("steel", (3.35, -0.061, 0.96), (3.62, -0.061, 0.96), 0.014)
        d.stick("steel", (3.42, -0.061, 0.96), (3.42, -0.061, 1.04), 0.012)
    d.box("steel", (0.06, 0.05, 0.058), (1.82, -0.06, 0.96))


def stile(d, a):
    for x in (-0.52, 0.52):
        d.stand(WOOD, (0.11, 0.11, 1.46 if x < 0 else 1.17), (x, 0, 0))
    for z in (0.24, 0.56, 0.89, 1.08):
        d.box(WOOD, (1.14, 0.043, 0.10), (0, 0, z))
        for x in (-0.52, 0.52):
            d.bolt("zinc", (x, -0.055, z), 0.011, "-y")
    for s in BOTH:
        for i in range({"step": 1, "double": 2, "ladder": 3}[a["style"]]):
            y, z = s * (0.22 + i * 0.28), 0.66 - i * 0.22
            if a["style"] == "step":
                z = 0.44
            d.box(WOOD, (0.9, 0.215, 0.045), (0, y, z))
            for x in (-0.36, 0.36):
                d.stand(WOOD, (0.078, 0.078, z - 0.02), (x, y, 0))
                d.bolt("zinc", (x, y, z + 0.022), 0.01)


THINGS = (
    land(
        "trough",
        trough,
        (2.24, 1.06, 0.65),
        "rolled cast round",
        on="grass",
        free=access(1.1),
        fits=lambda q: q | {"size": (1.72, 1.82, 0.65)} if q["style"] == "round" else q,
    ),
    land("feeder", manger, (2.1, 0.9, 1.22), "slant upright timber", free=access(1, True)),
    land("hay_rack", manger, (1.8, 0.9, 1.27), "timber upright slant", free=access(1, True)),
    land(
        "salt_lick",
        lick,
        (0.46, 0.46, 0.77),
        "block wheel hood",
        ("cream", "pink"),
        group="small",
        on="grass",
        tall=lambda a: 1 if a["style"] == "hood" else 0.77,
        free=access(0.8),
    ),
    land("electric_fence", fence, (3.34, 0.52, 1.19), "wire tape low", on="grass", free=access(0.6, True)),
    land(
        "field_gate",
        gate,
        (3.9, 0.34, 1.36),
        "five_bar rails mesh picket stock cross",
        on="grass",
        choices={"door": ("shut", "open")},
        door=lambda a: (0, 0, 3.6),
        free=access(3.65, True),
    ),
    land("stile", stile, (1.17, 1.8, 1.46), "step double ladder", on="grass", free=access(0.9, True)),
)
