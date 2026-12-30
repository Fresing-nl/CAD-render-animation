"""Street edge protection and ironwork. The drain frame sits on the road surface."""

import math

from ..garden_things.base import disc, oblong
from .fittings import COUNTRIES, DARK, SIDES, WHITE, foot, street


def bollard(d, a):
    style = a["style"]
    foot(d, w=0.196)
    if style in ("oak", "square", "hinged"):
        wood = style == "oak"
        d.stand("wood#907455" if wood else "paint", (0.137, 0.137, 0.88), r=0.007)
        d.box("zinc", (0.146, 0.146, 0.026), (0, 0, 0.891))
        if style == "hinged":
            for s in SIDES:
                d.stand("steel", (0.018, 0.15, 0.167), (0.077 * s, 0, 0))
            d.stick("zinc", (-0.096, 0, 0.115), (0.096, 0, 0.115), 0.027)
        d.box(WHITE, (0.14, 0.14, 0.06), (0, 0, 0.71))
        if wood:
            d.box("paint#ce3126", (0.09, 0.009, 0.045), (0, -0.071, 0.71))
        return
    r = 0.105 if style == "stone" else 0.069
    prof = [(0, 0), (r + 0.018, 0), (r + 0.018, 0.057), (r, 0.074)]
    if style in ("cast", "ball"):
        prof.extend(
            [(0.091, 0.165), (0.089, 0.243), (0.099, 0.256), (0.068, 0.281), (0.056, 0.673), (0.081, 0.69), (0.081, 0.711), (0.059, 0.72)]
        )
    elif style == "flex":
        for i in range(5):
            prof.extend([(0.07, 0.105 + i * 0.037), (0.08, 0.121 + i * 0.037)])
    prof.extend([(r, 0.784), (r + 0.006, 0.802)])
    if style == "ball":
        d.ball("paint", 0.091, (0, 0, 0.814))
    else:
        prof.extend([(r, 0.883), (r - 0.018, 0.90)])
    prof.append((0, prof[-1][1]))
    d.turned("stone" if style == "stone" else "paint", prof)
    if style != "stone":
        for z in [0.50, 0.64, 0.76] if style == "flex" else [0.755]:
            d.stick(WHITE, (0, 0, z - 0.03), (0, 0, z + 0.03), r + 0.004, n=d.n(48, 20, 7))
    if style == "socket":
        d.turned("zinc", [(0.102, 0.015), (0.102, 0.115), (0.07, 0.121), (0.07, 0.015)], closed=True)
        d.bolt("steel", (0, -0.102, 0.087), 0.018, out="-y")


def rail(d, a):
    for x in (-1.38, 0, 1.38):
        foot(d, x, 0.069, 0.17)
        d.stand("zinc", (0.102, 0.078, 0.742), (x, 0.069, 0))
        crash = a["style"] == "crash"
        for z in (0.481, 0.697) if crash else (0.224, 0.736):
            front = -0.121 if crash else -0.05
            d.box("zinc", (0.077, 0.043 - front, 0.051), (x, (0.043 + front) / 2, z))
            d.bolt("steel", (x, front - 0.006 if crash else -0.087, z), 0.016, out="-y")
    if a["style"] == "crash":
        profile = [
            (0, 0.421),
            (-0.035, 0.436),
            (-0.047, 0.481),
            (0.012, 0.566),
            (0.012, 0.608),
            (-0.047, 0.697),
            (-0.038, 0.751),
            (0, 0.766),
        ]
        for s in SIDES:
            d.grid("zinc", [[(x, y - 0.074 + 0.004 * s, z) for y, z in profile] for x in (s * 1.5, -s * 0.067)], thick=0.004)
        for z in (0.48, 0.70):
            d.bolt("steel", (0.04, -0.129, z), 0.014, out="-y")
    else:
        for z in (0.224, 0.736):
            d.stick("paint", (-1.5, -0.05, z), (1.5, -0.05, z), 0.037)
        if a["style"] == "pickets":
            for i in range(23):
                d.stand("paint", (0.019, 0.019, 0.505), ((i - 11) * 0.119, -0.05, 0.226))


def ring(d, r, z, bar, n):
    pts = [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z) for i in range(n)]
    d.tube("paint", pts, bar, closed=True, n=d.n(10, 6, 3))


