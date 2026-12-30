"""Equipment at a pitch and along its touchline."""

from math import cos, sin, tau

import numpy as np

from .base import BOTH, WOOD, access, flange, land, slats

CORD = "cloth#edece1"


def mesh(d, points, look):
    """The same sagging surface in real cords up close and scaled mesh at a distance."""
    v = np.asarray(points)
    if d.close:
        for rows in (v, v.transpose(1, 0, 2)):
            for row in rows:
                d.tube(look, row, 0.0023, n=4, caps=False)
    else:
        uv = np.zeros_like(v)
        uv[:, :, 0] = np.arange(len(v))[:, None] * 0.022
        uv[:, :, 1] = np.arange(v.shape[1]) * 0.022
        d.grid("net" + look[5:], v, g=uv)
    for row in [v[0], v[-1], v[:, 0], v[:, -1]]:
        d.tube(look, row, 0.005, n=5)


def goal(d, a):
    full = a.id == "goal"
    r = 0.06 if full else 0.04
    w, h = a.w - 4 * r, a.h - 2 * r
    front, back = -a.d / 2 + r, a.d / 2 - r
    roof = front + {"box": a.d * 0.75, "slant": 0.37, "deep": a.d * 0.50}[a["style"]]
    pitch = 0.12
    yzs = [(y, h) for y in np.linspace(front, roof, round((roof - front) / pitch), endpoint=False)]
    yzs.extend(
        (roof + (back - roof) * u + 0.12 * sin(u * tau / 2), h * (1 - u) + 0.018 * u) for u in np.linspace(0, 1, round(h / pitch) + 1)
    )
    xs = np.linspace(-w / 2, w / 2, round(w / pitch) + 1)
    mesh(
        d,
        [
            [(x, y, z - 0.065 * (1 - (2 * x / w) ** 2) * sin(tau * 0.5 * (y - front) / (back - front)) * z / h) for y, z in yzs]
            for x in xs
        ],
        CORD,
    )
    d.stick("paint", (-w / 2 - r, front, h + r), (w / 2 + r, front, h + r), r)
    d.stick("zinc", (-w / 2 - r, back, 0.027), (w / 2 + r, back, 0.027), 0.027)
    for s in BOTH:
        x = s * (w / 2 + r)
        d.stick("paint", (x, front, 0), (x, front, h + r), r)
        d.stick("zinc", (x, front, 0.027), (x, back, 0.027), 0.027)
        d.tube("zinc", [(x, front, h), (x, roof, h), (x, back, 0.027)], 0.019)
        if not d.far:
            for y in np.linspace(front, roof, 6):
                d.stick(CORD, (x, y, h), (s * w / 2, y, h), 0.004)
            for t in np.linspace(0.08, 0.98, 8):
                y = roof + (back - roof) * t
                z = h * (1 - t) + 0.018 * t
                d.stick(CORD, (x, y, z), (s * w / 2, y + 0.12 * sin(t * tau / 2), z), 0.004)
        for y in (front, back):
            d.bolt("steel", (x, y, 0.053), 0.012)
        mesh(
            d,
            [
                [
                    (
                        s * w / 2,
                        front + (roof - front) * u + (back - roof) * u * v + 0.12 * u * sin(v * tau / 2),
                        h * (1 - v) + v * 0.018,
                    )
                    for v in np.linspace(0, 1, round(h / pitch) + 1)
                ]
                for u in np.linspace(0, 1, round(a.d / pitch) + 1)
            ],
            CORD,
        )


