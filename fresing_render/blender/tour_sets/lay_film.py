"""Test tour set "lay_film": A lay as a client film – the lesson's build and its stop (task 0772).

The build runs the lay lesson's steps and then this lesson's (``lessons/lay_film.py``; the 3D page is left out,
``view=False``), so View, Show me and Build it yourself make the same project."""

from __future__ import annotations

from ..tour import Build, MOTION, _check, _update, stop, tour_set

LAY_FILM_ANIM = "Client film"          # = lessons/lay_film.ANIM


@tour_set("lay_film", "A lay as a client film (lesson)", "test_lay_lesson.step", added="0.2.621", order=232)
def build_lay_film(b: Build):
    from .. import lesson
    lesson.run(b.scene, "lay_film")
    _update()


def _check_lay_film(scene):
    """The built film: it opens on the whole lay, ends at the touch-down, the cable pays out 2 m, the captions and the
    logo are on and the film is in the render queue."""
    from .. import joints
    from ..lessons import lay as L
    from ..lessons import lay_film as F
    a = F.anim(scene)
    _check(a is not None and scene.fresing.anim_baked == a.name, "the film is not built")
    it = L.cable(scene)
    seen, cams = [], []
    for f in (scene.frame_start, scene.frame_end):
        scene.frame_set(f)
        _update()
        seen.append(joints.get_value(joints.find(scene, it.joint)))
        cams.append(scene.camera.matrix_world.translation.copy())
    paid = seen[1] - seen[0]
    end = bpy_object(L.CAMERA).matrix_world.translation
    _check(abs(paid - F.PAY) < 1e-2, f"{paid:.3f} m paid out, not {F.PAY:g} m")
    _check((cams[1] - end).length < 0.1, f"the film ends {(cams[1] - end).length:.2f} m from the touch-down camera")
    _check(F._queued(scene), "the film is not in the render queue")
    return f"{paid:.2f} m paid out; the film ends at the touch-down camera; queued"


def bpy_object(name):
    import bpy
    return bpy.data.objects[name]


stop("lay_film", MOTION, "lay_film", "A lay as a client film",
     "The film opens on the whole lay: the workboat with the cable from the carousel into the sea, and the first "
     "tensioner opens. It then glides down to the touch-down while the cable runs, a caption at the bottom and the "
     "logo in the corner.",
     where="6 Animation: Client film", animation=LAY_FILM_ANIM, play=True, since="0.2.621",
     check=_check_lay_film, auto="clip", order=733)
