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


def walk(k, b, f0, f1) -> None:
    """The axes' travel and where the program leaves them, read from the program (its tool copies, chips and air belong
    to a Build); ``k.lines`` = {joint name: (line of its lowest value, line of its highest)}."""
    from .. import film_walk
    got = film_walk.program(k.scene, k.anim, b, k.jstate)
    if got is None:
        return
    ends, last = got
    for name, (lo, lo_line, hi, hi_line) in ends.items():
        if name not in k.jstate:                # an axis that follows another joint: no step moves it
            continue
        k.jkeys[name] = [(f0, k.jstate[name]), (f0, lo), (f0, hi), (f1, last[name])]
        k.lines[name] = (lo_line, hi_line)
    k.jstate.update((n, v) for n, v in last.items() if n in k.jstate)


def draw(context, box, col, scene, a, b) -> None:
    from ..ui_gcode import draw_step
    draw_step(context, box, scene, a, b)


def add(context, a, b) -> None:
    b.duration = 0.0                         # follows from the program once a file is picked
    b.easing = "LINEAR"


def _check(scene, b) -> str:
    return "" if b.gcode_file else "choose its G-code file first"


def _read(scene, b, before) -> None:
    """Its length from where the axes stand when it starts, as Build reads it (``gcode.prepare``): a pose or a program
    before it moved the head."""
    import bpy

    from .. import gcode, joints
    bpy.context.view_layer.update()                            # (the machine is read from where its parts stand)
    try:
        mach = gcode.Machine(scene)
    except gcode.SetupError:
        mach = None
    if mach is not None:
        anim = gcode._anim_of(scene, b)
        jstate = {j.name: joints.get_value(j) for j in scene.fresing.joints if not j.follows}
        for x in before:
            if x.kind != "GCODE":
                gcode._walk(scene, x, jstate)
            elif x.gcode_file:
                start, rot = gcode.step_start(mach, jstate)
                try:
                    prog, _note = gcode.read_program(scene, x, mach, start=start, rot=rot)
                except FileNotFoundError:
                    continue
                gcode._end_state(scene, mach, gcode.core.Schedule(prog, gcode.timing(scene, anim, x, mach)), jstate)
        b[gcode.FROM] = {j.name: float(jstate.get(j.name, joints.get_value(j)))
                         for j in mach.joints + [ax.joint for ax in mach.axes.values()]}
    gcode.step_changed(scene, b, path=False)


TIME_LINE = OnTimeLine(PLAY, ("motion",), check=_check, read=_read)

KINDS = (Kind("GCODE", 8, "Run G-code program", "Moves the CNC machine's X, Y and Z joints (and its spindle) exactly as a "
              "CNC program would (set the machine up in 4 Motion > CNC machine)", "FILE_SCRIPT", motion=True,
              length="PROGRAM", label_of=label, bake=bake, walk=walk, draw=draw, add=add, time_line=TIME_LINE),)