def net(d, a):
    tennis = a.id == "tennis_net"
    height = 0.914 if tennis else {"match": 2.43, "lower": 2.24, "practice": 2.05}[a["style"]]
    w = 12.8 if tennis else 9.5

    def top(t):
        return height + (0.156 if tennis else 0.034) * t * t

    for s in BOTH:
        x = (6.4 if tennis else 5.15) * s
        flange(d, x, 0, 0.24)
        if a["style"] == "square":
            d.stand("paint", (0.08, 0.08, a.h), (x, 0, 0))
        else:
            d.stick("paint", (x, 0, 0), (x, 0, a.h), 0.045)
        if a["style"] == "mobile":
            d.box("steel", (0.52, 0.86, 0.072), (x, 0, 0.036))
            for y in (-0.39, 0.39):
                d.stick("steel", (x, y, 0.062), (x, 0, 0.61), 0.012)
        if not tennis:
            d.stick("plastic", (x, 0, 0.05), (x, 0, 1.66), 0.09)
            for z in (height + 0.034, height - 0.965):
                d.stick(CORD, (x, 0, z), (s * w / 2, 0, z), 0.005)
        if not d.far:
            d.stick("zinc", (x, 0, a.h - 0.23), (x, -0.085, a.h - 0.23), 0.038)
            d.box("zinc", (0.026, 0.02, 0.15), (x, -0.09, a.h - 0.293))
            d.stick("rubber", (x, -0.09, a.h - 0.35), (x, -0.19, a.h - 0.35), 0.014)
    ts = np.linspace(-1, 1, round(w / (0.05 if tennis else 0.1)) + 1)

    def bottom(t):
        return 0.035 if tennis else top(t) - 1

    mesh(d, [[(t * w / 2, 0, z) for z in np.linspace(bottom(t), top(t), 20 if tennis else 11)] for t in ts], "cloth#272827")
    d.grid(CORD, [[(t * w / 2, -0.004, top(t) + z) for z in (-0.055, 0)] for t in ts], 0.009)
    if tennis:
        d.stand(CORD, (0.049, 0.016, 0.915))


def basket(d, a):
    bent = a["style"] == "swept"
    for x in [-0.51, 0.51] if a["style"] == "pair" else [0]:
        flange(d, x, 0.65, 0.36)
        d.tube("paint", [(x, 0.65, 0.02), (x, 0.65, 2.4 if bent else 3.32), (x, -0.07, 3.32)], 0.076, spline=2 if bent else 0)
        d.stick("zinc", (x, 0.65, 2.27), (x, -0.06, 3.04), 0.035)
    d.box("plastic#dfdfd9", (1.80, 0.058, 1.05), (0, -0.093, 3.425))
    for s in BOTH:
        for w, h, z in [(1.8, 1.05, 3.425), (0.59, 0.45, 3.275)]:
            d.box("paint#2d3136", (w, 0.007, 0.035), (0, -0.124, z + s * (h - 0.035) / 2))
            d.box("paint#2d3136", (0.035, 0.007, h), (s * (w - 0.035) / 2, -0.124, z))
        d.bolt("steel", (s * 0.5, -0.129, 3.33), 0.013, "-y")
    red = "paint#e04b1a"
    d.box(red, (0.17, 0.16, 0.048), (0, -0.2, 3.012))
    d.turned(
        red,
        [(0.235 + 0.010 * cos(t), 0.010 * sin(t)) for t in np.arange(10) * tau / 10],
        (0, -0.51, 3.04),
        closed=True,
        n=d.n(54, 24, 9),
    )
    for i in range(d.n(12, 12, 6)):
        for s in BOTH:
            if d.far and s < 0:
                continue
            pts = []
            for j in range(7):
                t = (i + s * j * 0.5) * tau / d.n(12, 12, 6)
                r = 0.232 - 0.116 * sin(j * 0.36)
                pts.append((r * cos(t), r * sin(t) - 0.51, 3.04 - j * 0.067))
            d.tube(CORD, pts, 0.003, n=5)


def light(d, a):
    flange(d, 0, 0, 0.44)
    d.stick("zinc", (0, 0, 0.02), (0, 0, 8.06), 0.136, 0.069)
    d.box("steel", (0.164, 0.026, 0.41), (0, -0.126, 0.91))
    for z in (0.75, 1.06):
        d.bolt("zinc", (0, -0.139, z), 0.011, "-y")
    n = {"bank": 4, "pair": 2, "single": 1}[a["style"]]
    d.box("zinc", (0.55 * n, 0.09, 0.08), (0, 0, 8))
    for j in range(n):
        x = (j - (n - 1) / 2) * 0.55
        for s in BOTH:
            d.stand("zinc", (0.024, 0.068, 0.28), (x + s * 0.24, 0, 8))
            d.stick("steel", (x + s * 0.17, 0, 8.27), (x + s * 0.266, 0, 8.27), 0.026)
        with d.at((x, 0, 8.27), rx=32):
            d.soft("paint#42474b", (0.45, 0.19, 0.38), r=0.037)
            d.box("glass", (0.407, 0.014, 0.33), (0, -0.122, 0))
            if not d.far:
                for k in range(3):
                    d.box("plastic#efe8c3", (0.38, 0.022, 0.087), (0, -0.102, (k - 1) * 0.103))
                for k in range(9):
                    d.box("alu", (0.012, 0.065, 0.31), ((k - 4) * 0.045, 0.108, 0))
                d.tube("rubber", [(0, 0.11, 0), (0.07, 0.17, -0.16), (0.12, 0, -0.27)], 0.009, spline=3)


