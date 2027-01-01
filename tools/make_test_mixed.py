"""Write the test model for lift points and slings round a part in one set (task 0656b, from prep 0656; invented).

    python tools/make_test_mixed.py out.step      TEST.MIXED (copies in tests/data/ and fresing_render/data/)

One load on a yard: a pipe spool about 4.4 m long with a padeye welded on top of one end and plain pipe on the other,
so a set can have a chain with a shackle on the padeye and a sling round the plain pipe. All sizes in mm, Z up, the
ground at z = 0, every part one solid, no real make:

==================================================================================================================
SPOOL.ASM                  the load: along x, its axis at z = 455, centre (0, 0)
  PIPE                     Ø610 x 12.7 wall x 4400 (a bore all the way: the slice has an inside loop)
  FLANGE (2 x)             a ring Ø760 / Ø610, 40 thick, at each end of the pipe
  PADEYE                   a 25 mm plate on top of the pipe at x = +1900, a round end, its hole Ø20 along y
SADDLE (2 x)               blocks under the pipe at x = ±1300 (not part of the load – the wrap must not slice them)
==================================================================================================================
"""

from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from fresing_render.demo_model import geom as g  # noqa: E402
from machine_parts import asm, part, write  # noqa: E402

PIPE_OD, PIPE_WALL, PIPE_L, PIPE_Z = 610.0, 12.7, 4400.0, 455.0
FLANGE_OD, FLANGE_T = 760.0, 40.0
PADEYE_X, PADEYE_W, PADEYE_T, PADEYE_HOLE, PADEYE_UP = 1900.0, 200.0, 25.0, 20.0, 120.0
SADDLE_X = 1300.0
NUMBERS = {"pipe_od": PIPE_OD, "pipe_length": PIPE_L, "pipe_axis_z": PIPE_Z, "padeye_x": PADEYE_X,
           "padeye_hole": PADEYE_HOLE, "padeye_plate": PADEYE_T, "mass_t": 1.0}
PIPE_BLUE, FLANGE_GREY, PADEYE_YELLOW, SADDLE_GREY = (0.12, 0.3, 0.55), (0.35, 0.37, 0.4), (0.9, 0.7, 0.1), (0.45, 0.46, 0.48)


def along_x(r: float, x: float, length: float):
    return g.cyl(r, length, p=(x, 0.0, PIPE_Z), d=(1.0, 0.0, 0.0))


def pipe():
    r = PIPE_OD / 2
    return g.tube(r, r - PIPE_WALL, PIPE_L, p=(-PIPE_L / 2, 0.0, PIPE_Z), d=(1.0, 0.0, 0.0))


def flange(end: float):
    """A ring round the pipe's end (``end`` = -1 or 1), its outer face flush with the pipe's end."""
    x = end * PIPE_L / 2 - (FLANGE_T if end > 0 else 0.0)
    return g.cut(along_x(FLANGE_OD / 2, x, FLANGE_T), along_x(PIPE_OD / 2, x - 1.0, FLANGE_T + 2.0))


def padeye():
    """A plate standing on the pipe: a box with a round end, the hole's axis along y (the chain lies in the x-z plane),
    its foot cut to the pipe."""
    top = PIPE_Z + PIPE_OD / 2
    hole_z = top + PADEYE_UP
    half = PADEYE_W / 2
    low = g.box(PADEYE_X - half, -PADEYE_T / 2, top - 60.0, PADEYE_W, PADEYE_T, hole_z - (top - 60.0))
    cap = g.cyl(half, PADEYE_T, p=(PADEYE_X, -PADEYE_T / 2, hole_z), d=(0.0, 1.0, 0.0))
    hole = g.cyl(PADEYE_HOLE / 2, PADEYE_T + 4.0, p=(PADEYE_X, -PADEYE_T / 2 - 2.0, hole_z), d=(0.0, 1.0, 0.0))
    return g.cut(g.fuse(low, cap), hole, along_x(PIPE_OD / 2, PADEYE_X - PADEYE_W, PADEYE_W * 2))


def saddle(x: float):
    block = g.box(x - 150.0, -300.0, 0.0, 300.0, 600.0, PIPE_Z)
    return g.cut(block, along_x(PIPE_OD / 2 + 1.0, x - 200.0, 400.0))


def model():
    spool = asm("SPOOL.ASM", part("PIPE", pipe(), PIPE_BLUE), part("FLANGE", flange(-1.0), FLANGE_GREY),
                part("FLANGE", flange(1.0), FLANGE_GREY), part("PADEYE", padeye(), PADEYE_YELLOW))
    return asm("TEST.MIXED", spool, part("SADDLE", saddle(-SADDLE_X), SADDLE_GREY),
               part("SADDLE", saddle(SADDLE_X), SADDLE_GREY))


def main(argv):
    out = argv[1] if len(argv) > 1 else os.path.join(HERE, "..", "tests", "data", "test_mixed.step")
    write(model(), out)
    print(out)


if __name__ == "__main__":
    main(sys.argv)
