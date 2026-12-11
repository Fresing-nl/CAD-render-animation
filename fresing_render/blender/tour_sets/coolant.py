"""Test tour set "coolant": Coolant – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

from ..tour import (  # noqa: F401
    AIR_TOUR, Build, MACH, _animation, _check, _close_camera, _gcode_step, _look, _ob, _pick, _program, _shot, _xyz,
    stop, tour_set)

COOLANT_TOUR = AIR_TOUR.replace("M7", "M8").replace("S9000", "S15000")    # task 0257: a fast tool (7.9 m/s)


@tour_set("coolant", "Coolant", "test_mill.step", added="0.2.48", changed="0.2.303", order=420)
def build_coolant(b: Build):
    from mathutils import Vector

    from .. import gcode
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
    sc.fresing.coolant.enabled = True
    a = _animation(b, "Pocket with coolant")
    _gcode_step(a, _program(b, "Tour coolant.ngc", COOLANT_TOUR), sc, gcode_speed="FIT", gcode_fit=4.0,
                gcode_path=False)
    tip = stock.matrix_world.translation + Vector((0.0, 0.0, 0.05))
    _close_camera(b, tip, 0.25, "Tour close-up")
    a.start_shot = _shot(b, "Tour: coolant").name


def _check_coolant(scene):
    import bpy

    from .. import coolant
    sp = coolant.spans()
    _check(len(sp) == 1, f"{len(sp)} coolant spans, not 1 (M8 … M9 not seen)")
    f = scene.frame_current
    _check(sp[0, 0] <= f < sp[0, 1], f"frame {f} is not while the coolant flows")
    jets = bpy.data.objects.get(coolant.JETS)
    _check(jets is not None and len(jets.data.vertices) > 0, "no jets at the tool")
    _check(coolant.wet_parts(scene), "no part gets wet")
    # task 0257: the tool turns at 15,000 rpm – its air layer turns part of the jets away
    from ...core import coolant as core
    rpm = coolant.rpm_at(coolant.root(), f)
    _check(rpm == 15000, f"the coolant reads {rpm} rpm, not the program's 15000")
    _z, radius = coolant._tool_at(scene, coolant.root(), f)
    v = core.rim_speed(rpm, radius)
    share = core.deflect_share(v, scene.fresing.coolant.flow)
    _check(share > 0.1, f"at {v:.1f} m/s the air layer turns away only {share:.0%} of the jets")
    return (f"flood {(sp[0, 1] - sp[0, 0]) / scene.render.fps:.1f} s; {len(coolant.wet_parts(scene))} wet parts; "
            f"tool {v:.1f} m/s, {share:.0%} of the jets turned away")


stop("coolant", MACH, "coolant", "Coolant (flood)",
     "The bit cuts a pocket with flood coolant (M8 … M9) at 15,000 rpm: two blue hoses squirt milky coolant at the "
     "tool; just before the tool the jets' ends bend round with the turn and break into a fine mist that swirls "
     "round it, and a fast, fine, flat spray flies off in the turning direction at the jets' height; the block "
     "gets a wet sheen; after M9 it dries.", where="4 Motion > CNC machine > Coolant",
     animation="Pocket with coolant", at=0.5, play=True, check=_check_coolant, auto="clip", since="0.2.48",
     changed="0.2.205", order=1200)
