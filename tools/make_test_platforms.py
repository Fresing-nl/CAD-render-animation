"""Write the test model of platforms on cylinders as a STEP assembly (task 0857e; generic, invented – no real machine).

    python tools/make_test_platforms.py a out.step   TEST.PLATFORMS (tests/data/test_platforms_a.step, copy in
                                                     fresing_render/data/)
    python tools/make_test_platforms.py b out.step   the next revision (tests/data/test_platforms_b.step): the balls under
                                                     the gangway's platform 40 mm further out, its rods drawn to them
    python tools/make_test_platforms.py numbers      prints NUMBERS (where the balls are)

A plain box of a boat with two platforms on her deck: a gangway on six cylinders, and a table on three (one telescopic).
Every cylinder has a ball at both ends.

mm, Z up, the bow at +X. Every part is one solid.

  BOAT.ASM       HULL, HOUSE   a simple hull (deck at z 1600) and a block of a deckhouse
                 GANGWAY.BASE  a ring on the deck with six cups for balls Ø280 (radius 2300, z 2020)
                 TABLE.BASE    a plate with three cups for balls Ø200 (radius 1300, z 1900)
  PLATFORM.ASM   PLATFORM      a disc with six cups under it (radius 1650, z 4720)
                 GANGWAY.ASM   GANGWAY: a walkway with rails out over the side (+Y)
  LEG.1 … LEG.6  .BARREL .ROD  the six cylinders; LEG.2 has a .HOSE FITTING on its barrel
  TABLE.ASM      TABLE         a disc with three cups under it (radius 1100, z 3500), a CRATE on it
  TRI.1 … TRI.3  .BARREL .ROD  the three cylinders; TRI.3 has a .STAGE between them
"""

from __future__ import annotations

import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from fresing_render.demo_model import geom as G  # noqa: E402

ROOT = "TEST.PLATFORMS"
RED, GREY, DARK, STEEL, BLUE, ORANGE, YELLOW, WHITE = (
    (0.42, 0.09, 0.07), (0.6, 0.61, 0.62), (0.13, 0.13, 0.14), (0.55, 0.57, 0.6), (0.075, 0.267, 0.486),
    (0.85, 0.36, 0.08), (0.9, 0.66, 0.05), (0.86, 0.87, 0.87))
DECK = 1600.0
SIX, THREE = (6000.0, 0.0), (-1200.0, 0.0)                 # where the two platforms stand on the deck
LOW, HIGH = (2300.0, 2020.0), (1650.0, 4720.0)             # the balls' radius from the middle, and their height
HIGH_B = (1690.0, 4720.0)
AT_LOW, AT_HIGH = (-13, 13, 107, 133, 227, 253), (-47, 47, 73, 167, 193, 287)
LOW3, HIGH3, AT3 = (1300.0, 1900.0), (1100.0, 3500.0), (0, 120, 240)
BALL, BALL3 = 140.0, 100.0


def _ring(mid, rz, deg) -> np.ndarray:
    a = math.radians(deg)
    return np.array((mid[0] + rz[0] * math.cos(a), mid[1] + rz[0] * math.sin(a), rz[1]))


def numbers(rev: str = "a") -> dict:
    high = HIGH_B if rev == "b" else HIGH
    tup = lambda mid, rz, at: [tuple(map(float, _ring(mid, rz, d))) for d in at]                      # noqa: E731
    return {"root": ROOT, "low": tup(SIX, LOW, AT_LOW), "high": tup(SIX, high, AT_HIGH),
            "low3": tup(THREE, LOW3, AT3), "high3": tup(THREE, HIGH3, AT3), "ball": BALL, "ball3": BALL3,
            "tip": (SIX[0], 8000.0, 5100.0)}


NUMBERS = numbers()


def _ball(r, p, d):
    """A ball at ``p`` whose pole points along ``d``: a cut round the pole never crosses the ball's seam."""
    return G.xform(G.sphere(r), G.on_axis(p, d))


