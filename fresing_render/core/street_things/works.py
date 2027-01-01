"""Portable road works equipment."""

import math

from ..garden_things.base import disc, oblong
from .fittings import DARK, GOLD, RED, SIDES, WHITE, button, hinges, street


def barrier(d, a):
    style = a["style"]
    for s in SIDES:
        x = 0.83 * s
        d.stand("rubber", (0.18, 0.50, 0.078), (x, 0, 0), r=0.012)
        for t in SIDES if style == "fold" else [0]:
            d.stick_square("paint", (x, 0.183 * t, 0.068), (x, 0, 0.98), (0.062, 0.065))
        d.bolt("steel", (x, -0.039, 0.944), 0.014, out="-y")
    for z in [0.842, 0.32] if style != "mesh" else [0.842, 0.146]:
        y_face = -0.21 if style == "fold" else -0.063
        d.box(WHITE, (1.98, 0.049, 0.189), (0, y_face, z))
        for i in range(-4, 5):
            d.plate(RED, [(-0.07, -0.091), (0.033, -0.091), (0.07, 0.091), (-0.033, 0.091)], 0.002, (i * 0.216, y_face - 0.026, z), "front")
        for s in SIDES:
            y = -0.183 * (0.98 - z) / 0.912 if style == "fold" else 0
            d.box("zinc", (0.052, abs(y - y_face) + 0.007, 0.071), (s * 0.83, (y + y_face) / 2, z))
            d.bolt("steel", (s * 0.83, y_face - 0.028, z), out="-y")
    if style == "mesh":
        d.net("net#df651f", (-0.83, 0, 0.23), (1.66, 0, 0), (0, 0, 0.53))
    elif style == "picket":
        for i in range(-5, 6):
            d.box("plastic", (0.065, 0.033, 0.433), (i * 0.14, -0.026, 0.576))


def cone(d, a):
    h = a.h
    r = h * 0.20
    d.stand("rubber", (r * 2.7, r * 2.7, 0.044), r=0.016)
    d.turned("plastic", [(r * 1.1, 0.041), (r * 1.1, 0.061), (r, 0.073), (0.041, h - 0.012), (0.036, h), (0.026, h), (0.024, h - 0.097)])
    for i in [0.33, 0.68] if a["style"] != "short" else [0.48]:

        def radius(z):
            return r + (0.041 - r) * (z - 0.073) / (h - 0.085) + 0.002

        lo, hi = h * (i - 0.076), h * (i + 0.076)
        d.turned(WHITE, [(radius(lo), lo), (radius(hi), hi)], n=d.n(48, 20, 7))
    if d.close:
        for i in SIDES:
            for j in SIDES:
                d.bolt("rubber", (i * r, j * r, 0.045), 0.011)


def beacon(d, a):
    d.stand("rubber", (0.212, 0.182, 0.046))
    d.stand("plastic", (0.16, 0.131, 0.207), (0, 0, 0.03), r=0.012)
    d.box(DARK, (0.161, 0.134, 0.016), (0, 0, 0.179))
    if a["style"] == "dome":
        d.turned("plastic#ff7209", [(0.092, 0.228), (0.096, 0.242), (0.083, 0.381), (0.057, 0.402), (0, 0.414)])
    else:
        button(d, DARK, 0, 0.052, 0.319, 0.11, 0.104)
        for s in SIDES if a["style"] == "double" else [-1]:
            with d.at(rz=0 if s == -1 else 180):
                button(d, "plastic#fe880c", 0, -0.052, 0.319, 0.098, 0.025, 32)
                if not d.far:
                    for i in range(1, 7):
                        r = 0.014 * i
                        d.turned("plastic#ffad18", [(r, -0.077), (r + 0.002, -0.081), (r + 0.004, -0.077)], (0, 0, 0.319), axis="y")
    for s in SIDES:
        d.bolt("steel", (s * 0.052, -0.066, 0.104), out="-y")


def road_plate(d, a):
    holes = [disc(0.028, x, y, n=d.n(24, 8)) for x in (-1.09, 1.09) for y in (-0.48, 0.48)]
    d.plate("steel", oblong(2.4, 1.2), 0.02, (0, 0, 0.01), holes=holes, bevel=0.002)
    if a["style"] == "grip":
        for i in range(-12, 13):
            d.box("rubber", (0.024, 1.12, 0.004), (i * 0.084, 0, 0.022), r=0.001 if d.close else 0)
    if a["style"] == "ramp":
        for s in SIDES:
            d.plate("rubber", [(0, 0), (0.09 * s, 0), (0, 0.021)], 2.4, (0, 0.6 * s, 0), "side")
    if d.close:
        for s in SIDES:
            for j in range(21):
                d.box(GOLD, (0.061, 0.032, 0.001), ((j - 10) * 0.11, 0.57 * s, 0.0206), rz=12)


