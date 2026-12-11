"""Test tour set "gantry": CNC gantry – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

from ..tour import (  # noqa: F401
    Build, MACH, _animation, _camera, _check, _gantry, _gcode_step, _mill_with_cnc, _ob, _program, _shot, stop,
    tour_set)

ACCEL_ANIM = "Acceleration"


def _accel_program(steps: int = 48) -> str:
    """Task 0103: 2 mm zigzag steps above the block (G64), the same back with exact stops (G61), then one long line.
    Task 0262: 48 steps each way (were 24): the router's head starts 215 mm above the block, and its long first rapid
    made acceleration only 1.19 x longer than without; 48 steps: 1.29 x."""
    out = ["(T1 D=6. CR=0. - flat end mill)", "G21 G90 G94 G17 G64", "G0 X-30 Y-10 Z3", "G1 F3000"]
    x = -30
    for k in range(steps):
        if k % 2 == 0:
            x += 2
            out.append(f"X{x}")
        else:
            out.append(f"Y{-8 if (k // 2) % 2 == 0 else -10}")
    out.append("G61")
    for k in range(steps):
        if k % 2 == 0:
            x -= 2
            out.append(f"X{x}")
        else:
            out.append(f"Y{-8 if (k // 2) % 2 == 0 else -10}")
    out += ["G64", "G1 X30 Y10", "G0 Z10", "M30"]
    return "\n".join(out) + "\n"


ACCEL_TOUR = _accel_program()

GCODE_TOUR = """(T1 D=6. CR=0. - flat end mill)
(T2 D=4. CR=2. - ball end mill)
G21 G90 G94 G17
T1 M6
S8000 M3
G0 X-40 Y-30 Z5
G1 Z-2 F600
G1 X40 F1500
G2 X40 Y30 I0 J30
G18 G3 X20 Z-2 I-10 K0
G17 G0 Z10
T2 M6
G98 G81 X-60 Y60 Z-5 R2 F300
X-40
G80
G53 G0 Z0
M30
"""


@tour_set("gantry", "CNC gantry", "test_gantry.step", added="0.2.47", changed="0.2.368", order=330)
def build_gantry(b: Build):
    from .. import gcode, tools
    sc = b.scene
    tool = _gantry(b)
    _mill_with_cnc(sc)                             # task 0223: the program's cuts take the block away
    _camera(b, "ISO", "Tour view")
    shot = _shot(b, "Tour: CNC gantry")
    a = _animation(b, "G-code", shot.name)
    blk = _gcode_step(a, _program(b, "Tour program.ngc", GCODE_TOUR), sc)
    gcode.tools_from_program(sc, blk)
    tools.use_part(sc, tools.row_of(sc, 1), tool)
    # task 0103: many short moves above the block, timed with acceleration
    _check(sc.fresing.cnc.use_accel, "Speed up and slow down is off for a new machine")
    acc = _animation(b, ACCEL_ANIM, shot.name)
    _gcode_step(acc, _program(b, "Acceleration.ngc", ACCEL_TOUR), sc)


def _check_accel(scene):
    from .. import gcode
    a = scene.fresing.animations.get(ACCEL_ANIM)
    _check(a is not None and len(a.blocks) == 1, f"no animation '{ACCEL_ANIM}'")
    blk = a.blocks[0]
    info = gcode.info(scene, blk)
    _check(info.get("accel"), "the program is not timed with acceleration (4 Motion > CNC machine > Machine)")
    with_s, without = info["machine_s"], info["plain_s"]
    _check(with_s > 1.2 * without, f"with acceleration {with_s:.2f} s is not clearly longer than {without:.2f} s")
    _check(blk.duration > without, f"the step lasts {blk.duration:.2f} s, not longer than {without:.2f} s")
    return f"{gcode.fmt_time(with_s)} – {gcode.fmt_time(without)} without acceleration"


def _check_gcode(scene):
    import bpy

    from .. import gcode
    _check(gcode.path_object() is not None, "no toolpath drawn")
    copy = next((o for o in bpy.data.objects if o.get(gcode.TAG) == "tool" and o.get("fr_cnc_t") == 2), None)
    scene.frame_set(scene.frame_end)
    tool = _ob(scene, "TOOL T1 FLAT D6")
    _check(copy is not None and not copy.hide_render and tool.hide_render, "T2 does not show in the spindle "
           "after the tool change")
    return f"{scene.frame_end} frames, T1 → T2, toolpath drawn"


stop("gcode", MACH, "gantry", "G-code program runs the machine",
     "The gantry runs on its rails through a short program: lines, arcs, a tool change to T2 and drilling. The "
     "toolpath is drawn as a thin tube; the tool's tip follows it and cuts the block where the program goes into it: "
     "a 2 mm slot with an arc and two drilled holes, their faces with tool marks.",
     where="4 Motion > CNC machine; 6 Animation (Run G-code program); 4 Motion > Milling",
     animation="G-code", play=True, check=_check_gcode, auto="clip", since="0.2.47", changed="0.2.215", order=1060)

stop("accel", MACH, "gantry", "Acceleration: slow short moves",
     "The tool runs 2 mm zigzag steps above the block: first blended (G64) – it slows at each corner but keeps going –, "
     "then the same steps back with exact stops (G61) – it stops at every corner –, then one long line where it speeds "
     "up, runs and slows down. 6 Animation shows the step's time with and without acceleration (with is clearly "
     "longer).", where="4 Motion > CNC machine > Machine (Speed up and slow down); 6 Animation (Run G-code program)",
     animation=ACCEL_ANIM, play=True, since="0.2.83", changed="0.2.215", check=_check_accel, auto="clip", order=1070)


def _check_setup(scene):
    """The Set-up window's steps (task 0062): both set-ups are there and stand on this machine's state."""
    import bpy

    from .. import ui_setup
    _check({"CNC", "MECH"} <= set(ui_setup.SETUPS),         # (task 0203 added the crane set-ups)
           "the Set-up window does not have the CNC mill and the mechanism")
    n_cnc, n_mech = len(ui_setup.SETUPS["CNC"][1]), len(ui_setup.SETUPS["MECH"][1])
    _check(n_cnc == 5 and n_mech == 4, f"the set-ups have {n_cnc} and {n_mech} steps (5 and 4 expected)")
    kind, step, steps = ui_setup.current(scene)
    _check(kind == "CNC" and step == 0 and len(steps) == 5, f"the stop does not open the CNC mill's first step ({kind} {step})")
    for name in ("setup_window", "setup_go"):
        _check(hasattr(bpy.ops.fresing, name), f"the operator fresing.{name} is missing")
    cnc = scene.fresing.cnc
    _check(bool(cnc.x_joint and cnc.y_joint and cnc.z_joint), "the gantry's axes are not set up: step 1 has nothing to show")
    return f"CNC mill {n_cnc} steps, mechanism {n_mech} steps"


def _setup_first_step(scene):
    s = scene.fresing
    s.setup_kind = "CNC"
    s.setup_step = 0
    scene["fr_setup_of"] = "CNC"


stop("setup", MACH, "gantry", "Set-up window: step by step",
     "Press Set-up window… (under the section tabs at the top of the Fresing panel, or in 4 Motion > CNC machine): a "
     "small window of "
     "its own opens with 'Set up a CNC mill', step 1 of 5 – the axes X, Y and Z, already picked on this machine (a "
     "green tick). Next goes through the spindle (this test gantry has none, so that step is empty), the tool and "
     "the workpiece (picked), the work zero and the G-code program; "
     "the buttons are the same as in the side panel. Drag the window anywhere, also onto a second screen, and click "
     "parts in the main window while it is open. The drop-down at its top switches to 'Set up a mechanism'. Done, on "
     "the last step, always closes the window; the steps not done yet show as \"Still to set up\" in the side panel, "
     "each a button that opens the window at that step.",
     where="Set-up window… under the section tabs; 4 Motion > CNC machine; 4 Motion > Mechanisms", since="0.2.152",
     changed="0.2.368",
     animation="G-code", check=_check_setup, setup=_setup_first_step, auto=lambda ctx, scene, st: "", order=1300)
