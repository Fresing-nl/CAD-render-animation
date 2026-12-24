"""Write the test model for cables laid into the ground as a STEP assembly (task 0870b; generic, invented).

    python tools/make_test_ground_cables.py out.step     TEST.GROUND CABLES   (tests/data/test_ground_cables.step, a copy in
                                                         fresing_render/data/)

A plain wheeled carrier of no kind in particular that lays five cables of three thicknesses. Millimetres, Z up, it drives along
+X, the ground at z 0.

  CARRIER.ASM   CHASSIS, CABIN, POWER UNIT, 4 x ROAD WHEEL, SHAFT (across, at SHAFT_X / SHAFT_Z)
  OVERHEAD.ASM  per cable (y = LANES): two CABLE WHEELs (the outer ones, round all the way: they turn) and three CABLE
                QUADRANTs, each with a groove for its cable
  GUIDE.ASM     CABLE GUIDE (a bent hollow box: top at TOP, foot at FOOT), SHARE (the blade before it) – as drawn it stands
                raised, its foot just over the ground; it goes down on a slide along Z

``NUMBERS`` holds the sizes in metres for the tests."""

import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fresing_render.demo_model import geom as G  # noqa: E402

ROOT = "TEST.GROUND CABLES"
ORANGE, GREY, DARK = (0.80, 0.33, 0.06), (0.32, 0.34, 0.36), (0.08, 0.08, 0.09)
STEEL, GLASS, LIGHT = (0.52, 0.54, 0.57), (0.16, 0.24, 0.30), (0.70, 0.71, 0.72)

THICK = (100.0, 120.0, 60.0, 120.0, 100.0)                  # the cables, from the left (+Y) to the right
LANES = (1040.0, 520.0, 0.0, -520.0, -1040.0)
SHAFT_X, SHAFT_Z, SEAT = 3600.0, 2700.0, 2000.0             # the groove's bottom
RIM_W = 260.0
TOP, FOOT = (-1200.0, 2500.0), (-4300.0, 60.0)              # (x, z) of the guide's middle line
BEND = 2400.0                                               # its radius at the foot
WIDE, HIGH, WALL = 800.0, 300.0, 15.0                       # the guide inside, its plates

NUMBERS = {"thick": tuple(t / 1e3 for t in THICK), "lanes": tuple(y / 1e3 for y in LANES),
           "shaft": (SHAFT_X / 1e3, SHAFT_Z / 1e3), "seat": SEAT / 1e3, "top": tuple(v / 1e3 for v in TOP),
           "foot": tuple(v / 1e3 for v in FOOT), "width": WIDE / 1e3, "high": HIGH / 1e3}


def rim(thick: float) -> list:
    """(r, z) of a rim with a groove for a cable: a flat bottom a little wider than the cable, sloping sides."""
    w, d, h = 0.5 * thick + 6.0, 0.55 * thick, 0.5 * RIM_W
    return [(SEAT - 90.0, -h), (SEAT + d, -h), (SEAT + d, -w - 0.4 * d), (SEAT, -w), (SEAT, w), (SEAT + d, w + 0.4 * d),
            (SEAT + d, h), (SEAT - 90.0, h)]


def across(y: float):
    """Local z along +Y through the shaft, local x backwards-up … a wheel's own axes: x = -X, y = Z."""
    return G.Frame((SHAFT_X, y, SHAFT_Z), (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0))


def cable_wheel(thick: float):
    spokes = [G.beam((120.0 * math.cos(a), 120.0 * math.sin(a), 0.0), ((SEAT - 60.0) * math.cos(a), (SEAT - 60.0) * math.sin(a), 0.0),
                     90.0, 90.0) for a in np.arange(8) * math.pi / 4.0]
    return G.cut(G.fuse(G.revolve(rim(thick)), G.cyl(170.0, 220.0, (0.0, 0.0, -110.0)), *spokes),
                 G.cyl(90.5, 400.0, (0.0, 0.0, -200.0)))


FROM, OVER = -40.0, 165.0                                   # degrees the quadrant reaches: under the front … past the top


