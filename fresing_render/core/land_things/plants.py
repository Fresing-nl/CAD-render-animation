"""One square metre per crop, one repeat per trellis. Three reusable plant arrangements."""

from math import cos, sin, tau

import numpy as np

from ..garden_things.base import Thing
from .base import BOTH, DARK, HAY, WOOD, land

GREEN = "leaf#638439"
CROPS = {
    # peak height, rows, plants in the row, peak colour
    "maize": (2.35, 2, 3, "#62853b"),
    "wheat": (0.94, 8, 12, "#c49b4d"),
    "grass": (0.68, 10, 12, "#82903e"),
    "rapeseed": (1.3, 4, 5, "#5e8139"),
    "potato": (0.56, 2, 3, "#547330"),
    "sugar_beet": (0.45, 3, 3, "#507831"),
    "sunflower": (1.9, 2, 3, "#557633"),
}


def blade(d, look, p, angle, reach, rise, width, droop=0):
    """Fold across a midrib and bow along it. Directions are in radians."""
    # Keep narrow ends just wide enough to have a normal.
    c, s = cos(angle), sin(angle)
    rows = []
    for t in np.linspace(0, 1, d.n(8, 4, 2)):
        r = width * (0.028 + 0.48 * sin(t * tau / 2) ** 0.78)
        rows.append(
            [
                (
                    p[0] + c * t * reach - s * r * k,
                    p[1] + s * t * reach + c * r * k,
                    p[2] + rise * t + droop * 4 * t * (1 - t) + 0.21 * r * abs(k),
                )
                for k in (-1, 0, 1)
            ]
        )
    d.grid(look, rows)
    if d.close and width > 0.08:
        d.tube("leaf#92a653", [row[1] for row in rows], 0.0018, n=3)


def cereal(d, a, x, y, h):
    wheat = a.id == "wheat"
    t = a.rnd.random() * tau
    high = a["stage"] == "high"
    grain = wheat and high
    top = 0.87 * h if grain else h
    lean = h * a.rnd.uniform(0.019, 0.048 if grain else 0.072)
    r = 0.0027 if wheat else 0.002
    x1, y1 = x + cos(t) * lean, y + sin(t) * lean
    d.stick("leaf", (x, y, 0), (x1, y1, top), r, n=d.n(6, 3))
    if a["stage"] == "stubble":
        return
    for i in range(d.n(4, 1)):
        f = 0.07 + i * 0.17
        blade(d, "leaf", (x + f * (x1 - x), y + f * (y1 - y), top * f), t + i * 2.7, 0.079, 0.25 * h, 0.013 if wheat else 0.009, 0.058)
    if grain:
        lean = a.rnd.uniform(0.009, 0.039)
        dx, dy = lean * cos(t), lean * sin(t)
        d.stick("straw#bd8a38", (x1, y1, top), (x1 + dx, y1 + dy, h), d.n(0.004, 0.011), 0.003, n=d.n(7, 4))
        if d.close:
            for j in range(10):
                f = j / 11
                base = (x1 + dx * f, y1 + dy * f, top + (h - top) * f)
                for side in BOTH:
                    angle = t + side * 1.5 + 0.4 * (-1) ** j
                    p = (base[0] + 0.008 * cos(angle) + dx / 10, base[1] + 0.008 * sin(angle) + dy / 10, base[2] + 0.013)
                    mid = tuple((q + r) / 2 for q, r in zip(base, p))
                    d.stick(HAY, base, mid, 0.002, 0.005, n=5)
                    d.stick(HAY, mid, p, 0.005, 0.0015, n=5)
                    d.stick(
                        HAY, p, (p[0] + dx / 4 + 0.006 * cos(angle), p[1] + dy / 4 + 0.006 * sin(angle), p[2] + 0.021), 0.00055, n=3
                    )
    elif high and d.close:
        for i in range(5):
            d.stick("grass#b1aa62", (x1, y1, top - i * 0.009), (x1 + 0.035 * cos(i * 2), y1 + 0.035 * sin(i * 2), h), 0.0014, n=3)


