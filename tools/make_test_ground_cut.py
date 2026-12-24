"""Write the test model of the look into the ground as a STEP assembly (task 0869b; generic, invented – no maker's equipment).

    python tools/make_test_ground_cut.py out.step                             TEST.CABLE.TRENCHER (test_ground_cut.step)

A plain tracked trencher that lays three cables, drawn at work on z = 0 (the ground). mm, Z up, forward = +X.

  TRENCHER.ASM    TRACK L, TRACK R (they press), CHASSIS, HOUSE, CAB, ROLLERS; it slides along X
    BOOM.ASM      BOOM, CHAIN (the bar with its teeth: it digs, ``FOOT`` deep), CABLE GUIDE behind it; they turn about ``PIN``
    CABLES.ASM    CABLE 1 … 3: from the ground before the machine over the rollers and down through the guide onto the slot's
                  bottom. They ride along: a smooth cable that is pulled through and one that lies still look the same

The numbers the app's set-up needs are written in ``blender/ground_cut_example.py`` too; a test compares them.
"""

from __future__ import annotations

import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from fresing_render.demo_model import geom as G, route as RT  # noqa: E402

YELLOW, DARK, STEEL, GLASS = (0.80, 0.42, 0.04), (0.06, 0.065, 0.07), (0.55, 0.56, 0.58), (0.10, 0.16, 0.20)
CABLES = ((0.75, 0.10, 0.05), (0.80, 0.55, 0.05), (0.08, 0.22, 0.55))
PIN = (-2500.0, 1150.0)              # x, z the boom turns about
TILT = 58.0                          # degrees it points down, to the back
LONG = 3300.0                        # from the pin to the middle of its lower end
HALF = 260.0                         # half its height, the round end's radius
WIDE = 320.0                         # the slot
ROWS, STEP = 11, 300.0            # the chain's cross plates along a side
CABLE = 90.0                         # the cables' thickness
FOOT = PIN[1] - LONG * math.sin(math.radians(TILT)) - HALF       # z of the slot's bottom (-1909 mm)


def side(points, y0: float, y1: float):
    """An outline seen from the side (x, z), from y0 to y1."""
    return G.polygon_prism(points, y1 - y0, G.Frame((0.0, y1, 0.0), (1.0, 0.0, 0.0), (0.0, -1.0, 0.0)))


def along(d: float, h: float) -> tuple:
    """A place on the boom: ``d`` from the pin towards its end, ``h`` to its cutting (front) side."""
    a = math.radians(TILT)
    return PIN[0] - d * math.cos(a) + h * math.sin(a), PIN[1] - d * math.sin(a) - h * math.cos(a)


def boom() -> G.Asm:
    a = G.Asm("BOOM.ASM")
    r = HALF - 90.0
    bar = side([along(0, -r), along(LONG, -r), along(LONG, r), along(0, r)], -90.0, 90.0)
    ends = [G.cyl(r, 180.0, (along(d, 0)[0], -90.0, along(d, 0)[1]), (0.0, 1.0, 0.0)) for d in (0.0, LONG)]
    a.add(G.Part("BOOM", G.fuse(bar, *ends), YELLOW))
    ro, ri = HALF - 45.0, HALF - 88.0
    band = [side([along(0, s * ri), along(LONG, s * ri), along(LONG, s * ro), along(0, s * ro)], -120.0, 120.0) for s in (1, -1)]
    rings = []
    for d, sign in ((0.0, -1.0), (LONG, 1.0)):
        x, z = along(d, 0)
        ring = G.cut(G.cyl(ro, 240.0, (x, -120.0, z), (0.0, 1.0, 0.0)), G.cyl(ri, 400.0, (x, -200.0, z), (0.0, 1.0, 0.0)))
        far = along(d - sign * 1000.0, 0)
        n = along(d, 1000.0)
        half = [(x + s * (n[0] - x), z + s * (n[1] - z)) for s in (1, -1)]
        back = [(q[0] + far[0] - x, q[1] + far[1] - z) for q in half[::-1]]
        rings.append(G.cut(ring, side([*half, *back], -300.0, 300.0)))
    teeth = []

    def tooth(d, h, dd, dh, y):
        """A pick on the chain at (d, h), pointing (dd, dh)."""
        td, th = -dh, dd
        q = [along(d + 45 * td - 12 * dd, h + 45 * th - 12 * dh), along(d - 45 * td - 12 * dd, h - 45 * th - 12 * dh),
             along(d - 30 * td + (HALF - ro) * dd, h - 30 * th + (HALF - ro) * dh)]
        return side(q, y - 40.0, y + 40.0)
    for k in range(ROWS):
        d = 120.0 + k * STEP
        teeth.append(tooth(d, ro, 0.0, 1.0, (-WIDE / 2 + 40.0, 0.0, WIDE / 2 - 40.0)[k % 3]))
        teeth.append(tooth(d, -ro, 0.0, -1.0, (WIDE / 2 - 40.0, -WIDE / 2 + 40.0, 0.0)[k % 3]))
    for k in range(1, 5):
        t = math.radians(90.0 - 36.0 * k)
        teeth.append(tooth(LONG + ro * math.cos(t), ro * math.sin(t), math.cos(t), math.sin(t), (0.0, WIDE / 2 - 40, -WIDE / 2 + 40)[k % 3]))
    # (cross plates carry the outer picks)
    plates = [side([along(d - 45, s * (ro - 12)), along(d + 45, s * (ro - 12)), along(d + 45, s * (ro + 8)), along(d - 45, s * (ro + 8))],
                   -WIDE / 2, WIDE / 2) for d in [120.0 + k * STEP for k in range(ROWS)] for s in (1, -1)]
    a.add(G.Part("CHAIN", G.fuse(*band, *rings, *plates, *teeth), STEEL))
    a.add(G.Part("CABLE GUIDE", guide(), DARK))
    return a