def quadrant(thick: float):
    """An arc of the same rim from below its front to behind its top, on three struts to a hub."""
    # local x = -X: the front is at 180°, the top at 90°
    a0 = 180.0 - FROM
    arc = G.xform(G.revolve(rim(thick), angle=OVER + -FROM), G.Rot((0.0, 0.0, 1.0), a0 - (OVER - FROM)))
    struts = [G.beam((130.0 * math.cos(a), 130.0 * math.sin(a), 0.0), ((SEAT - 60.0) * math.cos(a), (SEAT - 60.0) * math.sin(a), 0.0),
                     120.0, 90.0) for a in np.radians((a0 - 8.0, a0 - 0.5 * (OVER - FROM), a0 - (OVER - FROM) + 8.0))]
    return G.cut(G.fuse(arc, G.cyl(170.0, 220.0, (0.0, 0.0, -110.0)), *struts), G.cyl(90.5, 400.0, (0.0, 0.0, -200.0)))


def guide_line() -> tuple:
    """(centre of the foot's arc, the angle it turns, its end point): the middle line = straight down from TOP, then an arc of
    BEND that comes out level at FOOT."""
    x, z = TOP[0] - FOOT[0], TOP[1] - FOOT[1] - BEND
    run = math.sqrt(x * x + z * z - BEND * BEND)
    a = math.atan2(z, x) + math.atan2(BEND, run)
    return np.array([FOOT[0], FOOT[1] + BEND]), a, np.array([FOOT[0] + BEND * math.sin(a), FOOT[1] + BEND * (1 - math.cos(a))])


def bent_box(low: float, high: float, wide: float, past: float = 0.0):
    """The guide's middle line made ``wide`` across, from ``low`` under to ``high`` over it."""
    c, a, end = guide_line()
    d = np.array([math.cos(a), math.sin(a)])                # along the line, up to the top
    n = np.array([-math.sin(a), math.cos(a)])               # square to it, over the line
    top = np.array(TOP) + past * d

    def on(r, t):
        return c[0] + r * math.sin(t), c[1] - r * math.cos(t)
    p = [tuple(np.array([FOOT[0] - past, FOOT[1] - low])), on(BEND + low, 0.0), ("arc", on(BEND + low, 0.5 * a), on(BEND + low, a)),
         tuple(top - low * n), tuple(top + high * n), on(BEND - high, a), ("arc", on(BEND - high, 0.5 * a), on(BEND - high, 0.0)),
         tuple(np.array([FOOT[0] - past, FOOT[1] + high]))]
    if past < 1e-6:
        del p[1], p[-1]
    # the profile lies in X, Z; extruded along Y
    return G.prism(p, wide, G.Frame((0.0, 0.5 * wide, 0.0), (1.0, 0.0, 0.0), (0.0, -1.0, 0.0)))


def guide():
    return G.cut(bent_box(WALL, HIGH + WALL, WIDE + 2 * WALL), bent_box(0.0, HIGH, WIDE, 40.0))


def share():
    """A blade before the guide's foot, as wide as the guide."""
    _c, _a, end = guide_line()
    pts = [(FOOT[0] + 700.0, FOOT[1] - 15.0), (end[0] + 900.0, FOOT[1] - 15.0), (end[0] + 620.0, end[1] + 500.0),
           (end[0] + 420.0, end[1] + 500.0)]
    c, _a, _e = guide_line()
    blade = G.polygon_prism(pts, WIDE, G.Frame((0.0, 0.5 * WIDE, 0.0), (1.0, 0.0, 0.0), (0.0, -1.0, 0.0)))
    return G.cut(blade, bent_box(WALL + 25.0, HIGH + WALL, WIDE + 100.0, 40.0),
                 G.cyl(BEND + WALL + 25.0, WIDE + 200.0, (c[0], -0.5 * WIDE - 100.0, c[1]), (0.0, 1.0, 0.0)))


