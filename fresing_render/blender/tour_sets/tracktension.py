"""Test tour set "tracktension": a hydraulic track tensioner (task 0922c) – its build and its stop.

The invented carrier whose idlers sit on forks and cylinders of the CAD model (``track_tension.set_up``, shared with the PC check's
motion.track_tension) drives over a stone under its left track."""

from __future__ import annotations

from ...core import places
from ..tour import Build, MOTION, _camera, _check, _shot, _update, stop, tour_set


@tour_set("tracktension", "Hydraulic track tensioner", "test_tensioner.step", added="0.2.753", order=270)
def build_tracktension(b: Build):
    from mathutils import Vector

    from .. import track_tension as X
    rig, _item, a, _step = X.set_up(b.scene)
    _update()
    cam = _camera(b, "ISO", "Tour view", lens=50.0)
    M = rig.top.matrix_world
    look, at = M @ Vector((2.4, 1.0, 0.45)), M @ Vector((4.2, 7.6, 1.5))
    m = (look - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    m.translation = at
    cam.matrix_world = m
    a.name, a.start_shot = X.ANIMATION, _shot(b, "@track_tension").name
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"


def _check_track_tension(scene):
    from .. import track_ride as TR, track_tension as X
    rig = TR.active(scene)
    _check(rig is not None and TR.is_made(rig) and not TR.is_stale(rig) and not TR.incomplete(scene, rig),
           "the machine is not set up")
    keep = scene.frame_current
    try:
        got = X.check(scene, rig, range(scene.frame_start, scene.frame_end + 1, 2))
    finally:
        scene.frame_set(keep)
    _check(0.015 < got["in"] <= X.STROKE, f"the wheel gives way {got['in'] * 1000:.0f} mm")
    _check(got["end"] < 1e-3, f"at the end it still stands {got['end'] * 1000:.0f} mm in")
    _check(got["apart"] < 1e-3 and got["barrel"] < 1e-3, "wheel, fork and rod do not slide together, or the barrel moves")
    return f"the wheel gives way up to {got['in'] * 1000:.0f} mm and comes back; the fork and the rod go with it"


stop("track_tension", MOTION, "tracktension", "A hydraulic track tensioner",
     "Press Build & play. The stone pushes the shoes up between the front wheel and the roller behind it: the front wheel gives way, its "
     "fork and rod slide into the cylinder, and the cylinder pushes them out again. The same happens each time the stone passes "
     "between two rollers. It is ticked in step 5 of 4 Motion > Machines on track sets > Set up a tracked machine.",
     where=places.where("FRESING_PT_track_sets"), animation="Track tensioner", play=True, since="0.2.753", check=_check_track_tension,
     auto="clip", order=678)
