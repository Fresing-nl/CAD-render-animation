"""Test tour set "rail_drive": a goods train goes into a yard and comes out again (task 0905e2) – its build and its stops.

``rail_drive.set_up_test``, shared with the PC check's motion.train and the guide's pictures."""

from __future__ import annotations

from ...core import places
from ..tour import Build, MOTION, _camera, _check, _shot, _update, stop, tour_set

ANIM = "Train into the yard"


@tour_set("rail_drive", "Trains on tracks", added="0.2.757", changed="0.2.759", order=617.5)
def build_rail_drive(b: Build):
    from mathutils import Vector

    from .. import rail_drive as T
    from .. import ui
    _it, a, _b = T.set_up_test(b.scene)
    _update()
    cam = _camera(b, "ISO", "Tour view")
    look, at = Vector((2.0, 3.0, 1.0)), Vector((-42.0, -30.0, 17.0))
    m = (look - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    m.translation = at
    cam.matrix_world = m
    ui.fold_set("trains", True)
    shot = _shot(b, "Tour: trains")
    a.name, a.start_shot = ANIM, shot.name
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
    from .. import rail_work
    job = rail_work.tour_example(b.scene, _it)
    job.start_shot = shot.name
    job.quality, job.out_resolution, job.out_format = "draft", "preview", "presentation"


def _check_train(scene):
    from .. import rail_drive as T
    item = T.active(scene)
    keep = scene.frame_current
    try:
        got = T.test_check(scene, item)
    finally:
        scene.frame_set(keep)
    _check(got["beside"] < 0.003 and got["over"] < 0.003, f"a wheel stands {1000 * got['beside']:.1f} mm beside its rail")
    _check(got["rolled"] < 0.02, "a wheel does not turn as far as it goes")
    return f"{T.summary(scene, item)}; {got['wheels']} wheels looked at, at most {1000 * got['beside']:.1f} mm beside their rails"


def _check_way(scene):
    from .. import rail_drive as T
    from .. import rail_drive_view as TV
    ln = TV.line_of(scene, T.active(scene), True)
    _check(ln is not None, "the train's way has no line")
    kinds = [d.id[0] for d in ln.dots]
    _check(kinds.count("goal") == 2 and "at" in kinds, f"the dots are {', '.join(kinds)}")
    return f"{kinds.count('goal')} stops, {ln.foot}"


def _check_live(scene):
    from .. import rail_drive as T
    from .. import rail_live
    got = rail_live.test_check(scene, T.active(scene))
    _check(got["metres"] > 5.0 and got["branch"], f"made keys drove the train {got['metres']:.1f} m, turnout set: {got['branch']}")
    _check(got["back"] < 1e-5, "the train did not go back to its place")
    return f"made keys: {got['metres']:.0f} m in {got['seconds']:.0f} s, over the turnout to the left"


stop("train", MOTION, "rail_drive", "A goods train into the yard",
     "Press Build & play. The goods train starts slowly, goes over the turnouts into the last track of the yard, stands there for 2 s and comes back "
     "out. Look at a bogie: it turns with the track, its wheels stay on the rails and roll. (The blades of the turnouts do not move yet.)",
     where=places.where("FRESING_PT_drive"), animation=ANIM, play=True, since="0.2.757", check=_check_train, order=989.71)

stop("train_way", MOTION, "rail_drive", "Send a train in three clicks",
     "Press Send it along the track…, click the train, click another track of the yard, press Enter: it goes there. Then drag the red dot to another "
     "track, turn the wheel over a stop to let it wait. Every change is one Ctrl+Z.",
     where=places.where("FRESING_PT_drive"), shot="Tour: trains", since="0.2.757", check=_check_way, order=989.72)

stop("train_live", MOTION, "rail_drive", "Drive a train yourself",
     "In Trains on tracks press Drive it yourself…. The up arrow goes, down brakes: it is heavy, so brake early. Left and right set the next turnout; "
     "the way lies green on the track. Enter keeps the drive, Esc throws it away.",
     where=places.where("FRESING_PT_drive"), shot="Tour: trains", since="0.2.757", check=_check_live, order=989.73)


def _check_work(scene):
    from .. import rail_work
    away, back = rail_work.check_example(scene)
    _check(away > 5.9 and back < .003, "The locomotive did not come back to its wagon")
    return f"The locomotive drew clear by {away:.1f} m and came back within {back*1000:.1f} mm"


stop("train_work", MOTION, "rail_drive", "Leave the wagons and come back",
     "Watch the coupling behind the locomotive. It leaves the wagons where they stand, moves six metres, then backs up slowly. "
     "In 6 Animation there is a separate bar for each of the three jobs.",
     where=places.where("FRESING_PT_drive"), animation="Fetch the wagons", play=True, since="0.2.759", check=_check_work, order=989.74)
