"""One track and seven matching pairs on the test machine (1044b)."""

from ..tour import MOTION, _camera, _check, _shot, _update, stop, tour_set


@tour_set("wheel_pairs", "Matching wheel pairs", "test_tracksets.step", added="0.2.758", order=267.5)
def build_wheel_pairs(b):
    import bpy
    from .. import build
    first = "TEST.TRACKSETS#1/TRACK SET.ASM#1/TRACK.ASM#1/"
    by = {o.get(build.PROP_UID): o for o in b.scene.objects}
    wheels = [by[first + "TRACK " + what + " WHEEL#1"] for what in ("DRIVE", "IDLER")]
    bpy.ops.fresing.track_make(wheels=";".join(o.name for o in wheels))
    _update()
    _camera(b, "ISO", "Tour view")
    _shot(b, "@wheel_pairs")


def _pairs(scene):
    from .. import chain_make, tracks
    pairs = chain_make.more_pairs(scene, tracks.active(scene))
    _check(len(pairs) == 7, f"Expected seven pairs of free wheels, found {len(pairs)}")
    return "One loop and seven more pairs"


stop("wheel_pairs", MOTION, "wheel_pairs", "Seven more wheel pairs",
     "One track is ready. Choose More wheel pairs like these two… and check the seven pairs in the list. "
     "Make these loops gives all eight tracks the same settings. Undo takes the last seven off together.",
     where="4 Motion > Tracks and belts", check=_pairs, since="0.2.758", order=675.5)
