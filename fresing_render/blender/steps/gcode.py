"""Run G-code program (task 0585g; number 8): the CNC machine's axes as the program moves them; its length is the
program's own time (``gcode.prepare`` before the loop, ``gcode.bake_step`` per step)."""

from __future__ import annotations

from . import PLAY, Kind, OnTimeLine


def label(b) -> str:
    import os

    import bpy
    f = os.path.basename(bpy.path.abspath(b.gcode_file)) if b.gcode_file else ""
    return f"Run {f}" if f else "Run G-code program"


def bake(k, b, f0, f1) -> None:
    from .. import gcode
    k.last_key = max(k.last_key, gcode.bake_step(k.scene, k.anim, b, f0, k.jstate, k.jkeys, k.vkeys, k.busy_until,
                                                 k.warnings, k.merge))


def draw(context, box, col, scene, a, b) -> None:
    from ..ui_gcode import draw_step
    draw_step(context, box, scene, a, b)


def add(context, a, b) -> None:
    b.duration = 0.0                         # follows from the program once a file is picked
    b.easing = "LINEAR"


def _check(scene, b) -> str:
    return "" if b.gcode_file else "choose its G-code file first"


def _read(scene, b) -> None:
    from .. import gcode
    gcode.step_changed(scene, b, path=False)


TIME_LINE = OnTimeLine(PLAY, ("motion",), check=_check, read=_read)

KINDS = (Kind("GCODE", 8, "Run G-code program", "Moves the CNC machine's X, Y and Z joints (and its spindle) exactly as a "
              "CNC program would (set the machine up in 4 Motion > CNC machine)", "FILE_SCRIPT", motion=True,
              length="PROGRAM", label_of=label, bake=bake, draw=draw, add=add, time_line=TIME_LINE),)
