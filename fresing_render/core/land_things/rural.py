"""Orchard, farm track, chapel and allotment furniture."""

from itertools import pairwise
from math import cos, sin, tau

import numpy as np

from ..garden_things import ask, info
from ..garden_things.base import oblong
from .base import BOTH, DARK, HAY, WOOD, access, flange, land, slats


def hive(d, a):
    n = {"deep": 3, "cottage": 2, "tower": 4}[a["style"]]
    for x in (-0.16, 0.16):
        d.stand(WOOD, (0.07, 0.54, 0.16), (x, 0, 0))
    d.box(WOOD, (0.45, 0.64, 0.035), (0, -0.05, 0.17))
    d.box("rubber", (0.32, 0.43, 0.024), (0, -0.04, 0.198))
    for j in range(n):
        z = 0.21 + j * 0.17
        d.stand("painted", (0.41, 0.51, 0.168), (0, 0, z))
        for s in BOTH:
            d.box(DARK, (0.12, 0.014, 0.028), (0, s * 0.255, z + 0.1))
            d.box(WOOD, (0.14, 0.026, 0.014), (0, s * 0.26, z + 0.115))
            for x in (-0.177, 0.177):
                d.bolt("zinc", (x, s * 0.255, z + 0.12), out="y" if s > 0 else "-y")
    z = 0.21 + 0.17 * n
    d.stand("zinc", (0.45, 0.55, 0.055), (0, 0, z))
    if n == 2:
        for s in BOTH:
            d.box("painted", (0.27, 0.59, 0.031), (0.119 * s, 0, z + 0.104), ry=s * 25)


def scarecrow(d, a):
    d.stick(WOOD, (0, 0, 0), (0, 0, 1.71), 0.038)
    tilt = {"coat": 0, "lean": 12, "smock": -9}[a["style"]]
    d.stick(WOOD, (-0.76, 0, 1.35 - tilt * 0.01), (0.76, 0, 1.35 + tilt * 0.01), 0.025)
    # A gathered shirt hangs from the bar. Give the lower hem a wave.
    n = d.n(42, 22, 8)
    rows = []
    for z, w in [(0.65, 0.31 if tilt < 0 else 0.22), (0.81, 0.21), (0.89, 0.132), (1.2, 0.19), (1.34, 0.26), (1.42, 0.09)]:
        rows.append(
            [
                ((w + 0.012 * sin(9 * t)) * cos(t), (0.123 + 0.01 * sin(7 * t)) * sin(t), z + 0.025 * cos(5 * t))
                for t in np.linspace(0, tau, n + 1)
            ]
        )
    d.grid("cloth", rows, 0.004)
    for s in BOTH:
        y = s * tilt * 0.01
        d.tube(
            "cloth",
            [(s * 0.13, 0, 1.31), (s * 0.31, 0, 1.31 + y * 0.4), (s * 0.55, 0, 1.29 + y), (s * 0.62, 0, 1.27 + y)],
            [0.14, 0.11, 0.09, 0.08],
            spline=3,
        )
        if not d.far:
            for j in range(18):
                d.stick(
                    HAY,
                    (s * 0.58, 0, 1.27 + y),
                    (s * a.rnd.uniform(0.67, 0.75), a.rnd.uniform(-0.064, 0.064), 1.25 + y + a.rnd.uniform(-0.09, 0.07)),
                    0.004,
                )
        d.tube("cloth#344965", [(s * 0.087, 0, 0.76), (s * 0.11, 0, 0.52), (s * 0.16, 0.04, 0.27)], [0.098, 0.083, 0.074], spline=3)
        d.ball("plastic#392c21", 0.013, (s * 0.048, -0.132, 1.58), n=10)
    d.ball("canvas#cfb37e", 0.145, (0, 0, 1.57), squash=1.19)
    d.turned(HAY, [(0, 1.68), (0.24, 1.67), (0.24, 1.68), (0.15, 1.70), (0.106, 1.82), (0, 1.84)], ry=0)
    d.turned("cloth#7f422b", [(0.16, 0.87), (0.16, 0.908), (0.14, 0.91)])
    d.bent("cloth#9d3621", 0.068, [(-0.135, 0.91), (-0.21, 0.74), (-0.27, 0.62)], thick=0.005)


