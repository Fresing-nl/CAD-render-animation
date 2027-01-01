"""0858h · A dry lift on the work vessel with the small sample pedestal crane."""
from __future__ import annotations

from ..tour import ALL, MOTION, Build, _animation, _camera, _check, _look, _shot, _update, stop, tour_set

ANIM = "Tour: upend a pile"


def example(scene, anim=None):
    """The film's six metre pile. Also exercised by the PC check."""
    import bpy
    import math
    from .. import deck_example as deck, lifting, lifting_foundation as B, swing
    from ...core import lifting_foundation as F

    scene.fresing.background = "DECK"
    _update()
    crane = lifting.place(bpy.context, deck.item("pedestal"), (-15.75, -.55, 0), math.pi/2,
                          on=bpy.data.objects[deck.FLOOR])
    _update()
    swing.crane_hoist(scene, crane).swing = "NONE"
    move = F.Move(F.Pile(1.4, .011, 6., .1, .055), F.tool("flange", "S"), 5., 4.)
    return B.create(scene, move, [crane], (-15, 6.45, 0), anim=anim)


@tour_set("foundation", "Upend a pile", added="next", order=613)
def build_foundation(b: Build):
    from mathutils import Matrix, Vector
    _look("PRODUCT")
    anim = _animation(b, ANIM)
    example(b.scene, anim)
    cam = _camera(b, "ISO", "Tour pile", lens=31.)
    at, look = Vector((-6., 25., 11.)), Vector((-13., 7., 4.))
    cam.matrix_world = Matrix.Translation(at) @ (look-at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.data.clip_end = 5000.
    _update()
    anim.start_shot = _shot(b, ANIM).name


def check_foundation(scene):
    from .. import lifting, lifting_foundation as B
    load = lifting.active_load(scene)
    move = B.job(load)
    _check(move and abs(move.pile.length-6) < .001, "The six metre pile is missing")
    text = B.report(scene, load)
    _check("C9" in text and "gripper not checked" in text, text)
    return next(line for line in text.splitlines() if line.startswith("Hook ") and " N · hinge " in line)


stop("foundation", MOTION, "foundation", "Upend a pile",
     "A flange head locks on a six metre pile. The heel turns in its cradle, lifts clear and passes over the rail. "
     "Watch the gates close around the pile and the rollers follow its taper. In Foundation sheet the hinge reaction "
     "falls to zero as the pile stands upright. The figures are dry samples before contact with the seabed.",
     where="8 Lifting plan > Equipment > Foundation tools…", animation=ANIM, play=True, since="next",
     check=check_foundation, auto="clip", setup=None, models=ALL, order=819)
