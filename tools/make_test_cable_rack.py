"""Write the test rack for "Lift a cable over" as a STEP assembly (task 0870d; generic, invented).

    python tools/make_test_cable_rack.py out.step     TEST.CABLE RACK   (tests/data/test_cable_rack.step, a copy in
                                                      fresing_render/data/)

Five trestles in a row, open on top, with pegs that keep three straight cables apart. Millimetres, Z up; it is drawn where it
stands beside the machine of test_ground_cables.step, on that machine's right side, the cables along X.

  RACK FRAME        the trestles on two ground beams, one solid
  CABLE 120 / 60 / 120   the cables as they lie on it (y = LANES), LONG from X0

``NUMBERS`` holds the sizes in metres for the tests."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fresing_render.demo_model import geom as G  # noqa: E402

ROOT = "TEST.CABLE RACK"
GREEN, BLACK, RED = (0.12, 0.36, 0.30), (0.05, 0.05, 0.06), (0.62, 0.12, 0.08)
X0, LONG = -1950.0, 8950.0
TOP = 1000.0                                                # the trestles' top
TRESTLES = (-1400.0, 600.0, 2600.0, 4600.0, 6600.0)
LANES = ((-4100.0, 120.0), (-4600.0, 60.0), (-5100.0, 120.0))
PEGS = (-3800.0, -4350.0, -4850.0, -5400.0)

NUMBERS = {"top": TOP / 1e3, "x": (X0 / 1e3, (X0 + LONG) / 1e3), "lanes": tuple((y / 1e3, t / 1e3) for y, t in LANES)}


def frame():
    y0, y1 = PEGS[-1] - 100.0, PEGS[0] + 100.0
    mid, wide = 0.5 * (y0 + y1), y1 - y0
    parts = [G.box_c((0.5 * (TRESTLES[0] + TRESTLES[-1]), y, 60.0), (TRESTLES[-1] - TRESTLES[0] + 500.0, 160.0, 120.0))
             for y in (y0 + 150.0, y1 - 150.0)]
    for x in TRESTLES:
        parts.append(G.box_c((x, mid, TOP - 80.0), (160.0, wide, 160.0)))
        parts += [G.box_c((x, y, 0.5 * (100.0 + TOP - 100.0)), (140.0, 140.0, TOP - 200.0)) for y in (y0 + 150.0, y1 - 150.0)]
        parts += [G.box_c((x, y, TOP + 90.0), (60.0, 60.0, 200.0)) for y in PEGS]
    return G.fuse(*parts)


def model() -> G.Asm:
    root = G.Asm(ROOT)
    root.add(G.Part("RACK FRAME", frame(), GREEN))
    for y, t in LANES:
        z = TOP + 0.5 * t
        root.add(G.Part(f"CABLE {int(t)}", G.rod((X0, y, z), (X0 + LONG, y, z), 0.5 * t), RED if t < 100.0 else BLACK))
    return root


if __name__ == "__main__":
    G.write_step(model(), sys.argv[1])
