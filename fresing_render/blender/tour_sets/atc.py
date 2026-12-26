"""Test tour set "atc": Tool changer – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

from ..tour import (  # noqa: F401
    Build, MACH, _animation, _changes, _check, _close_camera, _gantry, _gcode_step, _ob, _program, _shot, find,
    frame_for, stop, tour_set)

TOOLCHANGE_TOUR = """(T1 D=6. CR=0. - flat end mill)
(T2 D=4. CR=2. - ball end mill)
(T3 D=5. CR=0. TAPER=118deg - drill)
(T4 D=8. CR=1. - bullnose end mill)
G21 G90
G0 X10 Y0 Z5
T2 M6
G1 X20 F600
T3 M6
G0 X30 Y10 Z5
T4 M6
G0 X40 Y20 Z5
T1 M6
G0 X0 Y0 Z5
M30
"""


@tour_set("atc", "Tool changer", "test_gantry.step", added="0.2.47", changed="0.2.361", order=340)
def build_atc(b: Build):
    from mathutils import Vector

    from .. import gcode, joints, toolchange, tools
    sc = b.scene
    tool = _gantry(b)
    a = _animation(b, "Tool changer")
    blk = _gcode_step(a, _program(b, "Tour tool changes.ngc", TOOLCHANGE_TOUR), sc)
    gcode.tools_from_program(sc, blk)
    rows = {n: tools.row_of(sc, n) for n in (1, 2, 3, 4)}
    _check(all(rows.values()), "Tools from the program did not add T1 … T4")
    tools.use_part(sc, rows[1], tool)
    tools.use_part(sc, rows[2], _ob(sc, "TOOL T2 BALL D4"))
    tools.use_part(sc, rows[3], _ob(sc, "TOOL T3 DRILL D5"))
    for n, length in ((1, 30), (2, 30), (3, 40), (4, 30)):
        rows[n].length = length * 0.001
    car = _ob(sc, "CAROUSEL.ASM")
    joints.create(sc, "ROTATE", [car], Vector((1.25, 0, 0)), Vector((0, 0, 1)), name="Carousel")
    cnc = sc.fresing.cnc
    cnc.changer, cnc.carousel_joint = "ATC", "Carousel"
    rows[1].pocket = 7
    toolchange.add_pocket(sc, _ob(sc, "CAROUSEL DISC"), Vector((1.40, 0, 0.35)))
    cnc.pocket_count = 8
    why = toolchange.fill_carousel(sc)
    _check(not why, why)
    _check(not toolchange.problems(sc), "; ".join(toolchange.problems(sc)))
    _close_camera(b, Vector((1.25, 0.0, 0.42)), 0.55, "Tour carousel")      # task 0499: the pockets fill the picture
    a.start_shot = _shot(b, "Tour: carousel").name


def _check_atc(scene):
    import bpy
    a = scene.fresing.animations.get("Tool changer")
    sch = _changes(scene, a)
    changes = [x for x in sch.changes if x.length > 0]
    _check([(x.old_pocket, x.new_pocket) for x in changes] == [(7, 1), (1, 3), (3, 4), (4, 7)],
           "the tools go to the wrong pockets: " + ", ".join(f"{x.old_pocket}->{x.new_pocket}" for x in changes))
    scene.frame_set(1)
    in_pocket = {o["fr_cnc_pocket"]: o for o in bpy.data.objects if "fr_cnc_pocket" in o}
    _check(sorted(in_pocket) == [1, 4], "the tools are not shown in their pockets on the first frame")
    # task 0499 (B9 row 12): Go starts at the first change - the carousel has turned there and the tools stand in it
    st = find("atc")
    fr = frame_for(scene, st)
    scene.frame_set(fr)
    j = next(x for x in scene.fresing.joints if x.name == "Carousel")
    from .. import joints
    start_v = joints.get_value(j)
    scene.frame_set(1)
    _check(abs(joints.get_value(j) - start_v) > 1e-4 or sch.changes[0].new_pocket == sch.changes[0].old_pocket,
           "the carousel does not turn at the stop's frame (the first change)")
    scene.frame_set(fr)
    _check(any("fr_cnc_pocket" in o and not o.hide_render for o in bpy.data.objects),
           "no tool stands in the carousel at the stop's frame")
    return "4 changes, every tool to its own pocket; Go starts at the first one (frame %d)" % fr


stop("atc", MACH, "atc", "Tool changer: 8-pocket carousel",
     "Go shows the first tool change, under way (the tools are small on a big machine: look at the carousel at the right). "
     "At each change the carousel turns the shortest way, the right pocket comes to the spindle and the old tool "
     "goes back to its own pocket. The tools stand in their pockets from the first frame of the animation.",
     where="4 Motion > CNC machine > Tool changes (Tool changer)", animation="Tool changer", at=-1.0, play=True,
     check=_check_atc, auto="clip", since="0.2.47", changed="0.2.361", order=1120)