def tower(d, a):
    closed = a["style"] == "blind"
    for s in BOTH:
        for t in BOTH:
            d.stick_square(WOOD, (s * 0.94, t * 0.84, 0), (s * 0.72, t * 0.59, 2.4), 0.117)
        d.stick_square(DARK, (s * 0.9, -0.77, 0.44), (s * 0.77, 0.62, 2.25), 0.069)
        d.stick_square(DARK, (-0.9, s * 0.78, 0.44), (0.77, s * 0.62, 2.25), 0.069)
        d.stand(WOOD, (0.075, 0.075, 1.04 if a["style"] == "platform" else 1.94), (s * 0.71, 0.56, 2.39))
        d.stand(WOOD, (0.075, 0.075, 1.04 if a["style"] == "platform" else 1.94), (s * 0.71, -0.56, 2.39))
        d.boards(WOOD, 1.2, 1.02 if closed else 0.33, (s * 0.71, 0, 2.4), rz=s * 90)
        d.box(WOOD, (0.08, 1.22, 0.075), (s * 0.71, 0, 3.4))
        d.stick_square(WOOD, (s * 0.24, -1.36, 0), (s * 0.24, -0.64, 2.46), 0.065)
        d.boards(WOOD, 0.45, 1.0, (s * 0.49, -0.56, 2.4))
    for i in range(1, 9):
        y, z = -1.36 + i * 0.08, i * 2.46 / 9
        d.box(WOOD, (0.55, 0.09, 0.04), (0, y, z))
        for s in BOTH:
            d.bolt("steel", (s * 0.24, y - 0.045, z), out="-y")
    d.boards(WOOD, 1.46, 1.85 if closed else 1.03, (0, 0.56, 2.4))
    slats(d, WOOD, 1.62, 1.35, 2.36, 10, thickness=0.085)
    if a["style"] != "platform":
        d.box("felt#393f39", (1.77, 1.58, 0.088), (0, 0, 4.32), rx=3)
    if closed:
        d.boards(DARK, 1.46, 0.39, (0, -0.56, 3.84))


def sign(d, a):
    d.stand(WOOD, (0.115, 0.115, 2.32))
    d.box("zinc", (0.127, 0.127, 0.025), (0, 0, 2.32))
    for i, angle in enumerate({"fork": (0, 180), "junction": (0, 120, 230), "trail": (0,)}[a["style"]]):
        with d.at((0, 0, 2.12 - i * 0.194), rz=angle):
            d.plate(
                "painted",
                [(-0.078, -0.084), (0.62, -0.084), (0.76, 0), (0.62, 0.084), (-0.078, 0.084)],
                0.033,
                (0, -0.075, 0),
                "front",
                0.004,
            )
            if not d.far:
                from ..boats.fit import strokes

                lines, width = strokes(("VELLOR", "KELNU", "ARVOX")[i], 0.091)
                for side in BOTH:
                    with d.at((0.342, -0.075 + side * 0.017, -0.045), rz=180 if side > 0 else 0):
                        for line in lines:
                            for (x, z), (u, v) in pairwise(line):
                                d.stick_square("painted#f1e4be", (x - width / 2, 0, z), (u - width / 2, 0, v), (0.0018, 0.013), r=0)
            for z in (-0.048, 0.048):
                d.bolt("steel", (0, -0.092, z), 0.01, "-y")


def bench(d, a):
    pew = a.id == "chapel_bench"
    w = a.w
    for s in BOTH:
        x = s * (w / 2 - (0.034 if pew else 0.18))
        if pew:
            h = 0.87 if a["style"] == "high" else 0.62
            d.plate(
                "wood", [(-0.27, 0), (0.25, 0), (0.29, h), (0.14, h), (-0.20, 0.56), (-0.26, 0.5)], 0.059, (x, 0, 0), "side", 0.007
            )
        elif a["style"] == "stone":
            d.stand("stone#9a9488", (0.16, 0.53, 0.44), (x, 0, 0))
        else:
            for y in (-0.175, 0.175):
                d.stand(DARK, (0.093, 0.096, 0.40), (x, y, 0))
        d.box(DARK, (0.076, 0.48, 0.06), (x, 0, 0.4))
        if a["style"] != "plain":
            d.stick_square(DARK, (x, 0.18, 0.22), (x, 0.286, 0.91), 0.067)
        if a["style"] in ("arms", "high"):
            d.stand(WOOD, (0.046, 0.048, 0.215), (x, -0.174, 0.46))
            d.box(WOOD, (0.08, 0.46, 0.042), (x, 0.015, 0.68))
    if pew:
        w -= 0.113
    slats(d, "wood", w, 0.44, 0.45, 4)
    if a["style"] != "plain":
        for z in (0.61, 0.775):
            d.box("wood", (w, 0.039, 0.155), (0, 0.149 + (z - 0.22) * 0.154, z), rx=-9)
            for s in BOTH:
                d.bolt("zinc", (s * (w / 2 - 0.18), 0.124 + (z - 0.22) * 0.154, z), out="-y")
    if pew and a["style"] != "simple":
        d.box("wood", (w, 0.14, 0.026), (0, 0.358, 0.64))
        d.box(DARK, (w, 0.02, 0.07), (0, 0.424, 0.668))