def cylinder(name: str, a, b, rb: float, r: float, stage: bool = False, fitting: bool = False) -> G.Asm:
    """A cylinder from ball to ball, drawn about half way out: a barrel with a bottom and a gland, a rod with a piston."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = float(np.linalg.norm(b - a))
    d = (b - a) / L
    at = lambda t: a + d * t                                                                       # noqa: E731
    asm = G.Asm(name)
    s0, end = 1.45 * rb, 0.66 * L                          # the barrel from its bottom's outside to its gland
    barrel = G.fuse(_ball(rb, a, d), G.rod(a, at(s0 + 5.0), 0.55 * rb), G.rod(at(s0), at(end), r))
    neck = G.rod(at(L - 1.4 * rb), b, 0.55 * rb)
    if stage:
        barrel = G.cut(barrel, G.rod(at(s0 + 40.0), at(end + 1.0), 0.86 * r))
        s1, e1 = s0 + 0.18 * L, end + 0.1 * L
        asm.add(G.Part(name + ".STAGE", G.cut(G.rod(at(s1), at(e1), 0.84 * r), G.rod(at(s1 - 1.0), at(e1 + 1.0), 0.68 * r)),
                       STEEL))
        rod = G.fuse(G.rod(at(s1 + 0.2 * L), at(L - 1.35 * rb), 0.66 * r), neck, _ball(rb, b, -d))
    else:
        barrel = G.cut(barrel, G.rod(at(s0 + 40.0), at(end - 60.0), 0.82 * r), G.rod(at(end - 61.0), at(end + 1.0), 0.57 * r))
        x = s0 + 40.0 + 0.5 * (end - s0 - 100.0) - 30.0    # the piston half way
        rod = G.fuse(G.rod(at(x), at(x + 60.0), 0.81 * r), G.rod(at(x + 59.0), at(L - 1.35 * rb), 0.56 * r), neck,
                     _ball(rb, b, -d))
    asm.add(G.Part(name + ".BARREL", barrel, ORANGE))
    asm.add(G.Part(name + ".ROD", rod, WHITE))
    if fitting:
        side = np.cross(d, (0.0, 0.0, 1.0))
        side /= np.linalg.norm(side)
        asm.add(G.Part(name + ".HOSE FITTING", G.rod(at(s0 + 90.0) + side * r * 0.99, at(s0 + 90.0) + side * (r + 70.0), 30.0),
                       STEEL))
    return asm


def model(rev: str = "a") -> G.Asm:
    n = numbers(rev)
    root = G.Asm(ROOT)
    boat = G.Asm("BOAT.ASM")
    prof = [(-9000, -3600), (6500, -3600), (9500, -2000), (11000, 0), (9500, 2000), (6500, 3600), (-9000, 3600)]
    boat.add(G.Part("HULL", G.polygon_prism(prof, 3600.0, G.T(0, 0, DECK - 3600.0)), RED))
    boat.add(G.Part("HOUSE", G.fuse(G.box(-8000, -2600, DECK, 4200, 5200, 2500), G.box(-7400, -2100, DECK + 2500, 2800, 4200, 2200)),
                    GREY))
    (x6, y6), (x3, y3) = SIX, THREE
    ring = G.fuse(G.tube(LOW[0] + 380, LOW[0] - 380, 200, (x6, y6, DECK)), *[G.cyl(210, 320, (p[0], p[1], DECK + 100))
                                                                          for p in n["low"]])
    boat.add(G.Part("GANGWAY.BASE", G.cut(ring, *[G.sphere(BALL, p) for p in n["low"]]), DARK))
    plate = G.fuse(G.cyl(LOW3[0] + 300, 120, (x3, y3, DECK)), *[G.cyl(160, 200, (p[0], p[1], DECK + 100)) for p in n["low3"]])
    boat.add(G.Part("TABLE.BASE", G.cut(plate, *[G.sphere(BALL3, p) for p in n["low3"]]), DARK))
    root.add(boat)

    top = G.Asm("PLATFORM.ASM")
    zt = HIGH[1]
    disc = G.fuse(G.cyl(HIGH[0] + 330, 160, (x6, y6, zt + 130)), *[G.cyl(210, 170, (p[0], p[1], zt - 10)) for p in n["high"]])
    top.add(G.Part("PLATFORM", G.cut(disc, *[G.sphere(BALL, p) for p in n["high"]]), BLUE))
    way = G.Asm("GANGWAY.ASM")
    zf, y1 = zt + 290.0, 8000.0
    rails = []
    for x in (x6 - 590, x6 + 530):
        rails += [G.box(x, 1050 + k * (y1 - 1160) / 6, zf + 60, 60, 60, 1090) for k in range(7)]
        rails += [G.box(x, 1050, zf + 1100, 60, y1 - 1100, 60), G.box(x, 1050, zf + 600, 60, y1 - 1100, 40)]
    way.add(G.Part("GANGWAY", G.fuse(G.box(x6 - 600, -400, zf, 1200, y1 + 400, 90), *rails), YELLOW))
    top.add(way)
    root.add(top)
    for k in range(6):
        root.add(cylinder(f"LEG.{k + 1}", n["low"][k], n["high"][k], BALL, 130.0, fitting=k == 1))

    table = G.Asm("TABLE.ASM")
    zt = HIGH3[1]
    disc = G.fuse(G.cyl(HIGH3[0] + 300, 110, (x3, y3, zt + 90)), *[G.cyl(150, 110, (p[0], p[1], zt)) for p in n["high3"]])
    table.add(G.Part("TABLE", G.cut(disc, *[G.sphere(BALL3, p) for p in n["high3"]]), BLUE))
    table.add(G.Part("CRATE", G.box(x3 - 500, y3 - 400, zt + 200, 1000, 800, 700), YELLOW))
    root.add(table)
    for k in range(3):
        root.add(cylinder(f"TRI.{k + 1}", n["low3"][k], n["high3"][k], BALL3, 90.0, stage=k == 2))
    return root


def main(argv) -> int:
    if not argv:
        print(__doc__)
        return 2
    if argv[0] == "numbers":
        print(json.dumps(NUMBERS, indent=1))
        return 0
    G.write_step(model(argv[0]), argv[1])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
