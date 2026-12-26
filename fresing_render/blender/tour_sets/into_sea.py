"""Test tour set "into_sea": Cable into the sea, the lesson – its build and its stop (task 0771).

The learning set of the lesson "Cable into the sea" (``lessons/into_sea.py``) on the sea cable test model
(test_sea.step, also used by the older set "sea_cable"): the build runs the lesson's 8 steps (View, Show me and Build it
yourself make the same project), then saves a scene for the tour.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

from ..tour import Build, MOTION, _check, _look, _shot, _update, stop, tour_set

INTO_SEA_ANIM = "Into the sea"          # = lessons/into_sea.ANIM


@tour_set("into_sea", "Cable into the sea (lesson)", "test_sea.step", added="0.2.603", changed="0.2.683", order=228)
def build_into_sea(b: Build):
    """The lesson's 8 steps (the cable read, into the sea with its layback, Offshore power cable O120, the North Sea's
    current, a camera at the touch-down through the cut-away, the lay built, the data sheet's MBR), then the lesson's
    camera kept as the tour's scene."""
    from .. import lesson
    from ..lessons import into_sea as S
    sc = b.scene
    _look("PRODUCT")
    sc.fresing.env_detail = "SIMPLE"
    lesson.run(sc, "into_sea")
    _update()
    _check(S.sees_touchdown(sc), "the lesson's camera does not see the touch-down")
    shot = _shot(b, "Tour: into the sea (lesson)")
    a = sc.fresing.animations[INTO_SEA_ANIM]
    a.start_shot = shot.name
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"


def _check_into_sea(scene):
    """Along the built film: 8 m paid out, the layback held, the cable leaning in the North Sea's current, no warning
    with the data sheet's MBR, the touch-down seen by the camera through the cut-away at the start and the end."""
    from .. import joints, paths, paths_sea
    from ..lessons import into_sea as S
    it = S.cable(scene)
    _check(it is not None and it.b_kind == "SEA", "the cable into the sea is missing")
    _check(it.cable_kind == S.KIND and abs(it.diameter - 0.12) < 5e-4 and abs(it.mbr - S.OWN_MBR) < 5e-3,
           f"the cable is {it.cable_kind} Ø {it.diameter * 1000:.1f} mm, MBR {it.mbr:.2f} m")
    _check(paths.status(scene, it)[1] == "OK", f"the cable says: {paths.status(scene, it)[0]}")
    _check(paths_sea.current(scene) is not None, "the sea has no current")
    joint = joints.find(scene, it.joint)
    seen, lays = [], []
    for f in (scene.frame_start, scene.frame_end):
        scene.frame_set(f)
        _update()
        joint = joints.find(scene, it.joint)          # (the last round's look may have changed the list)
        seen.append(joints.get_value(joint))
        lays.append(paths_sea.numbers(scene, it)["layback"])
        _check(S.sees_touchdown(scene), f"frame {f}: the camera does not see the touch-down")
    pay = seen[1] - seen[0]
    _check(abs(pay - 8.0) < 1e-3, f"{pay:.3f} m paid out (60 m/min for 8 s = 8 m)")
    _check(abs(lays[1] - lays[0]) < 0.05, f"the layback went from {lays[0]:.2f} to {lays[1]:.2f} m")
    words = S.current_words(scene)
    _check(bool(words), "the cable's box says nothing of the current")
    return f"{pay:.2f} m paid out, layback {lays[0]:.2f} m; {words}; {S.tightest_words(scene)}"


stop("into_sea", MOTION, "into_sea", "Cable into the sea: the lay",
     "Seen from above the stern quarter through the cut-away: the black offshore cable with its yellow stripes runs "
     "over three rollers and the horn and hangs in a curve down to the seabed 15 m below, leaning a little sideways in "
     "the North Sea's current. Playing: its stripes run down the curve and stand still where it lies on the seabed; "
     "the touch-down stays in the picture.",
     where="4 Motion > Cables and paths > Into the sea", animation=INTO_SEA_ANIM, play=True, since="0.2.603",
     check=_check_into_sea, auto="clip", order=728)
