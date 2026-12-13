"""Test tour set "tools": Three tools and the hand – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

from ..tour import (  # noqa: F401
    Build, MACH, _animation, _check, _close_camera, _gcode_step, _look, _ob, _pick, _program, _shot, _xyz, stop,
    tour_set)

# the cuts lie in the finished part's pocket (x -50..50, y -30..30, 10 deep): elsewhere the block is the finished part
# up to its top, and a cut there goes into it; the face pass starts at X-10 so the ball mill hanging 120 mm beside the
# spindle stays off the block (the clash check says so since task 0029 keeps every key of a fast program)
TOOLS_TOUR = """(THREE TOOLS: FACE MILL, END MILL, CHAMFER MILL - BT40)
G21 G90 G94 G17 G54
T1 M6 G43 H1
S6000 M3
G0 X-10 Y0 Z5
G1 Z-1 F3000
G1 X20
G0 Z10
M5
T2 M6 G43 H2
S12000 M3
G0 X-40 Y20 Z5
G1 Z-6 F600
G1 X40 F1500
G0 Z10
M5
T3 M6 G43 H3
S10000 M3
G0 X-40 Y-20 Z5
G1 Z-2 F800
G1 X40 F1200
G0 Z20
M5
M30
"""


@tour_set("tools", "Three tools and the hand", "test_mill.step", added="0.2.47", changed="0.2.376", order=390)
def build_tools(b: Build):
    import bpy
    from mathutils import Vector

    from .. import gcode, machining, toolchange, tools
    sc = b.scene
    _look("PRODUCT")
    _xyz(sc)
    gcode.find_axes(sc)
    tool, stock = _ob(sc, "END MILL D10"), _ob(sc, "STOCK 200x200x40")
    gcode.use_tool(sc, tool)
    gcode.use_workpiece(sc, stock)
    _check(gcode.problem(sc) == "", f"the CNC set-up is not ready: {gcode.problem(sc)}")
    _pick("bit", tool)
    _pick("workpiece", stock)
    face = tools.add_row(sc, "FACE", 1)
    face.diameter, face.length, face.holder, face.holder_length = 0.05, 0.085, "BT40", 0.045
    face.lead_angle = 1.5707963
    end = tools.add_row(sc, "FLAT", 2)
    end.diameter, end.length, end.holder, end.holder_length = 0.01, 0.098, "BT40", 0.06
    vee = tools.add_row(sc, "VEE", 3)
    vee.diameter, vee.length, vee.holder, vee.holder_length = 0.01, 0.09, "BT40", 0.06
    a = _animation(b, "Three tools")
    _gcode_step(a, _program(b, "Tour three tools.ngc", TOOLS_TOUR), sc, gcode_speed="FIT", gcode_fit=14.0,
                gcode_tc_time=1.0, gcode_hand=True)
    del machining, toolchange
    tip = stock.matrix_world.translation + Vector((0.0, 0.0, 0.08))
    _close_camera(b, tip, 0.35, "Tour close-up")
    a.start_shot = _shot(b, "Tour: spindle").name


def _check_tools(scene):
    from .. import gcode, tools
    lift = gcode.length_offsets(scene, gcode.Machine(scene), [1, 2, 3], 1)
    _check(len(tools.rows(scene)) >= 3, "the tool list has fewer than 3 tools")
    _check(all(r.holder == "BT40" for r in tools.rows(scene) if r.number in (1, 2, 3)), "not all three are BT40")
    return "T1 face mill, T2 end mill, T3 chamfer mill (BT40); length offsets " + ", ".join(
        f"T{k} {v * 1000:+.0f} mm" for k, v in sorted(lift.items()))


def _check_cnc_round(scene):
    """Task 0530: the marks, the running line, Next tool change, a travel warning worked out for a tight Z travel."""
    import bpy

    from ...core import cnc_run
    from ...core import gcode as gcore
    from .. import gcode
    marks = gcode.run_marks(scene)
    _check([t for _f, t, _l in marks] == [1, 2, 3], f"marks for {[t for _f, t, _l in marks]}, not T1, T2, T3")
    names = sorted(m.name for m in scene.timeline_markers if cnc_run.is_mark(m.name))
    _check(names == ["T1 (M6)", "T2 (M6)", "T3 (M6)"], f"the time line's marks are {names}")
    run = gcode.running(scene)
    _check(run.get("line", 0) > 0 and run.get("text"), "no running line at this frame")
    here = scene.frame_current
    _check(bpy.ops.fresing.gcode_next_change() == {"FINISHED"}, "Next tool change did nothing")
    _check(scene.frame_current in {cnc_run.mark_frame(f) for f, _t, _l in marks}, "Next tool change did not land on a mark")
    scene.frame_set(here)
    a = scene.fresing.animations.get("Three tools")
    b = next(x for x in a.blocks if x.kind == "GCODE")
    mach = gcode.Machine(scene)
    sch = gcore.Schedule(gcode.read_program(scene, b, mach)[0], gcode.timing(scene, a, b, mach))
    zs = [p.move.b[2] for p in sch.pieces if p.move.moving]
    tight = {2: (min(zs) + 2.0, max(zs))}
    past = cnc_run.travel_texts(cnc_run.travel_breaches([p.move for p in sch.pieces], tight))
    _check(past and "past its travel at line" in past[0], "a Z travel 2 mm short gives no warning")
    return f"{len(marks)} marks, {gcode.running_text(run)}; Z 2 mm short: {past[0]}"


def _check_hand(scene):
    import bpy

    from .. import toolchange
    hand = bpy.data.objects.get(toolchange.HAND_NAME)
    _check(hand is not None, "no hand")
    _check(not hand.hide_render, "the hand is not shown at this frame")
    carried = [o for o in bpy.data.objects if "fr_cnc_carry" in o and not o.hide_render]
    _check(carried, "the hand holds no tool")
    return "the gloved hand holds the tool"


stop("tools", MACH, "tools", "Three tools with M6 and G43",
     "A Ø50 face mill faces a strip, a Ø10 end mill cuts a slot, a chamfer mill runs along its edge: three tools "
     "from the tool list, each in a BT40 holder, changed with M6 and measured with G43. No tool goes into the block "
     "where the program does not cut (the end mill is 28 mm longer than the face mill). An M6 without G43 for the "
     "new tool would get a line in the Build result and a row in the clash check.",
     where="4 Motion > CNC machine > Tools", animation="Three tools", at=1.0, check=_check_tools, auto="clip", since="0.2.47", changed="0.2.205",
     order=1080)

stop("hand", MACH, "tools", "Tool change by hand (BT40)",
     "At a tool change a gloved hand takes the tool out by its BT40 holder and puts the next one in; for a longer "
     "tool the spindle first rises by the difference, then comes down to the program.", where="4 Motion > CNC machine > Tool changes (Manual, Show hand)", animation="Three tools",
     at=-1.0, check=_check_hand, since="0.2.47", changed="0.2.195", order=1090)

stop("cnc_round", MACH, "tools", "Program on the time line",
     "The time line has a mark at each of the three tool changes (\"T1 (M6)\", \"T2 (M6)\", \"T3 (M6)\"). The Run G-code "
     "step in 6 Animation shows the line that runs (\"line 13: G1 X40 F1500\") and changes while it plays; Next tool "
     "change jumps to the next mark. Look at the tool takes the view close to the end mill with everything "
     "see-through; pressed again the view is back. Under Machine (4 Motion > CNC machine) each axis has a travel: "
     "Build warns at every line past it.",
     where="6 Animation > Run G-code program (Next tool change, Look at the tool); 4 Motion > CNC machine > Machine "
           "(Travel)", animation="Three tools", at=0.5, check=_check_cnc_round, since="0.2.376", order=1100)