def route() -> list:
    """The cables' middle line from the front to the back, in the machine's middle plane (x, z)."""
    z = FOOT + CABLE / 2 + 4.0
    x, top = guide_line()[0]
    pts = [(16000.0, CABLE / 2), (6600.0, CABLE / 2), (4300.0, 1500.0), (2700.0, 2330.0), (900.0, 2560.0), (-1500.0, 2560.0),
           (-2900.0, 2250.0), (x, top + 250.0), *guide_line(), (guide_line()[-1][0] - 700.0, z), (-30000.0, z)]
    return pts


def guide_line() -> list:
    """The middle of the guide: behind the boom, from over the ground down to the slot's bottom."""
    z = FOOT + CABLE / 2 + 4.0
    a, b = along(250.0, -HALF - 230.0), along(LONG - 520.0, -HALF - 230.0)
    return [a, b, (b[0] - 420.0, z + 330.0), (b[0] - 1000.0, z + 60.0)]


def rounded(points, n: int = 9) -> list:
    """The same line with its corners rounded (each corner a small curve)."""
    out = [points[0]]
    for p, q, r in zip(points, points[1:], points[2:]):
        a = min(0.42 * math.dist(p, q), 1500.0)
        b = min(0.42 * math.dist(q, r), 1500.0)
        c = min(a, b)
        s = [q[i] + (p[i] - q[i]) * c / math.dist(p, q) for i in (0, 1)]
        e = [q[i] + (r[i] - q[i]) * c / math.dist(q, r) for i in (0, 1)]
        for k in range(n + 1):
            t = k / n
            out.append(tuple((1 - t) ** 2 * s[i] + 2 * t * (1 - t) * q[i] + t * t * e[i] for i in (0, 1)))
    return [*out, points[-1]]


def guide():
    """A box open at both ends round the cables: its two side plates, its back and its shoe."""
    line = rounded([(x, z) for x, z in guide_line()], 6)
    h = 175.0

    def off(k, d):
        p, q = line[max(k - 1, 0)], line[min(k + 1, len(line) - 1)]
        n = math.dist(p, q)
        return line[k][0] - d * (q[1] - p[1]) / n, line[k][1] + d * (q[0] - p[0]) / n
    up, low = [off(k, h) for k in range(len(line))], [off(k, -h) for k in range(len(line))]
    low = [(x, max(z, FOOT + 6.0)) for x, z in low]
    plates = [side([*up, *low[::-1]], y, y + 14.0) for y in (-WIDE / 2 + 4.0,)]
    thick = [off(k, h - 16.0) for k in range(len(line))]
    lids = [side([*up, *thick[::-1]], -WIDE / 2 + 4.0, WIDE / 2 - 4.0)]
    arms = [side([along(d - 60, -HALF + 120), along(d + 60, -HALF + 120), along(d + 60, -HALF - 90), along(d - 60, -HALF - 90)],
                 -WIDE / 2 + 4.0, -WIDE / 2 + 18.0) for d in (700.0, 1900.0)]
    return G.fuse(*plates, *lids, *arms)


def cables() -> G.Asm:
    a = G.Asm("CABLES.ASM")
    for k, colour in enumerate(CABLES):
        a.add(G.Part(f"CABLE {k + 1}", G.route_solid(with_arcs((k - 1) * (CABLE + 6.0)), CABLE / 2), colour))
    return a


def with_arcs(y: float):
    """``route`` with an arc in every corner."""
    pts = [np.array((x, y, z)) for x, z in route()]
    r, at = RT.Route("cable", CABLE), pts[0]
    for p, q, n in zip(pts, pts[1:], pts[2:]):
        d, e = (q - p) / math.dist(p, q), (n - q) / math.dist(q, n)
        turn = math.acos(min(max(float(d @ e), -1.0), 1.0))
        if turn < 1e-6:
            continue
        c = min(0.45 * math.dist(p, q), 0.45 * math.dist(q, n), 1500.0)
        radius = c / math.tan(turn / 2)
        r.add(RT.Line(at, q - c * d))
        middle = q + (e - d) / np.linalg.norm(e - d) * (radius / math.cos(turn / 2))
        r.add(RT.Arc(middle, np.cross(d, e), q - c * d, turn))
        at = q + c * e
    r.add(RT.Line(at, pts[-1]))
    return r


