"""Test tour set "film": A short film with three cameras – its build and its stop (task 0766).

The learning set of the lesson "A short film with three cameras" (``lessons/film.py``) on the test crane: the build
runs the lesson's steps (View, Show me and Build it yourself make the same project).

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

import math

from ..tour import Build, MOTION, _check, _look, _update, stop, tour_set

FILM_ANIM = "Film"                      # = lessons/film.ANIM


@tour_set("film", "A short film with three cameras", "test_crane_a.step", added="0.2.599", changed="0.2.685", order=652)
def build_film(b: Build):
    """The film lesson's 12 steps (the boom's joint, three cameras, the saved scene "Opening", the animation "Film":
    a flight through the cameras with the boom going up beside it, a cut to the front camera with the boom coming
    down; built and queued as a Draft video)."""
    from .. import lesson
    from ..lessons import film as F
    sc = b.scene
    _look("PRODUCT")
    F.arrange(sc)
    lesson.run(sc, "film")
    _update()
    _check(F._queued(sc), "the film is not in the render queue")


def _check_film(scene):
    """Along the built film: the camera flies (it moves between the first frame and the cut), the boom goes up beside
    the flight (up at the cut's frame), the cut puts the front camera's view on (the film's camera stands where the
    front camera stands after the cut) and the boom comes down again by the end."""
    from .. import joints
    from ..lessons import crane as C
    from ..lessons import film as F
    a = F.anim(scene)
    _check(a is not None and scene.fresing.anim_baked == a.name, "the film is not built")
    fps = scene.render.fps / scene.render.fps_base
    cut = F.cut_step(scene)
    j = C.joint_on(scene, "BOOM.ASM", "ROTATE")
    f_cut = scene.frame_start + int(round(cut.start * fps))
    places, angles = [], []
    for f in (scene.frame_start, f_cut - 2, f_cut + 1, scene.frame_end):
        scene.frame_set(f)
        _update()
        places.append(scene.camera.matrix_world.translation.copy())
        angles.append(math.degrees(joints.get_value(j)))
    flew = (places[1] - places[0]).length
    front = F.camera(scene, F.FRONT).matrix_world.translation
    at_front = (places[2] - front).length
    _check(abs(cut.start - F.PATH_SECONDS) < 0.05, f"the cut comes at {cut.start:.2f} s, not when the flight ends")
    _check(flew > 1.0, f"the camera flew only {flew:.2f} m")
    _check(at_front < 0.05, f"after the cut the camera is {at_front:.2f} m from the front camera")
    _check(abs(abs(angles[1]) - 35.0) < 2.0, f"the boom is at {angles[1]:.1f}° when the cut comes (35° up)")
    _check(abs(angles[3]) < 0.5, f"the boom is at {angles[3]:.1f}° at the end (down again)")
    return (f"the camera flew {flew:.1f} m, the boom {angles[1]:.0f}° up at the cut ({cut.start:.1f} s), the front "
            f"camera after it, the boom {angles[3]:.1f}° at the end")


stop("film", MOTION, "film", "A short film with three cameras",
     "The camera flies past the yellow test crane through three cameras while the boom goes up beside it; when the "
     "flight ends the picture cuts to the front camera and the boom comes down again.",
     where="6 Animation: the steps of Film (Starts: With above / After above)", animation=FILM_ANIM, play=True,
     since="0.2.599", check=_check_film, auto="clip", order=1042)
