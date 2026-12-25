"""Write the test model of "Sprays water" as a STEP assembly (task 0898c; generic, invented – no real product).

    python tools/make_test_jets.py out.step    TEST.JETS (tests/data/test_jets.step, copy in fresing_render/data/)
    python tools/make_test_jets.py numbers     prints NUMBERS

mm, Z up, z = 0 is the ground, the truck looks along +x. Every part is one solid.

  WATER TRUCK.ASM   at (0, 0, 0): a tank truck on three axles
    CHASSIS, CAB, CAB WINDOWS, TANK, TANK WALKWAY, WHEEL (6 x), LAMP BAR
    MONITOR BASE    a turntable on the tank, turns about z at (-1800, 0)
    MONITOR BARREL  the fork and the barrel, tips about y at (-1800, 0, 3750); the water leaves at its thin end
    SPRAY BAR       a tube 2400 long across the tail, z 430, with twelve small nozzles
  CONTAINER         at (44000, 6000, 0): 6058 x 2438 x 2591, stands across, with ribs
  NOZZLE STAND      at (6000, -9000, 0): a post with a clamp
  HAND NOZZLE       in the clamp, 420 long, looks along +x, tipped 20 degrees up
  PIPE              at (4000, 9000, 0): a pipe 6000 long along x on two feet, with a flange in its middle
"""

from __future__ import annotations

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from fresing_render.demo_model import geom as G  # noqa: E402

RED, WHITE, DARK, GREY, GLASS, BLUE, BRASS = (0.62, 0.04, 0.03), (0.82, 0.83, 0.84), (0.06, 0.06, 0.065), (0.42, 0.43, 0.45), \
    (0.03, 0.04, 0.05), (0.05, 0.16, 0.42), (0.62, 0.47, 0.2)
PIVOT = (-1800.0, 0.0, 3750.0)
BOX_AT, BOX = (44000.0, 6000.0, 0.0), (2438.0, 6058.0, 2591.0)
BAR = (-5150.0, 0.0, 430.0, 2400.0)
NUMBERS = {"pivot": PIVOT, "container_at": BOX_AT, "container": BOX, "bar": BAR, "barrel": 1150.0}


def wheel():
    y = (0, 1, 0)
    return G.fuse(G.cut(G.cyl(500.0, 300.0, (0, -150, 0), y), G.cyl(300.0, 90.0, (0, 70, 0), y), G.cyl(300.0, 90.0, (0, -160, 0), y)),
                  G.cyl(120.0, 260.0, (0, -130, 0), y))


