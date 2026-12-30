"""Small traders. The long counter is on the -Y side."""

import math

from .fittings import DARK, GOLD, RED, SIDES, WHITE, foot, hinges, letters, street


def produce(d, x, y, z, i):
    with d.at((x, y, z), rx=9):
        d.box("wood#b9996c", (0.531, 0.426, 0.018))
        for s in SIDES:
            d.box("wood#c4a679", (0.018, 0.418, 0.133), (0.256 * s, 0, 0.065))
            for h in (0.034, 0.10):
                d.box("wood#b3925e", (0.528, 0.013, 0.052), (0, 0.207 * s, h))
                for t in SIDES:
                    d.bolt("steel", (0.253 * t, 0.214 * s, h), 0.003, out="y" if s > 0 else "-y")
        if not d.far:
            fruit = ("plastic#bc3921", "plastic#8eae42", "plastic#f89423", "plastic#774632")[i % 4]
            for j in range(5):
                for k in range(4):
                    xx = 0.094 * (j - 2) + d.a.rnd.uniform(-0.005, 0.005)
                    yy = 0.092 * (k - 1.5)
                    d.ball(fruit, 0.047, (xx, yy, 0.061), n=d.n(14, 7), squash=0.91 + i * 0.046)
                    if d.close:
                        d.stick("wood#704632", (xx, yy, 0.098), (xx + 0.004, yy, 0.116), 0.002)
        else:
            d.box((RED, GOLD)[i % 2], (0.486, 0.37, 0.09), (0, 0, 0.059))


def cover(d, style):
    # The edge loops keep the awning tied at the corners. Each bay sags in two directions.
    def cloth(x, y):
        z = 2.26 + {"ridge": 0.42 * (1 - abs(y / 0.9)), "lean": 0.19 * (y + 0.9), "flat": 0}[style]
        return z - 0.081 * (1 - (x / 1.4) ** 2) - 0.024 * (1 - (y / 0.9) ** 2)

    for s in SIDES:
        d.stick("alu", (-1.39, s * 0.878, cloth(-1.39, s * 0.878)), (1.39, s * 0.878, cloth(1.39, s * 0.878)), 0.019)
        for t in SIDES:
            x, y = s * 1.32, t * 0.812
            foot(d, x, y, 0.113)
            d.stick("zinc", (x, y, 0), (x, y, cloth(x, y)), 0.021)
            d.stick("zinc", (x, y, 1.768), (0.874 * s, y, cloth(0.874 * s, y)), 0.015)
            d.tube(
                "canvas#94734e",
                [
                    (x, y, 2.027),
                    (x + 0.046 * s, y + 0.047 * t, 2.135),
                    (1.386 * s, 0.89 * t, cloth(1.39, 0.89 * t)),
                    (x - 0.019 * s, y, 2.086),
                    (x, y, 2.027),
                ],
                0.005,
                spline=2,
            )
            d.bolt("steel", (x, y - 0.021, 1.768), 0.009, out="-y")
        for t in SIDES:
            d.stick("alu", (1.32 * s, 0.89 * t, cloth(1.32, 0.89 * t)), (1.32 * s, 0, cloth(1.32, 0)), 0.019)
    for i in range(12):
        look = "canvas" if i % 2 else "canvas#f1e7d2"
        n, m = d.n(7, 4, 2), d.n(16, 6, 2)
        xs = [(i + j / n) * 2.8 / 12 - 1.4 for j in range(n + 1)]
        ys = [j * 1.8 / m - 0.9 for j in range(m + 1)]
        d.grid(look, [[(x, y, cloth(x, y) + 0.015) for y in ys] for x in xs], thick=0.004)
        for s in SIDES:
            d.grid(
                look,
                [
                    [
                        (
                            x,
                            s * (0.9 + 0.017 * t * math.sin(37 * x)),
                            cloth(x, 0.9 * s) + 0.015 - t * (0.132 + 0.041 * math.sin(math.pi * j / n)),
                        )
                        for t in (1, 0)
                    ]
                    for j, x in enumerate(xs)
                ],
                thick=0.004,
            )
        if d.close:
            d.tube("cloth#bca77d", [(xs[0], y, cloth(xs[0], y) + 0.016) for y in ys], 0.002)


def stall(d, a):
    cover(d, a["style"])
    for s in SIDES:
        for t in SIDES:
            d.stick_square("wood#926637", (s * 1.113, -0.405 + 0.236 * t, 0), (0.953 * s, -0.405 + 0.215 * t, 0.841), 0.069)
        d.box("wood#8e653c", (0.081, 0.62, 0.072), (1.02 * s, -0.414, 0.81))
    d.box("wood#b4905a", (2.52, 0.69, 0.057), (0, -0.402, 0.87))
    n = d.n(144, 48, 8)
    d.grid(
        "cloth",
        [
            [(x, -0.753 - 0.027 * math.sin(23 * x) * t, 0.896 - 0.694 * t + 0.052 * t * math.cos(6 * x)) for t in (1, 0.45, 0)]
            for x in (2.513 * (i / n - 0.5) for i in range(n + 1))
        ],
        thick=0.003,
    )
    if not d.far:
        # The front rims rest on the counter. This batten supports the 9° slope at the back.
        d.box("wood#926637", (2.38, 0.045, 0.062), (0, -0.216, 0.929))
    for i in range(4):
        produce(d, (i - 1.5) * 0.599, -0.405, 0.94, i)


