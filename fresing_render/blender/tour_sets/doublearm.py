"""Test tour set "doublearm": Double-arm tool changer – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

from ..tour import (  # noqa: F401
    Build, MACH, _animation, _changes, _check, _close_camera, _gcode_step, _mill_with_cnc, _program, _shot, stop,
    tour_set)


@tour_set("doublearm", "Double-arm tool changer", "test_atc.step", added="0.2.51", changed="0.2.303", order=350)
def build_doublearm(b: Build):
    from mathutils import Vector

    from .. import doublearm
    sc = b.scene
    a = _animation(b, "Double-arm changer")
    blk = _gcode_step(a, _program(b, "Tour double-arm.ngc", doublearm.TEST_PROGRAM), sc)
    doublearm.set_up_test_model(sc, blk)
    bad = [t for ok, t in doublearm.check(sc) if not ok]
    _check(not bad, "; ".join(bad[:2]))
    _mill_with_cnc(sc)                             # task 0223: the program's cuts take the block away
    _close_camera(b, Vector((-0.32, 0.0, 0.36)), 0.8, "Tour double arm")   # the arm, the station, the block
    a.start_shot = _shot(b, "Tour: double arm").name


def _check_doublearm(scene):
    import bpy
    a = scene.fresing.animations.get("Double-arm changer")
    sch = _changes(scene, a)
    arm = [x for x in sch.changes if x.kind == "arm"]
    _check([(x.tool, x.new_pocket) for x in arm] == [(2, 2), (3, 5), (1, 2)],
           "the tools go to the wrong pots: " + ", ".join(f"T{x.tool} from pot {x.new_pocket}" for x in arm))
    t = arm[0].arm_times()
    mid = (t["swap"][0] + t["swap"][1]) / 2
    fr = 1 + mid * int(a.fps)
    scene.frame_set(int(fr), subframe=fr - int(fr))
    held = sorted(o["fr_cnc_carry"] for o in bpy.data.objects if o.get("fr_cnc_carry") and not o.hide_render)
    _check(held == [1, 2], f"the arm does not hold T1 and T2 at its half turn (it holds {held})")
    return f"3 changes, random pots; arm {t['back'][1] - t['grip'][0]:.1f} s per change"


stop("doublearm", MACH, "doublearm", "Double-arm tool change",
     "Three BT40 tools: at each Tn the 24-pot side magazine turns the next tool's pot to the arm and tips it down; "
     "at M6 the head goes up, the arm turns onto both tools, pulls them out, turns half round and pushes them in. The "
     "old tool goes into the pot the new one came from; no tool ever jumps or hangs in the air. Each tool cuts the "
     "block where the program goes into it: two shallow strips and a short plunge.",
     where="4 Motion > CNC machine > Tool changes (Double-arm)", animation="Double-arm changer", play=True,
     since="0.2.51", changed="0.2.207", check=_check_doublearm, auto="clip", order=1130)
