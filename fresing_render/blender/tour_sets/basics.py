"""Test tour set "basics": Basics – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

import math

from ...core import places
from ..tour import BASICS_LESSONS, Build, MOTION, _bake, _check, _ob, _place_setup, _shot, stop, tour_set


@tour_set("basics", "Basics", "test_crane_a.step", added="0.2.349", changed="0.2.349", order=650)
def build_basics(b: Build):
    """Every Basics lesson's recipe on one crane (``lessons/basics.py``; View, Show me and Build it yourself make the
    same project): the view lessons leave only their marks, the crane is selected, unlocked, moved 1 m along X, turned
    a quarter turn and locked again, a camera and the saved scene "My view", two more cameras and the animation
    "Camera flight" whose camera flies through them. The lessons' save and render steps are left out (View does not
    save or render). Back in All functions at the end (the first lesson picks Essentials)."""
    from .. import animation, lesson, workspaces
    sc = b.scene
    for lid in BASICS_LESSONS:
        lesson.run(sc, lid)
    workspaces.use_all(sc)
    animation.clear_keys(sc)
    # the scene's camera = the path's first camera: a camera step glides in from where the camera was
    sc.camera = next(o for o in sc.objects if o.get("fr_camera") and o.name.startswith("Iso"))
    _bake(sc, sc.fresing.animations[BASICS_ANIM])
    animation.clear_keys(sc)                   # the tour's project opens unbuilt: Go builds what a stop shows
    _shot(b, "@basics_place")


BASICS_ANIM = "Camera flight"                  # = lessons/basics.ANIM


def _check_basics_place(scene):
    import math

    from .. import lesson, place
    root = _ob(scene, "TEST.CRANE")
    x, y, z, _rx, _ry, rz = place.numbers(scene, root, "MODEL")
    # Place turns about the middle of the crane's box (place.pivot), not its origin, so the origin's numbers after the
    # quarter turn depend on that box (6500, -2500 mm on the test crane): the move shows as "not where it was
    # imported", still on the floor (the turn is about Z).
    _check(math.hypot(x, y) > 500.0 and abs(z) < 0.5, f"the crane is {x:.0f}, {y:.0f}, {z:.0f} mm from where it was "
           "imported: it did not move along the floor")
    _check(abs(rz - 90.0) < 0.05, f"the crane is turned {rz:.1f}°, not 90°")
    _check(place.locked(root), "the crane is not locked in place again")
    names = [ln.id for ln in lesson.in_chapter(lesson.BASICS)]
    _check(names == list(BASICS_LESSONS), f"the Basics chapter is {names}")
    done = [lid for lid in BASICS_LESSONS                  # (Build & play: a tour project is saved unbuilt)
            if all(lesson.is_done(scene, st) for st in lesson.LESSONS[lid].steps
                   if st.view and st.function != "animation.build")]
    _check(done == list(BASICS_LESSONS), f"only {done} of the Basics lessons are done in this project")
    return f"at {x:.0f}, {y:.0f} mm, turned {rz:.0f}°, locked; {len(done)} Basics lessons in the project"


def _check_basics_flight(scene):
    import math

    from mathutils import Vector

    from .. import animation
    a = scene.fresing.animations.get(BASICS_ANIM)
    _check(a is not None, f"no animation '{BASICS_ANIM}'")
    fly = next((b for b in a.blocks if b.kind == "CAMERA" and b.camera_mode == "PATH"), None)
    _check(fly is not None, "the animation has no Fly a path camera step")
    pts = [Vector(p.co) for p in fly.path_points]
    _check(len(pts) >= 3, f"the path has {len(pts)} points, not one per saved camera (3 or more)")
    cams = [o for o in scene.objects if o.get("fr_camera") and not o.get("fr_anim_camera")]
    for p in pts:
        d = min((p - c.matrix_world.translation).length for c in cams)
        _check(d < 0.01, f"a path point lies {d:.3f} m from every saved camera")
    f0, f1 = animation.frame_of(a, fly.start), animation.frame_of(a, fly.start + fly.duration)
    scene.frame_set(int(f0))
    cam = scene.camera
    _check(cam is not None and cam.get("fr_anim_camera"), "the animation has no Animation camera")
    start = cam.matrix_world.translation.copy()
    scene.frame_set(int(f1))
    end = cam.matrix_world.translation.copy()
    _check((start - pts[0]).length < 0.05, f"the flight starts {(start - pts[0]).length:.2f} m from the first camera")
    _check((end - pts[-1]).length < 0.05, f"the flight ends {(end - pts[-1]).length:.2f} m from the last camera")
    _check(fly.path_look == "MODEL", f"the flight looks {fly.path_look}, not at the model")
    from .. import place
    root = _ob(scene, "TEST.CRANE")
    mid = place.pivot(scene, [root])
    worst = 0.0
    for f in range(int(f0), int(f1) + 1, 5):           # the crane stays in the picture all the way
        scene.frame_set(f)
        m = cam.matrix_world
        ahead = -(m.to_3x3() @ Vector((0.0, 0.0, 1.0)))
        worst = max(worst, ahead.angle(mid - m.translation, 0.0))
    _check(worst < 0.35, f"the camera looks {math.degrees(worst):.0f}° away from the crane's middle during the flight")
    return f"{len(pts)} points through the saved cameras, start and end on them"


stop("basics_place", MOTION, "basics", "Basics: crane moved and turned",
     "The Basics chapter of Fresing > Learn… made this project, lesson by lesson: the crane was moved 1 m along X and "
     "then turned a quarter turn about its middle (Move and turn a model: 2 Structure > Place shows Turn Z 90 with "
     "Model axes; X and Y show where its origin ended up after the turn) and is locked in place again. 5 Scene & Render > Saved scenes has 'My view'; Cameras has three cameras.",
     where=places.where("FRESING_PT_place"), since="0.2.349", select=("TEST.CRANE",), check=_check_basics_place,
     setup=_place_setup, order=1030)

stop("basics_flight", MOTION, "basics", "Basics: the camera flies a path",
     "The animation 'Camera flight' (lesson Animate a camera) plays: the camera flies smoothly through the three "
     "saved cameras in the order of their list – Iso front-right, 3/4 hero, high, then Front – and stops on the "
     "front view. The crane stands still; the thin line in the view is the path (never in renders).",
     where="6 Animation (Camera step: Fly a path > Make path from saved cameras)", since="0.2.349",
     animation=BASICS_ANIM, play=True, check=_check_basics_flight, auto="clip", order=1040)