def machine() -> G.Asm:
    a = G.Asm("TRENCHER.ASM")
    r = 480.0
    for s, n in ((1, "L"), (-1, "R")):
        y = s * 1350.0
        x0, x1 = -1700.0, 2500.0
        body = [G.box(x0, y - 300.0, 0.0, x1 - x0, 600.0, 2 * r)]
        body += [G.cyl(r, 600.0, (x, y - 300.0, r), (0.0, 1.0, 0.0)) for x in (x0, x1)]
        hollow = [G.box(x0, y + s * 230.0 - 80.0, 130.0, x1 - x0, 160.0, 2 * r - 260.0)]
        hollow += [G.cyl(r - 130.0, 160.0, (x, y + s * 230.0 - 80.0, r), (0.0, 1.0, 0.0)) for x in (x0, x1)]
        wheels = [G.cyl(270.0, 110.0, (x, y + s * 200.0 - 55.0, r), (0.0, 1.0, 0.0)) for x in (x0, x1)]
        wheels += [G.cyl(150.0, 110.0, (x0 + (k + 1) * (x1 - x0) / 6, y + s * 200.0 - 55.0, 285.0), (0.0, 1.0, 0.0)) for k in range(5)]
        pads = []
        for k in range(24):
            x = x0 + (k + 0.5) * (x1 - x0) / 24
            pads += [G.box(x - 25.0, y - 310.0, 2 * r - 10.0, 50.0, 620.0, 40.0)]
        a.add(G.Part(f"TRACK {n}", G.fuse(G.cut(G.fuse(*body), *hollow), *wheels, *pads), DARK))
    beams = [G.box(-2100.0, -1000.0, 560.0, 4900.0, 2000.0, 520.0)]
    beams += [side([(PIN[0] - 190.0, PIN[1] - 190.0), (PIN[0] + 700.0, 600.0), (PIN[0] + 700.0, 1600.0), (PIN[0] - 100.0, 1500.0)],
                   y, y + 90.0) for y in (-330.0, 240.0)]
    pin = G.cyl(80.0, 760.0, (PIN[0], -380.0, PIN[1]), (0.0, 1.0, 0.0))
    a.add(G.Part("CHASSIS", G.fuse(G.cut(G.fuse(*beams), G.box(-2700.0, -240.0, 0.0, 1400.0, 480.0, 3000.0)), pin), STEEL))
    houses = [side([(-1350.0, 1080.0), (1250.0, 1080.0), (1250.0, 2020.0), (1100.0, 2140.0), (-1350.0, 2140.0)], y, y + 730.0)
              for y in (-1290.0,)]
    grill = [G.box(-1200.0 + 130.0 * k, -1310.0, 1450.0, 60.0, 40.0, 450.0) for k in range(9)]
    a.add(G.Part("HOUSE", G.cut(G.fuse(*houses), *grill), YELLOW))
    a.add(G.Part("HOUSE 2", side([(-1350.0, 1080.0), (450.0, 1080.0), (450.0, 1900.0), (-1350.0, 1900.0)], 560.0, 1290.0), YELLOW))
    cab = side([(620.0, 1080.0), (2150.0, 1080.0), (2350.0, 1700.0), (2050.0, 2750.0), (620.0, 2750.0)], 480.0, 1330.0)
    a.add(G.Part("CAB", cab, GLASS))
    a.add(G.Part("CAB ROOF", G.box(520.0, 430.0, 2750.0, 1650.0, 950.0, 90.0), YELLOW))
    posts = []
    for x, z in ((900.0, 2560.0), (-1500.0, 2560.0), (2700.0, 2330.0)):
        zc = z - CABLE / 2 - 125.0
        posts += [G.cyl(120.0, 460.0, (x, -230.0, zc), (0.0, 1.0, 0.0))]
        posts += [G.cyl(175.0, 24.0, (x, y, zc), (0.0, 1.0, 0.0)) for y in (-254.0, 230.0)]
        posts += [G.box(x - 45.0, y, 1080.0, 90.0, 40.0, zc - 1020.0) for y in (-294.0, 254.0)]
    posts += [G.box(-1545.0, y, 1080.0, 4290.0, 40.0, 50.0) for y in (-294.0, 254.0)]
    a.add(G.Part("ROLLERS", G.fuse(*posts), DARK))
    a.add(boom())
    a.add(cables())
    return a


def model() -> G.Asm:
    root = G.Asm("TEST.CABLE.TRENCHER")
    root.add(machine())
    return root


def write(path: str) -> None:
    G.write_step(model(), path)


if __name__ == "__main__":
    write(sys.argv[1])
