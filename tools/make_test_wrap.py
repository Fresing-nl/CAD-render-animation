"""Write the test model for slings round a part (prep 0604 – a PROTOTYPE on the prep branch; generic, invented).

    python tools/make_test_wrap.py out.step      TEST.WRAP (the prep's tests write it to a temporary folder)

Two loads on a yard, each a single part so "Round a part" has one part to slice. All sizes in mm, Z up, the ground at
z = 0, every part one solid, no real make:

======================================================================================================================
PIPE.ASM                  a pipe Ø610 x 12.7 wall x 6000 along x, its axis at z = 455 (on two saddles), centre (0, 0)
  PIPE                    the pipe (a bore all the way: the slice has an inside loop)
  SADDLE (2 x)            blocks under it at x = ±2000 (not part of the load – the wrap must not slice them)
BOX BEAM.ASM              a box beam 400 x 300 x 5000 along x with 20 mm chamfers on its long edges; centre (0, 3000)
  BOX BEAM                one solid, wall 12
======================================================================================================================
"""

from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from fresing_render.demo_model import geom as g  # noqa: E402
from machine_parts import asm, part, write  # noqa: E402

PIPE_OD, PIPE_WALL, PIPE_L, PIPE_Z = 610.0, 12.7, 6000.0, 455.0
BEAM_B, BEAM_H, BEAM_L, BEAM_T, BEAM_CH, BEAM_Y = 400.0, 300.0, 5000.0, 12.0, 20.0, 3000.0
NUMBERS = {"pipe_od": PIPE_OD, "pipe_length": PIPE_L, "pipe_axis_z": PIPE_Z, "pipe_mass_t": 1.15,
           "beam": (BEAM_B, BEAM_H, BEAM_L), "beam_chamfer": BEAM_CH, "beam_y": BEAM_Y, "beam_mass_t": 0.85}
PIPE_BLUE, SADDLE_GREY, BEAM_YELLOW = (0.12, 0.3, 0.55), (0.45, 0.46, 0.48), (0.9, 0.7, 0.1)


def pipe():
    r = PIPE_OD / 2
    return g.tube(r, r - PIPE_WALL, PIPE_L, p=(-PIPE_L / 2, 0.0, PIPE_Z), d=(1.0, 0.0, 0.0))


def saddle(x: float):
    r = PIPE_OD / 2
    block = g.box(x - 150.0, -300.0, 0.0, 300.0, 600.0, PIPE_Z)
    return g.cut(block, g.cyl(r + 1.0, 400.0, p=(x - 200.0, 0.0, PIPE_Z), d=(1.0, 0.0, 0.0)))


def box_beam():
    b, h, c = BEAM_B / 2, BEAM_H, BEAM_CH
    outer = [(-b + c, 0.0), (b - c, 0.0), (b, c), (b, h - c), (b - c, h), (-b + c, h), (-b, h - c), (-b, c)]
    t = BEAM_T
    inner = [(-b + t, t), (b - t, t), (b - t, h - t), (-b + t, h - t)]
    M = g.Frame((-BEAM_L / 2, BEAM_Y, 0.0), (0.0, 1.0, 0.0), (1.0, 0.0, 0.0))
    solid = g.polygon_prism([(y, z) for y, z in outer], BEAM_L, M)
    hole = g.polygon_prism([(y, z) for y, z in inner], BEAM_L, M)
    return g.cut(solid, hole)


def model():
    pipe_asm = asm("PIPE.ASM", part("PIPE", pipe(), PIPE_BLUE), part("SADDLE", saddle(-2000.0), SADDLE_GREY),
                   part("SADDLE", saddle(2000.0), SADDLE_GREY))
    beam_asm = asm("BOX BEAM.ASM", part("BOX BEAM", box_beam(), BEAM_YELLOW))
    return asm("TEST.WRAP", pipe_asm, beam_asm)


def main(argv):
    out = argv[1] if len(argv) > 1 else os.path.join(HERE, "..", "tests", "data", "test_wrap.step")
    write(model(), out)
    print(out)


if __name__ == "__main__":
    main(sys.argv)
