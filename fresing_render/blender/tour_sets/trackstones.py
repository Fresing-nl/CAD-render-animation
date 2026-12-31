"""Test tour set "trackstones": tracks that give with the ground (task 0922a) – its build and its stop.

The invented machine whose two tracks stand fast in its frame (``track_stones.set_up``, shared with the PC check's
motion.track_stones) drives over a stone, a plank and two small stones."""

from __future__ import annotations

from ...core import places
from ..tour import Build, MOTION, _camera, _check, _shot, _update, stop, tour_set


@tour_set("trackstones", "Tracks over stones", "test_chains.step", added="0.2.694", order=269)
def build_trackstones(b: Build):
    from mathutils import Vector

    from .. import track_stones as X
    _rig, _item, a, _b = X.set_up(b.scene)
    _update()
    cam = _camera(b, "ISO", "Tour view", lens=40.0)
    look, at = Vector((5.0, 0.0, 0.6)), Vector((10.5, 11.0, 3.2))
    m = (look - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    m.translation = at
    cam.matrix_world = m
    a.name, a.start_shot = X.ANIMATION, _shot(b, "@track_stones").name
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"


def _check_track_stones(scene):
    from .. import track_ride as TR, track_stones as X
    rig = TR.active(scene)
    _check(rig is not None and TR.is_made(rig) and not TR.is_stale(rig) and not TR.incomplete(scene, rig),
           "the machine is not set up")
    keep = scene.frame_current
    try:
        got = X.check(scene, rig)
    finally:
        scene.frame_set(keep)
    _check(got["went"] > X.WAY - 0.1, f"the machine went only {got['went']:.1f} m")
    _check(3.0 < got["leans"] < 15.0, f"the machine leans {got['leans']:.1f}° at the most")
    _check(got["turns"] < 1.8, f"the machine turns {got['turns']:.1f}° within three pictures: it jumps")
    _check(got["gives"] > 0.02, "the shoes do not give")
    return (f"went {got['went']:.1f} m, leans up to {got['leans']:.1f}°, never more than {got['turns']:.1f}° in three pictures, "
            f"rises {got['rises'] * 100:.0f} cm")


stop("track_stones", MOTION, "trackstones", "Tracks over a stone and a plank",
     "Press Build & play. The shoes lie over the stone between two rollers, and the upper run gets tight. Then the stone lifts the "
     "machine: it climbs, balances and tips over slowly on the other side. The plank and the small stones only lift the shoes. "
     "This machine has no pivots: 4 Motion > Machines on track sets says No pivots.",
     where=places.where("FRESING_PT_track_sets"), animation="Over stones", play=True, since="0.2.694", check=_check_track_stones,
     auto="clip", order=677)
