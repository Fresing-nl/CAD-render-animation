"""Test tour set "print_model": a plain crawler crane with four joints, made ready for a 3D printer (tasks 0871, 0949a) –
its build and its stop."""

from __future__ import annotations

import math

from ..tour import Build, OUT, _animation, _camera, _check, _look, _shot, _update, stop, tour_set

MOVES = (("Boom", (45, 45, 0)), ("Slew", (0, 60, 0)), ("Boom bend", (0, -40, 0)))


@tour_set("print_model", "Model for 3D printing", "test_print_crane.step", added="0.2.666", changed="0.2.758", order=95)
def build_print_model(b: Build):
    from .. import print_model
    sc = b.scene
    _look("PRODUCT")
    print_model.set_up_test_model(sc)
    _update()
    s = sc.fresing.printing
    s.title, s.scale_pick, s.base = "Crawler crane", "100", True
    _camera(b, "FRONT", "Tour view")
    shot = _shot(b, "Tour: model for 3D printing")
    a = _animation(b, "Everything that moves in the print", shot.name)
    for joint, to in MOVES:
        for k, deg in enumerate(to):
            blk = a.blocks.add()
            blk.kind, blk.joint, blk.start, blk.duration = "JOINT", joint, 1.5 * k, 1.5
            blk.use_from, blk.to_angle = True, math.radians(deg)
            blk.name = f"{joint} to {deg}°"


def _check_print_model(scene):
    """The window's words, and the crane really made: it slews, lifts and bends in numbers."""
    import bpy

    from .. import ops_print_model, print_model
    r = ops_print_model.reading(bpy.context, again=True)
    _check(len(print_model.ticked(scene)) == 4, f"{len(print_model.ticked(scene))} joints move in the print, not 4")
    words = ops_print_model.before_words(scene, r)
    _check(not words["joints"], f"too small at 1 : 100: {words['joints']}")
    _check(any("RAILING" in t for t in words["thick"]), "it does not say that the railing gets thicker")
    got = print_model.try_crane(bpy.context)
    return got


stop("print_model", OUT, "print_model", "A 3D print that moves",
     "Playing: a plain crawler crane lifts, slews and bends its boom – exactly what the printed model can do. Open File > "
     "Model for 3D printing…: at 1 : 100 it is about 180 × 59 × 54 mm, four joints are ticked, and the window lists what "
     "gets thicker. Make writes the files for the slicer and a picture sheet (about half a minute).",
     where="File > Model for 3D printing…", animation="Everything that moves in the print", play=True,
     check=_check_print_model, auto="clip", since="0.2.666", order=1545)


def _check_hook(scene):
    from .. import build, quick_crane
    hook = next(o for o in build.iter_parts(scene) if o.get(build.PROP_NAME) == "HOOK BLOCK")
    rows = quick_crane.chain(scene, hook)
    _check([role for _, role in rows] == ["slew", "luff", "knuckle", "hoist"], "Check the four joints above the hook")
    return ", ".join(name for name, _ in rows)


stop("crawler_hook", OUT, "print_model", "Find the crane from its hook",
     "This crawler has four joints. Choose Crane from hook… and click the orange hook block. Read the names from Slew "
     "to Hook. Esc leaves the model alone. Enter adds the crane to Lifting equipment without a load chart.",
     where="8 Lifting plan > Crane from hook…", shot="Tour: model for 3D printing", check=_check_hook,
     since="0.2.758", order=1546)