def tree(d, a):
    grate = a.id == "tree_grate"
    square = a["style"] == "square"
    n = 4 if square else 6 if a["style"] == "hex" else d.n(48, 24, 8)
    radius = 0.60 if grate else 0.43
    if square:
        radius *= 2**0.5
    with d.at(rz=45 if square else 0):
        if grate:
            d.turned("paint", [(radius - 0.044, 0), (radius, 0), (radius, 0.029), (radius - 0.044, 0.029)], n=n, closed=True)
            d.turned("paint", [(0.225, 0), (0.253, 0), (0.253, 0.029), (0.225, 0.029)], closed=True)
            for r in (0.335, 0.476):
                ring(d, r, 0.016, 0.011, d.n(48, 24, 8))
            count = d.n(80, 48, 12)
            for j in range(count):
                t = 2 * math.pi * j / count
                reach = radius * math.cos(math.pi / n) / math.cos(t % (2 * math.pi / n) - math.pi / n)
                with d.at(rz=360 * j / count):
                    d.box("paint", (reach - 0.26, 0.021, 0.022), ((reach + 0.23) / 2, 0, 0.016))
                    if j % 4 == 0:
                        d.bolt("steel", (reach - 0.022, 0, 0.029))
            return
        for z in (0.108, 0.79, 1.557):
            ring(d, radius, z, 0.021, n)
        count = n if n <= 6 else 12
        for i in range(count):
            with d.at(rz=360 * i / count):
                if i % max(1, count // 4) == 0:
                    foot(d, radius, 0, 0.091)
                d.stick("paint", (radius, 0, 0.009), (radius, 0, 1.59), 0.014)
                d.ball("paint", 0.019, (radius, 0, 1.589))
                if n <= 6:
                    for part in (0.25, 0.5, 0.75):
                        x = radius * (1 - part + part * math.cos(2 * math.pi / n))
                        y = radius * part * math.sin(2 * math.pi / n)
                        d.stick("paint", (x, y, 0.11), (x, y, 1.55), 0.009)


def iron(d, a):
    w, dep = a.w, a.d
    style = a["style"]
    if a.id == "manhole":
        if style == "square":
            d.plate("paint", oblong(w, w), 0.018, (0, 0, 0.009), holes=[disc(0.298, n=32)])
        else:
            d.turned("paint", [(0.296, 0), (0.325, 0), (0.325, 0.02), (0.296, 0.02)], closed=True)
        d.stick(DARK, (0, 0, 0.002), (0, 0, 0.018), 0.292, n=d.n(64, 32, 12))
        if style == "rings":
            for r in (0.09, 0.13, 0.17, 0.21, 0.25):
                ring(d, r, 0.019, 0.005, d.n(56, 24, 8))
        elif not d.far:
            for i in range(-5, 6):
                for j in range(-5, 6):
                    if i * i + j * j <= 30:
                        d.box(
                            "steel",
                            (0.035, 0.008, 0.005),
                            (i * 0.048, j * 0.048, 0.02),
                            ry=0,
                            rz=45 if (i + j) % 2 else -45,
                            r=0.001 if d.close else 0,
                        )
        for s in SIDES:
            d.box("rubber", (0.026, 0.052, 0.006), (s * 0.261, 0, 0.021))
        return
    d.stand("rubber", (w - 0.054, dep - 0.054, 0.004))
    for s in SIDES:
        d.stand("paint", (w, 0.027, 0.024), (0, s * (dep - 0.027) / 2, 0))
        d.stand("paint", (0.027, dep - 0.054, 0.024), (s * (w - 0.027) / 2, 0, 0))
        d.bolt("steel", (s * (w / 2 - 0.014), 0.066, 0.024))
        if a.id == "gully":
            d.stick("steel", (s * 0.13 - 0.033, dep / 2 - 0.026, 0.023), (s * 0.13 + 0.033, dep / 2 - 0.026, 0.023), 0.012)
    with d.at(rz=90 if style == "cross" else 0):
        if style == "cross":
            w, dep = dep, w
        count = round((w - 0.054) / 0.044)
        for i in range(count):
            d.box("paint", (0.024, dep - 0.043, 0.018), ((i - (count - 1) / 2) * (w - 0.054) / count, 0, 0.015))
        if style == "grid":
            for i in range(5):
                d.box("paint", (w - 0.045, 0.017, 0.018), (0, (i - 2) * (dep - 0.07) / 5, 0.014))


def kerb(d, a):
    country = a["country"]
    look = {
        "BE": "stone#75808a",
        "PT": "stone#beaf8e",
        "NL": "concrete",
        "GB": "concrete",
        "PL": "concrete",
        "US": "concrete",
        "AU": "concrete",
        "JP": "concrete",
        "default": "concrete",
    }.get(country, "stone")
    low = {"flush": 0.011, "lip": 0.038, "ramp": 0.024}[a["style"]]
    for i in range(4):
        left = 0.15 if i == 0 else low
        right = 0.15 if i == 3 else low
        profile = [(-0.298, 0), (0.298, 0), (0.298, right), (-0.298, left)]
        d.plate(look, profile, 0.15, (i * 0.6 - 0.9, 0, 0), "front", bevel=0.004)
        if country in ("AU", "US"):
            d.grid(
                look,
                [
                    [(x, -0.074 - 0.09 * t, h * (1 - 0.83 * t * t)) for t in (0, 0.25, 0.5, 0.75, 1)]
                    for x, h in ((i * 0.6 - 1.198, left), (i * 0.6 - 0.602, right))
                ],
                thick=0.003,
            )
        if country == "JP":
            d.box(look, (0.598, 0.115, 0.012), (i * 0.6 - 0.9, -0.13, 0.006))


THINGS = (
    street("bollard", bollard, (0.25, 0.25, 0.9), "cast ball square oak hinged socket flex stone", "anthracite red white"),
    street("guard_rail", rail, (3, 0.34, 0.77), "crash tubes pickets"),
    street("guard", tree, (1.08, 1.08, 1.61), "round square hex"),
    street("tree_grate", tree, (1.21, 1.21, 0.03), "square round hex"),
    street("drain", iron, (0.5, 0.3, 0.025), "bars cross grid", group="small"),
    street("gully", iron, (0.5, 0.5, 0.035), "grid bars cross", group="small"),
    street("manhole", iron, (0.65, 0.65, 0.025), "diamond rings square"),
    street("lowered_kerb", kerb, (2.4, 0.375, 0.15), "ramp lip flush", clearance=1.2, choices={"country": tuple(COUNTRIES)}, group="small"),
)
