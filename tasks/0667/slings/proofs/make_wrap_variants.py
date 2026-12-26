"""Task 0667 (slings review): the test model for slings round a part and four revisions of it, for a REAL model update.

    PYTHONPATH=. ~/venv/bin/python tasks/0667/slings/proofs/make_wrap_variants.py <out folder>

base.step     = tools/make_test_wrap.py's model
moved.step    = the pipe's geometry 300 mm further along +y (same name, same placement)
placed.step   = the pipe moved 300 mm along +y by its placement in the assembly
renamed.step  = the pipe renamed "PIPE RUN"
removed.step  = no pipe
shorter.step  = the pipe 3000 long instead of 6000 (a spot at x = 2.5 m is past its end)
"""

from __future__ import annotations

import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import make_test_wrap as M  # noqa: E402
from fresing_render.demo_model import geom as g  # noqa: E402
from machine_parts import asm, part, write  # noqa: E402


def pipe(dy=0.0, length=M.PIPE_L):
    r = M.PIPE_OD / 2
    return g.tube(r, r - M.PIPE_WALL, length, p=(-length / 2, dy, M.PIPE_Z), d=(1.0, 0.0, 0.0))


def model(name="PIPE", dy=0.0, length=M.PIPE_L, with_pipe=True, placed=None):
    kids = [part(name, pipe(dy, length), M.PIPE_BLUE)] if with_pipe else []
    if placed is not None and kids:
        kids = [(kids[0], placed)]                     # the same part, moved by its placement in the assembly
    pipe_asm = asm("PIPE.ASM", *kids, part("SADDLE", M.saddle(-2000.0), M.SADDLE_GREY),
                   part("SADDLE", M.saddle(2000.0), M.SADDLE_GREY))
    beam_asm = asm("BOX BEAM.ASM", part("BOX BEAM", M.box_beam(), M.BEAM_YELLOW))
    return asm("TEST.WRAP", pipe_asm, beam_asm)


def main(out):
    os.makedirs(out, exist_ok=True)
    write(model(), os.path.join(out, "base.step"))
    write(model(dy=300.0), os.path.join(out, "moved.step"))
    write(model(placed=(0.0, 300.0, 0.0)), os.path.join(out, "placed.step"))
    write(model(name="PIPE RUN"), os.path.join(out, "renamed.step"))
    write(model(with_pipe=False), os.path.join(out, "removed.step"))
    write(model(length=3000.0), os.path.join(out, "shorter.step"))
    print(out)


if __name__ == "__main__":
    main(sys.argv[1])