def truck() -> G.Asm:
    a = G.Asm("WATER TRUCK.ASM")
    rails = [G.box(-5000.0, s * 430 - 45, 700.0, 8300.0, 90.0, 280.0) for s in (-1, 1)]
    cross = [G.box(x, -430.0, 760.0, 120.0, 860.0, 160.0) for x in (-4900, -3000, -1000, 1000, 2900)]
    axles = [G.cyl(70.0, 1900.0, (x, -950.0, 500.0), (0, 1, 0)) for x in (-3900, -2550, 2300)]
    links = [G.box(x - 60, s * 430 - 40, 480.0, 120.0, 80.0, 260.0) for x in (-3900, -2550, 2300) for s in (-1, 1)]
    a.add(G.Part("CHASSIS", G.fuse(*rails, *cross, *axles, *links, G.box(3150.0, -1200.0, 420.0, 180.0, 2400.0, 380.0)), DARK))
    side = [(0.0, 0.0), (2050.0, 0.0), (2050.0, 1150.0), (1800.0, 2050.0), (120.0, 2100.0), (0.0, 1980.0)]
    prof = [(1250.0 + x, 1000.0 + z) for x, z in side]
    body = G.prism(prof, 2440.0, G.Frame((0, 1220.0, 0), (1, 0, 0), (0, -1, 0)))
    arch = G.cyl(620.0, 2600.0, (2300.0, -1300.0, 500.0), (0, 1, 0))
    a.add(G.Part("CAB", G.cut(body, arch), RED))
    front = G.prism([(3308.0, 2170.0), (3330.0, 2160.0), (3105.0, 2960.0), (3078.0, 2960.0)], 2100.0, G.Frame((0, 1050.0, 0), (1, 0, 0), (0, -1, 0)))
    a.add(G.Part("CAB WINDOW FRONT", front, GLASS))
    for s, n in ((-1, "RIGHT"), (1, "LEFT")):
        a.add(G.Part(f"CAB WINDOW {n}", G.box(1850.0, s * 1226 - 10, 2150.0, 1050.0, 20.0, 700.0), GLASS))
    tank = G.revolve([(0.0, -5100.0), (800.0, -5060.0), (1060.0, -4900.0), (1100.0, -4750.0), (1100.0, 750.0), (1060.0, 900.0), (800.0, 1060.0),
                      (0.0, 1100.0)], (0, 0, 2130.0), (1, 0, 0))
    bands = [G.tube(1125.0, 1090.0, 60.0, (x, 0, 2130.0), (1, 0, 0)) for x in (-4300, -2700, -1000, 500)]
    feet = [G.box(x, -520.0, 960.0, 260.0, 1040.0, 260.0) for x in (-4400, -2700, -1000, 500)]
    a.add(G.Part("TANK", G.fuse(tank, *bands, *feet), WHITE))
    a.add(G.Part("TANK WALKWAY", G.fuse(G.box(-4600.0, -330.0, 3215.0, 5100.0, 660.0, 30.0),
                                        *[G.box(x, -300.0, 3150.0, 60.0, 600.0, 80.0) for x in (-4400, -2700, -1000, 300)]), GREY))
    for i, (x, s) in enumerate([(x, s) for x in (-3900, -2550, 2300) for s in (-1, 1)]):
        a.add(G.Part(f"WHEEL {i + 1}", wheel(), DARK), G.T(x, s * 1060.0, 500.0))
    a.add(G.Part("LAMP BAR", G.fuse(G.box(1900.0, -800.0, 3085.0, 220.0, 1600.0, 40.0), G.box(1930.0, -760.0, 3120.0, 160.0, 420.0, 130.0),
                                    G.box(1930.0, 340.0, 3120.0, 160.0, 420.0, 130.0)), BLUE))
    x, y, z = PIVOT
    a.add(G.Part("MONITOR BASE", G.fuse(G.cyl(230.0, 60.0, (x, y, 3244.0)), G.cyl(130.0, 300.0, (x, y, 3290.0)),
                                        G.box(x - 70, y - 190, 3560.0, 140.0, 40.0, 260.0), G.box(x - 70, y + 150, 3560.0, 140.0, 40.0, 260.0),
                                        G.box(x - 70, y - 190, 3560.0, 140.0, 380.0, 40.0)), GREY))
    barrel = G.revolve([(0.0, -260.0), (75.0, -260.0), (75.0, 250.0), (55.0, 420.0), (55.0, 800.0), (85.0, 830.0), (85.0, 900.0), (48.0, 940.0),
                        (36.0, 1150.0), (27.0, 1150.0), (27.0, 900.0), (0.0, 900.0)], PIVOT, (1, 0, 0))
    a.add(G.Part("MONITOR BARREL", G.fuse(barrel, G.cyl(38.0, 296.0, (x, y - 148.0, z), (0, 1, 0))), RED))
    bx, by, bz, bl = BAR
    a.add(G.Part("SPRAY BAR", G.fuse(G.cyl(38.0, bl, (bx, by - bl / 2, bz), (0, 1, 0)),
                                     *[G.cyl(16.0, 70.0, (bx, by - bl / 2 + (i + 0.5) * bl / 12, bz - 100.0)) for i in range(12)],
                                     *[G.box(bx - 20, by + s * 430 - 30, bz, 190.0, 60.0, 330.0) for s in (-1, 1)]), GREY))
    return a


def container():
    w, l, h = BOX
    b = G.box(-w / 2, -l / 2, 0.0, w, l, h)
    cuts = [G.box(s * (w / 2 - 36) + (0 if s > 0 else -40), y, 180.0, 40.0, 140.0, h - 360.0) for s in (-1, 1)
            for y in [-l / 2 + 220 + 280 * i for i in range(21)]]
    return G.cut(b, *cuts, G.box(-w / 2 + 60, -l / 2 - 1, 160.0, w / 2 - 80, 30.0, h - 320.0), G.box(20.0, -l / 2 - 1, 160.0, w / 2 - 80, 30.0, h - 320.0))


def model() -> G.Asm:
    root = G.Asm("TEST.JETS")
    root.add(truck())
    root.add(G.Part("CONTAINER", container(), BLUE), G.T(*BOX_AT))
    x, y = 6000.0, -9000.0
    root.add(G.Part("NOZZLE STAND", G.fuse(G.cyl(260.0, 30.0, (x, y, 0.0)), G.cyl(30.0, 1120.0, (x, y, 20.0)), G.box(x - 60, y - 50, 1100.0, 120.0, 100.0, 50.0)), GREY))
    c = math.cos(math.radians(20.0)), math.sin(math.radians(20.0))
    root.add(G.Part("HAND NOZZLE", G.revolve([(0.0, -200.0), (32.0, -200.0), (32.0, 20.0), (40.0, 40.0), (40.0, 130.0), (20.0, 220.0), (7.0, 220.0),
                                             (7.0, 60.0), (0.0, 60.0)], (x, y, 1185.0), (c[0], 0, c[1])), BRASS))
    px, py = 4000.0, 9000.0
    pipe = G.tube(110.0, 98.0, 6000.0, (px, py, 700.0), (1, 0, 0))
    root.add(G.Part("PIPE", G.fuse(pipe, G.tube(190.0, 98.0, 60.0, (px + 2970, py, 700.0), (1, 0, 0)),
                                   *[G.box(px + s - 60, py - 130, 0.0, 120.0, 260.0, 610.0) for s in (900, 5100)]), GREY))
    return root


def main(argv) -> int:
    if not argv:
        print(__doc__)
        return 2
    if argv[0] == "numbers":
        print(json.dumps(NUMBERS, indent=1))
        return 0
    G.write_step(model(), argv[0])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