def picnic(d, a):
    slats(d, "wood", 1.8, 0.74, 0.744, 6)
    for s in BOTH:
        x = s * 0.72
        d.box(DARK, (0.064, 1.6, 0.096), (x, 0, 0.39))
        d.box(DARK, (0.064, 0.716, 0.084), (x, 0, 0.686))
        for t in BOTH:
            d.stick_square(WOOD, (x, t * (0.29 if a["style"] == "straight" else 0.59), 0.02), (x, t * 0.18, 0.706), (0.07, 0.105))
            d.bolt("steel", (x + s * 0.032, t * 0.395, 0.39), 0.015, "x" if s > 0 else "-x")
        d.stick_square(DARK, (0, 0, 0.70), (x, 0, 0.4), 0.063)
        slats(d, "wood", 1.8, 0.31, 0.456, 3, s * 0.68)
        if a["style"] == "back":
            for t in BOTH:
                d.stick_square(WOOD, (t * 0.72, s * 0.78, 0.38), (t * 0.72, s * 0.91, 0.87), 0.064)
            d.box("wood", (1.8, 0.041, 0.19), (0, s * 0.85, 0.756), rx=-s * 13)


def headstone(d, a):
    d.stand("stone", (0.70, 0.25, 0.13))
    w = 0.295
    crown = {
        "arch": [(w * cos(t), 0.67 + 0.23 * sin(t)) for t in np.linspace(0, tau / 2, 17)],
        "slab": [(w, 0.86), (0.26, 0.9), (-0.26, 0.9), (-w, 0.86)],
        "broken": [(w, 0.69), (0.19, 0.73), (0.16, 0.83), (0.07, 0.81), (0.01, 0.9), (-0.21, 0.84), (-w, 0.71)],
    }[a["style"]]
    d.plate("stone", [(-w, 0.12), (w, 0.12), *crown], 0.112, frame="front", bevel=0.012)
    if a["style"] == "broken" and not d.far:
        d.bits("moss#626344", [(a.rnd.uniform(-w, w), -0.067, 0.136) for _ in range(31)], 0.056)
    if a["style"] == "arch":
        d.turned(
            "stone", [(0.067, 0), (0.071, 0.006), (0.062, 0.014), (0.056, 0.013), (0.058, 0)], (0, -0.054, 0.72), rx=90, closed=True
        )


def pump(d, a):
    flange(d, 0, 0, 0.35)
    d.turned(
        "paint",
        [
            (0, 0.02),
            (0.155, 0.02),
            (0.146, 0.08),
            (0.092, 0.13),
            (0.082, 0.72),
            (0.112, 0.76),
            (0.112, 0.95),
            (0.132, 0.96),
            (0.126, 1),
            (0.083, 1.04),
            (0, 1.05),
        ],
    )
    d.stick("steel", (-0.07, 0, 1.05), (0.07, 0, 1.05), 0.023)
    d.tube("paint", [(0, -0.08, 0.83), (0, -0.25, 0.84), (0, -0.36, 0.8), (0, -0.38, 0.71)], 0.043, spline=4, caps=False)
    d.stick("steel", (0, 0, 0.98), (0, 0, 1.1), 0.027)
    d.tube("paint", [(0, 0, 1.05), (0, 0.19, 1.11), (0, 0.36, 1.04), (0, 0.52, 0.76)], 0.024, spline=4)
    d.stick("wood", (0, 0.52, 0.76), (0, 0.56, 0.63), 0.032)
    if a["style"] != "plain":
        d.turned("stone#aaa193", [(0, 0), (0.34, 0), (0.35, 0.25), (0.31, 0.25), (0.28, 0.11), (0, 0.11)], (0, -0.53, 0))
        if a["style"] == "wet":
            d.stick("water", (0, -0.53, 0.18), (0, -0.53, 0.2), 0.299)