def bag(d, a):
    width, depth, h = a.w, a.d, a.h
    if d.far:
        d.box("cloth", (0.81 * width, depth, h), (-width * 0.07, 0, h * 0.5))
        d.stick("cloth", (0.306 * width, 0, h * 0.5), (0.48 * width, 0, h * 0.5), 0.041)
        return
    # Flatten the underside, then gather the canvas into a neck and flare out the loose end.
    rings = [
        (-0.495, 0.07, 0.07),
        (-0.477, 0.55, 0.44),
        (-0.431, 0.86, 0.75),
        (-0.34, 0.99, 0.94),
        (-0.21, 1, 1),
        (-0.09, 0.98, 1),
        (0.025, 0.96, 0.96),
        (0.13, 0.91, 0.92),
        (0.21, 0.76, 0.83),
        (0.27, 0.54, 0.73),
        (0.32, 0.33, 0.61),
        (0.375, 0.137, 0.29),
        (0.398, 0.135, 0.29),
        (0.43, 0.23, 0.43),
        (0.49, 0.36, 0.63),
    ]

    def point(t, x, r, b):
        fold = math.sin(7 * t + 6 * x) * 0.067 + math.cos(11 * t - 3 * x) * 0.043
        f = 1 + fold * max(0.15, (x - 0.14) * 3)
        y = depth * 0.5 * r * math.cos(t) * f
        z = max(0.001, h * (0.466 + 0.524 * b * math.sin(t) * f))
        return (width * x, y, z)

    n = d.n(64, 28)
    surface = [[point(i * 2 * math.pi / n, *row) for row in rings] for i in range(n + 1)]
    d.grid("cloth", surface, thick=0.002)
    for i in (0, n // 2):
        d.tube("cloth", surface[i], 0.003)
    mid = h * 0.466
    d.stick("cloth", (-0.496 * width, 0, mid), (-0.47 * width, 0, mid), 0.017)
    d.stick("canvas#6a5036", (0.378 * width, 0, mid), (0.41 * width, 0, mid), 0.035)
    d.tube(
        "canvas#6a5036",
        [(width * 0.4, -0.023, mid), (width * 0.39, -0.06, mid - 0.011), (width * 0.46, -0.08, 0.005), (width * 0.49, -0.122, 0.004)],
        0.003,
        spline=2,
    )


def hut(d, a):
    for x in (-1.49, 1.49):
        for y in (-0.994, 0.994):
            d.stand("concrete", (0.2, 0.2, 0.125), (x, y, 0))
            d.stand("paint", (0.107, 0.105, 2.38), (x, y, 0.11))
    for z in (0.17, 2.469):
        d.box("paint", (3.17, 2.17, 0.142), (0, 0, z))
    for s in SIDES:
        d.box("paint#d5d9d4", (0.061, 2.04, 2.19), (s * 1.471, 0, 1.32))
        if not d.far:
            for j in range(17):
                d.box("paint#c0c6c3", (0.024, 0.042, 2.18), (s * 1.508, (j - 8) * 0.111, 1.32))
    d.box("paint#d5d9d4", (2.94, 0.054, 2.17), (0, 0.99, 1.32))
    # Front wall around the light and entrance.
    d.box(WHITE, (1.85, 0.064, 0.827), (-0.525, -0.992, 0.64))
    d.box(WHITE, (1.85, 0.064, 0.657), (-0.525, -0.992, 2.079))
    for x in (-1.29, 0.24):
        d.box(WHITE, (0.325, 0.064, 0.715), (x, -0.992, 1.406))
    d.box("glass", (1.185, 0.018, 0.7), (-0.525, -0.983, 1.404))
    for s in SIDES:
        d.box("zinc", (0.048, 0.098, 0.742), (-0.525 + s * 0.60, -0.992, 1.408))
        d.box("zinc", (1.223, 0.092, 0.047), (-0.525, -0.992, 1.406 + s * 0.349))
    if a["style"] == "shutter":
        for j in range(18):
            d.box("alu", (1.17, 0.042, 0.039), (-0.525, -1.056, 1.077 + j * 0.039))
    else:
        d.box("zinc", (0.041, 0.085, 0.697), (-0.52, -0.992, 1.41))
    if a["style"] == "awning":
        d.box("paint", (1.586, 0.61, 0.038), (-0.512, -1.272, 1.931), rx=10)
        for x in (-1.18, 0.16):
            d.stick("steel", (x, -1.019, 1.46), (x, -1.548, 1.89), 0.018)
    d.box(WHITE, (1.053, 0.066, 2.174), (0.92, -0.993, 1.32))
    d.box("paint", (0.917, 0.04, 2.031), (0.93, -1.039, 1.248))
    hinges(d, 1.382, -1.056, 1.246, 2, 0.017)
    d.stick("chrome", (0.55, -1.09, 1.207), (0.723, -1.09, 1.207), 0.013)
    button(d, "steel", 0.55, -1.042, 1.207, 0.024, 0.056)
    d.stand("zinc", (0.98, 0.33, 0.111), (0.914, -1.21, 0))


THINGS = (
    street("barrier", barrier, (2, 0.5, 0.98), "picket fold mesh", "orange red"),
    street(
        "cone",
        cone,
        (0.405, 0.405, 0.75),
        "tall short motorway",
        "orange",
        group="small",
        fits=lambda a: {**a, "size": {"short": (0.27, 0.27, 0.5), "tall": (0.405, 0.405, 0.75), "motorway": (0.54, 0.54, 1.0)}[a["style"]]},
    ),
    street("work_lamp", beacon, (0.22, 0.19, 0.43), "double dome single", "yellow orange", group="small"),
    street("road_plate", road_plate, (2.4, 1.39, 0.024), "grip ramp plain", group="small"),
    street(
        "sandbag",
        bag,
        (0.6, 0.36, 0.15),
        "long broad plump",
        "beige sand sage",
        group="small",
        fits=lambda a: {**a, "size": {"long": (0.6, 0.36, 0.15), "broad": (0.55, 0.41, 0.162), "plump": (0.49, 0.31, 0.215)}[a["style"]]},
    ),
    street(
        "site_hut",
        hut,
        (3.2, 3.17, 2.54),
        "awning shutter plain",
        "blue red sage",
        1.17,
        group="large",
        door=lambda a: (0.93, -1.058, 0.917),
    ),
)
