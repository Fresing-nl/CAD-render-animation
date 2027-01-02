"""0858h · Upend a 30 m pile with the sample CC-1600 crawler."""
from __future__ import annotations

from ..tour import ALL, DATA, MOTION, Build, _animation, _camera, _check, _look, _shot, _update, stop, tour_set

ANIM = "Tour: upend a pile"


def example(scene, anim=None):
    """Dry lift from a level working plane. The PC check also exercises a smaller lift on deck."""
    import bpy
    import math
    import os
    from .. import lifting, lifting_foundation as B, swing
    from ...core import lifting_foundation as F

    crane = lifting.place(bpy.context, os.path.join(DATA, "lifting", "CC-1600"), (9., -30.5, 0), math.pi/2)
    _update()
    swing.crane_hoist(scene, crane).swing = "NONE"
    move = F.Move(F.Pile(3.4, .035, 30., .35, .14), F.tool("flange", "S"), 18., 6.)
    return B.create(scene, move, [crane], anim=anim)


@tour_set("foundation", "Upend a pile", added="0.2.759", order=613)
def build_foundation(b: Build):
    from mathutils import Matrix, Vector
    _look("PRODUCT")
    anim = _animation(b, ANIM)
    example(b.scene, anim)
    cam = _camera(b, "ISO", "Tour pile", lens=30.)
    at, look = Vector((-59., 64., 35.)), Vector((6., -6., 16.))
    cam.matrix_world = Matrix.Translation(at) @ (look-at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.data.clip_end = 5000.
    _update()
    anim.start_shot = _shot(b, ANIM).name


def check_foundation(scene, *, length=30.):
    from .. import lifting, lifting_foundation as B
    load = lifting.active_load(scene)
    move = B.job(load)
    _check(move and abs(move.pile.length-length) < .001, f"The {length:g} m pile is missing")
    text = B.report(scene, load)
    _check("C9" in text and "gripper not checked" in text, text)
    return next(line for line in text.splitlines() if line.startswith("Hook ") and " N · hinge " in line)


stop("foundation", MOTION, "foundation", "Upend a pile",
     "The CC-1600 turns a 30 m pile upright and lowers it through the gripper. Watch the gates close around "
     "the pile and the rollers follow its taper. The tool’s own weight counts on the hook. When the hinge reaction "
     "reaches zero, the hook carries the 84.512 t pile and its 9 t flange head. These are dry sample figures.",
     where="8 Lifting plan > Equipment > Foundation tools…", animation=ANIM, play=True, since="0.2.759",
     check=check_foundation, auto="clip", setup=None, models=ALL, order=819)