def sunflower(d, x, y, h):
    with d.at((x, y, h - 0.125), rx=105, rz=8):
        d.turned("soil#54371f", [(0, -0.026), (0.084, -0.014), (0.097, 0.002), (0.071, 0.021), (0, 0.03)], n=d.n(32, 14))
        for t in np.arange(d.n(27, 14)) * tau / d.n(27, 14):
            blade(d, "leaf#ffc225", (0.07 * cos(t), 0.07 * sin(t), 0), t, 0.071, 0.009, 0.038, 0.018)
        if d.close:
            for j in range(170):
                t, r = j * 2.4, 0.08 * (j / 170) ** 0.5
                d.stick(
                    "straw#91612b",
                    (r * cos(t), r * sin(t), 0.009),
                    (r * cos(t), r * sin(t), 0.032 - 0.014 * (r / 0.08) ** 2),
                    0.003,
                    n=4,
                )


def broadleaf(d, a, x, y, h):
    crop = a.id
    root = crop == "sugar_beet"
    high = a["stage"] == "high"
    angle = a.rnd.uniform(0, tau)
    r = 0.018 if crop == "maize" else 0.011
    if a["stage"] == "stubble":
        d.stick("straw", (x, y, 0), (x + 0.014 * cos(angle), y + 0.014 * sin(angle), h), r, 0.68 * r)
        for k in range(3):
            blade(d, "straw", (x, y, 0.015), angle + 2 * k, 0.053, h * 0.47, 0.019)
        return
    if root and high:
        d.turned("soil#b4a57b", [(0, 0), (0.057, 0), (0.051, 0.012), (0.035, 0.023), (0, 0.027)], (x, y, 0), n=d.n(18, 9))
    tip = h - (0.125 if high and crop == "sunflower" else 0)
    if high and crop in ("rapeseed", "potato"):
        tip = h * 0.71
    if not root:
        d.stick("leaf", (x, y, 0), (x, y, tip), r, 0.005)
    n = 10 if high else 5
    for j in range(n):
        t = angle + j * (3.10 if crop == "maize" else 2.4)
        fraction = j / n
        if root:
            blade(
                d,
                "leaf",
                (x, y, 0.021 if high else 0),
                t,
                0.159 - 0.106 * fraction,
                (0.19 + 0.65 * fraction) * h,
                0.11 if high else 0.053,
                0.064 if high else 0.022,
            )
        elif crop == "potato" and high:
            z = tip * (0.14 + 0.83 * fraction)
            end = (x + 0.126 * cos(t), y + 0.126 * sin(t), z + 0.083)
            d.stick("leaf", (x, y, z), end, 0.003, n=4)
            for s in BOTH:
                for f in (0.43, 0.77):
                    blade(
                        d,
                        "leaf",
                        (x + 0.126 * f * cos(t), y + 0.126 * f * sin(t), z + 0.083 * f),
                        t + s * 1.01,
                        0.066,
                        0.015,
                        0.055,
                        0.017,
                    )
            blade(d, "leaf", end, t, 0.067, 0.012, 0.057, 0.02)
        else:
            long = high and crop == "maize"
            z = tip * (0.08 + fraction * 0.79)
            scale = 0.186 if long else 0.14 if high else 0.078
            blade(
                d,
                "leaf",
                (x, y, z),
                t,
                scale * (1 - 0.46 * fraction),
                min(h * 0.12, 0.16),
                0.067 if long else min(0.122, h * 0.17),
                scale * 0.45,
            )
    if not high:
        return
    if crop == "sunflower":
        sunflower(d, x, y, h)
    elif crop == "maize":
        d.stick("leaf#98a441", (x, y, h * 0.52), (x + 0.066, y, h * 0.52 + 0.18), 0.042, 0.016)
        if d.close:
            for i in range(18):
                d.stick(
                    "straw#a47131",
                    (x + 0.066, y, h * 0.52 + 0.18),
                    (x + 0.092, y + a.rnd.uniform(-0.02, 0.02), h * 0.52 + 0.21),
                    0.0012,
                    n=3,
                )
        for i in range(8):
            d.stick("straw#c7ae70", (x, y, h - 0.16), (x + 0.06 * cos(i), y + 0.06 * sin(i), h - 0.015 * i), 0.003, n=4)
    elif crop in ("rapeseed", "potato"):
        for j in range(6 if crop == "rapeseed" else 2):
            t = angle + 2.4 * j
            pos = (x + 0.09 * cos(t), y + 0.09 * sin(t), h - 0.028 * j)
            d.stick("leaf", (x, y, h * 0.71), pos, 0.003, n=4)
            colour = "leaf#ffd21c" if crop == "rapeseed" else "leaf#f4e3fa"
            d.leaves(colour, [tuple(np.array(pos) + [0.021 * cos(k * 2), 0.021 * sin(k * 2), -0.006 * k]) for k in range(7)], 0.037)
            if d.close:
                for k in range(4):
                    blade(d, colour, pos, k * tau / 4, 0.021, 0.005, 0.021, 0.006)