def model() -> G.Asm:
    root = G.Asm(ROOT)
    car = G.Asm("CARRIER.ASM")
    y = 1560.0
    bars = [G.box_c((1700.0, s * y, 1150.0), (8600.0, 260.0, 340.0)) for s in (1, -1)]
    cross = [G.box_c((x, 0.0, 1120.0), (260.0, 2 * y, 240.0)) for x in (-500.0, 1000.0)]
    posts = [G.box_c((SHAFT_X, s * y, 0.5 * (1200.0 + SHAFT_Z + 170.0)), (420.0, 200.0, SHAFT_Z + 170.0 - 1200.0)) for s in (1, -1)]
    stubs = [G.rod((x, s * y, 760.0), (x, s * 2360.0, 760.0), 110.0) for x in (-1300.0, 5000.0) for s in (1, -1)]
    legs = [G.box_c((x, s * y, 880.0), (360.0, 240.0, 420.0)) for x in (-1300.0, 5000.0) for s in (1, -1)]
    masts = [G.box_c((-650.0, s * 700.0, 1900.0), (200.0, 160.0, 1500.0)) for s in (1, -1)]
    bore = G.rod((SHAFT_X, -2000.0, SHAFT_Z), (SHAFT_X, 2000.0, SHAFT_Z), 91.0)
    car.add(G.Part("CHASSIS", G.cut(G.fuse(*bars, *cross, *posts, *stubs, *legs, *masts), bore), ORANGE))
    cab = G.fuse(G.box(4300.0, 1760.0, 1560.0, 1500.0, 1100.0, 1600.0), G.box(3950.0, 1695.0, 1250.0, 260.0, 305.0, 330.0),
                 G.box(3950.0, 1700.0, 1560.0, 400.0, 300.0, 90.0))
    pane = [G.box(4250.0, 1860.0, 2200.0, 1600.0, 900.0, 750.0), G.box(4450.0, 1700.0, 2200.0, 1200.0, 1220.0, 750.0)]
    car.add(G.Part("CABIN", G.cut(cab, *pane), LIGHT))
    car.add(G.Part("CABIN GLASS", G.common(G.box(4320.0, 1780.0, 2201.0, 1460.0, 1060.0, 748.0), G.fuse(*pane)), GLASS))
    car.add(G.Part("POWER UNIT", G.fuse(G.box(-2400.0, 1760.0, 1560.0, 2300.0, 900.0, 900.0), G.box(-300.0, 1695.0, 1250.0, 500.0, 405.0, 330.0),
                                        G.box(-300.0, 1700.0, 1560.0, 500.0, 300.0, 200.0),
                                        G.cyl(70.0, 700.0, (-600.0, 2300.0, 2400.0))), GREY))
    tyre = G.revolve([(300.0, -230.0), (690.0, -230.0), (760.0, -170.0), (760.0, 170.0), (690.0, 230.0), (300.0, 230.0)])
    wheel = G.cut(G.fuse(tyre, G.cyl(310.0, 300.0, (0.0, 0.0, -150.0))), G.cyl(111.0, 900.0, (0.0, 0.0, -450.0)))
    for x in (-1300.0, 5000.0):
        for s in (1, -1):
            car.add(G.Part("ROAD WHEEL", wheel, DARK), G.Frame((x, s * 2060.0, 760.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)))
    car.add(G.Part("SHAFT", G.rod((SHAFT_X, -y - 140.0, SHAFT_Z), (SHAFT_X, y + 140.0, SHAFT_Z), 90.0), STEEL))
    root.add(car)
    over = G.Asm("OVERHEAD.ASM")
    for k, (t, lane) in enumerate(zip(THICK, LANES)):
        turns = k in (0, len(THICK) - 1)
        over.add(G.Part("CABLE WHEEL" if turns else f"CABLE QUADRANT {int(t)}", cable_wheel(t) if turns else quadrant(t), STEEL),
                 across(lane))
    root.add(over)
    down = G.Asm("GUIDE.ASM")
    down.add(G.Part("CABLE GUIDE", guide(), ORANGE))
    down.add(G.Part("SHARE", share(), GREY))
    root.add(down)
    return root


def write(path: str, new: bool = False) -> None:
    """``new``: the next revision of the same machine (for the model update's test): bigger wheels and quadrants, a longer guide."""
    global SEAT, TOP
    was = SEAT, TOP
    if new:
        SEAT, TOP = SEAT + 100.0, (TOP[0], TOP[1] + 60.0)
    try:
        G.write_step(model(), path)
    finally:
        SEAT, TOP = was


if __name__ == "__main__":
    write(sys.argv[1], "new" in sys.argv[2:])