def kiosk(d, a):
    d.stand("concrete", (2.442, 1.891, 0.126))
    for s in SIDES:
        d.stand("painted", (0.088, 1.846, 2.245), (s * 1.181, 0, 0.121))
        d.stand("painted", (0.418, 0.105, 2.25), (s * 0.987, -0.886, 0.121))
        for y in (-0.915, 0.915):
            d.stand("paint", (0.107, 0.107, 2.32), (s * 1.186, y, 0.092))
            foot(d, s * 1.186, y, 0.148)
    for side in SIDES:
        d.stand("painted", (0.77, 0.066, 2.246), (side * 0.808, 0.893, 0.12))
        d.stand("paint", (0.056, 0.101, 2.1), (side * 0.441, 0.897, 0.12))
    d.box("painted", (0.86, 0.066, 0.187), (0, 0.893, 2.272))
    d.box("painted", (1.601, 0.091, 0.841), (0, -0.897, 0.538))
    d.box("paint", (2.452, 0.106, 0.477), (0, -0.898, 2.126))
    letters(d, "ZOVI", 0, -0.955, 2.144, 0.203, WHITE)
    d.box("wood#836344", (1.772, 0.452, 0.057), (0, -0.984, 0.953))
    d.box("steel", (2.59, 2.065, 0.104), (0, 0, 2.38))
    if a["style"] == "gable":
        for s in SIDES:
            d.box("paint", (2.60, 1.128, 0.084), (0, s * 0.508, 2.635), rx=-s * 23)
            d.plate("painted", [(-1.019, 0), (1.019, 0), (0, 0.424)], 0.05, (1.18 * s, 0, 2.415), "side")
    elif a["style"] == "closed":
        for i in range(23):
            d.box("alu", (1.57, 0.036, 0.038), (0, -0.897, 0.999 + i * 0.04))
        d.box("rubber", (0.18, 0.044, 0.027), (0, -0.934, 1.12))
    else:
        d.box("paint", (2.569, 2.032, 0.094), (0, 0, 2.469))
    for i in range(15):
        d.box("wood#936d47", (0.095, 0.026, 0.754), ((i - 7) * 0.103, -0.951, 0.536))
    # Staff door at the back. Its clear area is distinct from the customer's.
    d.box("paint", (0.862, 0.039, 2.073), (0, 0.94, 1.165))
    hinges(d, -0.422, 0.971, 1.16, 2.01, 0.018)
    d.bolt("chrome", (0.349, 0.959, 1.223), 0.026, out="y")
    d.stick("chrome", (0.35, 0.984, 1.223), (0.246, 0.984, 1.223), 0.012)
    d.stick("chrome", (0.35, 0.921, 1.223), (0.35, 0.871, 1.223), 0.013)
    d.stick("chrome", (0.35, 0.871, 1.223), (0.246, 0.871, 1.223), 0.012)
    if a["style"] != "closed":
        d.box("paint", (1.603, 0.805, 0.045), (0, -1.323, 1.893), rx=-8)
        for s in SIDES:
            if not d.far:
                d.box("zinc", (0.056, 0.062, 0.096), (0.784 * s, -0.925, 1.305))
                d.stick("steel", (0.722 * s, -0.93, 1.305), (0.784 * s, -0.93, 1.305), 0.013)
                d.bolt("steel", (0.786 * s, -0.956, 1.336), 0.007, out="-y")
            d.stick("steel", (0.744 * s, -0.93, 1.305), (0.744 * s, -1.637, 1.931), 0.014)
            d.stick("zinc", (0.604 * s, -0.933, 1.844), (0.767 * s, -0.933, 1.844), 0.026)
            d.box("zinc", (0.082, 0.038, 0.11), (0.69 * s, -0.933, 1.898))
            d.bolt("steel", (0.69 * s, -0.952, 1.935), out="-y")
        for z in (1.02, 1.42, 1.82):
            for side in SIDES:
                d.box("wood#ba8d5c", (0.70, 0.314, 0.043), (side * 0.788, 0.698, z))
            if not d.far:
                for i in range(8):
                    d.box(
                        (GOLD, WHITE, RED, DARK)[i % 4],
                        (0.122, 0.142, 0.155 + 0.04 * (i % 3)),
                        ((0.546 + i % 4 * 0.156) * (-1 if i < 4 else 1), 0.633, z + 0.099 + 0.02 * (i % 3)),
                    )
        d.box(DARK, (0.22, 0.169, 0.13), (0.627, -0.894, 1.045))
        d.box("glass", (0.184, 0.035, 0.109), (0.627, -0.94, 1.131), rx=-17)


def kiosk_size(a):
    closed = a["style"] == "closed"
    return {**a, "size": (2.6, 2.45 if closed else 3.49, {"gable": 2.90, "closed": 2.43, "flat": 2.52}[a["style"]])}


def access(a):
    from ..garden_things.base import oblong

    return [oblong(1.96, 1.15, 0, -1.786), oblong(1.04, 1, 0, 1.507)]


THINGS = (
    street(
        "kiosk",
        kiosk,
        (2.6, 3.49, 2.52),
        "flat gable closed",
        "teal dark_green red",
        group="large",
        fits=kiosk_size,
        free=access,
        door=lambda a: (0, 0.962, 0.862),
    ),
    street(
        "market_stall",
        stall,
        (2.8, 1.86, 2.68),
        "ridge lean flat",
        "red blue dark_green",
        1.17,
        group="large",
        tall=lambda a: {"ridge": 2.68, "lean": 2.62, "flat": 2.28}[a["style"]],
    ),
)
