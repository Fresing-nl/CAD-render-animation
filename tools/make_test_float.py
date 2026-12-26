"""Write the test model of "Let it float" as a STEP assembly (task 0840b; generic, invented – no real product).

    python tools/make_test_float.py out.step    TEST.FLOAT (tests/data/test_float.step, copy in fresing_render/data/)
    python tools/make_test_float.py numbers     prints NUMBERS

mm, Z up, z = 0 is where the water will be. Every part is one solid.

  BUOY.ASM          at (0, 0, 0): a navigation buoy, Ø2400, about 2.3 t
    BUOY HULL       a steel drum Ø2400 x 1000 (z -500..500) with chamfered rims, hollow inside (12 mm wall), yellow
    BUOY TOWER      four legs, two rings and a top plate, z 500..2600, yellow
    BUOY LAMP       a lamp on the top plate, red
    BUOY KEEL       a tube Ø220 down to z -1700 with a steel weight Ø800 x 160 at its end, dark
  PALLET            at (4500, 0, 0): a euro pallet 1200 x 800 x 144 of boards and blocks, one solid, wood
  CRATE.ASM         at (0, 6000, 2600): hangs under the davit's arm
    CRATE BOX       a wooden box 1600 x 1200 x 1100, hollow (40 mm walls)
    CRATE FRAME     four posts and two skids outside, steel, dark
    CRATE EYE       the lifting eye on top, dark
  DAVIT             a pile Ø500 from z -8000 to 5200 with an arm over the crate, grey
  STEEL BLOCK       at (-4500, 0, 0): 600 x 600 x 600, it sinks, grey
"""

from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from fresing_render.demo_model import geom as G  # noqa: E402

YELLOW, RED, DARK, GREY, WOOD = (0.976, 0.659, 0.0), (0.7, 0.03, 0.02), (0.13, 0.13, 0.14), (0.42, 0.43, 0.45), \
    (0.62, 0.45, 0.27)
BUOY_R, BUOY_H, WALL = 1200.0, 1000.0, 12.0
CRATE, CRATE_AT, CRATE_WALL = (1600.0, 1200.0, 1100.0), (0.0, 6000.0, 2600.0), 40.0
NUMBERS = {"buoy_r": BUOY_R, "buoy_h": BUOY_H, "crate": CRATE, "crate_at": CRATE_AT, "pallet": (1200.0, 800.0, 144.0),
           "block": 600.0}


def drum(r: float, h: float, c: float):
    """A drum round z, middle at 0, rims chamfered by ``c``."""
    a = h / 2.0
    return G.revolve([(0.0, -a), (r - c, -a), (r, -a + c), (r, a - c), (r - c, a), (0.0, a)])


def buoy() -> G.Asm:
    a = G.Asm("BUOY.ASM")
    a.add(G.Part("BUOY HULL", G.cut(drum(BUOY_R, BUOY_H, 120.0), drum(BUOY_R - WALL, BUOY_H - 2 * WALL, 117.0)), YELLOW))
    legs = [G.rod((x * 620, y * 620, 495.0), (x * 210, y * 210, 2560.0), 38.0) for x in (-1, 1) for y in (-1, 1)]

    def ring(z, r, w):
        return G.fuse(*[G.beam((x0 * r, y0 * r, z), (x1 * r, y1 * r, z), w) for x0, y0, x1, y1 in
                        ((-1, -1, 1, -1), (1, -1, 1, 1), (1, 1, -1, 1), (-1, 1, -1, -1))])
    a.add(G.Part("BUOY TOWER", G.fuse(*legs, ring(1100.0, 500.0, 60.0), ring(1800.0, 361.0, 60.0),
                                      G.box(-280.0, -280.0, 2540.0, 560.0, 560.0, 30.0)), YELLOW))
    a.add(G.Part("BUOY LAMP", G.fuse(G.cyl(90.0, 120.0, (0, 0, 2570.0)), G.cone(130.0, 90.0, 190.0, (0, 0, 2690.0))), RED))
    a.add(G.Part("BUOY KEEL", G.fuse(G.cyl(110.0, 1060.0, (0, 0, -1560.0)), G.cyl(400.0, 160.0, (0, 0, -1700.0))), DARK))
    return a


def pallet():
    top = [G.box(-600.0, y, 122.0, 1200.0, w, 22.0) for y, w in ((-400.0, 145.0), (-222.5, 100.0), (-72.5, 145.0),
                                                                 (122.5, 100.0), (255.0, 145.0))]
    cross = [G.box(x, -400.0, 100.0, 145.0, 800.0, 22.0) for x in (-600.0, -72.5, 455.0)]
    blocks = [G.box(x, y, 22.0, 145.0, w, 78.0) for x in (-600.0, -72.5, 455.0)
              for y, w in ((-400.0, 100.0), (-72.5, 145.0), (300.0, 100.0))]
    feet = [G.box(-600.0, y, 0.0, 1200.0, w, 22.0) for y, w in ((-400.0, 100.0), (-72.5, 145.0), (300.0, 100.0))]
    return G.fuse(*top, *cross, *blocks, *feet)


def crate() -> G.Asm:
    x, y, z = CRATE
    a = G.Asm("CRATE.ASM")
    a.add(G.Part("CRATE BOX", G.cut(G.box(-x / 2, -y / 2, 0.0, x, y, z),
                                    G.box(-x / 2 + CRATE_WALL, -y / 2 + CRATE_WALL, CRATE_WALL, x - 2 * CRATE_WALL,
                                          y - 2 * CRATE_WALL, z - 2 * CRATE_WALL)), WOOD))
    skids = [G.box(-x / 2 - 60, s * (y / 2 - 200) - 50, -100.0, x + 120, 100.0, 100.0) for s in (-1, 1)]
    posts = [G.box(sx * (x / 2 + 30) - 30, sy * (y / 2 - 200) - 50, -5.0, 60.0, 100.0, z + 65.0) for sx in (-1, 1)
             for sy in (-1, 1)]
    beams = [G.box(-x / 2 - 60, s * (y / 2 - 200) - 50, z, x + 120, 100.0, 60.0) for s in (-1, 1)]
    tie = G.box(-60.0, -(y / 2 - 200), z, 120.0, y - 400.0, 60.0)
    a.add(G.Part("CRATE FRAME", G.fuse(*skids, *posts, *beams, tie), DARK))
    a.add(G.Part("CRATE EYE", G.cut(G.box(-15.0, -70.0, z + 60.0, 30.0, 140.0, 170.0),
                                    G.cyl(32.0, 40.0, (-20.0, 0.0, z + 165.0), (1, 0, 0))), DARK))
    return a


def model() -> G.Asm:
    root = G.Asm("TEST.FLOAT")
    root.add(buoy())
    root.add(G.Part("PALLET", pallet(), WOOD), G.T(4500.0, 0.0, 0.0))
    root.add(crate(), G.T(*CRATE_AT))
    x, y, _z = CRATE_AT
    root.add(G.Part("DAVIT", G.fuse(G.cyl(250.0, 13200.0, (x - 3000.0, y, -8000.0)),
                                    G.box(x - 3000.0, y - 130.0, 4800.0, 3260.0, 260.0, 400.0)), GREY))
    root.add(G.Part("STEEL BLOCK", G.box(-300.0, -300.0, 0.0, 600.0, 600.0, 600.0), GREY), G.T(-4500.0, 0.0, 0.0))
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