def compost(d, a):
    n = {"single": 1, "double": 2, "triple": 3}[a["style"]]
    w = 1.16
    for i in range(n + 1):
        x = (i - n / 2) * w
        for y in (-0.55, 0.55):
            d.stand(DARK, (0.078, 0.078, 1.05), (x, y, 0))
        d.boards(WOOD, 1.09, 1, (x, 0, 0), gap=0.023, rz=90)
    for i in range(n):
        x = (i - (n - 1) / 2) * w
        for y in (-0.55, 0.55):
            d.boards(WOOD, w - 0.03, 0.46 if y < 0 else 1, (x, y, 0), gap=0.021)
        d.stand("soil#46321e", (1.076, 1.04, 0.38), (x, 0, 0))
        d.heap("soil#46321e", 1.08, 1.02, 0.285 - i * 0.064, (x, 0, 0.365), steep=0.41, rough=0.37)
        if not d.far:
            d.bits(
                "soil#574630",
                [(x + a.rnd.uniform(-0.32, 0.32), a.rnd.uniform(-0.28, 0.28), 0.57 - i * 0.055) for _ in range(d.n(132, 39))],
                0.11,
            )
        if d.close:
            d.leaves("leaf#867142", [(x + a.rnd.uniform(-0.48, 0.48), -0.62, 0.01) for _ in range(17)], 0.12)


def building(a):
    glass = a.id == "allotment_greenhouse"
    style = a["style"]
    args = {"frame": style} if glass else {"wall": "metal" if style == "flat" else "wood", "roof": style}
    return ask("greenhouse" if glass else "shed", size=a["size"], door=a["door"], **args)


def allotment(d, a):
    q = building(a)
    from ..garden_things import base, things

    t = things()[q["thing"]]
    t.draw(d, base.Asked(t, q))
    if q["thing"] == "greenhouse":
        for s in BOTH:
            x = s * (a.w / 2 - 0.35)
            d.box(WOOD, (0.48, a.d - 0.44, 0.23), (x, 0, 0.14))
            d.box("soil#553423", (0.45, a.d - 0.47, 0.036), (x, 0, 0.25))


def hut(glass):
    sizes = (
        {"alu": (2, 2.6, 2.15), "painted": (2.6, 3.4, 2.3), "wood": (1.6, 2, 2)}
        if glass
        else {s: (2.4, 2, 2.2) for s in ("gable", "mono", "flat")}
    )
    return land(
        "allotment_greenhouse" if glass else "allotment_shed",
        allotment,
        next(iter(sizes.values())),
        " ".join(sizes),
        ("sage", "oak", "green"),
        fits=lambda q: q | {"size": sizes[q["style"]]},
        choices={"door": ("shut", "open")},
        group="large",
        on="soil" if glass else "hard",
        outline=lambda a: oblong(a.w + 0.26, a.d + 0.24) if not glass else oblong(a.w, a.d),
        door=lambda a: info(building(a)).door,
        free=lambda a: info(building(a)).free,
        tall=lambda a: info(building(a)).height,
    )


THINGS = (
    land(
        "beehive",
        hive,
        (0.55, 0.75, 0.78),
        "deep tower cottage",
        ("cream", "sage", "light_blue"),
        free=access(1.4),
        tall=lambda a: {"deep": 0.78, "tower": 0.95, "cottage": 0.74}[a["style"]],
    ),
    land("scarecrow", scarecrow, (1.6, 0.6, 1.85), "coat lean smock", ("navy", "red", "teal"), on="soil"),
    land(
        "hunting_stand",
        tower,
        (2, 2.8, 4.42),
        "blind roof platform",
        on="grass",
        free=access(1),
        group="large",
        tall=lambda a: 3.46 if a["style"] == "platform" else 4.42,
    ),
    land("wayside_sign", sign, (1.56, 1.56, 2.34), "fork trail junction", ("dark_green", "blue", "brown"), on="grass", free=access(1)),
    land(
        "wayside_bench",
        bench,
        (1.8, 0.65, 0.92),
        "arms plain stone",
        ("oak", "teak", "larch"),
        free=access(1),
        tall=lambda a: 0.47 if a["style"] == "plain" else 0.92,
    ),
    land(
        "picnic_table",
        picnic,
        (1.8, 1.9, 0.77),
        "trestle straight back",
        ("oak", "teak"),
        free=access(0.9, True),
        tall=lambda a: 0.9 if a["style"] == "back" else 0.77,
    ),
    land("chapel_bench", bench, (2.1, 0.88, 0.92), "high simple shelf", ("walnut", "oak"), on="hard", free=access(0.85)),
    land(
        "headstone", headstone, (0.70, 0.25, 0.9), "arch slab broken", ("grey", "light_grey", "anthracite"), on="grass", free=access(2)
    ),
    land("hand_pump", pump, (0.72, 1.8, 1.15), "basin plain wet", ("dark_green", "navy", "black"), on="hard", free=access(0.85, True)),
    land(
        "compost",
        compost,
        (1.26, 1.2, 1.05),
        "single double triple",
        on="soil",
        group="large",
        free=access(1.25),
        fits=lambda q: q | {"size": (1.16 * ("single", "double", "triple").index(q["style"]) + 1.26, 1.2, 1.05)},
    ),
    hut(False),
    hut(True),
)