def far_crop(d, a):
    """A low-cost, open tuft. Each strip has a foot on the ground."""
    high = a["stage"] == "high"
    flowers = {"rapeseed": "leaf#ffd420", "sunflower": "leaf#ffbd12", "wheat": HAY, "maize": "leaf#bac063"}
    for i in range(12):
        x, y = (i % 4 - 1.5) * 0.24, (i // 4 - 1) * 0.34
        t = a.rnd.uniform(0, tau)
        h = a.h * a.rnd.uniform(0.91, 1)
        w = 0.09 if a["stage"] == "high" else 0.047
        c, s = w * cos(t), w * sin(t)
        d.grid(
            "leaf",
            [
                [(x - c, y - s, 0), (x + c, y + s, 0)],
                [(x - c - s, y - s + c, h * 0.67), (x + c - s, y + s + c, h * 0.67)],
                [(x - 0.15 * c - s, y - 0.15 * s + c, h), (x + 0.15 * c - s, y + 0.15 * s + c, h)],
            ],
        )
        if high and a.id in flowers:
            d.grid(flowers[a.id], [[(x - s + u, y + c, z) for u in (-w * 0.57, w * 0.57)] for z in (0.9 * h, h)])


def crop(d, a):
    if d.far:
        far_crop(d, a)
        return
    _, nx, ny, _ = CROPS[a.id]
    for i in range(nx):
        for j in range(ny):
            x = (i + a.rnd.uniform(0.41, 0.59)) / nx - 0.5
            y = (j + a.rnd.uniform(0.42, 0.58)) / ny - 0.5
            h = a.h * a.rnd.uniform(0.91, 1)
            if a.id in ("grass", "wheat"):
                cereal(d, a, x, y, h)
            else:
                broadleaf(d, a, x, y, h)


def field(name):
    h, _, _, colour = CROPS[name]
    height = {"young": min(0.32, h * 0.35), "high": h, "stubble": min(0.15, h * 0.22)}
    return Thing(
        name,
        name.replace("_", " ").capitalize(),
        crop,
        (1, 1, h),
        forms=3,
        group="large",
        on="soil",
        choices={"stage": ("high", "young", "stubble")},
        fits=lambda q: q | {"size": (1, 1, height[q["stage"]])},
        colours=lambda q: ({"young": "#649634", "high": colour, "stubble": "#b79953"}[q["stage"]],),
    )


def foliage(d, pts, size):
    """Paired, folded leaves, with shorter blades at the growing tip."""
    if d.far:
        d.leaves("leaf", pts, size)
        return
    for i, p in enumerate(pts):
        reach = size * (0.68 + 0.18 * cos(4 * i) - 0.21 * i / len(pts))
        for side in BOTH:
            angle = i * 2.39 + side * 1.28 + p[0] * 9
            blade(
                d, "leaf", p, angle, reach, max(-p[2] * 0.89, reach * (0.56 * sin(3.5 * i + side) - 0.25)), reach * 0.68, reach * 0.28
            )


def trellis(d, a):
    hop = a.id == "hop_poles"
    tree = a.id == "orchard_row"
    x = a.w / 2 - 0.055
    n = {"pair": 2, "triple": 3, "tiered": 4}[a["style"]]
    for s in BOTH:
        d.stick(WOOD, (s * x, 0, 0), (s * x, 0, a.h), 0.052, 0.033)
    for z in [a.h - 0.05] if hop else np.linspace(0.59, a.h - (0.27 if tree else 0.13), n):
        d.stick("zinc", (-x, 0, z), (x, 0, z), 0.004)
        for s in BOTH:
            d.bolt("steel", (s * x, -0.04, z), 0.008, "-y")
    if hop:
        for u in np.linspace(-x * 0.72, x * 0.72, n):
            d.stick("cloth#b49d68", (u, 0, 0), (u, 0, a.h - 0.05), 0.005)
            ts = np.linspace(0, 1, d.n(84, 26, 5))
            pts = [(u + 0.045 * cos(t * tau * 9), 0.045 * sin(t * tau * 9), t * (a.h - 0.08)) for t in ts]
            d.tube("leaf", pts, 0.012, n=5)
            foliage(d, pts[1:], 0.235)
        return
    d.tube(
        DARK,
        [(0, 0, 0), (0.04, 0, 0.26), (-0.035, 0, 0.48), (0, 0, a.h - 0.14 if tree else 0.6)],
        [0.071, 0.056, 0.043, 0.021],
        spline=3,
    )
    for z in np.linspace(0.59, a.h - (0.27 if tree else 0.13), n) if tree else [0.59]:
        for s in BOTH:
            d.tube(
                DARK,
                [(0, 0, z), (0.15 * s, -0.02, z - 0.035), (0.34 * s, 0, z), (0.94 * x * s, 0, z + 0.023)],
                [0.026, 0.018, 0.013, 0.007],
                spline=2,
            )
            for u in np.linspace(0.13, 0.9 * x, 5 if tree else n):
                h = a.rnd.uniform(0.12, 0.22) if tree else a.rnd.uniform(0.69, 0.94)
                # Follow the dip at the spur and the slight rise along the wire.
                start = z + (0.023 * (u - 0.34) / (0.94 * x - 0.34) if u >= 0.34 else -0.035 * min(u / 0.15, (0.34 - u) / 0.19))
                pts = [
                    (
                        s * u + 0.046 * sin(7 * t + u) * t,
                        (min(0, start - z) * 0.57) * (1 - t) + 0.08 * sin(t * 8 + u * 5) * t,
                        start + t * h,
                    )
                    for t in np.linspace(0, 1, d.n(11, 7, 3))
                ]
                d.tube("leaf#596639", pts, 0.007, n=4)
                foliage(d, pts, 0.15 if tree else 0.197)
                if d.close:
                    d.tube(
                        "cloth#bb9971",
                        [(u * s + 0.018 * cos(t), 0.037 * sin(t), z + 0.04 * cos(t)) for t in np.arange(10) * tau / 10],
                        0.003,
                        closed=True,
                    )
                if not d.far:
                    spur = pts[a.rnd.randrange(2, len(pts) - 1) if tree else 2]
                    if tree:
                        if a.rnd.random() < 0.72:
                            r = a.rnd.uniform(0.031, 0.044)
                            fruit = (spur[0] + a.rnd.uniform(-0.035, 0.035), spur[1] - 0.038, spur[2] - r - 0.028)
                            d.stick(DARK, spur, fruit, 0.002, n=4)
                            d.ball("leaf#b13622", r, fruit, n=d.n(12, 7))
                    else:
                        d.stick(DARK, spur, (s * u, -0.035, z + 0.03), 0.004, n=4)
                        for k in range(d.n(13, 3)):
                            d.ball(
                                "leaf#54425b",
                                0.019,
                                (s * u + 0.021 * cos(k * 2.4), -0.035 + 0.015 * sin(k * 2.4), z + 0.13 - k * 0.009),
                                n=6,
                            )


def beans(d, a):
    n = {"ridge": 5, "tent": 3, "long": 7}[a["style"]]
    d.stick(WOOD, (-1, 0, 2.1), (1, 0, 2.1), 0.023)
    for x in np.linspace(-0.9, 0.9, n):
        for s in BOTH:
            d.stick(WOOD, (x, s * 0.44, 0), (x, -s * 0.035, 2.24), 0.016, 0.01)
            pts = [
                (x + 0.035 * cos(38 * t), s * (0.44 - 0.475 * t) + 0.028 * sin(38 * t), t * 2.11)
                for t in np.linspace(0, 0.92, d.n(52, 17, 3))
            ]
            d.tube("leaf", pts, 0.005, n=3)
            foliage(d, pts[1:], 0.154)
        d.stick("cloth#ba9c67", (x, 0, 2.045), (x, 0, 2.128), 0.046)


THINGS = (
    land("bean_poles", beans, (2.16, 1.1, 2.26), "ridge tent long", ("#46782d",), on="soil", group="large"),
    *(
        land(name, trellis, size, "triple pair tiered", ("#567f2f", "#709634"), on="soil", group="large")
        for name, size in [("vine", (1.4, 0.7, 1.66)), ("orchard_row", (2.4, 0.79, 2.48)), ("hop_poles", (3.4, 0.6, 5.4))]
    ),
    *(field(name) for name in CROPS),
)