def seating(d, n, y, z):
    if d.far:
        d.box("plastic", (n * 0.45, 0.45, 0.12), (0, y, z + 0.415))
        d.box("plastic", (n * 0.45, 0.08, 0.42), (0, y + 0.19, z + 0.62))
        return
    for i in range(n):
        x = (i - (n - 1) / 2) * 0.45
        d.bent(
            "plastic",
            0.416,
            [(-0.22, 0.39), (-0.21, 0.45), (-0.15, 0.467), (0.13, 0.43), (0.19, 0.48), (0.225, 0.80), (0.256, 0.83)],
            thick=0.032,
            at=(x, y, z),
        )
        for s in BOTH:
            d.bolt("steel", (x + s * 0.14, y, z + 0.455), 0.009)


def shelter(d, a):
    pts = [(0.65, 0), (0.65, 1.55), (0.62, 1.76), (0.47, 1.92), (0.21, 2.02), (-0.64, 2.04)]
    if a["style"] == "flat":
        pts = [(0.65, 0), (0.65, 2.0), (-0.64, 2.04)]
    d.bent("milk", 4.16, pts, thick=0.012)
    for x in np.linspace(-2.06, 2.06, 5):
        d.tube("zinc", [(x, y, z) for y, z in pts], 0.035)
        flange(d, x, 0.65, 0.18)
    for s in BOTH:
        d.plate("glass", [(0.65, 0), (-0.53, 0), (-0.53, 1.72), (-0.10, 1.98), *pts[-2:0:-1]], 0.016, (s * 2.06, 0, 0), "side")
        d.stand("zinc", (0.051, 0.051, 1.74), (s * 2.06, -0.53, 0))
        d.stand("steel", (0.091, 0.39, 0.39), (s * 1.48, 0, 0))
    d.box("steel", (3.8, 0.14, 0.08), (0, 0, 0.38))
    if a["style"] == "bench":
        slats(d, WOOD, 3.8, 0.43, 0.44, 4)
    else:
        seating(d, 8, 0, 0)


def stand(d, a):
    n = {"terrace": 3, "low": 2, "high": 4}[a["style"]]
    for i in range(n):
        y, z = (i - (n - 1) / 2) * 0.90, 0.35 * (i + 1)
        d.stand("concrete#a7a7a3", (5.4, 0.894, z), (0, y, 0))
        for s in BOTH:
            x = s * 2.61
            d.stand("zinc", (0.045, 0.045, 1.05), (x, y, z))
            d.stick("steel", (x, y - 0.45, z + 1.05 - 0.175), (x, y + 0.45, z + 1.05 + 0.175), 0.028)
            d.stand("steel", (0.068, 0.26, 0.4), (s * 1.56, y, z))
        d.box("steel", (4, 0.15, 0.07), (0, y, z + 0.38))
        seating(d, 9, y, z)
        d.box("concrete#939390", (0.56, 0.32, 0.175), (-2.34, y - 0.60, z - 0.2625))
    d.stick("zinc", (-2.61, y, z + 1.05), (2.61, y, z + 1.05), 0.033)


THINGS = (
    land("goal", goal, (7.56, 2, 2.56), "box deep slant", ("white",), on="grass", free=access(4), group="large"),
    land("small_goal", goal, (3.16, 1.34, 2.08), "slant box deep", ("white",), on="grass", free=access(2)),
    land("basket", basket, (1.8, 1.8, 3.95), "post swept pair", on="hard", free=access(2)),
    land("tennis_net", net, (13.4, 0.9, 1.07), "round square mobile", on="hard", free=access(2, True), group="large"),
    land("volleyball_net", net, (10.6, 0.38, 2.55), "match lower practice", on="hard", free=access(2, True)),
    land("floodlight", light, (2.25, 0.84, 8.58), "bank pair single", on="hard", free=access(1)),
    land("dugout", shelter, (4.24, 1.52, 2.08), "curve flat bench", on="hard", free=access(1.3), group="large"),
    land(
        "small_stand",
        stand,
        (5.4, 3.42, 2.31),
        "terrace low high",
        on="hard",
        free=access(1.5),
        group="large",
        fits=lambda q: (
            q
            | {
                "size": (
                    5.4,
                    {"terrace": 3.42, "low": 2.52, "high": 4.32}[q["style"]],
                    {"terrace": 2.31, "low": 1.96, "high": 2.66}[q["style"]],
                )
            }
        ),
    ),
)
