"""Test tour set "ship_at_sea": The ship at sea – its build and its stop (task 0771).

The learning set of the lesson "The ship at sea" (``lessons/ship_at_sea.py``) on the sea cable test model
(test_sea.step): the build runs the lesson's ``arrange`` (the cable already into the sea) and its 8 steps (View, Show me
and Build it yourself make the same project), then saves a scene for the tour.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

from ..tour import Build, MOTION, _camera, _check, _look, _shot, _update, stop, tour_set

SHIP_ANIM = "At sea"                    # = lessons/ship_at_sea.ANIM


@tour_set("ship_at_sea", "The ship at sea", "test_sea.step", added="next", order=229)
def build_ship_at_sea(b: Build):
    """The cable put into the sea (the lesson's arrange), then the lesson's 8 steps: Baltic, vessel motion, Ahead at
    4 kn, the lay built, Shallow coast after Build (the cable worked out again), a picture and the video queued."""
    from .. import lesson, paths_sea
    from ..lessons import ship_at_sea as A
    from ..lessons import into_sea as S
    sc = b.scene
    _look("PRODUCT")
    sc.fresing.env_detail = "SIMPLE"
    A.arrange(sc)
    lesson.run(sc, "ship_at_sea")
    _update()
    cam = _camera(b, "ISO", "Tour view", lens=22.0)
    m = paths_sea.view_matrix(sc, S.cable(sc))
    _check(m is not None, "the cable does not touch the seabed")
    cam.matrix_world = m
    shot = _shot(b, "Tour: the ship at sea")
    a = sc.fresing.animations[SHIP_ANIM]
    a.start_shot = shot.name
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"


def _check_ship_at_sea(scene):
    """Along the built film: the vessel moves (its root heaves and rolls), the cable pays out 8 m and stays OK in the
    Shallow coast's current, the wake is on (Ahead at 4 kn), a picture and the video are queued."""
    from .. import build, joints, paths, paths_sea, vessel_motion, vessel_work
    from ..lesson import own_jobs
    from ..lessons import into_sea as S
    from ..lessons import ship_at_sea as A
    it = S.cable(scene)
    _check(it is not None and it.b_kind == "SEA", "the cable into the sea is missing")
    _check(scene.fresing.sea.type == A.LATER, f"the ocean type is {scene.fresing.sea.type}")
    _check(vessel_motion.effective(scene), "vessel motion is off")
    _check(vessel_work.settings(scene).mode == "AHEAD", "Vessel at work is not Ahead")
    _check(paths_sea.current(scene) is not None, "the Shallow coast has no current")
    _check(paths.status(scene, it)[1] == "OK", f"the cable says: {paths.status(scene, it)[0]}")
    root = next((o for o in scene.objects if o.get(build.PROP_UID) == "TEST.SEA#1"), None)
    _check(root is not None, "the model's root is missing")
    part = next(o for o in build.iter_parts(scene) if o.get(build.PROP_NAME) == "HORN")
    joint = joints.find(scene, it.joint)
    seen, places = [], []
    for f in (scene.frame_start, scene.frame_start + 40, scene.frame_end):
        scene.frame_set(f)
        _update()
        seen.append(joints.get_value(joint))
        places.append(part.matrix_world.copy())
    pay = seen[-1] - seen[0]
    _check(abs(pay - 8.0) < 1e-3, f"{pay:.3f} m paid out (60 m/min for 8 s = 8 m)")
    moved = max((m.translation - places[0].translation).length for m in places[1:])
    _check(moved > 0.01, f"the stern moved only {moved * 1000:.0f} mm")
    jobs = own_jobs(scene)
    _check(any(j.kind == "STILL" for j in jobs) and any(j.kind == "ANIMATION" for j in jobs),
           f"queued: {[j.kind for j in jobs]}")
    return f"{pay:.2f} m paid out, the stern moved {moved:.2f} m; {A.sea_words(scene)}"


stop("ship_at_sea", MOTION, "ship_at_sea", "The ship at sea: the lay in the waves",
     "The stern deck rides on a shallow coastal sea: it heaves, pitches and rolls, a white wake trails behind it, and "
     "the black cable hangs from the moving horn down to the seabed, leaning a little in the current. Playing: the "
     "cable pays out while the ship moves; in 7 Render queue a picture and the video At sea wait.",
     where="5 Scene & Render > Vessel motion", animation=SHIP_ANIM, play=True, since="next",
     check=_check_ship_at_sea, auto="clip", order=729)
