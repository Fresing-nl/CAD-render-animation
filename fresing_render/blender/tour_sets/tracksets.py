"""Test tour set "tracksets": a machine on track sets (task 0868a) – its build and its stops.

The invented machine on four sets of two tracks (tools/make_test_tracksets.py), set up as the Set-up window's buttons do,
goes up a ramp and over a rough beach (``ops_track_ride.set_up_test``, shared with the PC check's motion.track_sets)."""

from __future__ import annotations

from ...core import places
from ..tour import Build, MOTION, _camera, _check, _shot, _update, stop, tour_set

ANIM = "Machine over a beach"


@tour_set("tracksets", "A machine on track sets", "test_tracksets.step", added="0.2.662", order=267)
def build_tracksets(b: Build):
    from mathutils import Vector

    from .. import build, ops_track_ride as OPS
    _rig, _item, a, _b = OPS.set_up_test(b.scene, build.model_roots(b.scene)[0])
    _update()
    cam = _camera(b, "ISO", "Tour view", lens=40.0)
    look, at = Vector((10.0, 0.5, 0.8)), Vector((21.0, -20.0, 7.0))
    m = (look - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    m.translation = at
    cam.matrix_world = m
    a.name, a.start_shot = ANIM, _shot(b, "@track_sets").name
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"


def _check_track_sets(scene):
    from .. import ops_track_ride as OPS, track_ride as TR
    rig = TR.active(scene)
    _check(rig is not None and TR.is_made(rig) and not TR.is_stale(rig) and not TR.incomplete(scene, rig),
           "the machine is not set up")
    keep = scene.frame_current
    try:
        got = OPS.test_check(scene, rig)
    finally:
        scene.frame_set(keep)
    _check(got["sinks"] < 0.03 and got["hangs"] < 0.03,
           f"a track sinks {got['sinks'] * 1000:.0f} mm or hangs {got['hangs'] * 1000:.0f} mm: at most 30 mm")
    _check(got["tilt"] > 4.0, f"the sets tilt only {got['tilt']:.1f}°")
    _check(got["went"] > 18.0, f"the machine went only {got['went']:.1f} m")
    return (f"went {got['went']:.1f} m, sets tilt up to {got['tilt']:.1f}°, tracks at most {got['sinks'] * 1000:.0f} mm in and "
            f"{got['hangs'] * 1000:.0f} mm off the ground")


stop("track_sets", MOTION, "tracksets", "A machine on four track sets",
     "Press Build & play. The machine goes up the ramp and over the rough beach. Each of its four track sets tilts at its own "
     "pivot and lies on the ground, the frame above them stays calm, and every track runs as far as the ground passes under it. "
     "4 Motion > Machines on track sets says how far the pivots left the frame, set by set.",
     where=places.where("FRESING_PT_track_sets"), animation=ANIM, play=True, since="0.2.662", check=_check_track_sets,
     auto="clip", order=676)
